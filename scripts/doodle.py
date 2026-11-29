#!/usr/bin/env python3
"""Regenerate the homepage room drawing inside index.html.

Placements live in WIDE and STACK. Hidden-hint markup between the
hint markers is kept if you regenerate.
"""

import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"

INK = "#16181f"


class Pen:
    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.paths = []
        self.klass = "ink"

    def line(self, x1, y1, x2, y2, sw=2.25, amp=1.85, passes=2):
        dist = math.hypot(x2 - x1, y2 - y1) or 1
        ang = math.atan2(y2 - y1, x2 - x1)
        px, py = -math.sin(ang), math.cos(ang)
        steps = max(2, int(dist / 14))
        for p in range(passes):
            if p == 0:
                ox = oy = 0
                wobble = amp
                width = sw
            else:
                mag = self.rnd.uniform(1.8, 3.4)
                if self.rnd.random() < 0.5:
                    mag = -mag
                ox, oy = px * mag, py * mag
                wobble = amp * 1.15
                width = max(1.15, sw * 0.7)
            self.paths.append(
                (self._wobble(x1 + ox, y1 + oy, x2 + ox, y2 + oy, wobble, steps), width, self.klass)
            )

    def shade(self, x, y, w, h, n=14):
        for _ in range(n):
            x1 = x + self.rnd.uniform(0, w)
            y1 = y + self.rnd.uniform(0, h)
            length = self.rnd.uniform(12, max(16, min(w * 0.45, 34)))
            self.line(
                x1,
                y1,
                x1 + length,
                y1 + self.rnd.uniform(-2, 7),
                sw=1.15,
                amp=0.85,
                passes=1,
            )

    def poly(self, pts, sw=2.15, amp=1.25, passes=2):
        for i in range(len(pts) - 1):
            self.line(*pts[i], *pts[i + 1], sw=sw, amp=amp, passes=passes)

    def box(self, x, y, w, h, sw=2.15, amp=1.2):
        j = lambda: self.rnd.uniform(-1.4, 1.4)
        self.line(x - 2, y + j(), x + w + 3, y + j(), sw, amp)
        self.line(x + w + j(), y - 2, x + w + j(), y + h + 3, sw, amp)
        self.line(x + w + 2, y + h + j(), x - 3, y + h + j(), sw, amp)
        self.line(x + j(), y + h + 2, x + j(), y - 3, sw, amp)

    def circ(self, cx, cy, r, sw=2.0, amp=1.0, passes=2):
        segs = 11 if r > 12 else 8
        start = self.rnd.uniform(0, 0.5)
        pts = []
        for i in range(segs + 2):
            a = start + (i / segs) * math.tau
            rr = r + self.rnd.uniform(-amp, amp) * 0.35
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        self.poly(pts, sw=sw, amp=amp * 0.45, passes=passes)

    def curve(self, anchors, sw=2.0, amp=1.15, passes=2):
        pts = []
        steps = 8
        for i in range(len(anchors) - 1):
            x1, y1 = anchors[i]
            x2, y2 = anchors[i + 1]
            mx = (x1 + x2) / 2 + self.rnd.uniform(-4, 4)
            my = (y1 + y2) / 2 + self.rnd.uniform(-4, 4)
            for s in range(steps):
                t = s / steps
                u = 1 - t
                pts.append((u * u * x1 + 2 * u * t * mx + t * t * x2,
                            u * u * y1 + 2 * u * t * my + t * t * y2))
        pts.append(anchors[-1])
        self.poly(pts, sw=sw, amp=amp, passes=passes)

    def _wobble(self, x1, y1, x2, y2, amp, steps):
        ang = math.atan2(y2 - y1, x2 - x1) + math.pi / 2
        pts = []
        for i in range(steps + 1):
            t = i / steps
            x = x1 + (x2 - x1) * t
            y = y1 + (y2 - y1) * t
            if 0 < i < steps:
                j = self.rnd.uniform(-amp, amp)
                x += math.cos(ang) * j
                y += math.sin(ang) * j
            pts.append((round(x, 1), round(y, 1)))
        d = f"M {pts[0][0]} {pts[0][1]}"
        for x, y in pts[1:]:
            d += f" L {x} {y}"
        return d


def shelf():
    p = Pen(2)
    p.line(-12, -3, 224, -9, sw=2.5, amp=1.9)
    p.line(-8, 7, 226, 1, sw=2.15, amp=1.65)
    p.line(-4, 14, 220, 8, sw=1.45, amp=1.25, passes=1)
    p.line(-12, -3, -4, 14, sw=1.7, amp=0.7, passes=1)
    p.line(224, -9, 218, 8, sw=1.7, amp=0.7, passes=1)
    p.line(18, 2, 170, -3, sw=1.15, amp=1.0, passes=1)
    p.line(40, 8, 120, 5, sw=1.05, amp=0.8, passes=1)
    # Small wall brackets: a plate on the wall and a short diagonal, not legs.
    for bx in (46, 168):
        p.line(bx, -6, bx + 2, 26, sw=1.9, amp=0.85)
        p.line(bx + 1, 24, bx + 34, 8, sw=1.75, amp=0.8)
        p.line(bx + 4, 10, bx + 32, 7, sw=1.3, amp=0.55, passes=1)
    return p.paths


