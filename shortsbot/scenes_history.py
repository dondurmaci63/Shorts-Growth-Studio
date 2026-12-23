"""History scenes: map, castle, ship, scroll, old tools, great buildings and crowds."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools

LAND, SEA, STONE = (206, 178, 120), (60, 128, 164), (164, 156, 150)
WOOD, SAIL, IRON = (134, 86, 50), (244, 232, 204), (96, 102, 122)


def person(d, x, y, col, step=0.0, spear=False, s=1):
    leg = math.sin(step) * 4 * s
    for dx, l in ((-3 * s, leg), (3 * s, -leg)):
        d.line((x + dx, y - 10 * s, x + dx + l, y), fill=INK, width=3 * s)
    d.rectangle((x - 6 * s, y - 24 * s, x + 6 * s, y - 9 * s), fill=col, outline=INK)
    ball(d, x, y - 31 * s, 6 * s, SKIN)
    d.rectangle((x - 7 * s, y - 39 * s, x + 7 * s, y - 34 * s), fill=IRON if spear else WOOD, outline=INK)
    if spear:
        d.line((x + 9 * s, y - 2, x + 9 * s + leg, y - 50 * s), fill=WOOD, width=2 * s)
        d.polygon([(x + 9 * s + leg, y - 58 * s), (x + 5 * s + leg, y - 48 * s), (x + 13 * s + leg, y - 48 * s)],
                  fill=STEEL, outline=INK)


class Map(Scene):
    """Seen from above: coasts, mountains, a city and the route somebody takes."""

    def prepare(self):
        r = self.rng
        img = Image.new("RGB", (W, H), SEA)
        d = ImageDraw.Draw(img)
        for _ in range(120):
            x, y = r.randint(0, W), r.randint(0, H)
            d.line((x, y, x + 4, y), fill=mix(SEA, WHITE, .2))
        lands = []
        for cx, cy, rx, ry in ((60, 110, 96, 92), (215, 250, 100, 110), (40, 370, 90, 90), (240, 40, 70, 60)):
            cx, cy = cx + r.randint(-20, 20), cy + r.randint(-20, 20)
            pts = [(cx + math.cos(i / 22 * math.tau) * rx * r.uniform(.7, 1.12),
                    cy + math.sin(i / 22 * math.tau) * ry * r.uniform(.7, 1.12)) for i in range(22)]
            d.polygon(pts, fill=LAND, outline=INK, width=3)
            lands.append((cx, cy))
        for cx, cy in lands[:3]:
            for i in range(5):
                x, y = cx + r.randint(-44, 34), cy + r.randint(-36, 36)
                d.polygon([(x, y), (x + 9, y - 14), (x + 18, y)], fill=(150, 116, 80), outline=INK)
                d.polygon([(x + 6, y - 10), (x + 9, y - 14), (x + 12, y - 10)], fill=WHITE)
        self.a, self.b = lands[0], lands[1]
        d.ellipse((204, 54, 246, 96), outline=INK, width=2)
        d.polygon([(225, 50), (219, 75), (231, 75)], fill=RED, outline=INK)
        d.polygon([(225, 100), (219, 75), (231, 75)], fill=WHITE, outline=INK)
        return img

    def draw(self, img, d, t, k):
        (ax, ay), (bx, by) = self.a, self.b
        ax, ay, bx, by = int(ax), int(ay), int(bx) - 20, int(by) - 40
        if self.ev == "grow" or self.dev == "empire":
            r = 14 + 96 * ease(k * 1.2)
            for i in range(30):
                a = i / 30 * math.tau
                q = r * (1 + .18 * math.sin(a * 5 + 2))
                x, y = bx + math.cos(a) * q, by + math.sin(a) * q * .8
                box(d, x - 4, y - 4, x + 4, y + 4, self.pal.a)
        n = ease(min(1, k * 1.3))

        def at(q):
            return (ax + (bx - ax) * q, ay + (by - ay) * q - math.sin(q * math.pi) * 54)
        for i in range(int(22 * n)):
            x, y = at(i / 22)
            d.rectangle((x - 3, y - 3, x + 3, y + 3), fill=RED, outline=INK)
        x, y = at(n)
        d.polygon([(x - 13, y + 2), (x + 13, y + 2), (x + 8, y + 10), (x - 8, y + 10)], fill=WOOD, outline=INK)
        d.polygon([(x, y - 16), (x, y), (x + 12, y)], fill=SAIL, outline=INK)
        for i, (px, py) in enumerate(((ax, ay), (bx, by))):
            drop = 0 if i == 0 else int(max(0, .7 - k * 1.4) * 80)
            d.polygon([(px, py - drop), (px - 8, py - 18 - drop), (px + 8, py - 18 - drop)], fill=RED, outline=INK)
            ball(d, px, py - 22 - drop, 9, RED)
        if self.ev in ("crack", "hack", "block") and k > .4:
            d.line((bx - 24, by - 46, bx + 24, by + 2), fill=INK, width=8)
            d.line((bx + 24, by - 46, bx - 24, by + 2), fill=INK, width=8)
        self.anchor, self.anchor2 = (bx, by - 20), (ax, ay - 20)


class Castle(Scene):
    """A city wall from the side; in a siege stones fly and the wall breaks."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 286, W, H), fill=(110, 130, 70))
        d.rectangle((0, 286, W, 290), fill=INK)
        return img

    def draw(self, img, d, t, k):
        siege = self.ev in ("crack", "drop", "hack", "heat", "block")
        broke = siege and k > .5

        def stone(x0, y0, x1, y1):
            box(d, x0, y0, x1, y1, STONE)
            for i, y in enumerate(range(y0 + 12, y1 - 4, 12)):
                d.line((x0 + 2, y, x1 - 2, y), fill=mix(STONE, INK, .25))
                for x in range(x0 + 8 + i % 2 * 10, x1 - 4, 20):
                    d.line((x, y - 11, x, y - 1), fill=mix(STONE, INK, .25))
        stone(74, 180, 200, 288)
        for x in range(76, 196, 24):
            stone(x, 166, x + 14, 182)
        for x0, h in ((40, 120), (184, 96)):
            stone(x0, h + 20, x0 + 48, 288)
            d.polygon([(x0 - 6, h + 22), (x0 + 24, h - 36), (x0 + 54, h + 22)], fill=self.pal.a, outline=INK, width=3)
            d.line((x0 + 24, h - 36, x0 + 24, h - 62), fill=INK, width=3)
            wave = math.sin(t * 6 + x0) * 4
            d.polygon([(x0 + 26, h - 62), (x0 + 50, h - 56 + wave), (x0 + 26, h - 47)], fill=self.pal.b, outline=INK)
            d.rectangle((x0 + 18, h + 46, x0 + 30, h + 68), fill=INK)
        d.chord((114, 228, 160, 280), 180, 360, fill=WOOD, outline=INK)
        d.rectangle((114, 254, 160, 288), fill=WOOD, outline=INK)
        for x in (125, 137, 149):
            d.line((x, 232, x, 286), fill=INK)
        if broke:
            d.polygon([(150, 164), (196, 164), (184, 196), (192, 214), (170, 236), (160, 204), (146, 192)],
                      fill=mix(self.pal.bottom, INK, .25), outline=INK)
            r = random.Random(8)
            for i in range(16):
                x, y = 150 + r.randint(-6, 56), 270 + r.randint(-6, 18)
                box(d, x, y, x + r.randint(7, 13), y + r.randint(6, 10), STONE)
        if siege:
            for i in range(3):
                q = (t * .8 + i / 3) % 1
                x, y = 270 - q * 105, 250 - math.sin(q * math.pi * .7) * 150 + q * 20
                ball(d, x, y, 8, IRON)
                if q > .86:
                    bolt(d, x, y, x - 14, y + 14, random.Random(i + int(t * 8)), ORANGE)
            if self.ev == "heat" or broke:
                for i in range(3):
                    flame(d, 96 + i * 34, 166, 14, t, i)
        else:
            for i in range(3):
                person(d, 20 + (t * 22 + i * 40) % 250, 316, (self.pal.a, self.pal.b, self.pal.c)[i], t * 8 + i)
        self.anchor, self.anchor2 = (170, 190), (64, 170)


