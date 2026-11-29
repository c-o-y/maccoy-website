#!/usr/bin/env python3
"""Knock each room onto the grey theme, fit the painting into its frame, and write a line layer."""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter

ROOT = Path(__file__).resolve().parents[1]
PAINT = ROOT / "assets/about/painting.webp"
OUT = ROOT / "assets/room"

# Inner opening of the carved frame, in source pixels: x, y, w, h.
# Expanded a few pixels so the painting tucks under the border.
FRAMES = {
    "study": (1044, 78, 146, 136),
    "window": (1044, 78, 144, 132),
    "loft": (86, 74, 156, 142),
    "corner": (724, 62, 90, 132),
    "attic": (426, 66, 122, 164),
}
HATCHED = {"corner", "attic"}


def kill_rules(rgb):
    """Drop notebook rules and the red margin before the paper is knocked out."""
    lum = rgb.mean(axis=2)
    h, w, _ = rgb.shape
    paper = np.array([249, 248, 244], dtype=np.float32)
    rule = np.zeros(h, dtype=bool)
    for k in range(-1, 28):
        y = int(round(48 + k * 37.25))
        for dy in range(-2, 3):
            yy = y + dy
            if 0 <= yy < h:
                rule[yy] = True
    bluish = rgb[:, :, 2] > rgb[:, :, 0] + 4
    rgb = rgb.copy()
    rgb[rule[:, None] & ((lum > 150) | bluish)] = paper
    red = (rgb[:, :, 0] - rgb[:, :, 2]) > 8
    xs = np.arange(w)
    rgb[red & (lum > 130) & (xs[None, :] < 110)] = paper
    return rgb


def knockout(rgb, hatched):
    lum = rgb.mean(axis=2)
    local = maximum_filter(lum, size=23 if hatched else 17)
    delta = local - lum
    gain = 8.0 if hatched else 5.2
    floor = 11 if hatched else 14
    alpha = np.clip(delta * gain, 0, 255)
    alpha[delta < floor] = 0
    alpha[lum > 238] = 0
    return alpha


def paste_painting(rgb, alpha, frame):
    x, y, w, h = frame
    paint = Image.open(PAINT).convert("RGB")
    pw, ph = paint.size
    scale = max(w / pw, h / ph)
    nw, nh = int(pw * scale) + 2, int(ph * scale) + 2
    paint = paint.resize((nw, nh), Image.Resampling.LANCZOS)
    left, top = (nw - w) // 2, (nh - h) // 2
    crop = np.array(paint.crop((left, top, left + w, top + h)))
    rgb[y : y + h, x : x + w] = crop
    alpha[y : y + h, x : x + w] = 255
    return rgb, alpha


def line_layer(rgb, alpha, frame):
    lum = rgb.mean(axis=2)
    gy = np.zeros_like(lum)
    gx = np.zeros_like(lum)
    gy[1:-1] = np.abs(lum[2:] - lum[:-2])
    gx[:, 1:-1] = np.abs(lum[:, 2:] - lum[:, :-2])
    mag = np.hypot(gx, gy)
    line_a = np.clip((mag - 28) * 3.6, 0, 255)
    line_a = np.maximum(line_a, np.clip((88 - lum) * 6.0, 0, 255))
    line_a[alpha < 18] = 0
    x, y, w, h = frame
    line_a[y : y + h, x : x + w] = 0
    ink = np.full_like(rgb, 43)
    return np.dstack([ink, line_a]).astype(np.uint8)


def quantize_alpha(image, step):
    arr = np.array(image)
    a = arr[:, :, 3].astype(np.float32)
    q = np.clip(np.round(a / step) * step, 0, 255)
    q[a >= 250] = 255
    arr[:, :, 3] = q.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def save_webp(image, path, limit=390_000):
    path = Path(path)
    for quality in (78, 72, 66, 60, 54):
        image.save(path, "WEBP", quality=quality, method=6)
        if path.stat().st_size <= limit:
            break
    return path.stat().st_size


def process(name, source):
    rgb = np.array(Image.open(source).convert("RGB")).astype(np.float32)
    if name not in HATCHED:
        rgb = kill_rules(rgb)
    alpha = knockout(rgb, name in HATCHED)
    frame = FRAMES[name]
    rgb, alpha = paste_painting(rgb, alpha, frame)
    shade = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    lines = line_layer(rgb, alpha, frame)
    shade_path = OUT / f"{name}.webp"
    line_path = OUT / f"{name}-lines.webp"
    shade_im = Image.fromarray(shade, "RGBA")
    line_im = Image.fromarray(lines, "RGBA")
    if name in HATCHED:
        shade_im = quantize_alpha(shade_im, 16)
        line_im = quantize_alpha(line_im, 24)
    sb = save_webp(shade_im, shade_path)
    lb = save_webp(line_im, line_path, limit=250_000)
    # preview on the page grey
    grey = np.zeros_like(rgb)
    grey[:] = (228, 227, 224)
    a = (alpha / 255.0)[..., None]
    comp = grey * (1 - a) + np.clip(rgb, 0, 255) * a
    preview = Image.fromarray(comp.astype(np.uint8)).resize((960, 540), Image.Resampling.LANCZOS)
    preview.save(f"/tmp/room-{name}.jpg", quality=80)
    print(f"{name}: shade {sb} lines {lb}")


if __name__ == "__main__":
    sources = {
        "study": OUT / "sources/study.jpg",
        "window": ROOT / "assets/room/sources/window.jpg",
        "loft": ROOT / "assets/room/sources/loft.jpg",
        "corner": ROOT / "assets/room/sources/corner.jpg",
        "attic": ROOT / "assets/room/sources/attic.jpg",
    }
    import sys
    wanted = sys.argv[1:] or list(sources)
    for name in wanted:
        process(name, sources[name])
