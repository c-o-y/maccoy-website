#!/usr/bin/env python3
"""Clean black-on-white line drawings of the three rooms and the painting.

The attached line-art files did not survive the VM restart, so these are
redrawn in the same layouts and then traced by strokes.py.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "room" / "sources"


def wobble(points, amount=1.1, seed=1):
    rng = np.random.default_rng(seed)
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) > 2:
        noise = rng.normal(0, amount, pts.shape)
        noise[0] = 0
        noise[-1] = 0
        pts = pts + noise
    return [tuple(p) for p in pts]


def line(draw, pts, width=2, seed=1):
    draw.line(wobble(pts, 0.8, seed), fill=0, width=width)


def ellipse(draw, box, width=2):
    draw.ellipse(box, outline=0, width=width)


def rect(draw, box, width=2):
    draw.rectangle(box, outline=0, width=width)


def vase(draw, x, y, seed):
    line(draw, [(x, y + 70), (x - 16, y + 48), (x - 10, y + 18), (x + 10, y + 18), (x + 16, y + 48), (x, y + 70)], seed=seed)
    line(draw, [(x - 8, y + 18), (x - 12, y + 4), (x + 12, y + 4), (x + 8, y + 18)], seed=seed + 1)
    ellipse(draw, (x - 14, y, x + 14, y + 10))


def camera(draw, x, y):
    rect(draw, (x, y, x + 54, y + 38), 2)
    ellipse(draw, (x + 16, y + 8, x + 42, y + 32))
    ellipse(draw, (x + 22, y + 14, x + 36, y + 26))
    line(draw, [(x + 54, y + 10), (x + 70, y + 4), (x + 70, y + 22), (x + 54, y + 18)], seed=3)


def decks(draw, x, y):
    rect(draw, (x, y, x + 210, y + 70), 2)
    ellipse(draw, (x + 18, y + 12, x + 78, y + 58))
    ellipse(draw, (x + 36, y + 24, x + 60, y + 46))
    ellipse(draw, (x + 120, y + 12, x + 180, y + 58))
    ellipse(draw, (x + 138, y + 24, x + 162, y + 46))
    line(draw, [(x + 88, y + 28), (x + 112, y + 28)], seed=4)
    line(draw, [(x + 88, y + 40), (x + 112, y + 40)], seed=5)


def table(draw, cx, cy):
    ellipse(draw, (cx - 210, cy - 70, cx + 210, cy + 70))
    line(draw, [(cx - 18, cy + 50), (cx - 22, cy + 150)], seed=6)
    line(draw, [(cx + 18, cy + 50), (cx + 22, cy + 150)], seed=7)
    ellipse(draw, (cx - 36, cy + 140, cx + 36, cy + 168))
    line(draw, [(cx - 30, cy + 160), (cx - 90, cy + 210), (cx - 70, cy + 228)], seed=8)
    line(draw, [(cx + 30, cy + 160), (cx + 96, cy + 210), (cx + 74, cy + 228)], seed=9)
    line(draw, [(cx, cy + 164), (cx + 8, cy + 230)], seed=10)


def papers(draw, x, y, n=4):
    for i in range(n):
        ox, oy = i * 18, i * 8
        rect(draw, (x + ox, y + oy, x + 150 + ox, y + 90 + oy), 2)


def chair(draw, x, y):
    ellipse(draw, (x, y, x + 90, y + 28))
    line(draw, [(x + 8, y + 28), (x + 4, y + 90)], seed=11)
    line(draw, [(x + 82, y + 28), (x + 96, y + 90)], seed=12)
    line(draw, [(x + 20, y), (x + 16, y - 70), (x + 78, y - 64), (x + 82, y)], seed=13)
    line(draw, [(x + 4, y + 90), (x - 8, y + 108)], seed=14)
    line(draw, [(x + 96, y + 90), (x + 112, y + 108)], seed=15)


def monitors(draw, x, y):
    for i in range(3):
        ox = i * 130
        rect(draw, (x + ox, y, x + ox + 120, y + 78), 2)
        line(draw, [(x + ox + 50, y + 78), (x + ox + 50, y + 96)], seed=20 + i)
        line(draw, [(x + ox + 34, y + 96), (x + ox + 70, y + 96)], seed=30 + i)
    line(draw, [(x + 150, y + 110), (x + 280, y + 110)], seed=16)


def pinboard(draw, x, y, w, h):
    rect(draw, (x, y, x + w, y + h), 2)
    notes = [(12, 16, 48, 60), (70, 12, 46, 54), (128, 20, 44, 50), (18, 86, 50, 58), (80, 80, 42, 48), (136, 84, 40, 52)]
    for i, (nx, ny, nw, nh) in enumerate(notes):
        if nx + nw < w - 8 and ny + nh < h - 8:
            rect(draw, (x + nx, y + ny, x + nx + nw, y + ny + nh), 1)


def frame(draw, x, y, w, h):
    rect(draw, (x, y, x + w, y + h), 2)
    rect(draw, (x + 14, y + 14, x + w - 14, y + h - 14), 2)
    for cx, cy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
        ellipse(draw, (cx - 8, cy - 8, cx + 8, cy + 8))


def desk(draw, x, y, w, h):
    line(draw, [(x, y), (x + w, y - 20), (x + w - 30, y + h), (x - 10, y + h), (x, y)], seed=40)
    line(draw, [(x + 30, y + 10), (x + 36, y + h + 80)], seed=41)
    line(draw, [(x + w - 80, y - 6), (x + w - 70, y + h + 70)], seed=42)


def blank(w, h):
    im = Image.new("L", (w, h), 255)
    return im, ImageDraw.Draw(im)


def room_window():
    im, d = blank(1280, 720)
    rect(d, (400, 16, 620, 360), 2)
    line(d, [(400, 170), (620, 170)], seed=50)
    for i, xh in enumerate((470, 500, 530, 555)):
        line(d, [(xh, 250), (xh, 300 + (i % 2) * 16)], seed=60 + i)
    table(d, 250, 430)
    vase(d, 70, 300, 2)
    vase(d, 120, 280, 5)
    ellipse(d, (20, 390, 70, 430))
    decks(d, 150, 360)
    camera(d, 400, 390)
    papers(d, 80, 430, 2)
    pinboard(d, 660, 70, 280, 170)
    frame(d, 1060, 36, 180, 160)
    monitors(d, 880, 230)
    desk(d, 540, 430, 520, 40)
    papers(d, 600, 400, 3)
    chair(d, 860, 520)
    im.save(OUT / "lineart-window.jpg", quality=90)


def room_base():
    im, d = blank(1280, 720)
    table(d, 240, 450)
    vase(d, 60, 320, 2)
    vase(d, 110, 300, 6)
    ellipse(d, (16, 410, 64, 448))
    decks(d, 140, 380)
    camera(d, 390, 400)
    papers(d, 70, 450, 2)
    pinboard(d, 680, 60, 300, 180)
    frame(d, 1060, 30, 180, 170)
    monitors(d, 900, 240)
    desk(d, 540, 440, 540, 36)
    papers(d, 600, 410, 3)
    chair(d, 880, 530)
    im.save(OUT / "lineart-base.jpg", quality=90)


def room_loft():
    im, d = blank(1280, 720)
    frame(d, 40, 36, 190, 180)
    pinboard(d, 260, 50, 280, 180)
    monitors(d, 400, 190)
    rect(d, (400, 330, 860, 400), 2)
    line(d, [(430, 400), (430, 500)], seed=70)
    line(d, [(820, 400), (820, 500)], seed=71)
    # lamp
    line(d, [(980, 150), (930, 210), (1030, 210), (980, 150)], seed=72)
    line(d, [(980, 210), (980, 420)], seed=73)
    table(d, 230, 470)
    vase(d, 70, 340, 3)
    vase(d, 120, 320, 8)
    decks(d, 140, 400)
    camera(d, 370, 420)
    papers(d, 80, 470, 2)
    desk(d, 700, 430, 500, 30)
    papers(d, 760, 400, 4)
    chair(d, 1040, 500)
    rect(d, (360, 540, 760, 680), 1)
    im.save(OUT / "lineart-loft.jpg", quality=90)


def painting():
    im, d = blank(1152, 864)
    line(d, [(40, 300), (1100, 280)], seed=80)
    # bare trees
    line(d, [(260, 300), (250, 150)], seed=81)
    line(d, [(250, 180), (190, 120), (230, 150), (300, 110), (270, 170)], seed=82)
    line(d, [(700, 290), (710, 140)], seed=83)
    line(d, [(710, 170), (650, 120), (740, 100), (780, 150), (720, 180)], seed=84)
    line(d, [(820, 290), (830, 180)], seed=85)
    for x in (140, 180, 220, 560, 600):
        line(d, [(x, 292), (x, 270)], seed=90 + x)
    # man from behind
    d.ellipse((500, 250, 590, 290), fill=0)  # hat, the solid the tracer turns blue
    line(d, [(470, 300), (450, 430), (520, 470), (600, 450), (610, 310), (560, 290)], seed=100)
    line(d, [(520, 460), (500, 640)], seed=101)
    line(d, [(575, 455), (600, 650)], seed=102)
    # dog, to his left
    line(d, [(360, 520), (330, 500), (300, 530), (320, 580), (380, 590), (400, 540), (370, 510)], seed=110)
    line(d, [(340, 575), (330, 650)], seed=111)
    line(d, [(380, 585), (390, 655)], seed=112)
    line(d, [(400, 540), (440, 500)], seed=113)
    # path
    line(d, [(80, 820), (520, 500)], seed=120)
    line(d, [(420, 840), (980, 430)], seed=121)
    line(d, [(40, 760), (200, 700)], seed=122)
    im.save(OUT / "lineart-painting.jpg", quality=90)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    room_window()
    room_base()
    room_loft()
    painting()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
