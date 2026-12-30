[app]

title = Artist Tracker
package.name = artisttracker
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,otf
version = 1.0
requirements = python3,kivy,requests,sqlite3
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 30
android.build_tools_version = 30.0.3
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True
android.ndk_path = /usr/local/lib/android/sdk/ndk/27.3.13750724
p4a.branch = develop
android.arch = arm64-v8a

[buildozer]

log_level = 2