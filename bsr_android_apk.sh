#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Builds Sengoku Basara 4 Sumeragi APK (debug) from dmc_android on Nobara:
#   1. re4/tr/tde/sds_android_patch.py + bsr_android_patch.py   runtime imports and fixes, Basara's
#                                 dialog answers, run-bionic.sh settings for CUSA01159 (Ngs2 sound)
#   2. dmc_android_apk.sh         SDK/NDK/JDK, Bionic deps and runtime (FEX, libgow3gpu, gow3-probe);
#                                 also refreshes DmC-android-debug.apk with the same runtime
#   3. bsr_launcher.py            android-launcher-bsr: app id com.lxnis.basara4, names, violet theme,
#                                 the launcher's own icons (bsr_launcher_custom), Masamune
#   4. gradle :app:assembleDebug  in android-launcher-bsr
#   bash bsr_android_apk.sh            build -> Sengoku-Basara-4-debug.apk next to this script
#   bash bsr_android_apk.sh install    build and install over adb (next to the other ports)
#   BSR_SKIP_RUNTIME=1 bash bsr_android_apk.sh   launcher only (runtime from the last build)
#   BSR_VERSION=0.4.0 bash bsr_android_apk.sh  release build: Sengoku-Basara-4-v0.4.0.apk
#   The debug build (no BSR_VERSION) carries your own recomp module (bsr_recomp/recomp.so or ../PS4/bsr_recomp/) if any: for your
#   own phones only, never shared. A release build (BSR_VERSION) never does (BSR_PERSONAL=0: leave it out).
# The APK contains no game code and no game artwork: its icon, wallpaper and profile picture are the
# launcher's own (bsr_launcher_custom/, bsr_icons/).
# Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
install=0
for arg in "$@"; do
    case $arg in
        install) install=1 ;;
        *) echo "Argumen tidak dikenal: $arg (pakai: install)" >&2; exit 1 ;;
    esac
done
assets=$here/bsr_assets apk_name=Sengoku-Basara-4-debug.apk
# bsr-android-release: BSR_VERSION=0.4.0 names the build (versionName and Sengoku-Basara-4-v0.4.0.apk). Without
# bsr_assets/ (the source repository has none) the launcher's own icons in bsr_icons/ are used: the APK then
# holds no artwork of the game (bsr_launcher_custom/ replaces every image either way).
[[ -d $assets ]] || assets=$here/bsr_icons
[[ -z ${BSR_VERSION:-} ]] || apk_name=Sengoku-Basara-4-v$BSR_VERSION.apk
# bsr-android-quina: the debug build puts the recomp module made from your own eboot (bsr_recomp/recomp.so) into the
# APK; the launcher installs it into files/quina_b4s (QuinaRecomp.java) and the game runs without FEX for its own
# code. The module is made from the game's code: a release build (BSR_VERSION) never holds it.
# Looked for at Project/bsr_recomp/recomp.so, then ../PS4/bsr_recomp/recomp.so; a file under 1 MB is no module.
personal=0 recomp_so=
for f in "$here/bsr_recomp/recomp.so" "$here/../PS4/bsr_recomp/recomp.so"; do
    if [[ -f $f && $(stat -c %s "$f") -gt 1048576 ]]; then recomp_so=$(cd "$(dirname "$f")" && pwd)/recomp.so; break; fi
done
if [[ -z ${BSR_VERSION:-} && ${BSR_PERSONAL:-1} != 0 && -n $recomp_so ]]; then personal=1; fi
repo=${BSR_REPO:-$here/dmc_android}
deps=$here/dmc_deps
for f in re4_android_patch.py tr_android_patch.py tde_android_patch.py sds_android_patch.py bsr_android_patch.py bsr_launcher.py dmc_android_apk.sh; do
    [[ -f $here/$f ]] || { echo "Tidak ada: $here/$f" >&2; exit 1; }
