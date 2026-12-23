"""Shared tools of the pixel animation: colours, the 5x7 font, shapes and the base scene."""

from __future__ import annotations

import math
import random
import re
import unicodedata

from PIL import Image, ImageDraw

W, H, SCALE, FPS = 270, 480, 4, 30

# ------------------------------------------------------------------ palette
INK = (12, 14, 28)
NIGHT, DEEP = (16, 20, 40), (9, 11, 24)
WHITE, CREAM = (244, 246, 255), (255, 236, 196)
CYAN, BLUE, NAVY = (82, 226, 255), (52, 120, 246), (28, 44, 96)
PINK, RED, DRED = (255, 92, 148), (240, 62, 62), (138, 26, 44)
GOLD, ORANGE, BROWN = (255, 206, 72), (255, 138, 48), (120, 72, 44)
GREEN, DGREEN, PCB, PCB2 = (92, 226, 126), (30, 110, 74), (18, 74, 66), (26, 100, 86)
GREY, DGREY, STEEL = (148, 158, 184), (66, 74, 100), (196, 206, 226)
PURPLE = (150, 98, 246)
SKIN, SKIN2 = (248, 188, 146), (214, 138, 104)


def mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ 5x7 pixel font
_F = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "D": "1E11111111111E",
    "E": "1F10101E10101F", "F": "1F10101E101010", "G": "0E11101711110F", "H": "1111111F111111",
    "I": "0E04040404040E", "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F",
    "M": "111B1515111111", "N": "11191513111111", "O": "0E11111111110E", "P": "1E11111E101010",
    "Q": "0E11111115120D", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404",
    "U": "1111111111110E", "V": "11111111110A04", "W": "1111111515150A", "X": "11110A040A1111",
    "Y": "11110A04040404", "Z": "1F01020408101F", "0": "0E11131519110E", "1": "040C040404040E",
    "2": "0E11010204081F", "3": "1F02040201110E", "4": "02060A121F0202", "5": "1F101E0101110E",
    "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E", "9": "0E11110F01020C",
    ".": "00000000000C0C", ",": "000000000C0408", "!": "04040404000004", "?": "0E110102040004",
    "%": "18190204081303", "+": "0004041F040400", "-": "0000001F000000", ":": "000C0C000C0C00",
    "/": "00010204081000", "'": "0C040800000000", "$": "040F140E051E04", "&": "0C12140815120D",
    ">": "08040201020408", "<": "02040810080402", "=": "00001F001F0000", "°": "0C12120C000000",
    "(": "02040808080402", ")": "08040202020408", "#": "0A0A1F0A1F0A0A",
}


def pixel_text(s: str) -> str:
    """Upper-case text with only letters the pixel font has ('' when the script is not Latin)."""
    s = (s or "").replace("ı", "i").replace("İ", "I").replace("ß", "ss").replace("ø", "o").replace("ł", "l")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).upper()
    out = "".join(c if c in _F or c == " " else "" for c in s)
    out = re.sub(r"\s+", " ", out).strip()
    letters = len(re.sub(r"\s", "", s))
    return out if letters and len(out.replace(" ", "")) >= letters * 0.6 else ""


def text_w(s: str, k: int = 1) -> int:
    return max(0, len(s) * 6 * k - k)


def text(dr, x, y, s, col, k=1, shadow=INK):
    for ox, oy, c in (((k, k, shadow),) if shadow else ()) + ((0, 0, col),):
        cx = int(x)
        for ch in s:
            rows = _F.get(ch)
            if rows:
                for r in range(7):
                    bits = int(rows[r * 2:r * 2 + 2], 16)
                    for b in range(5):
                        if bits >> (4 - b) & 1:
                            px, py = cx + b * k + ox, int(y) + r * k + oy
                            dr.rectangle((px, py, px + k - 1, py + k - 1), fill=c)
            cx += 6 * k


