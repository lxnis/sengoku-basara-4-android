# Sources

The Android runtime and launcher are built from these upstream trees plus the changes in `patches/`
(text files; images of the upstream launchers are left out). Generated 2026-12-11.

| Tree | Upstream | Commit | Changes |
|---|---|---|---|
| `dmc_android` (zFitness/gow3_android with the ports' patches) | https://github.com/zFitness/gow3_android | `046791de0fd4639b0b479afe8fc7ec67e538925d` | patches/dmc_android.diff |
| `B4S-Android` (PotatoRecomp / DeZer04), used unchanged: .pkg reader, cheats, recompiler bridge | https://github.com/PotatoRecomp/B4S-Android | `6d69a502c2536823ce576d73f96779fcfed3e0d9` | none |

Rebuilding: see BUILD.md.
