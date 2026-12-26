"""Biology scenes: cell, blood vessel, organs, plants, DNA, animals and the microscope."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools

BLOOD, FLESH, MEMBRANE = (214, 44, 56), (246, 150, 150), (255, 196, 170)
LEAF, BARK, SOIL = (84, 186, 90), (128, 82, 50), (102, 66, 46)


def blob(d, cx, cy, rx, ry, col, t=0.0, wob=4, n=24, width=3, edge=INK):
    """A soft, living outline."""
    pts = [(cx + math.cos(a) * (rx + math.sin(a * 3 + t * 2) * wob), cy + math.sin(a) * (ry + math.cos(a * 4 + t * 2.3) * wob))
           for a in (i / n * math.tau for i in range(n))]
    d.polygon(pts, fill=col)
    d.line(pts + pts[:2], fill=edge, width=width)


def germ(d, x, y, r, t, col, virus=False):
    if virus:
        for i in range(8):
            a = i * .785 + t
            d.line((x, y, x + math.cos(a) * r * 1.6, y + math.sin(a) * r * 1.6), fill=INK, width=2)
            ball(d, x + math.cos(a) * r * 1.6, y + math.sin(a) * r * 1.6, max(2, r // 4), col)
        ball(d, x, y, r, col)
    else:
        for i in range(3):
            d.line([(x - r * 1.6 - j * 4, y + (i - 1) * r * .5 + math.sin(t * 9 + j + i) * 3) for j in range(5)], fill=col)
        d.rounded_rectangle((x - r * 1.7, y - r, x + r * 1.7, y + r), r, fill=col, outline=INK, width=2)
        for i in range(-1, 2):
            d.rectangle((x + i * r * .8, y - 1, x + i * r * .8 + 2, y + 1), fill=mix(col, INK, .5))


class Cell(Scene):
    def draw(self, img, d, t, k):
        plant = self.dev in ("plant", "leaf")
        dx, dy = self.off(t, 4)
        cx, cy = 135 + dx, 180 + dy
        split = ease(k * 1.3) * 56 if self.ev == "grow" else 0
        for side in ((-1, 1) if split else (0,)):
            x, y = cx, cy + side * split
            r = 92 - (30 if split else 0)
            if plant:
                box(d, x - r, y - r * 1.05, x + r, y + r * 1.05, (58, 132, 66))
                d.rounded_rectangle((x - r + 8, y - r, x + r - 8, y + r), 18, fill=(150, 214, 120), outline=INK)
                blob(d, x + r * .2, y + r * .1, r * .42, r * .55, (150, 214, 240), t, 2)
            else:
                blob(d, x, y, r, r * .92, MEMBRANE, t, 4)
                blob(d, x, y, r - 9, r * .92 - 9, mix(MEMBRANE, WHITE, .35), t, 3, width=1)
            blob(d, x - r * .3, y - r * .25, r * .3, r * .3, PURPLE, t * .7, 2)
            ball(d, x - r * .3, y - r * .25, int(r * .11), mix(PURPLE, INK, .4))
            for i in range(5):
                a = i * 1.26 + t * .25 + 1
                px, py = x + math.cos(a) * r * .62, y + math.sin(a) * r * .6
                if plant or i % 2:
                    d.ellipse((px - 10, py - 6, px + 10, py + 6), fill=LEAF if plant else ORANGE, outline=INK)
                    d.line([(px - 7 + j * 3.5, py + (3 if j % 2 else -3)) for j in range(5)], fill=mix(GOLD, INK, .2))
                else:
                    ball(d, px, py, 5, PINK)
        if self.ev in ("hack", "block"):
            for i in range(4):
                q = min(1, t * .6) * .45
                a = i * 1.57 + .5
                germ(d, cx + math.cos(a) * 140 * (1 - q), cy + math.sin(a) * 150 * (1 - q), 8, t + i, GREEN, True)
        self.anchor, self.anchor2 = (int(cx - 28), int(cy - 23 - split)), (int(cx + 40), int(cy + 40 + split))


class Blood(Scene):
    """A vessel cut open lengthways: red discs flow, platelets close a wound, white cells hunt."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 96, W, 272), fill=(150, 30, 52))
        for y0, y1 in ((84, 104), (264, 284)):
            d.rectangle((0, y0, W, y1), fill=FLESH, outline=INK)
            for x in range(4, W, 26):
                d.ellipse((x, y0 + 5, x + 18, y1 - 5), fill=mix(FLESH, BLOOD, .25))
        return img

    def draw(self, img, d, t, k):
        wound = self.dev == "clot" or self.ev in ("crack", "drop")
        speed = {"slow": 30, "block": 26, "fast": 130, "off": 0, "cold": 34}.get(self.ev, 66)
        if wound:
            speed *= 1 - .6 * ease(k)
        for i in range(26):
            x = (i * 47 + t * speed * (1 + i % 3 * .15)) % (W + 40) - 20
            y = 120 + (i * 61) % 128 + math.sin(t * 3 + i) * 3
            if wound and i % 5 == 0 and x > 110 and x < 170:
                y = 120 - ((t * 60 + i * 17) % 90)  # cells leaking out of the gap
            d.ellipse((x - 12, y - 8, x + 12, y + 8), fill=BLOOD, outline=INK)
            d.ellipse((x - 5, y - 3, x + 5, y + 3), fill=mix(BLOOD, INK, .3))
        if wound:
            d.polygon([(108, 82), (172, 82), (154, 106), (140, 92), (124, 106)], fill=(96, 14, 30))
            r = random.Random(9)
            for i in range(int(44 * ease(k * 1.25))):
                x, y = 140 + r.randint(-34, 34), 96 + r.randint(-9, 12)
                sx, sy = x + r.randint(-80, 80), 240
                q = ease(min(1, max(0, k * 1.25 * 44 - i) / 6))
                ball(d, sx + (x - sx) * q, sy + (y - sy) * q, 4, (255, 222, 150))
            self.anchor, self.anchor2 = (140, 96), (60, 200)
        else:
            self.anchor, self.anchor2 = (150, 180), (60, 130)
        if self.dev == "white" or self.ev in ("hack", "block"):
            x = 40 + 120 * ease(k)
            y = 190 + math.sin(t * 2) * 18
            gone = k > .7
            if not gone:
                germ(d, 206, 190, 9, t, GREEN)
            blob(d, x, y, 34 + (4 if gone else 0), 30, (236, 240, 255), t * 2, 6)
            ball(d, x - 6, y - 4, 10, (170, 150, 220))
            if gone:
                germ(d, x + 14, y + 8, 4, t, GREEN)
            self.anchor = (int(x), int(y))


