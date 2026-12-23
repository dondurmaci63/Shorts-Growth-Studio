"""Object library of the vector and paper looks (part 2: places, nature, signs, biology, chemistry, history)."""

from __future__ import annotations

import math

from .items import *  # noqa: F403 - colours, Shapes, item, ITEMS

# --- places, vehicles
@item
def house(s, t):
    s.rect(-64, -20, 64, 84, CREAM, 0, 44)
    s.poly([(-92, -14), (0, -94), (92, -14)], RED, 48)
    s.rect(-18, 26, 18, 84, BROWN, 3, 4)
    for x in (-50, 28):
        s.rect(x, 2, x + 22, 24, SKY, 2, 3)


@item
def office(s, t):
    s.rect(-56, -98, 56, 96, BLUE, 4, 44)
    for r in range(6):
        for c in range(3):
            z = s.z
            on = (r * 3 + c * 5 + int(t * 2)) % 4
            s.rect(-42 + c * 32, -84 + r * 28, -22 + c * 32, -66 + r * 28, GOLD if on else mix(BLUE, INK, .5), 2, 3)
            s.z = z


@item
def factory(s, t):
    for x in (-66, -28):
        s.rect(x, -88, x + 22, 10, DGREY, 2, 16)
        for q in range(3):
            k = (t * .4 + q / 3) % 1
            z = s.z
            s.oval(x + 11 + k * 26, -96 - k * 50, 9 + 14 * k, 9 + 12 * k, LGREY, 4)
            s.z = z
    s.z = 6
    s.poly([(-92, 84), (-92, -4), (-40, 26), (-40, -4), (12, 26), (12, -4), (92, 26), (92, 84)], RED, 40)
    for i in range(4):
        z = s.z
        s.rect(-74 + i * 40, 44, -52 + i * 40, 64, GOLD, 2, 3)
        s.z = z


@item
def car(s, t):
    s.poly([(-56, -12), (-34, -56), (34, -56), (62, -12)], mix(RED, INK, .2), 30)
    s.poly([(-42, -14), (-26, -46), (-4, -46), (-4, -14)], SKY, 4)
    s.z -= 4
    s.poly([(4, -14), (4, -46), (27, -46), (46, -14)], SKY, 4)
    s.rect(-102, -16, 102, 38, RED, 18, 38)
    s.rect(84, -4, 102, 10, GOLD, 4, 4)
    for x in (-56, 56):
        z = s.z
        s.oval(x, 40, 25, 25, INK, 10)
        s.oval(x, 40, 12, 12, LGREY, 3)
        a = t * 8
        s.line([(x - math.cos(a) * 11, 40 - math.sin(a) * 11), (x + math.cos(a) * 11, 40 + math.sin(a) * 11)], DGREY, 4)
        s.z = z


@item
def rocket(s, t):
    f = 26 + 10 * math.sin(t * 30)
    s.poly([(-20, 60), (20, 60), (0, 62 + f * 1.7)], ORANGE, 10)
    s.poly([(-11, 60), (11, 60), (0, 62 + f)], GOLD, 5)
    s.z = 0
    s.poly([(-30, 18), (-66, 66), (-26, 54)], RED, 12)
    s.z = 0
    s.poly([(30, 18), (66, 66), (26, 54)], RED, 12)
    s.z = 2
    s.poly([(0, -104), (24, -72), (36, -30), (34, 30), (24, 62), (-24, 62), (-34, 30), (-36, -30), (-24, -72)], WHITE, 26)
    s.poly([(0, -104), (24, -72), (30, -52), (-30, -52), (-24, -72)], RED, 4)
    s.oval(0, -18, 17, 17, INK, 4)
    s.oval(0, -18, 11, 11, SKY, 3)


@item
def plane(s, t):
    s.poly([(-14, -10), (-54, -80), (-26, -80), (34, -10)], GREY, 8)
    s.z = 2
    s.poly([(-78, -10), (-104, -48), (-84, -48), (-52, -12)], RED, 8)
    s.poly([(-92, -14), (60, -20), (92, -8), (104, 6), (88, 18), (-70, 16)], WHITE, 22)
    s.poly([(-14, 8), (-58, 78), (-28, 78), (36, 8)], LGREY, 8)
    for i in range(6):
        z = s.z
        s.oval(-42 + i * 19, -4, 5, 5, SKY, 2)
        s.z = z


@item
def pin(s, t):
    s.poly([(-50, -14), (50, -14), (0, 92)], RED, 20)
    s.z = 0
    s.oval(0, -34, 58, 58, RED, 22)
    s.oval(0, -34, 24, 24, WHITE, 5)


