"""2.0 motion graphics: vector and paper cut-out scenes drawn on the PC, no footage and no graphics card.

There is ONE library of objects (ITEMS), described with simple shapes. Each look paints the same shapes in
its own way: vector = flat and clean, paper = textured cut-outs with shadows in stop motion.
Frames are 720x1280 and ffmpeg enlarges them, so an old PC
needs about as long as the video lasts.

A scene = {"view", "object", "object2", "event", "label", "label2", "time", "value"}.
"""

from __future__ import annotations

import logging
import math
import random
import re
import zlib
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from .choose import EVENTS, _EVENT_WORDS, _match, chem_label, plain, theme_of
from .items import *  # noqa: F403 - colours and the object library
from .items_world import OBJECTS
from .pixel import FPS, LOOP_FRAMES, change, close_loop, ease, encode, mix
from .pixelkit import DEFAULT_DESIGN, Pal

log = logging.getLogger("shortsbot")

W, H = 720, 1280
CX, CY = 360, 560
LOOKS = ("vector", "paper")
VIEWS = ("hero", "inside", "flow", "compare", "number", "chart", "many", "cycle")



@lru_cache(maxsize=1024)
def _shapes(name: str, tick: int) -> tuple:
    s = Shapes()
    ITEMS.get(name, ITEMS["question"])(s, tick / 15)
    return tuple(s.out)


def shades(name: str) -> tuple:
    """Three related backgrounds (dark, light) for one video, from its palette."""
    pal = Pal(name)
    top, soft = (mix(pal.top, INK, .3), mix(pal.soft, INK, .25)) if pal.light else (pal.top, pal.soft)
    return ((top, soft), (mix(top, pal.a, .22), mix(soft, pal.a, .3)), (mix(top, pal.b, .2), mix(soft, pal.b, .28)))

# ------------------------------------------------------------------ painters
class Painter:
    """Draws shapes on a frame in one of the two looks."""

    def __init__(self, look: str, seed: int = 0, font: str | None = None):
        self.look, self.seed, self.font = look, seed, font
        self.paper = _paper_texture() if look == "paper" else None
        self.img = self.d = None

    def on(self, img):
        self.img, self.d = img, ImageDraw.Draw(img, "RGBA")
        return self

    # -- objects
    def item(self, name, x, y, size, t=0.0, rot=0.0, tint=None, shadow=True):
        """size = height in pixels of the 200-unit box; rot in radians; tint = (colour, 0..1)."""
        k = size / 200
        if k <= .02:
            return
        shapes = _shapes(name, int(t * 15) % 900)
        if tint:
            shapes = [(a, b, mix(c, tint[0], tint[1]), z, d, e) for a, b, c, z, d, e in shapes]
        co, si = math.cos(rot), math.sin(rot)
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
            self.d.rounded_rectangle((x - w + 4, y - h + 8, x + w + 4, y + h + 8), h, fill=(0, 0, 0, 60))
            self.d.rounded_rectangle((x - w, y - h, x + w, y + h), h, fill=bg or WHITE)
            self.text(x, y - size * .05, s, size, col or INK)
        return h


