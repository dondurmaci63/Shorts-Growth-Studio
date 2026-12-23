"""Pixel art of the devices and of the places they stand in (the "outside" shot of technology videos)."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools

def _screen(dr, x0, y0, x1, y1, ev, t, small=False):
    """What the display shows for an event."""
    if ev == "off":
        dr.rectangle((x0, y0, x1, y1), fill=(14, 16, 26))
        dr.line((x0 + 3, y1 - 6, x0 + (x1 - x0) * .5, y0 + 4), fill=(34, 38, 56))
        return
    bg = {"hack": (60, 8, 20), "heat": (120, 34, 30), "cold": (60, 120, 170), "charge": (14, 52, 44)}.get(ev, (30, 62, 150))
    dr.rectangle((x0, y0, x1, y1), fill=bg)
    w, h = x1 - x0, y1 - y0
    for i in range(0, h, 6):
        dr.line((x0, y0 + i, x1, y0 + i), fill=mix(bg, WHITE, .05))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    if ev == "hack":
        for i in range(5):
            yy = y0 + (i * 37 + int(t * 40)) % max(1, h - 2)
            dr.rectangle((x0 + (i * 13) % 20, yy, x1 - (i * 9) % 20, yy + 1), fill=RED)
        s = max(7, min(w, h) // 4)
        dr.polygon([(cx, cy - s), (cx - s, cy + s * .8), (cx + s, cy + s * .8)], fill=GOLD, outline=INK)
        dr.rectangle((cx - 1, cy - s * .35, cx + 1, cy + s * .25), fill=INK)
        dr.rectangle((cx - 1, cy + s * .42, cx + 1, cy + s * .6), fill=INK)
    elif ev == "charge":
        s = max(8, min(w, h) // 4)
        box(dr, cx - s, cy - s * 1.5, cx + s, cy + s * 1.5, (22, 26, 40), WHITE)
        dr.rectangle((cx - 3, cy - s * 1.5 - 3, cx + 3, cy - s * 1.5), fill=WHITE)
        k = (t * .5) % 1
        dr.rectangle((cx - s + 2, cy + s * 1.5 - 2 - (s * 3 - 4) * k, cx + s - 2, cy + s * 1.5 - 2), fill=GREEN)
    elif ev == "slow":
        for i in range(8):
            a = i * math.pi / 4
            on = int(t * 8) % 8
            c = mix(WHITE, bg, ((on - i) % 8) / 8)
            r = max(6, min(w, h) // 5)
            dr.rectangle((cx + math.cos(a) * r - 1, cy + math.sin(a) * r - 1, cx + math.cos(a) * r + 1,
                          cy + math.sin(a) * r + 1), fill=c)
    elif ev in ("signal", "network"):
        for i in range(4):
            on = i <= int(t * 4) % 5
            dr.rectangle((cx - 14 + i * 8, cy + 8 - i * 5, cx - 9 + i * 8, cy + 10), fill=WHITE if on else mix(bg, WHITE, .25))
    elif small or h < 34:
        dr.rectangle((x0 + 3, y0 + 3, x0 + w * .6, y0 + 5), fill=WHITE)
        dr.rectangle((x0 + 3, y0 + 8, x0 + w * .4, y0 + 9), fill=CYAN)
    else:
        cols = [PINK, GOLD, GREEN, CYAN, PURPLE, ORANGE]
        n, gap = 4 if w < 90 else 6, 4
        s = (w - gap * (n + 1)) // n
        for r in range(max(1, (h - 16) // (s + gap) - 1)):
            for c in range(n):
                x, y = x0 + gap + c * (s + gap), y0 + 12 + r * (s + gap)
                k = cols[(r * 5 + c * 2) % 6]
                dr.rectangle((x, y, x + s - 1, y + s - 1), fill=k)
                dr.rectangle((x, y, x + s - 1, y + 1), fill=mix(k, WHITE, .45))
        dr.rectangle((x0 + 4, y0 + 4, x0 + 16, y0 + 6), fill=WHITE)
        dr.rectangle((x1 - 12, y0 + 4, x1 - 4, y0 + 6), fill=WHITE)
    if ev == "cold":
        for i in range(26):
            a = random.Random(i)
            x, y = a.randint(int(x0), int(x1)), a.choice((int(y0), int(y1)))
            dr.line((x, y, x + a.randint(-6, 6), y + a.randint(4, 14) * (1 if y == int(y0) else -1)), fill=WHITE)


def _crack(dr, x0, y0, x1, y1, seed=3):
    r = random.Random(seed)
    cx, cy = x0 + (x1 - x0) * .62, y0 + (y1 - y0) * .3
    for i in range(9):
        a, x, y = i * .7 + r.random() * .4, cx, cy
        for _ in range(5):
            nx, ny = x + math.cos(a) * 9, y + math.sin(a) * 9
            nx, ny = min(max(nx, x0), x1), min(max(ny, y0), y1)
            dr.line((x, y, nx, ny), fill=WHITE)
            x, y, a = nx, ny, a + r.uniform(-.6, .6)


def device(name: str, ev: str = "idle", t: float = 0.0) -> Image.Image:
    """Sprite with transparent background, about 100-190 px wide."""
    img = Image.new("RGBA", (200, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sc = ev
    if name == "phone":
        d.rounded_rectangle((50, 6, 150, 212), 14, fill=INK)
        d.rounded_rectangle((52, 8, 148, 210), 12, fill=STEEL)
        d.rounded_rectangle((55, 11, 145, 207), 10, fill=(30, 34, 52))
        d.rectangle((148, 60, 151, 84), fill=GREY)
        _screen(d, 59, 17, 141, 201, sc, t)
        d.rounded_rectangle((86, 20, 114, 26), 3, fill=INK)
        box_ = (59, 17, 141, 201)
    elif name in ("laptop", "keyboard"):
        if name == "laptop":
            d.rounded_rectangle((22, 30, 178, 140), 6, fill=INK)
            d.rounded_rectangle((24, 32, 176, 138), 5, fill=STEEL)
            _screen(d, 30, 38, 170, 131, sc, t)
        top = 140 if name == "laptop" else 80
        d.polygon([(18, top), (182, top), (198, top + 48), (2, top + 48)], fill=GREY, outline=INK)
        for r in range(4):
            for c in range(13):
                k = r / 4
                x = 22 + c * 12 - k * 12 + r * 1.0
                hot = (c * 7 + r * 3 + int(t * 6)) % 29 == 0
                d.rectangle((x, top + 5 + r * 9, x + 9, top + 11 + r * 9), fill=GOLD if hot else (40, 46, 70))
        d.rectangle((2, top + 48, 198, top + 53), fill=DGREY, outline=INK)
        box_ = (30, 38, 170, 131) if name == "laptop" else (20, 84, 180, 124)
    elif name == "watch":
        for y0, y1 in ((4, 60), (150, 208)):
            d.rounded_rectangle((72, y0, 128, y1), 6, fill=INK)
            d.rounded_rectangle((74, y0 + 2, 126, y1 - 2), 5, fill=ORANGE)
            for y in range(y0 + 8, y1 - 6, 9):
                d.rectangle((97, y, 103, y + 3), fill=BROWN)
        d.rounded_rectangle((50, 50, 150, 162), 18, fill=INK)
        d.rounded_rectangle((52, 52, 148, 160), 16, fill=STEEL)
        _screen(d, 60, 60, 140, 152, sc, t)
        d.rectangle((150, 92, 155, 112), fill=GREY, outline=INK)
        box_ = (60, 60, 140, 152)
    elif name == "earbuds":
        for x, f in ((62, 1), (138, -1)):
            d.rounded_rectangle((x - 9, 76, x + 9, 176), 8, fill=INK)
            d.rounded_rectangle((x - 7, 78, x + 7, 174), 6, fill=WHITE)
            d.ellipse((x - 26, 34, x + 26, 92), fill=INK)
            d.ellipse((x - 24, 36, x + 24, 90), fill=WHITE)
            d.ellipse((x + f * 10 - 13, 48, x + f * 10 + 13, 78), fill=GREY)
            d.ellipse((x + f * 12 - 8, 53, x + f * 12 + 8, 73), fill=DGREY)
            d.rectangle((x - 2, 164, x + 2, 170), fill=GREEN if int(t * 2) % 2 else DGREEN)
        box_ = (40, 36, 160, 170)
    elif name == "tv":
        d.rounded_rectangle((4, 34, 196, 152), 5, fill=INK)
        _screen(d, 9, 39, 191, 146, sc, t)
        d.rectangle((92, 152, 108, 170), fill=DGREY, outline=INK)
        d.rectangle((58, 170, 142, 176), fill=GREY, outline=INK)
        box_ = (9, 39, 191, 146)
    elif name == "router":
        for x in (40, 100, 160):
            d.rectangle((x - 4, 34, x + 4, 124), fill=(40, 46, 70), outline=INK)
            d.rectangle((x - 2, 36, x - 1, 120), fill=GREY)
        d.rounded_rectangle((14, 120, 186, 172), 8, fill=INK)
        d.rounded_rectangle((16, 122, 184, 170), 7, fill=(54, 62, 92))
        d.rectangle((20, 126, 180, 128), fill=GREY)
        for i in range(6):
            on = ev != "off" and (i + int(t * 6)) % 3 != 0
            d.rectangle((40 + i * 21, 144, 50 + i * 21, 150), fill=(RED if ev == "block" else GREEN) if on else DGREEN)
        box_ = (16, 122, 184, 170)
    elif name in ("pc", "server"):
        d.rectangle((36, 8, 164, 208), fill=INK)
        d.rectangle((38, 10, 162, 206), fill=(48, 54, 82))
        d.rectangle((38, 10, 162, 12), fill=GREY)
        if name == "pc":
            d.rectangle((46, 22, 154, 196), fill=(16, 18, 34), outline=INK)
            for i, y in enumerate((56, 110, 164)):
                c = [PINK, CYAN, PURPLE][i]
                d.ellipse((76, y - 24, 124, y + 24), outline=c, width=4)
                for q in range(5):
                    a = q * 1.257 + t * (2 if ev == "slow" else 9)
                    d.line((100, y, 100 + math.cos(a) * 18, y + math.sin(a) * 18), fill=mix(c, WHITE, .3), width=4)
                d.ellipse((95, y - 5, 105, y + 5), fill=GREY)
        else:
            for i in range(8):
                y = 20 + i * 23
                box(d, 44, y, 156, y + 18, (32, 38, 62))
                for q in range(5):
                    d.rectangle((50 + q * 9, y + 7, 55 + q * 9, y + 11),
                                fill=[GREEN, CYAN, GOLD][(q + i + int(t * 7)) % 3])
                d.rectangle((104, y + 6, 150, y + 7), fill=DGREY)
                d.rectangle((104, y + 11, 150, y + 12), fill=DGREY)
        box_ = (46, 22, 154, 196)
    elif name == "console":
        d.rounded_rectangle((20, 70, 180, 150), 30, fill=INK)
        d.rounded_rectangle((22, 72, 178, 148), 28, fill=(226, 230, 244))
        d.ellipse((14, 100, 66, 180), fill=INK)
        d.ellipse((134, 100, 186, 180), fill=INK)
        d.ellipse((16, 102, 64, 178), fill=(226, 230, 244))
        d.ellipse((136, 102, 184, 178), fill=(226, 230, 244))
        d.rectangle((44, 92, 52, 116), fill=INK)
        d.rectangle((36, 100, 60, 108), fill=INK)
        for x, y, c in ((148, 90, GOLD), (160, 102, RED), (136, 102, BLUE), (148, 114, GREEN)):
            ball(d, x, y, 6, c)
        for x in (76, 124):
            d.ellipse((x - 13, 114, x + 13, 140), fill=INK)
            d.ellipse((x - 9, 117, x + 9, 135), fill=DGREY)
        d.rectangle((82, 82, 118, 102), fill=(24, 28, 48), outline=INK)
        box_ = (22, 72, 178, 148)
    elif name == "camera":
        d.rectangle((66, 48, 116, 70), fill=INK)
        d.rounded_rectangle((16, 62, 184, 172), 8, fill=INK)
        d.rounded_rectangle((18, 64, 182, 170), 7, fill=(52, 58, 84))
        d.rectangle((18, 96, 182, 140), fill=(32, 36, 56))
        for r, c in ((46, INK), (43, GREY), (36, INK), (31, NAVY), (22, BLUE), (12, INK)):
            d.ellipse((100 - r, 118 - r, 100 + r, 118 + r), fill=c)
        d.rectangle((84, 98, 92, 106), fill=WHITE)
        box(d, 146, 72, 172, 88, GOLD if int(t * 3) % 4 == 0 else CREAM)
        box_ = (18, 64, 182, 170)
    elif name == "battery":
        d.rectangle((82, 12, 118, 26), fill=GREY, outline=INK)
        d.rounded_rectangle((52, 24, 148, 208), 9, fill=INK)
        d.rounded_rectangle((55, 27, 145, 205), 7, fill=(40, 46, 72))
        k = {"charge": (t * .45) % 1, "off": .04, "slow": .15, "heat": .8}.get(ev, .72)
        c = RED if k < .2 or ev == "heat" else GREEN
        n = 8
        for i in range(n):
            y = 198 - i * 21
            if i < max(1, round(k * n)):
                box(d, 60, y - 17, 140, y, c)
        box_ = (55, 27, 145, 205)
    elif name == "charger":
        box(d, 56, 24, 144, 116, (232, 236, 248))
        for x in (78, 116):
            d.rectangle((x, 4, x + 6, 24), fill=GREY, outline=INK)
        d.rectangle((88, 92, 112, 102), fill=INK)
        d.line([(100, 116), (100, 150), (140, 168), (100, 184), (100, 212)], fill=INK, width=9)
        d.line([(100, 116), (100, 150), (140, 168), (100, 184), (100, 212)], fill=WHITE, width=5)
        d.polygon([(104, 44), (88, 70), (99, 70), (95, 88), (112, 62), (101, 62)], fill=GOLD, outline=INK)
        box_ = (56, 24, 144, 116)
    elif name == "satellite":
        for x0, x1 in ((2, 68), (132, 198)):
            box(d, x0, 78, x1, 124, (36, 72, 170))
            for x in range(x0 + 11, x1, 11):
                d.line((x, 79, x, 123), fill=INK)
            d.line((x0, 101, x1, 101), fill=INK)
        d.rectangle((66, 98, 134, 104), fill=GREY)
        box(d, 80, 66, 120, 136, GOLD)
        d.pieslice((74, 128, 126, 180), 180, 360, fill=STEEL, outline=INK)
        d.rectangle((98, 150, 102, 172), fill=GREY, outline=INK)
        ball(d, 100, 172, 4, RED if int(t * 3) % 2 else DRED)
        box_ = (80, 66, 120, 136)
    elif name == "robot":
        d.rectangle((97, 10, 103, 30), fill=GREY, outline=INK)
        ball(d, 100, 10, 6, RED if int(t * 3) % 2 else GOLD)
        d.rounded_rectangle((48, 28, 152, 112), 14, fill=INK)
        d.rounded_rectangle((51, 31, 149, 109), 12, fill=STEEL)
        d.rounded_rectangle((60, 44, 140, 90), 8, fill=INK)
        blink = (t % 2.6) < .12
        for x in (82, 118):
            c = RED if ev == "hack" else CYAN
            d.rectangle((x - 7, 66 if blink else 56, x + 7, 68 if blink else 76), fill=c)
        d.rounded_rectangle((62, 116, 138, 184), 10, fill=INK)
        d.rounded_rectangle((65, 119, 135, 181), 8, fill=BLUE)
        ball(d, 100, 146, 9, GOLD)
        for x in (40, 146):
            a = math.sin(t * 5 + x) * 6
            d.rounded_rectangle((x, 122 + a, x + 14, 168 + a), 6, fill=GREY, outline=INK)
        for x in (74, 110):
            d.rounded_rectangle((x, 184, x + 16, 210), 4, fill=GREY, outline=INK)
        box_ = (60, 44, 140, 90)
    elif name == "car":
        d.polygon([(46, 100), (70, 66), (136, 66), (164, 100)], fill=INK)
        d.polygon([(54, 98), (73, 70), (100, 70), (100, 98)], fill=CYAN)
        d.polygon([(105, 98), (105, 70), (133, 70), (155, 98)], fill=CYAN)
        d.rounded_rectangle((8, 96, 194, 144), 12, fill=INK)
        d.rounded_rectangle((10, 98, 192, 142), 11, fill=RED)
        d.rectangle((14, 104, 188, 106), fill=mix(RED, WHITE, .5))
        d.rectangle((182, 110, 192, 120), fill=GOLD)
        for x in (48, 154):
            ball(d, x, 144, 20, (30, 32, 48))
            cog(d, x, 144, 8, t * 9, STEEL)
        box_ = (10, 98, 192, 142)
    else:  # card: SSD / memory card / SIM
        d.polygon([(48, 24), (128, 24), (152, 50), (152, 198), (48, 198)], fill=INK)
        d.polygon([(51, 27), (127, 27), (149, 51), (149, 195), (51, 195)], fill=(44, 60, 120))
        for i in range(6):
            d.rectangle((58 + i * 12, 33, 65 + i * 12, 58), fill=GOLD, outline=BROWN)
        box(d, 62, 80, 138, 170, WHITE)
        d.rectangle((70, 92, 130, 100), fill=BLUE)
        d.rectangle((70, 108, 116, 112), fill=GREY)
        d.rectangle((70, 120, 124, 124), fill=GREY)
        box_ = (51, 27, 149, 195)
    if ev == "crack":
        _crack(d, *box_)
    return img


def hand(dr, x, y):
    """A pointing hand from below, finger tip at x,y."""
    x, y = int(x), int(y)
    dr.rounded_rectangle((x - 9, y, x + 9, y + 74), 8, fill=INK)
    dr.rounded_rectangle((x - 7, y + 2, x + 7, y + 74), 6, fill=SKIN)
    dr.rounded_rectangle((x - 5, y + 3, x + 5, y + 13), 3, fill=(255, 224, 206))
    dr.rounded_rectangle((x - 12, y + 52, x + 46, y + 118), 14, fill=INK)
    dr.rounded_rectangle((x - 10, y + 54, x + 44, y + 118), 12, fill=SKIN)
    dr.rectangle((x - 6, y + 40, x + 6, y + 66), fill=SKIN)
    for i in range(3):
        dr.rounded_rectangle((x + 9 + i * 12, y + 50, x + 20 + i * 12, y + 78), 5, fill=SKIN2, outline=INK)
    dr.rectangle((x - 8, y + 112, x + 44, y + 220), fill=SKIN)
    dr.line((x - 8, y + 112, x - 8, y + 220), fill=INK)
    dr.line((x + 44, y + 112, x + 44, y + 220), fill=INK)
    dr.rectangle((x + 36, y + 92, x + 42, y + 220), fill=SKIN2)


# ------------------------------------------------------------------ places
def place_for(ev: str, dev: str, k: int = 0) -> str:
    if dev == "satellite":
        return "space"
    if ev == "water":
        return "pool"
    if ev == "off":
        return "desk"
    if ev in ("drop", "crack") or dev == "car":
        return "street"
    if ev == "cold":
        return "snow"
    if ev == "hack":
        return "night"
    return ("desk", "city", "desk", "park")[k % 4]


def place(kind: str, rng) -> Image.Image:
    img = Image.new("RGB", (W, H), NIGHT)
    d = ImageDraw.Draw(img)
    ground = 332
    if kind in ("street", "park", "pool", "snow"):
        sky = {"snow": ((120, 150, 200), (220, 234, 250)), "street": ((64, 168, 220), (186, 236, 236))}.get(
            kind, ((58, 180, 214), (196, 242, 226)))
        dither(img, 0, 0, W, ground, *sky, bands=10)
        for _ in range(4):
            x, y = rng.randint(-10, W - 30), rng.randint(20, 130)
            for q in range(5):
                r = rng.randint(7, 13)
                d.ellipse((x + q * 11 - r, y - r * .7, x + q * 11 + r, y + r * .7), fill=WHITE)
            d.rectangle((x - 8, y + 3, x + 56, y + 9), fill=(214, 234, 246))
        for layer, (c, base) in enumerate((((62, 150, 118), 250), ((38, 116, 88), 285))):
            if kind == "snow":
                c = ((178, 200, 226), (206, 222, 242))[layer]
            for i in range(9):
                x, r = i * 36 + rng.randint(-10, 10), rng.randint(24, 40)
                d.ellipse((x - r, base - r, x + r, base + r), fill=c)
                d.arc((x - r + 3, base - r + 3, x + r - 3, base + r), 200, 290, fill=mix(c, WHITE, .3), width=3)
                for _ in range(14):
                    px, py = x + rng.randint(-r + 6, r - 6), base + rng.randint(-r // 2, r // 2)
                    d.rectangle((px, py, px + 2, py), fill=mix(c, INK, .22))
            d.rectangle((0, base, W, ground), fill=c)
        g = {"street": (70, 74, 92), "park": (70, 170, 90), "pool": (222, 206, 170), "snow": (236, 244, 255)}[kind]
        d.rectangle((0, ground, W, H), fill=g)
        if kind == "street":
            d.rectangle((0, ground - 10, W, ground), fill=(196, 198, 208))
            d.rectangle((0, ground - 2, W, ground + 1), fill=(120, 124, 144))
            speckle(img, 0, ground + 2, W, H, [(96, 100, 120), (50, 54, 70), (118, 122, 140), (40, 42, 58)], 1500, rng)
            for x in range(-10, W, 70):
                d.rectangle((x, 424, x + 40, 431), fill=CREAM)
        elif kind == "park":
            speckle(img, 0, ground, W, H, [(96, 200, 110), (48, 140, 72)], 900, rng)
        elif kind == "snow":
            speckle(img, 0, ground, W, H, [(206, 222, 244), WHITE], 700, rng)
        else:
            for y in range(ground, H, 20):
                d.line((0, y, W, y), fill=(188, 168, 130))
    elif kind in ("city", "night"):
        dither(img, 0, 0, W, ground, *(((22, 14, 54), (150, 60, 120)) if kind == "city" else ((8, 8, 24), (44, 20, 54))), bands=11)
        for _ in range(50):
            d.point((rng.randint(0, W), rng.randint(0, 170)), fill=WHITE)
        ball(d, 214, 66, 20, CREAM)
        for layer, c in enumerate(((40, 30, 84), (22, 20, 52))):
            x = -6
            while x < W:
                w, h = rng.randint(24, 46), rng.randint(70, 190) - layer * 40
                d.rectangle((x, ground - h, x + w, ground), fill=c)
                d.line((x, ground - h, x + w, ground - h), fill=mix(c, WHITE, .25))
                for wy in range(ground - h + 7, ground - 8, 10):
                    for wx in range(x + 5, x + w - 5, 8):
                        if rng.random() < .42:
                            d.rectangle((wx, wy, wx + 3, wy + 4), fill=rng.choice((GOLD, ORANGE, CYAN)) if layer else mix(GOLD, c, .55))
                x += w + rng.randint(0, 5)
        d.rectangle((0, ground, W, H), fill=(26, 22, 48))
        speckle(img, 0, ground, W, H, [(44, 38, 78), (18, 16, 36)], 700, rng)
    elif kind == "space":
        dither(img, 0, 0, W, H, (6, 6, 20), (24, 18, 64), bands=10)
        for _ in range(150):
            x, y = rng.randint(0, W), rng.randint(0, H)
            d.point((x, y), fill=rng.choice((WHITE, CYAN, GREY, CREAM)))
        d.ellipse((-90, 330, 360, 780), fill=(24, 60, 140))
        d.ellipse((-86, 334, 356, 776), fill=(40, 120, 220))
        for _ in range(16):
            x, y, r = rng.randint(0, W), rng.randint(360, 470), rng.randint(8, 24)
            d.ellipse((x - r * 1.6, y - r * .5, x + r, y + r * .6), fill=rng.choice((GREEN, DGREEN, WHITE)))
    else:  # desk in a room
        d.rectangle((0, 0, W, ground), fill=(58, 48, 96))
        for x in range(0, W, 18):
            d.line((x, 0, x, ground), fill=(66, 55, 108))
        box(d, 24, 58, 112, 168, (92, 66, 60))
        dither(img, 31, 65, 105, 161, (250, 140, 100), (255, 214, 140), bands=7)
        for i in range(4):
            h = rng.randint(20, 54)
            d.rectangle((33 + i * 18, 161 - h, 47 + i * 18, 161), fill=(120, 60, 100))
        d.rectangle((67, 65, 70, 161), fill=(92, 66, 60))
        d.rectangle((31, 111, 105, 114), fill=(92, 66, 60))
        d.rectangle((150, 122, 258, 128), fill=BROWN)
        x = 156
        while x < 242:
            w, h = rng.randint(6, 12), rng.randint(24, 42)
            box(d, x, 121 - h, x + w, 121, rng.choice((RED, BLUE, GREEN, GOLD, PINK, PURPLE)))
            x += w + 1
        box(d, 196, 196, 214, 212, ORANGE)
        for i in range(9):
            a = -math.pi / 2 + (i - 4) * .3
            d.line((205, 196, 205 + math.cos(a) * 24, 196 + math.sin(a) * 30), fill=GREEN if i % 2 else DGREEN, width=4)
        d.rectangle((192, 212, 262, 217), fill=BROWN)
        d.rectangle((0, ground, W, H), fill=(150, 92, 58))
        d.rectangle((0, ground, W, ground + 3), fill=(206, 140, 90))
        for y in range(ground + 16, H, 24):
            d.line((0, y, W, y), fill=(112, 66, 44))
            d.line((0, y + 1, W, y + 1), fill=(176, 112, 72))
        speckle(img, 0, ground + 4, W, H, [(128, 76, 48), (172, 108, 70)], 420, rng)
    return img


# ------------------------------------------------------------------ scenes
class Outside(Scene):
    def prepare(self):
        self.kind = place_for(self.ev, self.dev, self.seed)
        return place(self.kind, self.rng)

    def sprite(self, ev, t, angle=0):
        key = (ev, int(t * 8) % 40, int(angle) // 6)
        if key not in self.sprites:
            if len(self.sprites) > 60:
                self.sprites.clear()
            im = device(self.dev, ev, t)
            self.sprites[key] = im.rotate(key[2] * 6, Image.NEAREST, expand=True) if angle else im
        return self.sprites[key]

    def put(self, img, sp, x, y):
        sh = Image.new("RGBA", sp.size, INK + (0,))
        sh.putalpha(sp.getchannel("A").point(lambda a: 70 if a else 0))
        img.paste(sh, (int(x - sp.width / 2 + 5), int(y - sp.height / 2 + 6)), sh)
        img.paste(sp, (int(x - sp.width / 2), int(y - sp.height / 2)), sp)

    def draw(self, img, d, t, k):
        ev, cx, cy = self.ev, W // 2, 214
        self.anchor = (cx + 46, cy - 40)
        if ev in ("drop", "crack"):
            hit = min(.62, self.dur * .35)
            if t < hit:
                q = (t / hit) ** 2
                self.put(img, self.sprite("idle", t, 58 - 50 * q), cx, -40 + (cy + 36) * q)
                for i in range(6):
                    x = 60 + i * 30
                    d.line((x, 40 + i * 13 % 60, x, 90 + i * 17 % 60), fill=WHITE)
            else:
                u = t - hit
                b = abs(math.sin(min(u, .5) * 6.28)) * 16 * max(0, 1 - u * 2)
                self.put(img, self.sprite("crack", t, 8), cx, cy - b)
                for i in range(16):
                    a, v = i * .42 + .1, 60 + i * 9 % 50
                    x, y = cx + math.cos(a) * v * u * 1.5, cy + 104 - math.sin(a) * v * u + 90 * u * u
                    if u < 1.2:
                        d.rectangle((x, y, x + 2, y + 2), fill=(CYAN, WHITE, GREY)[i % 3])
                if u < .5:
                    for i in range(7):
                        ball(d, cx - 80 + i * 27, cy + 112 - u * 20, int(9 * (1 - u * 2)) + 1, (206, 206, 214))
        elif ev == "water":
            level, hit = 232, min(.7, self.dur * .3)
            q = min(1, t / hit)
            sink = 0 if t < hit else ease((t - hit) / 2.4) * 74
            y = -50 + (level - 36) * q * q + sink
            self.put(img, self.sprite("idle" if t < hit + 1.2 else "hack", t, 22 - 14 * q), cx + math.sin(t * 2) * 3, y)
            wat = Image.new("RGB", (W, H - level), (30, 130, 214))
            wd = ImageDraw.Draw(wat)
            for i in range(26):
                x, yy = (i * 61 + int(t * 16)) % (W + 40) - 20, (i * 37) % (H - level)
                wd.rectangle((x, yy, x + 18, yy + 1), fill=(70, 178, 240))
            for i in range(9):
                c = mix((30, 130, 214), (12, 44, 120), i / 9)
                wd.rectangle((0, 120 + i * 15, W, 135 + i * 15), fill=c)
            under = img.crop((0, level, W, H))
            img.paste(Image.blend(under, wat, .74), (0, level))
            for x in range(0, W, 3):
                yy = level + math.sin(x * .09 + t * 5) * 3 + math.sin(x * .21 - t * 3) * 2
                d.rectangle((x, yy - 2, x + 2, yy + 1), fill=WHITE)
                d.rectangle((x, yy + 2, x + 2, yy + 4), fill=CYAN)
            u = t - hit
            if 0 < u < 1.3:
                for i in range(34):
                    a = math.pi * (.12 + .76 * i / 33)
                    v = 120 + (i * 53) % 90
                    x, yy = cx + math.cos(a) * v * u, level - math.sin(a) * v * u * 1.35 + 210 * u * u
                    if yy < level:
                        ball(d, x, yy, 4 if i % 3 else 6, (120, 214, 255))
            if u > .3:
                for i in range(16):
                    q = (t * .6 + i / 16) % 1
                    ball(d, cx - 56 + (i * 41) % 112 + math.sin(q * 9 + i) * 4, y + 90 - q * (y + 90 - level), 1 + i % 4, (190, 236, 255))
            self.anchor = (cx + 40, level + 20)
        else:
            bob = math.sin(t * 2.6) * 3
            x = cx + (math.sin(t * 60) * 3 if ev == "vibrate" else 0)
            if ev == "heat":
                bob += math.sin(t * 40)
            if ev == "fast":
                for i in range(12):
                    yy, l = 70 + i * 23, 40 + i * 17 % 50
                    xx = W - ((t * 420 + i * 71) % (W + 90))
                    d.rectangle((xx, yy, xx + l, yy + 2), fill=(WHITE, CYAN)[i % 2])
            if ev == "signal":
                waves(d, cx, cy - 92, t, CYAN)
            grow = 1 + (.12 * ease(k) if ev == "grow" else 0)
            sp = self.sprite({"tap": "idle", "vibrate": "idle", "fast": "idle", "flow": "signal", "scan": "idle",
                              "block": "hack", "grow": "charge"}.get(ev, ev), t)
            if grow > 1.01:
                sp = sp.resize((int(sp.width * grow), sp.height), Image.NEAREST)
            self.put(img, sp, x, cy + bob)
            if ev == "tap":
                q = (t * 1.1) % 1
                press = 1 - abs(min(1, q * 2.4) * 2 - 1) if q < .42 else 0
                fx, fy = cx + 14, cy + 34 - press * 8 + bob
                if .2 < q < .75:
                    r = (q - .2) * 90
                    d.ellipse((fx - r, fy - r, fx + r, fy + r), outline=WHITE, width=2)
                hand(d, fx, fy)
            elif ev == "heat":
                for i in range(5):
                    flame(d, cx - 56 + i * 28, cy + 112, 15 + i * 7 % 9, t, i)
                smoke(d, cx + 20, cy - 96, t, n=6)
            elif ev == "charge":
                for i in range(6):
                    q = (t * .9 + i / 6) % 1
                    ball(d, cx, cy + 170 - q * 62, 3, GOLD)
                d.line((cx, cy + 108, cx, H), fill=INK, width=7)
                d.line((cx, cy + 108, cx, H), fill=WHITE, width=3)
                for i in range(5):
                    q = (t * 1.2 + i / 5) % 1
                    ball(d, cx, H - q * (H - cy - 108), 3, GOLD)
            elif ev == "cold":
                for i in range(46):
                    q = (t * .22 + i * .137) % 1
                    xx = (i * 47 + math.sin(t + i) * 9) % W
                    d.rectangle((xx, q * H, xx + 1 + i % 2, q * H + 1 + i % 2), fill=WHITE)
            elif ev in ("hack", "block"):
                for i in range(3):
                    if (int(t * 9) + i) % 3 == 0:
                        yy = self.rng.randint(cy - 90, cy + 90)
                        strip = img.crop((40, yy, 230, yy + 7))
                        img.paste(strip, (40 + self.rng.choice((-9, 9)), yy))
                ex, ey = 220, 100 + math.sin(t * 2) * 5
                d.ellipse((ex - 26, ey - 15, ex + 26, ey + 15), fill=INK)
                d.ellipse((ex - 23, ey - 12, ex + 23, ey + 12), fill=WHITE)
                look = math.sin(t * 1.7) * 7 - 5
                ball(d, ex + look, ey, 9, RED)
                d.ellipse((ex + look - 3, ey - 3, ex + look + 3, ey + 3), fill=INK)
            elif ev == "scan":
                yy = cy - 100 + (math.sin(t * 2.2) * .5 + .5) * 200
                d.rectangle((30, yy, 240, yy + 2), fill=GREEN)
                d.rectangle((30, yy - 3, 240, yy - 2), fill=mix(GREEN, NIGHT, .5))
            elif ev == "idle":
                for i in range(5):
                    q = (t * .7 + i * .21) % 1
                    x, y, r = (46, 214, 60, 226, 38)[i], (96, 120, 300, 280, 200)[i], int(6 * math.sin(q * math.pi))
                    d.line((x - r, y, x + r, y), fill=WHITE)
                    d.line((x, y - r, x, y + r), fill=WHITE)