def camera():
    p = Pen(5)
    p.box(0, 18, 82, 46, sw=2.25, amp=1.35)
    p.poly([(18, 18), (20, 2), (50, 1), (54, 18)], sw=2.05, amp=1.15)
    p.box(26, 3, 18, 12, sw=1.45, amp=0.75)
    p.circ(42, 42, 16, sw=2.3, amp=1.05)
    p.circ(42, 42, 10, sw=1.65, amp=0.75)
    p.circ(42, 42, 4, sw=1.35, amp=0.4, passes=1)
    p.line(8, 30, 24, 28, sw=1.2, amp=0.55, passes=1)
    p.circ(68, 30, 2.6, sw=1.25, amp=0.3, passes=1)
    p.line(2, 24, 2, 36, sw=1.55, amp=0.45, passes=1)
    return p.paths


def pot():
    p = Pen(9)
    p.curve([(4, 16), (16, 4), (38, 4), (52, 16)], sw=2.2, amp=1.1)
    p.curve([(8, 18), (18, 24), (38, 24), (48, 17)], sw=1.65, amp=0.85)
    p.curve([(6, 18), (-2, 34), (8, 50), (28, 58)], sw=2.25, amp=1.4)
    p.curve([(50, 18), (60, 32), (50, 50), (28, 58)], sw=2.25, amp=1.4)
    p.line(12, 56, 44, 57, sw=2.0, amp=0.85)
    p.line(16, 62, 40, 63, sw=1.45, amp=0.65, passes=1)
    p.curve([(20, 28), (16, 40), (24, 48)], sw=1.15, amp=0.85, passes=1)
    p.line(32, 30, 36, 46, sw=1.05, amp=0.7, passes=1)
    return p.paths


def chair():
    """Three-quarter view, seat opening toward the right (the desk)."""
    p = Pen(11)
    # Back posts. The right-hand one is farther, so the chair faces the desk.
    p.line(6, -98, -2, 118, sw=2.7, amp=1.45)
    p.line(20, -92, 14, 112, sw=2.2, amp=1.3)
    p.line(40, -78, 36, 108, sw=1.85, amp=1.15)
    p.line(4, -96, 44, -70, sw=2.5, amp=1.15)
    p.line(14, -82, 40, -60, sw=1.75, amp=0.95)
    p.line(18, -80, 16, 2, sw=1.8, amp=0.95)
    p.line(30, -72, 28, 6, sw=1.5, amp=0.8)
    # Seat plane, front edge toward the desk.
    p.line(2, 8, 102, 22, sw=2.65, amp=1.25)
    p.line(34, 0, 116, 12, sw=2.15, amp=1.1)
    p.line(102, 22, 116, 12, sw=1.9, amp=0.7)
    p.line(6, 18, 98, 32, sw=2.15, amp=1.05)
    # Front legs, the pair nearer the desk.
    p.line(92, 22, 100, 122, sw=2.6, amp=1.35)
    p.line(108, 16, 118, 118, sw=2.2, amp=1.2)
    p.line(10, 64, 96, 76, sw=1.75, amp=0.9)
    p.line(4, 104, 102, 114, sw=1.65, amp=0.85)
    return p.paths


def desk():
    p = Pen(13)
    p.line(-8, -2, 360, -14, sw=2.55, amp=1.75)
    p.line(-2, 8, 354, -2, sw=2.1, amp=1.5)
    p.line(4, 16, 348, 6, sw=1.5, amp=1.2, passes=1)
    p.line(-8, -2, 2, 16, sw=1.65, amp=0.55, passes=1)
    p.line(360, -14, 350, 6, sw=1.65, amp=0.55, passes=1)
    p.line(28, 16, 12, 136, sw=2.25, amp=1.45)
    p.line(40, 14, 26, 130, sw=1.7, amp=1.25)
    p.line(6, 132, 32, 140, sw=1.75, amp=0.75, passes=1)
    p.line(318, 4, 338, 128, sw=2.25, amp=1.45)
    p.line(304, 6, 322, 124, sw=1.7, amp=1.2)
    p.line(314, 124, 346, 132, sw=1.75, amp=0.75, passes=1)
    p.line(32, 22, 308, 12, sw=1.4, amp=1.05, passes=1)
    p.box(68, 28, 124, 42, sw=1.65, amp=1.1)
    p.circ(128, 50, 4.2, sw=1.5, amp=0.45, passes=1)
    p.line(48, 2, 250, -8, sw=1.1, amp=0.9, passes=1)
    return p.paths


