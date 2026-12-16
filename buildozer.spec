[app]
p4a.branch = v2024.01.21
android.ndk = 25b
title = Christmas Crush
package.name = christmascrush
package.domain = org.example
source.dir = .
source.include_exts = py,png
source.exclude_patterns = make_icons.py
version = 1.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/icon_bg.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #3A0509

android.api = 33
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.release_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 0
