"""Pixel icons, colours and banner patterns of the topics that new channels can get (see topics.py)."""

from __future__ import annotations

import math

from . import pixelkit as pk

INK, WHITE = pk.INK, pk.WHITE
RED = (240, 82, 72)
GREEN = (124, 214, 76)

# background top, background bottom, faint pattern, main, second, highlight; a second set for "draw again"
LOOKS = {
    "space": (((10, 8, 30), (44, 26, 92), (86, 66, 150), (255, 160, 84), (222, 96, 92), (255, 226, 130)),
              ((6, 16, 34), (18, 58, 92), (54, 104, 142), (122, 206, 255), (92, 124, 236), (255, 214, 120))),
    "psychology": (((92, 22, 62), (196, 66, 104), (222, 104, 136), (255, 232, 214), (255, 158, 178), (255, 214, 92)),
                   ((40, 30, 96), (104, 84, 190), (134, 114, 214), (244, 232, 255), (255, 150, 190), (255, 222, 110))),
    "geography": (((10, 60, 92), (44, 138, 164), (84, 170, 190), (112, 210, 98), (62, 134, 232), (255, 232, 130)),
                  ((88, 56, 22), (190, 138, 66), (212, 164, 96), (112, 200, 98), (62, 134, 222), (255, 240, 170))),
    "ocean": (((2, 22, 58), (0, 92, 140), (36, 128, 172), (104, 176, 246), (206, 236, 255), (110, 246, 236)),
              ((4, 44, 54), (8, 128, 122), (48, 160, 152), (112, 150, 206), (226, 240, 250), (255, 232, 140))),
    "engineering": (((32, 38, 48), (84, 96, 112), (112, 124, 140), (255, 178, 40), (196, 206, 218), (255, 224, 120)),
                    ((16, 48, 98), (36, 92, 160), (78, 132, 194), (255, 196, 60), (212, 224, 238), (255, 228, 130))),
    "mythology": (((36, 16, 66), (120, 42, 86), (152, 74, 114), (240, 190, 84), (222, 58, 66), (255, 240, 180)),
                  ((14, 44, 62), (38, 100, 116), (74, 134, 148), (236, 192, 96), (206, 66, 82), (255, 240, 180))),
    "physics": (((6, 34, 40), (14, 92, 92), (44, 126, 122), (92, 246, 210), (255, 106, 126), (255, 226, 96)),
                ((44, 10, 36), (124, 26, 74), (156, 60, 106), (255, 190, 92), (104, 216, 255), (255, 244, 190))),
    "food": (((120, 28, 24), (222, 84, 44), (238, 122, 78), (240, 170, 84), (116, 60, 36), (255, 240, 180)),
             ((14, 84, 74), (60, 160, 120), (96, 184, 146), (240, 170, 84), (116, 60, 36), (255, 240, 180))),
    "language": (((22, 60, 128), (72, 132, 220), (108, 160, 234), (255, 250, 236), (255, 194, 66), (255, 230, 120)),
                 ((96, 34, 96), (184, 84, 160), (206, 118, 186), (255, 250, 236), (110, 222, 214), (255, 196, 80))),
    "math": (((18, 66, 50), (40, 122, 88), (76, 150, 116), (255, 214, 84), (104, 198, 255), (255, 240, 170)),
             ((26, 28, 68), (66, 72, 148), (100, 106, 182), (120, 234, 170), (255, 146, 196), (255, 214, 96))),
}


def _space(d, main, second, high):
    """A ringed planet."""
    def ring(front):
        for w, col in ((7, INK), (4, high)):
            for i in range(0, 361, 2):
                a = math.radians(i)
                if (math.sin(a) > 0) == front:
                    x, y = 25 * math.cos(a) * .92, 7 * math.sin(a)
                    px, py = 24.5 + x * .95 + y * .3, 25 - x * .31 + y * .95
                    d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=col)
    ring(False)
    d.ellipse((9, 9, 40, 40), fill=main, outline=INK, width=2)
    for y, h, a, b in ((15, 2, 14, 34), (22, 3, 11, 30), (31, 2, 14, 36)):
        d.rectangle((a, y, b, y + h), fill=second)
    d.rectangle((16, 13, 21, 14), fill=WHITE)
    ring(True)
    for x, y in ((6, 8), (42, 41), (11, 44)):
        d.line((x - 2, y, x + 2, y), fill=WHITE)
        d.line((x, y - 2, x, y + 2), fill=WHITE)


