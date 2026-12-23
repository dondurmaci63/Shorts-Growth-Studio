"""Object library of the vector and paper looks (part 1: technology, internet, people, money, work).

Every object is described with simple shapes; coordinates are about -100..100, y goes down.
"""

from __future__ import annotations

import math

from .pixelkit import mix

# ------------------------------------------------------------------ colours
INK = (30, 32, 56)
WHITE, CREAM = (255, 255, 255), (255, 243, 222)
RED, ORANGE, GOLD = (244, 78, 84), (255, 145, 60), (255, 200, 62)
GREEN, TEAL, SKY = (62, 198, 124), (38, 190, 190), (92, 200, 255)
BLUE, PURPLE, PINK = (62, 112, 246), (138, 92, 246), (255, 110, 160)
GREY, LGREY, DGREY = (150, 160, 186), (222, 228, 242), (74, 82, 112)
BROWN, SKIN, HAIR = (150, 96, 62), (250, 196, 156), (84, 54, 50)


# ------------------------------------------------------------------ shapes
class Shapes:
    """Collects the shapes of one object. Coordinates are about -100..100, y goes down.

    Every shape is a polygon (points, colour, z, depth); each new shape lies on top of the ones before it,
    which is what gives paper its thickness."""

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
