"""Chemistry scenes: atoms, molecules and bonds, flask reactions, crystals, gases, flames, samples."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools

ATOMS = {"H": (236, 240, 250), "O": (236, 62, 70), "C": (84, 88, 104), "N": (70, 110, 240), "NA": (168, 110, 240),
         "CL": (90, 210, 110), "FE": (206, 120, 70), "S": (240, 210, 60), "AU": (255, 200, 60), "CA": (170, 190, 200)}
# molecule: atoms (symbol, x, y) and bonds (i, j, strength)
MOLECULES = {
    "water": ((("O", 0, -20), ("H", -58, 34), ("H", 58, 34)), ((0, 1, 1), (0, 2, 1))),
    "co2": ((("C", 0, 0), ("O", -74, 0), ("O", 74, 0)), ((0, 1, 2), (0, 2, 2))),
    "o2": ((("O", -36, 0), ("O", 36, 0)), ((0, 1, 2),)),
    "salt": ((("NA", -40, 0), ("CL", 44, 0)), ((0, 1, 1),)),
    "rust": ((("FE", -34, 6), ("O", 0, -52), ("FE", 34, 6), ("O", -78, -22), ("O", 78, -22)),
             ((0, 1, 1), (2, 1, 1), (0, 3, 2), (2, 4, 2))),
    "methane": ((("C", 0, 0), ("H", 0, -66), ("H", -62, 26), ("H", 62, 26), ("H", 8, 58)),
                ((0, 1, 1), (0, 2, 1), (0, 3, 1), (0, 4, 1))),
    "sugar": ((("C", -44, -30), ("C", 16, -44), ("C", 52, 4), ("C", 14, 46), ("O", -40, 30), ("O", 40, -92), ("H", -84, -54)),
              ((0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 4, 1), (4, 0, 1), (1, 5, 1), (0, 6, 1))),
    "ammonia": ((("N", 0, -22), ("H", -62, 24), ("H", 62, 24), ("H", 0, 48)), ((0, 1, 1), (0, 2, 1), (0, 3, 1))),
    "peroxide": ((("O", -30, 0), ("O", 30, 0), ("H", -68, -46), ("H", 68, 46)), ((0, 1, 1), (0, 2, 1), (1, 3, 1))),
    "ozone": ((("O", 0, -28), ("O", -66, 24), ("O", 66, 24)), ((0, 1, 2), (0, 2, 1))),
    "ethanol": ((("C", -50, 12), ("C", 6, -20), ("O", 60, 12), ("H", 98, -18), ("H", -92, -12), ("H", -66, 62),
                 ("H", -38, -42), ("H", -14, -70), ("H", 40, -66)),
                ((0, 1, 1), (1, 2, 1), (2, 3, 1), (0, 4, 1), (0, 5, 1), (0, 6, 1), (1, 7, 1), (1, 8, 1))),
    "acetic": ((("C", -40, 8), ("C", 20, 8), ("O", 34, -54), ("O", 68, 46), ("H", 104, 20), ("H", -92, 8),
                ("H", -48, -46), ("H", -48, 62)),
               ((0, 1, 1), (1, 2, 2), (1, 3, 1), (3, 4, 1), (0, 5, 1), (0, 6, 1), (0, 7, 1))),
    "carbonic": ((("C", 0, 0), ("O", 0, -66), ("O", -56, 34), ("O", 56, 34), ("H", -100, 8), ("H", 100, 8)),
                 ((0, 1, 2), (0, 2, 1), (0, 3, 1), (2, 4, 1), (3, 5, 1))),
    # HOOC-CH2-C(OH)(COOH)-CH2-COOH (C6H8O7)
    "citric": ((("C", 0, 0), ("C", -40, 26), ("C", -76, -2), ("C", 40, 26), ("C", 76, -2), ("C", 0, -44),
                ("O", -80, -44), ("O", -108, 24), ("O", 80, -44), ("O", 108, 24), ("O", -32, -68), ("O", 32, -68),
                ("O", 0, 62), ("H", -108, 58), ("H", 108, 58), ("H", 56, -90), ("H", 0, 96),
                ("H", -62, 58), ("H", -34, 68), ("H", 62, 58), ("H", 34, 68)),
               ((0, 1, 1), (1, 2, 1), (0, 3, 1), (3, 4, 1), (0, 5, 1), (2, 6, 2), (2, 7, 1), (4, 8, 2), (4, 9, 1),
                (5, 10, 2), (5, 11, 1), (0, 12, 1), (7, 13, 1), (9, 14, 1), (11, 15, 1), (12, 16, 1),
                (1, 17, 1), (1, 18, 1), (3, 19, 1), (3, 20, 1))),
    # a protein (or enzyme): one chain of building blocks, folded up
    "protein": (tuple((("aa", "ab", "ac")[i % 3], x, y) for i, (x, y) in enumerate(
                    ((-96, 62), (-66, 76), (-36, 60), (-48, 28), (-82, 16), (-86, -20), (-60, -46), (-26, -38),
                     (-10, -6), (18, 14), (34, 46), (66, 56), (88, 30), (70, 2), (40, -14), (30, -48), (52, -74),
                     (86, -66)))),
                tuple((i, i + 1, 1) for i in range(17))),
}
# colours of the building blocks of a protein: not elements, so they carry no letter
ATOMS_CHAIN = {"aa": (168, 110, 240), "ab": (90, 210, 110), "ac": (240, 210, 60)}


def atom_ball(d, x, y, r, sym):
    col = ATOMS.get(sym) or ATOMS_CHAIN.get(sym, (150, 160, 200))
    ball(d, x, y, r, col)
    if sym in ATOMS_CHAIN:
        return
    k = 2 if r >= 14 else 1
    text(d, x - text_w(sym, k) / 2, y - 3 * k, sym, INK if is_light(col) else WHITE, k, None)


class Atom(Scene):
    """A nucleus with electrons on their orbits; an ion gives one away."""

    def draw(self, img, d, t, k):
        sym = self.dev.upper() if self.dev.upper() in ATOMS else "O"
        dx, dy = self.off(t, 4)
        cx, cy = 135 + dx, 180 + dy
        speed = {"slow": .8, "cold": .7, "fast": 4, "heat": 4.5, "off": 0}.get(self.ev, 1.9)
        leaving = self.ev in ("crack", "charge", "water", "flow") and k > .4
        for i, (rx, ry, turn) in enumerate(((106, 34, 0), (106, 34, 1.05), (106, 34, 2.1))):
            co, si = math.cos(turn), math.sin(turn)
            pts = [(cx + math.cos(a) * rx * co - math.sin(a) * ry * si, cy + math.cos(a) * rx * si + math.sin(a) * ry * co)
                   for a in (j / 40 * math.tau for j in range(41))]
            d.line(pts, fill=mix(self.pal.ink, self.pal.bottom, .35), width=2)
            a = t * speed + i * 2.1
            x = cx + math.cos(a) * rx * co - math.sin(a) * ry * si
            y = cy + math.cos(a) * rx * si + math.sin(a) * ry * co
            if leaving and i == 0:
                q = (k - .4) / .6
                x, y = x + 90 * q, y - 80 * q
                caption(d, x, y + 14, "E-", CYAN, 1)
            ball(d, x, y, 8, self.pal.a)
        r = random.Random(sym)
        for i in range(17):
            a, q = i * 2.4, 4 + i * 1.5
            ball(d, cx + math.cos(a) * q + r.randint(-1, 1), cy + math.sin(a) * q + r.randint(-1, 1), 8,
                 ATOMS["O"] if i % 2 else (170, 180, 200))
        caption(d, cx, cy - 7, sym, GOLD, 2)
        self.anchor, self.anchor2 = (cx + 20, cy - 20), (cx - 90, cy)


class Molecule(Scene):
    """Balls and sticks: bonds that form, hold or break."""

    def draw(self, img, d, t, k):
        atoms, bonds = MOLECULES.get(self.dev, MOLECULES["water"])
        forming, breaking = self.ev in ("grow", "charge", "flow"), self.ev in ("crack", "heat", "block", "drop")
        spread = 1 + 1.1 * (1 - ease(k * 1.7)) if forming else 1 + .8 * ease(k * 1.6 - .5) if breaking else 1.0
        dx, dy = self.off(t, 6)
        turn = math.sin(t * 1.1) * .25
        co, si = math.cos(turn), math.sin(turn)
        pts = [(135 + dx + (x * co - y * si) * spread, 180 + dy + (x * si + y * co) * spread) for _, x, y in atoms]
        for i, j, n in bonds:
            (x0, y0), (x1, y1) = pts[i], pts[j]
            if spread > 1.3:
                if int(t * 10) % 2:
                    bolt(d, x0, y0, x1, y1, random.Random(i * 7 + j + int(t * 10)), self.pal.a)
                continue
            for off in ((0,) if n == 1 else (-7, 7)):
                d.line((x0, y0 + off, x1, y1 + off), fill=INK, width=9)
                d.line((x0, y0 + off, x1, y1 + off), fill=(214, 220, 236), width=5)
        for (sym, _, _), (x, y) in zip(atoms, pts):
            big = len(atoms) > 12
            atom_ball(d, x, y, (10 if big else 17) if sym == "H" else 15 if big else 25, sym)
        if self.ev == "water":
            for i in range(10):
                q = (t * .7 + i / 10) % 1
                ball(d, (i * 61 + 20) % W, q * 340, 4, CYAN)
        self.anchor, self.anchor2 = (int(pts[0][0]), int(pts[0][1])), (int(pts[1][0]), int(pts[1][1]))


class Flask(Scene):
    """Glassware on a bench: a liquid changes colour, bubbles rise, drops fall in."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 298, W, H), fill=self.pal.ground)
        d.rectangle((0, 298, W, 304), fill=mix(self.pal.ground, WHITE, .35))
        d.rectangle((0, 304, W, 307), fill=INK)
        self.shape = self.dev if self.dev in ("flask", "beaker", "tube") else ("flask", "beaker", "tube")[self.seed % 3]
        return img

    def draw(self, img, d, t, k):
        if self.shape == "flask":
            outline = [(115, 92), (155, 92), (155, 150), (216, 292), (54, 292), (115, 150)]
        elif self.shape == "beaker":
            outline = [(66, 130), (204, 130), (198, 292), (72, 292)]
        else:
            outline = [(108, 80), (162, 80), (162, 262), (152, 286), (135, 294), (118, 286), (108, 262)]
        a, b = self.pal.a, self.pal.b
        col = mix(a, b, ease(k * 1.5 - .2)) if self.ev not in ("off", "block") else a
        level = 214 - (30 * ease(k) if self.ev == "grow" else 0)

        def half(y):  # inner half width of the glass at height y
            if self.shape == "flask":
                return 20 + max(0, y - 150) * 61 / 142
            return 66 - (y - 130) * 6 / 162 if self.shape == "beaker" else 27 - max(0, y - 262) * .6
        liquid = [(135 - half(level), level), (135 + half(level), level)]
        liquid += [(x, y) for x, y in outline if y > level and x > 135]
        liquid += [(x, y) for x, y in outline if y > level and x < 135]
        d.polygon(liquid, fill=col)
        d.line((135 - half(level), level, 135 + half(level), level), fill=mix(col, WHITE, .6), width=3)
        boil = 26 if self.ev in ("heat", "fast") else 14
        for i in range(boil):
            q = (t * (.9 if boil > 20 else .5) + i / boil) % 1
            y = 286 - q * (286 - level)
            x = 135 + math.sin(i * 7.3) * (half(y) - 8)
            d.ellipse((x - 2 - i % 3, y - 2 - i % 3, x + 2 + i % 3, y + 2 + i % 3), outline=mix(col, WHITE, .7))
        d.line(outline + outline[:2], fill=INK, width=6)
        d.line(outline + outline[:2], fill=(226, 244, 255), width=3)
        for y in range(int(level) + 16, 280, 18):
            d.line((135 - half(y) + 3, y, 135 - half(y) + 13, y), fill=WHITE, width=2)
        d.line((135 - half(level + 20) + 6, level + 14, 135 - half(264) + 6, 264), fill=mix(col, WHITE, .55), width=4)
        q = (t * 1.1) % 1
        y = 44 + q * q * (level - 44)
        d.polygon([(135, y - 9), (130, y), (140, y)], fill=b)
        ball(d, 135, y + 1, 5, b)
        d.rectangle((127, 20, 143, 46), fill=(226, 244, 255), outline=INK)
        if self.ev == "heat":
            for i in range(3):
                flame(d, 105 + i * 30, 318, 12, t, i)
        elif k > .45:
            for i in range(3):
                smoke(d, 122 + i * 13, int(outline[0][1]) - 8, t, col=mix(col, WHITE, .5), n=3, seed=i)
        self.anchor, self.anchor2 = (158, 240), (135, 60)


