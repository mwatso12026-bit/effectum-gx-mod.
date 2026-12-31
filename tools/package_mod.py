#!/usr/bin/env python3
"""Package only runtime mod files with manifest.json at the ZIP root."""

from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist/the-guardian-crew-1.0.0.zip"
INCLUDED = (
    "manifest.json",
    "license.txt",
    "icon_512.png",
    "webmodding/github.css",
    "wallpaper/guardian-crew-dark.png",
    "wallpaper/guardian-crew-light.png",
    "wallpaper/guardian-crew-alt.png",
    "assets/avatars/effectum-systems-little-boss.png",
    "assets/avatars/effectum-pro-EP.png",
    "assets/avatars/token-time-machine-TTM.png",
    "assets/avatars/Effectum-E-Hellhound.png",
)


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in INCLUDED:
            archive.write(ROOT / name, name)
    print(f"Packaged {len(INCLUDED)} files: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