@lru_cache(maxsize=64)
def _font(path: str | None, size: int):
    size = max(1, size)  # an object that is still growing starts at 0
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
def backdrop(look: str, pal, seed: int, kind: int = 0) -> Image.Image:
    rng = random.Random(seed)
    a, b = pal
    img = Image.new("RGB", (W, H), a)
    d = ImageDraw.Draw(img, "RGBA")
    if look == "paper" and kind % 2:  # a sheet: squared or lined, with tape at the corners
        d.rectangle((0, 0, W, H), fill=mix(b, CREAM, .7))
        line = mix(b, CREAM, .35)
        for y in range(rng.randint(20, 60), H, 64):
            d.line((0, y, W, y), fill=line, width=3)
        if kind == 1:
            for x in range(rng.randint(20, 60), W, 64):
                d.line((x, 0, x, H), fill=line, width=3)
        else:
            d.line((76, 0, 76, H), fill=mix(RED, CREAM, .4), width=4)
        for x, y in ((40, 40), (W - 40, H - 40)):
            d.polygon([(x - 70, y + 20), (x + 20, y - 70), (x + 60, y - 30), (x - 30, y + 60)], fill=mix(a, CREAM, .45))
    elif look == "paper":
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
    elif kind == 1:  # slanted stripes over a floor
        for x in range(-H, W, 150):
            d.polygon([(x, 0), (x + 70, 0), (x + 70 + H, H), (x + H, H)], fill=mix(a, b, .4))
        d.rectangle((0, 1040, W, H), fill=mix(a, INK, .3))
    elif kind == 2:  # a dot grid that fades downwards
        for j, y in enumerate(range(30, H, 66)):
            for x in range(30 + 33 * (j % 2), W, 66):
                r = max(3, 14 - j * .6)
                d.ellipse((x - r, y - r, x + r, y + r), fill=mix(a, b, .8))
    elif kind == 3:  # rays from behind the subject
        cx, cy = 360, rng.randint(480, 600)
        for i in range(0, 24, 2):
            p0, p1 = i / 24 * math.tau, (i + 1) / 24 * math.tau
            d.polygon([(cx, cy), (cx + math.cos(p0) * 1500, cy + math.sin(p0) * 1500),
                       (cx + math.cos(p1) * 1500, cy + math.sin(p1) * 1500)], fill=mix(a, b, .45))
        d.ellipse((cx - 300, cy - 300, cx + 300, cy + 300), fill=mix(a, b, .7))
    else:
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


def _covers(pts, x, y) -> bool:
    inside = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            inside = not inside
    return inside


def on_object(name: str, x: float, y: float, size: float, point: tuple, t: float = 0.0) -> tuple:
    """The wanted end of a label line if the object is drawn there, else the middle of its nearest shape."""
    k = max(size, 1) / 200
    shapes = [s[1] for s in _shapes(name, int(t * 15) % 900)]
    u, v = (point[0] - x) / k, (point[1] - y) / k
    if not any(_covers(pts, u, v) for pts in shapes):
        mids = [(sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts)) for pts in shapes]
        solid = [m for m, pts in zip(mids, shapes) if _covers(pts, *m)]
        u, v = min(solid or mids, key=lambda m: (m[0] - u) ** 2 + (m[1] - v) ** 2)
    return x + u * k, y + v * k


