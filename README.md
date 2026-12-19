# Artist Tracker

Une application Android minimaliste pour suivre les artistes de musique que vous avez déjà vus en concert et ceux que vous souhaitez voir à l'avenir.

## Fonctionnalités
- Rechercher des artistes (via MusicBrainz API)
- Marquer les artistes comme vus avec l'année
- Ajouter des artistes à une wishlist
- Interface ultra-minimaliste avec 3 onglets

## Installation

### Générer l'APK
1. Installer les dépendances :
   ```bash
   sudo apt update
   sudo apt install -y openjdk-17-jdk git zip unzip python3-pip
   pip install -r requirements.txt