def laptop():
    p = Pen(17)
    p.poly([(4, 10), (124, 0), (136, 22), (-2, 32), (4, 10)], sw=2.2, amp=1.2)
    x = 16
    while x < 108:
        p.line(x, 16, x + 8, 15, sw=1.15, amp=0.35, passes=1)
        x += 12
    p.box(50, 20, 26, 8, sw=1.25, amp=0.5)
    p.poly([(14, 8), (24, -78), (116, -92), (124, 0)], sw=2.3, amp=1.25)
    p.poly([(30, -4), (38, -62), (104, -72), (110, -6)], sw=1.5, amp=0.95)
    p.line(8, 10, 30, 6, sw=1.55, amp=0.5)
    p.circ(18, 9, 2.3, sw=1.2, amp=0.3, passes=1)
    return p.paths


def player():
    p = Pen(19)
    p.box(0, 0, 136, 100, sw=2.25, amp=1.25)
    p.line(10, 98, 18, 108, sw=1.55, amp=0.45, passes=1)
    p.line(118, 98, 128, 108, sw=1.55, amp=0.45, passes=1)
    p.circ(60, 54, 34, sw=2.2, amp=1.1)
    p.circ(60, 54, 24, sw=1.4, amp=0.75, passes=1)
    p.circ(60, 54, 14, sw=1.3, amp=0.6, passes=1)
    p.circ(60, 54, 4.5, sw=1.45, amp=0.35, passes=1)
    p.line(108, 16, 80, 44, sw=2.05, amp=0.9)
    p.line(80, 44, 70, 54, sw=1.75, amp=0.65)
    p.circ(108, 16, 5.2, sw=1.55, amp=0.4)
    p.line(68, 52, 62, 60, sw=1.45, amp=0.4, passes=1)
    p.circ(118, 78, 5.2, sw=1.45, amp=0.4, passes=1)
    p.circ(122, 58, 3.5, sw=1.25, amp=0.35, passes=1)
    p.line(12, 14, 50, 10, sw=1.1, amp=0.65, passes=1)
    return p.paths


def pinboard():
    p = Pen(23)
    p.box(-6, -6, 230, 170, sw=2.35, amp=1.3)
    p.box(6, 6, 206, 148, sw=1.55, amp=1.05)
    for _ in range(8):
        x = p.rnd.uniform(20, 190)
        y = p.rnd.uniform(18, 132)
        p.line(x, y, x + p.rnd.uniform(8, 18), y + p.rnd.uniform(-4, 5), sw=1.05, amp=0.65, passes=1)

    def note(x, y, w, h, deg):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        ox, oy = x + w / 2, y + h / 2

        def spin(px, py):
            dx, dy = px - ox, py - oy
            return (ox + dx * c - dy * s, oy + dx * s + dy * c)

        corners = [spin(*pt) for pt in ((x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y))]
        p.poly(corners, sw=1.7, amp=0.95, passes=2)
        a1, a2 = spin(x + 8, y + 16), spin(x + w - 8, y + 18)
        b1, b2 = spin(x + 8, y + 28), spin(x + w - 14, y + 30)
        p.line(*a1, *a2, sw=1.15, amp=0.6, passes=1)
        p.line(*b1, *b2, sw=1.1, amp=0.55, passes=1)
        pin = spin(x + w / 2, y + 3)
        p.circ(pin[0], pin[1], 3.3, sw=1.35, amp=0.35, passes=1)

    note(18, 26, 68, 50, -8)
    note(100, 18, 58, 44, 6)
    note(46, 84, 78, 48, -3)
    p.curve([(48, 32), (112, 50), (156, 34)], sw=1.1, amp=0.75, passes=1)
    return p.paths


def door():
    p = Pen(29)
    p.box(-12, -10, 152, 586, sw=2.45, amp=1.35)
    p.box(6, 6, 116, 552, sw=2.15, amp=1.2)
    p.box(20, 26, 88, 200, sw=1.75, amp=1.05)
    p.box(30, 42, 68, 168, sw=1.25, amp=0.8)
    p.box(20, 252, 88, 236, sw=1.75, amp=1.05)
    p.box(30, 270, 68, 200, sw=1.25, amp=0.8)
    p.circ(104, 308, 12, sw=2.05, amp=0.6)
    p.circ(104, 308, 5, sw=1.6, amp=0.4)
    p.line(104, 300, 122, 294, sw=2.05, amp=0.55)
    for hy in (54, 292, 512):
        p.line(-10, hy, 12, hy + 1, sw=1.75, amp=0.45)
        p.line(-10, hy + 11, 12, hy + 12, sw=1.5, amp=0.4, passes=1)
    p.line(40, 78, 46, 200, sw=1.05, amp=1.0, passes=1)
    p.line(38, 330, 48, 490, sw=1.05, amp=0.95, passes=1)
    return p.paths