@item
def tower(s, t):
    for a, b in (((-46, 96), (-8, -60)), ((46, 96), (8, -60)), ((-36, 56), (26, 16)), ((36, 56), (-26, 16)),
                 ((-26, 16), (16, -24)), ((26, 16), (-16, -24))):
        s.z = 0
        s.line([a, b], RED, 8, 8)
    s.rect(-15, -78, 15, -54, LGREY, 4, 16)
    for i in range(3):
        k = (t + i / 3) % 1
        for a0 in (-40, 140):
            s.ring(0, -68, 20 + k * 52, mix(SKY, WHITE, k), 6, a0, a0 + 80)


# --- nature, energy, signs
@item
def fire(s, t):
    for k, c in ((1, RED), (.68, ORANGE), (.38, GOLD)):
        w = math.sin(t * 12 + k * 5) * 8
        s.poly([(-54 * k, 84), (-68 * k, 84 - 60 * k), (-40 * k, 84 - 100 * k), (-20 * k + w, 84 - 84 * k), (w, 84 - 186 * k),
                (30 * k + w, 84 - 104 * k), (48 * k, 84 - 118 * k), (66 * k, 84 - 56 * k), (52 * k, 84)], c, 12)


@item
def drop(s, t):
    s.oval(0, 34, 58, 58, SKY, 22)
    s.z = 0
    s.poly([(-52, 10), (0, -98), (52, 10)], SKY, 22)
    s.oval(-22, 36, 11, 18, WHITE, 4)


@item
def snowflake(s, t):
    for i in range(6):
        a = i * math.pi / 3
        c, q = math.cos(a), math.sin(a)
        s.z = 0
        s.line([(0, 0), (c * 92, q * 92)], WHITE, 12, 9)
        for b in (-.5, .5):
            s.line([(c * 54, q * 54), (c * 54 + math.cos(a + b) * 32, q * 54 + math.sin(a + b) * 32)], SKY, 9, 9)


@item
def bolt(s, t):
    s.poly([(18, -100), (-56, 14), (-6, 14), (-22, 100), (58, -26), (8, -26)], GOLD, 24)


@item
def sun(s, t):
    for i in range(10):
        a = i * math.pi / 5 + t * .6
        s.z = 0
        s.line([(math.cos(a) * 66, math.sin(a) * 66), (math.cos(a) * 94, math.sin(a) * 94)], ORANGE, 13)
    s.ball(0, 0, 54, GOLD)


@item
def moon(s, t):
    s.ball(0, 0, 84, LGREY)
    for x, y, r in ((-30, -28, 18), (26, 8, 24), (-22, 40, 13), (32, -46, 10)):
        z = s.z
        s.oval(x, y, r, r, GREY, 3)
        s.z = z


@item
def tree(s, t):
    s.rect(-13, 30, 13, 96, BROWN, 3, 18)
    for x, y, r in ((-34, 6, 36), (34, 6, 36), (0, -38, 48)):
        s.z = 4
        s.oval(x, y, r, r, GREEN, 28)


@item
def star(s, t):
    s.poly([(math.sin(i * math.pi / 5) * (96 if i % 2 == 0 else 42), -math.cos(i * math.pi / 5) * (96 if i % 2 == 0 else 42))
            for i in range(10)], GOLD, 20)


@item
def heart(s, t):
    pts = []
    for i in range(30):
        a = i / 30 * math.tau
        pts.append((16 * math.sin(a) ** 3 * 5.6, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * 5.6))
    s.poly(pts, RED, 24)
    s.oval(-40, -34, 13, 9, WHITE, 3)


@item
def thumbsup(s, t):
    s.rect(-90, -6, -48, 84, BLUE, 6, 22)
    s.poly([(-42, 0), (-6, -88), (18, -88), (24, -64), (12, -14), (84, -14), (94, 4), (76, 78), (-42, 78)], SKIN, 24)


@item
def trash(s, t):
    s.poly([(-62, -46), (62, -46), (50, 94), (-50, 94)], GREY, 28)
    for x in (-26, 0, 26):
        s.rect(x - 4, -26, x + 4, 76, DGREY, 3, 3)
    s.rect(-76, -68, 76, -46, DGREY, 6, 32)
    s.rect(-20, -84, 20, -68, DGREY, 4, 16)


@item
def magnet(s, t):
    s.ring(0, 8, 56, RED, 38, 0, 180, 20)
    for x in (-56, 56):
        s.z = 0
        s.rect(x - 19, -58, x + 19, 12, RED, 0, 8)
        s.rect(x - 19, -84, x + 19, -50, LGREY, 0, 10)


@item
def check(s, t):
    s.oval(0, 0, 90, 90, GREEN, 18)
    s.line([(-42, 2), (-12, 34), (44, -30)], WHITE, 20)


