"""Second, third and fourth compositions of the scenes that come back most often: the same subject from
another viewpoint or as another picture, so one video does not look like the last one."""

from __future__ import annotations

from PIL import ImageChops, ImageFilter

from .pixelkit import *  # noqa: F403 - drawing tools
from .scenes_device import device

SKINS = (224, 164, 124)


def effects(d, ev, t, x, y, r):
    """What happens to the subject at (x, y), seen in every composition."""
    if ev == "heat":
        for i in range(5):
            flame(d, x - r + i * r // 2, y + r * .7, 12, t, i)
    elif ev == "water":
        for i in range(9):
            q = (t * .8 + i * .13) % 1
            px, py = x - r + (i * 37) % (2 * r), y - r - 30 + q * (r * 1.6)
            d.ellipse((px - 3, py - 6, px + 3, py + 4), fill=(96, 196, 255), outline=INK)
    elif ev in ("crack", "drop") and t > .4:
        for i in range(6):
            a = i * 1.1 + .3
            d.line((x, y, x + math.cos(a) * r * .5, y + math.sin(a) * r * .5,
                    x + math.cos(a + .25) * r, y + math.sin(a + .25) * r), fill=WHITE, width=2)
    elif ev == "cold":
        for i in range(14):
            px, py = (i * 67) % W, (i * 41 + t * 30) % 330
            d.line((px - 4, py, px + 4, py), fill=WHITE)
            d.line((px, py - 4, px, py + 4), fill=WHITE)
    elif ev == "charge":
        for i in range(3):
            if int(t * 8 + i) % 3:
                bolt(d, x - r - 20, y - 30 + i * 30, x - r + 8, y - 10 + i * 24, random.Random(int(t * 12) + i), GOLD, 2)
    elif ev in ("hack", "block", "off"):
        a = 10 + int(math.sin(t * 6) * 2)
        d.line((x + r - a, y - r - a, x + r + a, y - r + a), fill=RED, width=5)
        d.line((x + r - a, y - r + a, x + r + a, y - r - a), fill=RED, width=5)


class _Alt(Scene):
    """A backdrop of the video's own colours, then a floor or nothing."""

    def sprite(self, scale, angle=0, ev=None, t=0.0):
        key = (scale, angle, ev or self.ev, int(t * 8) % 40)
        if key not in self.sprites:
            if len(self.sprites) > 48:
                self.sprites.clear()
            im = device(self.dev or "phone", ev or self.ev, t)
            im = im.resize((int(im.width * scale), int(im.height * scale)), Image.NEAREST)
            self.sprites[key] = im.rotate(angle, Image.NEAREST, expand=True) if angle else im
        return self.sprites[key]

    def put(self, img, sp, x, y):
        img.paste(sp, (int(x - sp.width / 2), int(y - sp.height / 2)), sp)


# ------------------------------------------------------------------ the device from outside
class InHand(_Alt):
    def draw(self, img, d, t, k):
        dx, dy = self.off(t, 4)
        x, y = 135 + dx, 188 + dy
        d.rounded_rectangle((x - 78, y + 30, x + 80, y + 190), 40, fill=SKINS, outline=INK, width=3)
        self.put(img, self.sprite(1.35, t=t), x, y)
        for i in range(4):
            d.rounded_rectangle((x + 58, y - 12 + i * 34, x + 92, y + 16 + i * 34), 12, fill=SKINS, outline=INK, width=3)
        d.rounded_rectangle((x - 98, y + 34, x - 52, y + 76), 18, fill=SKINS, outline=INK, width=3)
        effects(d, self.ev, t, x, y, 84)
        self.anchor, self.anchor2 = (x + 20, y - 80), (x - 40, y + 80)


class OnDesk(_Alt):
    """Seen from above: the device lies on a desk next to a cup and a notebook."""

    def prepare(self):
        img = Image.new("RGB", (W, H), mix(BROWN, self.pal.ground, .25))
        d = ImageDraw.Draw(img)
        for y in range(0, H, 36):
            d.line((0, y, W, y), fill=mix(BROWN, INK, .4), width=2)
        for i in range(60):
            x, y = self.rng.randint(0, W - 30), self.rng.randint(0, H - 2)
            d.line((x, y, x + self.rng.randint(8, 30), y), fill=mix(BROWN, WHITE, .12))
        d.ellipse((18, 62, 96, 140), fill=self.pal.a, outline=INK, width=3)
        d.ellipse((30, 74, 84, 128), fill=(86, 50, 34), outline=INK, width=2)
        d.rectangle((182, 250, 262, 362), fill=CREAM, outline=INK, width=3)
        for y in range(264, 356, 12):
            d.line((190, y, 252, y), fill=mix(CREAM, self.pal.b, .6), width=2)
        d.line((158, 260, 186, 372), fill=INK, width=9)
        d.line((158, 260, 186, 372), fill=self.pal.c, width=5)
        return img

    def draw(self, img, d, t, k):
        x, y = 128, 204
        sp = self.sprite(1.15, -14 if self.seed % 2 else 16, t=t)
        d.ellipse((x - 70, y - 50, x + 90, y + 120), fill=mix(BROWN, INK, .3))
        self.put(img, sp, x, y)
        for i in range(4):
            q = (t * .5 + i / 4) % 1
            d.arc((44 + i % 2 * 8, 96 - q * 56, 68 + i % 2 * 8, 114 - q * 56), 100, 260, fill=WHITE, width=2)
        effects(d, self.ev, t, x, y, 80)
        self.anchor, self.anchor2 = (x + 24, y - 60), (222, 300)


class Exploded(_Alt):
    """The device taken apart: screen, board, battery and back float above each other."""

    def draw(self, img, d, t, k):
        gap = 30 + 34 * ease(min(1, k * 2)) + math.sin(t * 2) * 3

        def slab(y, col):
            pts = [(135, y - 36), (222, y), (135, y + 36), (48, y)]
            d.polygon([(px, py + 8) for px, py in pts], fill=mix(col, INK, .5), outline=INK)
            d.polygon(pts, fill=col, outline=INK)
        ys = [190 + (i - 1.5) * gap for i in range(4)]
        for i in (3, 2, 1, 0):
            y = ys[i]
            d.line((48, y, 48, y + gap), fill=self.pal.ink)
            d.line((222, y, 222, y + gap), fill=self.pal.ink)
            slab(y, ((60, 90, 200), (30, 120, 90), (80, 86, 110), STEEL)[i])
            if i == 0:
                for j in range(12):
                    cx, cy = 135 + (j % 4 - j // 4) * 20 - 10, y - 26 + (j % 4 + j // 4) * 9
                    d.rectangle((cx - 4, cy - 3, cx + 4, cy + 3), fill=(PINK, GOLD, CYAN)[j % 3])
            elif i == 1:
                for cx, cy, s in ((135, y - 4, 18), (96, y, 9), (174, y + 2, 9), (138, y + 22, 7)):
                    d.rectangle((cx - s, cy - s // 2, cx + s, cy + s // 2), fill=DGREY, outline=GOLD)
            elif i == 2:
                d.polygon([(135, y - 22), (188, y), (135, y + 22), (82, y)], fill=(160, 170, 200), outline=INK)
                caption(d, 135, y - 6, "+ -", GOLD, 1)
        focus = ys[2 if self.ev in ("charge", "slow", "cold") else 0 if self.ev in ("tap", "crack") else 1]
        effects(d, self.ev, t, 135, int(focus), 66)
        self.anchor, self.anchor2 = (175, int(ys[1])), (100, int(ys[2]))


class XRay(_Alt):
    """An X-ray picture: the outline of the device with what hides inside glowing."""

    def prepare(self):
        img = Image.new("RGB", (W, H), (6, 14, 30))
        d = ImageDraw.Draw(img)
        for x in range(0, W, 18):
            d.line((x, 0, x, H), fill=(14, 34, 56))
        for y in range(0, H, 18):
            d.line((0, y, W, y), fill=(14, 34, 56))
        return img

    def draw(self, img, d, t, k):
        sp = self.sprite(1.45, ev="idle")
        edge = sp.getchannel("A").point(lambda a: 255 if a else 0)
        x0, y0 = 135 - sp.width // 2, 188 - sp.height // 2
        img.paste(mix(self.pal.a, (6, 14, 30), .5), (x0, y0), edge)
        img.paste(sp.convert("L").point(lambda v: v // 3 + 60).convert("RGB"), (x0, y0),
                  edge.point(lambda a: a // 3))  # what is on the outside shows faintly
        img.paste(WHITE, (x0, y0), ImageChops.difference(edge, edge.filter(ImageFilter.MinFilter(7))))
        lit = (int(t * 6) % 5)
        for i, (x, y, w, h) in enumerate(((135, 130, 30, 20), (135, 196, 44, 38), (112, 256, 14, 14), (160, 256, 14, 14))):
            c = GOLD if i == lit else CYAN
            d.line((x, y + h // 2, 135, 278), fill=c, width=2)
            d.rectangle((x - w // 2, y - h // 2, x + w // 2, y + h // 2), fill=mix(c, INK, .25), outline=WHITE, width=2)
            for px in range(x - w // 2 + 3, x + w // 2 - 2, 7):
                d.line((px, y - h // 2 - 5, px, y - h // 2), fill=c, width=2)
                d.line((px, y + h // 2, px, y + h // 2 + 5), fill=c, width=2)
        yy = 96 + (t * 90) % 190
        d.rectangle((60, yy, 210, yy + 2), fill=WHITE)
        effects(d, self.ev, t, 135, 190, 70)
        self.anchor, self.anchor2 = (150, 130), (150, 196)


class Giant(_Alt):
    """The device as tall as a tower in a landscape, tiny people around it."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.ellipse((-90, 268, 200, 420), fill=mix(self.pal.ground, self.pal.a, .25))
        d.ellipse((90, 280, 380, 430), fill=self.pal.ground)
        d.rectangle((0, 330, W, H), fill=self.pal.ground)
        return img

    def draw(self, img, d, t, k):
        dy = self.off(t, 3)[1]
        self.put(img, self.sprite(1.3, t=t), 135, 196 + dy)
        for i in range(7):
            x = (i * 43 + t * (14 if i % 2 else -11)) % 290 - 10
            y = 318 + (i % 3) * 7
            step = 3 if int(t * 7 + i) % 2 else -3
            d.line((x, y - 7, x - step, y), fill=INK, width=2)
            d.line((x, y - 7, x + step, y), fill=INK, width=2)
            d.rectangle((x - 3, y - 18, x + 3, y - 7), fill=(self.pal.b, self.pal.c, WHITE)[i % 3], outline=INK)
            d.ellipse((x - 4, y - 26, x + 4, y - 18), fill=SKINS, outline=INK)
        effects(d, self.ev, t, 135, 196, 80)
        self.anchor, self.anchor2 = (160, 130), (100, 314)


# ------------------------------------------------------------------ circuit board / processor
class ChipIso(_Alt):
    """One processor in three-quarter view, data running on the lanes around it."""

    def draw(self, img, d, t, k):
        hot = self.ev in ("heat", "slow")
        top = mix(self.pal.b, RED, ease(k)) if hot else self.pal.b
        d.polygon([(135, 108), (268, 190), (135, 272), (2, 190)], fill=mix(self.pal.ground, INK, .3), outline=INK)
        for i in range(-3, 4):
            for sx in (-1, 1):
                a, b = (135 + sx * 40 + i * 13, 190 + i * 8 * sx), (135 + sx * 104 + i * 13, 190 + i * 8 * sx - 40)
                d.line((a, b), fill=self.pal.a, width=2)
                q = (t * (.3 if self.ev == "slow" else 1) + i * .21) % 1
                ball(d, a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, 3, GOLD)
        for y, c in ((200, DGREY), (182, top)):
            d.polygon([(135, y - 46), (209, y), (135, y + 46), (61, y)], fill=c, outline=INK)
            d.polygon([(61, y), (135, y + 46), (135, y + 60), (61, y + 14)], fill=mix(c, INK, .4), outline=INK)
            d.polygon([(209, y), (135, y + 46), (135, y + 60), (209, y + 14)], fill=mix(c, INK, .6), outline=INK)
        for i in range(9):
            x, y = 135 + (i % 3 - i // 3) * 20, 160 + (i % 3 + i // 3) * 11
            on = int(t * (2 if self.ev == "slow" else 7) + i * 2) % 4 == 0
            d.polygon([(x, y - 8), (x + 14, y), (x, y + 8), (x - 14, y)], fill=WHITE if on else mix(top, INK, .35))
        effects(d, self.ev, t, 135, 180, 70)
        self.anchor, self.anchor2 = (150, 164), (56, 214)


class ChipSide(_Alt):
    """A cut through the processor: fan, heat sink, silicon and the board layers."""

    def draw(self, img, d, t, k):
        for i, (y, h, c) in enumerate(((286, 16, (40, 110, 80)), (302, 10, GOLD), (312, 22, (30, 82, 62)))):
            d.rectangle((0, y, W, y + h), fill=c, outline=INK)
        for x in range(64, 214, 20):
            ball(d, x, 279, 7, STEEL)
        hot = mix(self.pal.a, RED, ease(k) if self.ev in ("heat", "slow") else .2)
        d.rectangle((54, 244, 216, 272), fill=(70, 76, 104), outline=INK, width=2)
        for i in range(9):
            d.rectangle((66 + i * 16, 250, 76 + i * 16, 266), fill=hot if int(t * 5 + i) % 3 else GOLD)
        d.rectangle((60, 232, 210, 244), fill=STEEL, outline=INK)
        for x in range(64, 208, 18):
            d.rectangle((x, 154, x + 9, 232), fill=(176, 186, 208), outline=INK)
        a = t * (2 if self.ev in ("off", "slow") else 9)
        for i in range(4):
            x = 135 + math.cos(a + i * math.pi / 2) * 66
            d.line((135, 128, x, 128 + math.sin(a + i * math.pi / 2) * 8), fill=self.pal.c, width=9)
        ball(d, 135, 128, 9, DGREY)
        for i in range(5):
            q = (t * .7 + i / 5) % 1
            d.arc((70 + i * 28, 226 - q * 130, 92 + i * 28, 248 - q * 130), 200, 340, fill=hot, width=3)
        effects(d, self.ev, t, 135, 250, 70)
        self.anchor, self.anchor2 = (135, 258), (168, 190)


class ChipCity(_Alt):
    """The processor as a town: tiny workers carry bits between the building blocks."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        for x in range(20, 252, 22):  # the town stands on a processor: its pins stick out all around
            d.rectangle((x, 196, x + 10, 214), fill=GOLD, outline=INK)
            d.rectangle((x, 338, x + 10, 356), fill=GOLD, outline=INK)
        for y in range(218, 336, 22):
            d.rectangle((0, y, 14, y + 10), fill=GOLD, outline=INK)
            d.rectangle((256, y, W, y + 10), fill=GOLD, outline=INK)
        d.rectangle((10, 210, 260, 342), fill=(52, 58, 84), outline=WHITE, width=2)
        for y in (232, 292):
            d.rectangle((12, y, 258, y + 20), fill=(30, 34, 52))
        for x, w, h in ((12, 58, 96), (84, 46, 132), (144, 62, 80), (216, 44, 112)):
            box(d, x, 214 - h, x + w, 214, mix(self.pal.soft, INK, .25))
            for yy in range(222 - h, 206, 14):
                for xx in range(x + 6, x + w - 8, 12):
                    d.rectangle((xx, yy, xx + 5, yy + 6), fill=GOLD if self.rng.random() < .5 else INK)
        return img

    def draw(self, img, d, t, k):
        speed = {"slow": 14, "off": 0, "block": 0, "fast": 90, "heat": 70}.get(self.ev, 36)
        for i in range(8):
            row = i % 2
            x = (i * 41 + t * speed * (1 if row else -1)) % 300 - 15
            y = 250 + row * 60
            step = 4 if int(t * 8 + i) % 2 else -4
            d.line((x, y - 8, x - step, y), fill=WHITE, width=3)
            d.line((x, y - 8, x + step, y), fill=WHITE, width=3)
            d.rectangle((x - 5, y - 22, x + 5, y - 8), fill=self.pal.a, outline=INK)
            d.ellipse((x - 5, y - 32, x + 5, y - 22), fill=SKINS, outline=INK)
            box(d, x - 8, y - 46, x + 8, y - 33, (CYAN, PINK, GOLD)[i % 3])
        effects(d, self.ev, t, 120, 130, 80)
        self.anchor, self.anchor2 = (107, 100), (175, 150)


# ------------------------------------------------------------------ battery
def _level(ev, k):
    if ev == "charge":
        return .15 + .8 * ease(k)
    return .85 - (.7 if ev in ("slow", "fast", "heat") else .45) * ease(k)


class BatteryTank(_Alt):
    """The charge as liquid in a tank; apps drink it through straws."""

    def draw(self, img, d, t, k):
        lv = _level(self.ev, k)
        d.rectangle((64, 110, 112, 126), fill=STEEL, outline=INK)
        d.rounded_rectangle((28, 124, 150, 326), 14, fill=(30, 36, 60), outline=WHITE, width=4)
        y = 320 - 190 * lv
        col = GREEN if lv > .45 else GOLD if lv > .25 else RED
        wave = [(x, y + math.sin(x / 11 + t * 5) * 3) for x in range(34, 146, 8)] + [(144, y), (144, 320), (34, 320)]
        d.polygon(wave, fill=col)
        for i in range(8):
            d.ellipse((44 + i * 13, 316 - (t * 30 + i * 37) % max(8, 316 - y), 48 + i * 13,
                       320 - (t * 30 + i * 37) % max(8, 316 - y)), outline=WHITE)
        for i in range(3):
            ay = 130 + i * 70
            d.line((146, ay + 62, 190, ay + 62, 210, ay + 26), fill=WHITE, width=5)
            q = (t * (1.6 if self.ev in ("fast", "heat", "slow") else .9) + i * .3) % 1
            ball(d, 146 + 44 * min(1, q * 1.6), ay + 62 - 36 * max(0, q * 2.6 - 1.6), 4, col)
            box(d, 196, ay - 10, 240, ay + 30, (self.pal.a, self.pal.b, self.pal.c)[i])
            for ex in (208, 228):
                d.rectangle((ex - 2, ay + 4, ex + 2, ay + 10), fill=INK)
        caption(d, 89, 210, f"{int(lv * 100)}%", WHITE, 3)
        effects(d, self.ev, t, 89, 230, 60)
        self.anchor, self.anchor2 = (89, int(y)), (218, 170)


class BatteryGauge(_Alt):
    """A big dial whose needle falls (or climbs), a plug under it."""

    def draw(self, img, d, t, k):
        lv = _level(self.ev, k)
        d.ellipse((24, 92, 246, 314), fill=CREAM, outline=INK, width=6)
        for a0, a1, c in ((150, 200, RED), (200, 290, GOLD), (290, 390, GREEN)):
            d.arc((40, 108, 230, 298), a0, a1, fill=c, width=22)
        for i in range(13):
            a = math.radians(150 + i * 20)
            d.line((135 + math.cos(a) * 66, 203 + math.sin(a) * 66, 135 + math.cos(a) * 76, 203 + math.sin(a) * 76),
                   fill=INK, width=3)
        a = math.radians(150 + 240 * lv + math.sin(t * 9) * 2)
        d.line((135, 203, 135 + math.cos(a) * 88, 203 + math.sin(a) * 88), fill=INK, width=8)
        d.line((135, 203, 135 + math.cos(a) * 86, 203 + math.sin(a) * 86), fill=RED, width=4)
        ball(d, 135, 203, 12, DGREY)
        caption(d, 135, 244, f"{int(lv * 100)}%", WHITE, 3)
        d.line((135, 314, 135, 344, 260, 344), fill=INK, width=8)
        if self.ev == "charge":
            d.line((135, 314, 135, 344, 260, 344), fill=GOLD, width=3)
        effects(d, self.ev, t, 135, 203, 100)
        self.anchor, self.anchor2 = (184, 150), (70, 260)


class BatteryCity(_Alt):
    """Two towers, plus and minus: charge carriers walk the bridge from one to the other."""

    def draw(self, img, d, t, k):
        lv = _level(self.ev, k)
        for x, fill, sign, c in ((14, lv, "-", CYAN), (178, 1 - lv, "+", GOLD)):
            d.rectangle((x, 112, x + 78, 330), fill=(34, 40, 66), outline=INK, width=3)
            for i in range(int(10 * fill + .5)):
                for j in range(3):
                    ball(d, x + 18 + j * 22, 316 - i * 20, 8, c)
            caption(d, x + 39, 92, sign, c, 2)
        d.rectangle((92, 210, 178, 220), fill=BROWN, outline=INK)
        d.arc((92, 196, 178, 290), 180, 360, fill=BROWN, width=5)
        speed = {"slow": .2, "off": 0, "cold": .15, "fast": 1.1, "charge": .8}.get(self.ev, .5)
        for i in range(4):
            q = (t * speed + i / 4) % 1
            x = 92 + 86 * (1 - q if self.ev == "charge" else q)
            ball(d, x, 201 + int(t * 8 + i) % 2 * 2, 8, GOLD)
        d.line((53, 112, 53, 66, 217, 66, 217, 112), fill=self.pal.a, width=4)
        ball(d, 135, 66, 14, WHITE if speed else GREY)
        effects(d, self.ev, t, 135, 214, 54)
        self.anchor, self.anchor2 = (135, 210), (53, 250)