SHAPES = {
    "shelf": shelf,
    "camera": camera,
    "pot": pot,
    "chair": chair,
    "desk": desk,
    "laptop": laptop,
    "player": player,
    "pin": pinboard,
    "door": door,
}


def arrow(x1, y1, x2, y2, bend, seed, fine=False):
    p = Pen(seed)
    dist = math.hypot(x2 - x1, y2 - y1) or 1
    nx, ny = -(y2 - y1) / dist, (x2 - x1) / dist
    cx, cy = (x1 + x2) / 2 + nx * bend, (y1 + y2) / 2 + ny * bend
    pts = []
    steps = 16
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        pts.append((
            u * u * x1 + 2 * u * t * cx + t * t * x2,
            u * u * y1 + 2 * u * t * cy + t * t * y2,
        ))
    sw = 1.2 if fine else 1.7
    amp = 0.4 if fine else 0.75
    passes = 1 if fine else 2
    p.poly(pts, sw=sw, amp=amp, passes=passes)
    ang = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0])
    ah = 11 if fine else 13
    p.line(x2, y2, x2 - ah * math.cos(ang - 0.45), y2 - ah * math.sin(ang - 0.45), sw=sw, amp=0.25, passes=1)
    p.line(x2, y2, x2 - ah * math.cos(ang + 0.45), y2 - ah * math.sin(ang + 0.45), sw=sw, amp=0.25, passes=1)
    return p.paths


def floor_and_cables(kind):
    p = Pen(41 if kind == "wide" else 47)
    if kind == "wide":
        floor_y = 880
        p.line(46, 28, 40, floor_y, sw=1.05, amp=0.55, passes=1)
        p.line(40, floor_y, 1570, floor_y - 3, sw=1.15, amp=0.65, passes=1)
        p.line(38, floor_y - 10, 48, floor_y + 6, sw=1.0, amp=0.4, passes=1)
        shades = []
        cables = []
    else:
        # Stacked panels: a short floor under each thing that stands, a wall tick behind the shelf.
        p.line(18, 36, 16, 300, sw=1.15, amp=1.5, passes=1)
        p.line(14, 758, 340, 764, sw=1.35, amp=1.7, passes=2)
        p.line(20, 1164, 400, 1172, sw=1.35, amp=1.7, passes=2)
        p.line(120, 2072, 280, 2078, sw=1.35, amp=1.6, passes=2)
        shades = [(150, 754, 140, 28, 14), (30, 1160, 260, 32, 18), (150, 2066, 110, 26, 10)]
        cables = [((48, 1190), 150, 2, 8)]
    for x, y, w, h, n in shades:
        p.shade(x, y, w, h, n)
    for (x, y), length, waves, amp in cables:
        pts = []
        steps = waves * 7
        for i in range(steps + 1):
            t = i / steps
            pts.append((
                x + t * length + p.rnd.uniform(-0.4, 0.4),
                y + math.sin(t * waves * math.tau) * amp + p.rnd.uniform(-0.6, 0.6),
            ))
        p.poly(pts, sw=1.35, amp=0.7, passes=2)
    return p.paths


def oval(p, cx, cy, rx, ry, sw=1.25, amp=0.32):
    pts = []
    n = 30
    for i in range(n + 1):
        a = (i / n) * math.tau
        pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
    p.poly(pts, sw=sw, amp=amp, passes=1)


def quad(p, pts, sw=1.25, amp=0.32):
    p.poly(list(pts) + [pts[0]], sw=sw, amp=amp, passes=1)


def wash(p, pts):
    d = "M {:.1f} {:.1f}".format(*pts[0])
    for x, y in pts[1:]:
        d += " L {:.1f} {:.1f}".format(x, y)
    d += " Z"
    p.paths.append((d, 0.4, "wash"))


def graphite(p, x, y, w, h, gap=4.5, tilt=6):
    saved = p.klass
    p.klass = "shade"
    yy = 0.0
    while yy < h:
        p.line(x, y + yy, x + w, y + yy + tilt, sw=0.65, amp=0.12, passes=1)
        yy += gap
    p.klass = saved


def vase(p, x, y, h, w):
    oval(p, x, y + 7, w * 0.52, w * 0.16, sw=1.15)
    p.poly(
        [
            (x - w * 0.42, y + 9),
            (x - w * 0.72, y + h * 0.48),
            (x - w * 0.38, y + h),
            (x + w * 0.38, y + h),
            (x + w * 0.72, y + h * 0.48),
            (x + w * 0.42, y + 9),
        ],
        sw=1.2,
        amp=0.28,
        passes=1,
    )
    p.line(x - w * 0.32, y + h + 1, x + w * 0.32, y + h + 2, sw=1.15, amp=0.25, passes=1)
    saved = p.klass
    p.klass = "shade"
    for i in range(7):
        yy = y + 16 + i * (h / 8)
        p.line(x + 2, yy, x + w * 0.42, yy + 3, sw=0.6, amp=0.12, passes=1)
    p.klass = saved


