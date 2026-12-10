# Building the APK

Linux (tested on Nobara / Fedora), about 30 GB free, internet for the first run.

1. Clone zFitness/gow3_android at the commit in SOURCES.md (with submodules) as `dmc_android/` next to these
   scripts, and apply the changes:
   `git -C dmc_android apply ../patches/dmc_android.diff` (and each `patches/<submodule>.diff` inside its submodule).
2. Clone B4S-Android at the commit in SOURCES.md as `B4S-Android/` next to these scripts.
3. Build: `BSR_VERSION=0.4.0 bash bsr_android_apk.sh` (first run: Android SDK/NDK, FFmpeg and FEX take a while).
   Output: `Sengoku-Basara-4-v0.4.0.apk`. `bash bsr_android_apk.sh install` installs it over adb.

The APK holds no game code and no game artwork. On the phone, pick your own dump (folder or fake-signed .pkg of
CUSA01159 with update 01.02) in the launcher.