class Shot:
    def __init__(self, spec: dict, dur: float, idx: int, look: str, p: Painter, design: dict | None = None):
        design = design or DEFAULT_DESIGN
        self.palettes = shades(design["pal"])
        self.kind = zlib.crc32(f"{design['bg']}{design['fr']}".encode()) % 4  # backdrop of this video
        self.move = design["mv"]
        self.s, self.dur, self.look, self.p = spec, max(.5, dur), look, p
        self.ev, self.a, self.b = spec["event"], spec["object"], spec["object2"]
        self.idx = idx
        self.pal = self.palettes[idx % len(self.palettes)]
        self.bg = backdrop(look, self.pal, p.seed * 97 + idx, self.kind)
        if spec["view"] == "compare":
            self._halves()
        self.rng = random.Random(idx)
        self.nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", spec["value"])]

    def _halves(self):
        other = self.palettes[(self.idx + 1) % len(self.palettes)]
        right = backdrop(self.look, other, self.p.seed * 97 + self.idx + 50, self.kind)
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
        rot, tint = math.sin(t * 1.6) * .05, None
        if self.move == "sway":
            x += math.sin(t * 1.9) * 22
        elif self.move == "pulse":
            size *= 1 + .05 * math.sin(t * 4)
        elif self.move == "bob":
            y += math.sin(t * 2.2) * 14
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
        self.anchor = on_object(name, x, y, s, (x + s * .2, y - s * .12), t)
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
            p.item("hand", x + 44, y + size * .5 - press * 42, size * .56, 0, -.12)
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
        self.anchor = on_object(self.a, CX - 90, CY - 70, 400, (CX - 130, CY - 150), t)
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
        self.anchor = on_object(self.a, x0, y0, 290, (x0 + 40, y0 - 60), t)
        self.anchor2 = on_object(self.b, x1, y1, 290, (x1 - 30, y1 + 60), t)

    def compare(self, p, t, k, pop):
        v = self.nums[:2] if len(self.nums) >= 2 and max(self.nums[:2]) > 0 else None
        for i, (x, name, key) in enumerate(((W // 4, self.a, "label"), (W * 3 // 4, self.b, "label2"))):
            q = pop if i == 0 else back((t - .25) / .45) if t > .25 else 0
            p.item(name, x, 400 + math.sin(t * 2 + i) * 7, 245 * q, t + i)
            g = ease((t - .5 - i * .25) / .8)
            if v and g > 0:
                top, bot = 860 - 260 * max(.08, v[i] / max(v)) * g, 860
                c = (SKY, GOLD)[i]
                p.d.rounded_rectangle((x - 62, top, x + 62, bot), 16, fill=c)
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
        p.d.rounded_rectangle((70, 340, W - 70, 880), 26, fill=(255, 255, 255, 240))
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
    ("lemon", r"\blemons?\b|\blimon"), ("vending_machine", r"vending|automat\b"),
    ("burger", r"burger|sandwich|\bfoods?\b|\bmeals?\b|\beat(?:s|ing|en)?\b(?! (?:up|into|(?:your |the )?(?:battery|data|storage|memory|ram))\b)|lunch|dinner|restaurant|yemek"),
    ("bottle", r"\bbottles?\b|soda|sise"), ("glass", r"\bglass of\b|\bdrinks?\b|bardak"), ("cup", r"(?<!world )\bcups?\b|coffee|\btea\b|kahve"),
    ("door", r"\bdoors?\b|\bkapi"), ("knife", r"\bkni(?:fe|ves)\b|bicak"), ("skull", r"skull|\bdeath|\bdied\b|poison|olum|zehir"),
    ("horse", r"\bhorses?\b|\bat(?:lar|li)\b"), ("train", r"\btrains?\b(?! (?:your|the|an?|its?|ai|for)\b)|railway|railroad|\btren(?:ler|i|in)?\b"),
    ("cannon", r"\bcannons?\b|\bguns?\b|artillery|\btoplar"), ("medal", r"\bmedals?\b|champion|olympic|madalya"),
    ("runner", r"\brunners?\b|marathon|\bjogg|\bsprint|(?<!arms )(?<!space )(?<!human )\brace\b|kosu"),
    ("stomach", r"stomach|digest|\bgut\b|mide|sindir"),
    ("coin", r"\bcoins?\b|swallow\w* (?:\w+ )?money|madeni para|\bparayi\b"),
    ("dna", r"\bdna\b|\bgenes?\b"), ("bacterium", r"bacteri|germ|microbe|bakteri"), ("lungs", r"\blungs?\b|breath|akciger"),
    ("heart", r"\bheart\b|kalp"), ("bone", r"\bbones?\b|skeleton|kemik"), ("cell", r"\bcells?\b(?! tower)|hucre"),
    ("leaf", r"\blea(?:f|ves)\b|photosynth|yaprak"), ("tree", r"\btrees?\b|\broots?\b|trunk|agac"), ("fish", r"\bfish|balik"),
    ("atom", r"\batoms?\b|electron|\bions?\b"), ("molecule", r"molecul|molekul|\bbonds?\b|oxygen|oksijen"),
    ("flask", r"react|\bacid|chemi|experiment|tepkime|asit"), ("crystal", r"crystal|diamond|kristal|elmas"),
    ("castle", r"castle|fortress|city walls?|\bwalls of\b|siege|\bkale\b"), ("ship", r"\bships?\b|fleet|\bgemi"),
    ("scroll", r"scroll|ancient text|manuscript"), ("map", r"\bmap\b|empire|harita|imparator"), ("sword", r"\bswords?\b|\bwars?\b|\barmy\b|kilic|savas"),
    ("pyramid", r"pyramid|piramit|pharaoh"), ("temple", r"temple|cathedral|roman|tapinak"), ("crown", r"\bking\b|queen|emperor|sultan|\bkral"),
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
    ("person", r"inventor|founder|\bhe\b|\bshe\b|\bman\b|\bwoman\b|someone"), ("bulb", r"idea|trick|tip|invent"), ("sun", r"\bsun\b|solar"),
    ("snowflake", r"cold|freez"), ("fire", r"\bhot\b|heat|burn"), ("drop", r"water|rain|wet"), ("phone", r"phone|iphone|android|screen|samsung"),
)

STYLE_GUIDE = (
    "- visual_style: the look that explains THIS topic best. Decide from the topic, not from habit:\n"
    "  pixel = how something works up close: inside a device, the body, a cell, atoms and reactions; also castles, maps, ships.\n"
    "  paper = physical things and stories: machines, vehicles, space, history, inventions, a person or a company, 'how it started', surprising true stories.\n"
    "  vector = ideas you cannot film and side-by-side comparisons: apps, settings and tips, AI, internet, privacy, money, statistics.\n"
    "  stock = real footage; only when the viewer must SEE the real thing: news, real places, people, nature.\n"
)


def prompt_rules() -> str:
    """How the AI has to describe vector and paper scenes."""
    return (
        "- scenes for vector and paper: one scene per sentence of the script, in the same order; the picture must"
        " literally show that sentence. Use at least 4 different views and never the same view and object twice in a row;"
        " the last scene shows the same object as the first so the video loops.\n"
        "  view: hero (one object and an event) / inside (object, and object2 is what is inside or behind it) / flow"
        " (something goes from object to object2) / compare (object against object2) / number (one number from the script in"
        " value) / chart (only for a sentence about a number or a rise; falls with event slow) / many (the object multiplies) / cycle (object and object2 in a loop).\n"
        f"  object, object2: only from this list: {', '.join(OBJECTS)}.\n"
        "  label, label2, time, value: as described for pixel.\n"
    )


# what is on screen when a sentence names nothing, and what stands next to it
_THEME_OBJECTS = {"tech": ("phone", "chip"), "life": ("cell", "dna"), "chem": ("atom", "molecule"), "history": ("scroll", "map")}


# things a title can be about: one of the first two scenes must show it
# (not cup, skull and burger: "World Cup", "death of the headphone jack" and "eats your battery" are not about them)
_MAIN_THINGS = ("coin", "lemon", "vending_machine", "bottle", "door", "knife", "horse", "train", "cannon", "medal")
# a chart needs a sentence that speaks of a number or of something going up or down; a year alone is not one
_YEAR = r"\b(?:1[5-9]|20)\d\d\b(?! ?(?:%|percent))"
_TREND = (r"\d|percent|%|million|billion|\bris(?:e|es|ing)\b|\brose\b|grow|grew|increas|decreas|\b(?:f[ae]ll(?:s|ing)?|drop(?:s|ped|ping)?) (?:by|to)\b|"
          r"doubl|tripl|\bmore\b|\bless\b|fewer|sales|market|\bart(?:ti|is|iyor)|\bazal|yuzde")


def object_for(text: str, default: str = "phone") -> str:
    s = plain(text)
    return next((n for n, rx in _OBJECT_WORDS if re.search(rx, s)), default)


def clean_scenes(sentences: list[str], planned: list | None, topic: str = "") -> list[dict]:
    """One valid scene per sentence; gaps in the AI's answer are filled from the words of the script."""
    planned = [x for x in planned or [] if isinstance(x, dict)]
    base, other = _THEME_OBJECTS[theme_of(topic + " " + " ".join(sentences))]
    main = object_for(topic + " " + " ".join(sentences[:1]), base)
    order = ["inside", "flow", "hero", "many", "cycle"]
    random.Random(zlib.crc32((topic + " ".join(sentences[:1])).encode())).shuffle(order)  # each video its own rhythm
    out: list[dict] = []
    n = len(sentences)
    for i, s in enumerate(sentences):
        p = planned[min(len(planned) - 1, i * len(planned) // max(1, n))] if planned else {}
        trend = bool(re.search(_TREND, re.sub(_YEAR, "", plain(s))))
        a = p.get("object") if p.get("object") in ITEMS else object_for(s, main)
        if a == "chart" and not trend:
            a = object_for(s, main) if object_for(s, main) != "chart" else base
        b = p.get("object2") if p.get("object2") in ITEMS else next(
            (x for x in (object_for(s, main), main, other, base) if x != a), "globe")
        if b == "chart" and not trend:
            b = other if other != a else base
        view = p.get("view") if p.get("view") in VIEWS else ("hero" if i in (0, n - 1) else order[i % 5])
        if view == "chart" and not trend:
            view = "hero"
        ev = p.get("event") if p.get("event") in EVENTS else _match(_EVENT_WORDS, s, "idle")
        sc = {"view": view, "object": a, "object2": b, "event": ev,
              **{k: re.sub(r"\s+", " ", str(p.get(k) or "")).strip()[:20] for k in ("label", "label2", "time", "value")}}
        if view == "number" and not re.search(r"\d", sc["value"]):
            m = re.search(r"\d[\d.,]*\s?(?:%|percent|million|billion|times|x\b)?", s)
            sc["value"] = m.group(0).strip(" .,").replace(" percent", "%") if m else ""
            sc["view"] = "number" if m else "hero"
        if out and [out[-1][q] for q in ("view", "object", "event")] == [sc[q] for q in ("view", "object", "event")]:
            sc["view"] = {"hero": "inside", "inside": "flow", "flow": "hero"}.get(sc["view"], "hero")
        for key, obj in (("label", a), ("label2", b)):  # the generic molecule and atom carry only chemistry names
            if obj in ("molecule", "atom"):
                kind, subject = ("atom", "O") if obj == "atom" else ("molecule", "water")
                if not chem_label(sc[key], kind, subject)[2]:
                    sc[key] = ""
        sc["fit"] = p.get("object") == a or object_for(s, "") == a or (
            i in (0, len(sentences) - 1) and object_for(topic, "") == a)
        out.append(sc)
    _show_main_thing(out, sentences, topic)
    return out


def _show_main_thing(out: list[dict], sentences: list[str], topic: str) -> None:
    """The coin or lemon of the title is seen in the first or second scene, whatever was planned."""
    thing = next((n for n, rx in _OBJECT_WORDS if n in _MAIN_THINGS and re.search(rx, plain(topic))), "")
    if not thing or any(thing in (x["object"], x["object2"]) for x in out[:2]) or not out:
        return
    rx = dict(_OBJECT_WORDS)[thing]
    i = next((i for i in range(min(2, len(out))) if re.search(rx, plain(sentences[i]))), 0)
    out[i].update(object=thing, label="", fit=True, view="hero" if out[i]["view"] == "chart" else out[i]["view"])


# ------------------------------------------------------------------ whole video
def frames(look: str, scenes: list[dict], starts: list[float], dur: float, seed: int = 0, font: str | None = None,
           loop: bool = True, design: dict | None = None):
    p = Painter(look, seed, font)
    tr = (design or DEFAULT_DESIGN)["tr"]

    def join(a, b, q):
        return change(tr, a, b, q)

    cur, shot, last, held = -1, None, None, (None, b"")
    ends = starts[1:] + [dur]
    total, opening = int(dur * FPS), None
    for f in range(total):
        now = f / FPS
        i = max(j for j, s in enumerate(starts) if s <= now + 1e-6)
        if i != cur:
            if shot is not None:
                last = shot.frame(now - starts[cur], cur == 0)
            cur = i
            shot = Shot(scenes[i], ends[i] - starts[i], i, look, p, design)
        t = now - starts[i]
        moving = i and t < .3 and last is not None
        key = (i, int(t * 12))
        closing = f - (total - LOOP_FRAMES) + 1 if loop else 0  # the end turns into the first picture
        if look == "paper" and not moving and closing <= 0 and held[0] == key:  # stop motion repeats pictures: nothing to redraw
            yield held[1]
            continue
        img = shot.frame(t, i == 0)
        if moving:
            img = join(last, img, t / .3)
        if opening is None:
            opening = img.copy()
        if closing > 0:
            img = close_loop(img, opening, scenes, closing / LOOP_FRAMES, join)
        raw = img.tobytes()
        held = (None if moving else key, raw)
        yield raw


def render(ffmpeg: str, look: str, scenes: list[dict], starts: list[float], dur: float, out: Path, threads: int = 2,
           seed: int = 0, font: str | None = None, on_progress=None, loop: bool = True,
           design: dict | None = None) -> Path:
    return encode(ffmpeg, frames(look, scenes, starts, dur, seed, font, loop, design), W, H, "scale=1080:1920:flags=bicubic", dur, out,
                  threads, on_progress)
