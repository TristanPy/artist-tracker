from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.core.window import Window
from kivy.uix.popup import Popup
from kivy.uix.checkbox import CheckBox
from kivy.properties import ObjectProperty, StringProperty
import sqlite3
import requests
from datetime import datetime

Window.size = (300, 500)

class ArtistDB:
    def __init__(self):
        self.conn = sqlite3.connect('data/artists.db', check_same_thread=False)
        self._init_db()

    def _init_db(self):
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS artists (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE,
                mbid TEXT,
                last_checked BOOLEAN DEFAULT 0
            )
        ''')
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS seen_artists (
                artist_id INTEGER,
                year INTEGER,
                FOREIGN KEY(artist_id) REFERENCES artists(id),
                PRIMARY KEY(artist_id, year)
            )
        ''')
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS wishlist (
                artist_id INTEGER PRIMARY KEY,
                FOREIGN KEY(artist_id) REFERENCES artists(id)
            )
        ''')
        self.conn.commit()

    def add_artist(self, name, mbid=None):
        cursor = self.conn.cursor()
        cursor.execute('INSERT OR IGNORE INTO artists (name, mbid) VALUES (?, ?)', (name, mbid))
        self.conn.commit()
        cursor.execute('SELECT id FROM artists WHERE name = ?', (name,))
        return cursor.fetchone()[0]

    def get_artist_id(self, name):
        cursor = self.conn.cursor()
        cursor.execute('SELECT id FROM artists WHERE name = ?', (name,))
        result = cursor.fetchone()
        return result[0] if result else None

    def mark_as_seen(self, artist_id, year):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO seen_artists (artist_id, year) VALUES (?, ?)
        ''', (artist_id, year))
        self.conn.commit()

    def add_to_wishlist(self, artist_id):
        cursor = self.conn.cursor()
        cursor.execute('INSERT OR IGNORE INTO wishlist (artist_id) VALUES (?)', (artist_id,))
        self.conn.commit()

    def remove_from_wishlist(self, artist_id):
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM wishlist WHERE artist_id = ?', (artist_id,))
        self.conn.commit()

    def get_seen_artists(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT a.name, s.year
            FROM artists a
            JOIN seen_artists s ON a.id = s.artist_id
            ORDER BY a.name
        ''')
        return cursor.fetchall()

    def get_wishlist(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT a.name
            FROM artists a
            JOIN wishlist w ON a.id = w.artist_id
            ORDER BY a.name
        ''')
        return [row[0] for row in cursor.fetchall()]

    def search_artists(self, query):
        cursor = self.conn.cursor()
        cursor.execute('SELECT name FROM artists WHERE name LIKE ? ORDER BY name LIMIT 20',
                       (f'%{query}%',))
        return [row[0] for row in cursor.fetchall()]

    def fetch_from_musicbrainz(self, query, limit=5):
        try:
            response = requests.get(
                f'https://musicbrainz.org/ws/2/artist/?query={query}&fmt=json&limit={limit}',
                headers={'User-Agent': 'ArtistTracker/1.0'}
            )
            response.raise_for_status()
            data = response.json()
            return [(artist['name'], artist.get('id')) for artist in data.get('artists', [])]
        except:
            return []

    def close(self):
        self.conn.close()

db = ArtistDB()

