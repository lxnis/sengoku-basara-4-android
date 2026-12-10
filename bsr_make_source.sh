#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Puts the source of the Sengoku Basara 4 Sumeragi Android port into a folder for the public repository
# (GPL-2.0-or-later: the source that goes with the released APK). Nothing of the game goes in.
#   bash bsr_make_source.sh [target]      target: a clone of the repository (default ./sengoku-basara-4-android)
# What it writes into the target (its .git is left alone; README.md comes from bsr_readme.md):
#   - the build scripts and launcher sources that sit next to this script (bsr_*, the other ports' runtime
#     patches the runtime build runs, dmc_android_apk.sh), bsr_launcher_custom/ and bsr_icons/ (own artwork)
#   - patches/dmc_android.diff: every change of dmc_android (zFitness/gow3_android with the ports' patches)
#     against its upstream commit, text files only, build output and generated launchers left out;
#     patches/<submodule>.diff the same for changed submodules
#   - SOURCES.md: the upstream repositories and commits (gow3_android, its submodules, B4S-Android)
#   - LICENSE (GPL-2.0), NOTICE.md (credits), BUILD.md, .gitignore
# Then it checks the target for anything that must never be published (eboot, linked images, recomp
# module, dumps, packages, the game's artwork) and stops if it finds one.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
target=$(mkdir -p "${1:-$here/sengoku-basara-4-android}" && cd -- "${1:-$here/sengoku-basara-4-android}" && pwd)
repo=$here/dmc_android
b4s=$here/B4S-Android
[[ -d $repo/.git ]] || { echo "Tidak ada git di $repo" >&2; exit 1; }
[[ $target != "$here" ]] || { echo "Target tidak boleh folder Project itu sendiri" >&2; exit 1; }

echo "== 1. Skrip dan sumber launcher -> $target"
files=(bsr_android_apk.sh bsr_android_patch.py bsr_recomp_patch.py bsr_launcher.py bsr_pkg_import.kt
       bsr_home_ui2.kt bsr_cheats_tab.kt bsr_cheats_pane.java bsr_hud3.java bsr_quina_recomp.java bsr_bebas_neue.ttf bsr_bebas_neue_OFL.txt
       bsr_make_source.sh dmc_android_apk.sh re4_android_patch.py tr_android_patch.py tde_android_patch.py
       sds_android_patch.py)
cp -f "$here/bsr_readme.md" "$target/README.md" # the repository's page (bsr_readme.md next to this script)
for f in "${files[@]}"; do
    [[ -f $here/$f ]] || { echo "Tidak ada: $here/$f" >&2; exit 1; }
    cp -f "$here/$f" "$target/$f"
done
for d in bsr_launcher_custom bsr_icons; do
    rm -rf "${target:?}/$d"
    cp -r "$here/$d" "$target/$d"
done
cp -f "$repo/LICENSE" "$target/LICENSE"

echo "== 2. Perubahan dmc_android terhadap upstream"
mkdir -p "$target/patches"
rm -f "$target"/patches/*.diff
base=$(git -C "$repo" merge-base HEAD '@{upstream}' 2>/dev/null || git -C "$repo" rev-parse HEAD)
url=$(git -C "$repo" remote get-url origin 2>/dev/null || echo "?")
exclude=(':!out' ':!.local-deps' ':!android-launcher-*' ':!**/*.bin' ':!**/*.elf' ':!**/*.prx' ':!**/*.sprx'
         ':!**/chunk_*.c' ':!**/*recomp*.so' ':!**/boot-linked*' ':!**/*.pkg' ':!**/link.json')
