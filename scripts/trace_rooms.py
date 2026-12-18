#!/usr/bin/env python3
"""Trace the line-art rooms into single, smooth pencil strokes.

The sheet is denoised and thresholded, speckles and pinholes are removed,
and the ink is skeletonized. Short spurs at junctions are pruned. Branches
that continue smoothly across a junction are joined, then each stroke is
simplified and drawn as one cubic. Ornate frames are replaced with a thin
gallery frame, and the painting is traced into that opening with the hat
in blue pencil.

    python3 scripts/trace_rooms.py
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes, gaussian_filter, label
from skimage import morphology
from skimage.measure import find_contours

ROOT = Path(__file__).resolve().parents[1]
INK = "#1E1E1E"
BLUE = "#2B5B9E"

# Ornate (or empty) frames to blank, then redraw as a thin double line.
# blank is x0, y0, x1, y1. frame is x, y, w, h of the clean outer rectangle.
ROOMS = {
    "base": {
        "source": "assets/room/sources/lineart-base.jpg",
        "strokes": "assets/room/base.svg",
        "blank": (1004, 28, 1214, 250),
        "frame": (1016, 40, 186, 190),
        "pool": True,
        "low": 136,
        "close": 2,
        "bridge": 12,
    },
    "loft": {
        "source": "assets/room/sources/lineart-loft.jpg",
        "strokes": "assets/room/loft.svg",
        "blank": (58, 34, 274, 296),
        "frame": (70, 46, 192, 228),
        "pool": True,
        "low": 132,
        "close": 1,
        "bridge": 11,
    },
    "studio": {
        "source": "assets/room/sources/lineart-studio.jpg",
        "strokes": "assets/room/studio.svg",
        "blank": (40, 56, 246, 246),
        "frame": (51, 67, 184, 168),
        "pool": True,
        "low": 158,
        "close": 2,
        "bridge": 14,
    },
}

HOTSPOTS = {
    "base": [
        ("making", "making/index.html", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [0, 270, 500, 450], [40, 248], "above"),
        ("writing", "writing/index.html", "Writing", "Writing. Essays.", [490, 360, 430, 360], [520, 340], "above"),
        ("building", "building/index.html", "Building", "Building. Projects, code, and startups.", [880, 160, 400, 560], [1020, 145], "above"),
        ("now", "now/index.html", "Now", "Now. What's happening right now.", [640, 40, 360, 200], [740, 28], "above"),
        ("about", "about/index.html", "About", "About. A framed sketch.", [990, 10, 280, 250], [980, 80], "left"),
    ],
    "loft": [
        ("making", "making/index.html", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [0, 250, 500, 470], [28, 236], "above"),
        ("writing", "writing/index.html", "Writing", "Writing. Essays.", [700, 380, 560, 340], [760, 358], "above"),
        ("building", "building/index.html", "Building", "Building. Projects, code, and startups.", [360, 140, 520, 320], [460, 128], "above"),
        ("now", "now/index.html", "Now", "Now. What's happening right now.", [280, 40, 400, 200], [360, 26], "above"),
        ("about", "about/index.html", "About", "About. A framed sketch.", [40, 15, 250, 280], [70, 8], "above"),
    ],
    "studio": [
        ("making", "making/index.html", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [930, 260, 350, 460], [990, 240], "above"),
        ("writing", "writing/index.html", "Writing", "Writing. Essays.", [450, 345, 500, 375], [470, 328], "above"),
        ("building", "building/index.html", "Building", "Building. Projects, code, and startups.", [250, 150, 520, 280], [420, 128], "above"),
        ("now", "now/index.html", "Now", "Now. What's happening right now.", [250, 50, 320, 170], [310, 36], "above"),
        ("about", "about/index.html", "About", "About. A framed sketch.", [20, 40, 240, 220], [40, 270], "below"),
    ],
}


def preprocess(gray, low=140, close=2, speckle=24):
    """Keep thin pencil lines continuous, then drop JPEG speckles.

    `gray` is already upscaled. `close` is the closing radius in upscaled pixels.
    """
    soft = gaussian_filter(gray.astype(np.float32), 0.7)
    ink = soft < low
    if close:
        ink = morphology.closing(ink, morphology.disk(close))
    ink = morphology.remove_small_objects(ink, max_size=speckle)
    filled = binary_fill_holes(ink)
    holes = filled & ~ink
    labeled, n = label(holes)
    for i in range(1, int(n) + 1):
        region = labeled == i
        if int(region.sum()) <= 28:
            ink[region] = True
    return ink


def neighbors(skel):
    ys, xs = np.nonzero(skel)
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
    return nbrs


def prune_spurs(skel, maxlen=8):
    skel = skel.copy()
    for _ in range(8):
        nbrs = neighbors(skel)
        remove = []
        endpoints = [p for p, n in nbrs.items() if len(n) == 1]
        for start in endpoints:
            path = [start]
            prev, cur = start, nbrs[start][0]
            while len(path) <= maxlen:
                path.append(cur)
                deg = len(nbrs[cur])
                if deg != 2:
                    break
                a, b = nbrs[cur]
                nxt = a if b == prev else b
                prev, cur = cur, nxt
            else:
                continue
            # Ended on a junction within maxlen: it is a hair, not a stroke.
            if len(nbrs[path[-1]]) >= 3 and len(path) - 1 <= maxlen:
                remove.extend(path[:-1])
        if not remove:
            break
        for x, y in remove:
            skel[y, x] = False
    return skel


def polylines(skel):
    nbrs = neighbors(skel)
    if not nbrs:
        return []

    def edge_key(a, b):
        return (a, b) if a <= b else (b, a)

    critical = {p for p, n in nbrs.items() if len(n) != 2}
    visited = set()
    lines = []

    def walk(start, nxt):
        path = [start, nxt]
        prev, cur = start, nxt
        guard = 0
        while cur not in critical and len(nbrs[cur]) == 2 and guard < 20000:
            a, b = nbrs[cur]
            nxt = a if b == prev else b
            prev, cur = cur, nxt
            path.append(cur)
            guard += 1
            if cur == start:
                break
        return path

    origins = list(critical) or list(nbrs)
    for origin in origins:
        for n in nbrs.get(origin, []):
            key = edge_key(origin, n)
            if key in visited:
                continue
            path = walk(origin, n)
            for a, b in zip(path, path[1:]):
                visited.add(edge_key(a, b))
            if len(path) >= 2:
                lines.append(path)
    for p, ns in nbrs.items():
        for n in ns:
            key = edge_key(p, n)
            if key in visited:
                continue
            path = walk(p, n)
            for a, b in zip(path, path[1:]):
                visited.add(edge_key(a, b))
            if len(path) >= 4:
                lines.append(path)
    return lines


def _vec(points, at_start, k=7):
    pts = np.asarray(points, dtype=np.float64)
    if at_start:
        b = pts[min(k, len(pts) - 1)]
        a = pts[0]
    else:
        a = pts[-1]
        b = pts[max(0, len(pts) - 1 - k)]
        a, b = b, a
    v = b - a
    n = float(np.hypot(v[0], v[1]))
    if n < 1e-6:
        return np.array([1.0, 0.0])
    return v / n


def _turn(a, b):
    d = float(np.clip(np.dot(a, b), -1, 1))
    return float(np.degrees(np.arccos(d)))


def join_collinear(lines, max_turn=24, gap=2.2):
    """At each junction, join the pair of branches that continues most smoothly."""
    items = [np.asarray(line, dtype=np.float64) for line in lines if len(line) >= 2]
    # Ends are (rounded junction, item index, is_start, direction).
    cell = max(gap, 1.5)

    def key_of(pt):
        return (int(round(pt[0] / cell)), int(round(pt[1] / cell)))

    changed = True
    guard = 0
    while changed and guard < 12:
        changed = False
        guard += 1
        buckets = {}
        for i, pts in enumerate(items):
            for is_start in (True, False):
                pt = pts[0 if is_start else -1]
                buckets.setdefault(key_of(pt), []).append((i, is_start, pt, _vec(pts, is_start)))
        used = set()
        merges = []
        for ends in buckets.values():
            # Also consider the 8 neighboring cells so a junction on a boundary still meets.
            pool = ends
            if len(pool) < 2:
                continue
            local_best = []
            for a in range(len(pool)):
                for b in range(a + 1, len(pool)):
                    ia, sa, pa, va = pool[a]
                    ib, sb, pb, vb = pool[b]
                    if ia == ib or ia in used or ib in used:
                        continue
                    if float(np.hypot(*(pa - pb))) > gap * 2:
                        continue
                    turn = _turn(va, vb)
                    if turn <= max_turn:
                        local_best.append((turn, ia, sa, ib, sb))
            local_best.sort()
            for turn, ia, sa, ib, sb in local_best:
                if ia in used or ib in used:
                    continue
                used.add(ia)
                used.add(ib)
                merges.append((ia, sa, ib, sb))
        if not merges:
            break
        drop = set()
        extra = []
        for ia, sa, ib, sb in merges:
            a = items[ia][::-1] if sa else items[ia]
            b = items[ib] if sb else items[ib][::-1]
            extra.append(np.vstack([a, b[1:]]))
            drop.add(ia)
            drop.add(ib)
        items = [pts for i, pts in enumerate(items) if i not in drop] + extra
        changed = True
    return items


def _outward(pts, at_start, k=6):
    pts = np.asarray(pts, dtype=np.float64)
    k = min(k, len(pts) - 1)
    if at_start:
        v = pts[0] - pts[k]
    else:
        v = pts[-1] - pts[-1 - k]
    n = float(np.hypot(v[0], v[1]))
    if n < 1e-6:
        return np.zeros(2)
    return v / n


def bridge_gaps(lines, max_gap=24, max_turn=35):
    """Join endpoints that continue each other across a short gap."""
    items = [np.asarray(line, dtype=np.float64) for line in lines if len(line) >= 2]
    cell = max(float(max_gap), 4.0)

    def key_of(pt):
        return (int(round(float(pt[0]) / cell)), int(round(float(pt[1]) / cell)))

    guard = 0
    while guard < 8:
        guard += 1
        ends = []
        buckets = {}
        for i, pts in enumerate(items):
            for is_start in (True, False):
                pt = pts[0 if is_start else -1]
                rec = (i, is_start, pt, _outward(pts, is_start))
                ends.append(rec)
                buckets.setdefault(key_of(pt), []).append(rec)
        candidates = []
        for i, is_start, pt, vec in ends:
            kx, ky = key_of(pt)
            seen = set()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    for j, js, jp, jv in buckets.get((kx + dx, ky + dy), []):
                        if j <= i or (i, j) in seen:
                            continue
                        seen.add((i, j))
                        dist = float(np.hypot(pt[0] - jp[0], pt[1] - jp[1]))
                        if dist < 1.5 or dist > max_gap:
                            continue
                        if _turn(vec, jp - pt) > max_turn or _turn(jv, pt - jp) > max_turn:
                            continue
                        candidates.append((dist, i, is_start, j, js))
        candidates.sort(key=lambda row: row[0])
        used = set()
        merges = []
        for dist, i, si, j, sj in candidates:
            if i in used or j in used:
                continue
            used.add(i)
            used.add(j)
            merges.append((i, si, j, sj))
        if not merges:
            break
        drop = set()
        extra = []
        for ia, sa, ib, sb in merges:
            a = items[ia][::-1] if sa else items[ia]
            b = items[ib] if sb else items[ib][::-1]
            extra.append(np.vstack([a, b]))
            drop.add(ia)
            drop.add(ib)
        items = [pts for i, pts in enumerate(items) if i not in drop] + extra
    return items


def path_length(pts):
    if len(pts) < 2:
        return 0.0
    d = np.diff(pts, axis=0)
    return float(np.hypot(d[:, 0], d[:, 1]).sum())


def smooth(pts, window=5):
    if len(pts) < window:
        return pts
    kernel = np.ones(window) / window
    pad = window // 2
    x = np.convolve(np.pad(pts[:, 0], pad, mode="edge"), kernel, mode="valid")
    y = np.convolve(np.pad(pts[:, 1], pad, mode="edge"), kernel, mode="valid")
    out = np.column_stack([x, y])
    out[0] = pts[0]
    out[-1] = pts[-1]
    return out


def rdp(points, eps):
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 3:
        return pts
    start, end = pts[0], pts[-1]
    seg = end - start
    span = float(np.hypot(seg[0], seg[1]))
    if span < 1e-6:
        dists = np.hypot(pts[:, 0] - start[0], pts[:, 1] - start[1])
    else:
        dists = np.abs(seg[0] * (start[1] - pts[:, 1]) - seg[1] * (start[0] - pts[:, 0])) / span
    idx = int(np.argmax(dists))
    if dists[idx] <= eps:
        return np.vstack([pts[0], pts[-1]])
    left = rdp(pts[: idx + 1], eps)
    right = rdp(pts[idx:], eps)
    return np.vstack([left[:-1], right])


def poly_d(points):
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        return ""
    d = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for x, y in pts[1:]:
        d.append(f"L {x:.1f} {y:.1f}")
    return " ".join(d)


def catmull(points):
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        return ""
    straight = all(abs(a[0] - b[0]) < 0.9 or abs(a[1] - b[1]) < 0.9 for a, b in zip(pts, pts[1:]))
    if straight or len(pts) <= 3:
        d = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
        for x, y in pts[1:]:
            d.append(f"L {x:.1f} {y:.1f}")
        return " ".join(d)
    seq = [pts[0]] + pts + [pts[-1]]
    d = [f"M {seq[1][0]:.1f} {seq[1][1]:.1f}"]
    for i in range(1, len(seq) - 2):
        p0, p1, p2, p3 = seq[i - 1], seq[i], seq[i + 1], seq[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
        d.append(f"C {c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(d)


def trace_sheet(path, blank=None, scale=2, low=138, close=2, spur=8, bridge=12, min_len=17, rdp_eps=1.15):
    """Upscale, close thin pencil, skeletonize, then bridge aligned gaps.

    Coordinates come back in the original sheet's pixel space.
    """
    im = Image.open(path).convert("L")
    w, h = im.size
    big = im.resize((w * scale, h * scale), Image.Resampling.LANCZOS)
    ink = preprocess(np.asarray(big), low=low, close=close, speckle=int(12 * scale * scale))
    if blank:
        x0, y0, x1, y1 = [int(round(v * scale)) for v in blank]
        ink[max(0, y0) : y1, max(0, x0) : x1] = False
    skel = morphology.skeletonize(ink)
    skel = prune_spurs(skel, int(spur * scale))
    lines = polylines(skel)
    joined = join_collinear(lines, max_turn=28, gap=2.2 * scale)
    bridged = bridge_gaps(joined, max_gap=bridge * scale, max_turn=35)
    strokes = []
    for pts in bridged:
        pts = np.asarray(pts, dtype=np.float64) / scale
        pts = rdp(smooth(pts, 5), rdp_eps)
        if len(pts) >= 2 and path_length(pts) >= min_len:
            strokes.append(pts)
    return strokes, w, h, ink


def hat_mask(path):
    gray = np.array(Image.open(path).convert("L"))
    solid = morphology.opening(gray < 40, morphology.disk(2))
    labeled, n = label(solid)
    best = None
    for i in range(1, n + 1):
        region = labeled == i
        area = int(region.sum())
        if area < 80:
            continue
        ys, xs = np.nonzero(region)
        bw = int(xs.max() - xs.min()) + 1
        bh = int(ys.max() - ys.min()) + 1
        if area / max(bw * bh, 1) < 0.35:
            continue
        if best is None or area > best[0]:
            best = (area, region)
    if best is None:
        return np.zeros(gray.shape, dtype=bool)
    return morphology.dilation(best[1], morphology.disk(2))


def trace_painting():
    src = ROOT / "assets/room/sources/lineart-painting.jpg"
    strokes, w, h, _ = trace_sheet(
        src, blank=None, scale=2, low=122, close=1, spur=5, bridge=6, min_len=8, rdp_eps=1.05
    )
    hat = hat_mask(src)
    kept = []
    for pts in strokes:
        mid = pts[len(pts) // 2]
        xi = int(np.clip(mid[0], 0, hat.shape[1] - 1))
        yi = int(np.clip(mid[1], 0, hat.shape[0] - 1))
        step = max(1, len(pts) // 8)
        hits = 0
        samples = 0
        for p in pts[::step]:
            samples += 1
            xi = int(np.clip(p[0], 0, hat.shape[1] - 1))
            yi = int(np.clip(p[1], 0, hat.shape[0] - 1))
            if hat[yi, xi]:
                hits += 1
        kind = "picture-blue" if samples and hits / samples >= 0.6 else "picture"
        kept.append((kind, pts))
    # The filled hat collapses to a short skeleton. Draw its contour in blue.
    solid = morphology.opening(np.array(Image.open(src).convert("L")) < 40, morphology.disk(2))
    curves = find_contours(solid.astype(float), 0.5) if solid.any() else []
    if curves:
        curve = max(curves, key=len)
        pts = np.column_stack([curve[:, 1], curve[:, 0]])
        step = max(1, len(pts) // 48)
        pts = rdp(pts[::step], 1.2)
        if len(pts) >= 4:
            kept.append(("picture-blue", pts))
    return kept, w, h


def fit_into(pts, bounds, frame, inset=0.08):
    x0, y0, x1, y1 = bounds
    fx, fy, fw, fh = frame
    aw, ah = fw * (1 - 2 * inset), fh * (1 - 2 * inset)
    sw, sh = max(x1 - x0, 1), max(y1 - y0, 1)
    scale = min(aw / sw, ah / sh)
    ox = fx + (fw - sw * scale) / 2
    oy = fy + (fh - sh * scale) / 2
    return np.column_stack([ox + (pts[:, 0] - x0) * scale, oy + (pts[:, 1] - y0) * scale])


def rect_path(x, y, w, h):
    return f"M {x:.1f} {y:.1f} H {x+w:.1f} V {y+h:.1f} H {x:.1f} Z"


def group_of(pts, hotspots, room_id=None):
    counts = {}
    for p in pts[:: max(1, len(pts) // 12)]:
        name = "scene"
        for spot in hotspots:
            x, y, w, h = spot["hit"]
            if x <= p[0] <= x + w and y <= p[1] <= y + h:
                name = spot["id"]
                break
        counts[name] = counts.get(name, 0) + 1
    choice = max(counts, key=counts.get)
    # Studio: books on the writing table sit in front of the desk. A stroke
    # that lives on that tabletop stays with Writing, not the monitors behind it.
    if room_id == "studio" and choice == "building":
        xs, ys = pts[:, 0], pts[:, 1]
        x0, y0, x1, y1 = float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())
        if x0 >= 490 and y0 >= 350 and y1 <= 520 and x1 <= 860:
            return "writing"
    return choice


def width_for(pts, ink=None):
    length = path_length(pts)
    if length > 220:
        return 1.32
    if length > 70:
        return 1.28
    return 1.24


def emit_svg(strokes, size, dest):
    w, h = size
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none">'
    ]
    for i, stroke in enumerate(strokes):
        kind, group, width, pts, color = stroke
        d = curve_d(pts)
        if not d:
            continue
        lines.append(
            f'<path class="ink reveal" data-order="{i}" data-kind="{kind}" data-group="{group}" '
            f'd="{d}" stroke="{color}" stroke-opacity="1" stroke-width="{width:.2f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    lines.append("</svg>")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines) + "\n")


def curve_d(points):
    """Cubic Béziers, split at sharp corners so rectangles stay square."""
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 2:
        return ""
    cuts = [0]
    for i in range(1, len(pts) - 1):
        if _turn(pts[i] - pts[i - 1], pts[i + 1] - pts[i]) > 46:
            cuts.append(i)
    cuts.append(len(pts) - 1)
    d = [f"M {pts[0, 0]:.1f} {pts[0, 1]:.1f}"]
    for a, b in zip(cuts, cuts[1:]):
        seg = pts[a : b + 1]
        if len(seg) < 2:
            continue
        chord = float(np.hypot(*(seg[-1] - seg[0])))
        straight = chord < 1.2 or path_length(seg) / max(chord, 1e-6) < 1.04 or len(seg) <= 3
        if straight:
            for p, q in zip(seg, seg[1:]):
                c1 = p + (q - p) / 3.0
                c2 = p + 2.0 * (q - p) / 3.0
                d.append(
                    f"C {c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {q[0]:.1f} {q[1]:.1f}"
                )
            continue
        seq = [tuple(seg[0])] + [tuple(p) for p in seg] + [tuple(seg[-1])]
        for i in range(1, len(seq) - 2):
            p0, p1, p2, p3 = seq[i - 1], seq[i], seq[i + 1], seq[i + 2]
            c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
            d.append(
                f"C {c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
            )
    return " ".join(d)


def room_strokes(room_id, spec, hotspots):
    src = ROOT / spec["source"]
    raw, w, h, ink = trace_sheet(
        src,
        blank=spec["blank"],
        low=spec.get("low", 138),
        close=spec.get("close", 2),
        bridge=spec.get("bridge", 12),
        min_len=17,
    )
    strokes = []
    buckets = {name: [] for name in ("scene", "making", "writing", "building", "now", "about")}
    for pts in raw:
        buckets.setdefault(group_of(pts, hotspots, room_id), []).append(pts)
    for pts in sorted(buckets["scene"], key=path_length, reverse=True):
        strokes.append(("structure", "scene", width_for(pts, ink), pts, INK))
    for name in ("making", "writing", "building", "now"):
        for pts in sorted(buckets[name], key=path_length, reverse=True):
            strokes.append(("line", name, width_for(pts, ink), pts, INK))
    # Anything that fell inside the about hit but outside the blanked frame.
    for pts in buckets["about"]:
        strokes.append(("line", "about", width_for(pts, ink), pts, INK))
    fx, fy, fw, fh = spec["frame"]
    outer = np.array([[fx, fy], [fx + fw, fy], [fx + fw, fy + fh], [fx, fy + fh], [fx, fy]], dtype=np.float64)
    inset = 9
    inner = np.array(
        [
            [fx + inset, fy + inset],
            [fx + fw - inset, fy + inset],
            [fx + fw - inset, fy + fh - inset],
            [fx + inset, fy + fh - inset],
            [fx + inset, fy + inset],
        ],
        dtype=np.float64,
    )
    strokes.append(("line", "about", 1.28, outer, INK))
    strokes.append(("line", "about", 1.05, inner, INK))
    opening = (fx + inset + 4, fy + inset + 4, fw - 2 * inset - 8, fh - 2 * inset - 8)
    painting, _, _ = trace_painting()
    pieces = [pts for _, pts in painting]
    if pieces:
        xs = np.concatenate([p[:, 0] for p in pieces])
        ys = np.concatenate([p[:, 1] for p in pieces])
        # Crop the empty margin so the figure fills the frame.
        bounds = _content_bounds(pieces)
        for kind, pts in painting:
            fitted = fit_into(pts, bounds, opening, inset=0.04)
            color = BLUE if kind == "picture-blue" else INK
            weight = 1.28 if kind == "picture-blue" else 1.22
            strokes.append((kind, "about", weight, fitted, color))
    return strokes, (w, h)


def _content_bounds(pieces, pad=10):
    xs = np.concatenate([p[:, 0] for p in pieces])
    ys = np.concatenate([p[:, 1] for p in pieces])
    return (float(xs.min() - pad), float(ys.min() - pad), float(xs.max() + pad), float(ys.max() + pad))


def portrait_strokes():
    painting, _, _ = trace_painting()
    pieces = [pts for _, pts in painting]
    bounds = _content_bounds(pieces, pad=12)
    # A tall gallery mat. The sketch sits with quiet paper around it.
    W, H = 760, 960
    frame = (70, 48, 620, 860)
    fx, fy, fw, fh = frame
    inset = 14
    opening = (fx + inset, fy + inset, fw - 2 * inset, fh - 2 * inset)
    strokes = []
    outer = np.array([[fx, fy], [fx + fw, fy], [fx + fw, fy + fh], [fx, fy + fh], [fx, fy]])
    inner = np.array(
        [
            [fx + inset, fy + inset],
            [fx + fw - inset, fy + inset],
            [fx + fw - inset, fy + fh - inset],
            [fx + inset, fy + fh - inset],
            [fx + inset, fy + inset],
        ]
    )
    strokes.append(("line", "about", 1.35, outer, INK))
    strokes.append(("line", "about", 1.1, inner, INK))
    for kind, pts in painting:
        fitted = fit_into(pts, bounds, opening, inset=0.06)
        color = BLUE if kind == "picture-blue" else INK
        weight = 1.4 if kind == "picture-blue" else 1.25
        strokes.append((kind, "about", weight, fitted, color))
    return strokes, (W, H)


def hotspot(row):
    hid, href, label, aria, hit, label_at, place = row
    return {
        "id": hid,
        "href": href,
        "label": label,
        "aria": aria,
        "hit": hit,
        "labelAt": label_at,
        "labelPlace": place,
    }


def patch_variants():
    path = ROOT / "assets" / "room" / "variants.json"
    data = json.loads(path.read_text())
    by_id = {v["id"]: v for v in data["variants"]}
    for vid, spec in ROOMS.items():
        entry = by_id.get(vid)
        if entry is None:
            entry = {"id": vid}
            data["variants"].append(entry)
            by_id[vid] = entry
        fx, fy, fw, fh = spec["frame"]
        entry.update(
            {
                "lineart": True,
                "pool": spec["pool"],
                "source": spec["source"],
                "strokes": spec["strokes"],
                "frame": [fx + 14, fy + 14, fw - 28, fh - 28],
                "width": 1280,
                "height": 720,
                "hotspots": [hotspot(row) for row in HOTSPOTS[vid]],
            }
        )
    keep = set(ROOMS)
    for variant in data["variants"]:
        if variant.get("id") not in keep:
            variant["pool"] = False
    path.write_text(json.dumps(data, indent=2) + "\n")


def main():
    for vid, spec in ROOMS.items():
        hotspots = [hotspot(row) for row in HOTSPOTS[vid]]
        strokes, size = room_strokes(vid, spec, hotspots)
        dest = ROOT / spec["strokes"]
        emit_svg(strokes, size, dest)
        kinds = {}
        for kind, *_ in strokes:
            kinds[kind] = kinds.get(kind, 0) + 1
        print(f"{vid}: {len(strokes)} {kinds} -> {dest.name}")
    strokes, size = portrait_strokes()
    emit_svg(strokes, size, ROOT / "assets/room/portrait.svg")
    print(f"portrait: {len(strokes)}")
    patch_variants()


if __name__ == "__main__":
    main()