def _psychology(d, main, second, high):
    """A head with a brain in it."""
    head = [(14, 47), (14, 37), (8, 31), (5, 23), (7, 13), (14, 5), (24, 2), (34, 4), (41, 11), (43, 19), (47, 27),
            (43, 30), (43, 37), (40, 40), (33, 40), (33, 47)]
    d.polygon(head, fill=main)
    d.line(head + head[:1], fill=INK, width=2)
    blobs = ((9, 12, 20, 24), (13, 6, 25, 18), (22, 6, 34, 17), (28, 11, 39, 23), (20, 16, 33, 28), (11, 18, 22, 28))
    for x0, y0, x1, y1 in blobs:
        d.ellipse((x0 - 1, y0 - 1, x1 + 1, y1 + 1), fill=INK)
    for box in blobs:
        d.ellipse(box, fill=second)
    for pts in ((24, 7, 24, 12, 20, 15, 20, 19), (13, 16, 17, 16, 17, 20), (28, 10, 28, 15, 32, 17), (26, 26, 26, 21, 30, 20)):
        d.line(pts, fill=INK)
    d.rectangle((15, 9, 18, 10), fill=WHITE)
    d.line((38, 34, 42, 34), fill=INK)


def _geography(d, main, second, high):
    """A globe with a map pin."""
    d.ellipse((2, 10, 39, 47), fill=second, outline=INK, width=2)
    for land in ([(8, 17), (16, 13), (21, 15), (19, 20), (14, 22), (15, 27), (9, 28), (5, 24)],
                 [(16, 30), (23, 30), (26, 35), (22, 42), (18, 43), (15, 36)],
                 [(27, 24), (36, 23), (37, 30), (34, 37), (30, 33), (26, 30)]):
        d.polygon(land, fill=main, outline=pk.mix(main, INK, .55))
    d.polygon([(25, 13), (45, 13), (35, 31)], fill=INK)
    d.ellipse((23, 0, 47, 23), fill=INK)
    d.polygon([(28, 14), (42, 14), (35, 27)], fill=RED)
    d.ellipse((25, 2, 45, 21), fill=RED)
    d.ellipse((31, 7, 39, 15), fill=WHITE, outline=INK)


def _ocean(d, main, second, high):
    """A whale blowing water."""
    for x, y in ((15, 13), (15, 9), (12, 5), (18, 5), (8, 4), (22, 4), (6, 8), (24, 8)):
        d.rectangle((x - 1, y - 1, x + 2, y + 2), fill=high, outline=INK)
    tail = [(35, 28), (40, 21), (33, 13), (42, 14), (45, 17), (48, 11), (49, 20), (45, 25), (43, 36)]
    d.polygon(tail, fill=main)
    d.line(tail + tail[:1], fill=INK, width=2)
    d.pieslice((1, 0, 45, 45), 5, 180, fill=main)
    d.ellipse((1, 16, 37, 42), fill=main)
    body = [(1, 27), (4, 21), (10, 17), (18, 16), (27, 19), (34, 27), (39, 29), (43, 26), (45, 28), (42, 37), (35, 43),
            (25, 46), (13, 45), (5, 40), (1, 33)]
    d.polygon(body, fill=main)
    d.polygon([(2, 34), (12, 36), (26, 35), (34, 43), (25, 46), (13, 45), (5, 40)], fill=second)
    for x in (10, 16, 22):
        d.line((x, 38, x + 2, 44), fill=pk.mix(second, INK, .4))
    d.line(body + body[:1], fill=INK, width=2)
    d.line((2, 34, 12, 36, 17, 33), fill=INK)
    d.rectangle((9, 26, 12, 29), fill=INK)
    d.point((10, 27), fill=WHITE)
    d.polygon([(24, 34), (32, 35), (29, 42)], fill=pk.mix(main, INK, .3), outline=INK)