def camera_fine(p, x, y):
    quad(p, [(x, y + 16), (x + 78, y + 12), (x + 82, y + 48), (x + 2, y + 52)], sw=1.25)
    p.poly([(x + 18, y + 16), (x + 22, y + 2), (x + 48, y + 1), (x + 52, y + 15)], sw=1.15, amp=0.25, passes=1)
    oval(p, x + 40, y + 34, 14, 12, sw=1.3)
    oval(p, x + 40, y + 34, 7, 6, sw=1.05)
    oval(p, x + 40, y + 34, 2.4, 2.2, sw=0.9)
    graphite(p, x + 48, y + 20, 28, 26, gap=4, tilt=2)


def dress_sketch(p, x, y, s=1):
    p.poly(
        [
            (x, y),
            (x - 7 * s, y + 8 * s),
            (x - 16 * s, y + 16 * s),
            (x - 12 * s, y + 46 * s),
            (x + 12 * s, y + 46 * s),
            (x + 16 * s, y + 16 * s),
            (x + 7 * s, y + 8 * s),
            (x, y),
        ],
        sw=0.85,
        amp=0.2,
        passes=1,
    )


def jewel_sketch(p, x, y, s=1):
    oval(p, x, y, 12 * s, 7 * s, sw=0.85, amp=0.2)
    p.line(x, y + 6 * s, x, y + 16 * s, sw=0.8, amp=0.2, passes=1)
    oval(p, x, y + 22 * s, 5 * s, 7 * s, sw=0.85, amp=0.2)


def making_world():
    p = Pen(81)
    oval(p, 290, 730, 220, 74, sw=1.45, amp=0.28)
    oval(p, 290, 744, 220, 74, sw=1.1, amp=0.28)
    p.poly([(268, 792), (312, 792), (330, 868), (250, 868), (268, 792)], sw=1.3, amp=0.3, passes=1)
    oval(p, 290, 872, 86, 16, sw=1.25, amp=0.28)
    graphite(p, 120, 760, 340, 48, gap=6, tilt=4)
    # decks
    quad(p, [(145, 668), (430, 654), (448, 716), (132, 728)], sw=1.3)
    oval(p, 215, 692, 36, 15, sw=1.25)
    oval(p, 215, 692, 10, 4.5, sw=1.0)
    oval(p, 355, 686, 36, 15, sw=1.25)
    oval(p, 355, 686, 10, 4.5, sw=1.0)
    for kx in (262, 282, 302):
        oval(p, kx, 698, 5, 3, sw=0.95)
    p.line(190, 676, 236, 688, sw=1.0, amp=0.25, passes=1)
    p.line(330, 670, 376, 682, sw=1.0, amp=0.25, passes=1)
    vase(p, 430, 648, 92, 32)
    vase(p, 188, 690, 58, 24)
    quad(p, [(155, 752), (245, 742), (252, 818), (148, 826)], sw=1.05)
    dress_sketch(p, 198, 756, 0.95)
    quad(p, [(255, 768), (345, 760), (350, 828), (248, 836)], sw=1.05)
    jewel_sketch(p, 298, 784, 0.9)
    camera_fine(p, 360, 755)
    return p.paths


def sheet(p, pts, lines=4):
    quad(p, pts, sw=1.0, amp=0.25)
    x1, y1 = pts[0]
    x2, y2 = pts[1]
    for i in range(lines):
        t = 0.28 + i * 0.14
        p.line(
            x1 + (pts[3][0] - x1) * t,
            y1 + (pts[3][1] - y1) * t,
            x2 + (pts[2][0] - x2) * t,
            y2 + (pts[2][1] - y2) * t,
            sw=0.7,
            amp=0.15,
            passes=1,
        )


def writing_world():
    p = Pen(82)
    top = [(700, 690), (1140, 655), (1185, 790), (675, 825)]
    quad(p, top, sw=1.45, amp=0.3)
    p.line(718, 820, 700, 878, sw=1.4, amp=0.35, passes=1)
    p.line(740, 818, 726, 876, sw=1.15, amp=0.3, passes=1)
    p.line(1155, 788, 1172, 876, sw=1.4, amp=0.35, passes=1)
    p.line(1132, 786, 1148, 874, sw=1.15, amp=0.3, passes=1)
    graphite(p, 730, 800, 400, 22, gap=5, tilt=3)
    sheet(p, [(740, 700), (900, 688), (915, 760), (735, 772)], 4)
    sheet(p, [(880, 710), (1040, 698), (1055, 778), (870, 790)], 5)
    sheet(p, [(760, 748), (940, 738), (950, 802), (750, 810)], 3)
    # chair sits left of this desk, seat opening toward the papers
    chair_fine(p, 545, 762)
    return p.paths


