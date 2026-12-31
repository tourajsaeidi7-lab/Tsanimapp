[app]
title = Tasnim Robot
package.name = tasnimrobot
package.domain = org.toraj.aria
source.dir = .
source.include_exts = py,json,png,jpg,kv,atlas
version = 0.1
requirements = python3,kivy,jnius
orientation = portrait
android.permissions=INTERNET,QUERY_ALL_PACKASEGES
android.api = 33
android.minapi = 21
android.ndk = 25b
p4a.bootstrap = sdl2
p4a.branch = master
android.env_vars = CFLAGS="-Wno-error"
android.arch = arm64-v8a
