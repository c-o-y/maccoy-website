#!/usr/bin/env python3
"""Draw the room studies as single pencil contours.

The traced sheets doubled every edge (a skeleton of a thick stroke) and kept
micro-fragments. These rooms are drawn instead: one continuous cubic per
contour, a plain wall, and the five portals left readable.

    python3 scripts/study.py
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INK = "#161616"
BLUE = "#2a4c84"
GUIDE = "#3c5a86"


def fmt(n):
    return f"{n:.1f}"


def catmull(points, closed=False):
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        return ""
    if closed:
        seq = [pts[-1]] + pts + [pts[0], pts[1]]
        start = 1
        end = len(seq) - 2
    else:
        seq = [pts[0]] + pts + [pts[-1]]
        start = 1
        end = len(seq) - 2
    d = [f"M {fmt(seq[start][0])} {fmt(seq[start][1])}"]
    for i in range(start, end):
        p0, p1, p2, p3 = seq[i - 1], seq[i], seq[i + 1], seq[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6.0, p1[1] + (p2[1] - p0[1]) / 6.0)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6.0, p2[1] - (p3[1] - p1[1]) / 6.0)
        d.append(f"C {fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(p2[0])} {fmt(p2[1])}")
    return " ".join(d)


def ellipse(cx, cy, rx, ry):
    k = 0.5522847498
    dx, dy = rx * k, ry * k
    return (
        f"M {fmt(cx - rx)} {fmt(cy)} "
        f"C {fmt(cx - rx)} {fmt(cy - dy)} {fmt(cx - dx)} {fmt(cy - ry)} {fmt(cx)} {fmt(cy - ry)} "
        f"C {fmt(cx + dx)} {fmt(cy - ry)} {fmt(cx + rx)} {fmt(cy - dy)} {fmt(cx + rx)} {fmt(cy)} "
        f"C {fmt(cx + rx)} {fmt(cy + dy)} {fmt(cx + dx)} {fmt(cy + ry)} {fmt(cx)} {fmt(cy + ry)} "
        f"C {fmt(cx - dx)} {fmt(cy + ry)} {fmt(cx - rx)} {fmt(cy + dy)} {fmt(cx - rx)} {fmt(cy)}"
    )


def arc(cx, cy, rx, ry, a0, a1):
    """One cubic approximating an elliptical arc, degrees, 0 at +x."""
    a0 = math.radians(a0)
    a1 = math.radians(a1)
    p0 = (cx + rx * math.cos(a0), cy + ry * math.sin(a0))
    p3 = (cx + rx * math.cos(a1), cy + ry * math.sin(a1))
    delta = a1 - a0
    alpha = math.sin(delta) * (math.sqrt(4 + 3 * math.tan(delta / 2) ** 2) - 1) / 3
    c1 = (p0[0] - alpha * rx * math.sin(a0), p0[1] + alpha * ry * math.cos(a0))
    c2 = (p3[0] + alpha * rx * math.sin(a1), p3[1] - alpha * ry * math.cos(a1))
    return p0, c1, c2, p3


class Sheet:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.strokes = []

    def path(self, d, kind, group, width=1.2, color=INK, opacity=1):
        if not d:
            return
        self.strokes.append(
            {
                "i": len(self.strokes),
                "d": d,
                "kind": kind,
                "group": group,
                "width": width,
                "color": color,
                "opacity": opacity,
            }
        )

    def curve(self, pts, kind, group, closed=False, **kw):
        self.path(catmull(pts, closed=closed), kind, group, **kw)

    def bow(self, a, b, kind, group, amt=0.9, **kw):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy) or 1
        sag = 0 if length < 26 else amt * min(1.15, length / 140)
        nx, ny = -dy / length, dx / length
        c1 = (ax + dx * 0.34 + nx * sag, ay + dy * 0.34 + ny * sag)
        c2 = (ax + dx * 0.67 + nx * sag * 0.45, ay + dy * 0.67 + ny * sag * 0.45)
        d = (
            f"M {fmt(ax)} {fmt(ay)} "
            f"C {fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(bx)} {fmt(by)}"
        )
        self.path(d, kind, group, **kw)

    def rect(self, x, y, w, h, kind, group, amt=0.55, **kw):
        ax, ay = x, y
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        parts = [f"M {fmt(pts[0][0])} {fmt(pts[0][1])}"]
        for i in range(4):
            a = pts[i]
            b = pts[(i + 1) % 4]
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy) or 1
            sag = 0 if length < 30 else amt
            nx, ny = -dy / length, dx / length
            c1 = (a[0] + dx * 0.33 + nx * sag, a[1] + dy * 0.33 + ny * sag)
            c2 = (a[0] + dx * 0.67 + nx * sag * 0.4, a[1] + dy * 0.67 + ny * sag * 0.4)
            parts.append(f"C {fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(b[0])} {fmt(b[1])}")
        self.path(" ".join(parts), kind, group, **kw)

    def ell(self, cx, cy, rx, ry, kind, group, **kw):
        self.path(ellipse(cx, cy, rx, ry), kind, group, **kw)

    def front_arc(self, cx, cy, rx, ry, kind, group, **kw):
        p0, c1, c2, p3 = arc(cx, cy, rx, ry, 18, 162)
        d = f"M {fmt(p0[0])} {fmt(p0[1])} C {fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(p3[0])} {fmt(p3[1])}"
        self.path(d, kind, group, **kw)

    def svg(self):
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" fill="none">'
        ]
        for s in self.strokes:
            klass = "ink reveal"
            if s["color"] == BLUE:
                klass += " blue"
            elif s["color"] == GUIDE:
                klass += " guide"
            lines.append(
                f'<path class="{klass}" data-order="{s["i"]}" data-kind="{s["kind"]}" data-group="{s["group"]}" '
                f'd="{s["d"]}" stroke="{s["color"]}" stroke-opacity="{s["opacity"]:.2f}" '
                f'stroke-width="{s["width"]:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
            )
        lines.append("</svg>")
        return "\n".join(lines) + "\n"

    def save(self, path):
        Path(path).write_text(self.svg())


def poly_path(points, amt=0.45):
    """A closed contour of nearly straight pencil edges. Catmull on four corners balloons."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    seq = pts + [pts[0]]
    parts = [f"M {fmt(seq[0][0])} {fmt(seq[0][1])}"]
    for a, b in zip(seq, seq[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1
        sag = 0 if length < 22 else amt * min(1.0, length / 220)
        nx, ny = -dy / length, dx / length
        c1 = (a[0] + dx * 0.35 + nx * sag, a[1] + dy * 0.35 + ny * sag)
        c2 = (a[0] + dx * 0.66 + nx * sag * 0.35, a[1] + dy * 0.66 + ny * sag * 0.35)
        parts.append(f"C {fmt(c1[0])} {fmt(c1[1])} {fmt(c2[0])} {fmt(c2[1])} {fmt(b[0])} {fmt(b[1])}")
    return " ".join(parts)


def on_top(back_l, back_r, front_r, front_l, u0, v0, u1, v1):
    def mix(p, q, t):
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

    def at(u, v):
        return mix(mix(back_l, back_r, u), mix(front_l, front_r, u), v)

    return [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]


def structure(sheet, floor_y, x0, x1, corner_x, corner_top):
    sheet.bow((x0, floor_y), (x1, floor_y + 3), "structure", "scene", amt=1.1, width=1.2)
    sheet.bow((corner_x, corner_top), (corner_x - 1, floor_y), "structure", "scene", amt=0.4, width=1.15)
    sheet.bow((corner_x + 6, floor_y - 8), (min(x1 - 10, corner_x + 180), floor_y - 5), "structure", "scene", amt=0.35, width=0.8)


def round_table(sheet, cx, cy, rx, ry, floor, group="making"):
    kind = "object"
    sheet.ell(cx, cy, rx, ry, kind, group, width=1.35)
    sheet.front_arc(cx, cy + 5, rx * 0.98, ry * 0.72, kind, group, width=0.9)
    column_top = cy + 2
    base_y = floor - 22
    sheet.bow((cx - rx * 0.11, column_top), (cx - rx * 0.07, base_y), kind, group, width=1.15)
    sheet.bow((cx + rx * 0.11, column_top), (cx + rx * 0.07, base_y), kind, group, width=1.15)
    sheet.ell(cx, base_y, rx * 0.2, 7, kind, group, width=1.1)
    feet = ((-0.62, 16), (0.58, 14), (0.02, 18))
    for side, toe in feet:
        x1 = cx + side * rx * 0.55
        sheet.curve(
            [(cx + side * rx * 0.06, base_y + 2), (cx + side * rx * 0.32, base_y + 10), (x1, floor - 4)],
            kind,
            group,
            width=1.05,
        )
        sheet.bow((x1 - 12, floor - 3), (x1 + toe, floor - 1), kind, group, width=0.95)


def vase(sheet, x, y, h, w, group="making"):
    kind = "object"
    rim = y - h
    sheet.curve(
        [
            (x - w * 0.18, rim + 1),
            (x - w * 0.12, rim + h * 0.18),
            (x - w * 0.36, rim + h * 0.42),
            (x - w * 0.30, y - h * 0.12),
            (x - w * 0.12, y),
            (x + w * 0.12, y),
            (x + w * 0.30, y - h * 0.12),
            (x + w * 0.36, rim + h * 0.42),
            (x + w * 0.12, rim + h * 0.18),
            (x + w * 0.18, rim + 1),
        ],
        kind,
        group,
        closed=True,
        width=1.15,
    )
    sheet.ell(x, rim, w * 0.2, max(2.4, w * 0.055), kind, group, width=1.05)
    sheet.bow((x - w * 0.08, rim + h * 0.2), (x + w * 0.08, rim + h * 0.2), kind, group, width=0.75)


def bowl(sheet, x, y, w, group="making"):
    kind = "object"
    h = w * 0.42
    sheet.ell(x, y - h, w * 0.5, w * 0.11, kind, group, width=1.15)
    sheet.curve(
        [
            (x - w * 0.5, y - h),
            (x - w * 0.46, y - h * 0.2),
            (x - w * 0.16, y),
            (x + w * 0.16, y),
            (x + w * 0.46, y - h * 0.2),
            (x + w * 0.5, y - h),
        ],
        kind,
        group,
        width=1.15,
    )
    sheet.ell(x, y + 1, w * 0.16, w * 0.045, kind, group, width=0.85)


def deck(sheet, cx, cy, w, h, group="making"):
    kind = "object"
    bl = (cx - w * 0.5, cy - h * 0.42)
    br = (cx + w * 0.5, cy - h * 0.5)
    fr = (cx + w * 0.52, cy + h * 0.48)
    fl = (cx - w * 0.48, cy + h * 0.42)
    sheet.path(poly_path([bl, br, fr, fl], amt=0.3), kind, group, width=1.2)

    def mix(p, q, t):
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

    for u in (0.26, 0.74):
        c = mix(mix(bl, br, u), mix(fl, fr, u), 0.46)
        sheet.ell(c[0], c[1], w * 0.145, h * 0.26, kind, group, width=1.05)
        sheet.ell(c[0], c[1], w * 0.03, h * 0.06, kind, group, width=0.75)
    bar = on_top(bl, br, fr, fl, 0.44, 0.18, 0.56, 0.82)
    sheet.path(poly_path(bar, amt=0.2), kind, group, width=0.85)
    for v in (0.36, 0.52, 0.68):
        c = mix(mix(bl, br, 0.5), mix(fl, fr, 0.5), v)
        sheet.ell(c[0], c[1], max(2.2, w * 0.022), max(1.6, h * 0.05), kind, group, width=0.7)


def papers_on_table(sheet, cx, cy, rx, ry, group="making"):
    kind = "object"
    bl = (cx - rx * 0.02, cy + ry * 0.02)
    br = (cx + rx * 0.38, cy + ry * 0.1)
    fr = (cx + rx * 0.42, cy + ry * 0.55)
    fl = (cx + rx * 0.02, cy + ry * 0.48)
    sheet.path(poly_path([bl, br, fr, fl], amt=0.25), kind, group, width=1.0)
    sheet.curve(
        [
            (cx + rx * 0.08, cy + ry * 0.22),
            (cx + rx * 0.2, cy + ry * 0.42),
            (cx + rx * 0.34, cy + ry * 0.2),
        ],
        kind,
        group,
        width=0.75,
    )
    sheet.ell(cx + rx * 0.2, cy + ry * 0.34, 4.2, 2.6, kind, group, width=0.7)


def camera(sheet, x, y, s=1, group="making"):
    kind = "object"
    w, h = 46 * s, 30 * s
    sheet.rect(x, y - h, w, h, kind, group, width=1.15)
    sheet.rect(x + w * 0.28, y - h - 8 * s, w * 0.34, 8 * s, kind, group, width=0.9)
    sheet.ell(x + w + 8 * s, y - h * 0.48, 12 * s, 12 * s, kind, group, width=1.15)
    sheet.ell(x + w + 8 * s, y - h * 0.48, 6 * s, 6 * s, kind, group, width=0.85)
    sheet.ell(x + 10 * s, y - h + 8 * s, 2.4 * s, 2.4 * s, kind, group, width=0.7)


def making_table(sheet, cx, cy, rx, ry, floor):
    round_table(sheet, cx, cy, rx, ry, floor)
    bowl(sheet, cx - rx * 0.58, cy + ry * 0.05, min(46, rx * 0.28))
    vase(sheet, cx - rx * 0.62, cy - ry * 1.05, min(86, rx * 0.48), min(34, rx * 0.2))
    vase(sheet, cx - rx * 0.38, cy - ry * 0.7, min(70, rx * 0.4), min(28, rx * 0.16))
    deck(sheet, cx + rx * 0.08, cy - ry * 0.08, rx * 0.62, ry * 0.95)
    papers_on_table(sheet, cx, cy, rx, ry)
    camera(sheet, cx + rx * 0.42, cy - ry * 0.85, 0.78)


def desk_top(x, y, w, d):
    flare = d * 0.18
    bl = (x, y)
    br = (x + w, y + d * 0.06)
    fr = (x + w + flare, y + d)
    fl = (x - flare * 0.65, y + d * 0.94)
    return bl, br, fr, fl


def writing_desk(sheet, x, y, w, d, floor, group="writing"):
    kind = "object"
    bl, br, fr, fl = desk_top(x, y, w, d)
    sheet.path(poly_path([bl, br, fr, fl], amt=0.35), kind, group, width=1.3)
    for corner in (bl, br, fr, fl):
        sheet.bow(corner, (corner[0], floor - 2), kind, group, width=1.1)
    stacks = (
        (0.08, 0.12, 0.38, 0.42, 4),
        (0.46, 0.14, 0.78, 0.44, 5),
    )
    for u0, v0, u1, v1, layers in stacks:
        top = None
        for i in range(layers):
            pts = on_top(bl, br, fr, fl, u0, v0, u1, v1)
            moved = [(p[0] + i * 0.6, p[1] - i * 2.6) for p in pts]
            sheet.path(poly_path(moved, amt=0.2), kind, group, width=0.95 if i else 1.05)
            top = moved
        rule_sheet(sheet, top, kind, group)


def rule_sheet(sheet, corners, kind, group):
    a, b, c, d = corners

    def mix(p, q, t):
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

    for v in (0.38, 0.58):
        left = mix(a, d, v)
        right = mix(b, c, v)
        sheet.bow(mix(left, right, 0.14), mix(left, right, 0.86), kind, group, width=0.55)


def monitor(sheet, x, y, w, h, group, lean=0):
    kind = "object"
    pts = [
        (x, y),
        (x + w, y + lean),
        (x + w, y + h + lean),
        (x, y + h),
    ]
    sheet.path(poly_path(pts, amt=0.25), kind, group, width=1.2)
    inset = 7
    inner = [
        (pts[0][0] + inset, pts[0][1] + inset),
        (pts[1][0] - inset, pts[1][1] + inset),
        (pts[2][0] - inset, pts[2][1] - inset),
        (pts[3][0] + inset, pts[3][1] - inset),
    ]
    sheet.path(poly_path(inner, amt=0.2), kind, group, width=0.75)
    neck_x = x + w / 2
    neck_y = y + h + lean / 2
    sheet.bow((neck_x, neck_y), (neck_x, neck_y + 16), kind, group, width=1.0)
    sheet.bow((neck_x - w * 0.16, neck_y + 16), (neck_x + w * 0.16, neck_y + 18), kind, group, width=0.95)


def building_desk(sheet, x, y, w, d, floor, monitors=3, foot=None, group="building"):
    kind = "object"
    bl, br, fr, fl = desk_top(x, y, w, d)
    sheet.path(poly_path([bl, br, fr, fl], amt=0.3), kind, group, width=1.25)
    foot = floor if foot is None else foot
    for corner in (bl, br, fr, fl):
        sheet.bow(corner, (corner[0], foot - 2), kind, group, width=1.05)
    ped_x = x + w * 0.68
    ped_w = w * 0.24
    ped_top = y + d * 0.5
    span = max(40, foot - ped_top - 4)
    sheet.rect(ped_x, ped_top, ped_w, span, kind, group, amt=0.25, width=1.05)
    for i in (1, 2, 3):
        yy = ped_top + span * i / 4
        sheet.bow((ped_x + 5, yy), (ped_x + ped_w - 5, yy), kind, group, width=0.75)
    gap = (w - 36) / monitors
    mh = 92
    for i in range(monitors):
        mx = x + 16 + i * gap
        lean = -4 if i == 0 else (4 if i == monitors - 1 else 0)
        monitor(sheet, mx, y - mh, gap * 0.82, mh - 22, group, lean=lean)
    keys = on_top(bl, br, fr, fl, 0.08, 0.58, 0.48, 0.86)
    sheet.path(poly_path(keys, amt=0.15), kind, group, width=0.9)
    mouse = on_top(bl, br, fr, fl, 0.52, 0.62, 0.6, 0.82)
    c = ((mouse[0][0] + mouse[2][0]) / 2, (mouse[0][1] + mouse[2][1]) / 2)
    sheet.ell(c[0], c[1], 8, 5, kind, group, width=0.85)


def pinboard(sheet, x, y, w, h, group="now"):
    kind = "object"
    sheet.rect(x, y, w, h, kind, group, amt=0.4, width=1.3)
    notes = (
        (0.06, 0.1, 0.28, 0.42),
        (0.34, 0.08, 0.52, 0.36),
        (0.58, 0.12, 0.78, 0.4),
        (0.8, 0.1, 0.94, 0.34),
        (0.12, 0.52, 0.34, 0.84),
        (0.4, 0.5, 0.6, 0.86),
        (0.66, 0.52, 0.9, 0.82),
    )
    for u0, v0, u1, v1 in notes:
        nx, ny = x + w * u0, y + h * v0
        nw, nh = w * (u1 - u0), h * (v1 - v0)
        sheet.rect(nx, ny, nw, nh, kind, group, amt=0.25, width=0.85)
        sheet.ell(nx + nw / 2, ny + 3.5, 1.6, 1.6, kind, group, width=0.7)
        if (u0, v0) in ((0.06, 0.1), (0.4, 0.5)):
            sheet.bow((nx + 4, ny + nh * 0.45), (nx + nw - 5, ny + nh * 0.48), kind, group, width=0.5)
            sheet.bow((nx + 4, ny + nh * 0.62), (nx + nw - 8, ny + nh * 0.66), kind, group, width=0.5)


def frame(sheet, x, y, w, h, group="about"):
    kind = "object"
    sheet.rect(x, y, w, h, kind, group, amt=0.35, width=1.35)
    m = max(8, min(w, h) * 0.055)
    sheet.rect(x + m, y + m, w - 2 * m, h - 2 * m, kind, group, amt=0.3, width=0.9)
    return (x + m + 6, y + m + 6, w - 2 * m - 12, h - 2 * m - 12)


def walk(sheet, box, group="about"):
    """Man in a blue hat, seen from behind, walking with a dog."""
    x, y, w, h = box
    kind = "picture"
    s = min(w / 100, h / 78) * 0.96
    ox = x + (w - 100 * s) / 2
    oy = y + (h - 78 * s) / 2

    def C(pts, **kw):
        sheet.curve([(ox + px * s, oy + py * s) for px, py in pts], kind, group, **kw)

    def B(a, b, **kw):
        sheet.bow((ox + a[0] * s, oy + a[1] * s), (ox + b[0] * s, oy + b[1] * s), kind, group, **kw)

    def E(px, py, rx, ry, **kw):
        sheet.ell(ox + px * s, oy + py * s, rx * s, max(0.8, ry * s), kind, group, **kw)

    def poly(pts, **kw):
        mapped = [(ox + px * s, oy + py * s) for px, py in pts]
        sheet.path(catmull(mapped, closed=True), kind, group, **kw)

    B((4, 40), (36, 39.6), width=0.8)
    B((76, 39.4), (96, 39), width=0.8)
    B((8, 68), (92, 74), amt=2.2, width=0.75)
    for tx, flip in ((15, 1), (86, -1)):
        B((tx, 40), (tx, 12), width=0.9)
        B((tx, 16), (tx - 8 * flip, 8), width=0.75)
        B((tx, 14), (tx + 7 * flip, 6), width=0.75)
        B((tx, 22), (tx - 7 * flip, 16), width=0.7)
        B((tx, 20), (tx + 6 * flip, 14), width=0.7)
        B((tx - 8 * flip, 8), (tx - 12 * flip, 4), width=0.65)
        B((tx + 7 * flip, 6), (tx + 11 * flip, 3), width=0.65)

    poly(
        [
            (14, 48),
            (10, 50),
            (12, 46),
            (18, 44),
            (26, 42),
            (34, 44),
            (38, 50),
            (36, 56),
            (26, 58),
            (16, 56),
            (12, 52),
        ],
        width=1.05,
    )
    B((20, 44), (22, 37), width=0.85)
    B((22, 37), (26, 43), width=0.8)
    B((36, 48), (42, 42), width=0.8)
    B((42, 42), (40, 48), width=0.7)
    B((16, 56), (15, 64), width=0.85)
    B((22, 58), (22, 65), width=0.85)
    B((30, 57), (31, 65), width=0.85)
    B((35, 54), (37, 63), width=0.85)
    B((50, 52), (46, 66), width=1.05)
    B((55, 52), (53, 64.5), width=0.85)
    B((62, 52), (67, 68), width=1.05)
    B((66, 52), (70, 66), width=0.85)
    B((44.5, 66), (51, 65.2), width=0.95)
    B((65.5, 68), (72, 66.4), width=0.95)
    poly(
        [
            (46, 28),
            (42, 34),
            (43, 48),
            (48, 54),
            (68, 54),
            (73, 46),
            (74, 34),
            (68, 28),
            (60, 24),
            (52, 24),
        ],
        width=1.2,
    )
    B((57, 25), (57, 53), width=0.7)
    B((46, 32), (38, 46), width=0.95)
    B((38, 46), (42, 50), width=0.8)
    B((70, 32), (78, 48), width=0.95)
    B((78, 48), (73, 52), width=0.8)
    B((52, 24), (51, 18), width=0.95)
    B((62, 24), (63, 18), width=0.95)
    E(56, 17.6, 12, 2.8, width=1.4, color=BLUE)
    C([(45.2, 16.8), (48, 9.6), (56, 7.8), (64, 9.8), (66.8, 17)], width=1.4, color=BLUE)
    B((47.5, 15.6), (64.5, 15.4), width=0.7, color=BLUE)


def room(spec):
    sheet = Sheet(spec["w"], spec["h"])
    structure(sheet, spec["floor"], spec["floor_x0"], spec["floor_x1"], spec["corner"], spec["corner_top"])
    pin = spec["pin"]
    pinboard(sheet, *pin)
    fr = spec["frame"]
    inner = frame(sheet, *fr)
    b = spec["building"]
    building_desk(sheet, floor=spec["floor"], **b)
    w = spec["writing"]
    writing_desk(sheet, floor=spec["floor"], **w)
    t = spec["table"]
    making_table(sheet, *t, floor=spec["floor"])
    walk(sheet, inner)
    return sheet


WINDOW = {
    "w": 1280,
    "h": 720,
    "floor": 676,
    "floor_x0": 36,
    "floor_x1": 1244,
        "corner": 448,
    "corner_top": 28,
    "table": (228, 548, 188, 50),
        "writing": {"x": 470, "y": 478, "w": 400, "d": 72},
        "building": {"x": 888, "y": 392, "w": 340, "d": 58, "monitors": 3},
    "pin": (528, 52, 330, 164),
    "frame": (1044, 28, 204, 176),
}

BASE = {
    "w": 1280,
    "h": 720,
    "floor": 684,
    "floor_x0": 28,
    "floor_x1": 1252,
        "corner": 392,
    "corner_top": 24,
    "table": (196, 572, 168, 46),
        "writing": {"x": 430, "y": 500, "w": 470, "d": 74},
        "building": {"x": 820, "y": 348, "w": 390, "d": 52, "monitors": 3, "foot": 488},
    "pin": (548, 58, 300, 158),
    "frame": (1056, 32, 196, 170),
}

LOFT = {
    "w": 1280,
    "h": 720,
    "floor": 668,
    "floor_x0": 32,
    "floor_x1": 1248,
        "corner": 1232,
    "corner_top": 36,
    "table": (210, 552, 176, 48),
        "writing": {"x": 690, "y": 486, "w": 470, "d": 70},
        "building": {"x": 500, "y": 328, "w": 420, "d": 50, "monitors": 3, "foot": 468},
    "pin": (286, 46, 250, 150),
    "frame": (36, 32, 214, 184),
}


def stack_sheet():
    sheet = Sheet(560, 2040)
    making_table(sheet, 280, 230, 190, 46, floor=430)
    writing_desk(sheet, 70, 500, 410, 64, floor=860)
    building_desk(sheet, 55, 1080, 440, 52, floor=1340, monitors=3)
    pinboard(sheet, 70, 1400, 420, 200)
    inner = frame(sheet, 120, 1660, 320, 280)
    walk(sheet, inner)
    return sheet


def portrait():
    sheet = Sheet(760, 960)
    inner = frame(sheet, 70, 48, 620, 860)
    # A larger, quieter ground so the figure can sit in the frame like a study.
    walk(sheet, inner)
    return sheet


HOTSPOTS = {
    "window": [
        ("making", "making/", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [20, 360, 400, 340], [48, 392], "above"),
        ("writing", "writing/", "Writing", "Writing. Essays.", [455, 455, 430, 245], [640, 470], "above"),
        ("building", "building/", "Building", "Building. Projects, code, and startups.", [870, 250, 390, 250], [900, 268], "above"),
        ("now", "now/", "Now", "Now. What's happening right now.", [512, 40, 360, 190], [536, 48], "above"),
        ("about", "about/", "About", "About. A framed sketch, opening the bio and CV.", [1030, 16, 236, 200], [1036, 48], "left"),
    ],
    "base": [
        ("making", "making/", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [12, 390, 370, 320], [36, 430], "above"),
        ("writing", "writing/", "Writing", "Writing. Essays.", [410, 480, 500, 230], [438, 492], "above"),
        ("building", "building/", "Building", "Building. Projects, code, and startups.", [800, 210, 450, 230], [832, 228], "above"),
        ("now", "now/", "Now", "Now. What's happening right now.", [530, 44, 330, 186], [556, 54], "above"),
        ("about", "about/", "About", "About. A framed sketch, opening the bio and CV.", [1040, 18, 226, 196], [1048, 52], "left"),
    ],
    "loft": [
        ("making", "making/", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [16, 390, 390, 310], [40, 420], "above"),
        ("writing", "writing/", "Writing", "Writing. Essays.", [670, 460, 560, 240], [700, 476], "above"),
        ("building", "building/", "Building", "Building. Projects, code, and startups.", [480, 200, 470, 220], [512, 214], "above"),
        ("now", "now/", "Now", "Now. What's happening right now.", [270, 34, 280, 176], [294, 42], "above"),
        ("about", "about/", "About", "About. A framed sketch, opening the bio and CV.", [20, 18, 246, 214], [258, 48], "right"),
    ],
    "stack": [
        ("making", "making/", "Making", "Making. Music, pottery, clothing, jewellery, and photography.", [24, 40, 512, 400], [40, 36], "below"),
        ("writing", "writing/", "Writing", "Writing. Essays.", [24, 470, 512, 400], [40, 468], "below"),
        ("building", "building/", "Building", "Building. Projects, code, and startups.", [24, 940, 512, 410], [40, 936], "below"),
        ("now", "now/", "Now", "Now. What's happening right now.", [40, 1380, 480, 240], [56, 1376], "below"),
        ("about", "about/", "About", "About. A framed sketch, opening the bio and CV.", [80, 1640, 400, 360], [96, 1636], "below"),
    ],
}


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
    sizes = {
        "window": (1280, 720, "assets/room/window.svg"),
        "base": (1280, 720, "assets/room/base.svg"),
        "loft": (1280, 720, "assets/room/loft.svg"),
        "stack": (560, 2040, "assets/room/stack.svg"),
    }
    for vid, (w, h, strokes) in sizes.items():
        entry = by_id.get(vid)
        if entry is None:
            entry = {"id": vid, "pool": vid != "stack"}
            data["variants"].append(entry)
            by_id[vid] = entry
        entry["width"] = w
        entry["height"] = h
        entry["strokes"] = strokes
        entry["lineart"] = True
        entry["pool"] = vid != "stack" and vid in ("window", "base", "loft")
        entry["hotspots"] = [hotspot(row) for row in HOTSPOTS[vid]]
        if vid == "stack":
            entry["pool"] = False
    path.write_text(json.dumps(data, indent=2) + "\n")


def studies():
    out = ROOT / "assets" / "studies"

    def save(name, sheet):
        # Study plates are finished drawings, not the room animation.
        text = sheet.svg().replace(' class="ink reveal"', "").replace(' class="ink reveal blue"', "")
        text = text.replace(' data-order="0"', "")
        # Drop animation metadata; keep the strokes.
        import re

        text = re.sub(r'\sdata-order="\d+"', "", text)
        text = re.sub(r'\sdata-kind="[^"]*"', "", text)
        text = re.sub(r'\sdata-group="[^"]*"', "", text)
        text = text.replace(' class=""', "")
        (out / name).write_text(text)

    bowl_s = Sheet(800, 800)
    bowl(bowl_s, 400, 520, 340, group="study")
    save("bowl.svg", bowl_s)

    vase_s = Sheet(800, 800)
    vase(vase_s, 400, 640, 460, 220, group="study")
    save("vase.svg", vase_s)

    cup_s = Sheet(800, 800)
    cup = Sheet(800, 800)
    cup.ell(390, 250, 210, 36, "object", "study", width=1.3)
    cup.curve(
        [(180, 250), (170, 420), (230, 560), (390, 575), (550, 560), (610, 420), (600, 250)],
        "object",
        "study",
        width=1.3,
    )
    cup.curve([(600, 340), (690, 360), (688, 460), (600, 470)], "object", "study", width=1.15)
    cup.ell(390, 575, 70, 16, "object", "study", width=1.0)
    save("cup.svg", cup)

    ring = Sheet(800, 800)
    ring.ell(400, 420, 150, 150, "object", "study", width=1.35)
    ring.ell(400, 420, 112, 112, "object", "study", width=1.0)
    ring.ell(400, 250, 28, 34, "object", "study", width=1.15)
    ring.curve([(372, 278), (400, 300), (428, 278)], "object", "study", width=0.9)
    save("ring.svg", ring)

    neck = Sheet(800, 800)
    neck.curve(
        [(160, 220), (220, 520), (400, 620), (580, 520), (640, 220)],
        "object",
        "study",
        width=1.25,
    )
    neck.ell(400, 640, 36, 48, "object", "study", width=1.2)
    neck.ell(400, 640, 16, 22, "object", "study", width=0.85)
    neck.ell(230, 250, 8, 8, "object", "study", width=0.8)
    neck.ell(570, 250, 8, 8, "object", "study", width=0.8)
    save("necklace.svg", neck)

    brace = Sheet(800, 800)
    brace.ell(400, 400, 230, 150, "object", "study", width=1.35)
    brace.ell(400, 400, 188, 112, "object", "study", width=1.0)
    for i, ang in enumerate(range(0, 360, 30)):
        rad = math.radians(ang)
        cx = 400 + math.cos(rad) * 208
        cy = 400 + math.sin(rad) * 130
        brace.ell(cx, cy, 7, 5, "object", "study", width=0.75)
    save("bracelet.svg", brace)

    def garment(draw):
        s = Sheet(640, 860)
        draw(s)
        return s

    def coat(s):
        s.curve(
            [(250, 120), (200, 150), (170, 230), (150, 520), (190, 700), (320, 720), (450, 700), (490, 520), (470, 230), (430, 150), (390, 120), (320, 150)],
            "object",
            "study",
            closed=True,
            width=1.3,
        )
        s.curve([(300, 150), (280, 230), (300, 360), (320, 230), (345, 150)], "object", "study", width=1.0)
        s.bow((230, 200), (120, 430), "object", "study", width=1.15)
        s.bow((410, 200), (520, 430), "object", "study", width=1.15)
        s.bow((190, 430), (250, 470), "object", "study", width=1.0)
        s.bow((450, 430), (390, 470), "object", "study", width=1.0)
        s.bow((230, 520), (410, 530), "object", "study", width=0.8)

    def shirt(s):
        s.curve([(250, 150), (220, 190), (230, 250), (320, 230), (410, 250), (420, 190), (390, 150), (320, 175)], "object", "study", closed=True, width=1.15)
        s.curve(
            [(235, 240), (200, 280), (190, 620), (230, 700), (410, 700), (450, 620), (440, 280), (405, 240)],
            "object",
            "study",
            width=1.25,
        )
        s.bow((230, 250), (80, 390), "object", "study", width=1.1)
        s.bow((410, 250), (560, 390), "object", "study", width=1.1)
        s.bow((120, 400), (190, 430), "object", "study", width=1.0)
        s.bow((520, 400), (450, 430), "object", "study", width=1.0)
        s.bow((280, 250), (280, 520), "object", "study", width=0.75)

    def trousers(s):
        s.curve([(200, 160), (180, 190), (200, 210), (440, 210), (460, 190), (440, 160)], "object", "study", closed=True, width=1.15)
        s.curve([(210, 205), (190, 360), (200, 680), (300, 690), (320, 360), (320, 210)], "object", "study", width=1.2)
        s.curve([(320, 210), (320, 360), (340, 690), (450, 680), (450, 360), (430, 205)], "object", "study", width=1.2)

    save("coat.svg", garment(coat))
    save("shirt.svg", garment(shirt))
    save("trousers.svg", garment(trousers))

    still1 = Sheet(1600, 900)
    still1.bow((80, 640), (1520, 655), "object", "study", amt=2, width=1.2)
    still1.bow((180, 80), (180, 640), "object", "study", width=1.0)
    still1.bow((460, 80), (460, 640), "object", "study", width=1.0)
    still1.bow((180, 200), (460, 214), "object", "study", width=0.8)
    bowl(still1, 980, 640, 280, group="study")
    vase(still1, 1280, 640, 220, 90, group="study")
    save("still-bowl.svg", still1)

    still2 = Sheet(1600, 900)
    still2.rect(180, 140, 1240, 640, "object", "study", amt=0.8, width=1.2)
    stacks = ((260, 220, 520, 360), (620, 250, 480, 340), (300, 460, 700, 220))
    for x, y, w, h in stacks:
        for i in range(4):
            still2.rect(x + i * 8, y - i * 7, w, h, "object", "study", amt=0.4, width=0.9)
    save("still-desk.svg", still2)

    still3 = Sheet(1600, 900)
    still3.bow((120, 700), (1480, 720), "object", "study", amt=2, width=1.2)
    still3.bow((520, 60), (500, 700), "object", "study", width=1.15)
    still3.bow((520, 250), (1400, 280), "object", "study", width=0.9)
    still3.rect(860, 430, 70, 16, "object", "study", width=1.0)
    still3.bow((875, 446), (872, 680), "object", "study", width=1.0)
    still3.bow((915, 446), (918, 680), "object", "study", width=1.0)
    still3.bow((868, 360), (868, 430), "object", "study", width=1.05)
    still3.bow((922, 360), (922, 430), "object", "study", width=1.05)
    still3.bow((860, 360), (930, 358), "object", "study", width=1.1)
    save("still-corner.svg", still3)


def main():
    room(WINDOW).save(ROOT / "assets" / "room" / "window.svg")
    room(BASE).save(ROOT / "assets" / "room" / "base.svg")
    room(LOFT).save(ROOT / "assets" / "room" / "loft.svg")
    stack_sheet().save(ROOT / "assets" / "room" / "stack.svg")
    portrait().save(ROOT / "assets" / "room" / "portrait.svg")
    studies()
    patch_variants()
    print("drew window, base, loft, stack, portrait, studies")


if __name__ == "__main__":
    main()