def _engineering(d, main, second, high):
    """A gear with a wrench across it."""
    for r, col in ((25, INK), (22.5, main)):
        for i in range(8):
            a, w = i * math.tau / 8, .19 if col == INK else .13
            d.polygon([(24.5 + math.cos(a + s) * q, 24.5 + math.sin(a + s) * q)
                       for s, q in ((-w * 1.6, 14), (-w, r), (w, r), (w * 1.6, 14))], fill=col)
    d.ellipse((6, 6, 43, 43), fill=INK)
    d.ellipse((8, 8, 41, 41), fill=main)
    d.ellipse((14, 14, 35, 35), fill=INK)
    d.ellipse((16, 16, 33, 33), fill=pk.mix(main, INK, .55))
    for w, col in ((9, INK), (5, second)):
        d.line((13, 36, 36, 13), fill=col, width=w)
    for (x, y), side in (((37, 12), 1), ((12, 37), -1)):
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=INK)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=second)
        d.line((x, y, x + side * 9, y - side * 9), fill=INK, width=7)
    d.line((18, 33, 32, 19), fill=WHITE)


def _mythology(d, main, second, high):
    """A Greek helmet with a crest."""
    crest = [(5, 28), (3, 16), (8, 7), (18, 1), (31, 1), (42, 6), (47, 14), (39, 14), (30, 9), (20, 10), (13, 17), (12, 28)]
    d.polygon(crest, fill=second)
    for x0, y0, x1, y1 in ((10, 6, 14, 13), (18, 2, 20, 9), (28, 2, 28, 8), (37, 4, 34, 10), (4, 17, 12, 19)):
        d.line((x0, y0, x1, y1), fill=pk.mix(second, INK, .45))
    d.line(crest + crest[:1], fill=INK, width=2)
    dome = [(11, 47), (11, 25), (14, 17), (20, 12), (29, 11), (36, 14), (40, 20), (41, 27), (41, 40), (36, 47), (31, 47),
            (31, 33), (28, 33), (24, 36), (22, 47)]
    d.polygon(dome, fill=main)
    d.line(dome + dome[:1], fill=INK, width=2)
    d.polygon([(22, 25), (32, 24), (32, 30), (25, 30)], fill=INK)
    d.polygon([(35, 24), (41, 24), (41, 30), (35, 30)], fill=INK)
    d.line((14, 23, 20, 20, 32, 19, 39, 21), fill=pk.mix(main, INK, .5))
    d.line((17, 17, 23, 14), fill=high, width=2)
    d.line((14, 28, 14, 43), fill=high, width=2)


def _physics(d, main, second, high):
    """An atom."""
    for tilt, col in ((0, main), (60, second), (120, high)):
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        pts = [(24.5 + 22 * math.cos(a) * c - 8 * math.sin(a) * s, 24.5 + 22 * math.cos(a) * s + 8 * math.sin(a) * c)
               for a in (math.radians(i) for i in range(0, 360, 3))]
        for r, ink in ((2.6, True), (1.2, False)):
            for x, y in pts:
                d.ellipse((x - r, y - r, x + r, y + r), fill=INK if ink else col)
    d.ellipse((17, 17, 32, 32), fill=INK)
    for x, y, col in ((22, 22, second), (28, 22, high), (25, 28, main)):
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=col, outline=INK)
    for x, y in ((46, 24), (13, 5), (13, 44)):
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=WHITE, outline=INK)


def _food(d, main, second, high):
    """A burger."""
    d.pieslice((3, 3, 46, 45), 180, 360, fill=main, outline=INK, width=2)
    for x, y in ((14, 14), (22, 9), (30, 13), (38, 17), (21, 18), (10, 20)):
        d.rectangle((x, y, x + 2, y + 1), fill=(255, 244, 214))
    d.rectangle((3, 24, 46, 25), fill=INK)
    d.rectangle((1, 25, 48, 30), fill=GREEN, outline=INK)
    for x in range(4, 46, 8):
        d.rectangle((x, 29, x + 3, 32), fill=GREEN)
        d.line((x, 33, x + 3, 33), fill=INK)
    d.rectangle((3, 33, 46, 39), fill=second, outline=INK)
    d.polygon([(8, 31), (38, 31), (30, 37), (24, 32), (17, 36)], fill=(255, 210, 70), outline=INK)
    d.rounded_rectangle((3, 39, 46, 47), 3, fill=main, outline=INK, width=2)