@item
def cross(s, t):
    s.oval(0, 0, 90, 90, RED, 18)
    s.line([(-34, -34), (34, 34)], WHITE, 20)
    s.z -= 5
    s.line([(-34, 34), (34, -34)], WHITE, 20)


@item
def warning(s, t):
    s.poly([(0, -92), (100, 80), (-100, 80)], INK, 14)
    s.poly([(0, -70), (82, 70), (-82, 70)], GOLD, 5)
    s.poly([(-9, -30), (9, -30), (5, 30), (-5, 30)], INK, 4)
    s.oval(0, 48, 8, 8, INK, 4)


@item
def question(s, t):
    s.oval(0, 0, 92, 92, PURPLE, 18)
    s.ring(0, -22, 28, WHITE, 17, 180, 395)
    s.line([(20, -4), (0, 16), (0, 28)], WHITE, 17)
    s.oval(0, 54, 11, 11, WHITE, 6)

# --- biology
@item
def cell(s, t):
    s.oval(0, 0, 96, 82, PINK)
    s.oval(0, 0, 80, 66, (255, 176, 204))
    s.oval(-18, 6, 34, 30, PURPLE)
    s.ball(-22, 2, 11, (84, 48, 150))
    for x, y, a in ((34, -26, 0), (40, 24, 1), (-4, -44, 2)):
        s.oval(x, y + math.sin(t * 2 + a) * 3, 17, 9, ORANGE)


@item
def dna(s, t):
    for i in range(9):
        y, a = -88 + i * 22, i * .75 + t * 2
        x = math.sin(a) * 52
        s.line([(-x, y), (x, y)], (GOLD, GREEN, SKY, RED)[i % 4], 9)
        s.ball(x, y, 13, WHITE)
        s.ball(-x, y, 13, TEAL)


@item
def leaf(s, t):
    s.line([(0, 98), (0, 40)], (40, 120, 70), 10)
    s.poly([(0, -96), (48, -58), (68, -6), (48, 40), (0, 68), (-48, 40), (-68, -6), (-48, -58)], GREEN)
    s.line([(0, -76), (0, 60)], (40, 130, 80), 6)
    for y in (-40, -8, 24):
        s.line([(0, y + 16), (38, y - 8)], (40, 130, 80), 5)
        s.line([(0, y + 16), (-38, y - 8)], (40, 130, 80), 5)


@item
def bacterium(s, t):
    for i in range(3):
        y = -18 + i * 18
        s.line([(56, y), (78, y + math.sin(t * 8 + i) * 10), (98, y - math.sin(t * 8 + i) * 8)], (60, 150, 100), 5)
    s.rect(-78, -40, 62, 40, GREEN, r=40)
    for x, y in ((-44, -8), (-6, 12), (26, -10)):
        s.ball(x, y, 9, (30, 120, 90))


@item
def bone(s, t):
    s.rect(-66, -18, 66, 18, CREAM)
    for x in (-70, 70):
        for y in (-22, 22):
            s.ball(x, y, 26, CREAM)


@item
def lungs(s, t):
    b = 1 + .06 * math.sin(t * 2.6)
    s.rect(-7, -96, 7, -30, LGREY, r=6)
    for k in (-1, 1):
        s.oval(k * 46 * b, 16, 40 * b, 70 * b, PINK)
        s.line([(0, -34), (k * 30, -4), (k * 44, 34)], (200, 70, 110), 8)


@item
def fish(s, t):
    w = math.sin(t * 7) * 12
    s.poly([(42, 0), (94, -38 + w), (94, 38 + w)], ORANGE)
    s.oval(-10, 0, 68, 42, GOLD)
    s.ball(-48, -10, 9, INK)
    s.line([(-20, -26), (-10, 0), (-20, 26)], ORANGE, 7)


# --- chemistry
@item
def atom(s, t):
    for tilt in (0, 60, 120):
        c, si = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        ring = [(math.cos(a / 24 * math.tau) * 94, math.sin(a / 24 * math.tau) * 34) for a in range(25)]
        s.line([(x * c - y * si, x * si + y * c) for x, y in ring], (132, 122, 236), 6)
        a = t * 3 + tilt
        x, y = math.cos(a) * 94, math.sin(a) * 34
        s.ball(x * c - y * si, x * si + y * c, 11, GOLD)
    for x, y, col in ((-12, -8, RED), (13, -6, SKY), (0, 13, RED), (2, -2, SKY)):
        s.ball(x, y, 16, col)


@item
def molecule(s, t):
    w = math.sin(t * 2.4) * 8
    for x, y in ((-64, 46 + w), (64, 46 - w)):
        s.line([(0, -18), (x, y)], LGREY, 14)
    s.ball(0, -18, 46, RED)
    s.ball(-64, 46 + w, 29, WHITE)
    s.ball(64, 46 - w, 29, WHITE)