done
[[ -d $assets ]] || { echo "Tidak ada: bsr_assets atau bsr_icons (ikon, wallpaper, foto profil)" >&2; exit 1; }

echo "== 1. Patch runtime (RE4, Tomb Raider, The Seven Deadly Sins, Sengoku Basara 4)"
(cd "$repo" && python3 "$here/re4_android_patch.py" && python3 "$here/tr_android_patch.py" &&
    python3 "$here/tde_android_patch.py" && python3 "$here/sds_android_patch.py" &&
    python3 "$here/bsr_android_patch.py" &&
    # bsr-android-recomp: B4S-Android's recompiler bridge, when B4S-Android is cloned next to dmc_android
    # (on only with BSR_RECOMP in bsr.env and a module made from the player's own eboot).
    { [[ ! -d $here/B4S-Android ]] || python3 "$here/bsr_recomp_patch.py" . "$here/B4S-Android"; })

if [[ ${BSR_SKIP_RUNTIME:-0} != 1 ]]; then
    echo "== 2. Runtime Android (lewat dmc_android_apk.sh; bagian yang sudah ada dilewati)"
    bash "$here/dmc_android_apk.sh" "$repo"
fi
[[ -x $repo/out/bionic/bin/gow3-probe ]] || { echo "Runtime belum di-build (out/bionic)." >&2; exit 1; }

echo "== 3. Launcher Sengoku Basara 4 Sumeragi"
python3 "$here/bsr_launcher.py" "$repo" "$assets"
quina=$repo/android-launcher-bsr/app/src/main/assets/quina # bsr-android-quina
rm -rf "$quina"
if [[ $personal == 1 ]]; then
    mkdir -p "$quina"
    cp -f "$recomp_so" "$quina/bsr_recomp.so"
    echo "APK debug: modul recomp ikut dari $recomp_so ($(du -h "$quina/bsr_recomp.so" | cut -f1)), hanya untuk HP sendiri"
fi

echo "== 4. APK"
export ANDROID_HOME=${ANDROID_HOME:-$HOME/Android/Sdk} ANDROID_SDK_ROOT=${ANDROID_HOME:-$HOME/Android/Sdk}
for jdk in /usr/lib/jvm/java-21-openjdk /usr/lib/jvm/java-21 "$deps/jdk-21"; do
    [[ -x $jdk/bin/javac ]] && { export JAVA_HOME=$jdk; break; }
done
[[ -n ${JAVA_HOME:-} ]] || { echo "JDK 21 belum ada: jalankan dmc_android_apk.sh dulu." >&2; exit 1; }
[[ -x $deps/bin/shasum ]] && export PATH=$deps/bin:$PATH
export PATH=$JAVA_HOME/bin:$PATH
cd "$repo/android-launcher-bsr"
printf 'sdk.dir=%s\n' "$ANDROID_HOME" > local.properties
./gradlew --no-daemon :app:assembleDebug
apk=$(ls -t app/build/outputs/apk/debug/*.apk | head -1)
# bsr-android-quina: only a personal build may hold the module; any other APK with it is refused.
has_mod=$(python3 -c 'import sys,zipfile; print(int(any(n.startswith("assets/quina/") for n in zipfile.ZipFile(sys.argv[1]).namelist())))' "$apk")
if [[ $personal != 1 && $has_mod == 1 ]]; then
    rm -f "$apk"; echo "STOP: APK rilis berisi modul recomp; APK dihapus." >&2; exit 1
fi
if [[ $personal == 1 && $has_mod != 1 ]]; then
    echo "STOP: modul recomp tidak masuk ke APK debug." >&2; exit 1
fi
cp -f "$apk" "$here/$apk_name"
echo "Selesai: $here/$apk_name ($(du -h "$here/$apk_name" | cut -f1))"
if [[ $install == 1 ]]; then
    adb=$(command -v adb || echo "$ANDROID_HOME/platform-tools/adb")
    "$adb" install -r "$here/$apk_name"
fi