class Crystal(Scene):
    """A lattice in order; heat, water or salt make it fall apart, cold builds it."""

    def draw(self, img, d, t, k):
        cols = {"ice": ((170, 226, 255), (236, 250, 255)), "salt": (ATOMS["NA"], ATOMS["CL"]),
                "metal": (ATOMS["FE"], (222, 150, 96)), "diamond": ((150, 236, 250), (250, 250, 255))}
        c1, c2 = cols.get(self.dev, cols["ice"])
        melting = self.ev in ("water", "heat", "crack", "drop", "off")
        building = self.ev in ("grow", "cold", "flow")
        dx, dy = self.off(t, 3)
        nodes = []
        for row in range(5):
            for c in range(5):
                x, y = 63 + c * 34 + (row % 2) * 9 + dx, 100 + row * 36 + dy
                order = ((row * 3 + c * 7) % 25) / 25
                if melting:
                    q = ease((k * 1.5 - order) * 2) if row < 3 or c in (0, 4) else 0
                    x, y = x + q * (c - 2) * 22 + q * math.sin(t * 5 + c) * 4, y + q * (292 - y - (c % 3) * 12)
                elif building:
                    q = 1 - ease((k * 1.7 - order) * 2)
                    x, y = x + q * (c - 2) * 70, y + q * (row - 2) * 60
                    q = q > .02
                else:
                    q = 0
                    x, y = x + math.sin(t * 9 + row + c * 2), y
                nodes.append((x, y, row, c, q))
        for i, (x, y, row, c, q) in enumerate(nodes):
            for j in (i + 1 if c < 4 else -1, i + 5 if row < 4 else -1):
                if j >= 0 and not q and not nodes[j][4]:
                    d.line((x, y, nodes[j][0], nodes[j][1]), fill=INK, width=5)
                    d.line((x, y, nodes[j][0], nodes[j][1]), fill=WHITE, width=2)
        if melting:
            h = 26 * ease(k)
            d.rounded_rectangle((24, 302 - h, 246, 306), 8, fill=mix(c1, BLUE, .45), outline=INK)
        for x, y, row, c, q in nodes:
            ball(d, x, y, 12, c1 if (row + c) % 2 else c2)
        self.anchor, self.anchor2 = (int(nodes[8][0]), int(nodes[8][1])), (int(nodes[16][0]), int(nodes[16][1]))


