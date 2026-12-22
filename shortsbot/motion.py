"""2.0 motion graphics: vector, paper cut-out and 3D scenes drawn on the PC, no footage and no graphics card.

There is ONE library of objects (ITEMS), described with simple shapes. Each look paints the same shapes in
its own way: vector = flat and clean, paper = textured cut-outs with shadows in stop motion, 3d = the shapes
become solid blocks seen by a moving camera. Frames are 720x1280 and ffmpeg enlarges them, so an old PC
needs about as long as the video lasts.

A scene = {"view", "object", "object2", "event", "label", "label2", "time", "value"}.
"""

from __future__ import annotations

import logging
import math
import random
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from .pixel import FPS, ease, encode, mix

log = logging.getLogger("shortsbot")

W, H = 720, 1280
CX, CY = 360, 560
LOOKS = ("vector", "paper", "3d")
VIEWS = ("hero", "inside", "flow", "compare", "number", "chart", "many", "cycle")

# ------------------------------------------------------------------ colours
INK = (30, 32, 56)
WHITE, CREAM = (255, 255, 255), (255, 243, 222)
RED, ORANGE, GOLD = (244, 78, 84), (255, 145, 60), (255, 200, 62)
GREEN, TEAL, SKY = (62, 198, 124), (38, 190, 190), (92, 200, 255)
BLUE, PURPLE, PINK = (62, 112, 246), (138, 92, 246), (255, 110, 160)
GREY, LGREY, DGREY = (150, 160, 186), (222, 228, 242), (74, 82, 112)
BROWN, SKIN, HAIR = (150, 96, 62), (250, 196, 156), (84, 54, 50)

PALETTES = (((46, 40, 120), (86, 70, 200)), ((8, 94, 110), (24, 160, 168)), ((206, 70, 84), (250, 130, 104)),
            ((24, 62, 148), (62, 130, 240)), ((104, 44, 132), (190, 84, 180)), ((16, 98, 84), (52, 174, 120)),
            ((214, 118, 32), (252, 182, 72)), ((36, 42, 78), (80, 92, 150)))


# ------------------------------------------------------------------ shapes
class Shapes:
    """Collects the shapes of one object. Coordinates are about -100..100, y goes down.

    Every shape is a polygon (points, colour, z, depth); each new shape lies on top of the ones before it,
    which is what gives the object its relief in 3D."""

    def __init__(self):
        self.out: list[tuple] = []
        self.z = 0.0

    def _add(self, pts, col, depth, kind="p", extra=None):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts = pts[::-1]
        d = depth if depth is not None else (26 if not self.out else 5)
        self.out.append((kind, pts, col, self.z, d, extra))
        self.z += d if not self.out[1:] else min(d, 5)

    def poly(self, pts, col, depth=None):
        self._add([(float(x), float(y)) for x, y in pts], col, depth)

    def rect(self, x0, y0, x1, y1, col, r=0, depth=None):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        if r <= 0:
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        else:
            pts = []
            for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
                for i in range(5):
                    a = math.radians(a0 + i * 22.5)
                    pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        self._add(pts, col, depth)

    def oval(self, cx, cy, rx, ry, col, depth=None, a0=0, a1=360, n=28):
        steps = max(4, int(n * (a1 - a0) / 360))
        pts = [(cx + math.cos(math.radians(a0 + (a1 - a0) * i / steps)) * rx,
                cy + math.sin(math.radians(a0 + (a1 - a0) * i / steps)) * ry) for i in range(steps + (a1 - a0 < 360))]
        self._add(pts, col, depth)

    def ball(self, cx, cy, r, col):
        self.oval(cx, cy, r, r, col, 8)
        k, pts, c, z, d, _ = self.out.pop()
        self.out.append(("b", pts, c, z, d, (cx, cy, r)))

    def line(self, pts, col, w=8, depth=None):
        z = self.z
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = math.hypot(x1 - x0, y1 - y0) or 1
            ex, ey = (x1 - x0) / n * w / 2, (y1 - y0) / n * w / 2
            self.z = z
            self._add([(x0 - ex - ey, y0 - ey + ex), (x0 - ex + ey, y0 - ey - ex), (x1 + ex + ey, y1 + ey - ex),
                       (x1 + ex - ey, y1 + ey + ex)], col, depth or 6)

    def ring(self, cx, cy, r, col, w=8, a0=0, a1=360, n=24):
        steps = max(3, int(n * (a1 - a0) / 360))
        p = [(cx + math.cos(math.radians(a0 + (a1 - a0) * i / steps)) * r,
              cy + math.sin(math.radians(a0 + (a1 - a0) * i / steps)) * r) for i in range(steps + 1)]
        self.line(p, col, w)


ITEMS: dict = {}


def item(fn):
    ITEMS[fn.__name__.strip("_")] = fn
    return fn


def _apps(s, x0, y0, n, m, size, gap):
    cols = (PINK, GOLD, GREEN, SKY, PURPLE, ORANGE)
    for r in range(m):
        for c in range(n):
            x, y = x0 + c * (size + gap), y0 + r * (size + gap)
            z = s.z
            s.rect(x, y, x + size, y + size, cols[(r * 5 + c * 2) % 6], size * .25, 4)
            s.z = z


# --- technology
@item
def phone(s, t):
    s.rect(-54, -100, 54, 100, INK, 16)
    s.rect(-47, -92, 47, 92, BLUE, 10, 3)
    _apps(s, -37, -66, 3, 4, 20, 7)
    s.rect(-14, -86, 14, -79, INK, 3, 2)
    s.rect(-37, 58, 37, 80, mix(BLUE, WHITE, .4), 8, 3)


@item
def laptop(s, t):
    s.rect(-84, -70, 84, 44, INK, 9)
    s.rect(-76, -62, 76, 36, SKY, 4, 3)
    s.rect(-62, -48, 8, -34, WHITE, 4, 3)
    s.rect(-62, -24, 34, -16, mix(SKY, WHITE, .6), 3, 3)
    s.rect(-62, -8, 20, 0, mix(SKY, WHITE, .6), 3, 3)
    s.oval(48, 8, 18, 18, GOLD, 4)
    s.poly([(-104, 62), (-90, 44), (90, 44), (104, 62), (98, 70), (-98, 70)], LGREY, 26)
    s.rect(-20, 50, 20, 57, GREY, 3, 2)


@item
def monitor(s, t):
    s.rect(-14, 40, 14, 78, GREY, 0, 12)
    s.rect(-44, 74, 44, 86, DGREY, 5, 24)
    s.rect(-98, -72, 98, 48, INK, 8, 18)
    s.rect(-90, -64, 90, 40, PURPLE, 4, 3)
    s.poly([(-22, -40), (-22, 16), (30, -12)], WHITE, 5)


@item
def watch(s, t):
    s.rect(-28, -100, 28, 100, ORANGE, 10, 12)
    s.rect(-50, -54, 50, 54, INK, 20, 20)
    s.rect(-42, -46, 42, 46, TEAL, 14, 3)
    s.line([(0, 0), (0, -28)], WHITE, 6)
    a = t * 2
    s.line([(0, 0), (math.sin(a) * 24, -math.cos(a) * 24)], GOLD, 5)


@item
def earbuds(s, t):
    for x in (-46, 46):
        z = s.z
        s.rect(x - 10, -30, x + 10, 74, LGREY, 9, 18)
        s.oval(x, -36, 32, 34, WHITE, 22)
        s.oval(x + (8 if x < 0 else -8), -34, 15, 18, DGREY, 6)
        s.z = z


@item
def camera(s, t):
    s.rect(-34, -72, 22, -40, DGREY, 6, 20)
    s.rect(-92, -52, 92, 64, INK, 14)
    s.rect(-92, -20, 92, 34, DGREY, 0, 3)
    s.oval(0, 8, 48, 48, LGREY, 14)
    s.oval(0, 8, 38, 38, INK, 6)
    s.oval(0, 8, 26, 26, BLUE, 3)
    s.oval(-9, -2, 8, 8, WHITE, 2)
    s.rect(54, -44, 82, -28, GOLD, 4, 4)


@item
def battery(s, t):
    s.rect(-18, -98, 18, -78, GREY, 4, 16)
    s.rect(-48, -82, 48, 98, INK, 12)
    s.rect(-40, -74, 40, 90, DGREY, 8, 3)
    n = 1 + int(t * 1.5) % 5
    for i in range(n):
        z = s.z
        s.rect(-33, 60 - i * 32, 33, 84 - i * 32, GREEN if n > 1 else RED, 5, 5)
        s.z = z


@item
def chip(s, t):
    for i in range(-3, 4):
        z = s.z
        s.rect(i * 20 - 5, -88, i * 20 + 5, 88, GOLD, 0, 6)
        s.z = z
        s.rect(-88, i * 20 - 5, 88, i * 20 + 5, GOLD, 0, 6)
        s.z = z
    s.rect(-70, -70, 70, 70, INK, 8, 18)
    s.rect(-46, -46, 46, 46, DGREY, 6, 5)
    c = mix(TEAL, WHITE, .5 + .5 * math.sin(t * 5))
    s.rect(-24, -24, 24, 24, c, 5, 4)


@item
def server(s, t):
    for i in range(3):
        y = -84 + i * 58
        z = s.z
        s.rect(-78, y, 78, y + 50, INK, 8)
        for q in range(3):
            on = (int(t * 6) + q + i) % 3
            s.oval(-56 + q * 20, y + 25, 6, 6, (GREEN, GOLD, SKY)[q] if on else DGREY, 3)
        s.rect(14, y + 16, 62, y + 22, GREY, 3, 3)
        s.rect(14, y + 29, 62, y + 35, GREY, 3, 3)
        s.z = z


@item
def router(s, t):
    for x in (-58, 0, 58):
        s.line([(x, 26), (x * 1.15, -78)], INK, 11, 8)
    s.z = 6
    s.rect(-94, 20, 94, 72, WHITE, 14)
    for i in range(5):
        s.oval(-56 + i * 28, 46, 7, 7, GREEN if (int(t * 7) + i) % 4 else DGREY, 3)


@item
def wifi(s, t):
    n = int(t * 3) % 4
    for i, r in enumerate((88, 60, 32)):
        s.ring(0, 58, r, SKY if 3 - i <= n or n == 0 else mix(SKY, INK, .55), 17, 222, 318)
    s.oval(0, 56, 14, 14, SKY, 10)


