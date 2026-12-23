"""Scenes every kind of channel can use: a big number, two things side by side, a timeline, a scale zoom."""

from __future__ import annotations

from .pixelkit import *  # noqa: F403 - drawing tools


class Number(Scene):
    """One big number that counts up: inside a ring, on a signpost or as a tally of blocks."""

    def prepare(self):
        img = self.backdrop()
        self.raw = pixel_text(self.s.get("value") or "") or "?"
        self.num = re.search(r"\d+(?:[.,]\d+)?", self.raw)
        self.form = ("ring", "board", "blocks")[self.seed % 3]
        d = ImageDraw.Draw(img)
        if self.form == "board":
            d.rectangle((127, 240, 143, 480), fill=self.pal.ground, outline=INK)
            box(d, 26, 110, 236, 248, mix(self.pal.ground, INK, .25))
        return img

    def draw(self, img, d, t, k):
        pal, q = self.pal, ease(min(1, t))
        dx, dy = self.off(t, 3)
        cx, cy = 132 + dx, 180 + dy
        if self.form == "ring":
            d.ellipse((cx - 92, cy - 92, cx + 92, cy + 92), fill=INK)
            d.ellipse((cx - 87, cy - 87, cx + 87, cy + 87), fill=mix(pal.ground, INK, .3))
            d.arc((cx - 82, cy - 82, cx + 82, cy + 82), -90, -90 + 360 * q, fill=pal.a, width=8)
        elif self.form == "board":
            cx, cy = 131, 179
        else:
            box(d, cx - 100, cy - 52, cx + 100, cy + 52, mix(pal.ground, INK, .3))
            for i in range(int(30 * q)):
                x, y = 24 + i % 10 * 22, 300 - i // 10 * 20
                box(d, x, y, x + 18, y + 16, (pal.a, pal.b, pal.c)[i // 10])
        s = self.raw
        if self.num:
            n = self.num.group(0)
            if "." not in n and "," not in n:
                s = s[:self.num.start()] + str(int(int(n) * q)) + s[self.num.end():]
        lines = wrap(s, 7, 3) or ["?"]
        sizes = [max(1, min(6 if len(x) <= 3 else 5, 156 // max(1, len(x) * 6))) for x in lines]
        y = cy - sum(z * 9 for z in sizes) / 2 + 1
        for x, z in zip(lines, sizes):
            text(d, cx - text_w(x, z) / 2, y, x, WHITE if z >= max(sizes) else pal.a if not pal.light else CREAM, z)
            y += z * 9
        self.anchor = None


class Compare(Scene):
    """Two sides with growing bars."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        d.rectangle((0, 290, W, H), fill=self.pal.ground)
        d.rectangle((0, 290, W, 293), fill=INK)
        nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", self.s.get("value") or "")]
        self.vals = nums[:2] if len(nums) >= 2 and max(nums[:2]) > 0 else None
        self.h = [max(.12, v / max(self.vals)) for v in self.vals] if self.vals else [.4, .85]
        self.anchor = None
        return img

    def draw(self, img, d, t, k):
        for i, (x, c) in enumerate(((72, self.pal.a), (184, self.pal.b))):
            q = ease(min(1, max(0, t - .15 - i * .35) / .9))
            h = 170 * self.h[i] * q
            box(d, x - 32, 290 - max(4, h), x + 32, 290, c)
            for y in range(int(290 - h) + 12, 284, 14):
                d.line((x - 28, y, x + 28, y), fill=mix(c, INK, .2))
            if self.vals:
                v = self.vals[i] * q
                s = str(int(round(v))) if self.vals[i] == int(self.vals[i]) else f"{v:.1f}"
                caption(d, x, 290 - h - 30, s, WHITE, 3)
            y = 304
            for w in wrap(pixel_text(self.s.get("label" if i == 0 else "label2") or ""), 9):
                caption(d, x, y, w, WHITE, 2)
                y += 20


def _era(d, kind, x, y):
    """A 24x20 pictogram of an age, on a timeline card."""
    if kind == 0:  # column
        d.rectangle((x - 8, y - 9, x + 8, y - 6), fill=INK)
        for i in (-6, -1, 4):
            d.rectangle((x + i, y - 5, x + i + 2, y + 6), fill=INK)
        d.rectangle((x - 9, y + 7, x + 9, y + 9), fill=INK)
    elif kind == 1:  # crown
        d.polygon([(x - 10, y + 7), (x - 10, y - 6), (x - 4, y), (x, y - 8), (x + 4, y), (x + 10, y - 6),
                   (x + 10, y + 7)], fill=INK)
    elif kind == 2:  # tower
        d.rectangle((x - 6, y - 4, x + 6, y + 9), fill=INK)
        for i in (-8, -2, 4):
            d.rectangle((x + i, y - 9, x + i + 3, y - 4), fill=INK)
    else:  # sail
        d.polygon([(x, y - 9), (x, y + 3), (x + 9, y + 3)], fill=INK)
        d.polygon([(x - 10, y + 5), (x + 10, y + 5), (x + 6, y + 9), (x - 6, y + 9)], fill=INK)


class Timeline(Scene):
    """A line through time; a marker travels down to the moment being told, the year stands big above."""

    def prepare(self):
        img = self.backdrop()
        d = ImageDraw.Draw(img)
        when = pixel_text(self.s.get("time") or self.s.get("value") or "")[:11]
        self.when = when if re.search(r"\d", when) else ""
        d.rectangle((132, 108, 138, 330), fill=INK)
        d.rectangle((134, 110, 136, 328), fill=self.pal.ink)
        for i, y in enumerate(range(128, 330, 48)):
            d.rectangle((126, y, 144, y + 3), fill=INK)
            side = 1 if (i + self.seed) % 2 else -1
            x = 135 + side * 46
            box(d, x - 20, y - 16, x + 20, y + 18, (self.pal.a, self.pal.b, self.pal.c)[i % 3])
            _era(d, (i + self.seed) % 4, x, y + 1)
            d.line((135 + side * 9, y + 1, x - side * 20, y + 1), fill=self.pal.ink, width=2)
        return img

    def draw(self, img, d, t, k):
        y = 128 + 96 * ease(min(1, k * 1.6))
        r = 9 + int(abs(math.sin(t * 5)) * 3)
        d.ellipse((135 - r, y - r, 135 + r, y + r), fill=GOLD, outline=INK, width=2)
        if self.when and k > .15:
            size = 4 if text_w(self.when, 4) <= 200 else 2
            caption(d, 135, 58, self.when, GOLD, size)
        self.anchor, self.anchor2 = (135, int(y)), None


class Zoom(Scene):
    """A scale zoom: frame inside frame, going from the big thing down to the small one."""

    def prepare(self):
        self.anchor = (135, 180)
        return self.backdrop()

    def draw(self, img, d, t, k):
        pal, q = self.pal, (t * .55) % 1
        cols = (pal.ground, pal.soft, mix(pal.ground, pal.a, .4))
        step = int(t * .55)
        for i in range(5, -1, -1):
            r = int(10 * 1.9 ** (i + q))
            if r > 420:
                continue
            c = cols[(i - step) % 3]
            d.ellipse((135 - r, 180 - r, 135 + r, 180 + r), fill=c, outline=INK, width=3)
            theme = self.look["theme"]
            for j in range(5):
                a = j * 1.2566 + (i - step) * .8
                x, y = 135 + math.cos(a) * r * .75, 180 + math.sin(a) * r * .75
                s = max(1, int(r * .07))
                col = (pal.a, pal.b, pal.c)[(i - step + j) % 3]
                if theme == "life":  # little cells with a nucleus
                    d.ellipse((x - s * 1.6, y - s, x + s * 1.6, y + s), fill=col, outline=INK)
                    d.ellipse((x - s * .4, y - s * .4, x + s * .4, y + s * .4), fill=INK)
                elif theme == "chem":  # little molecules
                    d.line((x - s, y, x + s, y - s), fill=INK, width=max(1, s // 3))
                    ball(d, x - s, y, max(1, s * .8), col)
                    ball(d, x + s, y - s, max(1, s * .6), WHITE)
                else:
                    d.rectangle((x - s, y - s, x + s, y + s), fill=col)
        for a in (0, 90, 180, 270):
            d.arc((95, 140, 175, 220), a + 20, a + 70, fill=WHITE, width=3)
        value = pixel_text(self.s.get("value") or "")[:10]
        if value:
            caption(d, 135, 268, value, GOLD, 3)