def bounce(start: float, speed: float, t: float, lo: float, hi: float) -> float:
    q = (start + speed * t) % (2 * (hi - lo))
    return lo + (q if q <= hi - lo else 2 * (hi - lo) - q)


class Gas(Scene):
    """Particles flying in a closed box; heat speeds them up, pressure pushes the lid down."""

    def draw(self, img, d, t, k):
        speed = {"heat": 2.4, "fast": 2.2, "cold": .35, "slow": .4}.get(self.ev, 1.0)
        lid = 82 + (110 * ease(k * 1.3) if self.ev in ("block", "cold") else 0)
        d.rectangle((40, lid, 228, 300), fill=mix(self.pal.ground, INK, .45))
        d.rectangle((34, 82, 40, 306), fill=(214, 224, 240), outline=INK)
        d.rectangle((228, 82, 234, 306), fill=(214, 224, 240), outline=INK)
        d.rectangle((34, 300, 234, 308), fill=(214, 224, 240), outline=INK)
        box(d, 38, lid - 12, 230, lid, STEEL)
        d.rectangle((129, 36, 139, max(36, lid - 12)), fill=STEEL, outline=INK)
        r = random.Random(self.seed)
        pts = []
        for i in range(26):
            x = bounce(r.random() * 340, (40 + r.random() * 60) * speed, t, 50, 218)
            y = bounce(r.random() * 340, (40 + r.random() * 60) * speed, t, lid + 10, 290)
            pts.append((int(x), int(y)))
            col = (self.pal.a, self.pal.b, WHITE)[i % 3]
            if speed > 1:
                d.line((x - 7, y + 4, x, y), fill=mix(col, INK, .3), width=3)
            ball(d, x, y, 7, col)
        if self.ev == "heat":
            for i in range(5):
                flame(d, 62 + i * 36, 338, 13, t, i)
        self.anchor, self.anchor2 = pts[0], pts[1]


