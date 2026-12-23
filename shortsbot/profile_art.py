"""The channel's logo, banner and watermark, drawn as crisp pixel art (colours and subject per niche)."""

from __future__ import annotations

import math
import random
import re
import textwrap
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw

from . import pixelkit as pk
from . import style, topic_art

SIZE = 50                       # the icon is drawn on a 50x50 grid and only ever enlarged by whole numbers
BANNER = (2560, 1440)
SAFE = (507, 508, 2053, 931)    # what every screen shows (1546x423, centred)

# Who the channel is about.
_SUBJECTS = {
    "history": r"histor|tarih|ancient|antik|empire|imparator|civili|medeni|\bwar\b|savaş",
    "chemistry": r"chemi|kimya|element|molecul|molekül|reaction|tepkime",
    "biology": r"biolog|biyoloji|\banimal|hayvan|human body|insan vücu|\bcells?\b|hücre|nature|doğa|life science|anatom",
    "tech": r"\btech|technolog|teknoloji|gadget|software|yazılım|computer|bilgisayar|phone|telefon|\bai\b|elektroni",
}
# Topics new channels can get; looked at only when none of the above fits.
_MORE = {
    "space": r"\bspace\b|universe|planet|astronom|cosmos|cosmic|galax|uzay|evren\b",
    "psychology": r"psycholog|psikoloji|\bbrain|\bmind\b|beyin",
    "geography": r"geograph|coğrafya|\bmaps?\b|\bcountries\b|ülkeler",
    "ocean": r"\bocean|\bsea\b|\bmarine|okyanus|deniz",
    "engineering": r"engineer|mühendis|\bmachines?\b|makine",
    "mythology": r"mytholog|mitoloji|\bmyths?\b|legends\b|efsane",
    "physics": r"physics|fizik|quantum|kuantum",
    "food": r"\bfoods?\b|cooking|\bkitchen|yemek|mutfak",
    "language": r"\blanguages?\b|\bwords?\b|etymolog|idiom|kelime",
    "math": r"\bmaths?\b|mathemat|matematik|\bnumbers\b",
}
# background top, background bottom, faint pattern, main, second, highlight; a second set for "draw again"
_LOOKS = {
    "tech": (((14, 18, 46), (32, 54, 112), (52, 78, 146), (82, 226, 255), (52, 120, 246), (255, 206, 72)),
             ((30, 14, 58), (74, 34, 112), (112, 70, 154), (96, 236, 255), (150, 98, 246), (255, 128, 200))),
    "biology": (((8, 48, 34), (30, 108, 66), (56, 140, 88), (130, 240, 120), (255, 126, 96), (255, 224, 110)),
                ((6, 56, 66), (20, 122, 126), (52, 156, 154), (150, 250, 170), (255, 120, 150), (255, 232, 130))),
    "chemistry": (((48, 16, 76), (112, 40, 128), (146, 76, 162), (172, 255, 84), (255, 96, 196), (96, 236, 255)),
                  ((12, 28, 70), (40, 70, 148), (74, 108, 184), (255, 138, 48), (96, 236, 255), (255, 224, 110))),
    "history": (((74, 22, 20), (146, 56, 34), (170, 88, 52), (244, 220, 164), (208, 160, 96), (255, 206, 72)),
                ((42, 34, 60), (108, 70, 86), (138, 100, 112), (240, 216, 170), (200, 140, 96), (255, 196, 84))),
    "generic": (((70, 30, 14), (168, 82, 28), (192, 114, 52), (255, 222, 90), (255, 148, 56), (255, 246, 210)),
                ((20, 40, 92), (48, 100, 168), (84, 136, 196), (255, 222, 90), (255, 138, 48), (255, 246, 210))),
    **topic_art.LOOKS,
}
# pixel accents above / below a letter, as (x, y) on the 5x7 glyph
_ACCENTS = {"\u0307": ((2, -2),), "\u0308": ((1, -2), (3, -2)), "\u0306": ((1, -3), (2, -2), (3, -3)),
            "\u0327": ((2, 7), (1, 8)), "\u0301": ((3, -3), (2, -2)), "\u0300": ((1, -3), (2, -2)),
            "\u0302": ((1, -2), (2, -3), (3, -2)), "\u0303": ((1, -2), (2, -3), (3, -2), (4, -3))}