def heart_shape(cx, cy, s):
    pts = []
    for i in range(30):
        a = i / 30 * math.tau
        pts.append((cx + 16 * math.sin(a) ** 3 * s, cy - (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a)
                                                       - math.cos(4 * a)) * s))
    return pts


class Organ(Scene):
    """One organ, large and working: heart, lung, brain, stomach, eye, bone or skin."""

    def draw(self, img, d, t, k):
        dx, dy = self.off(t, 3)
        cx, cy = 135 + dx, 180 + dy
        rate = {"slow": 2.5, "fast": 11, "off": 0, "cold": 3}.get(self.ev, 6)
        beat = max(0, math.sin(t * rate)) ** 3
        self.anchor, self.anchor2 = (cx + 34, cy - 30), (cx - 40, cy + 40)
        getattr(self, "o_" + (self.dev if self.dev in ORGANS else "heart"))(img, d, t, k, cx, cy, beat)

    def o_heart(self, img, d, t, k, cx, cy, beat):
        for x0, col in ((-30, (90, 110, 220)), (8, BLOOD), (40, (90, 110, 220))):
            d.line((cx + x0, cy - 30, cx + x0 * 1.3, cy - 110), fill=INK, width=20)
            d.line((cx + x0, cy - 30, cx + x0 * 1.3, cy - 110), fill=col, width=14)
        s = 5.2 + beat * .55
        d.polygon(heart_shape(cx, cy, s), fill=BLOOD, outline=INK, width=3)
        d.polygon(heart_shape(cx - 22, cy - 22, s * .3), fill=mix(BLOOD, WHITE, .35))
        d.line((cx, cy - 16, cx - 6, cy + 20, cx + 10, cy + 60), fill=mix(BLOOD, INK, .35), width=4)
        for i in range(3):
            q = (t * .9 + i / 3) % 1
            d.arc((cx - 100 - q * 30, cy - 100 - q * 30, cx + 100 + q * 30, cy + 100 + q * 30), -30, 30,
                  fill=self.pal.a, width=3)

    def o_lung(self, img, d, t, k, cx, cy, beat):
        air = math.sin(t * 2.2) * .5 + .5
        d.line((cx, cy - 104, cx, cy - 30), fill=INK, width=18)
        d.line((cx, cy - 104, cx, cy - 30), fill=(196, 214, 232), width=12)
        for s in (-1, 1):
            blob(d, cx + s * (52 + air * 4), cy + 14, 40 + air * 10, 72 + air * 8, FLESH, 0, 0)
            d.line((cx, cy - 34, cx + s * 36, cy - 2, cx + s * 54, cy + 36), fill=(196, 214, 232), width=5)
            d.line((cx + s * 36, cy - 2, cx + s * 64, cy - 14), fill=(196, 214, 232), width=3)
        for i in range(9):
            q = (t * .5 + i / 9) % 1
            ball(d, cx + math.sin(i * 3 + q * 5) * 8, cy - 140 + q * 100, 3, CYAN)

    def o_brain(self, img, d, t, k, cx, cy, beat):
        for x, y, rx, ry in ((-40, -10, 44, 42), (10, -34, 52, 40), (46, 0, 42, 40), (-6, 14, 56, 36), (26, 42, 24, 18)):
            blob(d, cx + x, cy + y, rx, ry, (240, 156, 176), 0, 5)
        d.line((cx + 20, cy + 52, cx + 34, cy + 96), fill=(214, 124, 148), width=18)
        r = random.Random(3)
        for i in range(9):
            x, y = cx + r.randint(-60, 58), cy + r.randint(-50, 30)
            d.arc((x - 12, y - 10, x + 12, y + 10), r.randint(0, 180), r.randint(200, 360), fill=(170, 80, 112), width=3)
            if int(t * 6 + i * 2) % 9 < 2:
                bolt(d, x, y, x + r.randint(-26, 26), y + r.randint(-26, 26), random.Random(i + int(t * 6)), self.pal.a)

    def o_stomach(self, img, d, t, k, cx, cy, beat):
        d.line((cx - 14, cy - 110, cx - 6, cy - 40), fill=INK, width=24)
        d.line((cx - 14, cy - 110, cx - 6, cy - 40), fill=FLESH, width=18)
        blob(d, cx + 10, cy + 6, 78, 58, FLESH, t, 4)
        d.chord((cx - 56, cy - 36, cx + 76, cy + 54), 10, 170, fill=(190, 214, 70), outline=INK)
        for i in range(12):
            q = (t * .7 + i / 12) % 1
            ball(d, cx - 36 + i * 8, cy + 46 - q * 36, 2 + i % 3, (226, 244, 120))
        d.line((cx + 70, cy + 40, cx + 96, cy + 92), fill=FLESH, width=20)

    def o_eye(self, img, d, t, k, cx, cy, beat):
        d.polygon([(cx - 108, cy), (cx - 50, cy - 56), (cx + 50, cy - 56), (cx + 108, cy), (cx + 50, cy + 56),
                   (cx - 50, cy + 56)], fill=WHITE, outline=INK, width=4)
        x = cx + math.sin(t * 1.3) * 20
        r = 12 + (beat * 6 if self.ev != "off" else 0)
        d.ellipse((x - 40, cy - 40, x + 40, cy + 40), fill=(52, 130, 200), outline=INK, width=3)
        for i in range(14):
            a = i * .45
            d.line((x, cy, x + math.cos(a) * 36, cy + math.sin(a) * 36), fill=(104, 188, 236), width=2)
        d.ellipse((x - r, cy - r, x + r, cy + r), fill=INK)
        d.rectangle((x - 20, cy - 22, x - 12, cy - 14), fill=WHITE)
        if int(t * 10) % 34 > 31:
            d.rectangle((cx - 108, cy - 58, cx + 108, cy + 58), fill=(226, 160, 130), outline=INK)

    def o_bone(self, img, d, t, k, cx, cy, beat):
        col = (238, 232, 208)
        self.anchor, self.anchor2 = (cx + 34, cy - 10), (cx - 40, cy + 10)
        for s in (-1, 1):
            for o in (-1, 1):
                ball(d, cx + s * 80, cy + o * 18, 24, col)
        d.rectangle((cx - 80, cy - 20, cx + 80, cy + 20), fill=col)
        d.line((cx - 62, cy - 20, cx + 62, cy - 20), fill=INK, width=3)
        d.line((cx - 62, cy + 20, cx + 62, cy + 20), fill=INK, width=3)
        for x in range(-54, 56, 18):
            d.rectangle((cx + x, cy - 6 + x % 3 * 4, cx + x + 5, cy - 1 + x % 3 * 4), fill=mix(col, BARK, .4))
        if self.ev in ("crack", "drop"):
            heal = ease(k * 1.6 - .6)
            d.line((cx - 6, cy - 22, cx + 6, cy - 6, cx - 4, cy + 6, cx + 8, cy + 22), fill=mix(BLOOD, col, heal), width=4)

    def o_skin(self, img, d, t, k, cx, cy, beat):
        for y0, col in ((130, (250, 198, 160)), (162, (232, 140, 130)), (218, (250, 212, 120))):
            d.rectangle((0, y0, W, y0 + 60 if y0 < 218 else H), fill=col)
            d.line((0, y0, W, y0), fill=INK, width=3)
        for x in range(16, W, 34):
            d.line((x, 214, x + 3, 112), fill=BARK, width=2)
            ball(d, x, 216, 5, BARK)
        for x in range(8, W, 30):
            ball(d, x + 8, 250 + x % 3 * 12, 11, (252, 226, 150))
        gap = 30 * (1 - ease(k * 1.2))
        if gap > 1:
            d.polygon([(135 - gap, 128), (135 + gap, 128), (135, 128 + gap * 2.4)], fill=BLOOD, outline=INK, width=3)
        else:
            d.line((135, 130, 135, 158), fill=(196, 110, 100), width=3)
        self.anchor, self.anchor2 = (135, 140), (90, 190)


