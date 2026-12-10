# Sengoku Basara 4 Sumeragi for Android

A port of **Sengoku Basara 4 Sumeragi** (PS4, CUSA01159, JP v01.02) to Android phones and tablets. The game's
x86-64 code runs through FEXCore, the graphics through Vulkan (shadPS4's GPU code), the sound through the
runtime's own NGS2 mixer.

**No game files are included or distributed. You need your own dump of the game.**

APKs are under [Releases](../../releases). This repository also holds the source of the port (GPL-2.0-or-later):
the build scripts, the launcher, and the changes to the runtime (`patches/`, see SOURCES.md and BUILD.md).

## What you need

- An ARM64 Android phone or tablet, 8 GB RAM or more recommended
- A Vulkan 1.3 driver: Adreno with Turnip (best), Mali with PanVK (beta); drivers can be downloaded in the launcher
- Your own dump of CUSA01159 with **update 01.02**, as a folder or as fake-signed .pkg files (base game + update)

## Status

- Boot, menus, battles, sound, saves, touch and gamepad controls work
- Resolutions: 720p, 1080p; 540p beta; 480p and 360p experimental; 2K (2560×1440) experimental for fast GPUs
- Widescreen (Hor+) for phones wider than 16:9
- Play straight from .pkg files (no 30 GB unpack), DLC packages, cheats (1 Hit Kill, BASARA, Sengoku Drive, High Jump)

## Tested devices
- Mali-G615 (PanVK)
- Mali-G710, Pixel 7 Pro (PanVK)
- Snapdragon 8 Gen 2 / Adreno 740, Xiaomi Pad 6S Pro (Turnip)

## Build

See BUILD.md. Short version: clone zFitness/gow3_android and B4S-Android at the commits in SOURCES.md next to the
scripts, apply `patches/`, then `BSR_VERSION=0.4.0 bash bsr_android_apk.sh`.

## Support

If this port helps you, you can support my work. Donations are for my time on the open-source launcher and runtime
patches; they don't buy the game, any game files or any feature.

- Saweria (QRIS, GoPay, OVO, DANA; for Indonesia): https://saweria.co/quinaport
- PayPal: https://paypal.me/anisadanial
- USDT on Solana (SPL, send on the Solana network only): 9xAs88mShwMJ1WykfyN7Yyma8Q9ryK9zcvJe9C8ewpks

## Community

Telegram: https://t.me/+6hcocLiKroc0OWFl

## Credits

Port by Quina. Special thanks to **PotatoRecomp**.

Based on [gow3_android](https://github.com/zFitness/gow3_android) by zFitness (GPL-2.0-or-later). Uses work from
B4S-Android (PotatoRecomp / DeZer04), Basara-4-Sumeragi-Native-PC (krixsan), Q8Despair, basara4-native-pc (Razz),
SpartanPort (Felipe Prado) and the bloodborne_pc line, all GPL-2.0-or-later; shadPS4, FEX-Emu, Mesa (Turnip,
PanVK). Full list in NOTICE.md.

This port's changes are under the same licence: GPL-2.0-or-later (LICENSE).

Sengoku Basara 4 Sumeragi © CAPCOM CO., LTD. Not affiliated with Capcom or Sony Interactive Entertainment.
