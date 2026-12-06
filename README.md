# Sengoku Basara 4 Sumeragi on Android

Sengoku Basara 4 Sumeragi (PS4, **CUSA01159**, JP v01.02) running natively on Android phones: the original x86-64 game code runs through FEXCore, graphics through Vulkan (Turnip or the phone's driver), audio through the runtime's NGS2 mixer.

This repository hosts the **releases** (Android APK) and notes for the port. **No game files are included or distributed.** You need your own dump of the game from your own console.

## Status

| | |
|---|---|
| Boot, menus, story, gameplay | ✅ |
| Sound (NGS2) | ✅ |
| Save data | ✅ |
| Touch controls and gamepad | ✅ |
| Resolution patch 1280×720 | ✅ |
| Resolution patch 960×540 | ⚠️ Experimental: pause menu sits a little left and up, motion blur is off |
| Frame rate | up to 60 FPS, depending on the phone and settings |

## Requirements

- Android phone with a Qualcomm Adreno GPU and a Vulkan 1.3 driver (Turnip recommended)
- 8 GB RAM or more recommended (the texture budget is picked from the phone's RAM automatically)
- Your own dump of Sengoku Basara 4 Sumeragi (CUSA01159)

### Turnip driver tips

- Adreno 6xx / 7xx (Snapdragon 8 Gen 3 and older, 8s Gen 3, 7 Gen …): Turnip **Standard** build
- Adreno 8xx (Snapdragon 8 Elite, Adreno 810 …): Turnip **A8xx** build
- Old kernels (4.19) such as Snapdragon 865/870 phones may crash with recent Turnip builds

## Install

1. Download the APK from [Releases](../../releases).
2. Install it and open the launcher.
3. Point the launcher to your own CUSA01159 game folder.
4. Pick a resolution patch (1280×720 recommended; 960×540 is experimental) and start.

## Community

Telegram group (updates, bug reports, discussion): https://t.me/+6hcocLiKroc0OWFl

## Credits and license

- Based on **gow3_android** by zFitness — https://github.com/zFitness/gow3_android — licensed **GPL-2.0-or-later**. This port's changes are under the same license.
- Mesa / Freedreno (Turnip), FEX-Emu, shadPS4 and their contributors.

Sengoku Basara 4 Sumeragi © CAPCOM CO., LTD. This project is not affiliated with or endorsed by Capcom or Sony Interactive Entertainment.