@item
def flask(s, t):
    s.poly([(-24, -70), (24, -70), (24, -28), (76, 74), (64, 92), (-64, 92), (-76, 74), (-24, -28)], (214, 236, 255))
    s.poly([(-46, 16), (46, 16), (70, 72), (60, 84), (-60, 84), (-70, 72)], GREEN)
    s.rect(-34, -84, 34, -66, LGREY, r=7)
    for i in range(4):
        q = (t * .6 + i / 4) % 1
        s.ball(-24 + i * 16, 70 - q * 62, 5 + i % 2 * 3, WHITE)


@item
def crystal(s, t):
    s.poly([(-20, -96), (26, -58), (18, 80), (-48, 78), (-52, -54)], SKY)
    s.poly([(34, -30), (72, -4), (60, 84), (18, 80), (16, -6)], (160, 226, 255))
    s.poly([(-62, 6), (-36, 30), (-38, 84), (-82, 76), (-84, 28)], TEAL)
    s.line([(-20, -86), (-16, 70)], WHITE, 6)
    if int(t * 4) % 3 == 0:
        s.ball(30, -54, 8, WHITE)


# --- history
@item
def castle(s, t):
    for x in (-72, 40):
        s.rect(x, -46, x + 32, 88, GREY)
        s.poly([(x - 8, -46), (x + 16, -92), (x + 40, -46)], RED)
    s.rect(-44, -4, 44, 88, LGREY)
    for x in (-40, -12, 16):
        s.rect(x, -22, x + 22, -2, LGREY)
    s.rect(-18, 34, 18, 88, BROWN, r=17)


@item
def ship(s, t):
    r = math.sin(t * 2) * 4
    s.line([(0, -92), (0, 36)], BROWN, 8)
    s.poly([(6, -84), (66 + r, -40), (6, 8)], CREAM)
    s.poly([(-6, -66), (-58 + r, -26), (-6, 14)], WHITE)
    s.poly([(0, -92), (30, -82 + r), (0, -72)], RED)
    s.poly([(-90, 34), (90, 34), (60, 80), (-60, 80)], BROWN)


@item
def scroll(s, t):
    s.rect(-62, -70, 62, 72, CREAM)
    for y in (-82, 62):
        s.rect(-78, y, 78, y + 24, (214, 170, 110), r=12)
    for i in range(5):
        s.rect(-44, -44 + i * 20, 44 - (i % 2) * 26, -36 + i * 20, BROWN)
    s.ball(36, 46, 14, RED)


@item
def map_(s, t):
    s.poly([(-94, -70), (-32, -84), (32, -64), (94, -80), (94, 68), (32, 84), (-32, 64), (-94, 78)], (232, 204, 140))
    s.poly([(-74, -44), (-20, -52), (-6, -16), (-40, 18), (-72, 4)], GREEN)
    s.poly([(12, 4), (60, -18), (76, 26), (44, 54), (8, 40)], GREEN)
    for i in range(5):
        s.rect(-38 + i * 18, 20 - i * 9, -30 + i * 18, 26 - i * 9, RED)
    s.ball(52, -26 - abs(math.sin(t * 3)) * 6, 13, RED)


@item
def sword(s, t):
    s.poly([(-12, 34), (-12, -74), (0, -96), (12, -74), (12, 34)], LGREY)
    s.line([(0, -70), (0, 30)], GREY, 4)
    s.rect(-44, 30, 44, 46, GOLD, r=7)
    s.rect(-9, 46, 9, 80, BROWN)
    s.ball(0, 86, 13, GOLD)


@item
def pyramid(s, t):
    s.poly([(0, -74), (94, 74), (0, 74)], (214, 160, 84))
    s.poly([(0, -74), (0, 74), (-94, 74)], (244, 196, 110))
    for y in (-30, 6, 42):
        w = (y + 74) / 148 * 94
        s.line([(-w, y), (w, y)], (176, 126, 70), 4)


@item
def temple(s, t):
    s.poly([(-92, -38), (0, -92), (92, -38)], LGREY)
    s.rect(-88, -40, 88, -22, WHITE)
    for x in (-72, -28, 16, 60):
        s.rect(x, -22, x + 14, 62, CREAM)
    s.rect(-92, 62, 92, 80, LGREY)


@item
def crown(s, t):
    s.poly([(-80, 46), (-86, -48), (-40, -4), (0, -72), (40, -4), (86, -48), (80, 46)], GOLD)
    s.rect(-80, 46, 80, 70, ORANGE, r=8)
    for x, col in ((-44, RED), (0, SKY), (44, GREEN)):
        s.ball(x, 24, 12, col)


OBJECTS = tuple(sorted(ITEMS))