class Flame(Scene):
    """Fire: a candle, a burner or a log."""

    def draw(self, img, d, t, k):
        kind = self.dev if self.dev in ("candle", "burner", "wood") else ("candle", "burner", "wood")[self.seed % 3]
        size = 44 + 26 * ease(k) if self.ev in ("grow", "heat") else 52
        if self.ev in ("off", "block", "cold", "water"):
            size = 56 * (1 - ease(k * 1.3)) + 6
        for r, a in ((110, .14), (78, .24), (50, .34)):
            d.ellipse((135 - r, 190 - r, 135 + r, 190 + r), fill=mix(self.pal.bottom, ORANGE, a))
        if kind == "wood":
            for x0, y0, x1, y1 in ((66, 292, 196, 254), (74, 254, 204, 292)):
                d.line((x0, y0, x1, y1), fill=INK, width=26)
                d.line((x0, y0, x1, y1), fill=(134, 82, 46), width=20)
            for i, x in enumerate((100, 135, 170)):
                flame(d, x, 262, int(size * (1 if i == 1 else .7)), t, i)
        elif kind == "burner":
            box(d, 116, 236, 154, 300, STEEL)
            box(d, 92, 296, 178, 310, DGREY)
            flame(d, 135, 232, int(size * 1.1), t)
            flame(d, 135, 234, int(size * .5), t + .3, 2)
        else:
            box(d, 108, 232, 162, 310, CREAM)
            d.line((135, 214, 135, 232), fill=INK, width=4)
            flame(d, 135, 216, int(size * .8), t)
        for i in range(12):
            q = (t * .8 + i / 12) % 1
            x, y = 135 + math.sin(i * 5 + q * 6) * 40 * q, 190 - q * 150
            d.rectangle((x, y, x + 2, y + 2), fill=GOLD if i % 2 else ORANGE)
        self.anchor, self.anchor2 = (135, 170), (150, 270)


