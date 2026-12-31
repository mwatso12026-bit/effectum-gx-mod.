#!/usr/bin/env python3
"""Compose the supplied guardian artwork into the mod's wallpapers and icon."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AVATARS = ROOT / "assets/avatars"
SOURCES = {
    "alpha": AVATARS / "effectum-systems-little-boss.png",
    "merkel": AVATARS / "effectum-pro-EP.png",
    "warp": AVATARS / "token-time-machine-TTM.png",
    "recore": AVATARS / "Effectum-E-Hellhound.png",
}
ACCENTS = {
    "alpha": (53, 153, 255),
    "merkel": (231, 43, 62),
    "warp": (192, 139, 77),
    "recore": (241, 53, 55),
}


def decode_png(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"{path.name} is not a PNG")
    offset = 8
    compressed = bytearray()
    while offset < len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        chunk = data[offset + 8:offset + 8 + length]
        offset += length + 12
        if kind == b"IHDR":
            width, height, depth, color_type, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", chunk
            )
            if depth != 8 or color_type != 6 or interlace != 0:
                raise ValueError(f"{path.name} must be a non-interlaced 8-bit RGBA PNG")
        elif kind == b"IDAT":
            compressed.extend(chunk)
        elif kind == b"IEND":
            break
    raw = zlib.decompress(compressed)
    bpp = 4
    stride = width * bpp
    rows = bytearray(height * stride)
    source_offset = 0

    def paeth(left, above, upper_left):
        estimate = left + above - upper_left
        distances = (abs(estimate - left), abs(estimate - above), abs(estimate - upper_left))
        return (left, above, upper_left)[distances.index(min(distances))]

    for y in range(height):
        filter_type = raw[source_offset]
        source_offset += 1
        row_offset = y * stride
        previous_offset = row_offset - stride
        for x in range(stride):
            value = raw[source_offset + x]
            left = rows[row_offset + x - bpp] if x >= bpp else 0
            above = rows[previous_offset + x] if y else 0
            upper_left = rows[previous_offset + x - bpp] if y and x >= bpp else 0
            if filter_type == 1:
                value = (value + left) & 255
            elif filter_type == 2:
                value = (value + above) & 255
            elif filter_type == 3:
                value = (value + ((left + above) // 2)) & 255
            elif filter_type == 4:
                value = (value + paeth(left, above, upper_left)) & 255
            elif filter_type != 0:
                raise ValueError(f"{path.name} uses unsupported PNG filter {filter_type}")
            rows[row_offset + x] = value
        source_offset += stride
    return width, height, rows


def alpha_bounds(image):
    width, height, pixels = image
    left, top, right, bottom = width, height, -1, -1
    for y in range(height):
        for x in range(width):
            if pixels[(y * width + x) * 4 + 3] > 4:
                left, top = min(left, x), min(top, y)
                right, bottom = max(right, x), max(bottom, y)
    if right < left:
        raise ValueError("An avatar image contains no visible artwork")
    return left, top, right + 1, bottom + 1


def crop(image, bounds):
    width, height, pixels = image
    left, top, right, bottom = bounds
    cropped = bytearray((right - left) * (bottom - top) * 4)
    for y in range(bottom - top):
        start = ((top + y) * width + left) * 4
        end = start + (right - left) * 4
        target = y * (right - left) * 4
        cropped[target:target + (right - left) * 4] = pixels[start:end]
    return right - left, bottom - top, cropped


class Canvas:
    def __init__(self, width, height, color):
        self.width = width
        self.height = height
        self.pixels = bytearray(color * (width * height))

    def pixel(self, x, y, color):
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        offset = (y * self.width + x) * 4
        alpha = color[3] / 255
        if alpha >= 1:
            self.pixels[offset:offset + 4] = bytes(color)
            return
        old_alpha = self.pixels[offset + 3] / 255
        out_alpha = alpha + old_alpha * (1 - alpha)
        if out_alpha == 0:
            return
        for channel in range(3):
            old = self.pixels[offset + channel]
            self.pixels[offset + channel] = round(
                (color[channel] * alpha + old * old_alpha * (1 - alpha)) / out_alpha
            )
        self.pixels[offset + 3] = round(out_alpha * 255)

    def line(self, x1, y1, x2, y2, color, width=2):
        distance = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(distance * 1.2))
        radius = width / 2
        for step in range(steps + 1):
            t = step / steps
            cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            for y in range(max(0, int(cy - radius)), min(self.height, int(cy + radius) + 1)):
                for x in range(max(0, int(cx - radius)), min(self.width, int(cx + radius) + 1)):
                    if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                        self.pixel(x, y, color)

    def circle(self, cx, cy, radius, color):
        for y in range(max(0, int(cy - radius)), min(self.height, int(cy + radius) + 1)):
            for x in range(max(0, int(cx - radius)), min(self.width, int(cx + radius) + 1)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                    self.pixel(x, y, color)

    def blit_fit(self, image, cx, baseline, target_height):
        source_width, source_height, source = image
        target_width = max(1, round(source_width * target_height / source_height))
        x0 = round(cx - target_width / 2)
        y0 = round(baseline - target_height)
        for dy in range(target_height):
            sy = (dy + 0.5) * source_height / target_height - 0.5
            y1 = max(0, min(source_height - 1, int(sy)))
            y2 = min(source_height - 1, y1 + 1)
            fy = max(0, min(1, sy - y1))
            for dx in range(target_width):
                sx = (dx + 0.5) * source_width / target_width - 0.5
                x1 = max(0, min(source_width - 1, int(sx)))
                x2 = min(source_width - 1, x1 + 1)
                fx = max(0, min(1, sx - x1))
                samples = [
                    source[(y1 * source_width + x1) * 4:(y1 * source_width + x1) * 4 + 4],
                    source[(y1 * source_width + x2) * 4:(y1 * source_width + x2) * 4 + 4],
                    source[(y2 * source_width + x1) * 4:(y2 * source_width + x1) * 4 + 4],
                    source[(y2 * source_width + x2) * 4:(y2 * source_width + x2) * 4 + 4],
                ]
                weights = ((1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy)
                rgba = tuple(round(sum(sample[c] * weight for sample, weight in zip(samples, weights)))
                             for c in range(4))
                self.pixel(x0 + dx, y0 + dy, rgba)

    def png(self):
        rows = bytearray()
        stride = self.width * 4
        for y in range(self.height):
            rows.append(0)
            rows.extend(self.pixels[y * stride:(y + 1) * stride])

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data)))

        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">2I5B", self.width, self.height, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(rows), 9))
                + chunk(b"IEND", b""))


def save(canvas, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canvas.png())


def mix(start, end, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(start, end))


def wallpaper(images, light=False, alternate=False):
    width, height = 1920, 1080
    canvas = Canvas(width, height, (0, 0, 0, 255))
    top, bottom = ((234, 240, 247), (204, 216, 228)) if light else ((15, 20, 28), (5, 8, 13))
    grid = (134, 157, 181, 32) if light else (104, 139, 176, 26)
    for y in range(height):
        color = mix(top, bottom, y / (height - 1))
        start, end = y * width * 4, (y + 1) * width * 4
        row = bytes((*color, 255)) * width
        canvas.pixels[start:end] = row
    # Fine circuit rails remain subdued in the new-tab shortcuts/search area.
    for x in range(0, width + 1, 120):
        canvas.line(x, 24, x, 660, grid, 1)
    for y in (90, 180, 270, 360, 450, 540, 630):
        canvas.line(0, y, width, y, grid, 1)
    for x in range(68, width, 240):
        canvas.line(x, 145, x + 72, 145, (grid[0], grid[1], grid[2], 80), 2)
        canvas.circle(x + 76, 145, 3, (grid[0], grid[1], grid[2], 90))
    floor = (196, 209, 222, 255) if light else (13, 18, 25, 255)
    canvas.pixels[1054 * width * 4:] = bytes(floor) * (width * (height - 1054))
    canvas.line(0, 1054, width, 1054, (grid[0], grid[1], grid[2], 110), 2)

    locations = (
        [("merkel", 430, 492), ("warp", 745, 492), ("alpha", 960, 328), ("recore", 1360, 492)]
        if not alternate else
        [("recore", 390, 492), ("warp", 705, 492), ("alpha", 970, 328), ("merkel", 1485, 492)]
    )
    for name, cx, figure_height in locations:
        accent = ACCENTS[name]
        canvas.circle(cx, 872, figure_height // 3, (*accent, 19))
        canvas.line(cx - 118, 866, cx + 118, 866, (*accent, 105), 2)
    # AlphaEffect is drawn last: a smaller, foreground leader at two-thirds scale.
    for name, cx, figure_height in locations:
        if name != "alpha":
            canvas.blit_fit(images[name], cx, 1070, figure_height)
    canvas.blit_fit(images["alpha"], 960, 1070, 328)
    return canvas


def icon(alpha_image):
    canvas = Canvas(512, 512, (8, 14, 23, 255))
    accent = ACCENTS["alpha"]
    canvas.circle(256, 256, 232, (accent[0], accent[1], accent[2], 60))
    canvas.circle(256, 256, 220, (15, 23, 34, 255))
    for start in range(0, 360, 45):
        a = math.radians(start)
        b = math.radians(start + 20)
        canvas.line(256 + math.cos(a) * 227, 256 + math.sin(a) * 227,
                    256 + math.cos(b) * 227, 256 + math.sin(b) * 227,
                    (accent[0], accent[1], accent[2], 230), 4)
    canvas.blit_fit(alpha_image, 256, 470, 392)
    return canvas


def main():
    images = {}
    for name, source in SOURCES.items():
        original = decode_png(source)
        images[name] = crop(original, alpha_bounds(original))
    save(wallpaper(images), ROOT / "wallpaper/guardian-crew-dark.png")
    save(wallpaper(images, light=True), ROOT / "wallpaper/guardian-crew-light.png")
    save(wallpaper(images, alternate=True), ROOT / "wallpaper/guardian-crew-alt.png")
    save(icon(images["alpha"]), ROOT / "icon_512.png")
    print("Composed dark/light/alternate 1920x1080 wallpapers and a 512x512 AlphaEffect icon from the supplied avatars.")


if __name__ == "__main__":
    main()