@item
def satellite(s, t):
    for a, b in ((-104, -34), (34, 104)):
        s.rect(a, -26, b, 26, BLUE, 3, 8)
        z = s.z
        for q in range(1, 4):
            s.rect(a + q * 17.5 - 1.5, -26, a + q * 17.5 + 1.5, 26, INK, 0, 2)
            s.z = z
    s.rect(-28, -42, 28, 42, GOLD, 6, 30)
    s.oval(0, 62, 34, 26, LGREY, 10, 180, 360)
    s.line([(0, 60), (0, 84)], RED, 6)


@item
def robot(s, t):
    s.line([(0, -70), (0, -94)], GREY, 6)
    s.ball(0, -96, 9, RED)
    s.rect(-56, 34, 56, 98, BLUE, 16, 24)
    s.oval(0, 66, 13, 13, GOLD, 5)
    s.rect(-68, -72, 68, 28, LGREY, 24, 28)
    s.rect(-54, -54, 54, 10, INK, 18, 4)
    h = 3 if t % 2.7 < .13 else 13
    for x in (-26, 26):
        z = s.z
        s.oval(x, -22, 10, h, SKY, 4)
        s.z = z


@item
def drone(s, t):
    s.line([(-70, -30), (70, 30)], DGREY, 12, 8)
    s.line([(-70, 30), (70, -30)], DGREY, 12, 8)
    s.rect(-34, -26, 34, 26, INK, 12, 22)
    s.oval(0, 6, 12, 12, RED, 6)
    w = 34 * abs(math.sin(t * 24)) + 6
    for x, y in ((-74, -38), (74, -38), (-74, 26), (74, 26)):
        s.oval(x, y, w, 6, LGREY, 3)


@item
def gamepad(s, t):
    s.oval(-58, 28, 40, 48, PURPLE, 24)
    s.z = 0
    s.oval(58, 28, 40, 48, PURPLE, 24)
    s.z = 2
    s.rect(-80, -44, 80, 40, PURPLE, 34, 26)
    s.rect(-58, -10, -26, 0, WHITE, 2, 5)
    s.rect(-47, -21, -37, 11, WHITE, 2, 5)
    for x, y, c in ((40, -20, GOLD), (56, -5, RED), (24, -5, SKY), (40, 10, GREEN)):
        z = s.z
        s.oval(x, y, 8, 8, c, 6)
        s.z = z


@item
def keyboard(s, t):
    s.rect(-102, -40, 102, 42, INK, 10)
    for r in range(3):
        for c in range(9):
            z = s.z
            hot = (int(t * 5) * 7) % 27 == r * 9 + c
            s.rect(-92 + c * 20.6, -30 + r * 22, -76 + c * 20.6, -14 + r * 22, GOLD if hot else LGREY, 3, 3 if hot else 7)
            s.z = z


@item
def mic(s, t):
    s.line([(0, 40), (0, 84)], GREY, 10, 8)
    s.rect(-34, 80, 34, 92, DGREY, 5, 20)
    s.ring(0, -6, 48, GREY, 9, 0, 180)
    s.rect(-28, -96, 28, 22, RED, 28, 30)
    for i in range(3):
        s.rect(-18, -66 + i * 18, 18, -61 + i * 18, mix(RED, INK, .4), 2, 2)


@item
def speaker(s, t):
    s.rect(-56, -98, 56, 98, INK, 12, 34)
    p = abs(math.sin(t * 11)) * 4
    s.oval(0, 34, 42 + p, 42 + p, GREY, 5)
    s.oval(0, 34, 30 + p, 30 + p, DGREY, 4)
    s.oval(0, 34, 13, 13, GOLD, 5)
    s.oval(0, -54, 23, 23, GREY, 5)
    s.oval(0, -54, 12, 12, GOLD, 4)


@item
def cable(s, t):
    s.line([(-104, 40), (-60, 40), (-34, 0), (-6, 0)], INK, 16, 12)
    s.rect(-12, -28, 50, 28, INK, 9, 24)
    s.rect(50, -20, 92, 20, LGREY, 4, 16)
    s.rect(60, -10, 82, -3, DGREY, 0, 3)
    s.rect(60, 4, 82, 11, DGREY, 0, 3)


@item
def plug(s, t):
    s.line([(0, 98), (0, 40)], INK, 13, 10)
    s.rect(-46, -20, 46, 48, WHITE, 16, 30)
    for x in (-22, 22):
        s.rect(x - 7, -64, x + 7, -18, GREY, 3, 10)
    s.poly([(6, -8), (-14, 18), (0, 18), (-6, 38), (16, 10), (2, 10)], GOLD, 5)


@item
def disk(s, t):
    s.rect(-66, -92, 66, 92, DGREY, 10, 20)
    s.oval(0, -18, 52, 52, LGREY, 4)
    s.oval(0, -18, 16, 16, DGREY, 4)
    a = t * 5
    s.line([(math.cos(a) * 20, -18 + math.sin(a) * 20), (math.cos(a) * 46, -18 + math.sin(a) * 46)], SKY, 5)
    s.rect(-46, 52, 46, 78, WHITE, 4, 4)


# --- internet, data, safety
@item
def cloud(s, t):
    for x, y, r in ((-52, 16, 36), (52, 18, 34), (-14, -18, 48), (30, -8, 38)):
        s.z = 0
        s.oval(x, y, r, r, WHITE, 24)
    s.z = 1
    s.rect(-56, 10, 56, 52, WHITE, 20, 24)


@item
def globe(s, t):
    s.ball(0, 0, 90, BLUE)
    off = (t * 26) % 200 - 100
    for k in (-1, 0, 1):
        for x, y, rx, ry in ((-40, -34, 30, 20), (-22, 26, 18, 30), (38, -18, 30, 24), (52, 38, 18, 12)):
            cx = x + off + k * 200
            q = math.sqrt(max(0, 1 - (y / 90) ** 2)) * 82
            if abs(cx) < q:
                z = s.z
                s.oval(cx, y, min(rx, max(4, q - abs(cx))), ry, GREEN, 3)
                s.z = z


@item
def lock(s, t):
    s.ring(0, -34, 38, GREY, 16, 180, 360)
    s.line([(-38, -34), (-38, 0)], GREY, 16)
    s.line([(38, -34), (38, 0)], GREY, 16)
    s.z = 2
    s.rect(-64, -14, 64, 90, GOLD, 14, 30)
    s.oval(0, 28, 14, 14, INK, 4)
    s.z -= 4
    s.poly([(-6, 32), (6, 32), (10, 64), (-10, 64)], INK, 4)


@item
def key(s, t):
    s.ring(-52, 0, 30, GOLD, 18)
    s.z = 0
    s.rect(-24, -9, 96, 9, GOLD, 3, 8)
    s.z = 0
    s.rect(58, 6, 70, 32, GOLD, 2, 8)
    s.z = 0
    s.rect(80, 6, 92, 26, GOLD, 2, 8)


@item
def shield(s, t):
    pts = [(0, -98), (78, -68), (74, 10), (44, 62), (0, 96), (-44, 62), (-74, 10), (-78, -68)]
    s.poly(pts, WHITE, 18)
    s.poly([(x * .84, y * .84) for x, y in pts], GREEN, 5)
    s.line([(-30, 0), (-6, 26), (36, -26)], WHITE, 15)


@item
def eye(s, t):
    s.poly([(-100, 0), (-62, -36), (-22, -54), (22, -54), (62, -36), (100, 0), (62, 36), (22, 54), (-22, 54), (-62, 36)], WHITE, 18)
    x = math.sin(t * 1.8) * 22
    s.oval(x, 0, 36, 36, BLUE, 6)
    s.oval(x, 0, 18, 18, INK, 4)
    s.oval(x - 8, -9, 7, 7, WHITE, 2)


@item
def virus(s, t):
    for i in range(8):
        a = i * math.pi / 4 + math.sin(t * 3) * .1
        s.z = 0
        s.line([(math.cos(a) * 40, math.sin(a) * 40), (math.cos(a) * 82, math.sin(a) * 82)], mix(RED, INK, .3), 11)
        s.oval(math.cos(a) * 84, math.sin(a) * 84, 13, 13, RED, 8)
    s.z = 4
    s.ball(0, 0, 58, RED)
    for x in (-20, 20):
        s.oval(x, -8, 10, 14, WHITE, 4)
        s.oval(x + 2, -4, 5, 7, INK, 3)
    s.line([(-18, 24), (0, 17), (18, 24)], INK, 6)


@item
def moth(s, t):
    f = .75 + .25 * abs(math.sin(t * 9))
    for m in (-1, 1):
        s.z = 0
        s.poly([(m * 6, -20), (m * 92 * f, -66), (m * 100 * f, -10), (m * 60 * f, 22), (m * 6, 16)], BROWN, 8)
        s.poly([(m * 6, 8), (m * 64 * f, 26), (m * 54 * f, 66), (m * 8, 46)], mix(BROWN, WHITE, .3), 6)
        s.oval(m * 62 * f, -30, 13 * f, 13, GOLD, 4)
        s.line([(m * 4, -44), (m * 26, -84)], INK, 5)
    s.z = 6
    s.oval(0, 8, 13, 52, mix(BROWN, INK, .45), 16)
    s.ball(0, -42, 14, mix(BROWN, INK, .45))


@item
def folder(s, t):
    s.poly([(-92, -62), (-28, -62), (-10, -42), (92, -42), (92, 70), (-92, 70)], ORANGE, 14)
    s.rect(-70, -34, 70, 40, WHITE, 3, 4)
    s.poly([(-92, -16), (92, -16), (84, 72), (-84, 72)], GOLD, 8)


@item
def file(s, t):
    s.poly([(-66, -96), (30, -96), (66, -60), (66, 96), (-66, 96)], WHITE, 12)
    s.poly([(30, -96), (66, -60), (30, -60)], GREY, 4)
    for i in range(5):
        z = s.z
        s.rect(-46, -38 + i * 25, 46 - i % 3 * 18, -29 + i * 25, SKY if i == 0 else LGREY, 3, 3)
        s.z = z


@item
def mail(s, t):
    s.rect(-94, -62, 94, 64, WHITE, 8, 14)
    s.poly([(-92, -60), (92, -60), (0, 16)], LGREY, 5)
    s.oval(80, -58, 25, 25, RED, 7)
    s.rect(76, -70, 84, -52, WHITE, 2, 3)
    s.rect(76, -48, 84, -42, WHITE, 2, 3)