# ------------------------------------------------------------------ drawing helpers
def box(dr, x0, y0, x1, y1, col, edge=INK, light=None, dark=None):
    """A beveled pixel box: the base of almost everything."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    dr.rectangle((x0, y0, x1, y1), fill=edge)
    dr.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=col)
    dr.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=light or mix(col, WHITE, .35))
    dr.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=light or mix(col, WHITE, .22))
    dr.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=dark or mix(col, INK, .4))
    dr.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=dark or mix(col, INK, .3))


def ball(dr, x, y, r, col):
    x, y = int(x), int(y)
    dr.ellipse((x - r, y - r, x + r, y + r), fill=mix(col, INK, .62))
    if r > 1:
        dr.ellipse((x - r + 1, y - r + 1, x + r - 1, y + r - 1), fill=col)
        h, o = max(1, r // 4), int(r * .62)  # the shine sits near the rim, clear of any symbol
        dr.rectangle((x - o, y - o, x - o + h - 1, y - o + h - 1), fill=mix(col, WHITE, .75))


def dither(img, x0, y0, x1, y1, top, bottom, bands=9):
    """Banded gradient with a checker row between the bands (classic 8-bit sky)."""
    dr = ImageDraw.Draw(img)
    h = max(1, (y1 - y0) / bands)
    for i in range(bands):
        c = mix(top, bottom, i / max(1, bands - 1))
        a, b = int(y0 + i * h), int(y0 + (i + 1) * h)
        dr.rectangle((x0, a, x1, b), fill=c)
        if i:
            for x in range(x0, x1 + 1, 2):
                dr.point((x, a - 1), fill=c)
                dr.point((x + 1, a - 2 if x % 4 else a), fill=mix(top, bottom, (i - .5) / max(1, bands - 1)))


def speckle(img, x0, y0, x1, y1, cols, n, rng):
    dr = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = rng.randint(x0, x1), rng.randint(y0, y1)
        dr.rectangle((x, y, x + rng.choice((0, 0, 1, 2)), y), fill=rng.choice(cols))


def bolt(dr, x0, y0, x1, y1, rng, col=GOLD, width=1):
    """A jagged spark between two points (new shape every call)."""
    pts, n = [(x0, y0)], 6
    for i in range(1, n):
        k = i / n
        pts.append((x0 + (x1 - x0) * k + rng.randint(-5, 5), y0 + (y1 - y0) * k + rng.randint(-5, 5)))
    pts.append((x1, y1))
    dr.line(pts, fill=mix(col, INK, .3), width=width + 2)
    dr.line(pts, fill=mix(col, WHITE, .5), width=width)


def flame(dr, x, y, s, t, seed=0):
    f = math.sin(t * 13 + seed) * .25 + 1
    for k, c in ((1, RED), (.68, ORANGE), (.36, GOLD)):
        h, w = int(s * 2 * k * f), max(1, int(s * .62 * k))
        lean = int(math.sin(t * 9 + seed * 2) * s * .22)
        dr.polygon([(x - w, y), (x - w, y - h // 3), (x + lean, y - h), (x + w, y - h // 3), (x + w, y)], fill=c)


def smoke(dr, x, y, t, col=GREY, n=5, speed=22, seed=0):
    for i in range(n):
        k = (t * .55 + i / n + seed * .13) % 1
        r = int(2 + 6 * k)
        ball(dr, x + math.sin(k * 6 + i * 2) * 7, y - k * speed * 3, r, mix(col, DEEP, k * .75))


def cog(dr, x, y, r, a, col):
    for i in range(8):
        q = a + i * math.pi / 4
        cx, cy = x + math.cos(q) * r, y + math.sin(q) * r
        dr.rectangle((cx - 2, cy - 2, cx + 2, cy + 2), fill=col)
    dr.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=INK)
    dr.ellipse((x - r // 3, y - r // 3, x + r // 3, y + r // 3), fill=INK)


def waves(dr, x, y, t, col, a0=200, a1=340, n=4, step=16, speed=1.3):
    for i in range(n):
        k = (t * speed + i / n) % 1
        r = 8 + k * n * step
        dr.arc((x - r, y - r, x + r, y + r), a0, a1, fill=mix(col, NIGHT, k * .8), width=3 if k < .6 else 2)


# ------------------------------------------------------------------ palettes of a video
# name -> (backdrop top, backdrop bottom, ground, soft detail, accent, second, third, hue turn for tech art)
PALETTES = {
    "midnight": ((14, 18, 46), (40, 52, 108), (26, 30, 66), (68, 88, 160), CYAN, GOLD, PINK, 0),
    "violet": ((30, 14, 58), (100, 44, 120), (44, 24, 72), (140, 88, 176), (255, 128, 200), (255, 214, 96), CYAN, 100),
    "lagoon": ((6, 52, 66), (26, 134, 140), (12, 74, 80), (80, 184, 176), (255, 224, 120), (255, 120, 104), WHITE, -55),
    "forest": ((12, 46, 34), (62, 124, 72), (68, 50, 34), (128, 184, 104), (255, 214, 92), (255, 126, 96), (170, 238, 255), -100),
    "coral": ((96, 26, 52), (232, 104, 92), (116, 40, 58), (255, 168, 140), CREAM, (255, 218, 90), (124, 232, 230), 170),
    "amber": ((76, 36, 12), (206, 126, 36), (100, 56, 22), (244, 180, 84), WHITE, (96, 224, 240), (240, 76, 62), 140),
    "frost": ((172, 208, 238), (236, 246, 255), (196, 220, 240), (132, 174, 220), (30, 98, 200), (236, 88, 84), (58, 62, 112), 45),
    "parchment": ((226, 196, 140), (244, 224, 178), (168, 124, 78), (190, 152, 100), (150, 40, 36), (36, 74, 116), (60, 110, 62), 20),
    "slate": ((38, 46, 60), (112, 126, 144), (60, 62, 68), (158, 170, 184), (255, 196, 84), (232, 92, 72), (150, 214, 255), 210),
    "crimson": ((48, 8, 16), (138, 28, 36), (66, 22, 20), (190, 74, 60), (255, 208, 96), CREAM, (110, 212, 224), 250),
    "lab": ((214, 232, 228), (244, 250, 244), (150, 172, 180), (164, 196, 196), (0, 138, 128), (214, 60, 120), (232, 140, 20), 80),
    "acid": ((10, 20, 14), (22, 62, 40), (20, 34, 26), (52, 108, 68), (172, 255, 84), (255, 96, 196), (96, 236, 255), -150),
    "sunset": ((52, 30, 92), (246, 134, 92), (92, 46, 62), (255, 184, 132), (255, 236, 150), WHITE, (126, 226, 214), 300),
}
THEMES = {  # what each kind of channel may use; every list is longer than what "recent" can block
    "tech": {"pal": ("midnight", "violet", "lagoon", "slate", "acid", "amber", "sunset", "crimson"),
             "bg": ("grid", "stars", "stripes", "hex", "plain"), "fr": ("full", "corners", "bands")},
    "life": {"pal": ("coral", "forest", "lagoon", "violet", "frost", "sunset", "lab", "midnight"),
             "bg": ("bubbles", "cells", "plain", "rings", "stripes"), "fr": ("full", "lens", "corners")},
    "chem": {"pal": ("lab", "acid", "violet", "frost", "midnight", "amber", "lagoon", "slate"),
             "bg": ("tiles", "grid", "bubbles", "hex", "rings"), "fr": ("full", "lens", "corners")},
    "history": {"pal": ("parchment", "crimson", "slate", "sunset", "forest", "amber", "lagoon", "midnight"),
                "bg": ("paper", "stone", "hills", "plain", "stripes"), "fr": ("full", "plate", "bands")},
}
ALWAYS = {"tr": ("push", "lift", "iris", "dissolve", "blinds", "door"), "lb": ("leader", "banner", "tag"),
          "mv": ("bob", "sway", "pulse", "still"), "bd": ("fine", "chunky")}


def is_light(c) -> bool:
    return c[0] * 3 + c[1] * 6 + c[2] > 1300


class Pal:
    def __init__(self, name: str):
        self.name = name
        self.top, self.bottom, self.ground, self.soft, self.a, self.b, self.c, self.hue = PALETTES[name]
        self.light = is_light(self.bottom)
        self.ink = INK if self.light else WHITE  # lines that must show on the backdrop


def hue_matrix(deg: int) -> tuple:
    """Colour turn around the grey axis, for Image.convert("RGB", matrix)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    a, b, z = c + (1 - c) / 3, (1 - c) / 3 - s / 3 ** .5, (1 - c) / 3 + s / 3 ** .5
    return (a, b, z, 0, z, a, b, 0, b, z, a, 0)