class Ship(Scene):
    """A sailing ship side on, on moving water; or hauled over land, or going down."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        ball(d, 214 if self.seed % 2 else 48, 72, 20, CREAM)
        return img

    def draw(self, img, d, t, k):
        land = self.dev == "overland"
        sink = ease(k) * 74 if self.ev in ("drop", "off", "crack") else 0
        dx = (ease(k) - .5) * (60 if self.ev in ("flow", "fast", "idle") else 12)
        cx, y = 135 + dx, 214 + (math.sin(t * 2.2) * 5 if not land else 0) + sink
        lean = math.sin(t * 1.7) * 3 + sink * .4
        for x, h, w in ((-28, 126, 40), (30, 96, 34)):
            d.line((cx + x, y, cx + x + lean, y - h - 14), fill=WOOD, width=5)
            for y0, y1 in ((y - h, y - h * .56), (y - h * .5, y - 10)):
                d.polygon([(cx + x - w + lean, y0), (cx + x + w + lean, y0), (cx + x + w - 6, y1), (cx + x - w + 6, y1)],
                          fill=SAIL, outline=INK)
                d.line((cx + x + lean, y0 + 3, cx + x, y1 - 3), fill=self.pal.a, width=8)
        d.polygon([(cx - 92, y - 8), (cx + 92, y - 22), (cx + 62, y + 30), (cx - 66, y + 30)], fill=WOOD, outline=INK,
                  width=3)
        for i in range(5):
            ball(d, cx - 46 + i * 23, y + 8, 4, INK)
        if land:
            d.rectangle((0, 262, W, H), fill=(128, 110, 66))
            d.line((0, 262, W, 262), fill=INK, width=3)
            for i in range(7):
                x = i * 46 - (t * 20) % 46
                ball(d, x, 254, 10, WOOD)
            for i in range(5):
                person(d, 22 + i * 30, 300, self.pal.b, t * 7 + i)
            d.line((cx - 92, y - 6, 22, 280), fill=INK, width=2)
        else:
            for row, (yy, col) in enumerate(((240, SEA), (266, mix(SEA, INK, .2)), (296, mix(SEA, INK, .4)))):
                pts = [(x, yy + math.sin(x * .07 + t * 3 + row * 2) * 5) for x in range(0, W + 10, 9)]
                d.polygon(pts + [(W, H), (0, H)], fill=col)
                d.line(pts, fill=mix(col, WHITE, .5), width=2)
        self.anchor, self.anchor2 = (int(cx), int(y - 80)), (int(cx) - 50, int(y))


class Scroll(Scene):
    """A scroll unrolls and the writing appears line by line."""

    def draw(self, img, d, t, k):
        dx, dy = self.off(t, 3)
        x0, x1, top = 52 + dx, 218 + dx, 64 + dy
        bottom = top + 36 + 200 * ease(min(1, t / .9))
        d.rectangle((x0 + 8, top + 10, x1 - 8, bottom), fill=SAIL, outline=INK, width=3)
        r = random.Random(self.seed)
        lines = int((t - .3) * 7)
        for i in range(max(0, min(12, lines))):
            y = top + 34 + i * 15
            if y > bottom - 16:
                break
            x = x0 + 22
            while x < x1 - 40:
                w = r.randint(7, 22)
                d.rectangle((x, y, x + w, y + 3), fill=(92, 60, 48))
                x += w + 5
        if bottom > top + 190:
            ball(d, x1 - 40, bottom - 24, 14, (170, 34, 40))
        for y in (top + 6, bottom):
            d.rounded_rectangle((x0 - 6, y - 10, x1 + 6, y + 10), 9, fill=(214, 186, 132), outline=INK, width=3)
            for x in (x0 - 12, x1 + 12):
                ball(d, x, y, 9, WOOD)
        qx, qy = x0 + 40 + (t * 90) % 100, top + 30 + min(11, max(0, lines)) * 14
        d.polygon([(qx, qy), (qx + 34, qy - 48), (qx + 22, qy - 14)], fill=WHITE, outline=INK)
        self.anchor, self.anchor2 = (x1 - 30, int(top) + 50), (x1 - 40, int(bottom) - 24)


class Tool(Scene):
    """One object from the past on a museum stand: sword, hammer, wheel, cannon, coin, pot, crown."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.polygon([(100, 0), (170, 0), (232, 282), (38, 282)], fill=mix(self.pal.bottom, WHITE, .16))
        box(d, 58, 278, 212, 300, STONE)
        box(d, 74, 300, 196, 480, mix(STONE, INK, .3))
        return img

    def draw(self, img, d, t, k):
        dx, dy = self.off(t, 4)
        cx, cy = 135 + dx, 182 + dy
        kind = self.dev if self.dev in ("sword", "hammer", "wheel", "cannon", "coin", "pot", "crown") else "pot"
        if kind == "sword":
            d.polygon([(cx - 12, cy - 100), (cx, cy - 122), (cx + 12, cy - 100), (cx + 12, cy + 40), (cx - 12, cy + 40)],
                      fill=STEEL, outline=INK, width=3)
            d.line((cx, cy - 106, cx, cy + 36), fill=WHITE, width=3)
            box(d, cx - 40, cy + 40, cx + 40, cy + 54, GOLD)
            box(d, cx - 8, cy + 54, cx + 8, cy + 88, WOOD)
            ball(d, cx, cy + 90, 11, GOLD)
        elif kind == "hammer":
            swing = math.sin(t * 4) * .5
            x, y = cx - 30, cy + 70
            hx, hy = x + math.sin(swing + .5) * 140, y - math.cos(swing + .5) * 140
            d.line((x, y, hx, hy), fill=INK, width=18)
            d.line((x, y, hx, hy), fill=WOOD, width=12)
            box(d, hx - 34, hy - 22, hx + 34, hy + 22, IRON)
        elif kind == "wheel":
            a0 = t * (0 if self.ev == "off" else 2)
            d.ellipse((cx - 90, cy - 90, cx + 90, cy + 90), outline=INK, width=20)
            d.ellipse((cx - 87, cy - 87, cx + 87, cy + 87), outline=WOOD, width=14)
            for i in range(8):
                a = a0 + i * .785
                d.line((cx, cy, cx + math.cos(a) * 76, cy + math.sin(a) * 76), fill=WOOD, width=9)
            ball(d, cx, cy, 18, IRON)
        elif kind == "cannon":
            fire = (t % 1.6) < .5 and self.ev != "off"
            back_ = 14 if fire else 0
            d.line((cx - 60 + back_, cy + 46, cx + 66 + back_, cy - 8), fill=INK, width=46)
            d.line((cx - 58 + back_, cy + 45, cx + 64 + back_, cy - 7), fill=IRON, width=38)
            d.ellipse((cx - 62, cy + 26, cx + 6, cy + 94), fill=WOOD, outline=INK, width=5)
            for i in range(4):
                a = i * .785
                d.line((cx - 28 - math.cos(a) * 28, cy + 60 - math.sin(a) * 28, cx - 28 + math.cos(a) * 28,
                        cy + 60 + math.sin(a) * 28), fill=INK, width=4)
            if fire:
                q = (t % 1.6) / .5
                flame(d, cx + 90, cy - 6, 26, t)
                ball(d, cx + 90 + q * 90, cy - 20 - q * 40, 12, IRON)
        elif kind == "coin":
            w = max(14, abs(math.cos(t * 2)) * 84)
            d.ellipse((cx - w, cy - 84, cx + w, cy + 84), fill=GOLD, outline=INK, width=4)
            d.ellipse((cx - w * .76, cy - 64, cx + w * .76, cy + 64), outline=mix(GOLD, INK, .35), width=4)
            d.polygon([(cx - w * .5, cy + 22), (cx - w * .35, cy - 28), (cx, cy), (cx + w * .35, cy - 28),
                       (cx + w * .5, cy + 22)], fill=mix(GOLD, INK, .3))
        elif kind == "crown":
            d.polygon([(cx - 80, cy + 40), (cx - 90, cy - 50), (cx - 40, cy - 6), (cx, cy - 72), (cx + 40, cy - 6),
                       (cx + 90, cy - 50), (cx + 80, cy + 40)], fill=GOLD, outline=INK, width=4)
            box(d, cx - 82, cy + 38, cx + 82, cy + 66, GOLD)
            for i, c in enumerate((RED, BLUE, GREEN, BLUE, RED)):
                ball(d, cx - 56 + i * 28, cy + 52, 8, c)
            for x, y in ((-90, -50), (0, -72), (90, -50)):
                ball(d, cx + x, cy + y, 9, RED)
        else:
            d.ellipse((cx - 66, cy - 50, cx + 66, cy + 92), fill=(196, 104, 60), outline=INK, width=4)
            box(d, cx - 30, cy - 82, cx + 30, cy - 44, (196, 104, 60))
            box(d, cx - 40, cy - 96, cx + 40, cy - 80, (168, 82, 48))
            for y, c in ((cy - 6, INK), (cy + 26, INK)):
                d.line((cx - 62, y, cx + 62, y), fill=c, width=4)
            d.line([(cx - 56 + i * 14, cy + (2 if i % 2 else 18)) for i in range(9)], fill=CREAM, width=3)
        for i in range(5):
            q = (t * .7 + i / 5) % 1
            x, y = 60 + (i * 89) % 160, 60 + (i * 53) % 190
            s = int(math.sin(q * math.pi) * 6)
            d.line((x - s, y, x + s, y), fill=WHITE)
            d.line((x, y - s, x, y + s), fill=WHITE)
        self.anchor, self.anchor2 = (cx + 40, cy - 30), (cx - 40, cy + 60)


