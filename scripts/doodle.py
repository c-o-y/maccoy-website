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
                (self._wobble(x1 + ox, y1 + oy, x2 + ox, y2 + oy, wobble, steps), width)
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


def arrow(x1, y1, x2, y2, bend, seed):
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
    p.poly(pts, sw=1.7, amp=0.75, passes=2)
    ang = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0])
    ah = 13
    p.line(x2, y2, x2 - ah * math.cos(ang - 0.5), y2 - ah * math.sin(ang - 0.5), sw=1.7, amp=0.4)
    p.line(x2, y2, x2 - ah * math.cos(ang + 0.5), y2 - ah * math.sin(ang + 0.5), sw=1.7, amp=0.4)
    return p.paths


def floor_and_cables(kind):
    p = Pen(41 if kind == "wide" else 47)
    if kind == "wide":
        # One room: a faint wall dropping into a loose floor line.
        floor_y = 752
        p.line(36, 48, 30, floor_y + 2, sw=1.2, amp=1.8, passes=1)
        p.line(44, 90, 38, floor_y - 30, sw=1.0, amp=1.5, passes=1)
        p.line(28, floor_y, 1448, floor_y - 8, sw=1.45, amp=2.1, passes=2)
        p.line(26, floor_y - 16, 36, floor_y + 8, sw=1.25, amp=0.7, passes=1)
        shades = [(520, 736, 140, 32, 20), (640, 738, 340, 34, 28), (1276, 736, 140, 30, 16)]
        cables = [((720, 728), 170, 2, 9), ((980, 734), 90, 2, 7)]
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


# name, x, y, scale, rotate
WIDE = {
    "view": (1460, 820),
    "objects": [
        {
            "id": "making",
            "href": "making/",
            "label": "Making",
            "aria": "Making. Music, pottery, clothing, jewellery, and photography.",
            "label_at": (64, 700),
            "label_rot": -6,
            "underline": 190,
            "hit": (40, 250, 480, 490),
            "parts": [("shelf", 72, 500, 1.8, -0.6), ("camera", 112, 385, 1.8, -1.2), ("pot", 292, 387, 1.8, 2)],
            "arrow": (175, 668, 190, 575, 22, 101),
        },
        {
            "id": "writing",
            "href": "writing/",
            "label": "Writing",
            "aria": "Writing. Essays.",
            "label_at": (500, 378),
            "label_rot": 3,
            "underline": 186,
            "hit": (480, 340, 280, 430),
            "parts": [("chair", 548, 630, 1, 0)],
            "arrow": (640, 412, 590, 520, 16, 102),
        },
        {
            "id": "building",
            "href": "building/",
            "label": "Building",
            "aria": "Building. Projects, code, and startups.",
            "label_at": (820, 392),
            "label_rot": -3,
            "underline": 210,
            "hit": (680, 300, 460, 500),
            "parts": [
                ("desk", 700, 612, 1, -0.4),
                ("laptop", 740, 594, 1, -1),
                ("player", 900, 504, 1, 1.5),
            ],
            "arrow": (900, 428, 930, 478, 16, 103),
        },
        {
            "id": "now",
            "href": "now/",
            "label": "Now",
            "aria": "Now. What's happening right now.",
            "label_at": (1020, 150),
            "label_rot": 4,
            "underline": 96,
            "hit": (700, 50, 460, 240),
            "parts": [("pin", 720, 78, 1, -0.7)],
            "arrow": (1010, 178, 962, 148, -14, 104),
        },
        {
            "id": "about",
            "href": "about/",
            "label": "About",
            "aria": "About. A short bio, with a CV inside.",
            "label_at": (1048, 400),
            "label_rot": -5,
            "underline": 150,
            "hit": (1020, 90, 420, 680),
            "parts": [("door", 1268, 176, 1, 0.3)],
            "arrow": (1160, 428, 1236, 468, 14, 105),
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
    for d, sw in paths:
        key = round(sw * 2) / 2
        buckets.setdefault(key, []).append(d)
    return "".join(
        f'<path class="ink" d="{" ".join(ds)}" stroke-width="{sw:.2f}"/>'
        for sw, ds in buckets.items()
    )


def group_for(name, x, y, scale, rot):
    body = paths_xml(SHAPES[name]())
    return f'<g transform="translate({x} {y}) rotate({rot}) scale({scale})">{body}</g>'


def object_xml(obj):
    art = "".join(group_for(*part) for part in obj["parts"])
    ax1, ay1, ax2, ay2, bend, seed = obj["arrow"]
    arrows = paths_xml(arrow(ax1, ay1, ax2, ay2, bend, seed))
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