index=$(mktemp)
cp "$repo/.git/index" "$index"
# untracked sources too (new files such as src/runtime_bsr.c), without touching the real index
# (out/ and .local-deps are ignored by .gitignore: naming them to "git add" is an error, so they are only left out of the diff)
GIT_INDEX_FILE=$index git -C "$repo" add -A -- . "${exclude[@]:2}"
GIT_INDEX_FILE=$index git -C "$repo" diff --cached "$base" --no-color --stat=200 -- . "${exclude[@]}" > "$target/patches/dmc_android.stat"
GIT_INDEX_FILE=$index git -C "$repo" diff --cached "$base" --no-color -- . "${exclude[@]}" > "$target/patches/dmc_android.diff"
rm -f "$index"
subs=""
while read -r _ path _; do
    [[ -n $path ]] && [[ -e $repo/$path/.git ]] || continue
    if [[ -n $(git -C "$repo/$path" status --porcelain 2>/dev/null) ]]; then
        name=${path//\//_}
        sidx=$(mktemp)
        cp "$(git -C "$repo/$path" rev-parse --git-path index)" "$sidx"
        GIT_INDEX_FILE=$sidx git -C "$repo/$path" add -A -- . ':!out' ':!build'
        GIT_INDEX_FILE=$sidx git -C "$repo/$path" diff --cached HEAD --no-color -- . ':!out' ':!build' > "$target/patches/$name.diff"
        rm -f "$sidx"
        subs+="| \`$path\` | $(git -C "$repo/$path" remote get-url origin 2>/dev/null || echo "?") | \`$(git -C "$repo/$path" rev-parse HEAD)\` | patches/$name.diff |"$'\n'
    fi
done < <(git -C "$repo" submodule status --recursive 2>/dev/null | cut -c2-)

echo "== 3. SOURCES.md, NOTICE.md, BUILD.md, .gitignore"
b4s_url=$(git -C "$b4s" remote get-url origin 2>/dev/null || echo "?")
b4s_rev=$(git -C "$b4s" rev-parse HEAD 2>/dev/null || echo "?")
cat > "$target/SOURCES.md" <<EOF
# Sources

The Android runtime and launcher are built from these upstream trees plus the changes in \`patches/\`
(text files; images of the upstream launchers are left out). Generated $(date -u +%Y-%m-%d).

| Tree | Upstream | Commit | Changes |
|---|---|---|---|
| \`dmc_android\` (zFitness/gow3_android with the ports' patches) | $url | \`$base\` | patches/dmc_android.diff |
${subs}| \`B4S-Android\` (PotatoRecomp / DeZer04), used unchanged: .pkg reader, cheats, recompiler bridge | $b4s_url | \`$b4s_rev\` | none |

Rebuilding: see BUILD.md.
EOF
cat > "$target/NOTICE.md" <<'EOF'
# Credits and licences

This port is free software under the GNU General Public License, version 2 or (at your option) any later
version (LICENSE). It contains no game files: you play your own dump of the game.

- **gow3_android** by zFitness: the runtime (FEXCore x86-64 on ARM64, shadPS4's GPU), the launcher this one is
  built from. GPL-2.0-or-later. https://github.com/zFitness/gow3_android
- **B4S-Android** by PotatoRecomp / DeZer04: the .pkg reader (PkgFileSystem, PkgIndex, pkgfs.c), the cheats,
  the widescreen layer, shadow size, pacing and the recompiler bridge. GPL-2.0-or-later.
- **krixsan** (Basara-4-Sumeragi-Native-PC) and **Q8Despair**: cheat hooks. GPL-2.0-or-later.
- **Razz** (basara4-native-pc), **Felipe Prado** (SpartanPort) and the **bloodborne_pc** line. GPL-2.0-or-later.
- **shadPS4** (GPL-2.0-or-later), **FEX-Emu** (MIT), **Mesa** Turnip and PanVK drivers (MIT), SDL3 (zlib), FFmpeg (LGPL).
- **Bebas Neue** font by Dharma Type, SIL Open Font License 1.1 (bsr_bebas_neue_OFL.txt).
- Launcher artwork in bsr_icons/ and bsr_launcher_custom/: drawn for this project.

Port by Quina. Special thanks to PotatoRecomp.

Sengoku Basara 4 Sumeragi © CAPCOM CO., LTD. Not affiliated with Capcom or Sony Interactive Entertainment.
EOF
cat > "$target/BUILD.md" <<'EOF'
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
EOF
cat > "$target/.gitignore" <<'EOF'
# never in this repository: game files and anything made from them
*.pkg
*.bin
*.elf
*.prx
*.sprx
*.apk
eboot*
boot-linked*
*recomp*.so
chunk_*.c
bsr_assets/
dmc_android/
B4S-Android/
dmc_deps/
out/
EOF

echo "== 4. Pemeriksaan: tidak ada file game"
bad=$(find "$target" -path "$target/.git" -prune -o -type f \( -iname 'eboot*' -o -iname '*.pkg' -o -iname '*.bin' -o -iname '*.elf' \
        -o -iname '*.prx' -o -iname '*.sprx' -o -iname 'boot-linked*' -o -iname '*recomp*.so' -o -iname 'chunk_*.c' \
        -o -iname 'icon0.png' -o -iname 'pic1.png' -o -iname 'param.sfo' -o -iname '*.apk' \) -print)
if [[ -n $bad ]]; then
    echo "STOP: file yang tidak boleh dipublikasikan:" >&2
    echo "$bad" >&2
    exit 1
fi
if grep -qE '^(\+\+\+|---) .*(bsr_assets|dmc_assets|sds_assets|reo_assets|tde_assets|sek_assets|re5_assets)/' "$target/patches/"*.diff 2>/dev/null; then
    echo "STOP: diff menyentuh folder aset game" >&2
    exit 1
fi
du -sh "$target" --exclude=.git
echo "Selesai: $target (periksa dengan: git -C \"$target\" status)"
