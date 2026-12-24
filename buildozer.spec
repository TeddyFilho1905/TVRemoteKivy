[app]
title = TV Remote
package.name = tvremote
package.domain = com.teddy
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = tests,bin,venv,.venv,__pycache__,.git,.buildozer
version = 1.0.0
# Keep p4a's host and target Python recipes aligned and pinned for repeatable builds.
requirements = python3==3.13.18,hostpython3==3.13.18,kivy==2.3.2,androidtvremote2==0.3.3,aiofiles==25.1.0,cryptography==46.0.3,protobuf==7.37.1
orientation = portrait
fullscreen = 0

# Keep p4a immutable; the selected revision pins the Android recipes and NDK recommendation.
p4a.branch = develop
p4a.commit = bb42398b3eb7cf4d8c156b0612d98dd46e76e43b

android.api = 34
android.minapi = 21
android.ndk = 28c
android.ndk_api = 21
android.archs = arm64-v8a
android.use_androidx = True

android.accept_sdk_license = True
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,WAKE_LOCK,VIBRATE

log_level = 2
warn_on_root = 1
