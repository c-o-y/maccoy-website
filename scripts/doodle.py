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

    def line(self, x1, y1, x2, y2, sw=2.15, amp=1.25, passes=2):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / 16))
        for p in range(passes):
            ox = 0 if p == 0 else self.rnd.uniform(-0.85, 0.85)
            oy = 0 if p == 0 else self.rnd.uniform(-0.85, 0.85)
            wobble = amp if p == 0 else amp * 1.2
            width = sw if p == 0 else max(1.15, sw * 0.78)
            self.paths.append(
                (self._wobble(x1 + ox, y1 + oy, x2 + ox, y2 + oy, wobble, steps), width)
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
    p.line(-8, 0, 214, -5, sw=2.35, amp=1.45)
    p.line(-6, 8, 216, 3, sw=2.0, amp=1.35)
    p.line(-8, 0, -5, 9, sw=1.6, amp=0.6, passes=1)
    p.line(214, -5, 216, 4, sw=1.6, amp=0.6, passes=1)
    p.line(24, 2, 150, -1, sw=1.15, amp=0.8, passes=1)
    for bx in (36, 158):
        p.poly([(bx, 8), (bx - 10, 40), (bx + 18, 42), (bx + 8, 7)], sw=1.7, amp=1.05)
        p.line(bx - 6, 24, bx + 12, 25, sw=1.25, amp=0.7, passes=1)
    return p.paths


def camera():
    p = Pen(5)
    p.box(0, 16, 70, 40, sw=2.15, amp=1.15)
    p.poly([(18, 16), (20, 4), (46, 3), (50, 16)], sw=1.85, amp=1.0)
    p.circ(36, 36, 13, sw=2.15, amp=0.9)
    p.circ(36, 36, 6, sw=1.45, amp=0.6, passes=1)
    p.line(28, 30, 32, 27, sw=1.15, amp=0.4, passes=1)
    p.line(8, 24, 18, 23, sw=1.1, amp=0.5, passes=1)
    return p.paths


def pot():
    p = Pen(9)
    p.circ(26, 12, 16, sw=1.7, amp=0.7)
    # squash the rim by drawing a flatter second ellipse as a line pair
    p.curve([(10, 12), (18, 6), (34, 6), (42, 12)], sw=1.8, amp=0.8)
    p.curve([(8, 14), (2, 30), (12, 46), (26, 50)], sw=2.05, amp=1.15)
    p.curve([(44, 14), (52, 28), (42, 46), (26, 50)], sw=2.05, amp=1.15)
    p.line(14, 48, 38, 49, sw=1.7, amp=0.8, passes=1)
    p.line(16, 16, 36, 15, sw=1.15, amp=0.6, passes=1)
    p.curve([(18, 22), (16, 34), (22, 40)], sw=1.1, amp=0.7, passes=1)
    return p.paths


def chair():
    p = Pen(11)
    p.line(12, -86, 6, 108, sw=2.25, amp=1.4)
    p.line(22, -78, 18, 102, sw=1.7, amp=1.25)
    p.line(10, -84, 40, -66, sw=2.15, amp=1.15)
    p.line(18, -70, 38, -56, sw=1.45, amp=0.9, passes=1)
    p.line(14, 6, 86, 16, sw=2.3, amp=1.2)
    p.line(16, 16, 80, 26, sw=1.75, amp=1.1)
    p.line(20, 10, 70, 16, sw=1.1, amp=0.7, passes=1)
    p.line(78, 18, 88, 112, sw=2.15, amp=1.3)
    p.line(88, 22, 98, 108, sw=1.6, amp=1.15)
    p.line(16, 58, 82, 66, sw=1.45, amp=0.9, passes=1)
    return p.paths


def desk():
    p = Pen(13)
    p.line(-4, 0, 348, -8, sw=2.4, amp=1.5)
    p.line(0, 9, 344, 1, sw=1.9, amp=1.35)
    p.line(-4, 0, 2, 10, sw=1.5, amp=0.5, passes=1)
    p.line(348, -8, 342, 2, sw=1.5, amp=0.5, passes=1)
    p.line(28, 10, 16, 128, sw=2.15, amp=1.3)
    p.line(40, 9, 30, 124, sw=1.6, amp=1.15)
    p.line(312, 2, 328, 122, sw=2.15, amp=1.3)
    p.line(298, 3, 314, 118, sw=1.6, amp=1.1)
    p.box(70, 22, 108, 34, sw=1.45, amp=1.0)
    p.line(118, 36, 128, 38, sw=1.2, amp=0.5, passes=1)
    p.line(40, 4, 250, -2, sw=1.05, amp=0.7, passes=1)
    return p.paths


def laptop():
    p = Pen(17)
    p.poly([(6, 8), (118, 0), (128, 18), (0, 26), (6, 8)], sw=2.05, amp=1.05)
    p.line(22, 14, 104, 8, sw=1.2, amp=0.6, passes=1)
    p.line(30, 18, 96, 14, sw=1.05, amp=0.55, passes=1)
    p.poly([(12, 6), (22, -70), (108, -82), (116, -2)], sw=2.15, amp=1.1)
    p.poly([(28, -6), (36, -56), (96, -64), (102, -8)], sw=1.4, amp=0.85, passes=1)
    p.line(10, 8, 24, 6, sw=1.15, amp=0.4, passes=1)
    return p.paths


def player():
    p = Pen(19)
    p.box(0, 0, 124, 92, sw=2.1, amp=1.1)
    p.circ(56, 50, 30, sw=2.05, amp=0.95)
    p.circ(56, 50, 9, sw=1.4, amp=0.55, passes=1)
    p.line(98, 16, 74, 40, sw=1.85, amp=0.8)
    p.line(74, 40, 66, 48, sw=1.55, amp=0.6, passes=1)
    p.circ(98, 16, 4.5, sw=1.35, amp=0.4, passes=1)
    p.circ(108, 72, 4.5, sw=1.3, amp=0.4, passes=1)
    p.circ(112, 56, 3.2, sw=1.15, amp=0.35, passes=1)
    p.line(10, 12, 48, 8, sw=1.05, amp=0.6, passes=1)
    return p.paths


def pinboard():
    p = Pen(23)
    p.box(0, 0, 214, 156, sw=2.15, amp=1.15)
    for _ in range(6):
        x = p.rnd.uniform(16, 190)
        y = p.rnd.uniform(16, 136)
        p.line(x, y, x + p.rnd.uniform(-14, 18), y + p.rnd.uniform(-6, 8), sw=1.0, amp=0.7, passes=1)

    def note(x, y, w, h, deg):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        ox, oy = x + w / 2, y + h / 2
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        spun = []
        for px, py in corners:
            dx, dy = px - ox, py - oy
            spun.append((ox + dx * c - dy * s, oy + dx * s + dy * c))
        p.poly(spun, sw=1.55, amp=0.85, passes=2)
        pinx, piny = spun[0][0] + 8, spun[0][1] + 6
        p.circ(ox, y + 4, 3.1, sw=1.25, amp=0.35, passes=1)

    note(22, 28, 62, 46, -7)
    note(96, 22, 54, 40, 5)
    note(48, 86, 70, 44, -3)
    # a pin string, loose
    p.curve([(52, 34), (110, 48), (150, 36)], sw=1.05, amp=0.7, passes=1)
    return p.paths


def door():
    p = Pen(29)
    p.box(0, 0, 124, 560, sw=2.3, amp=1.25)
    p.box(16, 22, 92, 210, sw=1.65, amp=1.0)
    p.box(16, 258, 92, 230, sw=1.65, amp=1.0)
    p.circ(100, 292, 9, sw=1.9, amp=0.55)
    p.circ(100, 292, 3.4, sw=1.25, amp=0.3, passes=1)
    for hy in (48, 280, 500):
        p.line(-4, hy, 10, hy + 1, sw=1.55, amp=0.4, passes=1)
        p.line(-4, hy + 8, 10, hy + 9, sw=1.35, amp=0.4, passes=1)
    p.line(36, 70, 40, 190, sw=1.0, amp=0.9, passes=1)
    p.line(34, 320, 42, 470, sw=1.0, amp=0.85, passes=1)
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
        clusters = [(430, 735, 90), (700, 748, 120), (980, 742, 70), (1260, 730, 60)]
        cables = [((760, 690), 150, 2, 10), ((990, 700), 90, 2, 8)]
    else:
        clusters = [(160, 700, 70), (36, 1200, 160), (160, 2060, 50)]
        cables = [((60, 1210), 140, 2, 8)]
    for x, y, w in clusters:
        for i in range(5):
            yy = y + i * 4.5 + p.rnd.uniform(-1, 1)
            x1 = x + p.rnd.uniform(-6, 10)
            x2 = x + w * p.rnd.uniform(0.45, 1.0)
            p.line(x1, yy, x2, yy, sw=1.2, amp=0.85, passes=1)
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
    "view": (1460, 880),
    "objects": [
        {
            "id": "making",
            "href": "making/",
            "label": "Making",
            "aria": "Making. Music, pottery, clothing, jewellery, and photography.",
            "label_at": (78, 392),
            "label_rot": -8,
            "underline": 176,
            "hit": (48, 150, 300, 280),
            "parts": [("shelf", 80, 268, 1, -1.2), ("camera", 112, 214, 1, -2), ("pot", 214, 218, 1, 3)],
            "arrow": (168, 368, 176, 278, 26, 101),
        },
        {
            "id": "writing",
            "href": "writing/",
            "label": "Writing",
            "aria": "Writing. Essays.",
            "label_at": (318, 448),
            "label_rot": 6,
            "underline": 186,
            "hit": (300, 390, 280, 360),
            "parts": [("chair", 500, 560, 1, 1.4)],
            "arrow": (430, 470, 540, 575, -28, 102),
        },
        {
            "id": "building",
            "href": "building/",
            "label": "Building",
            "aria": "Building. Projects, code, and startups.",
            "label_at": (790, 430),
            "label_rot": -3,
            "underline": 210,
            "hit": (640, 300, 460, 500),
            "parts": [
                ("desk", 660, 612, 1, -0.6),
                ("laptop", 700, 594, 1, -1),
                ("player", 888, 516, 1, 2),
            ],
            "arrow": (900, 455, 940, 530, 22, 103),
        },
        {
            "id": "now",
            "href": "now/",
            "label": "Now",
            "aria": "Now. What's happening right now.",
            "label_at": (980, 168),
            "label_rot": 5,
            "underline": 96,
            "hit": (700, 60, 420, 230),
            "parts": [("pin", 720, 78, 1, -0.7)],
            "arrow": (990, 198, 910, 160, -18, 104),
        },
        {
            "id": "about",
            "href": "about/",
            "label": "About",
            "aria": "About. A short bio, with a CV inside.",
            "label_at": (1088, 392),
            "label_rot": -6,
            "underline": 150,
            "hit": (1060, 90, 380, 620),
            "parts": [("door", 1272, 96, 1, 0.4)],
            "arrow": (1205, 400, 1360, 392, 20, 105),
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
            "label_at": (36, 300),
            "label_rot": -6,
            "underline": 168,
            "hit": (16, 36, 420, 300),
            "parts": [("shelf", 48, 168, 1.15, -1), ("camera", 78, 108, 1.15, -2), ("pot", 210, 112, 1.15, 2)],
            "arrow": (150, 276, 168, 196, 22, 201),
        },
        {
            "id": "writing",
            "href": "writing/",
            "label": "Writing",
            "aria": "Writing. Essays.",
            "label_at": (36, 390),
            "label_rot": 4,
            "underline": 180,
            "hit": (12, 340, 430, 340),
            "parts": [("chair", 150, 560, 1.0, 0.6)],
            "arrow": (150, 410, 190, 500, 16, 202),
        },
        {
            "id": "building",
            "href": "building/",
            "label": "Building",
            "aria": "Building. Projects, code, and startups.",
            "label_at": (28, 820),
            "label_rot": -3,
            "underline": 200,
            "hit": (8, 760, 440, 420),
            "parts": [
                ("desk", 28, 1040, 0.95, -0.4),
                ("laptop", 58, 1022, 0.82, -0.6),
                ("player", 248, 958, 0.82, 1.2),
            ],
            "arrow": (230, 850, 300, 980, 26, 203),
        },
        {
            "id": "now",
            "href": "now/",
            "label": "Now",
            "aria": "Now. What's happening right now.",
            "label_at": (28, 1288),
            "label_rot": 4,
            "underline": 90,
            "hit": (12, 1220, 430, 300),
            "parts": [("pin", 80, 1360, 1.05, -0.5)],
            "arrow": (100, 1310, 170, 1400, 18, 204),
        },
        {
            "id": "about",
            "href": "about/",
            "label": "About",
            "aria": "About. A short bio, with a CV inside.",
            "label_at": (28, 1660),
            "label_rot": -5,
            "underline": 140,
            "hit": (8, 1600, 440, 460),
            "parts": [("door", 160, 1760, 0.5, 0.3)],
            "arrow": (155, 1688, 230, 1860, 18, 205),
        },
    ],
}


def paths_xml(paths):
    parts = []
    for d, sw in paths:
        parts.append(f'<path class="ink" d="{d}" stroke-width="{sw:.2f}"/>')
    return "".join(parts)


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
