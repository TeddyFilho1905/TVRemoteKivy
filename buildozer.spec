[app]

title = TV Remote
package.name = tvremote
package.domain = com.teddy
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = tests,bin,venv,__pycache__,.git,buildozer
version = 1.0.0
requirements = python3,kivy,requests,urllib3,certifi,chardet,idna
orientation = portrait
fullscreen = 0
android.sdk_version = 34
android.api_version = 34
android.ndk_api = 21
android.use_androidx = True
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,WAKE_LOCK,VIBRATE
android.minapi = 21
android.package = com.teddy.tvremote
log_level = 2
warn_on_root = 1