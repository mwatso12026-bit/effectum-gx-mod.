#!/usr/bin/env python3
"""Validate manifest references, artwork dimensions, and the ready-to-load ZIP."""

from __future__ import annotations

import json
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dist/the-guardian-crew-1.0.0.zip"


def png_dimensions(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16] != b"IHDR":
        raise ValueError(f"{path.relative_to(ROOT)} is not a valid PNG")
    return struct.unpack(">II", data[16:24])


def validate():
    manifest_path = ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["manifest_version"] == 3
    assert manifest["mod"]["schema_version"] == 1
    assert manifest["version"] == "1.0.0"
    assert manifest["developer"]["name"] == "Marcus Watson / Effectum Systems"

    references = [manifest["icons"]["512"], manifest["mod"]["license"]]
    payload = manifest["mod"]["payload"]
    for mode in ("dark", "light"):
        references.append(payload["wallpaper"][mode]["image"])
    for page_style in payload["page_styles"]:
        references.extend(page_style["css"])
        assert page_style["matches"] == ["https://github.com/*"]
    assert not any(key in manifest for key in ("permissions", "host_permissions", "background"))

    for reference in references:
        path = ROOT / reference
        assert path.is_file(), f"Missing manifest asset: {reference}"
    assert png_dimensions(ROOT / manifest["icons"]["512"]) == (512, 512)
    for mode in ("dark", "light"):
        assert png_dimensions(ROOT / payload["wallpaper"][mode]["image"]) == (1920, 1080)
    assert png_dimensions(ROOT / "wallpaper/guardian-crew-alt.png") == (1920, 1080)
    avatars = (
        "assets/avatars/effectum-systems-little-boss.png",
        "assets/avatars/effectum-pro-EP.png",
        "assets/avatars/token-time-machine-TTM.png",
        "assets/avatars/Effectum-E-Hellhound.png",
    )
    for avatar in avatars:
        width, height = png_dimensions(ROOT / avatar)
        assert width >= 1000 and height >= 1000, f"Unexpected source dimensions for {avatar}"

    assert PACKAGE.is_file(), "ZIP package has not been built"
    with zipfile.ZipFile(PACKAGE) as archive:
        names = archive.namelist()
        assert "manifest.json" in names, "manifest.json must be at the ZIP root"
        assert json.loads(archive.read("manifest.json")) == manifest
        for reference in references:
            assert reference in names, f"ZIP is missing {reference}"
            assert archive.read(reference) == (ROOT / reference).read_bytes()
        for name in ("wallpaper/guardian-crew-alt.png", *avatars):
            assert name in names, f"ZIP is missing {name}"
            assert archive.read(name) == (ROOT / name).read_bytes()

    css = (ROOT / "webmodding/github.css").read_text(encoding="utf-8")
    assert "https://" not in css and "@import" not in css
    print(f"PASS manifest: Manifest V3, GX schema v1, version {manifest['version']}")
    print("PASS assets: icon 512x512, 3 wallpapers 1920x1080, 4 supplied original portraits")
    print(f"PASS package: {PACKAGE.relative_to(ROOT)} ({PACKAGE.stat().st_size} bytes)")
    print("PASS safety: no mod permissions, scripts, or CSS network imports")


if __name__ == "__main__":
    validate()