ORGANS = ("heart", "lung", "brain", "stomach", "eye", "bone", "skin")


class Plant(Scene):
    """A tree with its roots, a single leaf in the sun, or a flower."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        if self.dev != "leaf":
            d.rectangle((0, 262, W, H), fill=SOIL)
            d.rectangle((0, 262, W, 268), fill=LEAF)
            speckle(img, 0, 270, W, H, [mix(SOIL, INK, .25), mix(SOIL, WHITE, .12)], 700, self.rng)
        return img

    def draw(self, img, d, t, k):
        sun = 6 + int(math.sin(t * 3) * 2)
        for i in range(10):
            a = i * .628 + t * .4
            d.line((44 + math.cos(a) * 26, 66 + math.sin(a) * 26, 44 + math.cos(a) * (30 + sun),
                    66 + math.sin(a) * (30 + sun)), fill=GOLD, width=3)
        ball(d, 44, 66, 21, GOLD)
        sway = math.sin(t * 1.7) * (8 if self.look["mv"] == "sway" else 3)
        if self.dev == "leaf":
            self.leaf(d, t, k, sway)
        elif self.dev == "flower":
            self.flower(d, t, k, sway)
        else:
            self.tree(d, t, k, sway)

    def tree(self, d, t, k, sway):
        for x, y in ((-70, 340), (-30, 382), (26, 376), (74, 336)):
            d.line((140, 262, 140 + x * .4, 300, 140 + x, y), fill=BARK, width=6)
        d.polygon([(124, 266), (132, 130), (150, 130), (158, 266)], fill=BARK, outline=INK, width=3)
        for x, y, r in ((-44, 8, 38), (46, 4, 40), (0, -32, 46), (-10, 22, 34), (20, 20, 32)):
            blob(d, 141 + x + sway, 130 + y, r, r * .85, LEAF, x, 4)
        for i in range(14):  # water climbing from the roots to the crown
            q = (t * .35 + i / 14) % 1
            x = 140 + ((-1) ** i) * 7 + (((i % 4) - 1.5) * 40 * (1 - q * 5) if q < .2 else 0)
            y = 370 - q * 260
            d.polygon([(x, y - 7), (x - 4, y), (x + 4, y)], fill=CYAN)
            ball(d, x, y + 1, 4, CYAN)
        self.anchor, self.anchor2 = (141, 200), (100, 320)

    def leaf(self, d, t, k, sway):
        pts = [(135 + sway, 62), (190, 100), (214, 170), (180, 240), (135, 270), (90, 240), (56, 170), (80, 100)]
        d.polygon(pts, fill=LEAF, outline=INK, width=4)
        d.line((135 + sway, 70, 135, 310), fill=mix(LEAF, INK, .35), width=6)
        for y in (112, 148, 184, 220):
            for s in (-1, 1):
                d.line((135, y + 22, 135 + s * 56, y - 8), fill=mix(LEAF, WHITE, .3), width=3)
        for i in range(8):
            q = (t * .6 + i / 8) % 1
            ball(d, 135 + (i % 2 * 2 - 1) * (10 + q * 90), 160 + (i % 4) * 24 - q * 40, 5,
                 (255, 255, 255) if i % 2 else CYAN)
            ball(d, 50 + q * 60, 80 + q * 80 + i * 4, 3, GOLD)
        self.anchor, self.anchor2 = (170, 140), (135, 240)

    def flower(self, d, t, k, sway):
        d.line((135, 262, 135 + sway * .5, 190, 135 + sway, 140), fill=mix(LEAF, INK, .2), width=8)
        for s in (-1, 1):
            d.ellipse((135 + s * 8 - (44 if s < 0 else 0), 196 + s * 12, 135 + s * 8 + (44 if s > 0 else 0),
                       218 + s * 12), fill=LEAF, outline=INK)
        open_ = 18 + 34 * ease(k * 1.4)
        for i in range(8):
            a = i * .785 + t * .15
            ball(d, 135 + sway + math.cos(a) * open_, 140 + math.sin(a) * open_, 20, self.pal.a if i % 2 else PINK)
        ball(d, 135 + sway, 140, 22, GOLD)
        x, y = 70 + (t * 26) % 150, 110 + math.sin(t * 5) * 14
        d.ellipse((x - 8, y - 5, x + 8, y + 5), fill=GOLD, outline=INK)
        d.line((x - 2, y - 5, x - 2, y + 5), fill=INK, width=3)
        d.ellipse((x - 4, y - 13, x + 6, y - 4), fill=WHITE, outline=INK)
        self.anchor, self.anchor2 = (135, 140), (135, 220)


class Dna(Scene):
    """The double helix, turning."""

    def draw(self, img, d, t, k):
        cols = (RED, GOLD, GREEN, BLUE)
        dx, _ = self.off(t, 4)
        lean = 1 if self.seed % 2 else 0
        parts = []
        for i in range(17):
            y = 48 + i * 17
            a = i * .48 + t * (0 if self.ev == "off" else 1.8)
            x = 135 + dx + lean * (y - 180) * .18
            gap = 16 if self.ev == "crack" and 7 <= i <= 9 and k > .3 else 0
            x1, x2 = x + math.cos(a) * 62 - gap, x - math.cos(a) * 62 + gap
            c1, c2 = cols[(i * 7) % 4], cols[((i * 7) % 4) ^ 1]
            mid = (x1 + x2) / 2
            if not gap:
                d.line((x1, y, mid, y), fill=c1, width=5)
                d.line((mid, y, x2, y), fill=c2, width=5)
            parts += [(math.sin(a), x1, y, self.pal.b), (-math.sin(a), x2, y, self.pal.c)]
        for depth, x, y, col in sorted(parts):
            ball(d, x, y, int(8 + depth * 2.5), mix(col, INK, max(0, -depth) * .35))
        if self.ev == "scan":
            y = 60 + (math.sin(t * 2) * .5 + .5) * 250
            d.rectangle((50, y - 9, 220, y + 9), outline=WHITE, width=3)
        self.anchor, self.anchor2 = (185, 150), (85, 230)


class Animal(Scene):
    """An animal seen from the side, in the place where it lives."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        if self.dev in ("fish", "whale"):
            dither(img, 0, 70, W, H, (40, 150, 200), (8, 34, 80), bands=10)
            for x in range(0, W, 6):
                d.rectangle((x, 69 + (x // 6) % 2 * 2, x + 5, 72), fill=WHITE)
            for x in (26, 52, 218, 244):
                d.line([(x + math.sin(j) * 7, 480 - j * 26) for j in range(7)], fill=(40, 150, 90), width=8)
        elif self.dev not in ("bird", "insect"):
            d.rectangle((0, 250, W, H), fill=self.pal.ground)
            for x in range(2, W, 9):
                d.line((x, 252, x + 3, 240 + x % 7), fill=LEAF, width=2)
        return img

    def draw(self, img, d, t, k):
        kind = self.dev if self.dev in ("fish", "whale", "bird", "insect") else "cat"
        dx, dy = self.off(t, 5)
        cx, cy = 135 + dx, 180 + dy
        flap = math.sin(t * (4 if self.ev == "slow" else 10))
        if kind in ("fish", "whale"):
            col = ORANGE if kind == "fish" else (76, 112, 176)
            tail = math.sin(t * 6) * 16
            d.polygon([(cx + 56, cy), (cx + 100, cy - 36 + tail), (cx + 88, cy + tail), (cx + 100, cy + 36 + tail)],
                      fill=col, outline=INK, width=3)
            d.ellipse((cx - 82, cy - 46, cx + 66, cy + 46), fill=col, outline=INK, width=3)
            d.chord((cx - 74, cy - 38, cx + 58, cy + 42), 20, 160, fill=mix(col, WHITE, .55))
            d.polygon([(cx - 6, cy + 18), (cx + 30, cy + 66 + flap * 6), (cx + 26, cy + 22)], fill=col, outline=INK)
            ball(d, cx - 50, cy - 10, 8, WHITE)
            d.rectangle((cx - 54, cy - 13, cx - 49, cy - 8), fill=INK)
            for i in range(6):
                q = (t * .5 + i / 6) % 1
                d.ellipse((cx - 92 - i * 3, cy - q * 90 - 4, cx - 84 - i * 3, cy - q * 90 + 4), outline=WHITE)
        elif kind == "bird":
            col = (70, 130, 220)
            d.ellipse((cx - 56, cy - 26, cx + 46, cy + 36), fill=col, outline=INK, width=3)
            ball(d, cx - 52, cy - 24, 27, col)
            d.polygon([(cx - 76, cy - 30), (cx - 102, cy - 20), (cx - 74, cy - 14)], fill=GOLD, outline=INK)
            d.rectangle((cx - 64, cy - 34, cx - 58, cy - 28), fill=INK)
            d.polygon([(cx + 38, cy), (cx + 90, cy - 18), (cx + 84, cy + 20)], fill=mix(col, INK, .2), outline=INK)
            d.polygon([(cx - 30, cy - 4), (cx + 6, cy - 4 - flap * 92), (cx + 34, cy + 2)], fill=mix(col, WHITE, .3),
                      outline=INK, width=3)
            for i in range(5):
                x = (i * 71 - t * 130) % (W + 60) - 30
                d.line((x, 60 + i * 60 % 230, x + 30, 60 + i * 60 % 230), fill=self.pal.ink, width=2)
        elif kind == "insect":
            for s in (-1, 1):
                for i in range(3):
                    x = cx - 16 + i * 22
                    d.line((x, cy + 10, x + s * 6, cy + 46, x + s * 18, cy + 66), fill=INK, width=4)
                d.ellipse((cx - 10, cy - 76 + flap * 10, cx + 66 + s * 8, cy - 12), outline=WHITE, width=3)
            d.ellipse((cx - 8, cy - 30, cx + 86, cy + 34), fill=GOLD, outline=INK, width=3)
            for x in (20, 44, 66):
                d.line((cx + x, cy - 27, cx + x, cy + 31), fill=INK, width=9)
            ball(d, cx - 30, cy, 30, (60, 50, 60))
            ball(d, cx - 46, cy - 8, 9, RED)
            d.line((cx - 40, cy - 26, cx - 66, cy - 56), fill=INK, width=3)
        else:
            col = (232, 150, 70)
            d.line((cx + 48, cy + 20, cx + 86, cy - 6, cx + 84 + flap * 8, cy - 56), fill=col, width=14)
            d.ellipse((cx - 50, cy - 8, cx + 64, cy + 62), fill=col, outline=INK, width=3)
            for x in (-34, -12, 24, 46):
                d.rectangle((cx + x, cy + 44, cx + x + 14, cy + 70), fill=col, outline=INK)
            d.polygon([(cx - 78, cy - 34), (cx - 74, cy - 80), (cx - 46, cy - 52)], fill=col, outline=INK, width=3)
            d.polygon([(cx - 22, cy - 34), (cx - 24, cy - 80), (cx - 52, cy - 52)], fill=col, outline=INK, width=3)
            ball(d, cx - 49, cy - 24, 36, col)
            for x in (-62, -36):
                d.ellipse((cx + x - 7, cy - 36, cx + x + 7, cy - 22), fill=GREEN, outline=INK)
                d.rectangle((cx + x - 1, cy - 34, cx + x + 1, cy - 24), fill=INK)
            d.polygon([(cx - 54, cy - 14), (cx - 44, cy - 14), (cx - 49, cy - 8)], fill=PINK)
            for s in (-1, 1):
                d.line((cx - 49 + s * 12, cy - 8, cx - 49 + s * 40, cy - 14), fill=WHITE)
        self.anchor, self.anchor2 = (cx - 40, cy - 28), (cx + 44, cy + 24)


class Microbe(Scene):
    """Through the microscope: bacteria or viruses swimming in a round field of view."""

    def prepare(self):
        img = Image.new("RGB", (W, H), (8, 8, 14))
        d = ImageDraw.Draw(img)
        field = mix(self.pal.soft, WHITE, .5)
        d.ellipse((10, 55, 260, 305), fill=field, outline=mix(field, INK, .5), width=6)
        r = self.rng
        for _ in range(60):
            a, q = r.random() * math.tau, r.random() ** .5 * 112
            x, y = 135 + math.cos(a) * q, 180 + math.sin(a) * q
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=mix(field, self.pal.ground, .3))
        for x in range(80, 192, 16):
            d.line((x, 315, x, 321), fill=WHITE)
        d.line((80, 318, 191, 318), fill=WHITE)
        return img

    def draw(self, img, d, t, k):
        virus = self.dev == "virus"
        n = 3 + int(9 * ease(k)) if self.ev == "grow" else 6
        r = random.Random(self.seed)
        first = None
        for i in range(n):
            a, q = r.random() * math.tau, 20 + r.random() * 66
            x = 135 + math.cos(a + t * .3 * (1 if i % 2 else -1)) * q
            y = 180 + math.sin(a + t * .3 * (1 if i % 2 else -1)) * q
            first = first or (int(x), int(y))
            if self.ev == "block" and k > .5 and i % 2:
                d.line((x - 9, y - 9, x + 9, y + 9), fill=RED, width=4)
                d.line((x + 9, y - 9, x - 9, y + 9), fill=RED, width=4)
            else:
                germ(d, x, y, 11 if virus else 9, t + i, (self.pal.ground, (200, 70, 120), (60, 140, 90))[i % 3], virus)
        self.anchor, self.anchor2 = first, None
