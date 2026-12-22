"""2.0 pixel animation: draws a whole Short as 8-bit "look inside the device" scenes.

No stock footage, no AI video, no graphics card: every frame is drawn small (270x480) with Pillow and
ffmpeg enlarges it 4x without blur. The AI only picks scenes from a fixed list (see SCENE_SCHEMA); if it
picks badly or not at all, `scenes_for` chooses them from the words of the script.

A scene = {"view", "device", "event", "label", "label2", "time", "value"}.
"""

from __future__ import annotations

import logging
import math
import random
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw

log = logging.getLogger("shortsbot")

W, H, SCALE, FPS = 270, 480, 4, 30

DEVICES = ("phone", "laptop", "watch", "earbuds", "tv", "router", "pc", "console", "camera", "battery",
           "charger", "keyboard", "server", "satellite", "robot", "car", "card")
VIEWS = ("outside", "board", "battery", "screen", "memory", "signal", "cable", "lens", "motor", "network",
         "lock", "number", "compare")
EVENTS = ("idle", "drop", "water", "heat", "cold", "charge", "tap", "signal", "hack", "slow", "fast", "crack",
          "flow", "grow", "vibrate", "scan", "block", "off")

SCENE_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "view": {"type": "string", "enum": list(VIEWS)},
            "device": {"type": "string", "enum": list(DEVICES)},
            "event": {"type": "string", "enum": list(EVENTS)},
            "label": {"type": "string"},
            "label2": {"type": "string"},
            "time": {"type": "string"},
            "value": {"type": "string"},
        },
        "required": ["view", "device", "event", "label", "label2", "time", "value"],
        "additionalProperties": False,
    },
}