class Building(Scene):
    """Something great being built: pyramid, temple, arched bridge, or a road cut open in layers."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 280, W, H), fill=(150, 112, 70))
        d.rectangle((0, 280, W, 284), fill=INK)
        if self.dev not in ("road",):
            ball(d, 50 if self.seed % 2 else 216, 70, 18, GOLD)
        return img

    def draw(self, img, d, t, k):
        kind = self.dev if self.dev in ("pyramid", "temple", "bridge", "road") else "temple"
        q = ease(min(1, k * 1.5))
        if kind == "pyramid":
            rows = [(r, c) for r in range(9) for c in range(9 - r)]
            for i, (r, c) in enumerate(rows):
                if i > len(rows) * (.35 + .65 * q):
                    break
                x, y = 27 + r * 12 + c * 24, 262 - r * 18
                box(d, x, y, x + 23, y + 17, mix((230, 190, 110), WHITE, .12 * ((r + c) % 2)))
            self.anchor, self.anchor2 = (135, 130), (60, 260)
        elif kind == "temple":
            box(d, 34, 260, 236, 282, STONE)
            top = 262 - 120 * q
            for x in range(48, 214, 38):
                box(d, x, top, x + 20, 262, SAIL)
                d.line((x + 7, top + 3, x + 7, 258), fill=mix(SAIL, INK, .2), width=2)
            box(d, 36, top - 20, 234, top, STONE)
            if q > .8:
                d.polygon([(30, top - 20), (135, top - 74), (240, top - 20)], fill=self.pal.a, outline=INK, width=3)
            self.anchor, self.anchor2 = (135, int(top) - 30), (58, 220)
        elif kind == "bridge":
            d.rectangle((0, 236, W, H), fill=SEA)
            for i in range(5):
                d.line([(x, 250 + i * 22 + math.sin(x * .08 + t * 3 + i) * 3) for x in range(0, W + 8, 8)],
                       fill=mix(SEA, WHITE, .35))
            box(d, 0, 150, W, 236, STONE)
            for x in (10, 98, 186):
                d.pieslice((x, 172, x + 74, 300), 180, 360, fill=mix(SEA, INK, .3), outline=INK, width=3)
            d.rectangle((0, 140, W, 152), fill=mix(STONE, INK, .3), outline=INK)
            for i in range(4):
                person(d, (t * 30 + i * 70) % (W + 40) - 20, 140, (self.pal.a, self.pal.b)[i % 2], t * 8 + i)
            self.anchor, self.anchor2 = (135, 180), (50, 260)
        else:  # road layers
            layers = (((96, 84, 70), 252), ((140, 132, 120), 222), ((184, 166, 132), 192), (STONE, 162))
            for i, (col, y) in enumerate(layers):
                p = ease(min(1, max(0, t * 2.2 - i * .7)))
                if p <= 0:
                    continue
                y = y - (1 - p) * 90
                d.rectangle((18, y, 252, y + 29), fill=col, outline=INK, width=2)
                r = random.Random(i)
                for _ in range(18 + i * 8):
                    x, yy = r.randint(24, 236), y + r.randint(4, 20)
                    s = 12 - i * 3
                    d.ellipse((x, yy, x + max(3, s), yy + max(2, s - 3)), fill=mix(col, INK, .25))
            for x in range(20, 240, 44):
                box(d, x, 150, x + 42, 164, mix(STONE, WHITE, .2))
            if t > 1.6:
                for i in range(3):
                    person(d, (t * 34 + i * 62) % (W + 40) - 20, 150, self.pal.a, t * 8 + i, True)
            self.anchor, self.anchor2 = (170, 176), (80, 262)


class Crowd(Scene):
    """People on the move: an army with spears or workers with their loads."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        for x, r in ((30, 90), (150, 120), (260, 80)):
            d.ellipse((x - r, 190, x + r, 190 + r), fill=mix(self.pal.ground, self.pal.bottom, .4))
        d.rectangle((0, 232, W, H), fill=self.pal.ground)
        return img

    def draw(self, img, d, t, k):
        army = self.dev != "workers"
        speed = {"off": 0, "block": 0, "slow": 12, "fast": 60}.get(self.ev, 26)
        cols = (self.pal.a, self.pal.b, self.pal.c)
        for row, (y, s, n) in enumerate(((244, 1, 9), (284, 1, 8), (340, 2, 5))):
            for i in range(n):
                x = (i * (300 // n) + t * speed * s + row * 17) % 300 - 16
                person(d, x, y + (i % 2) * 3, cols[row], t * 7 + i if speed else 0, army, s)
                if not army and row == 2:
                    box(d, x - 14, y - 84, x + 14, y - 62, WOOD)
        bx = 135 + int(math.sin(t) * 4)
        d.line((bx, 80, bx, 236), fill=WOOD, width=5)
        d.polygon([(bx + 3, 84), (bx + 62, 90 + math.sin(t * 6) * 7), (bx + 56, 126 + math.sin(t * 6 + 1) * 7), (bx + 3, 130)],
                  fill=self.pal.a, outline=INK, width=3)
        ball(d, bx, 78, 6, GOLD)
        self.anchor, self.anchor2 = (bx + 30, 108), (70, 260)
