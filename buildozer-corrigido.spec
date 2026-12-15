[app]

title = TV Remote
package.name = tvremote
package.domain = com.teddy
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = tests,bin,venv,__pycache__,.git,buildozer
version = 1.0.0
requirements = python3,kivy,androidtvremote2,aiofiles,cryptography,protobuf
orientation = portrait
fullscreen = 0

android.sdk_path = /usr/local/lib/android/sdk
android.sdk_version = 34
android.api = 34
android.minapi = 21
android.ndk_api = 21
android.use_androidx = True
android.skip_update = True
android.accept_sdk_license = True
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,WAKE_LOCK,VIBRATE

log_level = 2
warn_on_root = 1
