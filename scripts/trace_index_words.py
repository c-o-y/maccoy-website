#!/usr/bin/env python3
"""Trace the hand-lettered index into fine double-stroke SVG words.

Each pencil ribbon is outlined, so the pair of lines stays a pair.
Specks shorter than a letter serif are dropped.

    python3 scripts/trace_index_words.py
"""

import re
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
NAMES = ("Making", "Writing", "Building", "Now", "About")


def word_bands(gray):
    """Split the specimen on the blank rows between words.

    The cut is the middle of each whitespace valley, so the band keeps the
    i dots, the capital tops, and the g descenders, with the blank paper
    around them. A tight slice through the ink is what clipped v23.
    """
    # Count dark pixels per row. The blank rows between words are true
    # zeros, so this is not smoothed: a wide kernel would close the valleys
    # and glue the five words into one band.
    ink = gray < 185
    row = ink.sum(axis=1)
    active = row > 3
    runs = []
    start = None
    for i, on in enumerate(active):
        if on and start is None:
            start = i
        elif not on and start is not None:
            runs.append([start, i - 1])
            start = None
    if start is not None:
        runs.append([start, len(active) - 1])
    # A faint join in a descender can open a few blank rows inside one word.
    merged = []
    for run in runs:
        if merged and run[0] - merged[-1][1] < 16:
            merged[-1][1] = run[1]
        else:
            merged.append(run)
    if len(merged) != len(NAMES):
        raise SystemExit(f"expected {len(NAMES)} words, found {len(merged)}: {merged}")
    height = gray.shape[0]
    bands = []
    for i, (y0, y1) in enumerate(merged):
        # Cut on the middle of the blank row, so neither word loses its edge.
        if i == 0:
            gap = (merged[1][0] - y1) // 2
            top = max(0, y0 - gap)
        else:
            top = (merged[i - 1][1] + y0) // 2
        if i == len(merged) - 1:
            gap = (y0 - merged[i - 1][1]) // 2
            bot = min(height, y1 + gap + 1)
        else:
            bot = (y1 + merged[i + 1][0]) // 2
        bands.append((NAMES[i], int(top), int(bot)))
    return bands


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


def _curve_bounds(d):
    nums = [float(n) for n in re.findall(r"-?\d+\.?\d*", d)]
    xs, ys = nums[0::2], nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def word_svg(name, strokes):
    # The viewBox is fit to the curves, Bézier handles included, then about
    # a tenth of the box is left empty so a cap never touches the edge.
    drafted = []
    for pts in strokes:
        d = curve_d(pts)
        if d:
            drafted.append((pts, _curve_bounds(d)))
    minx = min(b[0] for _, b in drafted)
    miny = min(b[1] for _, b in drafted)
    maxx = max(b[2] for _, b in drafted)
    maxy = max(b[3] for _, b in drafted)
    content_w, content_h = maxx - minx, maxy - miny
    pad_x = max(8.0, content_w * 0.125)
    pad_y = max(12.0, content_h * 0.125)
    x0, y0 = minx - pad_x, miny - pad_y
    width = content_w + 2 * pad_x
    height = content_h + 2 * pad_y
    shifted = [np.column_stack([p[:, 0] - x0, p[:, 1] - y0]) for p, _ in drafted]
    # Left to right, so the draw-in travels along the word.
    shifted.sort(key=lambda p: float(p[:, 0].min()))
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
    for name, y0, y1 in word_bands(gray):
        print(f"{name}: rows {y0}-{y1}")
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
