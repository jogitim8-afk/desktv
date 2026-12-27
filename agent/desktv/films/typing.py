"""Rainy night, high up: the tests fail, one last try, and everything turns green."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageFilter

from ..clawd import CLAY, EYE, Clawd
from ..stage import (H, W, Layer, Light, bubble, clamp, ease, ease_in, ease_out, glow, gradient, grain, mix, noise,
                     shadow, span, spring, still)
from ._kit_a import Sprite, steam

LENGTH = 15.0
X, SEAT, U = 180, 187, 10.0         # where he sits, and how large
DESK = 176                            # far edge of the desk
LAMP = (290, 78)
GLASS = (34, -4, 254, 142)


# -- outside --------------------------------------------------------------------

@still
def city():
    """The view, thrown out of focus: towers with lit rooms, and discs of light."""
    image = gradient([(0, (14, 22, 50)), (0.25, (30, 44, 84)), (0.45, (74, 74, 118)), (0.57, (132, 98, 116)),
                      (1, (60, 44, 66))])
    rng = random.Random(5)
    for depth, (tone, low, high, blur) in enumerate((((52, 60, 100), 34, 86, 2.4), ((26, 34, 68), 56, 120, 1.7))):
        towers = Layer()
        x = 20.0
        while x < 262:
            wide, top = rng.uniform(16, 30), rng.uniform(low, high)
            towers.rect(x, top, x + wide, 150, tone)
            towers.rect(x + wide - 3, top, x + wide, 150, mix(tone, (90, 90, 130), 0.25))
            if rng.random() < 0.4:
                towers.rect(x + wide * 0.45, top - 12, x + wide * 0.55, top, tone)
            for wy in range(int(top) + 5, 146, 6):
                for wx in range(int(x) + 3, int(x + wide) - 3, 5):
                    if rng.random() < 0.30 + depth * 0.05:
                        towers.rect(wx, wy, wx + 2.6, wy + 3.2, rng.choice(
                            ((255, 206, 130), (255, 186, 104), (190, 214, 240), (255, 226, 170))))
            x += wide + rng.uniform(-3, 7)
        towers.onto(image, blur=blur)
    discs = Layer()
    for _ in range(40):
        x, y, r = rng.uniform(30, 256), rng.triangular(50, 142, 118), rng.uniform(3, 8)
        colour = rng.choice(((255, 190, 110), (255, 150, 90), (255, 110, 100), (150, 200, 240), (255, 220, 160),
                             (120, 210, 200)))
        discs.ellipse(x, y, r, r, colour + (rng.randint(70, 150),))
    discs.onto(image, blur=0.8)
    for x, y, colour in ((70, 116, (90, 40, 26)), (150, 104, (60, 40, 40)), (232, 112, (80, 48, 24))):
        glow(image, x, y, 54, colour, 1)
    return image


def traffic(image, t):
    """Cars far below: white pairs one way, red pairs the other."""
    for i in range(7):
        away = i % 2
        u = (t * (0.13 + 0.02 * (i % 3)) + i * 0.37) % 1
        u = 1 - u if away else u
        x, y = mix(60, 262, u), 139 - 15 * math.sin(u * 2.4) + away * 4
        colour = (190, 40, 34) if away else (210, 180, 130)
        for dx in (-3, 3):
            glow(image, x + dx, y, 6, colour, 0.9, power=0.8)
        glow(image, x, y, 24, colour, 0.32)
    if t % 1.6 < 0.5:
        for x, y in ((102, 36), (228, 52)):                                  # lights on the masts
            glow(image, x, y, 5, (230, 50, 50), math.sin(t % 1.6 / 0.5 * math.pi))


@functools.lru_cache(maxsize=1)
def drops():
    """Drops that sit on the glass, a little out of focus, and the wet lines others have left."""
    sheet = Layer((GLASS[0], 0, GLASS[2], GLASS[3]), 3)
    rng = random.Random(9)
    for _ in range(26):
        x, y = rng.uniform(GLASS[0], GLASS[2]), rng.uniform(-30, 90)
        for k in range(10):
            sheet.line([(x + math.sin(k) * 0.8, y + k * 6), (x + math.sin(k + 1) * 0.8, y + k * 6 + 6)],
                       (150, 170, 214, 3 + k * 4), 1.6)
    for _ in range(120):
        x, y = rng.uniform(GLASS[0], GLASS[2]), GLASS[3] * rng.random() ** 0.7
        bead(sheet, x, y, rng.choice((0.8, 1.0, 1.2, 1.5, 2.0, 2.5)), 0.7 * y / 140)
    return Sprite(sheet, 0.5)


def bead(sheet, x, y, r, bright):
    """A drop is a lens: dark on top, and the lights of the street in its belly."""
    sheet.ellipse(x, y, r, r * 1.3, (22, 30, 64, 170))
    sheet.ellipse(x, y + r * 0.4, r * 0.78, r * 0.8, mix((54, 72, 122), (236, 184, 150), bright) + (170,))
    sheet.ellipse(x - r * 0.25, y - r * 0.6, r * 0.24, r * 0.26,
                  mix((90, 110, 160), (230, 226, 240), bright) + (200,))


def rain(image, t):
    falling = Layer((GLASS[0], 0, GLASS[2], GLASS[3]))
    rng = random.Random(3)
    for _ in range(26):
        x, speed, start = rng.uniform(40, 262), rng.uniform(1.5, 2.3), rng.random()
        u = (t * speed + start) % 1
        falling.line([(x - u * 12, u * 170 - 26), (x - u * 12 - 1.6, u * 170 - 6)], (170, 190, 230, 44), 0.7)
    falling.onto(image)
    drops().onto(image)
    running = Layer((GLASS[0], 0, GLASS[2], GLASS[3]), 3)
    for i in range(11):                                                       # stop, gather, run
        x0, start = rng.uniform(80, 250), rng.random()
        u = (t * rng.uniform(0.10, 0.2) + start) % 1
        run = (u * 3 + 0.16 * math.sin(u * 3 * math.tau)) / 3
        y = run * 168 - 8
        x = x0 + math.sin(y * 0.13 + i) * 1.6
        trail = [(x0 + math.sin((y - d) * 0.13 + i) * 1.6, y - d) for d in range(0, 34, 5)]
        for k, (a, b) in enumerate(zip(trail, trail[1:])):
            running.line([a, b], (168, 186, 226, 100 - k * 15), 1.7 - k * 0.15)
        bead(running, x, y, 2.1, 0.9)
    running.onto(image)


# -- the room, in daylight colours ------------------------------------------------

@still
def room():
    image = gradient([(0, (92, 104, 126)), (0.75, (120, 124, 138)), (1, (96, 96, 108))])
    wall = Layer((250, 0, W, 180))
    for x in range(252, W, 9):                                                # wallpaper: thin stripes
        wall.rect(x, 0, x + 3, 180, (104, 116, 138))
    wall.onto(image)
    frame = Layer(scale=3)
    wood, lit, dark = (156, 124, 104), (206, 170, 138), (92, 72, 70)
    frame.rect(26, -4, 260, 150, wood)
    frame.rect(GLASS[0], GLASS[1], GLASS[2], GLASS[3], dark)
    frame.rect(16, 143, 266, 150, lit)                                         # the sill
    frame.rect(16, 149, 266, 153, dark)
    frame.onto(image)
    shelf(image)
    cabinet = Layer((258, 128, W, 180), 3)
    cabinet.rect(260, 131, W, 180, (112, 78, 62))
    cabinet.rect(257, 129, W, 134, (160, 114, 84))
    cabinet.rect(266, 141, 318, 160, (130, 92, 72), 1)
    cabinet.ellipse(292, 150, 2, 2, (220, 180, 120))
    cabinet.onto(image)
    return grain(image, 4)


@functools.lru_cache(maxsize=1)
def by_the_window():
    """In front of the glass: the middle post, a curtain and a cactus on the sill."""
    sheet = Layer((90, 0, 272, 172), 3)
    sheet.rect(178, 0, 184, 143, (150, 126, 118))
    sheet.rect(178, 0, 179.4, 143, (214, 184, 160))
    curtain(sheet)
    cactus(sheet)
    return Sprite(sheet, 0.3)


def curtain(sheet):
    rng = random.Random(2)
    for i in range(8):
        a, b = 236 + i * 4.0, 240 + i * 4.0
        flare = (i - 2) * 0.9
        tone = mix((70, 106, 104), (134, 172, 150), (i % 2) * 0.7 + rng.uniform(0, 0.3))
        sheet.poly([(a, -2), (b + 0.4, -2), (b + flare + 0.8, 168), (a + flare, 168 + (i % 2) * 2)], tone)
        sheet.line([(b, -2), (b + flare, 168)], (46, 78, 84), 0.7)


def cactus(sheet):
    sheet.poly([(97, 133), (115, 133), (112, 145), (100, 145)], (214, 128, 96))
    sheet.rect(96, 131, 116, 135, (236, 156, 120), 1)
    for x, y, rx, ry in ((106, 122, 6, 10), (99, 122, 2.6, 5), (113, 119, 2.6, 5)):
        sheet.rect(x - rx, y - ry, x + rx, y + ry, (84, 146, 112), rx)
        for k in (-0.5, 0, 0.5):
            sheet.line([(x + rx * k, y - ry * 0.8), (x + rx * k, y + ry * 0.9)], (138, 190, 140), 0.6)
    sheet.ellipse(106, 111.5, 3, 2.2, (244, 140, 170))


def shelf(image):
    rng = random.Random(12)
    sheet = Layer((264, 6, W, 74), 3)
    x = 271.0
    for wide, tall, colour in ((6, 27, (196, 92, 76)), (5, 31, (222, 190, 140)), (7, 25, (74, 122, 128)),
                               (4, 29, (232, 220, 200)), (6, 32, (96, 82, 128)), (5, 24, (214, 144, 84))):
        sheet.rect(x, 52 - tall, x + wide, 52, colour, 0.8)
        sheet.rect(x + 0.6, 52 - tall + 3, x + wide - 0.6, 52 - tall + 4.2, mix(colour, (255, 240, 210), 0.5))
        sheet.rect(x + wide - 1.2, 52 - tall + 0.5, x + wide, 52, mix(colour, (30, 20, 40), 0.35))
        x += wide + 0.5
    pot(sheet, 312, 52, rng)
    sheet.rect(264, 52, W, 56, (178, 130, 96))
    sheet.rect(264, 55, W, 57, (110, 76, 66))
    Sprite(sheet).cast(image, 2, 5, 3, 0.55).onto(image)


def pot(sheet, x, ground, rng):
    """A pothos: heart leaves on stems that hang over the shelf."""
    sheet.poly([(x - 6, ground - 11), (x + 7, ground - 11), (x + 5, ground), (x - 4, ground)], (232, 222, 206))
    sheet.rect(x - 7, ground - 13, x + 8, ground - 10, (246, 238, 222))
    for stem in range(4):
        sx, reach = x - 5 + stem * 2, rng.uniform(16, 34)
        for i in range(6):
            v = i / 5
            leaf(sheet, sx - 6 * math.sin(v * 2) + rng.uniform(-2, 2),
                 ground - 14 + reach * v * (1 if stem < 2 else -0.3),
                 rng.uniform(2.6, 4), rng.uniform(0.5, 2.4),
                 rng.choice(((86, 142, 92), (112, 166, 100), (66, 118, 86))))


def leaf(sheet, x, y, size, angle, colour):
    c, s = math.cos(angle), math.sin(angle)

    def p(a, b):
        return x + (a * c - b * s) * size, y + (a * s + b * c) * size
    sheet.poly([p(-0.3, 0), p(-0.1, -0.7), p(0.5, -0.6), p(1.3, 0), p(0.5, 0.6), p(-0.1, 0.7)], colour)
    sheet.line([p(-0.2, 0), p(1.1, 0)], mix(colour, (230, 250, 200), 0.4), 0.5)


@functools.lru_cache(maxsize=1)
def lamp():
    """The shade glows by itself, so it is added after the light."""
    x, y = LAMP
    sheet = Layer((x - 28, y - 26, x + 32, 134), 3)
    sheet.rect(x - 1.2, y + 14, x + 1.2, 126, (128, 92, 60))
    sheet.ellipse(x, 127, 9, 3.4, (138, 98, 62))
    sheet.ellipse(x, 126, 9, 2.8, (190, 142, 88))
    pleats = 12
    for i in range(pleats):
        a, b = -1 + 2 * i / pleats, -1 + 2 * (i + 1) / pleats
        bright = 1 - abs(a + b) ** 2 * 0.11
        for k in range(8):
            v0, v1 = k / 8, (k + 1) / 8
            near = 1 - abs(v0 - 0.6) * 0.75
            colour = mix((206, 104, 50), (255, 222, 150), clamp(near * bright + (i % 2) * 0.05))
            sheet.poly([(x + a * mix(11, 21, v0), y - 20 + 36 * v0), (x + b * mix(11, 21, v0), y - 20 + 36 * v0),
                        (x + b * mix(11, 21, v1), y - 20 + 36 * v1),
                        (x + a * mix(11, 21, v1), y - 20 + 36 * v1)], colour)
    sheet.line([(x - 11, y - 20), (x + 11, y - 20)], (190, 110, 66), 1.4)
    sheet.line([(x - 21, y + 16), (x + 21, y + 16)], (255, 226, 160), 1.4)
    return Sprite(sheet, 0.5)


@functools.lru_cache(maxsize=1)
def desk():
    """Walnut with a worn front, and what lies on it."""
    wood = Image.new("RGB", (W, H))
    wood.paste(gradient([(0, (150, 104, 76)), (0.4, (182, 128, 90)), (1, (140, 94, 70))], W, H - DESK), (0, DESK))
    lines = Layer((0, DESK, W, H))
    rng = random.Random(14)
    for _ in range(80):
        y = DESK + 64 * rng.random() ** 1.3
        x, long = rng.uniform(-60, W), rng.uniform(40, 170)
        tone = rng.choice(((110, 70, 54, 70), (212, 158, 112, 56), (96, 60, 50, 56)))
        lines.line([(x + long * k / 6, y + math.sin(k * 0.9 + y) * 0.7) for k in range(7)], tone,
                   0.5 + (y - DESK) / 60)
    lines.onto(wood)
    mat = Layer((60, DESK, 300, H), 3)                                       # a felt mat under the keyboard
    mat.poly([(92, 181), (268, 181), (290, 232), (70, 232)], (70, 84, 104))
    mat.line([(92, 181), (268, 181), (290, 232), (70, 232), (92, 181)], (110, 124, 142), 0.7)
    Sprite(mat).cast(wood, 1, 2, 1.5, 0.6).onto(wood)
    papers(wood)
    sheet = Layer((0, DESK - 1, W, H), 1)
    sheet.rect(0, DESK - 1, W, DESK, (226, 176, 130))
    sheet.image.paste(wood.crop((0, DESK, W, H)), (0, 1))
    return Sprite(sheet)


def papers(wood):
    sheet = Layer((262, DESK, W + 8, 206), 3)                                 # notebook and pencil, back right
    sheet.poly([(276, 181), (314, 180), (326, 196), (282, 198)], (196, 80, 72))
    sheet.poly([(277, 180), (313, 179), (324, 194), (283, 196)], (240, 232, 214))
    for i in range(5):
        sheet.line([(281 + i, 183 + i * 2.6), (311 + i * 2, 182 + i * 2.5)], (150, 164, 190), 0.5)
    sheet.line([(290, 193), (310, 184)], (236, 178, 70), 2)
    sheet.line([(310, 184), (313, 182.6)], (244, 214, 176), 1.6)
    Sprite(sheet).cast(wood, 1, 2, 1.5, 0.5).onto(wood)


# -- the keyboard -------------------------------------------------------------------

ROWS = ((12, (0, 2, 3, 9, 10, 12)), (13, range(14)), (14, range(15)), (15, range(16)), (15, range(16)))
CREAM, TEAL, HOT = (238, 228, 208), (92, 142, 146), CLAY


def deck(u, v):
    """A point on the keyboard: u 0..1 across, v 0..1 from him towards us."""
    half = mix(70, 79, v)
    return X + (u - 0.5) * 2 * half, 185 + v * 29


def key_box(row, i):
    columns, edges = ROWS[row]
    u0, u1 = edges[i] / columns, edges[i + 1] / columns
    return 0.02 + u0 * 0.96, 0.02 + u1 * 0.96, 0.05 + row * 0.18, 0.05 + (row + 1) * 0.18


def keycap(sheet, row, i, down=0.0, glow=CREAM, lit=0.0):
    """One key: a front, a lit top and a dished middle. `down` 0..1; `glow` shines from below, `lit` 0..1."""
    u0, u1, v0, v1 = key_box(row, i)
    (ax, ay), (bx, by) = deck(u0, v0), deck(u1, v0)
    (cx, cy), (dx, dy) = deck(u1, v1), deck(u0, v1)
    high = 3.4 * (1 - 0.8 * down)
    edge = row in (3, 4) and i in (0, len(ROWS[row][1]) - 2) or row == 0 and i != 2
    colour = HOT if (row, i) == (2, 0) else TEAL if edge else CREAM
    sheet.poly([(ax, ay), (bx, by), (cx, cy), (dx, dy)], mix((34, 36, 48), glow, lit))
    colour = mix(colour, glow, 0.6 * lit)
    gap = 0.55
    sheet.poly([(dx + gap, dy - gap - high), (cx - gap, cy - gap - high), (cx - gap, cy - gap), (dx + gap, dy - gap)],
               mix(colour, (30, 26, 50), 0.45))
    sheet.poly([(ax + gap, ay + gap - high), (bx - gap, by + gap - high), (cx - gap, cy - gap - high),
                (dx + gap, dy - gap - high)], colour)
    sheet.poly([(ax + 1.6, ay + 1.3 - high), (bx - 1.6, by + 1.3 - high), (cx - 1.8, cy - 1.7 - high),
                (dx + 1.8, dy - 1.7 - high)], mix(colour, (255, 255, 255), 0.35))


def keyboard(pressed):
    """`pressed`: {(row, key): (down, glow colour, how bright)}"""
    sheet = Layer((98, 176, 266, 224), 3)
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = deck(-0.01, -0.03), deck(1.01, -0.03), deck(1.01, 1.0), deck(-0.01, 1.0)
    sheet.poly([(ax, ay), (bx, by), (cx, cy), (cx - 1, cy + 5), (dx + 1, dy + 5), (dx, dy)], (72, 80, 100))
    sheet.poly([(ax, ay), (bx, by), (cx, cy), (dx, dy)], (116, 124, 146))
    sheet.line([(dx, dy), (cx, cy)], (176, 184, 204), 0.8)
    for row, (_, edges) in enumerate(ROWS):
        for i in range(len(edges) - 1):
            keycap(sheet, row, i, *pressed.get((row, i), ()))
    return Sprite(sheet)


resting_keys = functools.lru_cache(maxsize=1)(lambda: keyboard({}))


# -- the big screen in front, seen from behind ------------------------------------------

@functools.lru_cache(maxsize=1)
def monitor():
    sheet = Layer((-30, 14, 110, H), 2)
    shell, dark = (66, 72, 92), (38, 42, 58)
    sheet.poly([(14, 170), (40, 170), (44, 226), (10, 228)], dark)
    sheet.poly([(-14, 224), (62, 221), (76, 236), (-20, 244)], (86, 92, 112))
    sheet.line([(-14, 224), (62, 221)], (150, 160, 184), 1)
    sheet.poly([(-30, 24), (78, 44), (84, 172), (-30, 196)], shell)
    for i in range(12):                                                       # round shell: lighter in the middle
        k = i / 12
        sheet.poly([(-30, mix(24, 90, k)), (mix(78, 40, k), mix(44, 96, k)), (mix(84, 44, k), mix(172, 122, k)),
                    (-30, mix(196, 130, k))], mix(shell, (112, 120, 146), k))
    sheet.ellipse(14, 108, 9, 11, (150, 158, 180))                            # the maker's badge
    sheet.ellipse(14, 108, 6, 7.6, (96, 104, 130))
    for i in range(7):                                                        # vents
        sheet.line([(8, 48 + i * 2.6), (64, 58 + i * 2.2)], dark, 0.9)
    sheet.rect(30, 24, 48, 37, dark, 3)                                       # webcam
    sheet.line([(20, 160), (8, 200), (24, 240)], (28, 30, 42), 3.4)
    return Sprite(sheet, 1.2)


def bright_edge(image, colour, level):
    """The thin line of screen you see from behind, and its bloom."""
    glow(image, 92, 108, 44, colour, 0.2 * level, 96)
    sheet = Layer((66, 34, 104, 182))
    sheet.poly([(78, 44), (81.5, 45), (87.5, 171), (84, 172)], mix(colour, (255, 255, 255), 0.55))
    sheet.onto(image, blur=0.8)
    glow(image, 42, 30, 7, (90, 255, 130), 0.8)


def sticky(x, y, angle, colour, turn=1.0, blur=0.0, word=None):
    """A sticky note with a curling corner; `turn` narrows it as it tumbles."""
    sheet = Layer((x - 22, y - 22, x + 24, y + 24), 3)
    c, s = math.cos(angle), math.sin(angle)

    def p(a, b):
        return x + a * turn * c - b * s, y + a * turn * s + b * c
    sheet.poly([p(-10, -10), p(10, -10), p(11.5, 9), p(-9, 11)], colour)
    sheet.poly([p(-10, -10), p(10, -10), p(10.2, -6.5), p(-9.8, -6.5)], mix(colour, (120, 60, 40), 0.14))
    sheet.poly([p(10.3, 1), p(11.5, 9), p(3, 9.8)], mix(colour, (255, 255, 255), 0.55))
    if word:
        sheet.text(x, y - 5.5, word, 7, (74, 50, 60))
    for i in range(1 if word else 0, 3):
        sheet.line([p(-5.5, -3 + i * 4), p(5 - i * 2, -3 + i * 4)], mix(colour, (60, 40, 60), 0.55), 0.9)
    return Sprite(sheet, blur)


NOTES = ((86, 60, 0.10, (255, 222, 110)), (88, 88, -0.12, (255, 150, 160)), (89, 148, 0.16, (150, 226, 200)))


@functools.lru_cache(maxsize=4)
def edge_note(i):
    return sticky(*NOTES[i], blur=0.8)


@functools.lru_cache(maxsize=1)
def mug():
    x, y = 288, 204
    sheet = Layer((254, 176, W + 12, H + 14), 3)
    glaze = (92, 148, 152)
    sheet.ring(x - 22, y + 14, 9, 10, mix(glaze, (20, 30, 50), 0.2), 4.4)
    sheet.poly([(x - 20, y), (x + 20, y), (x + 18, y + 36), (x - 18, y + 36)], glaze)
    sheet.ellipse(x, y + 36, 18, 5, glaze)
    for i in range(10):                                                       # round: dark, light, dark
        v = i / 9
        sheet.poly([(x - 20 + i * 4, y), (x - 16 + i * 4, y), (x - 14.4 + i * 3.6, y + 37),
                    (x - 18 + i * 3.6, y + 37)],
                   mix(mix(glaze, (24, 40, 66), 0.5), (170, 214, 208),
                       math.sin(math.pi * (0.1 + v * 0.8)) ** 3 * 0.8))
    sheet.rect(x - 20, y + 24, x + 20, y + 27, (232, 222, 204))
    sheet.ellipse(x, y, 20, 5.6, (206, 232, 226))
    sheet.ellipse(x, y + 0.5, 18, 4.5, (60, 90, 100))
    sheet.ellipse(x, y + 1.8, 16.6, 3.2, (92, 56, 40))
    return Sprite(sheet, 0.7)


# -- Clawd ---------------------------------------------------------------------------------

def headphones(sheet, clawd):
    p, u = clawd.at, clawd.u
    shell, light, pad = (48, 70, 94), (140, 170, 196), (226, 214, 196)

    def band(out, start=0.0):
        """Round the head: a flat arch with soft corners."""
        angles = [mix(math.pi * (1 - start), math.pi * start, i / 28) for i in range(29)]
        return [p(6 + (6.5 + out) * math.copysign(abs(math.cos(a)) ** 0.42, math.cos(a)),
                  2.4 - (3.4 + out) * abs(math.sin(a)) ** 0.42) for a in angles]
    sheet.line([p(2.4, -0.42), p(9.6, -0.42)], pad, u * 0.75)
    sheet.line(band(0), shell, u * 0.82)
    sheet.line(band(0.18, 0.12), light, u * 0.16)
    for side in (-1, 1):
        inner, outer = 6 + side * 5.8, 6 + side * 7.5
        for bx0, bx1, by0, by1, colour in ((inner - side * 0.45, inner + side * 0.6, 0.8, 4.8, pad),
                                           (inner - side * 0.1, inner + side * 0.6, 1.0, 4.6, mix(pad, shell, 0.35)),
                                           (inner + side * 0.4, outer, 0.5, 5.1, shell),
                                           (inner + side * 0.6, outer - side * 0.75, 0.9, 4.7,
                                            mix(shell, light, 0.3)),
                                           (outer - side * 0.4, outer - side * 0.12, 1.4, 4.2, light)):
            (x0, y0), (x1, y1) = p(bx0, by0), p(bx1, by1)
            sheet.rect(x0, y0, x1, y1, colour, min(abs(x1 - x0) / 2, u * 0.4))


def paw(image, clawd, side, reach, light):
    """The stub arm, laid over the edge of the desk onto the keys."""
    p, u = clawd.at, clawd.u
    (x0, y0), (x1, _) = p(6 + side * 8, 5.6), p(6 + side * 5.7, 5.6)
    dx, dy = reach
    end = y0 + u * 2.0 + dy
    y0 = min(y0, end - u * 1.3)                                               # lifted high, the whole arm goes up
    sheet = Layer((min(x0, x1) - 8, y0 - 4, max(x0, x1) + 8, end + 12), 3)
    sheet.poly([(x0, y0), (x1, y0), (x1 + dx, end), (x0 + dx, end)], CLAY)
    sheet.poly([(x0 + dx, end), (x1 + dx, end), (x1 + dx, end + u * 0.62), (x0 + dx, end + u * 0.62)],
               mix(CLAY, (90, 30, 40), 0.42))
    sprite = Sprite(sheet).edge(0, 1, (255, 190, 150), 0.6, 0.4)
    sprite.lit(light).cast(image, 0, 3, 1.6, 0.6).onto(image)


# -- the story -----------------------------------------------------------------------------

ENTER, RED, STICK = 3.4, 4.5, 13.1
CLOSE, INSERT, FIX, WAIT = 5.6, 6.95, 7.75, 8.0      # his face, the one key, his face again
GREEN, BACK, JOY = 9.1, 9.6, 10.6
BLUE_LIGHT, RED_LIGHT, GREEN_LIGHT = (176, 206, 244), (255, 66, 54), (120, 255, 150)
TESTS = 7
CODE = ((150, 196, 250), (240, 160, 120), (240, 226, 190), (130, 214, 200), (190, 160, 236))


def passed(i):
    """When test number i turns green."""
    return mix(FIX + 0.5, GREEN, i / (TESTS - 1))


def screen(t):
    """The colour the monitor throws into the room, and how strongly."""
    if t < ENTER:
        return BLUE_LIGHT, 0.95 + 0.06 * noise(t * 3.1, 4)
    if t < RED:                                                               # the tests run
        return BLUE_LIGHT, 0.75 + 0.2 * math.cos((t - ENTER) * 16) * span(t, ENTER, ENTER + 0.2)
    if t < FIX:
        return mix(BLUE_LIGHT, RED_LIGHT, ease(span(t, RED, RED + 0.15))), 1 + 0.4 * math.exp(-(t - RED) * 4)
    if t < GREEN:
        done = sum(ease(span(t, passed(i), passed(i) + 0.1)) for i in range(TESTS)) / TESTS
        base = mix(RED_LIGHT, BLUE_LIGHT, ease(span(t, FIX, FIX + 0.25)))
        return mix(base, GREEN_LIGHT, done), 0.8 + 0.2 * done
    calm = ease(span(t, STICK, STICK + 1.2))
    return mix(GREEN_LIGHT, BLUE_LIGHT, calm), 1 + 0.4 * math.exp(-(t - GREEN) * 3)


def page(sheet, box, t, mirrored=False):
    """What is on the monitor, for the places where it is reflected: code, or the list of tests."""
    x0, y0, x1, y1 = box
    wide, step = x1 - x0, (y1 - y0) / TESTS

    def bar(a, b, y, colour):
        a, b = (1 - b, 1 - a) if mirrored else (a, b)
        sheet.rect(x0 + a * wide, y, x0 + b * wide, y + step * 0.42, colour, step * 0.2)

    testing = ENTER < t < STICK
    scroll = 0 if testing else t * 1.6
    for row in range(TESTS + 1):
        y = y0 + (row - scroll % 1) * step
        if y < y0 - 0.01 or y > y1 - step * 0.4:
            continue
        rng = random.Random(row + int(scroll) if not testing else row + 90)
        if testing:
            if t < ENTER + 0.12 * row:
                continue
            colour = (120, 140, 170)
            if t >= FIX:
                colour = (110, 255, 150) if t > passed(row) else colour
            elif t >= RED:
                colour = (255, 70, 60)
            bar(0.0, 0.16, y, colour)
            bar(0.26, rng.uniform(0.6, 1.0), y, mix(colour, (60, 70, 90), 0.35))
        else:
            a = rng.choice((0, 0.12, 0.24))
            for _ in range(rng.randint(1, 3)):
                b = min(1, a + rng.uniform(0.12, 0.34))
                bar(a, b, y, rng.choice(CODE))
                a = b + 0.05
                if a > 0.85:
                    break


def reflection(view, t):
    """The monitor again, faint and mirrored in the window behind him."""
    sheet = Layer((96, 14, 170, 88), 2)
    sheet.rect(98, 18, 166, 80, tuple(round(c * 0.13) for c in screen(t)[0]), 2)
    page(sheet, (104, 24, 160, 78), t, mirrored=True)
    faint = Image.new("RGB", (sheet.w, sheet.h))
    faint.paste(sheet.flat(0.6), (0, 0), sheet.flat(0.6))
    faint = faint.point([round(i * 0.6) for i in range(256)] * 3)
    box = (sheet.x, sheet.y, sheet.x + sheet.w, sheet.y + sheet.h)
    view.paste(ImageChops.add(view.crop(box), faint), box)


# -- hands ------------------------------------------------------------------------------------

def busy(t):
    """0..1: is he typing? He rests to think, and stops when the tests run."""
    first = 1 - max(span(t, 1.55, 1.65) - span(t, 2.0, 2.1), span(t, 2.75, 2.85))
    return first if t < CLOSE else span(t, 14.0, 14.15)


def aim(side, beat):
    rng = random.Random(beat * 2 + (side > 0) + 50)
    return rng.uniform(-3, 14) * -side, rng.uniform(3, 13)


def taps(t, side):
    """(dx, dy) of a paw that hops from key to key, and the keys that glow after it."""
    clock = t * 3.4 + (0.5 if side > 0 else 0)
    beat, f = int(clock), clock % 1
    on = busy(t)
    (ax, ay), (bx, by) = aim(side, beat - 1), aim(side, beat)
    go = ease(span(f, 0, 0.55))
    hop = math.sin(math.pi * span(f, 0, 0.6)) * 9
    keys = {}
    if on > 0.5:
        for back in (0, 1):
            age = (f - 0.5 + back) / 3.4
            if age >= 0:
                x, y = aim(side, beat - back)
                keys[(x, y)] = (1.0 if age < 0.12 else 0.0, clamp(1.35 - age / 0.4))
    dx, dy = mix(ax, bx, go), mix(ay, by, go) - hop
    return (dx * on, mix(2, dy, on)), keys


def key_under(x, y):
    """(row, key) at a place on the screen."""
    v = clamp((y - 185) / 29, 0, 0.94)
    half = mix(70, 79, v)
    u = clamp(((x - X) / half / 2 + 0.5 - 0.02) / 0.96, 0, 0.999)
    row = min(4, int(max(0, v - 0.05) / 0.18))
    columns, edges = ROWS[row]
    return row, max(i for i in range(len(edges) - 1) if edges[i] <= u * columns)


def acting(t):
    """His pose over time: (lift, squash, crouch, eyes, look, blink, arms, slump)"""
    blink = max(clamp(1 - abs(t - m) / 0.1) for m in (1.2, 2.3, 9.95, 10.2, 13.75))
    if t < ENTER:                                                             # reads along with the line
        look = (mix(-0.9, 0.2, (t * 0.8) % 1), 0.5) if busy(t) > 0.5 else (-0.8, -0.2)
        return dict(look=look, blink=blink, sway=1.2 * math.sin(t * math.tau * 0.85),
                    bob=0.02 * math.sin(t * math.tau * 1.7) * busy(t))
    if t < RED:
        hope = ease(span(t, ENTER + 0.15, ENTER + 0.5))
        return dict(look=(-0.9, 0.1), lift=5 * hope, bob=-0.03 * hope)
    if t < CLOSE:                                                             # hit by the red
        age = t - RED
        sag = ease(span(age, 0.55, 1.0))
        return dict(look=(-0.9, 0.1 + 0.5 * sag), eyes="wide" if age < 0.55 else "open", blink=0.45 * sag,
                    lift=mix(5 + 9 * math.exp(-age * 6) * math.sin(age * 18), -8, sag), bob=0.07 * sag)
    if t < JOY:                                                               # does not trust it
        lean = ease(span(t, 10.0, 10.3))
        return dict(eyes="wide", look=(-0.8, 0.1), blink=blink, tilt=-0.05 * lean, lift=2)
    if t < STICK:
        age = t - JOY
        crouch = math.sin(math.pi * span(age, 0, 0.24))
        hops = 0 if age < 0.2 else abs(math.sin((age - 0.2) * math.pi / 0.52)) * clamp(1.15 - age / 2.3)
        up = ease_out(span(age, 0.12, 0.35)) * (1 - ease(span(age, 1.75, 2.1)))
        land = clamp(1 - hops * 5) * span(age, 0.6, 0.62) * clamp(1.6 - age)
        return dict(eyes="happy", lift=hops * 30, bob=0.13 * crouch + 0.10 * land - 0.05 * hops,
                    arms=4.6 * up, tilt=0.07 * math.sin(age * 6.04) * up)
    age = t - STICK                                                           # the note lands on his face
    sigh = ease(span(age, 0.75, 1.0))
    return dict(look=(0.45, -0.5 + sigh), bob=0.10 * math.exp(-age * 5) * math.cos(age * 16) + 0.03 * sigh,
                blink=max(blink, 0.45 * sigh))


def on_him(colour):
    """Paler than the screen, so that he stays orange in green light."""
    return mix(colour, (255, 236, 214), 0.5)


def room_light(colour, level, ambient=(98, 104, 148)):
    light = Light(ambient, 0.25)
    light.lamp(LAMP[0], LAMP[1], 170, (190, 116, 56), 1).lamp(LAMP[0], LAMP[1], 60, (90, 60, 30), 1)
    return light.lamp(84, 120, 250, colour, level * 0.7, 190)


def across_the_desk(t):
    colour, level = screen(t)
    light, soft = room_light(colour, level), room_light(on_him(colour), level, (128, 120, 146))
    image = light.on(room())
    view = city()
    traffic(view, t)
    reflection(view, t)
    rain(view, t)
    image.paste(view.crop((GLASS[0], 0, GLASS[2], GLASS[3])), (GLASS[0], 0))
    by_the_window().copy().lit(light).onto(image)
    lamp().onto(image)
    glow(image, LAMP[0], LAMP[1] + 4, 90, (120, 62, 24), 0.9)
    clawd = clawd_at_work(image, t, soft, colour)
    desk().copy().lit(light).onto(image)
    hands(image, clawd, t, light, soft)
    cup = max(0, math.sin((t - JOY - 0.62) * math.pi / 0.52)) * 5 if JOY + 0.62 < t < JOY + 1.14 else 0
    mug().copy().lit(light).onto(image, dy=-cup)
    steam(image, 288, 202 - cup, t, 60, 6, strength=0.7)
    glow(image, 92, 108, 74, colour, 0.42 * level, 104)
    monitor().copy().lit(light).shade((255, 255, 255), (150, 160, 190), sideways=True).onto(image)
    bright_edge(image, colour, level)
    for i in range(3):
        if i != 1 or t < LOOSE:
            edge_note(i).onto(image)
    if t >= LOOSE:
        flying_note(image, clawd, t)
    if JOY + 0.15 < t < JOY + 1.6:                                            # pops up, and shrinks away
        bubble(image, 104, 30, "it works?!", 16, (138, 66), min(t - JOY - 0.15, (JOY + 1.6 - t) * 0.8), True)
    return image


def clawd_at_work(image, t, light, colour):
    pose = dict(look=(0, 0), eyes="open", blink=0, lift=0, bob=0, arms=0, tilt=0, sway=0) | acting(t)
    lift, up = pose["lift"], pose["arms"]
    arm = (1.6 * up / 4.6, mix(-2, 4.6, up / 4.6)) if up > 0.9 else (-3, 0)
    clawd = Clawd(X + pose["sway"], SEAT, U, crouch=1 - clamp((lift - 6) / 12), lift=lift, squash=pose["bob"],
                  tilt=pose["tilt"],
                  look=pose["look"], eyes=pose["eyes"], blink=pose["blink"], arms=(arm, arm))
    headphones(clawd.layer, clawd)
    body = Sprite(clawd.layer).shade((255, 255, 255), (206, 184, 196))
    body.edge(5, 1, mix(colour, (255, 255, 255), 0.25), 0.55, 3).edge(-1, 1, (255, 196, 130), 0.6, 0.7)
    body.lit(light).onto(image)
    return clawd


def hands(image, clawd, t, light, soft):
    pressed, typing = {}, []
    for side in (-1, 1):
        reach, keys = taps(t, side)
        if ENTER - 0.5 < t < RED and side > 0:                                # up it goes, and down on Enter
            wind = ease(span(t, ENTER - 0.5, ENTER - 0.18)) - ease(span(t, ENTER - 0.05, ENTER + 0.03))
            reach = (0, mix(4, 8, span(t, ENTER, ENTER + 0.03)) - 26 * wind)
            keys = {(238, 196): (1.0, clamp(1 - (t - ENTER) * 2))} if t > ENTER else {}
        typing.append(reach)
        for place, (down, shine) in keys.items():
            ripple(pressed, key_under(X + side * 68 + place[0], clawd.at(0, 5.6)[1] + 22 + place[1]), down, shine)
    if JOY < t < STICK:                                                       # the keys do a wave for him
        for row, (columns, edges) in enumerate(ROWS):
            for i in range(len(edges) - 1):
                u = (t - JOY) * 1.9 - edges[i] / columns - row * 0.05
                wave = max(0, math.sin(u * math.tau)) * clamp((STICK - t) * 3)
                hue = PARTY[int((edges[i] / columns * 5 + t * 6)) % len(PARTY)]
                pressed[(row, i)] = (-0.9 * wave, hue, clamp(wave + 0.35))
    (keyboard(pressed) if pressed else resting_keys().copy()).lit(light).onto(image)
    if acting(t).get("arms", 0) <= 0.9:
        for side, reach in zip((-1, 1), typing):
            paw(image, clawd, side, reach, soft)


def ripple(pressed, key, down, shine):
    """A pressed key goes down, and a ring of warm light runs out under its neighbours."""
    reach = (1.35 - shine) * 11
    for row in range(5):
        for i in range(len(ROWS[row][1]) - 1):
            away = math.hypot((row - key[0]) * 1.3, i - key[1])
            lit = shine * clamp(1 - abs(away - reach) / 1.6) if row else 0
            if lit > 0.08 or away == 0:
                pressed[(row, i)] = (down if away == 0 else 0, (255, 176, 84), lit)


PARTY = ((255, 120, 110), (255, 200, 90), (120, 240, 150), (100, 200, 255), (200, 150, 255))
LOOSE = 12.0


def flying_note(image, clawd, t):
    """Shaken loose by all the jumping, it sails over and sticks to his forehead."""
    u = span(t, LOOSE, STICK)
    x1, y1 = clawd.at(6.2, 1.9)
    if u >= 1:
        flap = 0.10 * math.exp(-(t - STICK) * 4) * math.cos((t - STICK) * 20)
        sticky(x1, y1, -0.07 + flap, NOTES[1][3], word="TODO").cast(image, 1, 2, 1.2, 0.35, (90, 30, 30)).onto(image)
        return
    x = mix(NOTES[1][0], x1, ease(u)) + math.sin(u * 9) * 10 * (1 - u)
    y = mix(NOTES[1][1], y1, ease(u)) - math.sin(math.pi * u ** 0.8) * 52 + math.sin(u * 13) * 5 * (1 - u)
    sticky(x, y, math.sin(u * 9) * 0.6 * (1 - u) - 0.07, NOTES[1][3], 0.35 + 0.65 * abs(math.cos(u * 9.42)),
           word="TODO").onto(image)


# -- the close-up ----------------------------------------------------------------------------------

@still
def far_away():
    """The same window and lamp, much nearer and quite out of focus."""
    view = city().crop((90, 20, 254, 143)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5))
    wall = Layer((226, 0, W, H), 1)
    wall.rect(244, 0, W, H, (66, 44, 52))
    wall.rect(228, 0, 250, H, (150, 70, 62))
    wall.onto(view, blur=5)
    glow(view, 296, 60, 130, (190, 100, 40), 1)
    glow(view, 296, 66, 52, (150, 120, 70), 1)
    return view


def lamplight(colour, level):
    """The light of both close-ups."""
    light = Light((134, 118, 128), 0.3)
    return light.lamp(320, 40, 220, (150, 84, 36), 1).lamp(10, 130, 330, on_him(colour), level * 0.85, 250)


def face(t):
    colour, level = screen(t)
    push = ease_out(span(t, CLOSE, INSERT)) * 0.6 + 0.4 * ease(span(t, INSERT, BACK))
    image = far_away()
    for i in range(2):                                                         # a car goes by
        x = (t * 46 + i * 130) % 340 - 20
        glow(image, x, 34, 26, (110, 90, 60), 0.8, power=0.9)
    pose = staring(t)
    clawd = Clawd(154 - 4 * push, 262 + pose.pop("sink"), mix(26.5, 29, push), crouch=1, arms=((-3, 0), (-3, 0)),
                  **pose)
    headphones(clawd.layer, clawd)
    eyes_reflect(clawd, pose, t)
    body = Sprite(clawd.layer).shade((255, 255, 255), (206, 184, 196))
    body.edge(9, 2, mix(colour, (255, 255, 255), 0.2), 0.5, 5).edge(-3, 2, (255, 200, 120), 0.8, 1.5)
    body.lit(lamplight(colour, level)).onto(image)
    glow(image, -10, 150, 170, colour, 0.36 * level, 170)
    over_the_top(image, colour, level)
    return image


@functools.lru_cache(maxsize=1)
def monitor_top():
    """We look over the edge of the monitor, too near to be sharp."""
    sheet = Layer((-20, 176, W + 20, H + 20), 1)
    sheet.rect(224, 186, 256, 212, (40, 44, 60), 8)
    sheet.poly([(-20, 202), (W + 20, 214), (W + 20, H + 20), (-20, H + 20)], (40, 44, 60))
    sheet.poly([(-20, 210), (W + 20, 221), (W + 20, 226), (-20, 215)], (70, 76, 98))
    note = Layer((40, 186, 100, H + 20), 1)
    note.poly([(52, 198), (90, 194), (95, 236), (56, 240)], (228, 190, 92))
    sheet.image.alpha_composite(note.image, (60, 10))
    return Sprite(sheet, 2.6)


def over_the_top(image, colour, level):
    edge = Layer((-10, 188, W + 10, 224), 1)
    edge.line([(-10, 203), (W + 10, 214)], mix(colour, (255, 255, 255), 0.4), 5)
    edge.onto(image, blur=2.6, alpha=0.8 * clamp(level))
    monitor_top().onto(image)
    glow(image, 240, 200, 12, (90, 255, 130), 0.7)


def staring(t):
    """Left, right, a long blink. After the key: the wait, and then he sees it."""
    look = (-0.6 + 1.2 * ease(span(t, 6.0, 6.2)) - 1.2 * ease(span(t, 6.45, 6.65)),
            0.1 + 0.6 * ease(span(t, 6.75, 6.9)))
    if t > INSERT:
        look = (-0.6, 0.1)
    blink = max(clamp(1 - abs(t - m) / 0.11) for m in (6.32, 6.75, FIX + 0.35))
    pop = spring(t - GREEN, 2.2, 7) if t > GREEN else 0
    return dict(look=look, blink=max(blink, 0.42 * (1 - ease(span(t, passed(1), passed(4))))),
                eyes="wide" if t > GREEN else "open", squash=-0.03 * pop, sink=3 * math.sin(t * 1.4) - 6 * pop)


def eyes_reflect(clawd, pose, t):
    """The list of tests, tiny, in both of his eyes."""
    wide = pose["eyes"] == "wide"
    half, tall = (0.75, 1.4) if wide else (0.5, 1.0)
    cx, cy = pose["look"][0] * 0.8, 3 + pose["look"][1] * 0.7
    lid = cy - tall + (0 if wide else pose["blink"] * 1.6)
    for column in (2.5, 9.5):
        (x0, y0), (x1, y1) = clawd.at(column + cx - half, cy - tall), clawd.at(column + cx + half, cy + tall)
        inset = clawd.u * 0.16
        sheet = Layer((x0, clawd.at(0, lid)[1], x1, y1), clawd.layer.s)
        if wide:                                                               # the glint moves to the corner
            sheet.rect(x0, y0, x1, y1, EYE)
            sheet.rect(x1 - inset * 2.4, y0 + inset * 0.7, x1 - inset * 0.7, y0 + inset * 2.4, (255, 250, 244))
        page(sheet, (x0 + inset, y0 + inset * 1.5, x1 - inset * (2.4 if wide else 1), y1 - inset), t)
        clawd.layer.image.alpha_composite(sheet.image, (round((sheet.x - clawd.layer.x) * sheet.s),
                                                       round((sheet.y - clawd.layer.y) * sheet.s)))


@still
def key_scene():
    """The keyboard from close by: only the middle row is sharp."""
    image = far_away().filter(ImageFilter.GaussianBlur(4)).point([i // 2 for i in range(256)] * 3)
    image.paste(gradient([(0, (92, 100, 124)), (1, (60, 66, 88))], W, 180), (0, 60))
    for row, blur in ((0, 2.2), (1, 0.7)):
        big_row(row, blur).onto(image)
    return image


def big_row(row, blur, only=None, down=0.0):
    """One row of large keys, getting larger towards us. `only` picks a single key."""
    y, size = (74, 118, 176)[row], (50, 66, 86)[row]
    sheet = Layer((-40, y - 16, W + 40, y + size + 30), 2)
    words = ("ASDFGH", "FIX?JK", "ZXCVBN")[row]
    for i in range(6):
        if only is not None and i != only:
            continue
        x = 160 + (i - 2.0 + (0.3, 0.0, -0.35)[row]) * size * 1.08
        colour = {(1, 2): HOT, (1, 4): TEAL}.get((row, i), CREAM)
        keycap_big(sheet, x, y + down, size, words[i], colour)
    return Sprite(sheet, blur)


def keycap_big(sheet, x, y, size, letter, colour):
    top, foot, deep = size * 0.40, size * 0.5, size * 0.62
    sheet.rect(x - foot - 1, y + 2, x + foot + 1, y + deep + size * 0.36, (26, 28, 42), 5)
    sheet.poly([(x - top, y), (x + top, y), (x + foot, y + deep), (x + foot, y + size * 0.92),
                (x - foot, y + size * 0.92),
                (x - foot, y + deep)], mix(colour, (40, 28, 60), 0.4))
    sheet.poly([(x - top, y), (x - top + 4, y + 2), (x - top, y + deep), (x - foot, y + deep)],
               mix(colour, (255, 255, 255), 0.3))
    for k in range(6):                                                        # a dished top, light at the far side
        v = k / 6
        sheet.rect(x - top + v * 5, y + v * 4, x + top - v * 5, y + deep * 0.92 - v * 3,
                   mix(colour, (255, 252, 244), 0.1 + v * 0.36),
                   size * 0.12)
    sheet.text(x, y + deep * 0.16, letter, size * 0.42, mix(colour, (50, 34, 56), 0.75))


@functools.lru_cache(maxsize=2)
def the_key(down):
    return big_row(1, 0.4, 2, 7.0 * down)


def one_key(t):
    """He hovers, trembles, and presses the one key that is left to try."""
    colour, level = screen(t)
    light = lamplight(colour, level)
    image = light.on(key_scene())
    down = int(t > FIX)
    the_key(down).copy().lit(light).onto(image)
    fall = ease_in(span(t, FIX - 0.13, FIX))
    high = mix(72 - 34 * ease_out(span(t, INSERT, INSERT + 0.4)) + 2 * noise(t * 16, 3), -7, fall)
    big_paw(image, 166 + noise(t * 9, 5) * 2 * (1 - fall), 136 - high, light, clamp(1 - high / 70))
    near_row().copy().lit(light).onto(image)
    glow(image, -10, 90, 170, colour, 0.35 * level, 190)
    return image


near_row = functools.lru_cache(maxsize=1)(lambda: big_row(2, 3.2))


def big_paw(image, x, y, light, near):
    """His arm from the top of the picture; `near` 0..1 darkens its shadow on the key."""
    shadow(image, x, 146, 40, 16, 0.75 * near)
    sheet = Layer((x - 44, -20, x + 44, max(10, y + 14)), 2)
    sheet.rect(x - 33, -20, x + 33, y, CLAY)
    sheet.rect(x - 33, y - 1, x + 33, y + 11, mix(CLAY, (90, 30, 40), 0.42))
    paw = Sprite(sheet).edge(7, 0, (255, 220, 200), 0.35, 4).edge(-2, 0, (255, 200, 120), 0.8, 1)
    paw.edge(1, 1, (255, 200, 170), 0.5, 0.6).lit(light).onto(image)


def draw(t, length):
    if INSERT <= t < WAIT:
        return one_key(t)
    return face(t) if CLOSE <= t < BACK else across_the_desk(t)
