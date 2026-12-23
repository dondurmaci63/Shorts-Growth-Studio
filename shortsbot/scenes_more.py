"""More compositions (memory, signal, network, screen, camera, security, sound, other themes) and the table
of all of them."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools
from .scenes_alt import (SKINS, BatteryCity, BatteryGauge, BatteryTank, ChipCity, ChipIso, ChipSide, Exploded, Giant,
                         InHand, OnDesk, XRay, _Alt, effects)
from .scenes_device import hand

BLOOD = (214, 52, 62)


# ------------------------------------------------------------------ memory / storage
def _full(ev, k):
    return .9 if ev in ("slow", "block") else .25 + .7 * ease(min(1, k * 1.3))


class Shelves(_Alt):
    """Memory as a bookshelf filling up, one box after the other."""

    def draw(self, img, d, t, k):
        n = int(20 * _full(self.ev, k))
        d.rectangle((22, 92, 232, 330), fill=mix(BROWN, INK, .35), outline=INK, width=4)
        for row in range(4):
            y = 148 + row * 58
            d.rectangle((22, y, 232, y + 8), fill=BROWN, outline=INK)
            for col in range(5):
                i = row * 5 + col
                x = 32 + col * 40
                if i < n:
                    fly = 0 if i < n - 1 else max(0, 1 - (20 * _full(self.ev, k) % 1) * 2) * 60
                    box(d, x, y - 40 - fly, x + 30, y - 1 - fly, (self.pal.a, self.pal.b, self.pal.c, PINK)[i % 4])
                    d.rectangle((x + 7, y - 28 - fly, x + 23, y - 22 - fly), fill=WHITE)
        effects(d, self.ev, t, 127, 210, 90)
        self.anchor, self.anchor2 = (62, 130), (190, 306)


class Parking(_Alt):
    """Apps as cars on a parking lot seen from above; a full lot makes the next one wait."""

    def prepare(self):
        img = Image.new("RGB", (W, H), (52, 56, 74))
        d = ImageDraw.Draw(img)
        speckle(img, 0, 0, W, H, [(62, 66, 86), (44, 48, 64)], 1500, self.rng)
        for y in range(70, 372, 52):
            for x0 in (14, 176):
                d.line((x0, y, x0 + 80, y), fill=WHITE, width=2)
        for y in range(70, H, 34):
            d.rectangle((133, y, 137, y + 16), fill=GOLD)
        return img

    def draw(self, img, d, t, k):
        def car(x, y, c):
            for wx in (x - 24, x + 14):
                d.rectangle((wx, y - 18, wx + 12, y + 18), fill=INK)
            d.rounded_rectangle((x - 32, y - 15, x + 32, y + 15), 9, fill=c, outline=INK, width=2)
            d.rounded_rectangle((x - 13, y - 11, x + 15, y + 11), 4, fill=(150, 206, 240), outline=INK)
        cols = (self.pal.a, self.pal.b, self.pal.c, PINK, CYAN)
        n = int(12 * _full(self.ev, k))
        for i in range(n):
            car(54 if i % 2 == 0 else 216, 96 + (i // 2) * 52, cols[i % 5])
        if n >= 10:
            car(135, 372 - (t * 30 % 60 if self.ev not in ("slow", "block") else 0), RED)
            if int(t * 4) % 2:
                caption(d, 135, 52, "FULL", RED, 3)
        else:
            car(135, 380 - (t * 90) % 320, cols[n % 5])
        effects(d, self.ev, t, 135, 200, 90)
        self.anchor, self.anchor2 = (54, 96), (216, 252)


class Swap(_Alt):
    """Small fast memory above, large slow storage below: blocks ride a conveyor between them."""

    def draw(self, img, d, t, k):
        box(d, 62, 86, 208, 160, (40, 60, 120))
        d.ellipse((36, 254, 234, 292), fill=STEEL, outline=INK, width=3)
        d.rectangle((36, 273, 234, 326), fill=(120, 130, 160))
        d.ellipse((36, 308, 234, 346), fill=(120, 130, 160), outline=INK, width=3)
        d.ellipse((36, 254, 234, 292), fill=STEEL, outline=INK, width=3)
        for i in range(8):
            x, y = 74 + (i % 4) * 33, 98 + (i // 4) * 32
            if i < int(8 * _full(self.ev, k) + .5):
                box(d, x, y, x + 24, y + 22, (self.pal.a, self.pal.b, self.pal.c)[i % 3])
        for x, down in ((96, False), (174, True)):
            d.rectangle((x - 16, 162, x + 16, 262), fill=(30, 32, 48), outline=INK)
            for j in range(6):
                q = (t * (.25 if self.ev == "slow" else .8) + j / 6) % 1
                y = 164 + 90 * (q if down else 1 - q)
                d.line((x - 14, y, x + 14, y), fill=GREY, width=2)
                if j % 3 == 0:
                    box(d, x - 11, y - 14, x + 11, y, self.pal.a if down else self.pal.c)
        effects(d, self.ev, t, 135, 123, 66)
        self.anchor, self.anchor2 = (135, 100), (135, 300)


# ------------------------------------------------------------------ memory / storage (continued)
class Workbench(_Alt):
    """Memory as a small desk: every open app is a sheet on it, and a full desk pushes one off."""

    def draw(self, img, d, t, k):
        n = 2 + int(9 * _full(self.ev, k))
        for x in (44, 216):
            d.rectangle((x - 8, 250, x + 8, 360), fill=mix(BROWN, INK, .3), outline=INK)
        d.polygon([(46, 130), (224, 130), (256, 256), (14, 256)], fill=BROWN, outline=INK, width=3)
        for i in range(n):
            x, y = 52 + (i * 67) % 140, 140 + (i * 31) % 82
            box(d, x, y, x + 36, y + 30, (CREAM, self.pal.a, self.pal.b, self.pal.c)[i % 4])
            for j in range(3):
                d.line((x + 6, y + 8 + j * 7, x + 30, y + 8 + j * 7), fill=INK)
        if n >= 9:
            q = (t * .7) % 1
            box(d, 222 + 26 * q, 226 + 120 * q * q, 254 + 26 * q, 252 + 120 * q * q, RED)
        effects(d, self.ev, t, 135, 190, 90)
        self.anchor, self.anchor2 = (90, 150), (232, 260)


class CellStack(_Alt):
    """Storage cells stacked in layers; each one traps its charge and keeps it."""

    def draw(self, img, d, t, k):
        n = int(24 * _full(self.ev, k))
        for lay in range(4):
            y = 118 + lay * 62
            d.polygon([(34, y), (206, y), (240, y - 24), (68, y - 24)], fill=mix(self.pal.soft, WHITE, .2), outline=INK)
            d.rectangle((34, y, 206, y + 22), fill=(52, 60, 92), outline=INK)
            d.polygon([(206, y), (240, y - 24), (240, y - 2), (206, y + 22)], fill=(36, 42, 66), outline=INK)
            for col in range(6):
                x, i = 46 + col * 28, (3 - lay) * 6 + col
                ball(d, x + 16, y - 12, 9, GOLD if i < n else DGREY)
        q = (t * (.4 if self.ev == "slow" else 1.2)) % 1
        d.line((20, 70, 20, 340), fill=self.pal.a, width=3)
        ball(d, 20, 340 - 270 * q, 6, WHITE)
        effects(d, self.ev, t, 135, 200, 90)
        self.anchor, self.anchor2 = (100, 110), (130, 310)


# ------------------------------------------------------------------ wireless signal
class HouseWaves(_Alt):
    """A house cut open: waves leave the router, lose strength in the wall and reach a phone."""

    def draw(self, img, d, t, k):
        d.polygon([(6, 136), (135, 66), (264, 136)], fill=mix(RED, INK, .3), outline=INK)
        d.rectangle((14, 136, 256, 330), fill=CREAM, outline=INK, width=4)
        d.rectangle((126, 136, 146, 330), fill=(176, 88, 70), outline=INK, width=2)
        for y in range(148, 330, 16):
            d.line((126, y, 146, y), fill=INK)
        d.rectangle((0, 330, W, H), fill=self.pal.ground)
        blocked = self.ev in ("block", "off")
        for i in range(7):
            r = (t * (30 if self.ev == "slow" else 75) + i * 27) % 190
            if not (blocked and r > 80):
                d.arc((48 - r, 262 - r, 48 + r, 262 + r), -55, 30, fill=self.pal.a if r < 80 else self.pal.b,
                      width=4 if r < 80 else 2)
        box(d, 26, 268, 70, 284, DGREY)
        d.line((34, 268, 30, 244), fill=INK, width=3)
        d.line((62, 268, 66, 244), fill=INK, width=3)
        box(d, 200, 222, 232, 284, INK)
        d.rectangle((204, 228, 228, 276), fill=(30, 40, 70))
        for i in range(4):
            on = not blocked and int(t * 3) % 5 >= i
            d.rectangle((207 + i * 5, 262 - i * 6, 210 + i * 5, 268), fill=GREEN if on else GREY)
        effects(d, self.ev, t, 216, 250, 36)
        self.anchor, self.anchor2 = (48, 270), (136, 190)


class RadarMap(_Alt):
    """Seen from above: rings spread from a mast over streets and reach the phones."""

    def prepare(self):
        img = Image.new("RGB", (W, H), mix(self.pal.ground, INK, .35))
        d = ImageDraw.Draw(img)
        for y in range(-20, H, 64):
            for x in range(-12, W, 58):
                box(d, x, y, x + 40, y + 46, mix(self.pal.ground, self.pal.soft, self.rng.random() * .7))
        return img

    def draw(self, img, d, t, k):
        speed = {"slow": 30, "off": 0}.get(self.ev, 70)
        for i in range(4):
            r = (t * speed + i * 45) % 180 + 8
            d.ellipse((135 - r, 196 - r, 135 + r, 196 + r), outline=self.pal.a, width=3)
        ball(d, 135, 196, 14, WHITE)
        ball(d, 135, 196, 6, RED)
        for i, (x, y) in enumerate(((48, 110), (222, 150), (60, 300), (206, 290), (190, 76))):
            lit = abs((t * speed) % 45 - 20) < 14 or k > .6
            box(d, x - 9, y - 15, x + 9, y + 15, INK)
            d.rectangle((x - 6, y - 11, x + 6, y + 9), fill=GREEN if lit and self.ev not in ("block", "off") else DGREY)
            if self.ev in ("hack", "scan") and i == int(t * 2) % 5:
                d.ellipse((x - 20, y - 20, x + 20, y + 20), outline=RED, width=3)
        effects(d, self.ev, t, 135, 196, 60)
        self.anchor, self.anchor2 = (135, 196), (222, 150)


class Orbit(_Alt):
    """A satellite above the curve of the planet sends its beam down."""

    def draw(self, img, d, t, k):
        for i in range(30):
            d.point(((i * 97) % W, (i * 53) % 200), fill=WHITE)
        d.ellipse((-150, 270, 420, 840), fill=(40, 100, 180), outline=CYAN, width=4)
        for x, y, r in ((30, 340, 40), (170, 300, 30), (230, 370, 46)):
            d.ellipse((x - r, y - r // 2, x + r, y + r // 2), fill=(60, 150, 90))
        x, y = 70 + 130 * k, 110 + math.sin(t * 2) * 4
        d.polygon([(x, y + 8), (100, 290), (170, 290)], outline=mix(self.pal.a, INK, .2))
        for i in range(5):
            q = (t * .8 + i / 5) % 1
            yy = y + 12 + (282 - y) * q
            half = 4 + 30 * q
            d.arc((x + (135 - x) * q - half, yy - 8, x + (135 - x) * q + half, yy + 8), 20, 160, fill=self.pal.a, width=3)
        for side in (-1, 1):
            box(d, x + side * 16 - 14, y - 8, x + side * 16 + 14 + side * 8, y + 8, BLUE)
        box(d, x - 12, y - 14, x + 12, y + 14, STEEL)
        box(d, 122, 282, 148, 298, DGREY)
        effects(d, self.ev, t, int(x), int(y), 36)
        self.anchor, self.anchor2 = (int(x), int(y)), (135, 290)


# ------------------------------------------------------------------ wireless signal (continued)
class Hills(_Alt):
    """A mast on a hill; the signal jumps from the mast over the land to a phone, and buildings cast a shadow."""

    def draw(self, img, d, t, k):
        d.ellipse((-110, 190, 150, 420), fill=mix(self.pal.ground, self.pal.a, .3))
        d.rectangle((0, 300, W, H), fill=self.pal.ground)
        d.line((34, 214, 54, 92, 74, 214), fill=WHITE, width=4)
        for y in (128, 164):
            d.line((42, y + 30, 66, y), fill=WHITE, width=2)
        ball(d, 54, 90, 9, RED)
        box(d, 140, 214, 182, 300, mix(self.pal.soft, INK, .3))
        for i in range(12):
            d.rectangle((147 + i % 3 * 12, 224 + i // 3 * 18, 153 + i % 3 * 12, 234 + i // 3 * 18), fill=GOLD)
        box(d, 216, 244, 244, 300, INK)
        d.rectangle((220, 249, 240, 292), fill=(30, 40, 70))
        speed = {"slow": .2, "off": 0}.get(self.ev, .5)
        for i in range(5):
            q = (t * speed + i / 5) % 1
            x, y = 54 + 176 * q, 90 + 170 * q - math.sin(q * math.pi) * 90
            if self.ev not in ("block", "off") or q < .55:
                waves(d, x, y, t, self.pal.a, -20, 60, 2, 8)
                ball(d, x, y, 5, self.pal.b)
        effects(d, self.ev, t, 230, 268, 30)
        self.anchor, self.anchor2 = (54, 96), (228, 262)


class Scope(_Alt):
    """A slow and a fast wave hit the same wall: only the slow one gets through."""

    def draw(self, img, d, t, k):
        for y, freq, c, through in ((132, 24, self.pal.a, True), (268, 8, self.pal.b, False)):
            d.rounded_rectangle((8, y - 56, 262, y + 56), 12, fill=(10, 20, 34), outline=self.pal.soft, width=3)
            for x in range(8, 262, 32):
                d.line((x, y - 52, x, y + 52), fill=(24, 46, 66))
            end = 150 + 106 * ease(k * 1.5)
            for a, b, amp in ((14, min(end, 150), 36), (164, end, 30 if through else 6)):
                pts = [(x, y + amp * math.sin(x / freq * 2 - t * 9)) for x in range(int(a), int(b), 2)]
                if len(pts) > 1:
                    d.line(pts, fill=c, width=3)
            box(d, 148, y - 46, 164, y + 46, (176, 88, 70))
        effects(d, self.ev, t, 135, 200, 90)
        self.anchor, self.anchor2 = (156, 132), (156, 268)


# ------------------------------------------------------------------ network / internet
class Globe(_Alt):
    def draw(self, img, d, t, k):
        cx, cy, r = 135, 196, 104
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(36, 90, 170), outline=self.pal.a, width=3)
        for i in range(9):
            a = (i * .9 + t * .35) % math.tau
            x, y = cx + math.sin(a) * 76, cy + ((i * 47) % 130) - 66
            if math.cos(a) > 0:
                w = 26 * math.cos(a)
                d.ellipse((x - w, y - 12, x + w, y + 12), fill=(66, 160, 100))
        for i in (-52, 0, 52):
            d.arc((cx - r, cy + i - 16, cx + r, cy + i + 16), 0, 180, fill=mix((36, 90, 170), WHITE, .35))
        for i, (x0, y0, x1, y1) in enumerate(((60, 160, 200, 140), (80, 260, 190, 232), (110, 110, 214, 214))):
            mx, my = (x0 + x1) / 2, min(y0, y1) - 80
            pts = [((1 - q) ** 2 * x0 + 2 * q * (1 - q) * mx + q * q * x1,
                    (1 - q) ** 2 * y0 + 2 * q * (1 - q) * my + q * q * y1) for q in (j / 16 for j in range(17))]
            d.line(pts, fill=GOLD, width=2)
            p = pts[int((t * (.3 if self.ev == "slow" else .9) + i / 3) % 1 * 16)]
            box(d, p[0] - 6, p[1] - 4, p[0] + 6, p[1] + 4, WHITE)
            ball(d, x0, y0, 5, RED)
            ball(d, x1, y1, 5, RED)
        effects(d, self.ev, t, cx, cy, 90)
        self.anchor, self.anchor2 = (200, 140), (80, 260)


class ServerAisle(_Alt):
    """Down the aisle of a data centre: racks on both sides, lights running into the distance."""

    def prepare(self):
        img = Image.new("RGB", (W, H), (10, 12, 26))
        d = ImageDraw.Draw(img)
        d.polygon([(0, H), (112, 232), (158, 232), (W, H)], fill=(34, 40, 64))
        for i in range(7):
            q = 1 - .76 ** i
            x, top, bot = q * 130, 30 + q * 170, 440 - q * 220
            w = 46 * .76 ** i
            for x0 in (x, W - x - w):
                box(d, x0, top, x0 + w, bot, mix((52, 60, 92), INK, q * .6))
        return img

    def draw(self, img, d, t, k):
        for i in range(6):
            q = 1 - .76 ** i
            x, top, bot = q * 130, 30 + q * 170, 440 - q * 220
            w = 46 * .76 ** i
            for x0 in (x, W - x - w):
                for j in range(8):
                    y = top + (j + .5) * (bot - top) / 9
                    on = (i * 7 + j * 3 + int(t * (2 if self.ev == "slow" else 8))) % 5
                    d.rectangle((x0 + w * .2, y, x0 + w * .45, y + 2), fill=self.pal.a if on else DGREY)
        for i in range(5):
            q = (t * .6 + i / 5) % 1
            s = 3 + 16 * q * q
            y = 236 + 130 * q * q
            box(d, 135 - s, y - s * .6, 135 + s, y + s * .6, (self.pal.b, self.pal.c, GOLD)[i % 3])
        effects(d, self.ev, t, 135, 180, 60)
        self.anchor, self.anchor2 = (30, 150), (135, 300)


class Pipes(_Alt):
    """Packets take turns through pipes, from the sender at the top to the receiver at the bottom."""

    def draw(self, img, d, t, k):
        path = [(56, 108), (214, 108), (214, 178), (56, 178), (56, 248), (214, 248), (214, 314)]
        d.line(path, fill=INK, width=24, joint="curve")
        d.line(path, fill=mix(self.pal.soft, INK, .2), width=18, joint="curve")
        lens = [math.dist(a, b) for a, b in zip(path, path[1:])]
        for i in range(8):
            q = (t * (.08 if self.ev == "slow" else .22) + i / 8) % 1
            if self.ev in ("block", "off") and q > .45:
                continue
            rest = q * sum(lens)
            for (a, b), n in zip(zip(path, path[1:]), lens):
                if rest <= n:
                    x, y = a[0] + (b[0] - a[0]) * rest / n, a[1] + (b[1] - a[1]) * rest / n
                    box(d, x - 8, y - 7, x + 8, y + 7, (self.pal.a, self.pal.b, self.pal.c)[i % 3])
                    break
                rest -= n
        box(d, 22, 84, 66, 130, STEEL)
        box(d, 192, 300, 236, 344, STEEL)
        effects(d, self.ev, t, 135, 178, 70)
        self.anchor, self.anchor2 = (44, 106), (214, 322)


# ------------------------------------------------------------------ touch screen
class GlassLayers(_Alt):
    """A side cut through the screen: finger, glass, sensor grid, light."""

    def draw(self, img, d, t, k):
        press = max(0, math.sin(t * 3.4))
        dip = 8 * press
        for y, h, c in ((214, 22, (150, 214, 246)), (246, 12, (90, 60, 140)), (268, 30, (34, 40, 66)), (306, 20, STEEL)):
            d.polygon([(0, y), (100, y), (135, y + dip), (170, y), (W, y), (W, y + h), (170, y + h),
                       (135, y + h + dip), (100, y + h), (0, y + h)], fill=c, outline=INK)
        for i in range(13):
            x = 9 + i * 21
            near = max(0, 1 - abs(x - 135) / 60) * press
            ball(d, x, 252 + dip * near, 4, GOLD if near > .2 else self.pal.a)
            d.rectangle((x - 6, 278, x + 6, 290), fill=(RED, GREEN, BLUE)[i % 3])
            d.line((x, 276, x, 236), fill=mix((RED, GREEN, BLUE)[i % 3], INK, .4))
        hand(d, 135, 140 + 68 * press)
        if press > .8:
            waves(d, 135, 214, t, WHITE, 200, 340, 3, 18)
        effects(d, self.ev, t, 135, 250, 90)
        self.anchor, self.anchor2 = (60, 224), (200, 252)


class SubPixels(_Alt):
    """So close that single pixels show: red, green and blue bars."""

    def draw(self, img, d, t, k):
        z = 1 + .35 * ease(k)
        w, h = 54 * z, 62 * z
        for row in range(-3, 4):
            for col in range(-3, 4):
                x, y = 135 + col * w, 190 + row * h
                d.rectangle((x - w / 2 + 2, y - h / 2 + 2, x + w / 2 - 2, y + h / 2 - 2), fill=(10, 12, 20))
                wave = .55 + .45 * math.sin(t * 4 + col * .9 + row * .6)
                if self.ev == "off":
                    wave = .08
                for i, c in enumerate(((255, 60, 60), (60, 230, 90), (70, 130, 255))):
                    bx = x - w * .36 + i * w * .27
                    d.rectangle((bx, y - h * .36, bx + w * .18, y + h * .36),
                                fill=mix(INK, c, max(.12, wave if (i + col) % 3 else 1 - wave)))
        d.rounded_rectangle((16, 46, 66, 134), 9, fill=BLUE, outline=WHITE, width=3)  # where we are looking
        d.line((44, 88, 70, 150), fill=WHITE, width=2)
        d.line((52, 88, 214, 150), fill=WHITE, width=2)
        d.rectangle((40, 80, 52, 92), outline=GOLD, width=2)
        d.rectangle((70, 150, 214, 300), outline=WHITE, width=4)
        effects(d, self.ev, t, 135, 190, 70)
        self.anchor, self.anchor2 = (135, 190), (135 - int(w), 190 + int(h))


class TouchGrid(_Alt):
    """The sensor grid from above: the lines near the finger light up and tell the position."""

    def draw(self, img, d, t, k):
        d.rounded_rectangle((34, 72, 222, 356), 18, fill=(16, 22, 44), outline=STEEL, width=5)
        x = 128 + math.sin(t * 1.7) * 52
        y = 208 + math.sin(t * 1.1 + 1) * 80
        for gx in range(52, 214, 20):
            d.line((gx, 84, gx, 344), fill=GOLD if abs(gx - x) < 11 else mix(self.pal.a, INK, .55), width=2)
        for gy in range(92, 344, 20):
            d.line((44, gy, 212, gy), fill=GOLD if abs(gy - y) < 11 else mix(self.pal.b, INK, .55), width=2)
        for i in range(3):
            r = 8 + (t * 40 + i * 14) % 42
            d.ellipse((x - r, y - r, x + r, y + r), outline=WHITE, width=2)
        hand(d, int(x), int(y))
        effects(d, self.ev, t, 128, 208, 90)
        self.anchor, self.anchor2 = (int(x), int(y)), (60, 92)


# ------------------------------------------------------------------ camera
class LightPath(_Alt):
    """Side view: rays from a tree cross in the lens and draw it upside down on the sensor."""

    def draw(self, img, d, t, k):
        d.rectangle((30, 180, 38, 240), fill=BROWN, outline=INK)
        d.ellipse((12, 128, 58, 188), fill=GREEN, outline=INK, width=2)
        d.ellipse((124, 112, 148, 268), fill=(150, 214, 246), outline=INK, width=3)
        box(d, 226, 120, 252, 260, (60, 66, 98))
        for y0, y1, c in ((128, 232, GOLD), (190, 190, CYAN), (240, 144, PINK)):
            d.line((34, y0, 136, (y0 + y1) / 2 if y0 == y1 else 190 + (y0 - 190) * .4, 226, y1), fill=c, width=2)
            q = (t * .9) % 1
            x = 34 + 192 * q
            mid = 190 if y0 == y1 else 190 + (y0 - 190) * .4
            y = y0 + (mid - y0) * q / .53 if q < .53 else mid + (y1 - mid) * (q - .53) / .47
            ball(d, x, y, 5, c)
        if k > .25:
            d.rectangle((230, 148, 234, 196), fill=BROWN)
            d.ellipse((228, 190, 248, 232), fill=GREEN)
        effects(d, self.ev, t, 136, 190, 60)
        self.anchor, self.anchor2 = (136, 130), (238, 130)


class Bayer(_Alt):
    """The sensor from the front: tiny colour squares catch drops of light and fill up."""

    def draw(self, img, d, t, k):
        d.rectangle((24, 86, 228, 334), fill=GOLD, outline=INK, width=4)
        for row in range(6):
            for col in range(5):
                x, y = 34 + col * 38, 96 + row * 38
                c = ((RED, GREEN), (GREEN, BLUE))[row % 2][col % 2]
                d.rectangle((x, y, x + 34, y + 34), fill=mix(c, INK, .7), outline=INK)
                lv = min(1, k * 1.5 * (.5 + ((col * 7 + row * 5) % 9) / 10))
                if self.ev not in ("off", "block"):
                    d.rectangle((x + 3, y + 31 - 28 * lv, x + 31, y + 31), fill=c)
        for i in range(10):
            q = (t * 1.3 + i * .37) % 1
            x = 40 + (i * 71) % 180
            d.line((x, 40 + 280 * q, x, 56 + 280 * q), fill=WHITE, width=2)
        effects(d, self.ev, t, 126, 210, 90)
        self.anchor, self.anchor2 = (88, 130), (164, 244)


class Aperture(_Alt):
    """The front of the lens: blades open and close around the light."""

    def draw(self, img, d, t, k):
        for r, c in ((112, DGREY), (100, INK), (92, STEEL), (86, (30, 36, 60))):
            d.ellipse((135 - r, 192 - r, 135 + r, 192 + r), fill=c)
        hole = 22 + 40 * (.5 + .5 * math.sin(t * 2.2))
        d.ellipse((135 - hole, 192 - hole, 135 + hole, 192 + hole), fill=self.pal.a)
        for i in range(6):
            a = i * math.tau / 6 + t * .3
            p0 = (135 + math.cos(a) * hole, 192 + math.sin(a) * hole)
            p1 = (135 + math.cos(a + 1.05) * hole, 192 + math.sin(a + 1.05) * hole)
            out = (135 + math.cos(a + 1.5) * 86, 192 + math.sin(a + 1.5) * 86)
            d.polygon([p0, p1, out], fill=(70, 76, 104), outline=INK)
        d.arc((60, 117, 210, 267), 200, 260, fill=WHITE, width=5)
        if t % 2 < .12:
            d.ellipse((135 - hole, 192 - hole, 135 + hole, 192 + hole), fill=WHITE)
        effects(d, self.ev, t, 135, 192, 96)
        self.anchor, self.anchor2 = (135, 192), (200, 262)


# ------------------------------------------------------------------ encryption / security
class Cipher(_Alt):
    """A message goes through a key and comes out scrambled; only the other key turns it back."""

    def draw(self, img, d, t, k):
        def card(y, s, c):
            box(d, 30, y, 224, y + 38, c)
            text(d, 127 - text_w(s, 3) / 2, y + 9, s, INK, 3, None)
        plain_ = "HELLO BOB"
        rng = random.Random(int(t * 9))
        mixed = "".join(c if i > k * 14 or c == " " else rng.choice("#%&?@XZ7Q") for i, c in enumerate(plain_))
        card(84, plain_, CREAM)
        card(196, mixed, self.pal.a)
        card(306, plain_ if k > .65 else "?????????", CREAM)
        for y in (136, 248):
            q = (t * 1.2) % 1
            d.line((127, y, 127, y + 46), fill=WHITE, width=4)
            d.polygon([(118, y + 42), (136, y + 42), (127, y + 56)], fill=WHITE)
            d.ellipse((164, y + 8, 188, y + 32), outline=GOLD, width=6)
            d.line((188, y + 20, 222, y + 20), fill=GOLD, width=6)
            d.line((216, y + 20, 216, y + 32), fill=GOLD, width=5)
            ball(d, 127, y + 46 * q, 6, GOLD)
        effects(d, self.ev, t, 127, 215, 90)
        self.anchor, self.anchor2 = (50, 84), (50, 215)


class Vault(_Alt):
    def draw(self, img, d, t, k):
        d.rounded_rectangle((28, 86, 228, 316), 20, fill=(90, 98, 128), outline=INK, width=5)
        for x in (48, 208):
            for y in (106, 296):
                ball(d, x, y, 7, STEEL)
        d.ellipse((54, 126, 202, 274), fill=STEEL, outline=INK, width=4)
        a = ease(min(1, k * 1.4)) * 7
        for i in range(6):
            q = a + i * math.tau / 6
            x, y = 128 + math.cos(q) * 56, 200 + math.sin(q) * 56
            d.line((128, 200, x, y), fill=DGREY, width=9)
            ball(d, x, y, 9, self.pal.a)
        ball(d, 128, 200, 18, DGREY)
        ok = self.ev not in ("hack", "crack")
        ball(d, 208, 200, 9, GREEN if ok and k > .7 else RED if int(t * 5) % 2 else GOLD)
        for i in range(8):
            caption(d, 40 + i * 25, 330 + int(math.sin(t * 4 + i) * 4), "*" if i < k * 10 else "-", GOLD, 2)
        effects(d, self.ev, t, 128, 200, 90)
        self.anchor, self.anchor2 = (128, 144), (208, 200)


class Shield(_Alt):
    """Attackers fly at a shield around the data and bounce off."""

    def draw(self, img, d, t, k):
        pts = [(135, 110), (206, 138), (196, 232), (135, 288), (74, 232), (64, 138)]
        d.polygon(pts, fill=mix(self.pal.a, INK, .45), outline=WHITE, width=4)
        box(d, 108, 176, 162, 224, CREAM)
        d.arc((116, 150, 154, 196), 180, 360, fill=CREAM, width=8)
        d.ellipse((129, 190, 141, 202), fill=INK)
        d.rectangle((133, 198, 137, 214), fill=INK)
        for i in range(5):
            a = i * 1.26 + .4
            q = (t * .8 + i * .21) % 1
            r = 190 - 95 * (1 - abs(q * 2 - 1))
            x, y = 135 + math.cos(a) * r, 196 + math.sin(a) * r
            ball(d, x, y, 12, RED)
            for e in (-4, 4):
                d.rectangle((x + e - 2, y - 3, x + e + 1, y), fill=WHITE)
            if abs(q - .5) < .08:
                waves(d, x, y, t, GOLD, 0, 360, 2, 8)
        effects(d, "idle" if self.ev == "hack" else self.ev, t, 135, 196, 70)
        self.anchor, self.anchor2 = (135, 130), (135, 224)


# ------------------------------------------------------------------ sound
class AntiNoise(_Alt):
    """A noise wave and its mirror image add up to silence."""

    def draw(self, img, d, t, k):
        gain = ease(min(1, max(0, k * 2 - .4)))

        def wave(y, amp, c):
            pts = [(x, y + amp * (math.sin(x / 13 - t * 9) + .4 * math.sin(x / 5 - t * 14))) for x in range(10, 262, 3)]
            d.line(pts, fill=INK, width=7)
            d.line(pts, fill=c, width=3)
        for y in (108, 196, 290):
            d.rounded_rectangle((8, y - 38, 262, y + 38), 10, fill=mix(self.pal.top, INK, .5), outline=self.pal.soft)
        wave(108, 20, RED)
        wave(196, -20 * gain, CYAN)
        wave(290, 20 * (1 - gain), GREEN)
        caption(d, 135, 144, "+", WHITE, 2)
        caption(d, 135, 236, "=", WHITE, 2)
        self.anchor, self.anchor2 = (60, 108), (60, 196)


class EarCut(_Alt):
    """An earbud in an ear canal: outside noise meets the answer of the speaker."""

    def draw(self, img, d, t, k):
        d.rectangle((150, 96, W, 310), fill=SKINS, outline=INK, width=3)
        d.polygon([(150, 168), (246, 190), (246, 216), (150, 238)], fill=(150, 70, 70), outline=INK)
        d.ellipse((238, 180, 258, 228), fill=PINK, outline=INK, width=2)
        d.rounded_rectangle((98, 164, 172, 242), 24, fill=WHITE, outline=INK, width=3)
        d.rounded_rectangle((108, 232, 128, 316), 9, fill=WHITE, outline=INK, width=3)
        ball(d, 114, 203, 8, DGREY)
        for i in range(4):
            r = (t * 70 + i * 24) % 92
            d.arc((8 + r - 40, 163, 8 + r + 40, 243), -50, 50, fill=RED, width=3)
            r2 = (t * 40 + i * 20) % 62
            d.arc((160 + r2 - 30, 180, 160 + r2 + 14, 226), -55, 55, fill=CYAN if k > .3 else GREY, width=3)
        effects(d, self.ev, t, 135, 203, 60)
        self.anchor, self.anchor2 = (114, 203), (232, 204)


# ------------------------------------------------------------------ other themes
class VesselHeadOn(_Alt):
    """Looking down the tube of a vessel: cells come towards the viewer."""

    def draw(self, img, d, t, k):
        for r, c in ((150, (232, 120, 120)), (128, (150, 30, 52)), (86, (128, 22, 44)), (48, (100, 14, 34)), (18, (60, 6, 22))):
            d.ellipse((135 - r, 190 - r, 135 + r, 190 + r), fill=c, outline=INK, width=3)
        speed = {"slow": .15, "off": 0, "fast": 1, "block": .1}.get(self.ev, .4)
        clot = self.dev == "clot"
        for i in range(24):
            q = (t * speed + i / 24) % 1
            a, r = i * 2.4, 14 + 110 * q * q
            x, y, s = 135 + math.cos(a) * r, 190 + math.sin(a) * r, 3 + 15 * q * q
            white = self.dev == "white" and i % 8 == 0
            d.ellipse((x - s, y - s * .7, x + s, y + s * .7), fill=WHITE if white else BLOOD, outline=INK)
            d.ellipse((x - s * .4, y - s * .3, x + s * .4, y + s * .3), fill=(170, 150, 220) if white else mix(BLOOD, INK, .35))
        if clot:
            for i in range(int(40 * ease(k * 1.3))):
                a = 3.9 + (i % 10) * .17
                r = 122 - (i // 10) * 13
                ball(d, 135 + math.cos(a) * r, 190 + math.sin(a) * r, 7, (255, 222, 150))
        self.anchor, self.anchor2 = ((70, 108) if clot else (190, 220)), (40, 250)


class CrowdAbove(_Alt):
    """The column seen from the air, marching along a road."""

    def draw(self, img, d, t, k):
        d.rectangle((0, 0, W, H), fill=mix(self.pal.ground, (90, 130, 60), .5))
        for i in range(34):
            x, y = (i * 83) % W, (i * 131) % H
            if not 60 < x < 210:
                ball(d, x, y, 7 + i % 5, (46, 96, 52))
        d.rectangle((66, 0, 204, H), fill=(196, 160, 108), outline=INK)
        army = self.dev != "workers"
        speed = {"off": 0, "block": 0, "slow": 10, "fast": 55}.get(self.ev, 24)
        for i in range(48):
            x = 84 + (i % 5) * 25
            y = ((i // 5) * 34 - t * speed) % 408 - 12
            ball(d, x, y, 8, (self.pal.a, self.pal.b)[(i // 5) % 2])
            ball(d, x, y - 2, 5, STEEL if army else SKINS)
            if army:
                d.line((x + 7, y - 14, x + 7, y + 6), fill=BROWN, width=2)
            else:
                box(d, x - 6, y - 14, x + 6, y - 6, BROWN)
        self.anchor, self.anchor2 = (135, 130), (109, 290)


ALTS = {
    "outside": (InHand, OnDesk, Exploded, XRay, Giant),
    "board": (ChipIso, ChipSide, ChipCity),
    "battery": (BatteryTank, BatteryGauge, BatteryCity),
    "memory": (Shelves, Parking, Swap, Workbench, CellStack),
    "signal": (HouseWaves, RadarMap, Orbit, Hills, Scope),
    "network": (Globe, ServerAisle, Pipes),
    "screen": (GlassLayers, SubPixels, TouchGrid),
    "lens": (LightPath, Bayer, Aperture),
    "lock": (Cipher, Vault, Shield),
    "motor": (AntiNoise, EarCut),
    "blood": (VesselHeadOn,),
    "crowd": (CrowdAbove,),
}