def backdrop(pal: Pal, style: str, rng, chunky: bool = False) -> Image.Image:
    """The still picture behind a scene. chunky = drawn with pixels twice as big."""
    w, h = (W // 2, H // 2) if chunky else (W, H)
    u = .5 if chunky else 1.0
    img = Image.new("RGB", (w, h), pal.top)
    dither(img, 0, 0, w, h, pal.top, pal.bottom, bands=10)
    d = ImageDraw.Draw(img)
    faint = mix(pal.bottom, pal.soft, .55)

    def at(*v):
        return [int(x * u) for x in v]

    if style in ("grid", "tiles"):
        step = 30 if style == "grid" else 45
        for x in range(rng.randint(0, step - 1), W, step):
            d.line(at(x, 0, x, H), fill=faint)
        for y in range(rng.randint(0, step - 1), H, step):
            d.line(at(0, y, W, y), fill=faint)
            if style == "tiles":
                d.line(at(0, y + 2, W, y + 2), fill=mix(pal.bottom, WHITE, .4))
    elif style == "stars":
        for _ in range(140):
            x, y = rng.randint(0, W), rng.randint(0, H)
            d.rectangle(at(x, y, x + rng.choice((0, 0, 1)), y), fill=rng.choice((pal.soft, pal.ink, pal.a)))
    elif style == "stripes":
        step, lean = rng.choice((36, 48, 60)), rng.choice((-1, 1))
        for x in range(-H, W + H, step):
            d.polygon([tuple(at(*p)) for p in ((x, 0), (x + step // 3, 0), (x + step // 3 + lean * 160, H),
                                                 (x + lean * 160, H))], fill=mix(pal.top, pal.soft, .22))
    elif style in ("hex", "cells"):
        r = 24 if style == "hex" else 30
        for row in range(H // r + 2):
            for col in range(W // (r * 2) + 2):
                x, y = col * r * 2 + (row % 2) * r, row * r * 1.72
                if style == "hex":
                    pts = [tuple(at(x + math.cos(a / 3 * math.pi + .524) * r, y + math.sin(a / 3 * math.pi + .524) * r))
                           for a in range(6)]
                    d.polygon(pts, outline=faint)
                else:
                    x, y, q = x + rng.randint(-8, 8), y + rng.randint(-8, 8), rng.randint(14, 24)
                    d.ellipse(at(x - q, y - q * .8, x + q, y + q * .8), outline=faint)
                    d.ellipse(at(x - 4, y - 4, x + 4, y + 4), fill=faint)
    elif style in ("bubbles", "rings"):
        if style == "bubbles":
            for _ in range(34):
                x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(3, 22)
                d.ellipse(at(x - r, y - r, x + r, y + r), outline=faint)
                d.point(tuple(at(x - r // 2, y - r // 2)), fill=pal.ink)
        else:
            cx, cy = rng.randint(40, 230), rng.randint(130, 230)
            for r in range(40, 520, 36):
                d.ellipse(at(cx - r, cy - r, cx + r, cy + r), outline=mix(pal.bottom, pal.soft, .4), width=2 if chunky else 4)
    elif style == "paper":
        for _ in range(1500):
            x, y = rng.randint(0, W), rng.randint(0, H)
            d.line(at(x, y, x + rng.randint(0, 3), y), fill=mix(pal.bottom, rng.choice((pal.ground, WHITE)), .3))
        d.rectangle(at(5, 5, W - 6, H - 6), outline=pal.soft, width=2)
    elif style == "stone":
        for row, y in enumerate(range(0, H, 26)):
            for x in range(-40 + (row % 2) * 26, W, 52):
                c = mix(mix(pal.top, pal.bottom, y / H), pal.soft, rng.random() * .22)
                box(d, *at(x, y, x + 50, y + 24), c)
    elif style == "hills":
        d.ellipse(at(150, 40, 214, 104), fill=mix(pal.bottom, pal.a, .6))
        for i, base in enumerate((250, 300)):
            c = mix(pal.bottom, pal.ground, .45 + i * .3)
            for x in range(-30, W + 60, 70):
                r = rng.randint(45, 80)
                d.ellipse(at(x - r, base - r * .6, x + r, base + r * .6), fill=c)
            d.rectangle(at(0, base, W, H), fill=c)
    return img.resize((W, H), Image.NEAREST) if chunky else img


# ------------------------------------------------------------------ the base scene
DEFAULT_DESIGN = {"theme": "tech", "pal": "midnight", "bg": "plain", "fr": "full", "tr": "push", "lb": "leader",
                  "mv": "bob", "bd": "fine"}


class Scene:
    """One shot. prepare() draws what never changes; draw(img, d, t, k) adds the moving parts."""

    dy = 0
    repeat = 0  # how many earlier scenes of the video showed the same view

    def __init__(self, spec: dict, dur: float, seed: int, design: dict | None = None):
        self.s, self.dur, self.rng, self.seed = spec, dur, random.Random(seed), seed
        self.look = design or DEFAULT_DESIGN
        self.pal = Pal(self.look["pal"])
        self.ev, self.dev = spec["event"], spec.get("device", "")
        self.anchor, self.anchor2 = (150, 180), (110, 240)
        self.sprites: dict = {}
        self.first = False
        self.bg = self.prepare()

    def backdrop(self) -> Image.Image:
        return backdrop(self.pal, self.look["bg"], random.Random(self.seed), self.look["bd"] == "chunky")

    def prepare(self) -> Image.Image:
        return self.backdrop()

    def off(self, t: float, amp: float = 5) -> tuple[int, int]:
        """The small movement of the main subject; each video moves in its own way."""
        mv = self.look["mv"]
        if mv == "bob":
            return 0, int(round(math.sin(t * 2.4) * amp))
        if mv == "sway":
            return int(round(math.sin(t * 1.8) * amp * 1.6)), 0
        if mv == "pulse":
            return 0, -int(abs(math.sin(t * 3.2)) * amp)
        return 0, 0

    def frame(self, t: float) -> Image.Image:
        k = min(1.0, t / max(.1, self.dur))
        img = self.bg.copy()
        self.draw(img, ImageDraw.Draw(img), t, k)
        return img

    def draw(self, img, d, t, k):
        raise NotImplementedError


def number_in(text_: str) -> str:
    m = re.search(r"\d[\d.,]*\s?(?:%|percent|million|billion|times|x\b)?", text_ or "")
    return m.group(0).strip(" .,").replace("percent", "%") if m else ""


def wrap(s: str, n: int, lines: int = 2) -> list[str]:
    out, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return [x[:n] for x in out + [cur] if x][:lines]


def caption(d, x, y, s, col=WHITE, k=2, back=INK):
    """A short word in a dark box, centred at x and kept inside the safe area."""
    s = pixel_text(s)[:14]
    if not s:
        return
    w = text_w(s, k)
    x = min(max(x - w / 2, 8), 232 - w)
    d.rectangle((x - 4, y - 3, x + w + 4, y + 7 * k + 2), fill=back)
    text(d, x, y, s, col, k, None)
