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
from skimage.measure import find_contours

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
        if path_length(pts) >= min_len:
            strokes.append(pts)
    return strokes


def _unit(v):
    n = float(np.hypot(v[0], v[1]))
    if n < 1e-6:
        return np.array([1.0, 0.0])
    return np.asarray(v, dtype=np.float64) / n


def _angle(a, b):
    d = float(np.clip(np.dot(_unit(a), _unit(b)), -1, 1))
    return float(np.degrees(np.arccos(d)))


def join_strokes(strokes, gap=12, max_ang=25):
    """Chain segments that nearly touch and head the same way into one gesture."""
    items = [np.asarray(s, dtype=np.float64) for s in strokes if len(s) >= 2]
    cell = gap
    while len(items) > 1:
        ends = []
        buckets = {}
        for i, pts in enumerate(items):
            for flip in (False, True):
                A = pts[::-1] if flip else pts
                tip = A[-1]
                key = (int(tip[0] // cell), int(tip[1] // cell))
                ends.append((i, flip, tip, A[-1] - A[max(0, len(A) - 4)]))
                buckets.setdefault(key, []).append(len(ends) - 1)
        best = None
        for ei, (i, fi, tip, da) in enumerate(ends):
            gx, gy = int(tip[0] // cell), int(tip[1] // cell)
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    for ej in buckets.get((gx + ox, gy + oy), ()):
                        j, fj, other, db = ends[ej]
                        if i == j:
                            continue
                        dist = float(np.hypot(*(tip - other)))
                        # The two tips head into the join, so their directions oppose.
                        if dist > gap or _angle(da, -db) > max_ang:
                            continue
                        # ends store the tip we would connect, so both are "ends".
                        # Connecting two ends means one stroke is flipped relative to the stored flip.
                        if best is None or dist < best[0]:
                            best = (dist, i, fi, j, fj)
        if best is None:
            break
        _, i, fi, j, fj = best
        # fi means items[i] was reversed to put this tip at the end.
        # The other tip is also an end, so reverse j as stored, then reverse the whole
        # second stroke so its tip becomes the start.
        A = items[i][::-1] if fi else items[i]
        B = items[j][::-1] if fj else items[j]
        B = B[::-1]
        merged = np.vstack([A, B[1:]]) if np.hypot(*(A[-1] - B[0])) < 1.5 else np.vstack([A, B])
        for k in sorted((i, j), reverse=True):
            items.pop(k)
        items.append(merged)
    return items


def resample(pts, step=8.0):
    pts = np.asarray(pts, dtype=np.float64)
    if len(pts) < 2:
        return pts
    seg = np.hypot(*(np.diff(pts, axis=0).T))
    dist = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(dist[-1])
    if total < step * 1.5:
        return pts
    samples = np.arange(0, total, step)
    if total - samples[-1] > step * 0.35:
        samples = np.append(samples, total)
    else:
        samples[-1] = total
    return np.column_stack([
        np.interp(samples, dist, pts[:, 0]),
        np.interp(samples, dist, pts[:, 1]),
    ])


def curvature_noise(points):
    """Heading change per 10px. A corner or a circle stays low; a scribble does not."""
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 4:
        return 0.0
    delta = np.diff(pts, axis=0)
    seg = np.hypot(delta[:, 0], delta[:, 1])
    good = seg > 2.0
    if int(good.sum()) < 3:
        return 0.0
    ang = np.arctan2(delta[good, 1], delta[good, 0])
    turn = np.diff(ang)
    turn = (turn + np.pi) % (2 * np.pi) - np.pi
    return float(np.degrees(np.abs(turn)).sum() / max(path_length(pts) / 10.0, 1.0))


def calm(points, window=9, eps=5.2):
    """Fewer points, and a wider tolerance, so an edge is one smooth gesture."""
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 3:
        return pts
    return rdp(smooth(pts, window), eps)


def ribbon_and_curve(pts, max_w, faithful=False):
    """Smooth cubic through the gesture, plus a tapered filled outline."""
    length = path_length(np.asarray(pts, dtype=np.float64))
    if faithful:
        # Hand-authored strokes stay close to the points that were drawn.
        step = max(2.0, length / 12.0)
        window = 3
    else:
        step = 12.0 if length > 80 else max(4.5, length / 5.5)
        window = 9
    samples = resample(smooth(pts, window), step)
    if len(samples) < 2:
        return None
    if len(samples) == 2:
        samples = np.vstack([samples[0], (samples[0] + samples[1]) / 2, samples[1]])
    p = np.vstack([samples[0], samples, samples[-1]])
    cubics = []
    dense = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        b1 = p1 + (p2 - p0) / 6.0
        b2 = p2 - (p3 - p1) / 6.0
        cubics.append((p1, b1, b2, p2))
        for t in np.linspace(0, 1, 6, endpoint=False):
            u = 1 - t
            dense.append(u ** 3 * p1 + 3 * u ** 2 * t * b1 + 3 * u * t ** 2 * b2 + t ** 3 * p2)
    dense.append(samples[-1])
    dense = np.asarray(dense)
    left, right = [], []
    n = len(dense)
    for i, point in enumerate(dense):
        t = i / max(n - 1, 1)
        width = max_w * (0.16 + 0.84 * np.sin(np.pi * t) ** 0.72)
        if i == 0:
            tang = dense[1] - dense[0]
        elif i == n - 1:
            tang = dense[-1] - dense[-2]
        else:
            tang = dense[i + 1] - dense[i - 1]
        tang = _unit(tang)
        normal = np.array([-tang[1], tang[0]])
        left.append(point + normal * (width / 2))
        right.append(point - normal * (width / 2))
    left = np.asarray(left)
    right = np.asarray(right)
    if not faithful and len(left) > 7:
        left = smooth(left, 5)
        right = smooth(right, 5)
    outline = np.vstack([left, right[::-1]])
    return cubics, outline


def curve_d(cubics):
    p0 = cubics[0][0]
    cmds = [f"M {p0[0]:.1f} {p0[1]:.1f}"]
    for _, b1, b2, b3 in cubics:
        cmds.append(f"C {b1[0]:.1f} {b1[1]:.1f} {b2[0]:.1f} {b2[1]:.1f} {b3[0]:.1f} {b3[1]:.1f}")
    return " ".join(cmds)


def outline_d(poly):
    cmds = [f"M {poly[0, 0]:.1f} {poly[0, 1]:.1f}"]
    cmds.extend(f"L {x:.1f} {y:.1f}" for x, y in poly[1:])
    cmds.append("Z")
    return " ".join(cmds)


def hits_hotspot(pts, hotspots, pad=28):
    c = centroid(pts)
    for spot in hotspots:
        x, y, w, h = spot["hit"]
        if x - pad <= c[0] <= x + w + pad and y - pad <= c[1] <= y + h + pad:
            return True
    return False


def object_silhouettes(lum, scale, hotspots, level=190):
    """A readable outline for each solid thing inside a portal."""
    ink = gaussian_filter(lum, 0.5) < level
    labeled, n = label(ink)
    kept = []
    for spot in hotspots:
        x, y, w, h = spot["hit"]
        found = []
        for i in range(1, n + 1):
            ys, xs = np.nonzero(labeled == i)
            if len(xs) < 28:
                continue
            if not (x / scale <= xs.mean() <= (x + w) / scale and y / scale <= ys.mean() <= (y + h) / scale):
                continue
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            if y1 - y0 < 3 or x1 - x0 < 3:
                continue
            crop = np.zeros((y1 - y0, x1 - x0), dtype=float)
            crop[ys - y0, xs - x0] = 1
            curves = find_contours(crop, 0.5)
            if not curves:
                continue
            curve = max(curves, key=len)
            outer = np.column_stack([curve[:, 1] + x0, curve[:, 0] + y0]) * scale
            perim = max(path_length(outer) / scale, 1)
            circ = 4 * np.pi * len(xs) / (perim * perim)
            filled = len(xs) / perim > 2.0
            if filled or circ > 0.28:
                pts = outer
            else:
                bits = skeleton_strokes(crop.astype(bool), 1.0, 12)
                if not bits:
                    continue
                pts = max(bits, key=path_length)
                pts = np.column_stack([pts[:, 0] + x0, pts[:, 1] + y0]) * scale
            if len(pts) > 24:
                cut = max(3, len(pts) // 16)
                pts = pts[cut:-cut]
            if path_length(pts) >= 30:
                found.append(pts)
        found.sort(key=path_length, reverse=True)
        for pts in found[:7]:
            kept.append((spot["id"], smooth(pts, 5)))
    # Dark compact things: turntables, a camera, a bowl. Their silhouette is the outline.
    dark = gaussian_filter(lum, 0.8) < 72
    labeled, n = label(dark)
    for spot in hotspots:
        x, y, w, h = spot["hit"]
        blobs = []
        for i in range(1, n + 1):
            ys, xs = np.nonzero(labeled == i)
            if not (28 <= len(xs) <= 900):
                continue
            if not (x / scale <= xs.mean() <= (x + w) / scale and y / scale <= ys.mean() <= (y + h) / scale):
                continue
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            if y1 - y0 < 4 or x1 - x0 < 4:
                continue
            crop = np.zeros((y1 - y0, x1 - x0), dtype=float)
            crop[ys - y0, xs - x0] = 1
            curves = find_contours(crop, 0.5)
            if not curves:
                continue
            curve = max(curves, key=len)
            pts = np.column_stack([curve[:, 1] + x0, curve[:, 0] + y0]) * scale
            perim = max(path_length(pts) / scale, 1)
            circ = 4 * np.pi * len(xs) / (perim * perim)
            if circ < 0.22 or path_length(pts) < 28:
                continue
            if len(pts) > 20:
                cut = max(2, len(pts) // 18)
                pts = pts[cut:-cut]
            blobs.append(pts)
        blobs.sort(key=path_length, reverse=True)
        for pts in blobs[:4]:
            kept.append((spot["id"], smooth(pts, 3)))
    return kept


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


def longest_closed(lum, scale, hotspots):
    """The main closed silhouette inside each portal, kept even when it is short."""
    blur = gaussian_filter(lum, 0.7)
    mag = filters.sobel(blur)
    h, w = lum.shape
    kept = []
    for spot in hotspots:
        x, y, bw, bh = spot["hit"]
        x0 = int(np.clip(x / scale, 0, w - 2))
        y0 = int(np.clip(y / scale, 0, h - 2))
        x1 = int(np.clip((x + bw) / scale, x0 + 2, w))
        y1 = int(np.clip((y + bh) / scale, y0 + 2, h))
        crop = mag[y0:y1, x0:x1]
        if crop.size < 16:
            continue
        edge = crop > np.percentile(crop, 87)
        edge = morphology.closing(edge, morphology.disk(1))
        curves = find_contours(edge.astype(float), 0.5)
        closed = []
        for curve in curves:
            if len(curve) < 16:
                continue
            gap = np.hypot(curve[0, 1] - curve[-1, 1], curve[0, 0] - curve[-1, 0])
            if gap > 7:
                continue
            xs, ys = curve[:, 1], curve[:, 0]
            span_w, span_h = float(xs.max() - xs.min()), float(ys.max() - ys.min())
            if span_w < 14 or span_h < 10:
                continue
            if span_w > 0.94 * (x1 - x0) and span_h > 0.94 * (y1 - y0):
                continue
            step = max(1, len(curve) // 90)
            pts = np.column_stack([xs[::step] + x0, ys[::step] + y0]) * scale
            if path_length(pts) >= 36:
                closed.append(pts)
        closed.sort(key=path_length, reverse=True)
        for pts in closed[:1]:
            pts = calm(pts, 7, 6.0)
            if path_length(pts) >= 40 and curvature_noise(pts) <= 42:
                kept.append((spot["id"], pts))
    return kept


def _ellipse(cx, cy, rx, ry, n=26, wobble=1.3, phase=0.3):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x = cx + rx * np.cos(t) + wobble * np.sin(2 * t + phase)
    y = cy + ry * np.sin(t) + wobble * 0.55 * np.cos(3 * t + phase)
    return np.column_stack([x, y])


def emphasis_outlines(variant_id):
    """A few drawn silhouettes the edge pass loses on the ink study."""
    if variant_id != "ink":
        return []
    vase = np.array(
        [[158, 376], [146, 348], [154, 320], [172, 304], [192, 314], [198, 350], [186, 378]],
        dtype=np.float64,
    )
    camera = np.array(
        [[414, 376], [468, 370], [506, 384], [508, 430], [452, 442], [410, 424], [408, 392]],
        dtype=np.float64,
    )
    board = np.array(
        [[684, 144], [810, 136], [932, 148], [926, 228], [916, 304], [760, 310], [686, 292], [676, 200]],
        dtype=np.float64,
    )
    return [
        ("making", _ellipse(124, 376, 52, 15, phase=0.2)),
        ("making", _ellipse(390, 366, 50, 14, phase=1.0)),
        ("making", vase),
        ("making", camera),
        ("making", _ellipse(456, 408, 13, 11, n=16, wobble=0.5, phase=0.6)),
        ("now", board),
    ]


def _oval(cx, cy, rx, ry, n=18):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return [(cx + rx * np.cos(a), cy + ry * np.sin(a)) for a in t]


# Hand-drawn study of the painting, in a 0–100 box. Strokes stay separate so
# the hat, coat, legs, dog and trees cannot close up into a face.
PICTURE = [
    ("picture", 0.8, [(2, 24), (98, 22)]),
    ("picture", 0.75, [(14, 24), (13, 3)]),
    ("picture", 0.55, [(13, 8), (4, 4)]),
    ("picture", 0.55, [(13, 11), (23, 5)]),
    ("picture", 0.7, [(74, 23), (75, 11)]),
    ("picture", 0.5, [(75, 14), (82, 9)]),
    ("picture", 0.75, [(88, 24), (89, 4)]),
    ("picture", 0.55, [(89, 10), (80, 5)]),
    ("picture", 0.55, [(89, 9), (97, 4)]),
    ("picture", 0.75, [(6, 98), (36, 78)]),
    ("picture", 0.75, [(94, 98), (66, 80)]),
    ("picture", 1.15, [(36, 72), (34, 54), (38, 42), (50, 39), (62, 42), (66, 54), (64, 72)]),
    ("picture", 0.95, [(44, 72), (40, 97)]),
    ("picture", 0.95, [(56, 72), (60, 97)]),
    ("picture", 0.9, [(30, 64), (16, 60), (8, 56), (5, 62), (12, 68), (26, 70)]),
    ("picture", 0.55, [(12, 68), (11, 80)]),
    ("picture", 0.55, [(22, 69), (23, 81)]),
    ("picture", 0.5, [(28, 66), (34, 58)]),
    ("picture-blue", 1.2, _oval(50, 40, 15, 3.6, 22)),
    ("picture-blue", 0.95, _oval(50, 34.5, 6, 3.6, 16)),
    ("hatch", 0.4, [(16, 90), (28, 94)]),
    ("hatch", 0.4, [(72, 92), (84, 96)]),
]


def picture_strokes(frame):
    """Scale the hand-drawn study so it fills the frame opening."""
    if not frame or len(frame) != 4:
        return []
    x, y, w, h = frame
    inset = 0.07
    ox, oy = x + w * inset, y + h * inset
    sw, sh = w * (1 - 2 * inset), h * (1 - 2 * inset)
    base = max(0.65, min(sw, sh) / 62.0)
    strokes = []
    for kind, scale, pts in PICTURE:
        arr = np.asarray(pts, dtype=np.float64)
        mapped = np.column_stack([ox + arr[:, 0] / 100.0 * sw, oy + arr[:, 1] / 100.0 * sh])
        strokes.append((kind, "about", base * scale, mapped))
    return strokes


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


def trace_room(source, hotspots, width, height, seed=11, frame=None, variant_id=""):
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

    # A hatched wall would otherwise become a field of strokes. Keep only its strong edges.
    busy = ((lum > 80) & (lum < 200)).mean() > 0.3
    blur = gaussian_filter(lum, 1.15)
    mag = filters.sobel(blur)
    edge = mag > np.percentile(mag, 93.5 if busy else 90)
    edge = morphology.remove_small_objects(edge, max_size=14)
    edge = morphology.skeletonize(edge)
    raw = join_strokes(skeleton_strokes(edge, scale, 14), gap=16, max_ang=28)
    kept_raw = []
    for pts in raw:
        pts = calm(pts, 9, 5.4)
        if path_length(pts) < 40 or curvature_noise(pts) > 34:
            continue
        kept_raw.append(pts)
    raw = kept_raw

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
        if path_length(pts) < 70 and not hits_hotspot(pts, hotspots):
            continue
        if path_length(pts) >= 44:
            contours.append(pts)
    for group, pts in object_silhouettes(lum, scale, hotspots, 100 if busy else 190):
        pts = calm(pts, 7, 4.8)
        if path_length(pts) >= 36 and curvature_noise(pts) <= 46:
            contours.append(pts)
    for group, pts in longest_closed(lum, scale, hotspots):
        contours.append(pts)
    emphasis = emphasis_outlines(variant_id)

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
            strokes.append(("contour", name, stroke_width(pts, 1.15), jitter(pts, rng, 0.12)))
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
    for group, pts in emphasis:
        strokes.append(("contour", group, 1.7, pts))
    # The painting is drawn last, after the frame and the rest of the room.
    strokes.extend(picture_strokes(frame))

    counts = {}
    for kind, _, _, _ in strokes:
        counts[kind] = counts.get(kind, 0) + 1
    return strokes, counts, (full_w, full_h)


def write_svg(strokes, size, dest):
    w, h = size
    masks = []
    ribbons = []
    colors = {
        "ghost": ("#3c5a86", 0.30),
        "contour": ("#2b2b2b", 0.9),
        "mark": ("#2b2b2b", 0.72),
        "hatch": ("#2b2b2b", 0.55),
        "picture": ("#2b2b2b", 0.88),
        "picture-blue": ("#3c5a86", 0.78),
        "line": ("#2b2b2b", 0.9),
        "detail": ("#2b2b2b", 0.82),
    }
    for i, (kind, group, width, pts) in enumerate(strokes):
        faithful = str(kind).startswith("picture") or kind in ("line", "detail")
        fitted = ribbon_and_curve(pts, max(width, 0.9 if faithful else (1.05 if kind == "contour" else 0.75)), faithful)
        if not fitted:
            continue
        cubics, outline = fitted
        masks.append(
            f'<mask id="s{i}" maskUnits="userSpaceOnUse">'
            f'<path class="reveal" data-order="{i}" d="{curve_d(cubics)}" '
            f'fill="none" stroke="#fff" stroke-width="{max(width, 1.2) + 6:.1f}" stroke-linecap="round"/>'
            f"</mask>"
        )
        fill, opacity = colors.get(kind, colors["contour"])
        opacity = min(0.95, opacity + (0.04 if i % 3 == 0 else 0))
        ribbons.append(
            f'<path class="ribbon" data-order="{i}" data-kind="{kind}" data-group="{group}" '
            f'd="{outline_d(outline)}" fill="{fill}" fill-opacity="{opacity:.2f}" mask="url(#s{i})"/>'
        )
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" class="room-strokes" aria-hidden="true">',
        "<defs>",
        '<filter id="pencil" x="-3%" y="-3%" width="106%" height="106%">',
        '<feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="4" result="n"/>',
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="0.18" xChannelSelector="R" yChannelSelector="G"/>',
        "</filter>",
        *masks,
        "</defs>",
        '<g filter="url(#pencil)">',
        *ribbons,
        "</g></svg>",
    ]
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(body))
    return dest


def write_preview(strokes, size, dest):
    w, h = size
    im = Image.new("RGB", (w, h), (228, 227, 224))
    draw = ImageDraw.Draw(im)
    colors = {
        "ghost": (90, 110, 145),
        "contour": (43, 43, 43),
        "mark": (55, 55, 55),
        "hatch": (90, 90, 90),
        "picture": (43, 43, 43),
        "picture-blue": (60, 90, 134),
        "line": (43, 43, 43),
        "detail": (55, 55, 55),
    }
    for kind, _, width, pts in strokes:
        faithful = str(kind).startswith("picture") or kind in ("line", "detail")
        fitted = ribbon_and_curve(pts, max(width, 0.9 if faithful else (1.05 if kind == "contour" else 0.75)), faithful)
        if not fitted:
            continue
        _, outline = fitted
        draw.polygon([tuple(p) for p in outline], fill=colors.get(kind, (43, 43, 43)))
    im.resize((1100, int(1100 * h / w)), Image.Resampling.LANCZOS).save(dest, quality=82)


def load_variants(path):
    data = json.loads(Path(path).read_text())
    return data["variants"]


def _region(pt, hotspots):
    for spot in hotspots:
        x, y, w, h = spot["hit"]
        if x <= pt[0] <= x + w and y <= pt[1] <= y + h:
            return spot["id"]
    return "scene"


def _split_regions(pts, hotspots):
    """Cut a stroke where it crosses from one hotspot into another."""
    if len(pts) < 2:
        return []
    parts = []
    current = [pts[0]]
    current_region = _region(pts[0], hotspots)
    for point in pts[1:]:
        region = _region(point, hotspots)
        if region != current_region:
            if len(current) >= 2:
                parts.append((current_region, np.asarray(current, dtype=np.float64)))
            current = [point]
            current_region = region
        else:
            current.append(point)
    if len(current) >= 2:
        parts.append((current_region, np.asarray(current, dtype=np.float64)))
    return parts


def _trace_ink(source, min_len=8):
    """Centerlines of clean black line art. No long-gesture merging."""
    rgb = np.array(Image.open(source).convert("L"))
    ink = rgb < 150
    ink = morphology.remove_small_objects(ink, max_size=6)
    skel = morphology.skeletonize(ink)
    raw = skeleton_strokes(skel, 1.0, min_len)
    return raw, rgb.shape[1], rgb.shape[0]


def _hat_mask(source):
    """The filled hat is the one solid black shape in the painting."""
    rgb = np.array(Image.open(source).convert("L"))
    ink = morphology.opening(rgb < 40, morphology.disk(3))
    labeled, n = label(ink)
    best = None
    for i in range(1, n + 1):
        ys, xs = np.nonzero(labeled == i)
        area = len(xs)
        if area < 120:
            continue
        bw = int(xs.max() - xs.min()) + 1
        bh = int(ys.max() - ys.min()) + 1
        solidity = area / max(bw * bh, 1)
        if solidity < 0.45:
            continue
        if best is None or area > best[0]:
            best = (area, i)
    if best is None:
        return np.zeros(rgb.shape, dtype=bool)
    return morphology.dilation(labeled == best[1], morphology.disk(3))


def _fit_into(pts, bounds, frame, inset=0.1):
    x0, y0, x1, y1 = bounds
    fx, fy, fw, fh = frame
    aw, ah = fw * (1 - 2 * inset), fh * (1 - 2 * inset)
    sw, sh = max(x1 - x0, 1), max(y1 - y0, 1)
    scale = min(aw / sw, ah / sh)
    ox = fx + fw * inset + (aw - sw * scale) / 2
    oy = fy + fh * inset + (ah - sh * scale) / 2
    return np.column_stack([
        ox + (pts[:, 0] - x0) * scale,
        oy + (pts[:, 1] - y0) * scale,
    ])


def _painting_strokes(frame):
    """Trace the gestural painting and fit it inside the frame opening."""
    src = ROOT / "assets/room/sources/lineart-painting.jpg"
    if not src.exists() or not frame:
        return []
    raw, _, _ = _trace_ink(src, 6)
    hat = _hat_mask(src)
    curves = find_contours(hat.astype(float), 0.5) if hat.any() else []
    hat_pts = None
    if curves:
        curve = max(curves, key=len)
        hat_pts = np.column_stack([curve[:, 1], curve[:, 0]])
        step = max(1, len(hat_pts) // 36)
        hat_pts = hat_pts[::step]
    mild = []
    for pts in raw:
        mid = pts[len(pts) // 2]
        xi = int(np.clip(mid[0], 0, hat.shape[1] - 1))
        yi = int(np.clip(mid[1], 0, hat.shape[0] - 1))
        if hat[yi, xi]:
            continue
        pts = rdp(smooth(pts, 3), 1.3)
        if path_length(pts) >= 14 and len(pts) >= 2:
            mild.append(pts)
    if not mild and hat_pts is None:
        return []
    # The sketch is already sparse. Drop only the shortest ticks.
    kept = [p for p in mild if path_length(p) >= 16]
    pieces = list(kept)
    if hat_pts is not None:
        pieces.append(hat_pts)
    xs = np.concatenate([p[:, 0] for p in pieces])
    ys = np.concatenate([p[:, 1] for p in pieces])
    bounds = (float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max()))
    strokes = []
    for pts in kept:
        strokes.append(("picture", "about", 0.95, _fit_into(pts, bounds, frame)))
    if hat_pts is not None and len(hat_pts) >= 4:
        strokes.append(("picture-blue", "about", 1.2, _fit_into(hat_pts, bounds, frame)))
    return strokes


def _round_contours(source, hotspots):
    """Closed round outlines, such as a platter or a lens, kept even when the skeleton breaks them."""
    rgb = np.array(Image.open(source).convert("L"))
    ink = rgb < 150
    found = []
    for spot in hotspots:
        x, y, w, h = spot["hit"]
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(ink.shape[1], int(x + w)), min(ink.shape[0], int(y + h))
        crop = ink[y0:y1, x0:x1]
        if crop.size < 16:
            continue
        for curve in find_contours(crop.astype(float), 0.5):
            if len(curve) < 36:
                continue
            pts = np.column_stack([curve[:, 1] + x0, curve[:, 0] + y0])
            per = path_length(pts)
            if per < 55 or float(np.hypot(*(pts[0] - pts[-1]))) > 8:
                continue
            area = 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], 1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], 1)))
            circ = 4 * np.pi * area / max(per * per, 1)
            if circ < 0.55:
                continue
            step = max(1, len(pts) // 48)
            found.append((circ, spot["id"], pts[::step]))
    # The roundest mark in each place: a platter, a bowl, a lens.
    found.sort(key=lambda item: item[0], reverse=True)
    kept = []
    per_region = {}
    for _, region, pts in found:
        c = pts.mean(axis=0)
        if any(r == region and np.hypot(*(c - other.mean(axis=0))) < 18 for r, other in kept):
            continue
        if per_region.get(region, 0) >= 5:
            continue
        kept.append((region, pts))
        per_region[region] = per_region.get(region, 0) + 1
    return kept


def trace_lineart(source, hotspots, frame, seed=11):
    """Thin centerlines, tiny collinear joins only, then drop the small details."""
    rng = np.random.default_rng(seed)
    raw, width, height = _trace_ink(source, 8)
    parts = []
    for pts in raw:
        parts.extend(_split_regions(pts, hotspots))
    grouped = {}
    for region, pts in parts:
        grouped.setdefault(region, []).append(pts)
    joined = []
    for region, group in grouped.items():
        # gap < 4px and nearly collinear. Each hotspot is joined on its own,
        # so a stroke never bridges two objects.
        for pts in join_strokes(group, gap=4, max_ang=12):
            pts = rdp(smooth(pts, 3), 1.4)
            if len(pts) >= 2 and path_length(pts) >= 8:
                joined.append((region, pts))
    joined.extend(_round_contours(source, hotspots))
    if not joined:
        return [], {"line": 0}, (width, height)
    # Keep about two thirds: every long contour, plus the interior lines
    # that identify an object. Only the shortest marks (beads, skyline) go.
    lengths = np.array([path_length(p) for _, p in joined])
    cutoff = float(np.percentile(lengths, 32))
    cutoff = max(14.0, min(cutoff, float(np.percentile(lengths, 40))))
    kept = [(r, p) for r, p in joined if path_length(p) >= cutoff]
    ratio = len(kept) / len(joined)
    if ratio < 0.60:
        cutoff = float(np.percentile(lengths, 28))
        kept = [(r, p) for r, p in joined if path_length(p) >= max(12.0, cutoff)]
    elif ratio > 0.72:
        cutoff = float(np.percentile(lengths, 38))
        kept = [(r, p) for r, p in joined if path_length(p) >= cutoff]
    med = float(np.median([path_length(p) for _, p in kept])) if kept else 0
    outlines = [(r, p) for r, p in kept if path_length(p) >= med]
    details = [(r, p) for r, p in kept if path_length(p) < med]

    def emit(items, kind, width_px):
        out = []
        buckets = {name: [] for name in ("scene", "making", "writing", "building", "now", "about")}
        for region, pts in items:
            buckets.setdefault(region, []).append(pts)
        for name in ("scene", "making", "writing", "building", "now", "about"):
            for pts in sorted(buckets.get(name, []), key=path_length, reverse=True):
                out.append((kind, name, width_px, jitter(pts, rng, 0.35)))
        return out

    strokes = emit(outlines, "line", 1.15)
    strokes.extend(emit(details, "detail", 0.82))
    strokes.extend(_painting_strokes(frame))
    counts = {}
    for kind, _, _, _ in strokes:
        counts[kind] = counts.get(kind, 0) + 1
    counts["ratio"] = round(len(kept) / len(joined), 2) if joined else 0
    return strokes, counts, (width, height)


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
            if not variant.get("lineart"):
                continue
            source = variant.get("source")
            if not source:
                continue
            src = ROOT / source
            if not src.exists():
                print("skip missing", source)
                continue
            dest = ROOT / variant["strokes"]
            strokes, counts, size = trace_lineart(
                src,
                variant["hotspots"],
                variant.get("frame"),
                seed=11 + sum(ord(c) for c in variant.get("id", "")),
            )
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