@item
def chat(s, t):
    s.poly([(-52, 30), (-60, 74), (-10, 34)], GREEN, 14)
    s.z = 0
    s.rect(-94, -76, 54, 42, GREEN, 26, 16)
    for i in range(3):
        z = s.z
        s.oval(-52 + i * 32, -17 - abs(math.sin(t * 5 + i)) * 7, 9, 9, WHITE, 4)
        s.z = z
    s.rect(4, 26, 96, 84, SKY, 20, 12)
    s.rect(22, 44, 78, 51, WHITE, 3, 3)
    s.rect(22, 59, 60, 66, WHITE, 3, 3)


@item
def gear(s, t):
    pts = []
    for i in range(32):
        a = i * math.pi / 16 + t * .9
        r = 94 if i % 4 < 2 else 70
        pts.append((math.cos(a) * r, math.sin(a) * r))
    s.poly(pts, GREY, 20)
    s.oval(0, 0, 50, 50, LGREY, 5)
    s.oval(0, 0, 25, 25, INK, 3)


@item
def magnifier(s, t):
    s.line([(34, 34), (86, 86)], BROWN, 23, 14)
    s.z = 4
    s.oval(-18, -18, 68, 68, INK, 14)
    s.oval(-18, -18, 54, 54, SKY, 3)
    s.line([(-46, -30), (-30, -48)], WHITE, 10)


@item
def bulb(s, t):
    s.rect(-24, 44, 24, 90, GREY, 6, 24)
    s.rect(-24, 58, 24, 63, DGREY, 0, 3)
    s.rect(-24, 72, 24, 77, DGREY, 0, 3)
    s.z = 0
    s.poly([(-40, 20), (40, 20), (24, 48), (-24, 48)], GOLD, 24)
    s.z = 1
    s.ball(0, -26, 62, mix(GOLD, WHITE, .3 + .3 * math.sin(t * 5)))
    s.line([(-18, 40), (-14, -8), (0, 8), (14, -8), (18, 40)], ORANGE, 6)


@item
def brain(s, t):
    for x, y, r in ((-40, -34, 38), (0, -50, 38), (42, -32, 38), (-58, 10, 34), (58, 12, 34), (-28, 40, 36), (30, 42, 36)):
        s.z = 0
        s.oval(x, y, r, r, PINK, 24)
    s.z = 1
    s.oval(0, 0, 60, 50, PINK, 24)
    c = mix(PINK, INK, .35)
    s.line([(0, -84), (-4, -40), (4, 0), (-2, 40), (0, 76)], c, 6)
    for f in (-1, 1):
        s.ring(f * 38, -26, 20, c, 6, 20, 200)
        s.ring(f * 36, 26, 20, c, 6, 160, 340)


@item
def app(s, t):
    s.rect(-84, -84, 84, 84, PURPLE, 36, 22)
    s.poly([(-28, -42), (-28, 42), (46, 0)], WHITE, 8)


@item
def browser(s, t):
    s.rect(-100, -78, 100, 78, WHITE, 10, 14)
    s.rect(-100, -78, 100, -46, DGREY, 10, 4)
    for i, c in enumerate((RED, GOLD, GREEN)):
        z = s.z
        s.oval(-82 + i * 20, -62, 6, 6, c, 3)
        s.z = z
    s.rect(-82, -30, 10, 60, SKY, 6, 4)
    for i in range(4):
        z = s.z
        s.rect(24, -28 + i * 23, 84 - i % 2 * 18, -18 + i * 23, LGREY, 4, 3)
        s.z = z


@item
def cursor(s, t):
    s.poly([(-44, -92), (-44, 62), (-8, 32), (16, 88), (42, 76), (18, 22), (62, 22)], WHITE, 14)
    s.poly([(-34, -68), (-34, 40), (-4, 14), (38, 12)], INK, 4)


# --- people
def _person(s, shirt, hair=HAIR, mask=False, z=0):
    s.rect(-62, 40, 62, 112, shirt, 34, 24)
    s.rect(-14, 18, 14, 50, mix(SKIN, INK, .12), 6, 20)
    s.z = z + 2
    s.oval(0, -24, 46, 50, SKIN if not mask else DGREY, 26)
    s.oval(0, -44, 49, 38, hair, 6, 180, 360)
    for x in (-17, 17):
        zz = s.z
        s.oval(x, -20, 6, 8, INK if not mask else GREEN, 3)
        s.z = zz
    if not mask:
        s.ring(0, -8, 16, RED, 5, 25, 155)


@item
def person(s, t):
    _person(s, TEAL)


@item
def hacker(s, t):
    s.oval(0, -28, 66, 72, INK, 16)
    _person(s, INK, INK, True, 10)


@item
def people(s, t):
    for x, y, k, c, h in ((-58, 4, .66, ORANGE, INK), (58, 4, .66, PURPLE, BROWN), (0, 14, .84, TEAL, HAIR)):
        q = Shapes()
        _person(q, c, h)
        for kind, pts, col, z, d, ex in q.out:
            s.out.append((kind, [(px * k + x, py * k + y) for px, py in pts], col, z + (12 if x == 0 else 0), d, ex))
    s.z = 40


@item
def hand(s, t):
    s.rect(-14, -98, 14, 30, SKIN, 14, 20)
    s.rect(-14, -8, 62, 74, SKIN, 24, 22)
    for i in range(3):
        z = s.z
        s.rect(18 + i * 16, -14, 32 + i * 16, 26, mix(SKIN, INK, .1), 7, 6)
        s.z = z
    s.rect(-18, 70, 66, 104, BLUE, 6, 28)


# --- money, work, time
@item
def coin(s, t):
    s.oval(0, 0, 86, 86, ORANGE, 14)
    s.oval(0, 0, 74, 74, GOLD, 4)
    s.rect(-7, -52, 7, 52, ORANGE, 3, 4)
    s.line([(28, -28), (0, -38), (-26, -22), (0, 0), (26, 20), (0, 38), (-28, 28)], ORANGE, 13)


@item
def money(s, t):
    for i in range(3):
        s.rect(-96 + i * 8, -34 - i * 14, 80 + i * 8, 58 - i * 14, mix(GREEN, INK, .25 - i * .1), 6, 8)
    s.rect(-66, -48, 82, 16, mix(GREEN, WHITE, .35), 4, 3)
    s.oval(8, -16, 24, 24, GREEN, 4)
    s.rect(4, -32, 12, 0, WHITE, 2, 3)


@item
def card(s, t):
    s.rect(-98, -62, 98, 62, PURPLE, 14, 10)
    s.rect(-98, -40, 98, -16, INK, 0, 2)
    s.rect(-78, 4, -44, 28, GOLD, 5, 3)
    for i in range(4):
        z = s.z
        s.rect(-78 + i * 34, 40, -54 + i * 34, 47, WHITE, 2, 2)
        s.z = z


@item
def cart(s, t):
    s.line([(-100, -66), (-70, -66), (-46, 34), (70, 34)], INK, 11, 10)
    s.poly([(-64, -44), (92, -44), (72, 18), (-48, 18)], ORANGE, 24)
    for x in (-30, 56):
        z = s.z
        s.oval(x, 62, 16, 16, INK, 10)
        s.oval(x, 62, 6, 6, LGREY, 3)
        s.z = z


@item
def box(s, t):
    s.rect(-78, -58, 78, 80, (206, 150, 96), 4, 60)
    s.rect(-16, -58, 16, 80, (232, 190, 140), 0, 3)
    s.rect(34, 44, 64, 66, WHITE, 2, 2)


@item
def chart(s, t):
    s.line([(-90, -84), (-90, 82), (94, 82)], INK, 9)
    for i, (h, c) in enumerate(((40, SKY), (70, TEAL), (104, GOLD), (146, RED))):
        z = s.z
        s.rect(-72 + i * 42, 76 - h * min(1, .4 + t), -42 + i * 42, 76, c, 4, 18)
        s.z = z


@item
def clock(s, t):
    s.oval(0, 0, 94, 94, INK, 18)
    s.oval(0, 0, 80, 80, WHITE, 4)
    for i in range(12):
        z, a = s.z, i * math.pi / 6
        s.oval(math.cos(a) * 66, math.sin(a) * 66, 5, 5, GREY, 2)
        s.z = z
    s.line([(0, 0), (math.sin(t * .5) * 34, -math.cos(t * .5) * 34)], INK, 10)
    s.line([(0, 0), (math.sin(t * 4) * 56, -math.cos(t * 4) * 56)], RED, 7)
    s.oval(0, 0, 9, 9, INK, 3)


@item
def hourglass(s, t):
    q = (t * .35) % 1
    s.poly([(-50, -78), (50, -78), (6, 0), (50, 78), (-50, 78), (-6, 0)], mix(SKY, WHITE, .5), 16)
    s.poly([(-40 * (1 - q), -62 * (1 - q)), (40 * (1 - q), -62 * (1 - q)), (0, 0)], ORANGE, 4)
    s.poly([(-44, 76), (44, 76), (0, 76 - 60 * q)], ORANGE, 4)
    for y in (-94, 78):
        s.rect(-64, y, 64, y + 16, BROWN, 5, 24)