def chair_fine(p, x, y):
    p.line(x + 4, y - 150, x - 4, y + 118, sw=1.7, amp=0.35, passes=1)
    p.line(x + 18, y - 144, x + 12, y + 112, sw=1.4, amp=0.3, passes=1)
    p.line(x + 36, y - 128, x + 32, y + 108, sw=1.25, amp=0.3, passes=1)
    p.line(x + 2, y - 148, x + 40, y - 122, sw=1.55, amp=0.3, passes=1)
    p.line(x + 16, y - 132, x + 22, y - 8, sw=1.15, amp=0.25, passes=1)
    p.line(x, y + 4, x + 96, y + 18, sw=1.65, amp=0.3, passes=1)
    p.line(x + 30, y - 4, x + 112, y + 8, sw=1.35, amp=0.28, passes=1)
    p.line(x + 96, y + 18, x + 112, y + 8, sw=1.2, amp=0.25, passes=1)
    p.line(x + 4, y + 14, x + 94, y + 28, sw=1.35, amp=0.28, passes=1)
    p.line(x + 90, y + 18, x + 98, y + 120, sw=1.65, amp=0.32, passes=1)
    p.line(x + 106, y + 12, x + 116, y + 116, sw=1.4, amp=0.3, passes=1)
    p.line(x + 8, y + 62, x + 92, y + 72, sw=1.15, amp=0.25, passes=1)
    graphite(p, x + 8, y + 20, 70, 36, gap=5, tilt=3)


def building_world():
    p = Pen(83)
    quad(p, [(1160, 720), (1560, 705), (1585, 820), (1145, 838)], sw=1.45, amp=0.28)
    p.line(1175, 830, 1162, 878, sw=1.35, amp=0.3, passes=1)
    p.line(1194, 828, 1184, 876, sw=1.15, amp=0.28, passes=1)
    p.line(1548, 812, 1564, 876, sw=1.35, amp=0.3, passes=1)
    p.line(1528, 810, 1542, 874, sw=1.15, amp=0.28, passes=1)
    def monitor(x, y, w, h):
        quad(p, [(x, y), (x + w, y + 4), (x + w + 4, y + h), (x - 2, y + h - 4)], sw=1.3)
        inset = [(x + 7, y + 8), (x + w - 8, y + 11), (x + w - 5, y + h - 10), (x + 6, y + h - 12)]
        wash(p, inset)
        quad(p, inset, sw=0.9, amp=0.2)
        p.line(x + w * 0.45, y + h, x + w * 0.48, y + h + 28, sw=1.15, amp=0.25, passes=1)
        p.line(x + w * 0.3, y + h + 28, x + w * 0.7, y + h + 30, sw=1.1, amp=0.25, passes=1)
        graphite(p, x + w * 0.72, y + 10, w * 0.22, h - 18, gap=4, tilt=2)
    monitor(1188, 520, 130, 150)
    monitor(1330, 490, 155, 175)
    monitor(1495, 545, 78, 140)
    # keyboard
    quad(p, [(1288, 760), (1488, 752), (1496, 778), (1284, 786)], sw=1.1)
    saved = p.klass
    x = 1300
    while x < 1475:
        p.line(x, 764, x + 6, 763, sw=0.7, amp=0.1, passes=1)
        x += 11
    # cables
    p.klass = "ink"
    p.curve([(1360, 690), (1340, 740), (1300, 800), (1280, 860)], sw=1.0, amp=0.35, passes=1)
    p.curve([(1460, 700), (1500, 760), (1520, 830), (1505, 870)], sw=1.0, amp=0.35, passes=1)
    p.klass = saved
    return p.paths


def pin_world():
    p = Pen(84)
    quad(p, [(690, 64), (980, 52), (992, 230), (678, 242)], sw=1.35, amp=0.3)
    quad(p, [(706, 80), (966, 70), (976, 214), (694, 224)], sw=1.0, amp=0.25)
    graphite(p, 720, 90, 230, 120, gap=7, tilt=4)
    def note(pts):
        quad(p, pts, sw=1.0, amp=0.22)
        for i in range(3):
            t = 0.35 + i * 0.16
            p.line(
                pts[0][0] + (pts[3][0] - pts[0][0]) * t,
                pts[0][1] + (pts[3][1] - pts[0][1]) * t,
                pts[1][0] + (pts[2][0] - pts[1][0]) * t,
                pts[1][1] + (pts[2][1] - pts[1][1]) * t,
                sw=0.65,
                amp=0.12,
                passes=1,
            )
        oval(p, (pts[0][0] + pts[1][0]) / 2, pts[0][1] + 4, 3.2, 3.2, sw=0.9)
    note([(730, 96), (820, 88), (828, 150), (724, 158)])
    note([(840, 86), (930, 92), (922, 148), (832, 142)])
    note([(760, 160), (900, 154), (908, 210), (754, 216)])
    p.curve([(770, 100), (860, 120), (900, 96)], sw=0.8, amp=0.25, passes=1)
    return p.paths