PROMPT = (
    "- scenes: the pixel-art animation, one scene per sentence of the script, in the same order. The style is"
    " 'look inside the device': scene 1 shows an everyday event from OUTSIDE (view outside) with the action"
    " already happening, then the camera goes INSIDE and shows the cause step by step; the last scene returns"
    " outside so the video loops. Use at least 4 different views and never the same view and event twice in a"
    " row.\n"
    "  view: outside (the device in a real place) / board (chips and circuits) / battery (layers and ions) /"
    " screen (glass, touch grid, pixels) / memory (RAM and storage cells) / signal (antenna, tower, wifi) /"
    " cable (data or power in a wire) / lens (camera light path) / motor (speaker or vibration coil) /"
    " network (AI, cloud, internet nodes) / lock (privacy, security) / number (one big number) /"
    " compare (two things side by side).\n"
    "  event: what happens in that scene; pick the one that literally matches the sentence.\n"
    "  label, label2: names of the part being shown, 1-2 words, max 14 letters, or an empty string."
    " For compare they are the names of the two sides.\n"
    "  time: a time jump such as '2 SECONDS' or '3 YEARS' when time passes, else an empty string.\n"
    "  value: only for number (e.g. '80%', '3 BILLION') and compare (e.g. '20|80'), else an empty string."
    " Never invent a number that is not in the script.\n"
)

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
        h = max(1, r // 3)
        dr.rectangle((x - r // 2, y - r // 2, x - r // 2 + h - 1, y - r // 2 + h - 1), fill=mix(col, WHITE, .75))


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


# ------------------------------------------------------------------ devices (sprites, front view)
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
class Scene:
    """One shot. prepare() draws what never changes; draw(img, t, k) adds the moving parts."""

    def __init__(self, spec: dict, dur: float, seed: int):
        self.s, self.dur, self.rng = spec, dur, random.Random(seed)
        self.seed = seed
        self.ev, self.dev = spec["event"], spec["device"]
        self.anchor, self.anchor2 = (150, 190), (110, 260)
        self.sprites: dict = {}
        self.first = False
        self.bg = self.prepare()

    def prepare(self) -> Image.Image:
        return Image.new("RGB", (W, H), NIGHT)

    def frame(self, t: float) -> Image.Image:
        k = min(1.0, t / max(.1, self.dur))
        img = self.bg.copy()
        self.draw(img, ImageDraw.Draw(img), t, k)
        return img

    def draw(self, img, d, t, k):
        raise NotImplementedError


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


class Number(Scene):
    """One big number that counts up inside a glowing ring."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        dither(img, 0, 0, W, H, (30, 12, 60), (120, 36, 96), bands=12)
        self.raw = pixel_text(self.s.get("value") or "") or "?"
        m = re.search(r"\d+(?:[.,]\d+)?", self.raw)
        self.num = m
        return img

    def draw(self, img, d, t, k):
        for i in range(18):
            a = i * math.pi / 9 + t * .3
            pts = [(135 + math.cos(a + o) * r, 218 + math.sin(a + o) * r) for o, r in ((0, 40), (-.08, 330), (.08, 330))]
            d.polygon(pts, fill=(150, 48, 116))
        q = ease(min(1, t / 1.0))
        d.ellipse((38, 121, 232, 315), fill=INK)
        d.ellipse((43, 126, 227, 310), fill=(30, 22, 66))
        d.arc((48, 131, 222, 305), -90, -90 + 360 * q, fill=GOLD, width=8)
        s = self.raw
        if self.num:
            n = self.num.group(0)
            if "." not in n and "," not in n:
                s = s[:self.num.start()] + str(int(int(n) * q)) + s[self.num.end():]
        lines, cur = [], ""
        for w in s.split():
            if cur and len(cur) + len(w) >= 7:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        lines = (lines + [cur])[:3]
        sizes = [max(1, min(7 if len(x) <= 3 else 5, 156 // max(1, len(x) * 6))) for x in lines]
        y = 218 - sum(z * 9 for z in sizes) / 2
        for x, z in zip(lines, sizes):
            text(d, 135 - text_w(x, z) / 2, y, x, WHITE if z >= max(sizes) else CYAN, z)
            y += z * 9
        if t > 1.0 and t < 1.7:
            for i in range(22):
                a, r = i * .285, 96 + (t - 1) * 130
                d.rectangle((135 + math.cos(a) * r, 218 + math.sin(a) * r, 138 + math.cos(a) * r, 221 + math.sin(a) * r),
                            fill=(GOLD, CYAN, PINK)[i % 3])


class Compare(Scene):
    """Two sides with growing bars."""

    def prepare(self):
        img = Image.new("RGB", (W, H), NIGHT)
        dither(img, 0, 0, 134, H, (16, 40, 90), (28, 84, 150), bands=9)
        dither(img, 136, 0, W, H, (92, 22, 48), (170, 48, 66), bands=9)
        d = ImageDraw.Draw(img)
        d.rectangle((133, 0, 137, H), fill=INK)
        nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", self.s.get("value") or "")]
        self.vals = nums[:2] if len(nums) >= 2 and max(nums[:2]) > 0 else None
        self.h = [max(.12, v / max(self.vals)) for v in self.vals] if self.vals else [.4, .85]
        self.anchor = None
        return img

    def draw(self, img, d, t, k):
        for i, (x, c) in enumerate(((67, CYAN), (203, GOLD))):
            q = ease(min(1, max(0, t - .15 - i * .35) / .9))
            h = 190 * self.h[i] * q
            box(d, x - 34, 336 - max(4, h), x + 34, 336, c)
            for y in range(int(336 - h) + 12, 330, 14):
                d.line((x - 30, y, x + 30, y), fill=mix(c, INK, .18))
            d.rectangle((x - 48, 336, x + 48, 341), fill=INK)
            if self.vals:
                v = self.vals[i] * q
                s = str(int(round(v))) if self.vals[i] == int(self.vals[i]) else f"{v:.1f}"
                text(d, x - text_w(s, 3) / 2, 336 - h - 28, s, WHITE, 3)
            name = pixel_text(self.s.get("label" if i == 0 else "label2") or "")[:18]
            y = 350
            for w in _wrap(name, 10):
                text(d, x - text_w(w, 2) / 2, y, w, WHITE, 2)
                y += 17


def _wrap(s: str, n: int) -> list[str]:
    out, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return [x[:n] for x in out + [cur] if x][:2]


KINDS = {"outside": Outside, "board": Board, "battery": BatteryIn, "screen": ScreenIn, "memory": Memory,
         "signal": Signal, "cable": Cable, "lens": Lens, "motor": Motor, "network": Network, "lock": Lock,
         "number": Number, "compare": Compare}


# ------------------------------------------------------------------ choosing scenes
_VIEW_WORDS = (
    ("battery", r"batter|charg(?:e|ing)|lithium|\bion|mah\b|akku|bater|pil\b|sarj"),
    ("memory", r"\bram\b|memory|storage|\bssd\b|cache|apps? open|background app|hafiza|speicher|memoria"),
    ("screen", r"screen|display|pixel|touch|glass|oled|ekran|bildschirm|pantalla"),
    ("signal", r"wi-?fi|signal|antenna|5g|4g|bluetooth|tower|gps|network bar|sinyal"),
    ("cable", r"cable|wire|usb|hdmi|fiber|ocean|kablo|kabel"),
    ("lens", r"camera|lens|photo|sensor light|kamera|foto"),
    ("motor", r"speaker|vibrat|sound|microphone|motor|hoparlor"),
    ("lock", r"privacy|secur|password|hack|spy|track|steal|scam|virus|permission|gizli|sifre"),
    ("network", r"\bai\b|chatgpt|gemini|claude|algorithm|cloud|internet|google|server|neural|yapay"),
    ("board", r"chip|processor|cpu|gpu|circuit|electr|transistor|heat|hot|water|islemci"),
)
_EVENT_WORDS = (
    ("water", r"water|wet|rain|liquid|\bsink|toilet|pool|moist|su(?:ya|yun)\b"),
    ("heat", r"heat|hot\b|burn|fire|warm|overheat|temperature|explod|isin|yan[ıi]"),
    ("cold", r"cold|freez|\bice\b|winter|soguk"),
    ("crack", r"crack|broke|shatter|smash|kir[ıi]l"),
    ("drop", r"\bdrop|\bfall|\bfell\b|dus(?:er|tu|unce)"),
    ("charge", r"charg|plug|sarj"),
    ("hack", r"hack|spy|steal|track|scam|virus|malware|secretly"),
    ("block", r"block|stop|disable|turn(?:ing)? off|never|can't|cannot|prevent"),
    ("slow", r"slow|lag|wait|drain|old\b|yavas"),
    ("fast", r"fast|speed|quick|instant|boost|hizli"),
    ("grow", r"swell|grow|expand|full|fill|more and more|sis(?:er|me)"),
    ("tap", r"\btap|touch|swipe|press|click|setting"),
    ("vibrate", r"vibrat|buzz|shake"),
    ("scan", r"scan|check|detect|find"),
    ("signal", r"signal|wi-?fi|bluetooth|5g|gps"),
)
_DEVICE_WORDS = (
    ("laptop", r"laptop|macbook|notebook"), ("keyboard", r"keyboard"), ("watch", r"\bwatch"),
    ("earbuds", r"earbud|airpod|headphone"), ("tv", r"\btv\b|television"), ("router", r"router|wi-?fi"),
    ("console", r"console|playstation|ps5|xbox|controller|game"), ("pc", r"\bpc\b|gpu|computer|windows"),
    ("server", r"server|data ?cent|cloud"), ("satellite", r"satellite|gps|space"), ("car", r"\bcar\b|tesla|vehicle"),
    ("robot", r"robot|\bai\b|chatgpt"), ("camera", r"\bcamera\b"), ("card", r"ssd|sd card|sim card"),
)


def _match(table, s, default):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c)).replace("ı", "i")
    return next((name for name, rx in table if re.search(rx, s)), default)


def scenes_for(sentences: list[str], planned: list | None = None, topic: str = "") -> list[dict]:
    """One clean scene per sentence: the AI's choice where valid, else chosen from the words."""
    planned = [x for x in planned or [] if isinstance(x, dict)]
    main = _match(_DEVICE_WORDS, topic + " " + " ".join(sentences[:2]), "phone")
    out: list[dict] = []
    n = len(sentences)
    for i, s in enumerate(sentences):
        # the AI may return more or fewer scenes than sentences: spread them over the script
        p = planned[min(len(planned) - 1, i * len(planned) // max(1, n))] if planned else {}
        view = p.get("view") if p.get("view") in KINDS else (
            "outside" if i in (0, n - 1) else _match(_VIEW_WORDS, s, _match(_VIEW_WORDS, topic, "board")))
        ev = p.get("event") if p.get("event") in EVENTS else _match(_EVENT_WORDS, s, "idle" if view == "outside" else "flow")
        dev = p.get("device") if p.get("device") in DEVICES else main
        sc = {"view": view, "device": dev, "event": ev,
              **{k: str(p.get(k) or "")[:18] for k in ("label", "label2", "time", "value")}}
        if view == "number" and not re.search(r"\d", sc["value"]):
            m = re.search(r"\d[\d.,]*\s?(?:%|percent|million|billion|times|x)?", s)
            sc["value"] = m.group(0).replace("percent", "%") if m else ""
            if not m:
                sc["view"] = "board"
        if out and (out[-1]["view"], out[-1]["event"]) == (sc["view"], sc["event"]) and i < n - 1:
            alt = _match(_VIEW_WORDS, s, "")
            sc["view"] = alt if alt and alt != sc["view"] else {"board": "network", "outside": "board"}.get(sc["view"], "board")
        out.append(sc)
    if out and out[0]["view"] != "outside":
        out[0]["view"] = "outside"
    return out


def cut_points(cues: list[dict], sentences: list[str], dur: float) -> list[float]:
    """When each sentence starts, from the voice timings (cues = [{start, end, text}])."""
    words = [len(s.split()) for s in sentences]
    total = sum(words) or 1
    cue_words = [(c["start"], c["end"], max(1, len(c["text"].split()))) for c in cues]
    have = sum(x[2] for x in cue_words) or 1
    out, acc = [], 0
    for w in words:
        target, seen, at = acc / total * have, 0, 0.0
        for a, b, n in cue_words:
            if seen + n > target + 1e-6:
                at = a + (b - a) * (target - seen) / n
                break
            seen += n
        out.append(at)
        acc += w
    if out:
        out[0] = 0.0
    return [min(x, max(0.0, dur - .5)) for x in out]


def split_sentences(script: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?…。！？])\s+|\n+|(?<=[。！？])", script or "") if p.strip()]
    out: list[str] = []
    for p in parts:  # join one- and two-word fragments with the sentence before
        if out and (len(p.split()) < 3 or len(out[-1].split()) < 3) and " " in p + " ":
            out[-1] += " " + p
        else:
            out.append(p)
    return out or [script or ""]


# ------------------------------------------------------------------ whole video
def _overlay(img, sc: Scene, t: float) -> None:
    d = ImageDraw.Draw(img)
    s = sc.s
    late = 2.2 if sc.first else 0  # the hook text has the first seconds for itself
    if s.get("time") and t > late:
        lab = pixel_text(s["time"])[:16]
        if lab and (t > late + .8 or int(t * 10) % 2):
            w = text_w(lab, 2) + 28
            d.rectangle((10, 40, 14 + w, 62), fill=INK)
            d.polygon([(16, 45), (16, 57), (23, 51)], fill=GOLD)
            d.polygon([(23, 45), (23, 57), (30, 51)], fill=GOLD)
            text(d, 35, 44, lab, WHITE, 2)
    if s["view"] in ("compare", "number"):
        return
    used = []
    for i, (key, anchor) in enumerate((("label", sc.anchor), ("label2", sc.anchor2))):
        lab = pixel_text(s.get(key) or "")[:14]
        start = late + .45 + i * .55
        if not lab or not anchor or t < start or s["view"] == "outside" and i:
            continue
        q = ease((t - start) / .3)
        ax, ay = anchor
        w = text_w(lab, 2)
        right = ax > W // 2
        x = W - w - 14 if right else 12
        y = (76 if s["view"] != "outside" else 70) if i == 0 else 380
        if any(abs(y - u) < 20 for u in used):
            y += 26
        used.append(y)
        ex, ey = x + w / 2, y + (18 if ay > y else -3)
        d.line((ax, ay, ax + (ex - ax) * q, ay + (ey - ay) * q), fill=INK, width=4)
        d.line((ax, ay, ax + (ex - ax) * q, ay + (ey - ay) * q), fill=WHITE, width=2)
        d.ellipse((ax - 3, ay - 3, ax + 3, ay + 3), fill=WHITE, outline=INK)
        if q >= 1:
            d.rectangle((x - 5, y - 4, x + w + 5, y + 17), fill=INK)
            d.rectangle((x - 5, y - 4, x + w + 5, y - 3), fill=CYAN)
            text(d, x, y, lab, WHITE, 2, None)


def _zoom(img: Image.Image, z: float, cx: int = W // 2, cy: int = 214) -> Image.Image:
    w, h = W / z, H / z
    x, y = min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h)
    return img.resize((W, H), Image.NEAREST, box=(x, y, x + w, y + h))


LOOP_FRAMES = 10  # the last third of a second turns into the first picture, so the restart is not visible


def close_loop(img, opening, scenes: list[dict], q: float, join):
    """The end of the video meets its beginning: a soft blend when the last scene shows the same thing as the
    first one, otherwise the normal change of scene."""
    a, b = scenes[0], scenes[-1]
    same = a["view"] == b["view"] and a.get("object", a.get("device")) == b.get("object", b.get("device"))
    return Image.blend(img, opening, ease(q)) if same else join(img, opening, q)


def _push(a, b, q):
    shift = int(W * (1 - ease(q)))
    if not shift:
        return b
    page = Image.new("RGB", (W, H), INK)
    page.paste(a, (shift - W, 0))
    page.paste(b, (shift, 0))
    return page


def frames(scenes: list[dict], starts: list[float], dur: float, seed: int = 0, loop: bool = True):
    """Yield every frame as raw RGB bytes. One scene is kept in memory at a time."""
    cur, sc, prev_last = -1, None, None
    ends = starts[1:] + [dur]
    total, opening = int(dur * FPS), None
    for f in range(total):
        now = f / FPS
        i = max(j for j, s in enumerate(starts) if s <= now + 1e-6)
        if i != cur:
            if sc is not None:
                prev_last = sc.frame(now - starts[cur])
            cur = i
            sc = KINDS[scenes[i]["view"]](scenes[i], max(.5, ends[i] - starts[i]), seed * 31 + i * 7 + 1)
            sc.first = i == 0
        t = now - starts[i]
        img = sc.frame(t)
        inside = scenes[i]["view"] != "outside"
        if i and t < .3 and prev_last is not None:  # dive into / out of the device
            q = t / .3
            if inside and scenes[i - 1]["view"] == "outside":
                img = _zoom(prev_last, 1 + 7 * (q / .55) ** 2) if q < .55 else _zoom(img, 1.6 - .6 * (q - .55) / .45)
            else:
                img = _push(prev_last, img, q)
        else:
            _overlay(img, sc, t)
        if scenes[i]["event"] in ("drop", "crack") and .15 < t < .9 and not inside:
            hit = min(.62, sc.dur * .35)
            if 0 <= t - hit < .28:  # impact shake
                a = int(7 * (1 - (t - hit) / .28))
                moved = Image.new("RGB", (W, H), INK)
                moved.paste(img, (a * (1 if f % 2 else -1), a // 2 * (1 if f % 4 < 2 else -1)))
                img = moved
        if opening is None:
            opening = img.copy()
        closing = f - (total - LOOP_FRAMES) + 1 if loop else 0
        if closing > 0:
            img = close_loop(img, opening, scenes, closing / LOOP_FRAMES, _push)
        yield img.tobytes()


def render(ffmpeg: str, scenes: list[dict], starts: list[float], dur: float, out: Path, threads: int = 2,
           seed: int = 0, on_progress=None, loop: bool = True) -> Path:
    return encode(ffmpeg, frames(scenes, starts, dur, seed, loop), W, H, f"scale={W * SCALE}:{H * SCALE}:flags=neighbor", dur,
                  out, threads, on_progress)


def encode(ffmpeg: str, images, w: int, h: int, vf: str, dur: float, out: Path, threads: int = 2,
           on_progress=None) -> Path:
    """Pipe raw frames into a silent 1080x1920 video (the editor adds voice, captions and sound)."""
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", vf,
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", "-threads", str(threads), str(out)]
    flags = (0x08000000 | 0x00004000) if sys.platform == "win32" else 0
    errfile = out.with_suffix(".log")
    total = max(1, int(dur * FPS))
    with errfile.open("wb") as err:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err, creationflags=flags)
        try:
            for i, raw in enumerate(images):
                p.stdin.write(raw)
                if on_progress and i % 60 == 0:
                    on_progress(int(100 * i / total))
            p.stdin.close()
        except (BrokenPipeError, OSError):
            pass  # ffmpeg died: its message is in the log file
        except BaseException:
            p.kill()
            p.wait()
            raise
        code = p.wait(timeout=600)
    msg = errfile.read_text(encoding="utf-8", errors="replace")[-400:]
    errfile.unlink(missing_ok=True)
    if code or not out.exists() or out.stat().st_size < 10_000:
        raise RuntimeError(f"Animation failed: {msg or code}")
    return out