@item
def calendar(s, t):
    s.rect(-84, -76, 84, 88, WHITE, 12, 14)
    s.rect(-84, -76, 84, -36, RED, 12, 4)
    for x in (-44, 44):
        s.rect(x - 6, -94, x + 6, -60, DGREY, 5, 8)
    for i in range(12):
        z = s.z
        c = GOLD if i == int(t * 3) % 12 else LGREY
        s.rect(-66 + i % 4 * 35, -20 + i // 4 * 34, -40 + i % 4 * 35, 4 + i // 4 * 34, c, 4, 4)
        s.z = z


@item
def book(s, t):
    s.poly([(-98, -62), (-2, -46), (-2, 76), (-98, 58)], RED, 16)
    s.z = 0
    s.poly([(98, -62), (2, -46), (2, 76), (98, 58)], RED, 16)
    s.poly([(-90, -68), (0, -52), (0, 64), (-90, 48)], WHITE, 5)
    s.z -= 5
    s.poly([(90, -68), (0, -52), (0, 64), (90, 48)], LGREY, 5)
    for i in range(4):
        z = s.z
        s.poly([(-76, -44 + i * 22), (-16, -34 + i * 22), (-16, -28 + i * 22), (-76, -38 + i * 22)], GREY, 2)
        s.poly([(76, -44 + i * 22), (16, -34 + i * 22), (16, -28 + i * 22), (76, -38 + i * 22)], GREY, 2)
        s.z = z


@item
def briefcase(s, t):
    s.ring(0, -48, 28, DGREY, 11, 180, 360)
    s.rect(-90, -46, 90, 72, BROWN, 14, 26)
    s.rect(-90, 0, 90, 10, mix(BROWN, INK, .4), 0, 3)
    s.rect(-13, -8, 13, 20, GOLD, 4, 5)


@item
def trophy(s, t):
    for x in (-52, 52):
        s.ring(x, -46, 24, ORANGE, 10)
    s.z = 4
    s.poly([(-56, -88), (56, -88), (44, -12), (18, 14), (-18, 14), (-44, -12)], GOLD, 24)
    s.rect(-9, 12, 9, 50, ORANGE, 0, 10)
    s.rect(-44, 48, 44, 84, BROWN, 6, 26)
    s.poly([(0, -72), (8, -52), (28, -50), (12, -38), (18, -18), (0, -30), (-18, -18), (-12, -38), (-28, -50), (-8, -52)], WHITE, 4)


# --- places, vehicles
@item
def house(s, t):
    s.rect(-64, -20, 64, 84, CREAM, 0, 44)
    s.poly([(-92, -14), (0, -94), (92, -14)], RED, 48)
    s.rect(-18, 26, 18, 84, BROWN, 3, 4)
    for x in (-50, 28):
        s.rect(x, 2, x + 22, 24, SKY, 2, 3)


@item
def office(s, t):
    s.rect(-56, -98, 56, 96, BLUE, 4, 44)
    for r in range(6):
        for c in range(3):
            z = s.z
            on = (r * 3 + c * 5 + int(t * 2)) % 4
            s.rect(-42 + c * 32, -84 + r * 28, -22 + c * 32, -66 + r * 28, GOLD if on else mix(BLUE, INK, .5), 2, 3)
            s.z = z


@item
def factory(s, t):
    for x in (-66, -28):
        s.rect(x, -88, x + 22, 10, DGREY, 2, 16)
        for q in range(3):
            k = (t * .4 + q / 3) % 1
            z = s.z
            s.oval(x + 11 + k * 26, -96 - k * 50, 9 + 14 * k, 9 + 12 * k, LGREY, 4)
            s.z = z
    s.z = 6
    s.poly([(-92, 84), (-92, -4), (-40, 26), (-40, -4), (12, 26), (12, -4), (92, 26), (92, 84)], RED, 40)
    for i in range(4):
        z = s.z
        s.rect(-74 + i * 40, 44, -52 + i * 40, 64, GOLD, 2, 3)
        s.z = z


@item
def car(s, t):
    s.poly([(-56, -12), (-34, -56), (34, -56), (62, -12)], mix(RED, INK, .2), 30)
    s.poly([(-42, -14), (-26, -46), (-4, -46), (-4, -14)], SKY, 4)
    s.z -= 4
    s.poly([(4, -14), (4, -46), (27, -46), (46, -14)], SKY, 4)
    s.rect(-102, -16, 102, 38, RED, 18, 38)
    s.rect(84, -4, 102, 10, GOLD, 4, 4)
    for x in (-56, 56):
        z = s.z
        s.oval(x, 40, 25, 25, INK, 10)
        s.oval(x, 40, 12, 12, LGREY, 3)
        a = t * 8
        s.line([(x - math.cos(a) * 11, 40 - math.sin(a) * 11), (x + math.cos(a) * 11, 40 + math.sin(a) * 11)], DGREY, 4)
        s.z = z


@item
def rocket(s, t):
    f = 26 + 10 * math.sin(t * 30)
    s.poly([(-20, 60), (20, 60), (0, 62 + f * 1.7)], ORANGE, 10)
    s.poly([(-11, 60), (11, 60), (0, 62 + f)], GOLD, 5)
    s.z = 0
    s.poly([(-30, 18), (-66, 66), (-26, 54)], RED, 12)
    s.z = 0
    s.poly([(30, 18), (66, 66), (26, 54)], RED, 12)
    s.z = 2
    s.poly([(0, -104), (24, -72), (36, -30), (34, 30), (24, 62), (-24, 62), (-34, 30), (-36, -30), (-24, -72)], WHITE, 26)
    s.poly([(0, -104), (24, -72), (30, -52), (-30, -52), (-24, -72)], RED, 4)
    s.oval(0, -18, 17, 17, INK, 4)
    s.oval(0, -18, 11, 11, SKY, 3)


@item
def plane(s, t):
    s.poly([(-14, -10), (-54, -80), (-26, -80), (34, -10)], GREY, 8)
    s.z = 2
    s.poly([(-78, -10), (-104, -48), (-84, -48), (-52, -12)], RED, 8)
    s.poly([(-92, -14), (60, -20), (92, -8), (104, 6), (88, 18), (-70, 16)], WHITE, 22)
    s.poly([(-14, 8), (-58, 78), (-28, 78), (36, 8)], LGREY, 8)
    for i in range(6):
        z = s.z
        s.oval(-42 + i * 19, -4, 5, 5, SKY, 2)
        s.z = z


@item
def pin(s, t):
    s.poly([(-50, -14), (50, -14), (0, 92)], RED, 20)
    s.z = 0
    s.oval(0, -34, 58, 58, RED, 22)
    s.oval(0, -34, 24, 24, WHITE, 5)


@item
def tower(s, t):
    for a, b in (((-46, 96), (-8, -60)), ((46, 96), (8, -60)), ((-36, 56), (26, 16)), ((36, 56), (-26, 16)),
                 ((-26, 16), (16, -24)), ((26, 16), (-16, -24))):
        s.z = 0
        s.line([a, b], RED, 8, 8)
    s.rect(-15, -78, 15, -54, LGREY, 4, 16)
    for i in range(3):
        k = (t + i / 3) % 1
        for a0 in (-40, 140):
            s.ring(0, -68, 20 + k * 52, mix(SKY, WHITE, k), 6, a0, a0 + 80)


# --- nature, energy, signs
@item
def fire(s, t):
    for k, c in ((1, RED), (.68, ORANGE), (.38, GOLD)):
        w = math.sin(t * 12 + k * 5) * 8
        s.poly([(-54 * k, 84), (-68 * k, 84 - 60 * k), (-40 * k, 84 - 100 * k), (-20 * k + w, 84 - 84 * k), (w, 84 - 186 * k),
                (30 * k + w, 84 - 104 * k), (48 * k, 84 - 118 * k), (66 * k, 84 - 56 * k), (52 * k, 84)], c, 12)


@item
def drop(s, t):
    s.oval(0, 34, 58, 58, SKY, 22)
    s.z = 0
    s.poly([(-52, 10), (0, -98), (52, 10)], SKY, 22)
    s.oval(-22, 36, 11, 18, WHITE, 4)


@item
def snowflake(s, t):
    for i in range(6):
        a = i * math.pi / 3
        c, q = math.cos(a), math.sin(a)
        s.z = 0
        s.line([(0, 0), (c * 92, q * 92)], WHITE, 12, 9)
        for b in (-.5, .5):
            s.line([(c * 54, q * 54), (c * 54 + math.cos(a + b) * 32, q * 54 + math.sin(a + b) * 32)], SKY, 9, 9)


@item
def bolt(s, t):
    s.poly([(18, -100), (-56, 14), (-6, 14), (-22, 100), (58, -26), (8, -26)], GOLD, 24)


@item
def sun(s, t):
    for i in range(10):
        a = i * math.pi / 5 + t * .6
        s.z = 0
        s.line([(math.cos(a) * 66, math.sin(a) * 66), (math.cos(a) * 94, math.sin(a) * 94)], ORANGE, 13)
    s.ball(0, 0, 54, GOLD)


@item
def moon(s, t):
    s.ball(0, 0, 84, LGREY)
    for x, y, r in ((-30, -28, 18), (26, 8, 24), (-22, 40, 13), (32, -46, 10)):
        z = s.z
        s.oval(x, y, r, r, GREY, 3)
        s.z = z


@item
def tree(s, t):
    s.rect(-13, 30, 13, 96, BROWN, 3, 18)
    for x, y, r in ((-34, 6, 36), (34, 6, 36), (0, -38, 48)):
        s.z = 4
        s.oval(x, y, r, r, GREEN, 28)


@item
def star(s, t):
    s.poly([(math.sin(i * math.pi / 5) * (96 if i % 2 == 0 else 42), -math.cos(i * math.pi / 5) * (96 if i % 2 == 0 else 42))
            for i in range(10)], GOLD, 20)


@item
def heart(s, t):
    pts = []
    for i in range(30):
        a = i / 30 * math.tau
        pts.append((16 * math.sin(a) ** 3 * 5.6, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * 5.6))
    s.poly(pts, RED, 24)
    s.oval(-40, -34, 13, 9, WHITE, 3)


@item
def thumbsup(s, t):
    s.rect(-90, -6, -48, 84, BLUE, 6, 22)
    s.poly([(-42, 0), (-6, -88), (18, -88), (24, -64), (12, -14), (84, -14), (94, 4), (76, 78), (-42, 78)], SKIN, 24)


@item
def trash(s, t):
    s.poly([(-62, -46), (62, -46), (50, 94), (-50, 94)], GREY, 28)
    for x in (-26, 0, 26):
        s.rect(x - 4, -26, x + 4, 76, DGREY, 3, 3)
    s.rect(-76, -68, 76, -46, DGREY, 6, 32)
    s.rect(-20, -84, 20, -68, DGREY, 4, 16)


@item
def magnet(s, t):
    s.ring(0, 8, 56, RED, 38, 0, 180, 20)
    for x in (-56, 56):
        s.z = 0
        s.rect(x - 19, -58, x + 19, 12, RED, 0, 8)
        s.rect(x - 19, -84, x + 19, -50, LGREY, 0, 10)


@item
def check(s, t):
    s.oval(0, 0, 90, 90, GREEN, 18)
    s.line([(-42, 2), (-12, 34), (44, -30)], WHITE, 20)


@item
def cross(s, t):
    s.oval(0, 0, 90, 90, RED, 18)
    s.line([(-34, -34), (34, 34)], WHITE, 20)
    s.z -= 5
    s.line([(-34, 34), (34, -34)], WHITE, 20)


@item
def warning(s, t):
    s.poly([(0, -92), (100, 80), (-100, 80)], INK, 14)
    s.poly([(0, -70), (82, 70), (-82, 70)], GOLD, 5)
    s.poly([(-9, -30), (9, -30), (5, 30), (-5, 30)], INK, 4)
    s.oval(0, 48, 8, 8, INK, 4)


@item
def question(s, t):
    s.oval(0, 0, 92, 92, PURPLE, 18)
    s.ring(0, -22, 28, WHITE, 17, 180, 395)
    s.line([(20, -4), (0, 16), (0, 28)], WHITE, 17)
    s.oval(0, 54, 11, 11, WHITE, 6)


OBJECTS = tuple(sorted(ITEMS))


@lru_cache(maxsize=512)
def _shapes(name: str, tick: int) -> tuple:
    s = Shapes()
    ITEMS[name](s, tick / 15)
    return tuple(s.out)


# ------------------------------------------------------------------ painters
class Painter:
    """Draws shapes on a frame in one of the three looks."""

    def __init__(self, look: str, seed: int = 0, font: str | None = None):
        self.look, self.seed, self.font = look, seed, font
        self.paper = _paper_texture() if look == "paper" else None
        self.img = self.d = None

    def on(self, img):
        self.img, self.d = img, ImageDraw.Draw(img, "RGBA")
        return self

    # -- objects
    def item(self, name, x, y, size, t=0.0, rot=0.0, yaw=None, tint=None, shadow=True):
        """size = height in pixels of the 200-unit box; rot in radians; tint = (colour, 0..1)."""
        k = size / 200
        if k <= .02:
            return
        shapes = _shapes(name, int(t * 15) % 900)
        if tint:
            shapes = [(a, b, mix(c, tint[0], tint[1]), z, d, e) for a, b, c, z, d, e in shapes]
        co, si = math.cos(rot), math.sin(rot)
        if self.look == "3d":
            self._solid(shapes, x, y, k, co, si, .5 * math.sin(t * .9 + self.seed) if yaw is None else yaw, shadow, size)
        else:
            self._flat(shapes, x, y, k, co, si, shadow, name, t)

    def _flat(self, shapes, x, y, k, co, si, shadow, name, t):
        d, paper = self.d, self.look == "paper"
        if paper:  # stop motion: the cut-out is put down slightly differently 6 times a second
            r = random.Random(f"{name}{int(t * 6)}")
            a = r.uniform(-.022, .022)
            co, si = co * math.cos(a) - si * math.sin(a), si * math.cos(a) + co * math.sin(a)
            x, y = x + r.uniform(-2, 2), y + r.uniform(-2, 2)
        polys = [([(x + (px * co - py * si) * k, y + (px * si + py * co) * k) for px, py in pts], col, dep, ex, z)
                 for _, pts, col, z, dep, ex in shapes]
        if shadow and not paper:
            o = 10 * min(1.4, k)
            for pts, *_ in polys[:8]:
                d.polygon([(px + o, py + o) for px, py in pts], fill=(0, 0, 0, 38))
        for i, (pts, col, dep, ex, z) in enumerate(polys):
            if paper:
                o = (3 + min(dep, 26) * .34) * min(1.5, max(.5, k))
                if shadow or i:
                    d.polygon([(px + o * .7, py + o) for px, py in pts], fill=(20, 10, 30, 70))
                d.polygon(pts, fill=mix(col, (238, 226, 206), .1))
                if dep >= 8:  # the white cut edge of thick paper
                    d.line(pts + pts[:2], fill=mix(col, WHITE, .55), width=max(1, int(2.4 * min(1.4, k))))
            else:
                d.polygon(pts, fill=col)
                if ex:  # soft light on round things
                    bx, by, br = ex
                    q = [(x + (bx + math.cos(a / 14 * math.tau) * br * .8 - br * .13) * k,
                          y + (by + math.sin(a / 14 * math.tau) * br * .8 - br * .13) * k) for a in range(14)]
                    d.polygon(q, fill=mix(col, WHITE, .16))

    def _solid(self, shapes, x, y, k, co, si, yaw, shadow, size):
        d = self.d
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(-.2), math.sin(-.2)
        f = 760.0

        def pr(px, py, pz):
            px, py = px * co - py * si, px * si + py * co
            pz -= 14
            xx, zz = px * cy + pz * sy, -px * sy + pz * cy
            yy, zz = py * cp - zz * sp, py * sp + zz * cp
            q = f / (f - zz) * k
            return x + xx * q, y + yy * q

        if shadow:
            sx, sh = size * .42, size * .085
            for m, a in ((1.25, 26), (1.0, 40), (.75, 46)):
                d.ellipse((x - sx * m, y + size * .56 - sh * m, x + sx * m, y + size * .56 + sh * m), fill=(0, 0, 0, a))
        front = .9 + .16 * math.cos(yaw - .5)
        for kind, pts, col, z, dep, ex in shapes:
            a = [pr(px, py, z) for px, py in pts]
            b = [pr(px, py, z + dep) for px, py in pts]
            n = len(pts)
            for i in range(n):
                j = (i + 1) % n
                q = (a[i], a[j], b[j], b[i])
                area = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0])
                if area <= 0:  # this side points away from the camera
                    continue
                ex_, ey_ = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
                m = math.hypot(ex_, ey_) or 1
                lit = (ey_ / m * -.35 + -ex_ / m * -.75)  # light from the upper left
                d.polygon(q, fill=mix(col, INK, .42 - .24 * lit) if lit < .5 else mix(col, WHITE, .22))
            face = mix(col, WHITE, front - 1) if front > 1 else mix(col, INK, 1 - front)
            d.polygon(b, fill=face)
            if ex:
                bx, by, br = ex
                px0, py0 = pr(bx, by, z + dep)
                rr = br * k
                for i in range(12):
                    q = i / 12
                    r = rr * (1 - q)
                    ox, oy = px0 - rr * .34 * q, py0 - rr * .38 * q
                    d.ellipse((ox - r, oy - r, ox + r, oy + r), fill=mix(mix(col, INK, .38), mix(col, WHITE, .55), q ** .8))
            elif dep >= 8 and n <= 24:  # light catches the upper edge
                d.line(b, fill=mix(face, WHITE, .3), width=2)

    # -- text
    def text(self, x, y, s, size, col=WHITE, anchor="mm", stroke=0, shade=None):
        font = _font(self.font, int(size))
        if shade:
            self.d.text((x + size * .06, y + size * .08), s, font=font, fill=shade, anchor=anchor)
        self.d.text((x, y), s, font=font, fill=col, anchor=anchor, stroke_width=stroke, stroke_fill=INK)

    def width(self, s, size):
        return _font(self.font, int(size)).getlength(s)

    def pill(self, x, y, s, size, seed=0, bg=None, col=None):
        """A label centred at x, y in the style of the look. Returns its half height."""
        w, h = self.width(s, size) / 2 + size * .6, size * .85
        if self.look == "paper":
            a = random.Random(s + str(seed)).uniform(-.05, .05)
            r = random.Random(s)
            pts = [(-w, -h), (w, -h)] + [(w + r.uniform(-6, 6), -h + 2 * h * q / 5) for q in range(1, 5)] + [(w, h), (-w, h)] \
                + [(-w + r.uniform(-6, 6), h - 2 * h * q / 5) for q in range(1, 5)]
            pts = [(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)) for px, py in pts]
            self.d.polygon([(px + 5, py + 7) for px, py in pts], fill=(20, 10, 30, 80))
            self.d.polygon(pts, fill=bg or CREAM)
            self.text(x, y - size * .05, s, size, col or INK)
        else:
            dark = self.look == "3d"
            self.d.rounded_rectangle((x - w + 4, y - h + 8, x + w + 4, y + h + 8), h, fill=(0, 0, 0, 60))
            self.d.rounded_rectangle((x - w, y - h, x + w, y + h), h, fill=bg or ((22, 24, 44) if dark else WHITE))
            self.text(x, y - size * .05, s, size, col or (WHITE if dark else INK))
        return h