def subject(ch: dict, title: str = "") -> str:
    """The name decides, else the niche; several subjects at once are "generic"."""
    for text in (f"{title} {ch.get('name', '')}", str(ch.get("niche") or "")):
        for group in (_SUBJECTS, _MORE):
            found = [k for k, rx in group.items() if re.search(rx, text.lower())]
            if found:
                return found[0] if len(found) == 1 else "generic"
    return "generic"


def signature(ch: dict, title: str) -> str:
    """Changes when the pictures must be drawn again: name, subject or style."""
    return "|".join((title, subject(ch, title), style.resolve(ch)["accent"]))


def drawable(text: str) -> bool:
    return bool(pk.pixel_text(text))


# ------------------------------------------------------------------ text with accents
def _letters(text: str, turkish: bool = False) -> list[tuple[str, str]]:
    """[(glyph, accent)] in upper case, so names keep their dots and hooks ([] when it can't be drawn)."""
    if not drawable(text):
        return []
    if turkish or re.search("[ğışĞİŞ]", text):
        text = text.replace("i", "İ").replace("ı", "I")
    out = []
    for c in unicodedata.normalize("NFC", text.upper().replace("ß", "SS")):
        parts = unicodedata.normalize("NFD", c)
        if parts[0] == " " or pk.pixel_text(parts[0]) == parts[0]:
            out.append((parts[0], next((m for m in parts[1:] if m in _ACCENTS), "")))
    return out if "".join(g for g, _ in out).strip() else []