class ArtistItem(BoxLayout):
    def __init__(self, name, is_seen=False, year=None, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = 40
        self.name = name
        self.artist_id = db.get_artist_id(name)
        if not self.artist_id:
            self.artist_id = db.add_artist(name)

        self.label = Label(text=name, size_hint_x=0.7)
        self.add_widget(self.label)

        self.seen_checkbox = CheckBox(active=is_seen)
        self.seen_checkbox.bind(active=self.on_seen_checkbox)
        self.add_widget(self.seen_checkbox)

        self.year_input = TextInput(hint_text='Année', size_hint_x=0.3, multiline=False)
        if year:
            self.year_input.text = str(year)
        self.year_input.bind(on_text_validate=self.on_year_validate)
        self.add_widget(self.year_input)

        self.wishlist_button = Button(text='❤️', size_hint_x=0.2)
        self.wishlist_button.bind(on_press=self.toggle_wishlist)
        self.add_widget(self.wishlist_button)

        self.update_wishlist_button()

    def on_seen_checkbox(self, instance, value):
        if value and self.year_input.text:
            try:
                year = int(self.year_input.text)
                db.mark_as_seen(self.artist_id, year)
            except:
                pass
        elif not value:
            db.conn.execute('DELETE FROM seen_artists WHERE artist_id = ?', (self.artist_id,))
            db.conn.commit()

    def on_year_validate(self, instance):
        if self.seen_checkbox.active and instance.text:
            try:
                year = int(instance.text)
                db.mark_as_seen(self.artist_id, year)
            except:
                pass

    def toggle_wishlist(self, instance):
        if self.artist_id in [row[0] for row in db.conn.execute('SELECT artist_id FROM wishlist')]:
            db.remove_from_wishlist(self.artist_id)
        else:
            db.add_to_wishlist(self.artist_id)
        self.update_wishlist_button()

    def update_wishlist_button(self):
        cursor = db.conn.cursor()
        cursor.execute('SELECT 1 FROM wishlist WHERE artist_id = ?', (self.artist_id,))
        self.wishlist_button.text = '❤️' if cursor.fetchone() else '🤍'

class SearchTab(TabbedPanelItem):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.text = 'Rechercher'
        self.layout = BoxLayout(orientation='vertical')
        self.add_widget(self.layout)

        self.search_input = TextInput(hint_text='Nom de l\'artiste...', multiline=False)
        self.layout.add_widget(self.search_input)

        self.search_button = Button(text='Rechercher')
        self.search_button.bind(on_press=self.on_search)
        self.layout.add_widget(self.search_button)

        self.scroll = ScrollView()
        self.results_layout = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.results_layout.bind(minimum_height=self.results_layout.setter('height'))
        self.scroll.add_widget(self.results_layout)
        self.layout.add_widget(self.scroll)

        self.search_input.bind(on_text_validate=self.on_search)

    def on_search(self, instance):
        query = self.search_input.text.strip()
        if not query:
            return

        self.results_layout.clear_widgets()

        local_results = db.search_artists(query)
        if local_results:
            for name in local_results:
                artist_id = db.get_artist_id(name)
                cursor = db.conn.cursor()
                cursor.execute('SELECT year FROM seen_artists WHERE artist_id = ?', (artist_id,))
                year_row = cursor.fetchone()
                year = year_row[0] if year_row else None
                cursor.execute('SELECT 1 FROM wishlist WHERE artist_id = ?', (artist_id,))
                is_seen = year is not None
                self.results_layout.add_widget(ArtistItem(name, is_seen, year))
        else:
            mb_results = db.fetch_from_musicbrainz(query)
            for name, mbid in mb_results:
                artist_id = db.add_artist(name, mbid)
                self.results_layout.add_widget(ArtistItem(name))

class SeenTab(TabbedPanelItem):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.text = 'Vus'
        self.layout = BoxLayout(orientation='vertical')
        self.add_widget(self.layout)

        self.scroll = ScrollView()
        self.seen_layout = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.seen_layout.bind(minimum_height=self.seen_layout.setter('height'))
        self.scroll.add_widget(self.seen_layout)
        self.layout.add_widget(self.scroll)
        self.refresh()

    def refresh(self):
        self.seen_layout.clear_widgets()
        seen_artists = db.get_seen_artists()
        for name, year in seen_artists:
            self.seen_layout.add_widget(ArtistItem(name, True, year))

class WishlistTab(TabbedPanelItem):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.text = 'Wishlist'
        self.layout = BoxLayout(orientation='vertical')
        self.add_widget(self.layout)

        self.scroll = ScrollView()
        self.wishlist_layout = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.wishlist_layout.bind(minimum_height=self.wishlist_layout.setter('height'))
        self.scroll.add_widget(self.wishlist_layout)
        self.layout.add_widget(self.scroll)
        self.refresh()

    def refresh(self):
        self.wishlist_layout.clear_widgets()
        wishlist = db.get_wishlist()
        for name in wishlist:
            artist_id = db.get_artist_id(name)
            cursor = db.conn.cursor()
            cursor.execute('SELECT year FROM seen_artists WHERE artist_id = ?', (artist_id,))
            year_row = cursor.fetchone()
            year = year_row[0] if year_row else None
            is_seen = year is not None
            self.wishlist_layout.add_widget(ArtistItem(name, is_seen, year))

class ArtistTrackerApp(App):
    def build(self):
        self.title = 'Artist Tracker'
        self.icon = 'assets/icon.png'

        self.tabs = TabbedPanel()
        self.tabs.do_default_tab = False

        self.tabs.add_widget(SearchTab())
        self.tabs.add_widget(SeenTab())
        self.tabs.add_widget(WishlistTab())

        return self.tabs

    def on_stop(self):
        db.close()

if __name__ == '__main__':
    ArtistTrackerApp().run()