@lru_cache(maxsize=64)
def _font(path: str | None, size: int):
    for p in (path, "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            if p and Path(p).is_file():
                return ImageFont.truetype(str(p), size)
        except OSError:
            continue
    return ImageFont.load_default(size)


@lru_cache(maxsize=1)
def _paper_texture() -> Image.Image:
    fine = Image.effect_noise((W, H), 26).point(lambda v: min(255, 246 + (v - 128) // 7))
    big = Image.effect_noise((W // 10, H // 10), 60).resize((W, H), Image.BICUBIC).point(lambda v: min(255, 251 + (v - 128) // 12))
    return Image.merge("RGB", (ImageChops.multiply(fine, big),) * 3)


# ------------------------------------------------------------------ backgrounds
def backdrop(look: str, pal, seed: int) -> Image.Image:
    rng = random.Random(seed)
    a, b = pal
    img = Image.new("RGB", (W, H), a)
    d = ImageDraw.Draw(img, "RGBA")
    if look == "paper":
        base = mix(b, CREAM, .62)
        d.rectangle((0, 0, W, H), fill=base)
        for i in range(5):  # torn paper hills, darker towards the viewer
            y = 300 + i * 190
            c = mix(mix(b, CREAM, .5 - i * .12), a, i * .13)
            ph, amp = rng.uniform(0, 6), rng.uniform(26, 62)
            top = [(x, y + math.sin(x / 150 + ph) * amp + math.sin(x / 57 + ph * 2) * 13 + rng.uniform(-3, 3)) for x in range(-20, W + 40, 16)]
            d.polygon([(px, py - 9) for px, py in top] + [(W + 40, H), (-20, H)], fill=(20, 10, 30, 42))
            d.polygon([(px, py - 4) for px, py in top] + [(W + 40, H), (-20, H)], fill=mix(c, WHITE, .6))
            d.polygon(top + [(W + 40, H), (-20, H)], fill=c)
        for i in range(3):
            x, y, r = rng.randint(60, W - 60), rng.randint(90, 250), rng.randint(28, 46)
            for q in range(3):
                d.ellipse((x + q * r - r + 5, y - r * .6 + 8, x + q * r + r + 5, y + r * .6 + 8), fill=(20, 10, 30, 40))
            for q in range(3):
                d.ellipse((x + q * r - r, y - r * .6, x + q * r + r, y + r * .6), fill=WHITE)
    elif look == "3d":
        for y in range(0, H, 4):
            q = y / H
            c = mix(mix(b, WHITE, .12), a, min(1, q * 1.5)) if q < .66 else mix(mix(a, INK, .1), mix(b, INK, .1), (q - .66) * 2.4)
            d.rectangle((0, y, W, y + 4), fill=c)
        for i in range(14):  # soft spot light behind the object
            r = 430 - i * 28
            d.ellipse((CX - r, CY - 40 - r, CX + r, CY - 40 + r), fill=mix(b, WHITE, .3) + (9,))
        top, side = mix(b, WHITE, .24), mix(a, INK, .3)
        d.ellipse((CX - 320, 846 - 44, CX + 320, 1010), fill=side)
        d.rectangle((CX - 320, 846, CX + 320, 906), fill=side)
        d.ellipse((CX - 320, 762, CX + 320, 930), fill=top)
        d.ellipse((CX - 268, 776, CX + 268, 916), fill=mix(top, WHITE, .14))
    else:
        d.rectangle((0, 0, W, H), fill=a)
        x, y = rng.choice((90, W - 90)), rng.randint(180, 420)
        for i, r in enumerate((620, 470, 330)):
            d.ellipse((x - r, y - r, x + r, y + r), fill=mix(a, b, (i + 1) / 3.4))
        for _ in range(9):
            x, y, r = rng.randint(0, W), rng.randint(60, H - 60), rng.randint(6, 26)
            if rng.random() < .5:
                d.ellipse((x - r, y - r, x + r, y + r), outline=mix(b, WHITE, .35), width=5)
            else:
                d.line((x - r, y, x + r, y), fill=mix(b, WHITE, .35), width=6)
                d.line((x, y - r, x, y + r), fill=mix(b, WHITE, .35), width=6)
        d.ellipse((-160, 1010, W + 160, 1700), fill=mix(a, INK, .28))
    return img


# ------------------------------------------------------------------ scenes
def back(x):
    """Pop-in curve that overshoots a little."""
    x = max(0.0, min(1.0, x)) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


class Shot:
    def __init__(self, spec: dict, dur: float, idx: int, look: str, p: Painter):
        self.s, self.dur, self.look, self.p = spec, max(.5, dur), look, p
        self.ev, self.a, self.b = spec["event"], spec["object"], spec["object2"]
        self.idx = idx
        pal = PALETTES[(idx + p.seed) % len(PALETTES)]
        self.pal = pal
        self.bg = backdrop(look, pal, p.seed * 97 + idx)
        if spec["view"] == "compare":
            self._halves()
        self.rng = random.Random(idx)
        self.nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", spec["value"])]

    def _halves(self):
        other = PALETTES[(self.idx + self.p.seed + 2) % len(PALETTES)]
        right = backdrop(self.look, other, self.p.seed * 97 + self.idx + 50)
        self.bg.paste(right.crop((W // 2, 0, W, H)), (W // 2, 0))
        ImageDraw.Draw(self.bg).rectangle((W // 2 - 5, 0, W // 2 + 5, H), fill=WHITE)

    def frame(self, t: float, first: bool = False) -> Image.Image:
        if self.look == "paper":
            t = int(t * 12) / 12
        img = self.bg.copy()
        p = self.p.on(img)
        k = min(1.0, t / self.dur)
        # the first shot of the video starts with the object already there: no empty opening frame
        getattr(self, self.s["view"])(p, t, k, 1.0 if first else back(t / .45))
        self._labels(p, t)
        if self.look == "paper":
            img = ImageChops.multiply(img, p.paper)
        return img

    # -- views
    def hero(self, p, t, k, pop, x=CX, y=CY, size=450, name=None):
        name, ev = name or self.a, self.ev
        self.anchor = (x + size * .2, y - size * .12)
        rot, tint = math.sin(t * 1.6) * .05, None
        y += math.sin(t * 2.2) * 9
        s = size * pop * (1 + .05 * k)
        if ev in ("drop", "crack"):
            hit = .42
            if t < hit:
                q = (t / hit) ** 2
                y, rot = -200 + (y + 200) * q, .7 * (1 - q)
            elif t < hit + .5:
                u = (t - hit) / .5
                y -= abs(math.sin(u * math.pi * 2)) * 46 * (1 - u)
                rot = .12 * (1 - u)
            else:
                rot = .08
            s = size
        elif ev == "grow":
            s *= .7 + .55 * ease(k * 1.1)
        elif ev == "vibrate":
            x += math.sin(t * 70) * 7
        elif ev == "fast":
            x += math.sin(t * 22) * 5
            rot = -.08
        elif ev == "heat":
            tint = (RED, .12 + .3 * ease(k))
            x += math.sin(t * 50) * 2 * k
        elif ev == "cold":
            tint = (SKY, .45 * ease(k * 1.4))
        elif ev == "off":
            tint = (DGREY, .65)
            rot, y = .06, y
        elif ev == "hack":
            tint = (RED, .3 if int(t * 7) % 3 == 0 else .06)
            x += random.Random(int(t * 14)).choice((-9, 0, 0, 9))
        elif ev == "slow":
            tint = (GREY, .35)
        if ev in ("signal", "charge", "idle", "flow"):
            self._glow(p, x, y, size, t)
        if ev == "fast":
            for i in range(11):
                yy, ln = 210 + i * 66, 130 + i * 47 % 150
                xx = W - (t * 1300 + i * 211) % (W + 300)
                p.d.rounded_rectangle((xx, yy, xx + ln, yy + 8), 4, fill=(255, 255, 255, 150))
        p.item(name, x, y, s, t, rot, tint=tint)
        self._effect(p, x, y, size, t, k)

    def _glow(self, p, x, y, size, t):
        for i in range(3):
            q = (t * .6 + i / 3) % 1
            r = size * (.42 + q * .42)
            p.d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(120 * (1 - q))), width=7)

    def _effect(self, p, x, y, size, t, k):
        d, ev = p.d, self.ev
        if ev in ("drop", "crack") and t > .42:
            u = t - .42
            r = random.Random(4)
            for i in range(7):
                a, px, py = i * .9 + .3, x + size * .05, y
                pts = [(px, py)]
                for q in range(4):
                    px, py = px + math.cos(a) * size * .085, py + math.sin(a) * size * .085
                    a += r.uniform(-.6, .6)
                    pts.append((px, py))
                n = max(2, min(5, int(2 + u * 9)))
                d.line(pts[:n], fill=INK, width=8)
                d.line(pts[:n], fill=WHITE, width=4)
            if u < .8:
                for i in range(12):
                    a = -math.pi * i / 11
                    q = 1 - (1 - u / .8) ** 2
                    d.ellipse(_c(x + math.cos(a) * size * .75 * q, y + size * .5 + math.sin(a) * size * .28 * q, 16 * (1 - u / .8) + 1),
                              fill=(255, 255, 255, 200))
        elif ev == "water":
            top = H - (H - 420) * ease(k * 1.2) * .9
            wave = [(xx, top + math.sin(xx / 60 + t * 5) * 13 + math.sin(xx / 27 - t * 4) * 5) for xx in range(0, W + 24, 24)]
            d.polygon(wave + [(W, H), (0, H)], fill=(50, 160, 250, 130))
            d.line(wave, fill=(235, 250, 255, 235), width=9)
            for i in range(16):
                q = (t * .45 + i / 16) % 1
                yy = H - q * (H - top)
                r = 5 + i % 4 * 4
                d.ellipse(_c((i * 137) % W + math.sin(q * 8 + i) * 12, yy, r), outline=(240, 250, 255, 220), width=3)
        elif ev == "heat":
            for i in range(5):
                p.item("fire", x + (i - 2) * size * .24, y + size * .5 - (i % 2) * 12, size * (.24 + .16 * ease(k)) * (1.2 if i == 2 else 1),
                       t + i * .37, shadow=False)
        elif ev == "cold":
            for i in range(18):
                q = (t * .22 + i * .173) % 1
                p.item("snowflake", (i * 131 + math.sin(t + i) * 30) % W, q * H, 34 + i % 3 * 16, 0, t + i, 0, shadow=False)
        elif ev == "charge":
            for i in range(6):
                q = (t * .7 + i / 6) % 1
                a = i * 1.05
                r = size * (.95 - .5 * q)
                p.item("bolt", x + math.cos(a) * r, y + math.sin(a) * r, 74 * math.sin(q * math.pi) + 8, 0, 0, 0, shadow=False)
        elif ev == "tap":
            q = (t * 1.05) % 1
            press = math.sin(min(1, q * 2.2) * math.pi)
            if .22 < q < .8:
                r = (q - .22) * 330
                d.ellipse(_c(x + 20, y + 30, r), outline=(255, 255, 255, int(230 * (1 - (q - .22) / .58))), width=9)
            p.item("hand", x + 44, y + size * .5 - press * 42, size * .56, 0, -.12, .15)
        elif ev == "hack":
            for i in range(5):
                a, r = i * 1.257 + t * .7, size * (.66 - .1 * math.sin(t * 3 + i))
                p.item("virus", x + math.cos(a) * r, y + math.sin(a) * r * .95, size * .22, t + i)
        elif ev == "slow":
            p.item("hourglass", x + size * .4, y + size * .34, size * .4, t)
        elif ev == "scan":
            yy = y + math.sin(t * 2.6) * size * .5
            d.rectangle((x - size * .6, yy - 34, x + size * .6, yy), fill=(90, 255, 170, 46))
            d.rounded_rectangle((x - size * .62, yy - 5, x + size * .62, yy + 5), 5, fill=(110, 255, 180, 245))
        elif ev == "block":
            q = back((t - .35) / .35) if t > .35 else 0
            if q:
                r = size * .52 * q
                d.ellipse(_c(x, y, r), outline=RED, width=int(size * .075))
                d.line((x - r * .68, y - r * .68, x + r * .68, y + r * .68), fill=RED, width=int(size * .075))
        elif ev == "signal":
            for i in range(4):
                q = (t * .9 + i / 4) % 1
                r = size * (.3 + q * .5)
                for a0 in (-32, 148):
                    d.arc(_c(x, y - size * .1, r), a0, a0 + 64, fill=(255, 255, 255, int(255 * (1 - q))), width=13)
        elif ev == "idle":
            for i in range(6):
                q = (t * .6 + i / 6) % 1
                a = i * 1.05 + .4
                p.item("star", x + math.cos(a) * size * .68, y + math.sin(a) * size * .68, 46 * math.sin(q * math.pi), 0, t, 0, shadow=False)

    def inside(self, p, t, k, pop):
        """The object, and a magnifier circle that opens to show what is inside it."""
        p.item(self.a, CX - 90, CY - 70, 400 * pop, t, math.sin(t * 1.5) * .03)
        self.anchor = (CX - 130, CY - 150)
        q = back((t - .35) / .5) if t > .35 else 0
        if q > .02:
            x, y, r = CX + 130, CY + 150, 172 * q
            p.d.line((CX - 60, CY - 40, x, y), fill=WHITE, width=10)
            p.d.ellipse(_c(x + 8, y + 12, r + 14), fill=(0, 0, 0, 70))
            p.d.ellipse(_c(x, y, r + 14), fill=WHITE)
            p.d.ellipse(_c(x, y, r), fill=mix(self.pal[0], INK, .35))
            keep, self.anchor2 = self.anchor, (x + 60, y + 20)
            tint = {"heat": (RED, .3), "cold": (SKY, .4), "off": (DGREY, .6)}.get(self.ev)
            shake = math.sin(t * 60) * 4 if self.ev in ("vibrate", "heat", "hack") else 0
            p.item(self.b, x + shake, y, r * 1.18 * (1 + .06 * math.sin(t * 4)), t, tint=tint)
            self._effect_small(p, x, y, r, t)
            self.anchor = keep

    def _effect_small(self, p, x, y, r, t):
        name = {"heat": "fire", "charge": "bolt", "hack": "virus", "cold": "snowflake", "water": "drop", "block": "cross",
                "off": "cross", "slow": "hourglass", "scan": "magnifier", "crack": "warning"}.get(self.ev)
        if name:
            for i in range(3 if name not in ("cross", "hourglass", "magnifier", "warning") else 1):
                a = i * 2.1 + t * .8 if name in ("bolt", "virus", "drop", "snowflake") else .8 + i * .8
                p.item(name, x + math.cos(a) * r * .72, y + math.sin(a) * r * .72, r * .5, t + i, shadow=False)

    def flow(self, p, t, k, pop):
        """Something travels from the first object to the second."""
        x0, y0, x1, y1 = CX - 165, CY - 105, CX + 165, CY + 195
        q2 = back((t - .25) / .45) if t > .25 else 0
        c1, c2 = (x0 + 330, y0 - 10), (x1 - 330, y1 + 10)

        def at(q):
            u = 1 - q
            return tuple(u ** 3 * a + 3 * u * u * q * b + 3 * u * q * q * c + q ** 3 * e
                         for a, b, c, e in zip((x0, y0), c1, c2, (x1, y1)))
        bad = self.ev in ("block", "off", "slow", "hack")
        end = ease((t - .3) / .6)
        if end > 0:
            for i in range(26):
                if i / 26 <= end and i % 2 == 0:
                    p.d.line((at(i / 26), at((i + 1) / 26)), fill=(255, 255, 255, 210), width=11)
        if t > .7:
            n = 3 if bad else 6
            what = {"charge": "bolt", "water": "drop", "heat": "fire", "hack": "virus", "signal": "wifi"}.get(self.ev)
            for i in range(n):
                q = ((t - .7) * (.28 if bad else .6) + i / n) % 1
                if self.ev in ("block", "off") and q > .46:
                    continue
                x, y = at(q)
                if what:
                    p.item(what, x, y, 78, t + i, shadow=False)
                else:
                    p.d.rounded_rectangle((x - 22, y - 18, x + 22, y + 18), 9, fill=(GOLD, PINK, GREEN)[i % 3])
                    p.d.rounded_rectangle((x - 11, y - 5, x + 11, y + 1), 3, fill=WHITE)
        p.item(self.a, x0, y0, 290 * pop, t)
        p.item(self.b, x1, y1, 290 * q2, t + .4, tint=(DGREY, .55) if self.ev in ("block", "off") else None)
        if self.ev in ("block", "off") and t > .8:
            p.item("cross", *at(.5), 130 * back((t - .8) / .3), t)
        self.anchor, self.anchor2 = (x0 + 40, y0 - 60), (x1 - 30, y1 + 60)

    def compare(self, p, t, k, pop):
        v = self.nums[:2] if len(self.nums) >= 2 and max(self.nums[:2]) > 0 else None
        for i, (x, name, key) in enumerate(((W // 4, self.a, "label"), (W * 3 // 4, self.b, "label2"))):
            q = pop if i == 0 else back((t - .25) / .45) if t > .25 else 0
            p.item(name, x, 400 + math.sin(t * 2 + i) * 7, 245 * q, t + i)
            g = ease((t - .5 - i * .25) / .8)
            if v and g > 0:
                top, bot = 860 - 260 * max(.08, v[i] / max(v)) * g, 860
                c = (SKY, GOLD)[i]
                if self.look == "3d":
                    p.d.polygon([(x + 62, top), (x + 86, top - 18), (x + 86, bot - 18), (x + 62, bot)], fill=mix(c, INK, .4))
                    p.d.polygon([(x - 62, top), (x - 38, top - 18), (x + 86, top - 18), (x + 62, top)], fill=mix(c, WHITE, .45))
                p.d.rounded_rectangle((x - 62, top, x + 62, bot), 0 if self.look == "3d" else 16, fill=c)
                n = v[i] * g
                p.text(x, top - 44, f"{n:.0f}" if v[i] == int(v[i]) else f"{n:.1f}", 58, WHITE, stroke=4)
            if self.s[key]:
                size = min(38, 38 * 280 / max(1, p.width(self.s[key], 38)))
                p.pill(x, 930 if v else 620, self.s[key], size)
        q = back((t - .55) / .3) if t > .55 else 0
        if q > .05:
            p.d.ellipse(_c(W / 2, 400, 52 * q), fill=WHITE)
            p.text(W / 2, 397, "VS", 44 * q, INK)

    def number(self, p, t, k, pop):
        p.item(self.a, CX, CY - 180, 300 * pop, t)
        s = self.s["value"]
        m = re.search(r"\d+(?:[.,]\d+)?", s)
        q = ease(t / 1.0)
        if m and "." not in m.group(0) and "," not in m.group(0):
            s = s[:m.start()] + str(int(int(m.group(0)) * q)) + s[m.end():]
        parts = s.split(" ", 1) if len(s) > 7 else [s]
        y = CY + 100
        for i, line in enumerate(parts):
            size = min(230 if i == 0 else 110, (230 if i == 0 else 110) * 560 / max(1, p.width(line, 230 if i == 0 else 110)))
            if i:
                y += size * .5 + 8
            p.text(CX, y, line, size * (.8 + .2 * pop), GOLD if i == 0 else WHITE, stroke=8, shade=(0, 0, 0, 90))
            y += size * .55
        if 1.0 < t < 1.8:
            for i in range(22):
                a, r = i * .2856, 210 + (t - 1) * 420
                p.d.ellipse(_c(CX + math.cos(a) * r, CY + 60 + math.sin(a) * r, 11 * (1.8 - t) + 2), fill=(GOLD, PINK, SKY)[i % 3])
        self.anchor = None

    def chart(self, p, t, k, pop):
        down = self.ev in ("slow", "block", "drop", "off", "crack")
        g = ease(t / min(1.8, self.dur * .7))
        ys = [.2, .3, .26, .48, .62, 1.0]
        if down:
            ys = [1 - y * .9 for y in ys]
        p.d.rounded_rectangle((70, 340, W - 70, 880), 26, fill=(255, 255, 255, 240) if self.look != "3d" else (24, 28, 54, 235))
        for i in range(4):
            p.d.line((100, 440 + i * 110, W - 100, 440 + i * 110), fill=(140, 150, 180, 90), width=3)
        c = RED if down else GREEN
        pts = [(120 + i * 96, 830 - y * 400) for i, y in enumerate(ys)]
        for i, (x, y) in enumerate(pts):
            h = (846 - y) * min(1, max(0, g * 6 - i))
            if h > 4:
                p.d.rounded_rectangle((x - 30, 846 - h, x + 30, 846), 10, fill=mix(c, WHITE, .45 - i * .06) + (210,))
        n = g * (len(pts) - 1)
        path = pts[:int(n) + 1]
        if int(n) < len(pts) - 1:
            a, b = pts[int(n)], pts[int(n) + 1]
            path.append((a[0] + (b[0] - a[0]) * (n % 1), a[1] + (b[1] - a[1]) * (n % 1)))
        if len(path) > 1:
            p.d.line(path, fill=c, width=14, joint="curve")
        x, y = path[-1]
        p.item(self.a, min(W - 110, max(110, x)), y - 90, 190 * pop, t)
        self.anchor = None

    def many(self, p, t, k, pop):
        """The object multiplies until it fills the screen."""
        order = sorted(range(12), key=lambda i: abs(i // 3 - 1.5) + abs(i % 3 - 1))
        for n, i in enumerate(order):
            t0 = -1 if n < 2 and pop == 1.0 else n * min(.14, self.dur / 16)
            q = back((t - t0) / .35) if t > t0 else 0
            x, y = 140 + i % 3 * 220, 385 + i // 3 * 190
            tint = (RED, .4) if self.ev in ("hack", "heat") and (i + int(t * 4)) % 3 == 0 else None
            p.item(self.a if n % 4 else self.b, x, y + math.sin(t * 3 + i) * 6, 170 * q, t + i * .2, math.sin(t * 2 + i) * .08, tint=tint)
        self.anchor = None

    def cycle(self, p, t, k, pop):
        """Two objects chase each other in a loop: habits, updates, back and forth."""
        r = 200
        for i in range(2):
            a0 = math.degrees(t * .9) + i * 180 + 32
            p.d.arc(_c(CX, CY, r), a0, a0 + 104, fill=WHITE, width=15)
            a = math.radians(a0 + 108)
            hx, hy = CX + math.cos(a) * r, CY + math.sin(a) * r
            p.d.polygon([(hx + math.cos(a) * 28, hy + math.sin(a) * 28), (hx - math.cos(a) * 28, hy - math.sin(a) * 28),
                         (hx - math.sin(a) * 40, hy + math.cos(a) * 40)], fill=WHITE)
        pos = []
        for i, name in enumerate((self.a, self.b)):
            a = t * .9 + i * math.pi
            x, y = CX + math.cos(a) * r, CY + math.sin(a) * r
            pos.append((x, y))
            p.item(name, x, y, 230 * (pop if i == 0 else 1), t + i)
        self.anchor, self.anchor2 = pos

    # -- labels
    def _labels(self, p, t):
        s = self.s
        if s["time"] and t > (2.5 if self.idx == 0 else .1):
            p.pill(CX, 160, s["time"], 46 * back((t - (2.5 if self.idx == 0 else .1)) / .3), 1, bg=GOLD, col=INK)
        if s["view"] == "compare":
            return
        for i, key in enumerate(("label", "label2")):
            t0 = .5 + i * .5 + (2.1 if self.idx == 0 else 0)  # the hook text has the first seconds for itself
            if not s[key] or t < t0:
                continue
            if i and s["view"] not in ("inside", "flow", "cycle"):
                continue
            anchor = getattr(self, "anchor2" if i else "anchor", None)
            q = back((t - t0) / .3)
            size = 42 * min(1, 420 / max(1, p.width(s[key], 42)))
            half = p.width(s[key], size) / 2 + size * .6
            right = (anchor[0] if anchor else CX) >= CX
            if anchor and s["view"] == "cycle":
                x, y = anchor[0], anchor[1] + (150 if anchor[1] < 700 else -150)
            elif anchor:
                x, y = (W - half - (40 if i == 0 else 110) if right else half + 40), (256 if i == 0 else anchor[1] - 230)
                p.d.line((x, y, x + (anchor[0] - x) * min(1, q), y + (anchor[1] - y) * min(1, q)), fill=WHITE, width=6)
                p.d.ellipse(_c(*anchor, 10), fill=WHITE, outline=INK, width=3)
            else:
                x, y = CX, 256 if s["view"] != "number" else 880
            p.pill(min(W - half - 20, max(half + 20, x)), y, s[key], max(4, size * q), i)


def _c(x, y, r):
    r = max(1, r)
    return x - r, y - r, x + r, y + r


# ------------------------------------------------------------------ choosing scenes
_OBJECT_WORDS = (
    ("wifi", r"wi-?fi|bluetooth"), ("router", r"router|modem"), ("tower", r"5g|4g|cell tower|antenna"),
    ("laptop", r"laptop|macbook|computer|\bpc\b|windows"), ("watch", r"smart ?watch"), ("earbuds", r"earbud|airpod|headphone"),
    ("camera", r"camera|photo|selfie"), ("battery", r"batter"), ("plug", r"charg|plug|power bank"), ("chip", r"chip|processor|cpu|gpu"),
    ("server", r"server|data ?cent"), ("cloud", r"cloud|backup"), ("satellite", r"satellite|gps|orbit"),
    ("robot", r"\bai\b|robot|chatgpt|gemini|assistant"), ("brain", r"brain|think|memory|neural|learn"),
    ("gamepad", r"\bgam(?:e|ing)|playstation|xbox|nintendo"), ("keyboard", r"keyboard|typing"), ("mic", r"microphone|voice|listen|podcast"),
    ("speaker", r"speaker|sound|music|audio"), ("cable", r"cable|usb|hdmi|wire"), ("disk", r"storage|ssd|hard drive"),
    ("lock", r"password|privacy|secur|locked"), ("hacker", r"hack|scam|thief|steal|criminal"), ("virus", r"virus|malware|\bbug\b"),
    ("eye", r"spy|watch(?:es|ing) you|track|secretly"), ("shield", r"protect|safe"), ("key", r"\bkey\b|unlock|login"),
    ("money", r"money|price|cost|dollar|cash|\$|expensive|cheap"), ("card", r"credit card|payment|\bpay\b"), ("coin", r"coin|crypto|bitcoin"),
    ("cart", r"\bbuy|shop|store|amazon"), ("chart", r"grow|percent|%|sales|market"), ("clock", r"time|hour|minute|second|wait"),
    ("calendar", r"\bday|week|month|year"), ("mail", r"e-?mail|inbox|gmail"), ("chat", r"message|chat|text(?:ing|ed)?\b|whatsapp|comment"),
    ("folder", r"folder|files"), ("trash", r"delete|remove|uninstall"), ("magnifier", r"search|google|find"), ("gear", r"setting|option|turn (?:on|off)|disable|enable"),
    ("browser", r"browser|chrome|website|tab\b"), ("app", r"\bapps?\b"), ("globe", r"internet|world|global|earth|country"),
    ("rocket", r"rocket|launch|faster|boost|spacex"), ("car", r"\bcar\b|tesla|drive"), ("plane", r"plane|airplane mode|flight"),
    ("office", r"company|office|apple|microsoft|corporat"), ("factory", r"factory|manufactur"), ("people", r"people|users|everyone|million"),
    ("person", r"inventor|founder|he |she |man |woman |someone"), ("bulb", r"idea|trick|tip|invent"), ("sun", r"\bsun\b|solar"),
    ("snowflake", r"cold|freez"), ("fire", r"\bhot\b|heat|burn"), ("drop", r"water|rain|wet"), ("phone", r"phone|iphone|android|screen|samsung"),
)

STYLE_GUIDE = (
    "- visual_style: the look that explains THIS topic best. Decide from the topic, not from habit:\n"
    "  pixel = what happens INSIDE a device or how hardware works (battery, chip, screen, RAM, signal, camera), gaming.\n"
    "  3d = physical products, machines, vehicles, space, comparing sizes or designs of real objects.\n"
    "  paper = stories: history, inventions, a person or a company, 'how it started', surprising true stories.\n"
    "  vector = ideas you cannot film: apps, settings and tips, AI, internet, privacy, money, statistics.\n"
    "  stock = real footage; only when the viewer must SEE the real thing: news, real places, people, nature.\n"
)


def prompt_rules() -> str:
    """How the AI has to describe vector / paper / 3d scenes."""
    return (
        "- scenes for vector, paper and 3d: one scene per sentence of the script, in the same order; the picture must"
        " literally show that sentence. Use at least 4 different views and never the same view and object twice in a row;"
        " the last scene shows the same object as the first so the video loops.\n"
        "  view: hero (one object and an event) / inside (object, and object2 is what is inside or behind it) / flow"
        " (something goes from object to object2) / compare (object against object2) / number (one number from the script in"
        " value) / chart (rises, or falls with event slow) / many (the object multiplies) / cycle (object and object2 in a loop).\n"
        f"  object, object2: only from this list: {', '.join(OBJECTS)}.\n"
        "  label, label2, time, value: as described for pixel.\n"
    )


def object_for(text: str, default: str = "phone") -> str:
    s = text.lower()
    return next((n for n, rx in _OBJECT_WORDS if re.search(rx, s)), default)


def clean_scenes(sentences: list[str], planned: list | None, topic: str = "") -> list[dict]:
    """One valid scene per sentence; gaps in the AI's answer are filled from the words of the script."""
    from .pixel import EVENTS, _EVENT_WORDS, _match
    planned = [x for x in planned or [] if isinstance(x, dict)]
    main = object_for(topic + " " + " ".join(sentences[:1]))
    out: list[dict] = []
    n = len(sentences)
    for i, s in enumerate(sentences):
        p = planned[min(len(planned) - 1, i * len(planned) // max(1, n))] if planned else {}
        a = p.get("object") if p.get("object") in ITEMS else object_for(s, main)
        b = p.get("object2") if p.get("object2") in ITEMS else next(
            (x for x in (object_for(s, main), main, "chip", "globe") if x != a), "globe")
        view = p.get("view") if p.get("view") in VIEWS else ("hero" if i == 0 else ("inside", "flow", "hero", "many", "cycle")[i % 5])
        ev = p.get("event") if p.get("event") in EVENTS else _match(_EVENT_WORDS, s, "idle")
        sc = {"view": view, "object": a, "object2": b, "event": ev,
              **{k: re.sub(r"\s+", " ", str(p.get(k) or "")).strip()[:20] for k in ("label", "label2", "time", "value")}}
        if view == "number" and not re.search(r"\d", sc["value"]):
            m = re.search(r"\d[\d.,]*\s?(?:%|percent|million|billion|times|x\b)?", s)
            sc["value"] = m.group(0).strip(" .,").replace(" percent", "%") if m else ""
            sc["view"] = "number" if m else "hero"
        if out and [out[-1][q] for q in ("view", "object", "event")] == [sc[q] for q in ("view", "object", "event")]:
            sc["view"] = {"hero": "inside", "inside": "flow", "flow": "hero"}.get(sc["view"], "hero")
        out.append(sc)
    return out


# ------------------------------------------------------------------ whole video
def _join(look, a, b, q):
    """Change of scene, q 0..1: circle wipe (vector), page slide (paper), camera flight (3d)."""
    if look == "vector":
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse(_c(CX, CY, 900 * ease(q) + 2), fill=255)
        return Image.composite(b, a, m)
    if look == "paper":
        y = int(H * (1 - ease(q)))
        if y > 0:
            a = a.copy()
            ImageDraw.Draw(a, "RGBA").rectangle((0, y - 16, W, y), fill=(20, 10, 30, 80))
            a.paste(b.crop((0, 0, W, H - y)), (0, y))
            return a
        return b
    z = 1 + 2.2 * (q / .5) ** 2 if q < .5 else 1 + 1.1 * (1 - (q - .5) / .5) ** 2
    src = a if q < .5 else b
    w, h = W / z, H / z
    return src.resize((W, H), Image.BILINEAR, box=(CX - w / 2, max(0, CY - h / 2), CX + w / 2, max(0, CY - h / 2) + h))


def frames(look: str, scenes: list[dict], starts: list[float], dur: float, seed: int = 0, font: str | None = None):
    p = Painter(look, seed, font)
    cur, shot, last, held = -1, None, None, (None, b"")
    ends = starts[1:] + [dur]
    for f in range(int(dur * FPS)):
        now = f / FPS
        i = max(j for j, s in enumerate(starts) if s <= now + 1e-6)
        if i != cur:
            if shot is not None:
                last = shot.frame(now - starts[cur], cur == 0)
            cur = i
            shot = Shot(scenes[i], ends[i] - starts[i], i, look, p)
        t = now - starts[i]
        moving = i and t < .3 and last is not None
        key = (i, int(t * 12))
        if look == "paper" and not moving and held[0] == key:  # stop motion repeats pictures: nothing to redraw
            yield held[1]
            continue
        img = shot.frame(t, i == 0)
        if moving:
            img = _join(look, last, img, t / .3)
        raw = img.tobytes()
        held = (None if moving else key, raw)
        yield raw


def render(ffmpeg: str, look: str, scenes: list[dict], starts: list[float], dur: float, out: Path, threads: int = 2,
           seed: int = 0, font: str | None = None, on_progress=None) -> Path:
    return encode(ffmpeg, frames(look, scenes, starts, dur, seed, font), W, H, "scale=1080:1920:flags=bicubic", dur, out,
                  threads, on_progress)