def _language(d, main, second, high):
    """Two speech bubbles, A and Z."""
    d.polygon([(33, 34), (43, 34), (43, 48)], fill=second, outline=INK)
    d.rounded_rectangle((20, 17, 48, 40), 3, fill=second, outline=INK, width=2)
    d.polygon([(6, 26), (17, 26), (6, 41)], fill=main, outline=INK)
    d.rounded_rectangle((1, 2, 30, 30), 3, fill=main, outline=INK, width=2)
    d.rectangle((8, 27, 13, 29), fill=main)
    pk.text(d, 8, 6, "A", RED, 3, None)
    pk.text(d, 34, 22, "Z", INK, 2, None)


def _math(d, main, second, high):
    """Four keys: plus, minus, times, divide."""
    for x, y, col in ((2, 2, main), (26, 2, second), (2, 26, RED), (26, 26, WHITE)):
        d.rounded_rectangle((x, y, x + 21, y + 21), 3, fill=INK)
        d.rounded_rectangle((x + 2, y + 2, x + 19, y + 19), 2, fill=col)
        d.rectangle((x + 3, y + 17, x + 18, y + 19), fill=pk.mix(col, INK, .35))
    d.rectangle((7, 9, 18, 11), fill=INK)
    d.rectangle((11, 5, 14, 15), fill=INK)
    d.rectangle((31, 9, 42, 11), fill=INK)
    d.line((8, 29, 17, 38), fill=INK, width=3)
    d.line((17, 29, 8, 38), fill=INK, width=3)
    d.rectangle((31, 33, 42, 35), fill=INK)
    for y in (29, 37):
        d.rectangle((35, y, 38, y + 2), fill=INK)


ICONS = {"space": _space, "psychology": _psychology, "geography": _geography, "ocean": _ocean,
         "engineering": _engineering, "mythology": _mythology, "physics": _physics, "food": _food,
         "language": _language, "math": _math}


def pattern(d, kind: str, gx: int, gy: int, x: int, y: int, col, rng) -> None:
    """One 40x40 cell of the banner's faint background; (x, y) is a random point in it."""
    if kind == "space":  # stars and far planets
        r = rng.choice((0, 0, 1, 1, 2, 6))
        d.ellipse((x - r, y - r, x + r, y + r), fill=col if r < 6 else None, outline=col)
        if r == 6:
            d.line((x - 10, y + 3, x + 10, y - 3), fill=col)
    elif kind == "psychology":  # spirals
        pts = [(x + a * .9 * math.cos(a), y + a * .9 * math.sin(a)) for a in (i / 3 for i in range(34))]
        d.line(pts, fill=col)
    elif kind == "geography":  # height lines
        for r in (6, 12, 18):
            d.ellipse((x - r * 1.5, y - r, x + r * 1.5, y + r), outline=col)
    elif kind == "ocean":  # waves
        for i in range(2):
            d.arc((gx + i * 20, gy + 10, gx + 20 + i * 20, gy + 24), 180 * i, 180 + 180 * i, fill=col)
    elif kind == "engineering":  # a drawing board
        d.rectangle((gx, gy, gx + 40, gy + 40), outline=col)
        d.line((gx + 20, gy + 17, gx + 20, gy + 23), fill=col)
        d.line((gx + 17, gy + 20, gx + 23, gy + 20), fill=col)
    elif kind == "mythology":  # a Greek key
        if gy // 40 % 2 == 0:
            d.line([(gx + a, gy + b) for a, b in ((0, 32), (0, 6), (32, 6), (32, 26), (12, 26), (12, 16), (22, 16))],
                   fill=col, width=2)
            d.line((gx, gy + 32, gx + 40, gy + 32), fill=col, width=2)
    elif kind == "physics":  # waves of two lengths
        k = 1 + gy // 40 % 2
        d.line([(gx + i, gy + 20 + 9 * math.sin(i / 40 * math.tau * k)) for i in range(0, 41, 2)], fill=col)
    elif kind == "food":  # sprinkles
        dx, dy = rng.choice(((5, 5), (5, -5), (7, 0), (0, 7)))
        d.line((x, y, x + dx, y + dy), fill=col, width=3)
    elif kind == "language":  # letters
        pk.text(d, x, y, rng.choice("ABCDEFGHKMNRSTWXYZ?!"), col, 2, None)
    else:  # numbers and signs
        pk.text(d, x, y, rng.choice("0123456789+-="), col, 2, None)
