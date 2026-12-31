# The Guardian Crew

An original Opera GX mod by **Marcus Watson / Effectum Systems**, version **1.0.0**. Its graphite interface uses blue and silver accents for AlphaEffect, crimson for Merkel and ReCore, and bronze/electric blue for Warp.

## Install

1. Extract `dist/the-guardian-crew-1.0.0.zip` to a folder, or use this repository folder directly.
2. In Opera GX, open `opera://extensions`.
3. Enable **Developer mode**, choose **Load unpacked**, and select the extracted folder containing `manifest.json`.
4. Open a new tab and choose The Guardian Crew in GX Mods if it is not applied automatically.

The ZIP has `manifest.json` at its root. The theme includes separate light and dark wallpapers and browser color palettes. The GitHub-only CSS applies to `https://github.com/*`; the mod has no scripts, extension permissions, tracking, music, or external requests.

## Customize

- Change the theme colors or selected wallpapers in `manifest.json`. Wallpaper paths and theme colors follow Opera GX's [mod documentation](https://github.com/opera-gaming/gxmods/blob/main/documentation/mods.md).
- Replace `wallpaper/guardian-crew-dark.png` or `wallpaper/guardian-crew-light.png` with your own 1920×1080 PNG and keep the path, or update the corresponding manifest path.
- `wallpaper/guardian-crew-alt.png` is an additional composition for manual use.
- The four supplied character portraits are preserved unchanged in `assets/avatars/` and included in the ZIP. The matching mod icon is `icon_512.png`.
- Edit `tools/build_assets.py` and run `python3 tools/build_assets.py` to regenerate the wallpaper and icon compositions from the supplied avatar PNGs. Run `python3 tools/validate_mod.py` to check the manifest, images and ZIP.

## Artwork source note

The AlphaEffect, Merkel, Warp and ReCore image files supplied with the request are included byte-for-byte as individual portraits. The wallpaper and icon are composed from those original files. The earlier inline-only `Core-avatar.png` and `effectum.png` references were not available as files in the checkout, so they are not included.