def frame_world():
    p = Pen(85)
    outer = [(1288, 58), (1528, 48), (1542, 400), (1272, 414)]
    inner = [(1312, 86), (1504, 78), (1514, 372), (1296, 384)]
    quad(p, outer, sw=1.55, amp=0.28)
    quad(p, inner, sw=1.15, amp=0.25)
    graphite(p, 1296, 70, 28, 320, gap=5, tilt=2)
    graphite(p, 1508, 64, 26, 320, gap=5, tilt=-2)
    return p.paths


SHAPES.update(
    {
        "making_world": making_world,
        "writing_world": writing_world,
        "building_world": building_world,
        "pin_world": pin_world,
        "frame_world": frame_world,
    }
)


# name, x, y, scale, rotate
WIDE = {
    "view": (1600, 960),
    "objects": [
        {
            "id": "making",
            "href": "making/",
            "label": "Making",
            "aria": "Making. Music, pottery, clothing, jewellery, and photography.",
            "label_at": (48, 520),
            "label_rot": -4,
            "underline": 180,
            "hit": (40, 470, 520, 430),
            "parts": [("making_world", 0, 0, 1, 0)],
            "arrow": (160, 500, 200, 640, 18, 101, True),
        },
        {
            "id": "writing",
            "href": "writing/",
            "label": "Writing",
            "aria": "Writing. Essays.",
            "label_at": (760, 500),
            "label_rot": -2,
            "underline": 180,
            "hit": (500, 460, 720, 440),
            "parts": [("writing_world", 0, 0, 1, 0)],
            "arrow": (820, 540, 880, 660, 16, 102, True),
        },
        {
            "id": "building",
            "href": "building/",
            "label": "Building",
            "aria": "Building. Projects, code, and startups.",
            "label_at": (1040, 430),
            "label_rot": -2,
            "underline": 200,
            "hit": (1080, 400, 520, 500),
            "parts": [("building_world", 0, 0, 1, 0)],
            "arrow": (1120, 470, 1175, 530, 14, 103, True),
        },
        {
            "id": "now",
            "href": "now/",
            "label": "Now",
            "aria": "Now. What's happening right now.",
            "label_at": (1020, 120),
            "label_rot": 3,
            "underline": 90,
            "hit": (660, 40, 460, 230),
            "parts": [("pin_world", 0, 0, 1, 0)],
            "arrow": (1010, 150, 990, 140, -10, 104, True),
        },
        {
            "id": "about",
            "href": "about/",
            "label": "About",
            "aria": "About. A framed painting, opening the bio and CV.",
            "label_at": (1100, 200),
            "label_rot": -3,
            "underline": 140,
            "hit": (1080, 40, 500, 400),
            "parts": [("frame_world", 0, 0, 1, 0)],
            "image": {"href": "assets/about/painting.webp", "x": 1318, "y": 92, "w": 186, "h": 274},
            "arrow": (1180, 230, 1268, 220, 12, 105, True),
        },
    ],
}

STACK = {
    "view": (460, 2100),
    "objects": [
        {
            "id": "making",
            "href": "making/",
            "label": "Making",
            "aria": "Making. Music, pottery, clothing, jewellery, and photography.",
            "label_at": (36, 360),
            "label_rot": -5,
            "underline": 168,
            "hit": (12, 30, 430, 370),
            "parts": [("shelf", 36, 188, 1.55, -0.6), ("camera", 68, 89, 1.55, -1.2), ("pot", 220, 90, 1.55, 2)],
            "arrow": (150, 338, 160, 268, 16, 201),
        },
        {
            "id": "writing",
            "href": "writing/",
            "label": "Writing",
            "aria": "Writing. Essays.",
            "label_at": (36, 500),
            "label_rot": 3,
            "underline": 180,
            "hit": (12, 460, 430, 360),
            "parts": [("chair", 150, 640, 1.0, 0)],
            "arrow": (170, 528, 180, 575, 12, 202),
        },
        {
            "id": "building",
            "href": "building/",
            "label": "Building",
            "aria": "Building. Projects, code, and startups.",
            "label_at": (28, 880),
            "label_rot": -3,
            "underline": 200,
            "hit": (8, 820, 440, 400),
            "parts": [
                ("desk", 28, 1040, 0.95, -0.4),
                ("laptop", 58, 1022, 0.82, -0.6),
                ("player", 248, 958, 0.82, 1.2),
            ],
            "arrow": (200, 910, 260, 960, 16, 203),
        },
        {
            "id": "now",
            "href": "now/",
            "label": "Now",
            "aria": "Now. What's happening right now.",
            "label_at": (28, 1248),
            "label_rot": 3,
            "underline": 90,
            "hit": (12, 1200, 430, 340),
            "parts": [("pin", 80, 1388, 1.05, -0.5)],
            "arrow": (110, 1280, 150, 1355, 14, 204),
        },
        {
            "id": "about",
            "href": "about/",
            "label": "About",
            "aria": "About. A short bio, with a CV inside.",
            "label_at": (28, 1620),
            "label_rot": -4,
            "underline": 140,
            "hit": (8, 1560, 440, 500),
            "parts": [("door", 160, 1788, 0.5, 0.3)],
            "arrow": (150, 1655, 200, 1748, 12, 205),
        },
    ],
}


