# Sengoku Basara 4 Sumeragi on Android

Sengoku Basara 4 Sumeragi (PS4, CUSA01159, JP v01.02) running natively on Android phones: the original x86-64 game code runs through FEXCore, graphics through Vulkan (Turnip on Adreno, PanVK on Mali, or the phone's driver), audio through the runtime's NGS2 mixer.

This repository hosts the releases (Android APK) and notes for the port. **No game files are included or distributed.** You need your own dump of the game from your own console.

## Status

| Feature | Status |
| --- | --- |
| Boot, menus, story, gameplay | ✅ |
| Sound (NGS2) | ✅ |
| Save data | ✅ |
| Touch controls and gamepad | ✅ |
| Resolution 1280×720 | ✅ |
| Resolution 960×540 | ✅ Beta |
| Resolution 854×480 / 640×360 | ⚠️ Experimental (map/HUD fixed, intro movie fix included) |
| Adreno (Turnip) | ✅ |
| Mali (PanVK) | ✅ Beta (block artifacts fixed, tested on Pixel 7 Pro) |
| Frame rate | up to 60 FPS, depending on the phone and settings |

## What's new

- **Mali support:** the moving block artifacts on PanVK are gone (a memory barrier after every render pass, on by default on Mali). Faster Mali rendering (no per-draw pass breaks).
- **Map and HUD fit at every resolution:** the game lays out its 2D layer from the real screen size (2D fix from B4S-Android), so the map is no longer too big or too small at 360p / 480p / 540p.
- **Performance overlay:** FPS, GPU/CPU load and temperature, battery; top-left, with an on/off switch on Home.
- **Low resolutions:** 480p and 360p presets; the white intro movie below 540p is fixed (render-target size fix from B4S-Android).
- **Launcher:** new violet theme and original icon, no game artwork inside the APK. Home has a one-tap resolution row and an **Edit layout** mode: hold a part to move it, hide it or change its spacing.
- **Driver downloads:** PanVK faux123 and PanVK Mesa 27 (JimVulkan) for Mali, Turnip builds for Adreno, right in Settings → Driver.

## Requirements

- Android phone with a Vulkan 1.3 driver:
  - **Adreno (Snapdragon):** Turnip recommended.
  - **Mali (MediaTek Dimensity / Helio, Google Tensor, Exynos):** PanVK (faux123 or JimVulkan Mesa 27). The stock Mali driver is not supported (it lacks VK_EXT_robustness2).
- 8 GB RAM or more recommended (the texture budget is picked from the phone's RAM automatically).
- Your own dump of Sengoku Basara 4 Sumeragi (CUSA01159, update 01.02).

## Driver tips

- Adreno 6xx / 7xx (Snapdragon 8 Gen 3 and older, 8s Gen 3, 7 Gen …): Turnip standard build.
- Adreno 8xx (Snapdragon 8 Elite, Adreno 810 …): Turnip A8xx build.
- Old kernels (4.19) such as Snapdragon 865/870 phones may crash with recent Turnip builds.
- Mali-G710 (Pixel 7 / 7 Pro): PanVK faux123 v1.1.9 tested.
- Mali on MediaTek: PanVK Mesa 27 (JimVulkan r10) runs; the block fix is not yet confirmed there.

## Install

1. Download the APK from **Releases**.
2. Install it and open the launcher.
3. Point the launcher to your own `CUSA01159` game folder.
4. On Home pick a resolution (720p recommended on strong phones, 540p on most, 480p / 360p on weak ones), pick the GPU driver, and press **Launch**.

## Community

Telegram group (updates, bug reports, discussion): https://t.me/+6hcocLiKroc0OWFl

## Credits and license

- Based on **gow3_android** by zFitness — https://github.com/zFitness/gow3_android — licensed GPL-2.0-or-later. This port's changes are under the same license.
- Fixes ported from **B4S-Android** (dezer04), **Basara-4-Sumeragi-Native-PC** (krixsan) and **basara4-native-pc** (Razz), all GPL-2.0-or-later; **SpartanPort** (Felipe Prado) and the bloodborne_pc line before it.
- Mesa (Turnip, PanVK), FEX-Emu, shadPS4 and their contributors; PanVK Android builds by faux123 and JimVulkan.

Sengoku Basara 4 Sumeragi © CAPCOM CO., LTD. This project is not affiliated with or endorsed by Capcom or Sony Interactive Entertainment.
