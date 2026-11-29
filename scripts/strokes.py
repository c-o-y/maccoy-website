#!/usr/bin/env python3
"""Trace a room photograph into a loose pencil study.

Contours and outlines do most of the work. Hatching is kept only in the
deepest shadows and is capped at about 18 percent of the strokes. Short
texture (knobs, keys, written marks) collapses into a few suggestive marks.
A handful of lines are left open, and a few faint blue construction lines
sit underneath, the way a Renaissance study is laid in.

    python3 scripts/strokes.py SOURCE.svg-out [--preview preview.png]
    python3 scripts/strokes.py --variants assets/room/variants.json
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, label
from skimage import filters, morphology

ROOT = Path(__file__).resolve().parents[1]

# Tuned for a loose study, not a finished engraving.
MIN_CONTOUR = 34  # full-resolution pixels
MAX_HATCH_SHARE = 0.18
RDP_EPS = 2.8
MARK_CELL = 64
MAX_MARKS = 22
GHOSTS = 6
BREAK_CHANCE = 0.4


def kill_paper_rules(rgb):
    """Blank the notebook rules and the red margin so they are not traced."""
    lum = rgb.mean(axis=2)
    h, w, _ = rgb.shape
    out = rgb.copy()
    paper = np.array([249, 248, 244], dtype=np.float32)
    rule = np.zeros(h, dtype=bool)
    for k in range(-1, 28):
        y = int(round(48 + k * 37.25))
        for dy in range(-2, 3):
            yy = y + dy
            if 0 <= yy < h:
                rule[yy] = True
    bluish = rgb[:, :, 2] > rgb[:, :, 0] + 4
    out[rule[:, None] & ((lum > 150) | bluish)] = paper
    red = (rgb[:, :, 0] - rgb[:, :, 2]) > 8
    xs = np.arange(w)
    out[red & (lum > 130) & (xs[None, :] < 100)] = paper
    return out


def rdp(points, eps):
    if len(points) < 3:
        return points
    start = np.asarray(points[0], dtype=np.float64)
    end = np.asarray(points[-1], dtype=np.float64)
    seg = end - start
    span = np.hypot(seg[0], seg[1])
    if span < 1e-6:
        dists = np.hypot(points[:, 0] - start[0], points[:, 1] - start[1])
    else:
        dists = np.abs(seg[0] * (start[1] - points[:, 1]) - seg[1] * (start[0] - points[:, 0])) / span
    idx = int(np.argmax(dists))
    if dists[idx] <= eps:
        return np.vstack([points[0], points[-1]])
    left = rdp(points[: idx + 1], eps)
    right = rdp(points[idx:], eps)
    return np.vstack([left[:-1], right])


def smooth(points, window=5):
    if len(points) < window:
        return points
    kernel = np.ones(window) / window
    pad = window // 2
    x = np.convolve(np.pad(points[:, 0], pad, mode="edge"), kernel, mode="valid")
    y = np.convolve(np.pad(points[:, 1], pad, mode="edge"), kernel, mode="valid")
    return np.column_stack([x, y])


def path_length(points):
    if len(points) < 2:
        return 0.0
    d = np.diff(points, axis=0)
    return float(np.hypot(d[:, 0], d[:, 1]).sum())


def straightness(points):
    length = path_length(points)
    if length < 1:
        return 0.0
    chord = float(np.hypot(*(points[-1] - points[0])))
    return chord / length


def break_open(points, rng):
    """Leave some outlines unfinished, the way a study stops mid-line."""
    if len(points) < 8 or path_length(points) < 90 or rng.random() > BREAK_CHANCE:
        return [points]
    n = len(points)
    a = int(n * rng.uniform(0.34, 0.48))
    b = min(n - 2, a + max(2, int(n * rng.uniform(0.08, 0.18))))
    pieces = [points[:a], points[b:]]
    return [p for p in pieces if len(p) >= 3 and path_length(p) >= 24]


def skeleton_strokes(mask, scale, min_len):
    skel = morphology.skeletonize(mask)
    ys, xs = np.nonzero(skel)
    if len(xs) == 0:
        return []
    pixels = list(zip(xs.tolist(), ys.tolist()))
    pixset = set(pixels)
    nbrs = {}
    for x, y in pixels:
        found = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                q = (x + dx, y + dy)
                if q in pixset:
                    found.append(q)
        nbrs[(x, y)] = found

    def edge_key(a, b):
        return (a, b) if a <= b else (b, a)

    visited = set()
    raw = []

    def walk(start, nxt):
        path = [start, nxt]
        prev, cur = start, nxt
        guard = 0
        while cur not in junctions and len(nbrs[cur]) == 2 and guard < 20000:
            a, b = nbrs[cur][0], nbrs[cur][1]
            nxt = a if b == prev else b
            prev, cur = cur, nxt
            path.append(cur)
            guard += 1
            if cur == start:
                break
        return path

    junctions = {p for p, n in nbrs.items() if len(n) >= 3}
    starts = [p for p, n in nbrs.items() if len(n) == 1]
    starts += [p for p in junctions]
    for origin in starts:
        for n in nbrs[origin]:
            key = edge_key(origin, n)
            if key in visited:
                continue
            path = walk(origin, n)
            for a, b in zip(path, path[1:]):
                visited.add(edge_key(a, b))
            if len(path) >= 4:
                raw.append(path)
    # leftover cycles
    for p, ns in nbrs.items():
        for n in ns:
            key = edge_key(p, n)
            if key in visited:
                continue
            path = walk(p, n)
            for a, b in zip(path, path[1:]):
                visited.add(edge_key(a, b))
            if len(path) >= 4:
                raw.append(path)

    strokes = []
    for path in raw:
        pts = np.array(path, dtype=np.float64) * scale
        pts = smooth(pts, 3)
        pts = rdp(pts, RDP_EPS * 0.85)
        if path_length(pts) >= min_len:
            strokes.append(pts)
    return strokes


def suggestive_marks(short_strokes, rng):
    """Collapse clusters of tiny marks into two or three strokes per cluster."""
    if not short_strokes:
        return []
    cells = {}
    for pts in short_strokes:
        mid = pts[len(pts) // 2]
        key = (int(mid[0] // MARK_CELL), int(mid[1] // MARK_CELL))
        cells.setdefault(key, []).append(pts)
    marks = []
    # densest clusters first: those are knobs, keys, handwriting
    order = sorted(cells.values(), key=len, reverse=True)
    for group in order:
        if len(marks) >= MAX_MARKS:
            break
        if len(group) < 4:
            continue
        group = sorted(group, key=path_length, reverse=True)
        keep = 2 if len(group) < 10 else 3
        for pts in group[:keep]:
            if len(pts) < 2:
                continue
            # a short suggestive dash, not the whole scribble
            a = len(pts) // 5
            b = max(a + 2, (4 * len(pts)) // 5)
            dash = pts[a:b]
            if path_length(dash) >= 8:
                marks.append(rdp(dash, 2.2))
    return marks


def centroid(points):
    return points.mean(axis=0)


def group_of(points, hotspots):
    c = centroid(points)
    for spot in hotspots:
        x, y, w, h = spot["hit"]
        if x <= c[0] <= x + w and y <= c[1] <= y + h:
            return spot["id"]
    return "scene"


def jitter(points, rng, amount=0.55):
    if len(points) == 0:
        return points
    noise = rng.normal(0, amount, points.shape)
    noise[0] *= 0.3
    noise[-1] *= 0.3
    return points + noise


def polyline(points):
    cmds = [f"M {points[0, 0]:.1f} {points[0, 1]:.1f}"]
    for x, y in points[1:]:
        cmds.append(f"L {x:.1f} {y:.1f}")
    return " ".join(cmds)


def shadow_hatch(dark, scale, cap, rng):
    """A few parallel strokes inside the darkest masses, never a texture."""
    labeled, n = label(dark)
    pieces = []
    for i in range(1, n + 1):
        comp = labeled == i
        area = int(comp.sum())
        if area < 70:
            continue
        ys, xs = np.nonzero(comp)
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        span = max(x1 - x0, y1 - y0, 1)
        count = 4 if area < 500 else 6
        h, w = dark.shape
        for k in range(count):
            shift = (k + 1) / (count + 1)
            yy = np.linspace(y0 + (y1 - y0) * shift * 0.15, y0 + (y1 - y0) * (0.2 + shift * 0.75), 28)
            xx = np.linspace(x0, x1, 28)
            bow = np.sin(np.linspace(0, np.pi, 28)) * span * 0.04
            yy = np.clip(yy + bow, 0, h - 1)
            run = []
            for x, y in zip(xx, yy):
                xi, yi = int(x), int(y)
                if 0 <= xi < w and comp[yi, xi]:
                    run.append((x, y))
                elif len(run) >= 5:
                    pieces.append(np.array(run, dtype=np.float64) * scale)
                    run = []
                else:
                    run = []
            if len(run) >= 5:
                pieces.append(np.array(run, dtype=np.float64) * scale)
    pieces = [rdp(smooth(p, 3), 2.4) for p in pieces if path_length(p) >= 18]
    rng.shuffle(pieces)
    return pieces[:cap]


def trace_room(source, hotspots, width, height, seed=11):
    rng = np.random.default_rng(seed)
    rgb = np.array(Image.open(source).convert("RGB")).astype(np.float32)
    rgb = kill_paper_rules(rgb)
    full_h, full_w, _ = rgb.shape
    target_w = 760
    scale_down = target_w / full_w
    small = Image.fromarray(rgb.astype(np.uint8)).resize(
        (target_w, int(round(full_h * scale_down))), Image.Resampling.BOX
    )
    lum = np.array(small).astype(np.float32).mean(axis=2)
    scale = full_w / target_w

    blur = gaussian_filter(lum, 1.15)
    mag = filters.sobel(blur)
    edge = mag > np.percentile(mag, 90)
    edge = morphology.remove_small_objects(edge, max_size=14)
    edge = morphology.skeletonize(edge)
    raw = skeleton_strokes(edge, scale, MIN_CONTOUR)

    ghosts = []
    for pts in sorted(raw, key=path_length, reverse=True):
        if len(ghosts) >= GHOSTS:
            break
        if path_length(pts) < 120 or straightness(pts) < 0.9:
            continue
        delta = pts[-1] - pts[0]
        angle = abs(np.degrees(np.arctan2(delta[1], delta[0]))) % 180
        near_axis = angle < 10 or angle > 170 or abs(angle - 90) < 10
        if not near_axis:
            continue
        ghosts.append(np.vstack([pts[0] - delta * 0.03, pts[-1] + delta * 0.03]))

    contours = []
    for pts in raw:
        for piece in break_open(pts, rng):
            piece = rdp(piece, RDP_EPS)
            if path_length(piece) >= MIN_CONTOUR * 0.7:
                contours.append(piece)

    ink = lum < 145
    ink = morphology.remove_small_objects(ink, max_size=20)
    # Radius of the original ink, in full-resolution pixels, for stroke width.
    thickness = distance_transform_edt(ink) * scale * 1.7

    def stroke_width(pts, fallback):
        mid = pts[len(pts) // 2] / scale
        x = int(np.clip(mid[0], 0, thickness.shape[1] - 1))
        y = int(np.clip(mid[1], 0, thickness.shape[0] - 1))
        return float(np.clip(thickness[y, x], 0.55, 2.3)) if thickness[y, x] > 0.4 else fallback

    detail = morphology.skeletonize(ink) & ~morphology.dilation(edge, morphology.disk(2))
    shorts = [s for s in skeleton_strokes(detail, scale, 8) if 10 <= path_length(s) < MIN_CONTOUR]
    marks = suggestive_marks(shorts, rng)

    dark = gaussian_filter(lum, 1.1) < 68
    dark = morphology.opening(dark, morphology.disk(1))
    dark = morphology.remove_small_objects(dark, max_size=40)
    budget = len(contours) + len(marks)
    hatch_cap = int(round(MAX_HATCH_SHARE * budget / (1 - MAX_HATCH_SHARE)))
    hatches = shadow_hatch(dark, scale, max(0, hatch_cap), rng)

    strokes = []
    for pts in ghosts:
        strokes.append(("ghost", "scene", 0.5, jitter(pts, rng, 0.2)))
    order_names = ["making", "writing", "now", "building", "about", "scene"]
    grouped = {name: [] for name in order_names}
    for pts in contours:
        grouped.setdefault(group_of(pts, hotspots), []).append(pts)
    for name in order_names:
        for pts in sorted(grouped.get(name, []), key=path_length, reverse=True):
            strokes.append(("contour", name, stroke_width(pts, 1.25), jitter(pts, rng, 0.4)))
    for pts in marks:
        strokes.append(("mark", group_of(pts, hotspots), stroke_width(pts, 0.75), jitter(pts, rng, 0.25)))
    # Darker hatching last, so the shadow goes down after the outline.
    def darkness(pts):
        mid = pts[len(pts) // 2] / scale
        x = int(np.clip(mid[0], 0, lum.shape[1] - 1))
        y = int(np.clip(mid[1], 0, lum.shape[0] - 1))
        return lum[y, x]

    for pts in sorted(hatches, key=darkness, reverse=True):
        kind = "hatch"
        strokes.append((kind, group_of(pts, hotspots), stroke_width(pts, 0.65), jitter(pts, rng, 0.3)))

    counts = {}
    for kind, _, _, _ in strokes:
        counts[kind] = counts.get(kind, 0) + 1
    return strokes, counts, (full_w, full_h)


def write_svg(strokes, size, dest):
    w, h = size
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" class="room-strokes" aria-hidden="true">',
        '<defs><filter id="pencil" x="-2%" y="-2%" width="104%" height="104%">',
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="4" result="n"/>',
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="0.45" xChannelSelector="R" yChannelSelector="G"/>',
        "</filter></defs>",
        '<g filter="url(#pencil)">',
    ]
    for i, (kind, group, width, pts) in enumerate(strokes):
        d = polyline(pts)
        lines.append(
            f'<path data-order="{i}" data-kind="{kind}" data-group="{group}" '
            f'd="{d}" stroke-width="{width:.2f}"/>'
        )
    lines.append("</g></svg>")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines))
    return dest


def write_preview(strokes, size, dest):
    w, h = size
    im = Image.new("RGB", (w, h), (228, 227, 224))
    draw = ImageDraw.Draw(im)
    colors = {
        "ghost": (60, 90, 134),
        "contour": (43, 43, 43),
        "mark": (43, 43, 43),
        "hatch": (70, 70, 70),
    }
    for kind, _, width, pts in strokes:
        if len(pts) < 2:
            continue
        xy = [tuple(p) for p in pts]
        fill = colors[kind]
        draw.line(xy, fill=fill, width=max(1, int(round(width))))
    im.resize((1100, int(1100 * h / w)), Image.Resampling.LANCZOS).save(dest, quality=82)


def load_variants(path):
    data = json.loads(Path(path).read_text())
    return data["variants"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", help="Room image, unless --variants is set")
    parser.add_argument("dest", nargs="?", help="Output SVG")
    parser.add_argument("--preview")
    parser.add_argument("--variants", help="Trace every variant that has a source image")
    parser.add_argument("--hotspots", help="JSON file of hotspots for a single image")
    args = parser.parse_args()

    if args.variants:
        for variant in load_variants(args.variants):
            source = variant.get("source")
            if not source:
                continue
            src = ROOT / source
            if not src.exists():
                print("skip missing", source)
                continue
            dest = ROOT / variant["strokes"]
            strokes, counts, size = trace_room(src, variant["hotspots"], variant["width"], variant["height"])
            write_svg(strokes, size, dest)
            preview = Path("/tmp") / f"{variant['id']}-strokes.jpg"
            write_preview(strokes, size, preview)
            total = sum(counts.values())
            hatch = counts.get("hatch", 0)
            share = hatch / total if total else 0
            print(f"{variant['id']}: {counts} hatch {share:.0%} -> {dest.relative_to(ROOT)}")
        return

    hotspots = []
    if args.hotspots:
        hotspots = json.loads(Path(args.hotspots).read_text())
    strokes, counts, size = trace_room(args.source, hotspots, 0, 0)
    write_svg(strokes, size, args.dest)
    if args.preview:
        write_preview(strokes, size, args.preview)
    total = sum(counts.values())
    print(counts, f"hatch {counts.get('hatch', 0) / total:.0%}" if total else "empty")


if __name__ == "__main__":
    main()