def _write(d, x: int, y: int, letters: list, col, k: int) -> None:
    for i, (glyph, accent) in enumerate(letters):
        cx = x + i * 6 * k
        for ox, oy, c in ((k // 2 + 1, k // 2 + 1, pk.INK), (0, 0, col)):
            if glyph != " ":
                pk.text(d, cx + ox, y + oy, glyph, c, k, None)
            for px, py in _ACCENTS.get(accent, ()):
                d.rectangle((cx + ox + px * k, y + oy + py * k, cx + ox + px * k + k - 1, y + oy + py * k + k - 1),
                            fill=c)


# ------------------------------------------------------------------ the subjects
def _bolt(d, col):
    d.polygon([(27, 16), (19, 27), (24, 27), (22, 35), (31, 22), (26, 22), (29, 16)], fill=col)


def _tech(d, main, second, high):
    """A processor chip with a spark."""
    for p in (14, 22, 30):
        for box in ((p, 2, p + 5, 11), (p, 38, p + 5, 47), (2, p, 11, p + 5), (38, p, 47, p + 5)):
            d.rectangle(box, fill=high, outline=pk.INK)
    d.rectangle((8, 8, 41, 41), fill=pk.INK)
    d.rectangle((10, 10, 39, 39), fill=second)
    d.rectangle((14, 14, 35, 35), fill=pk.INK)
    d.rectangle((15, 15, 34, 34), fill=main)
    d.line((10, 10, 39, 10), fill=main)
    _bolt(d, pk.INK)


def _biology(d, main, second, high):
    """A turning double helix."""
    def at(y, side):
        phase = (y - 4) / 42 * math.tau
        return 24.5 + side * 15 * math.sin(phase), side * math.cos(phase)

    for y in (4, 10, 15, 20, 30, 35, 40, 46):  # the rungs, in two colours like base pairs
        a, b = sorted((at(y, 1)[0], at(y, -1)[0]))
        if b - a > 6:
            d.rectangle((a, y - 1, b, y + 1), fill=pk.INK)
            d.line((a, y, 24, y), fill=high)
            d.line((25, y, b, y), fill=pk.WHITE)
        else:
            d.line((a, y, b, y), fill=high)
    dots = [(at(y / 2, side), y / 2, col) for y in range(6, 95) for side, col in ((-1, second), (1, main))]
    for front in (False, True):  # the far halves first, so the near ones cross over them
        half = [(x, y, col) for (x, z), y, col in dots if (z >= 0) == front]
        for r, ink in ((3.5, True), (2.5, False)):
            for x, y, col in half:
                col = pk.INK if ink else col
                d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def _chemistry(d, main, second, high):
    """A flask with a boiling liquid."""
    body = [(19, 4), (30, 4), (30, 18), (46, 42), (45, 46), (42, 48), (7, 48), (4, 46), (3, 42), (19, 18)]
    d.polygon(body, fill=(226, 244, 255), outline=pk.INK)
    d.polygon([(14, 29), (35, 29), (43, 42), (41, 45), (8, 45), (6, 42)], fill=main)
    d.line((14, 29, 35, 29), fill=pk.WHITE)
    d.line(body + body[:1], fill=pk.INK, width=2)
    d.rectangle((16, 2, 33, 6), fill=second, outline=pk.INK)
    for x, y, r in ((17, 38, 3), (29, 40, 2), (27, 33, 2), (35, 39, 1)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=pk.mix(main, pk.WHITE, .7), outline=pk.INK)
    for x, y, r, c in ((25, 22, 2, main), (23, 14, 2, high), (39, 13, 4, second), (8, 16, 3, high)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=c, outline=pk.INK)


def _history(d, main, second, high):
    """A temple with columns."""
    d.polygon([(25, 3), (48, 17), (2, 17)], fill=main, outline=pk.INK)
    d.ellipse((22, 9, 28, 15), fill=high, outline=pk.INK)
    d.rectangle((4, 17, 45, 21), fill=second, outline=pk.INK)
    for x in (7, 17, 27, 37):
        d.rectangle((x, 22, x + 5, 39), fill=main, outline=pk.INK)
        d.line((x + 3, 24, x + 3, 37), fill=second)
    d.rectangle((4, 39, 45, 43), fill=second, outline=pk.INK)
    d.rectangle((1, 43, 48, 47), fill=main, outline=pk.INK)


def _generic(d, main, second, high):
    """A light bulb: something new to learn."""
    for a in (180, 225, 270, 315, 0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.line((24.5 + c * 19, 20 + s * 17, 24.5 + c * 24, 20 + s * 21), fill=high, width=3)
    d.ellipse((11, 6, 38, 33), fill=main, outline=pk.INK, width=2)
    d.polygon([(17, 29), (32, 29), (30, 37), (19, 37)], fill=main)
    d.line((17, 30, 19, 37), fill=pk.INK, width=2)
    d.line((32, 30, 30, 37), fill=pk.INK, width=2)
    d.line((21, 36, 20, 22, 24, 26, 29, 22, 28, 36), fill=second, width=2)
    for y in (37, 41):
        d.rectangle((18, y, 31, y + 3), fill=pk.STEEL, outline=pk.INK)
    d.rectangle((21, 45, 28, 48), fill=pk.DGREY, outline=pk.INK)
    d.rectangle((16, 11, 19, 16), fill=pk.WHITE)


_ICONS = {"tech": _tech, "biology": _biology, "chemistry": _chemistry, "history": _history, "generic": _generic,
          **topic_art.ICONS}


def _colours(ch: dict, kind: str, n: int):
    top, bottom, soft, main, second, high = _LOOKS[kind][n % len(_LOOKS[kind])]
    accent = style.resolve(ch)["accent"]
    high = pk.mix(high, tuple(int(accent[i:i + 2], 16) for i in (1, 3, 5)), .25)  # a touch of the video style
    return top, bottom, soft, main, second, high


def icon(ch: dict, title: str = "", n: int = 0) -> Image.Image:
    """The 50x50 subject picture on a transparent background."""
    kind = subject(ch, title)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    _ICONS[kind](d, *_colours(ch, kind, n)[3:])
    return img


# ------------------------------------------------------------------ the three pictures
def logo(ch: dict, title: str = "", n: int = 0) -> Image.Image:
    """800x800; YouTube shows it as a circle, down to very small."""
    kind = subject(ch, title)
    top, bottom, soft = _colours(ch, kind, n)[:3]
    img = Image.new("RGB", (80, 80), top)
    d = ImageDraw.Draw(img)
    for r, k in ((40, .25), (34, .5), (28, .8)):
        d.ellipse((40 - r, 40 - r, 39 + r, 39 + r), fill=pk.mix(top, bottom, k))
    art = icon(ch, title, n)
    img.paste(art, (15, 15), art)
    return img.resize((800, 800), Image.NEAREST)


def watermark(ch: dict, title: str = "", n: int = 0) -> Image.Image:
    return icon(ch, title, n).resize((150, 150), Image.NEAREST)


def background(ch: dict, title: str = "", n: int = 0) -> Image.Image:
    """The banner without its content, at a quarter of the size (640x360)."""
    kind = subject(ch, title)
    top, bottom, soft = _colours(ch, kind, n)[:3]
    img = Image.new("RGB", (640, 360), top)
    pk.dither(img, 0, 0, 640, 360, top, bottom, bands=12)
    d = ImageDraw.Draw(img)
    faint, rng = pk.mix(bottom, soft, .55), random.Random(f"{title}|{n}")
    for gy in range(0, 360, 40):
        for gx in range(0, 640, 40):
            x, y = gx + rng.randint(4, 30), gy + rng.randint(4, 30)
            if kind == "tech":  # circuit traces
                d.line((x - 16, y, x, y, x + 8, y + 8, x + 8, y + 16), fill=faint)
                d.rectangle((x + 6, y + 16, x + 10, y + 20), outline=faint)
            elif kind == "biology":  # cells
                r = rng.randint(5, 13)
                d.ellipse((x - r, y - r, x + r, y + r * .8), outline=faint)
                d.ellipse((x - 2, y - 2, x + 1, y + 1), fill=faint)
            elif kind == "chemistry":  # bonded atoms
                x2, y2 = x + rng.choice((-16, 16)), y + rng.choice((-10, 10))
                d.line((x, y, x2, y2), fill=faint)
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=faint)
                d.ellipse((x2 - 2, y2 - 2, x2 + 2, y2 + 2), outline=faint)
            elif kind == "history":  # stone blocks
                d.rectangle((gx + (gy // 40 % 2) * 20, gy, gx + (gy // 40 % 2) * 20 + 37, gy + 37),
                            outline=pk.mix(top, faint, rng.uniform(.25, .7)))
            elif kind in topic_art.ICONS:
                topic_art.pattern(d, kind, gx, gy, x, y, faint, rng)
            else:  # stars
                d.line((x - 3, y, x + 3, y), fill=faint)
                d.line((x, y - 3, x, y + 3), fill=faint)
    return img


def _splits(words: list[str]) -> list[list[str]]:
    """The text on one line, then on two (the most even break first)."""
    two = [[" ".join(words[:i]), " ".join(words[i:])] for i in range(1, len(words))]
    return [[" ".join(words)]] + sorted(two, key=lambda x: max(map(len, x)))


def _text_block(title: str, tagline: str, high, turkish: bool, width: int = 266, height: int = 92):
    """Name and tagline as one transparent picture, as big as fits next to the icon."""
    names, tags = _splits(title.split()), _splits(tagline.split()) if tagline.split() else [[]]
    sizes = [(k, n, tk) for tk in (2, 1) for k in (6, 5, 4, 3, 2) for n in (1, 2)]
    sizes += [(k, n, 1) for k in (2, 1) for n in (3, 4)]  # very long names
    for k, n, tk in sizes:
        wrapped = [textwrap.wrap(title, width // (6 * k))] if n > 2 else names
        for name in (x for x in wrapped if len(x) == n):
            for tag in tags:
                rows, small = [_letters(x, turkish) for x in name], [_letters(x, turkish) for x in tag]
                if not all(rows) or not all(small) or any(len(r) * 6 * k > width for r in rows) \
                        or any(len(r) * 6 * tk > width for r in small):
                    continue
                layer = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
                d = ImageDraw.Draw(layer)
                d.fontmode = "1"
                y = 40
                for row in rows:
                    _write(d, 4, y, row, pk.WHITE, k)
                    y += 10 * k
                if small:
                    d.rectangle((4, y - k + 1, 63, y - k + 3), fill=high)
                    y += 7
                    for row in small:
                        _write(d, 4, y, row, high, tk)
                        y += 10 * tk
                box = layer.getbbox()
                if box[3] - box[1] <= height:
                    return layer.crop(box)
    return None


def banner(ch: dict, title: str, tagline: str = "", n: int = 0) -> Image.Image:
    """2560x1440. Everything that matters is inside SAFE; the rest is background only."""
    high = _colours(ch, subject(ch, title), n)[5]
    img = background(ch, title, n)
    turkish = ch.get("content_language") == "tr"
    block = None
    if title.split():
        block = _text_block(title, tagline, high, turkish) or _text_block(title, "", high, turkish)
    x = (640 - 100 - (18 + block.width if block else 0)) // 2
    art = icon(ch, title, n).resize((100, 100), Image.NEAREST)
    img.paste(art, (x, 130), art)
    if block:
        img.paste(block, (x + 118, 180 - block.height // 2), block)
    return img.resize(BANNER, Image.NEAREST)


def save(ch: dict, title: str, tagline: str, paths: dict[str, Path], n: int = 0) -> None:
    pictures = {"logo": logo(ch, title, n), "banner": banner(ch, title, tagline, n),
                "watermark": watermark(ch, title, n)}
    for key, img in pictures.items():
        paths[key].parent.mkdir(parents=True, exist_ok=True)
        tmp = paths[key].with_suffix(".tmp")
        img.save(tmp, "PNG")
        tmp.replace(paths[key])
