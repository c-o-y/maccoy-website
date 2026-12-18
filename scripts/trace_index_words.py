#!/usr/bin/env python3
"""Trace the hand-lettered index into fine double-stroke SVG words.

Each pencil ribbon is outlined, so the pair of lines stays a pair.
Specks shorter than a letter serif are dropped.

    python3 scripts/trace_index_words.py
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes, gaussian_filter, label
from skimage.measure import find_contours

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trace_rooms import curve_d, path_length, rdp

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/source/lettering-index-v23.jpg"
OUT = ROOT / "assets/room/words"
INK = "#141414"

# Rows of the five words in the specimen, top to bottom.
WORDS = [
    ("Making", (140, 255)),
    ("Writing", (338, 455)),
    ("Building", (535, 655)),
    ("Now", (730, 855)),
    ("About", (925, 1055)),
]


def trace_crop(gray):
    """Outline each pencil ribbon so the double line stays a double line."""
    soft = gaussian_filter(gray.astype(np.float32), 0.65)
    ink = soft < 148
    from skimage import morphology
    ink = morphology.remove_small_objects(ink, max_size=14)
    filled = binary_fill_holes(ink)
    holes = filled & ~ink
    labeled, n = label(holes)
    for i in range(1, int(n) + 1):
        region = labeled == i
        if int(region.sum()) <= 10:
            ink[region] = True
    strokes = []
    for curve in find_contours(ink.astype(float), 0.5):
        pts = np.column_stack([curve[:, 1], curve[:, 0]])
        if len(pts) < 8:
            continue
        if np.hypot(*(pts[0] - pts[-1])) < 2.5:
            pts = np.vstack([pts, pts[0]])
        pts = rdp(pts, 1.05)
        if len(pts) < 3 or path_length(pts) < 20:
            continue
        span = max(float(pts[:, 0].max() - pts[:, 0].min()), float(pts[:, 1].max() - pts[:, 1].min()))
        if span < 7:
            continue
        strokes.append(pts)
    return strokes


def word_svg(name, strokes, pad=10):
    xs = np.concatenate([p[:, 0] for p in strokes])
    ys = np.concatenate([p[:, 1] for p in strokes])
    x0, y0 = float(xs.min() - pad), float(ys.min() - pad)
    x1, y1 = float(xs.max() + pad), float(ys.max() + pad)
    shifted = [np.column_stack([p[:, 0] - x0, p[:, 1] - y0]) for p in strokes]
    # Left to right, so the draw-in travels along the word.
    shifted.sort(key=lambda p: float(p[:, 0].min()))
    width, height = x1 - x0, y1 - y0
    lines = [
        f'<svg viewBox="0 0 {width:.1f} {height:.1f}" fill="none" aria-hidden="true">'
    ]
    for pts in shifted:
        d = curve_d(pts)
        if not d:
            continue
        lines.append(
            f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    lines.append("</svg>")
    return "\n".join(lines) + "\n", len(lines) - 2


def main():
    gray = np.array(Image.open(SOURCE).convert("L"))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (y0, y1) in WORDS:
        band = gray[y0:y1]
        ink = band < 168
        cols = np.where(ink.sum(axis=0) > 2)[0]
        if len(cols) == 0:
            raise SystemExit(f"no ink for {name}")
        x0 = max(0, int(cols.min()) - 8)
        x1 = min(gray.shape[1], int(cols.max()) + 9)
        crop = gray[y0:y1, x0:x1]
        strokes = trace_crop(crop)
        svg, count = word_svg(name, strokes)
        dest = OUT / f"{name.lower()}.svg"
        dest.write_text(svg)
        print(f"{name}: {count} strokes -> {dest.name}")


if __name__ == "__main__":
    main()