class Sample(Scene):
    """The thing the reaction happens to, seen close up: an iron nail, an ice cube, a salted road, a lemon."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 262, W, H), fill=(92, 98, 112) if self.dev == "road" else self.pal.ground)
        d.rectangle((0, 262, W, 266), fill=INK)
        if self.dev == "road":
            for x in range(6, W, 66):
                d.rectangle((x, 330, x + 36, 338), fill=CREAM)
        return img

    def draw(self, img, d, t, k):
        dx, dy = self.off(t, 3)
        if self.dev == "road":
            gone = ease(k * 1.4) if self.ev in ("water", "heat", "crack", "flow", "idle") else 0
            d.rounded_rectangle((20 + gone * 70, 244 + gone * 16, 250 - gone * 70, 266), 8, fill=(206, 236, 255),
                                outline=INK)
            for i in range(34):
                q = (t * .9 + i / 34) % 1
                x, y = 60 + (i * 37) % 150 + math.sin(i) * 9, 60 + q * q * 196
                box(d, x, y, x + 6, y + 6, WHITE)
            self.anchor, self.anchor2 = (135, 252), (100, 110)
        elif self.dev == "ice":
            melt = ease(k * 1.2) if self.ev not in ("cold", "grow") else 0
            s = 66 - 30 * melt
            d.ellipse((135 - 60 - 60 * melt, 252, 135 + 60 + 60 * melt, 274), fill=(90, 180, 240), outline=INK)
            box(d, 135 - s + dx, 262 - s * 2 + dy, 135 + s + dx, 262 + dy, (182, 232, 255))
            d.line((135 - s + 10 + dx, 262 - s * 2 + 10 + dy, 135 - s + 10 + dx, 250 + dy), fill=WHITE, width=6)
            for i in range(5):
                q = (t + i * .2) % 1
                ball(d, 135 - s + 12 + i * s * .45, 262 - s + q * s, 3, WHITE)
            self.anchor, self.anchor2 = (150 + dx, int(262 - s) + dy), (100, 262)
        elif self.dev == "lemon":  # a whole lemon and a cut half, the juice dripping
            yellow, pale = (250, 214, 60), (255, 244, 170)
            d.ellipse((34 + dx, 132 + dy, 176 + dx, 240 + dy), fill=yellow, outline=INK, width=4)
            d.polygon([(172 + dx, 172 + dy), (192 + dx, 186 + dy), (172 + dx, 200 + dy)], fill=yellow, outline=INK)
            d.ellipse((64 + dx, 148 + dy, 112 + dx, 170 + dy), fill=pale)
            d.ellipse((132, 176, 236, 280), fill=yellow, outline=INK, width=4)
            d.ellipse((141, 185, 227, 271), fill=pale)
            for i in range(8):
                d.pieslice((148, 192, 220, 264), i * 45 + 5, i * 45 + 40, fill=(255, 226, 90))
            for i in range(4):
                q = (t * .8 + i / 4) % 1
                ball(d, 150 + i * 22, 272 + q * 34, 3, pale)
            self.anchor, self.anchor2 = (184, 228), (90 + dx, 186 + dy)
        else:  # an iron nail that rusts
            rust = ease(k * 1.3) if self.ev not in ("off", "block") else .1
            iron = (170, 180, 200)
            d.polygon([(52, 150), (74, 130), (222, 228), (240, 258), (206, 250)], fill=iron, outline=INK, width=4)
            d.line((34, 176, 96, 108), fill=INK, width=24)
            d.line((38, 172, 92, 112), fill=iron, width=16)
            d.line((86, 146, 196, 226), fill=WHITE, width=4)
            r = random.Random(12)
            for i in range(int(150 * rust)):
                q = r.random()
                x, y = 72 + q * 140 + r.randint(-9, 9), 146 + q * 93 + r.randint(-9, 9)
                s = r.randint(2, 5)
                d.rectangle((x, y, x + s, y + s), fill=r.choice(((168, 80, 34), (206, 112, 40), (120, 52, 28))))
            if self.ev == "water" or self.ev == "flow":
                for i in range(5):
                    q = (t * .8 + i / 5) % 1
                    ball(d, 80 + i * 36, 40 + q * (110 + i * 24), 6, CYAN)
            for i in range(5):
                q = (t * .4 + i / 5) % 1
                atom_ball(d, 238 - q * 70 - i * 18, 70 + q * 90 + i * 8, 11, "O")
            self.anchor, self.anchor2 = (150, 186), (200, 110)