def paths_xml(paths):
    buckets = {}
    for item in paths:
        if len(item) == 3:
            d, sw, cls = item
        else:
            d, sw, cls = item[0], item[1], "ink"
        key = (round(float(sw) * 2) / 2, cls)
        buckets.setdefault(key, []).append(d)
    return "".join(
        f'<path class="{cls}" d="{" ".join(ds)}" stroke-width="{sw:.2f}"/>'
        for (sw, cls), ds in buckets.items()
    )


def group_for(name, x, y, scale, rot):
    body = paths_xml(SHAPES[name]())
    return f'<g transform="translate({x} {y}) rotate({rot}) scale({scale})">{body}</g>'


def object_xml(obj):
    art = "".join(group_for(*part) for part in obj["parts"])
    im = obj.get("image")
    if im:
        art += (
            f'<image class="plate" href="{im["href"]}" x="{im["x"]}" y="{im["y"]}" '
            f'width="{im["w"]}" height="{im["h"]}" preserveAspectRatio="xMidYMid slice"/>'
        )
    arrows = paths_xml(arrow(*obj["arrow"]))
    lx, ly = obj["label_at"]
    ul = obj["underline"]
    hx, hy, hw, hh = obj["hit"]
    label = obj["label"]
    return f'''<a class="obj" data-draw="{obj["id"]}" href="{obj["href"]}" data-turn aria-label="{obj["aria"]}">
      <title>{obj["aria"]}</title>
      <rect class="hit" x="{hx}" y="{hy}" width="{hw}" height="{hh}"/>
      <g class="art">{art}</g>
      <g class="arrow">{arrows}</g>
      <g class="word" transform="translate({lx} {ly}) rotate({obj["label_rot"]})">
        <text class="label" x="0" y="0">{label}</text>
        <path class="underline" pathLength="1" d="M -2 10 C {ul * 0.35:.0f} 16, {ul * 0.7:.0f} 6, {ul:.0f} 12"/>
      </g>
    </a>'''


def scene_xml(kind):
    return f'<g data-draw="scene">{paths_xml(floor_and_cables(kind))}</g>'


def empty_hints(id_):
    return f'<g id="{id_}" class="hidden-hints" aria-hidden="true"></g>'


def svg_doc(spec, kind, hints_inner):
    w, h = spec["view"]
    klass = "room room-wide" if kind == "wide" else "room room-stack"
    objects = "\n".join(object_xml(o) for o in spec["objects"])
    return f'''<svg class="{klass}" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="group" aria-label="A drawn room">
  <!-- hidden-hints:{kind}:start -->
  {hints_inner}
  <!-- hidden-hints:{kind}:end -->
  {scene_xml(kind)}
  {objects}
</svg>'''


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">
  <title>Home</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <main class="sheet home">
    <h1 class="sr-only">Home</h1>
    <p class="sr-only">A drawn room. Choose Making, Writing, Building, Now, or About.</p>
    @@WIDE@@
    @@STACK@@
  </main>
  <script src="site.js"></script>
</body>
</html>
"""


def preserved(old, kind):
    if not old:
        return empty_hints("hidden-hints" if kind == "wide" else "hidden-hints-stack")
    m = re.search(rf"<!-- hidden-hints:{kind}:start -->(.*)<!-- hidden-hints:{kind}:end -->", old, re.S)
    if not m:
        return empty_hints("hidden-hints" if kind == "wide" else "hidden-hints-stack")
    inner = m.group(1).strip()
    return inner or empty_hints("hidden-hints" if kind == "wide" else "hidden-hints-stack")


def main():
    old = INDEX.read_text() if INDEX.exists() else ""
    wide = svg_doc(WIDE, "wide", preserved(old, "wide"))
    stack = svg_doc(STACK, "stack", preserved(old, "stack"))
    html = TEMPLATE.replace("@@WIDE@@", wide).replace("@@STACK@@", stack)
    INDEX.write_text(html)
    print(f"wrote {INDEX}")


if __name__ == "__main__":
    main()
