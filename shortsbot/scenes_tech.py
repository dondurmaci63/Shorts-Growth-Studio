"""Technology scenes: inside the device (board, battery, screen, memory, signal, cable, lens, motor,
network, lock)."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools
from .scenes_device import device, place

def cavity(img, top=74):
    dither(img, 0, 0, W, H, (10, 12, 28), (26, 28, 62), bands=8)
    return ImageDraw.Draw(img)


class Board(Scene):
    """Circuit board: chips, copper paths, electrons; water / heat / shorts happen on top."""

    def prepare(self):
        img, r = Image.new("RGB", (W, H), PCB), self.rng
        d = ImageDraw.Draw(img)
        speckle(img, 0, 0, W, H, [PCB2, (14, 62, 56)], 1300, r)
        self.paths = []
        for i in range(26):
            x, y = r.randint(0, W // 8) * 8, r.randint(4, H // 8 - 4) * 8
            pts, horiz = [(x, y)], r.random() < .5
            for _ in range(r.randint(3, 6)):
                step = r.choice((-1, 1)) * r.randint(3, 9) * 8
                x, y = (x + step, y) if horiz else (x, y + step)
                x, y = max(-8, min(W + 8, x)), max(-8, min(H + 8, y))
                pts.append((x, y))
                horiz = not horiz
            c = r.choice(((70, 170, 120), (96, 200, 140), (196, 150, 70)))
            d.line(pts, fill=mix(c, INK, .55), width=4)
            d.line(pts, fill=c, width=2)
            for p in (pts[0], pts[-1]):
                d.ellipse((p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4), fill=GOLD)
                d.ellipse((p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1), fill=INK)
            self.paths.append(pts)
        for _ in range(12):
            x, y = r.randint(6, 250), r.choice((r.randint(60, 128), r.randint(300, 450)))
            if r.random() < .5:
                box(d, x, y, x + 14, y + 7, (52, 44, 40))
                d.rectangle((x, y, x + 2, y + 7), fill=STEEL)
                d.rectangle((x + 12, y, x + 14, y + 7), fill=STEEL)
            else:
                ball(d, x + 6, y + 6, 8, (60, 90, 180))
                d.line((x + 2, y + 6, x + 10, y + 6), fill=WHITE)
        self.chip(d, 135, 212, 62, "CPU" if self.dev not in ("card", "server") else "DATA")
        self.chip(d, 48, 318, 25, "")
        self.chip(d, 222, 110, 25, "")
        self.anchor, self.anchor2 = (170, 176), (58, 312)
        return img

    @staticmethod
    def chip(d, x, y, r, name):
        for i in range(-r + 6, r - 3, 10):
            for a in ((x + i, y - r - 8, x + i + 4, y + r + 8), (x - r - 8, y + i, x + r + 8, y + i + 4)):
                d.rectangle(a, fill=STEEL, outline=mix(STEEL, INK, .5))
        box(d, x - r, y - r, x + r, y + r, (36, 40, 60))
        box(d, x - r + 7, y - r + 7, x + r - 7, y + r - 7, (52, 58, 84))
        d.ellipse((x - r + 11, y - r + 11, x - r + 15, y - r + 15), fill=GREY)
        if name:
            text(d, x - text_w(name, 3) / 2, y - 10, name, STEEL, 3)

    def draw(self, img, d, t, k):
        ev = self.ev
        speed = {"slow": 26, "fast": 170, "off": 0, "cold": 40}.get(ev, 84)
        col = {"heat": ORANGE, "hack": RED, "water": CYAN, "block": RED, "charge": GREEN}.get(ev, GOLD)
        if speed:
            for i, pts in enumerate(self.paths):
                lens = [abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:])]
                total = sum(lens) or 1
                for q in range(2):
                    s = (t * speed + i * 41 + q * total / 2) % total
                    for (a, b), l in zip(zip(pts, pts[1:]), lens):
                        if s <= l and l:
                            x, y = a[0] + (b[0] - a[0]) * s / l, a[1] + (b[1] - a[1]) * s / l
                            d.rectangle((x - 2, y - 2, x + 2, y + 2), fill=mix(col, WHITE, .2))
                            d.point((x, y), fill=WHITE)
                            break
                        s -= l
        if ev in ("heat", "slow", "grow"):
            g = ease(k * 1.4) * (.75 + .25 * math.sin(t * 7))
            for r, a in ((56, .35), (44, .55), (30, .8)):
                c = mix((52, 58, 84), RED if r > 40 else ORANGE, a * g + .05)
                d.rectangle((135 - r + 1, 212 - r + 1, 135 + r - 1, 212 + r - 1), fill=c)
            text(d, 135 - text_w("HOT", 3) / 2, 202, "HOT", mix(STEEL, GOLD, g), 3)
            for i in range(4):
                smoke(d, 96 + i * 26, 156, t, n=4, seed=i, speed=18)
            if ev == "heat" and k > .5:
                for i in range(4):
                    flame(d, 100 + i * 24, 152, 11 + i * 5 % 7, t, i)
        elif ev == "water":
            drops(img, d, t, k, self.rng, level=int(430 - 300 * ease(k * 1.15)))
            if k > .28:
                for i in range(2):
                    x = self.rng.randint(80, 190)
                    bolt(d, x, 150 + self.rng.randint(0, 20), x + self.rng.randint(-30, 30), 268, self.rng, GOLD if i else CYAN)
            if k > .55:
                q = (k - .55) / .45
                for i in range(int(60 * q)):
                    a = random.Random(i)
                    x, y = 135 + a.choice((-1, 1)) * a.randint(54, 74), 212 + a.randint(-66, 66)
                    d.rectangle((x, y, x + 3, y + 2), fill=a.choice(((78, 200, 150), (190, 110, 50), (50, 150, 120))))
        elif ev in ("hack", "block"):
            for i in range(7):
                q = (t * .5 + i / 7) % 1
                a = i * .9
                bug(d, 135 + math.cos(a) * 130 * (1 - q * .62), 212 + math.sin(a) * 180 * (1 - q * .66), t + i)
            if int(t * 4) % 2:
                d.rectangle((135 - 62, 212 - 62, 135 + 62, 212 + 62), outline=RED, width=3)
        elif ev == "cold":
            frost(d, t, k)
        elif ev == "crack":
            crack_line(d, 20, 120, 250, 330, k, self.seed)
        elif ev == "scan":
            y = 90 + (math.sin(t * 2) * .5 + .5) * 250
            d.rectangle((0, y, W, y + 2), fill=GREEN)
        elif ev in ("fast", "charge") and int(t * 6) % 3 == 0:
            d.rectangle((135 - 62, 212 - 62, 135 + 62, 212 + 62), outline=mix(col, WHITE, .4), width=2)


def drops(img, d, t, k, rng, level):
    """Water that rises to `level`, with drips from above."""
    level = max(90, min(H - 4, level))
    area = img.crop((0, level, W, H))
    img.paste(Image.blend(area, Image.new("RGB", area.size, (30, 140, 230)), .5), (0, level))
    for x in range(0, W, 3):
        y = level + math.sin(x * .1 + t * 5) * 3
        d.rectangle((x, y - 1, x + 2, y + 1), fill=WHITE)
        d.rectangle((x, y + 2, x + 2, y + 3), fill=CYAN)
    for i in range(12):
        q = (t * 1.2 + i * .083 * 5) % 1
        x, y = (i * 67 + 20) % W, q * q * level
        d.polygon([(x, y - 9), (x - 4, y), (x + 4, y)], fill=(120, 214, 255))
        ball(d, x, y + 1, 4, (120, 214, 255))
    for i in range(14):
        q = (t * .5 + i / 14) % 1
        ball(d, (i * 53 + 11) % W + math.sin(q * 8 + i) * 4, H - q * (H - level), 1 + i % 4, (196, 238, 255))


def frost(d, t, k):
    r = random.Random(5)
    for i in range(int(130 * ease(k * 1.4))):
        x, y = r.choice((r.randint(0, 60), r.randint(210, W), r.randint(0, W))), r.randint(60, 440)
        s = r.randint(2, 6)
        for a, b in ((s, 0), (0, s), (s * .7, s * .7), (s * .7, -s * .7)):
            d.line((x - a, y - b, x + a, y + b), fill=mix(CYAN, WHITE, .6))


def crack_line(d, x0, y0, x1, y1, k, seed):
    r = random.Random(seed)
    pts = [(x0, y0)]
    for i in range(1, 13):
        q = i / 12
        pts.append((x0 + (x1 - x0) * q + r.randint(-9, 9), y0 + (y1 - y0) * q + r.randint(-12, 12)))
    n = max(2, int(len(pts) * ease(k * 1.8)))
    d.line(pts[:n], fill=INK, width=6)
    d.line(pts[:n], fill=WHITE, width=2)
    for i, p in enumerate(pts[1:n:2]):
        q = (p[0] + r.randint(-34, 34), p[1] + r.randint(14, 40))
        d.line((p, q), fill=INK, width=4)
        d.line((p, q), fill=WHITE, width=1)


def bug(d, x, y, t, col=RED):
    s = math.sin(t * 16) * 2
    for i in (-1, 0, 1):
        d.line((x - 10, y + i * 5 + s, x + 10, y + i * 5 - s), fill=INK, width=2)
    d.ellipse((x - 6, y - 8, x + 6, y + 9), fill=col, outline=INK)
    d.line((x, y - 7, x, y + 8), fill=INK)
    d.rectangle((x - 3, y - 11, x + 3, y - 7), fill=INK)


class BatteryIn(Scene):
    """Cross-section of a battery: metal, cathode, separator, anode, and lithium ions moving through."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        d = cavity(img)
        r = self.rng
        d.rectangle((0, 104, W, 116), fill=STEEL)
        d.rectangle((0, 104, W, 106), fill=WHITE)
        d.rectangle((0, 114, W, 116), fill=DGREY)
        d.rectangle((0, 117, W, 200), fill=(74, 40, 96))
        for y in range(126, 200, 15):
            for x in range(-4 + (y // 15 % 2) * 9, W, 18):
                ball(d, x + 6, y, 8, r.choice(((160, 84, 196), (142, 72, 180), (178, 98, 206))))
        d.rectangle((0, 201, W, 262), fill=(24, 46, 78))
        for x in range(0, W, 22):
            box(d, x, 226, x + 13, 238, (226, 226, 236))
        d.rectangle((0, 263, W, 348), fill=(34, 36, 50))
        for y in range(270, 346, 13):
            d.rectangle((0, y, W, y + 5), fill=(92, 98, 122))
            d.line((0, y, W, y), fill=(140, 148, 176))
            for x in range((y * 7) % 11, W, 11):
                d.rectangle((x, y + 2, x + 3, y + 3), fill=(52, 56, 76))
        d.rectangle((0, 349, W, 361), fill=(214, 130, 66))
        d.rectangle((0, 349, W, 351), fill=(255, 190, 120))
        for y in range(362, H):
            d.line((0, y, W, y), fill=mix((60, 34, 30), INK, (y - 362) / 110))
        self.anchor, self.anchor2 = (200, 160), (70, 300)
        return img

    def draw(self, img, d, t, k):
        ev = self.ev
        up = ev == "charge"
        n, v = {"slow": (8, .16), "off": (4, .05), "fast": (34, .8), "heat": (30, .7), "cold": (8, .1)}.get(ev, (20, .34))
        for i in range(n):
            q = (t * v * (1 + i % 3 * .18) + i / n) % 1
            q = 1 - q if not up else q
            gap = (i * 7) % 12
            x = gap * 22 + 17 + math.sin(q * 12 + i) * 3
            y = 134 + q * 200
            ball(d, x, y, 7, {"heat": ORANGE, "cold": (150, 200, 255)}.get(ev, GOLD if not up else GREEN))
            d.line((x - 2, y, x + 2, y), fill=INK)
            d.line((x, y - 2, x, y + 2), fill=INK)
        if ev in ("grow", "heat"):
            q = ease(k * 1.2)
            strip = img.crop((0, 100, W, 262))
            h = int(162 + 46 * q)
            img.paste(strip.resize((W, h), Image.NEAREST), (0, 262 - h))
            for i in range(int(18 * q) + 2):
                a = random.Random(i * 3 + 1)
                ball(d, a.randint(10, W - 10), 240 - a.randint(0, 100) + math.sin(t * 3 + i) * 4, int(3 + 9 * q * a.random()), (178, 214, 160))
            if ev == "heat":
                for i in range(7):
                    flame(d, 20 + i * 40, 262 - h + 8, 10 + 14 * q, t, i)
        elif ev == "water":
            drops(img, d, t, k, self.rng, int(440 - 260 * ease(k)))
            for _ in range(2):
                x = self.rng.randint(30, 240)
                bolt(d, x, 200, x + self.rng.randint(-20, 20), 264, self.rng, CYAN)
        elif ev in ("drop", "crack"):
            crack_line(d, 90, 100, 170, 350, k, self.seed)
            if k > .4:
                bolt(d, 128, 196, 134, 268, self.rng, GOLD, 2)
                flame(d, 132, 214, 10 + 18 * k, t)
        elif ev == "cold":
            frost(d, t, k)
        elif ev == "fast":
            for _ in range(2):
                x = self.rng.randint(20, 250)
                bolt(d, x, 118, x + 8, 200, self.rng, GOLD)


class ScreenIn(Scene):
    """Exploded screen: glass, touch grid, coloured pixels, light."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        cavity(img)
        self.anchor, self.anchor2 = (206, 168), (204, 262)
        return img

    def layer(self, img, y, kind, t):
        d = ImageDraw.Draw(img)
        x0, x1, sk, dep = 22, 214, 34, 40
        p = lambda u, v: (x0 + u * (x1 - x0) + v * sk, y + dep - v * dep)  # noqa: E731
        quad = [p(0, 0), p(1, 0), p(1, 1), p(0, 1)]
        side = {"glass": (120, 190, 230), "grid": (90, 100, 40), "pixels": (30, 30, 44), "light": (200, 170, 80)}[kind]
        d.polygon([quad[0], quad[1], (quad[1][0], quad[1][1] + 7), (quad[0][0], quad[0][1] + 7)], fill=mix(side, INK, .4), outline=INK)
        d.polygon([quad[1], quad[2], (quad[2][0], quad[2][1] + 7), (quad[1][0], quad[1][1] + 7)], fill=mix(side, INK, .55), outline=INK)
        d.polygon(quad, fill=side, outline=INK)
        if kind == "glass":
            for u in (.1, .16, .62):
                d.line((p(u, .05), p(u + .1, .95)), fill=WHITE, width=2)
        elif kind == "grid":
            for i in range(1, 12):
                d.line((p(i / 12, 0), p(i / 12, 1)), fill=GOLD)
            for i in range(1, 5):
                d.line((p(0, i / 5), p(1, i / 5)), fill=CYAN)
        elif kind == "pixels":
            for i in range(24):
                for j in range(5):
                    c = (RED, GREEN, BLUE)[i % 3]
                    on = self.ev != "off" and (i // 3 * 5 + j * 3 + int(t * 5)) % 7 != 0
                    a, b = p((i + .2) / 24, (j + .15) / 5), p((i + .85) / 24, (j + .8) / 5)
                    d.rectangle((a[0], b[1], max(a[0], b[0] - 1), a[1]), fill=c if on else mix(c, INK, .75))
        else:
            for i in range(9):
                a = p((i + .5) / 9, .5)
                ball(d, a[0], a[1], 5, CREAM if self.ev != "off" else DGREY)
        return p

    def draw(self, img, d, t, k):
        gap = 74 * ease(min(1, t / .8)) + 8
        base = 208 - gap * 1.5
        if self.ev == "tap":
            base += 12
        ps = {}
        for i in (3, 2, 1, 0):
            y = base + i * gap + math.sin(t * 2 + i) * 2
            if i < 3 and self.ev != "off":
                for q in range(7):
                    x = 50 + q * 27
                    z = (t * 1.4 + q * .13) % 1
                    if i == 2:
                        d.rectangle((x, y + gap - z * gap + 20, x + 1, y + gap - z * gap + 27), fill=CREAM)
            ps[i] = (self.layer(img, y, ("glass", "grid", "pixels", "light")[i], t), y)
        self.anchor, self.anchor2 = (212, int(ps[0][1]) + 14), (212, int(ps[1][1]) + 16)
        p, y = ps[0]
        cx, cy = p(.5, .5)
        if self.ev in ("tap", "signal", "flow"):
            gx, gy = ps[1][0](.5, .5)
            for r in range(3):
                z = (t * 1.2 + r / 3) % 1
                d.ellipse((gx - 50 * z, gy - 16 * z, gx + 50 * z, gy + 16 * z), outline=mix(WHITE, GOLD, z), width=2)
            for i in range(5):
                d.line((cx - 12 + i * 6, cy + 4, gx - 24 + i * 12, gy), fill=CYAN if int(t * 12 + i) % 2 else WHITE)
            f = ImageDraw.Draw(img)
            fy = cy - 4 - abs(math.sin(t * 3)) * 8
            f.rounded_rectangle((cx - 17, fy - 150, cx + 17, fy), 14, fill=INK)
            f.rounded_rectangle((cx - 15, fy - 150, cx + 15, fy - 2), 13, fill=SKIN)
            f.rounded_rectangle((cx + 6, fy - 150, cx + 15, fy - 8), 5, fill=SKIN2)
            f.rounded_rectangle((cx - 10, fy - 34, cx + 7, fy - 10), 6, fill=(255, 224, 206), outline=SKIN2)
        elif self.ev in ("crack", "drop"):
            r = random.Random(self.seed)
            for i in range(int(14 * ease(k * 2)) + 1):
                a = p(.5, .5)
                b = p(r.random(), r.random())
                m = ((a[0] + b[0]) / 2 + r.randint(-9, 9), (a[1] + b[1]) / 2 + r.randint(-4, 4))
                d.line((a, m, b), fill=INK, width=2)
                d.line((a, m, b), fill=WHITE)
        elif self.ev == "water":
            drops(img, d, t, k, self.rng, int(450 - 250 * ease(k)))
        elif self.ev in ("heat", "slow"):
            for i in range(5):
                flame(d, 60 + i * 34, ps[3][1] + 36, 9 + 9 * k, t, i)
        elif self.ev == "cold":
            frost(d, t, k)


class Memory(Scene):
    """RAM cells above, slow storage below, data blocks moving between them."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        d = cavity(img)
        box(d, 16, 92, 254, 228, (34, 44, 92))
        box(d, 16, 292, 254, 372, (60, 46, 40))
        for x in range(24, 250, 12):
            d.rectangle((x, 228, x + 6, 238), fill=GOLD, outline=BROWN)
        for r in range(4):
            for c in range(7):
                dx, dy = 25 + c * 32, 102 + r * 31
                d.rectangle((dx, dy, dx + 27, dy + 25), fill=(20, 26, 58), outline=INK)
        for r in range(2):
            for c in range(7):
                dx, dy = 25 + c * 32, 300 + r * 34
                d.rectangle((dx, dy, dx + 27, dy + 28), fill=(38, 28, 26), outline=INK)
        self.anchor, self.anchor2 = (220, 120), (56, 330)
        self.order = list(range(28))
        self.rng.shuffle(self.order)
        return img

    def draw(self, img, d, t, k):
        ev, cols = self.ev, (CYAN, PINK, GREEN, GOLD, PURPLE, ORANGE)
        full = {"grow": .2 + .8 * ease(k * 1.2), "slow": 1.0, "heat": 1.0, "off": .1, "fast": .5}.get(ev, .45 + .35 * ease(k))
        for i, c in enumerate(self.order[:int(28 * full)]):
            x, y = 25 + c % 7 * 32, 102 + c // 7 * 31
            col = RED if full > .95 and int(t * 4 + i) % 5 == 0 else cols[c % 6]
            box(d, x + 3, y + 3, x + 24, y + 22, col)
            d.rectangle((x + 8, y + 9, x + 18, y + 10), fill=mix(col, INK, .5))
            d.rectangle((x + 8, y + 14, x + 15, y + 15), fill=mix(col, INK, .5))
        for c in range(14):
            if (c * 5) % 7 < 4:
                x, y = 25 + c % 7 * 32, 300 + c // 7 * 34
                box(d, x + 3, y + 4, x + 24, y + 25, mix(cols[c % 6], INK, .45))
        speed = {"slow": .22, "fast": 1.3, "off": 0, "block": .4}.get(ev, .55)
        for i in range(5 if speed else 0):
            q = (t * speed + i / 5) % 1
            x = 40 + i * 44
            down = i % 2 == 0
            y = 238 + (q if down else 1 - q) * 48
            box(d, x, y, x + 15, y + 13, cols[(i * 2) % 6])
            ay = y + 18 if down else y - 6
            s = 3 if down else -3
            d.polygon([(x + 4, ay), (x + 11, ay), (x + 7, ay + s * 1.5)], fill=WHITE)
        if ev == "block":
            cross(d, 135, 264, 20)
        elif ev == "slow":
            hourglass(d, 135, 262, t)
        elif ev == "hack":
            for i in range(5):
                bug(d, 40 + (i * 53 + t * 22) % 200, 118 + i * 41, t + i)
        elif ev == "heat":
            for i in range(7):
                flame(d, 34 + i * 34, 94, 9 + 9 * k, t, i)
        elif ev == "water":
            drops(img, d, t, k, self.rng, int(440 - 280 * ease(k)))
        elif ev == "scan":
            x = 20 + (math.sin(t * 2) * .5 + .5) * 230
            d.rectangle((x, 88, x + 2, 376), fill=GREEN)


def cross(d, x, y, r):
    for c, w in ((INK, 13), (RED, 8)):
        d.line((x - r, y - r, x + r, y + r), fill=c, width=w)
        d.line((x - r, y + r, x + r, y - r), fill=c, width=w)


def hourglass(d, x, y, t):
    d.rectangle((x - 17, y - 24, x + 17, y - 19), fill=GOLD, outline=INK)
    d.rectangle((x - 17, y + 19, x + 17, y + 24), fill=GOLD, outline=INK)
    d.polygon([(x - 14, y - 19), (x + 14, y - 19), (x, y), ], fill=(200, 230, 250), outline=INK)
    d.polygon([(x - 14, y + 19), (x + 14, y + 19), (x, y)], fill=(200, 230, 250), outline=INK)
    q = (t * .4) % 1
    d.polygon([(x - 9 * (1 - q), y - 13 * (1 - q)), (x + 9 * (1 - q), y - 13 * (1 - q)), (x, y - 1)], fill=ORANGE)
    d.polygon([(x - 12 * q, y + 18), (x + 12 * q, y + 18), (x, y + 18 - 13 * q)], fill=ORANGE)
    d.line((x, y, x, y + 17), fill=ORANGE)


class Signal(Scene):
    """Phone, tower and the waves between them (at night, so the waves glow)."""

    def prepare(self):
        img = place("city", self.rng)
        d = ImageDraw.Draw(img)
        tx = 206
        for i in range(9):
            w0, w1 = 26 - i * 2.6, 26 - (i + 1) * 2.6
            y0, y1 = 332 - i * 22, 332 - (i + 1) * 22
            d.line((tx - w0, y0, tx + w1, y1), fill=RED if i % 2 else WHITE, width=2)
            d.line((tx + w0, y0, tx - w1, y1), fill=RED if i % 2 else WHITE, width=2)
            d.line((tx - w0, y0, tx - w1, y1), fill=STEEL, width=3)
            d.line((tx + w0, y0, tx + w1, y1), fill=STEEL, width=3)
        d.rectangle((tx - 11, 116, tx + 11, 134), fill=STEEL, outline=INK)
        self.phone = device("phone" if self.dev in ("satellite", "server", "cable") else self.dev, "signal").resize((100, 110), Image.NEAREST)
        self.anchor, self.anchor2 = (214, 126), (74, 262)
        return img

    def draw(self, img, d, t, k):
        bad = self.ev in ("block", "off", "slow", "hack")
        c = RED if bad else CYAN
        waves(d, 206, 124, t, c, 100, 250, n=5, step=20, speed=.5 if bad else 1.1)
        waves(d, 66, 236, t + .3, GREEN if not bad else RED, 280, 440, n=4, step=18, speed=.5 if bad else 1.1)
        img.paste(self.phone, (16, 232), self.phone)
        n = 2 if bad else 6
        for i in range(n):
            q = (t * (.3 if bad else .75) + i / n) % 1
            if bad and q > .5:
                continue
            x, y = 80 + 120 * q, 240 - 110 * q - math.sin(q * math.pi) * 26
            box(d, x - 6, y - 5, x + 6, y + 5, (GOLD, PINK, GREEN)[i % 3])
        if self.ev in ("block", "off"):
            cross(d, 142, 172, 17)
        elif self.ev == "slow":
            hourglass(d, 142, 172, t)
        elif self.ev == "hack":
            bug(d, 142, 172 + math.sin(t * 4) * 4, t)
            bug(d, 118, 200, t + 2)


class Cable(Scene):
    """Inside a wire: packets of data or power shoot through a round tunnel."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        d = cavity(img)
        for y0, y1, c in ((84, 108, (40, 44, 66)), (108, 126, (206, 214, 232)), (126, 140, (214, 128, 60)),
                          (300, 314, (214, 128, 60)), (314, 332, (206, 214, 232)), (332, 356, (40, 44, 66))):
            d.rectangle((0, y0, W, y1), fill=c)
            d.line((0, y0, W, y0), fill=mix(c, WHITE, .4))
            d.line((0, y1, W, y1), fill=mix(c, INK, .6))
        for x in range(0, W, 9):
            for y in (108, 314):
                d.line((x, y, x + 9, y + 18), fill=GREY)
        dither(img, 0, 141, W, 220, (60, 26, 70), (20, 22, 60), bands=6)
        dither(img, 0, 220, W, 299, (20, 22, 60), (60, 26, 70), bands=6)
        self.anchor, self.anchor2 = (208, 117), (60, 307)
        return img

    def draw(self, img, d, t, k):
        ev = self.ev
        v = {"slow": 46, "fast": 420, "off": 0, "block": 90}.get(ev, 190)
        for i in range(16):
            y = 148 + (i * 29) % 146
            x = (i * 53 + t * v * 1.5) % (W + 40) - 20
            d.rectangle((x, y, x + (4 if v < 100 else 18), y), fill=mix(CYAN, NIGHT, .45))
        cols = (GOLD, CYAN, PINK, GREEN)
        for i in range(8):
            x = (i * 47 + t * v) % (W + 60) - 30
            if ev == "block" and x > 142:
                continue
            y = 168 + (i * 61) % 104
            if ev in ("charge", "heat"):
                ball(d, x, y, 9, GOLD if ev == "charge" else ORANGE)
                d.line((x - 3, y, x + 3, y), fill=INK, width=2)
            else:
                c = cols[i % 4]
                box(d, x - 13, y - 9, x + 13, y + 9, c)
                bits = "01101001"[i % 5:i % 5 + 3]
                text(d, x - 8, y - 3, bits, INK, 1, None)
        if ev == "block":
            box(d, 148, 141, 172, 299, DRED)
            cross(d, 160, 220, 16)
        elif ev == "heat":
            for i in range(7):
                flame(d, 20 + i * 38, 300, 12 + 8 * k, t, i)
        elif ev in ("crack", "water"):
            crack_line(d, 110, 84, 160, 356, k, self.seed)
            if ev == "water":
                drops(img, d, t, k, self.rng, int(440 - 220 * ease(k)))
            bolt(d, 128, 140, 146, 300, self.rng)
        elif ev == "hack":
            for i in range(4):
                bug(d, (i * 77 + t * 60) % (W + 30) - 10, 176 + i * 30, t + i)


class Lens(Scene):
    """Light goes through the lens glasses and lands on the camera sensor."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        d = cavity(img)
        d.rectangle((0, 96, W, 112), fill=DGREY)
        d.rectangle((0, 328, W, 344), fill=DGREY)
        d.line((0, 96, W, 96), fill=GREY)
        for x, r, c in ((66, 34, (150, 214, 246)), (118, 26, (128, 196, 240)), (164, 30, (150, 214, 246))):
            d.ellipse((x - r // 2, 116, x + r // 2, 324), fill=c, outline=INK, width=2)
            d.arc((x - r // 2 + 3, 124, x + r // 2 - 3, 316), 110, 250, fill=WHITE, width=2)
        box(d, 226, 134, 246, 306, (60, 66, 98))
        for i in range(17):
            d.rectangle((223, 138 + i * 10, 227, 144 + i * 10), fill=(RED, GREEN, BLUE)[i % 3])
        self.anchor, self.anchor2 = (164, 140), (236, 180)
        return img

    def draw(self, img, d, t, k):
        dim = self.ev in ("block", "off", "slow")
        for i in range(9):
            y0 = 140 + i * 20
            c = ((RED, ORANGE, GOLD, GREEN, CYAN, BLUE, PURPLE)[i % 7])
            pts = [(0, y0), (66, y0), (118, 220 + (y0 - 220) * .72), (164, 220 + (y0 - 220) * .5), (224, 220 - (y0 - 220) * .8)]
            if dim and i % 3:
                continue
            for a, b in zip(pts, pts[1:]):
                d.line((a, b), fill=mix(c, NIGHT, .5))
            for q in range(3):
                s = (t * (.3 if self.ev == "slow" else .8) + q / 3 + i * .09) % 1 * 224
                for a, b in zip(pts, pts[1:]):
                    if a[0] <= s <= b[0]:
                        y = a[1] + (b[1] - a[1]) * (s - a[0]) / max(1, b[0] - a[0])
                        ball(d, s, y, 4, c)
        if not dim and int(t * 8) % 2:
            d.rectangle((222, 132, 248, 308), outline=WHITE)
        if self.ev in ("water", "cold"):
            for i in range(24):
                a = random.Random(i)
                ball(d, a.randint(50, 180), a.randint(124, 316), a.randint(2, 5), (190, 230, 255))
        elif self.ev in ("crack", "drop"):
            crack_line(d, 60, 116, 80, 320, k, self.seed)
        elif self.ev == "block":
            cross(d, 118, 220, 22)


class Motor(Scene):
    """Magnet, copper coil and a membrane that shakes: speakers and vibration motors."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        d = cavity(img)
        box(d, 34, 282, 236, 350, (72, 80, 112))
        box(d, 62, 234, 118, 282, RED)
        box(d, 152, 234, 208, 282, BLUE)
        text(d, 84, 250, "N", WHITE, 2)
        text(d, 174, 250, "S", WHITE, 2)
        self.anchor, self.anchor2 = (176, 206), (90, 262)
        return img

    def draw(self, img, d, t, k):
        dead = self.ev in ("off", "block")
        amp = 0 if dead else 3 if self.ev == "slow" else 9
        off = math.sin(t * (12 if self.ev == "slow" else 34)) * amp
        y = 206 + off
        for i in range(6):
            yy = y + i * 9
            d.ellipse((96, yy - 5, 174, yy + 9), outline=INK, width=6)
            d.ellipse((97, yy - 4, 173, yy + 8), outline=ORANGE if i % 2 else (255, 180, 96), width=4)
        d.polygon([(30, 150 + off * .4), (240, 150 + off * .4), (176, y - 6), (94, y - 6)], fill=(40, 44, 70), outline=INK)
        d.line((30, 150 + off * .4, 240, 150 + off * .4), fill=STEEL, width=3)
        d.ellipse((108, y - 28, 162, y - 2), fill=DGREY, outline=INK)
        d.arc((112, y - 25, 158, y - 8), 190, 300, fill=WHITE)
        if not dead:
            waves(d, 135, 150, t, CYAN, 205, 335, n=4, step=20, speed=1.4)
            for i in range(8):
                q = (t * 1.4 + i / 8) % 1
                a = q * math.pi * 2
                ball(d, 135 + math.cos(a) * 39, y + 22 + math.sin(a) * 8, 3, GOLD)
        else:
            cross(d, 135, 124, 16)
        if self.ev == "water":
            drops(img, d, t, k, self.rng, int(430 - 220 * ease(k)))
        elif self.ev == "heat":
            smoke(d, 135, 190, t, n=7)


class Network(Scene):
    """Connected nodes with pulses: AI, cloud, the internet."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        dither(img, 0, 0, W, H, (12, 10, 36), (40, 20, 78), bands=10)
        d = ImageDraw.Draw(img)
        speckle(img, 0, 0, W, H, [(70, 60, 130), (40, 34, 90)], 160, self.rng)
        self.nodes = [(38 + c * 65, 226 + (r - (n - 1) / 2) * 58) for c, n in enumerate((3, 4, 4, 2)) for r in range(n)]
        cols, i = [], 0
        for n in (3, 4, 4, 2):
            cols.append(list(range(i, i + n)))
            i += n
        self.links = [(a, b) for x, y in zip(cols, cols[1:]) for a in x for b in y]
        for a, b in self.links:
            d.line((self.nodes[a], self.nodes[b]), fill=(84, 70, 150))
        self.anchor, self.anchor2 = (174, 150), (44, 280)
        return img

    def draw(self, img, d, t, k):
        ev = self.ev
        v = {"slow": .25, "fast": 1.7, "off": 0}.get(ev, .8)
        c1 = RED if ev in ("hack", "block") else CYAN
        if v:
            for i, (a, b) in enumerate(self.links):
                q = (t * v + i * .37) % 1
                (x0, y0), (x1, y1) = self.nodes[a], self.nodes[b]
                if i % 2 == int(t * v * .5) % 2:
                    x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
                    d.line((x0 + (x1 - x0) * max(0, q - .2), y0 + (y1 - y0) * max(0, q - .2), x, y), fill=c1, width=2)
                    ball(d, x, y, 3, mix(c1, WHITE, .4))
        for i, (x, y) in enumerate(self.nodes):
            on = v and math.sin(t * 5 * v + i * 1.7) > -.1
            c = (PINK, PURPLE, BLUE, GREEN)[i % 4]
            r = 13 if not on else 15
            ball(d, x, y, r, c if on else mix(c, INK, .55))
        if ev == "hack":
            bug(d, 135, 226, t)
        elif ev == "block":
            cross(d, 135, 226, 26)
        elif ev == "heat":
            for i in range(6):
                flame(d, 40 + i * 38, 350, 12, t, i)


class Lock(Scene):
    """A padlock guarding data; it holds, gets scanned or breaks."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        dither(img, 0, 0, W, H, (8, 14, 34), (18, 44, 70), bands=10)
        self.anchor, self.anchor2 = (176, 190), (80, 300)
        return img

    def draw(self, img, d, t, k):
        for c in range(17):
            for r in range(14):
                ch = "01"[(c * 7 + r * 13 + int(t * 5 + c)) % 5 % 2]
                y = (r * 36 + t * (18 + c % 4 * 9)) % (H + 20) - 10
                if (c * r) % 3 == 0:
                    text(d, 4 + c * 16, y, ch, (24, 86, 96), 1, None)
        bad = self.ev in ("hack", "crack", "drop", "water", "heat")
        broken = bad and k > .42
        c = RED if broken else GOLD
        x, y = 135 + (self.rng.randint(-2, 2) if bad and not broken else 0), 226
        lift = 26 * ease((k - .42) * 5) if broken else 0
        for w, q in ((18, INK), (12, STEEL)):
            d.arc((x - 36, y - 84 - lift, x + 36, y - 12 - lift), 180, 360, fill=q, width=w)
            d.line((x - 30, y - 48 - lift, x - 30, y - 12 - lift * .2), fill=q, width=w)
            if not broken:
                d.line((x + 30, y - 48, x + 30, y - 12), fill=q, width=w)
        d.rounded_rectangle((x - 54, y - 22, x + 54, y + 66), 10, fill=INK)
        d.rounded_rectangle((x - 51, y - 19, x + 51, y + 63), 8, fill=c)
        d.rectangle((x - 45, y - 16, x + 45, y - 13), fill=mix(c, WHITE, .6))
        d.rectangle((x - 45, y + 54, x + 45, y + 59), fill=mix(c, INK, .35))
        d.ellipse((x - 11, y + 2, x + 11, y + 24), fill=INK)
        d.polygon([(x - 5, y + 18), (x + 5, y + 18), (x + 8, y + 42), (x - 8, y + 42)], fill=INK)
        if bad:
            for i in range(6):
                q = (t * .55 + i / 6) % 1
                a = i * 1.05 + .4
                r = 150 * (1 - q) + 62
                bug(d, x + math.cos(a) * r, y + 14 + math.sin(a) * r, t + i)
            if broken:
                for i in range(5):
                    q = (t * .8 + i / 5) % 1
                    box(d, x + 40 + q * 90, y - 40 + i * 26, x + 54 + q * 90, y - 28 + i * 26, (CYAN, PINK, GREEN)[i % 3])
        elif self.ev == "scan":
            yy = y - 90 + (math.sin(t * 2.4) * .5 + .5) * 160
            d.rectangle((40, yy, 230, yy + 2), fill=GREEN)
        else:
            for i in range(3):
                q = (t * .6 + i / 3) % 1
                r = 66 + q * 54
                d.ellipse((x - r, y + 14 - r, x + r, y + 14 + r), outline=mix(GREEN, NIGHT, q), width=2)
