"""Friday, one minute to five: Clawd, a server hall and one big red button. This is fine."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageFilter

from ..clawd import Clawd
from ..stage import (H, W, Layer, Light, bubble, clamp, ease, ease_in, ease_out, glow, gradient, mix,
                     noise, put, shadow, span, spring, still)
from ._kit_d import ball, clouds, drifting, levels, mug, paint, shine, soft, solid, tin, warp

LENGTH = 15.0
CLOSE, OPEN, SLAM, WIDE = 3.4, 3.9, 6.0, 6.9    # cut, cover up, press, cut back
OUT = (7.5, 7.8, 8.05, 8.25, 8.42, 8.57, 8.7)     # the rows of lamps go out, the far ones first
ALARM = 10.1

EYE_X, EYE_Y, FOCUS = 160, 110, 150                # the camera of the wide shot
AISLE, FLOOR, TOP, CEILING = 1.55, 1.26, -1.36, -1.86
FRONT, DEEP, ROWS = 1.35, 0.95, 10                 # nearest rack, depth of a rack, how many
GROUND, HERO, STAND = 207, 122, 214


def see(x, y, z):
    """Where a point in the hall is on the screen."""
    return EYE_X + FOCUS * x / z, EYE_Y + FOCUS * y / z


# -- racks ------------------------------------------------------------------------------

RACK_W, RACK_H = 150, 400
GREEN, BLUE, AMBER = (90, 255, 170), (90, 190, 255), (255, 190, 80)


@functools.lru_cache(maxsize=4)
def rack(kind):
    """(front of a rack, its lamps as (x, y, colour, group))"""
    rng = random.Random(kind * 7 + 5)
    sheet = Layer((0, 0, RACK_W, RACK_H), 2)
    lamps = []
    sheet.rect(0, 0, RACK_W, RACK_H, (62, 74, 98))
    sheet.rect(9, 6, RACK_W - 9, RACK_H - 10, (24, 30, 44))
    for x in (4.5, RACK_W - 4.5):
        for y in range(10, RACK_H, 13):
            sheet.ellipse(x, y, 1.5, 1.5, (30, 36, 52))
    y = 9
    while y < RACK_H - 30:
        unit = rng.choice((disks, server, server, switch, screen, server, disks, switch))
        y += unit(sheet, y, rng, lamps) + 1.5
    sheet.rect(9, y, RACK_W - 9, RACK_H - 10, (46, 56, 76))
    sheet.rect(0, 0, 2.5, RACK_H, (120, 138, 170))
    sheet.rect(RACK_W - 4, 0, RACK_W, RACK_H, (20, 24, 36))
    return sheet.flat(), lamps


def face(sheet, y, high, colour):
    """The steel front of one machine, lit from above."""
    for i in range(6):
        sheet.rect(10, y + high * i / 6, RACK_W - 10, y + high * (i + 1) / 6 + 0.5,
                   mix(mix(colour, (190, 206, 230), 0.32), mix(colour, (12, 16, 30), 0.45), i / 5))
    for x in (13, RACK_W - 19):                                  # the handles
        sheet.rect(x, y + 2, x + 6, y + high - 2, (128, 142, 168), 1.5)
        sheet.rect(x + 1.8, y + 3, x + 4, y + high - 3.5, (52, 62, 84), 1)


def disks(sheet, y, rng, lamps):
    face(sheet, y, 40, (70, 82, 108))
    for row in range(2):
        for i in range(8):
            x, top = 24 + i * 13, y + 3 + row * 18
            sheet.rect(x, top, x + 11.5, top + 16, (34, 42, 60), 1)
            sheet.rect(x + 1, top + 1, x + 10.5, top + 3.5, (110, 126, 156))
            sheet.rect(x + 2, top + 5.5, x + 9.5, top + 11, (52, 62, 84))
            if rng.random() < 0.8:
                lamps.append((x + 3.5, top + 13.4, rng.choice((GREEN, GREEN, GREEN, BLUE)), rng.randrange(5)))
    return 40


def server(sheet, y, rng, lamps):
    high = rng.choice((15, 15, 24))
    face(sheet, y, high, rng.choice(((60, 72, 96), (84, 94, 116), (48, 58, 80))))
    for i in range(16):
        sheet.rect(26 + i * 4.2, y + 4, 28.4 + i * 4.2, y + high - 4, (24, 30, 44))
    sheet.rect(97, y + 4, 107, y + 8, (170, 184, 204))
    for i in range(3):
        if rng.random() < 0.85:
            lamps.append((112 + i * 5, y + high / 2, rng.choice((GREEN, BLUE, BLUE, AMBER)), rng.randrange(5)))
    return high


def switch(sheet, y, rng, lamps):
    """Patch panel: the cables hang down over the machine below."""
    face(sheet, y, 24, (56, 66, 90))
    for row in range(2):
        for i in range(12):
            x = 25 + i * 8.6
            sheet.rect(x, y + 4 + row * 9, x + 6, y + 10 + row * 9, (16, 20, 32))
            if rng.random() < 0.45:
                lamps.append((x + 3, y + 3 + row * 9, rng.choice((GREEN, GREEN, AMBER)), rng.randrange(5)))
    for _ in range(11):
        x = 28 + rng.randrange(12) * 8.6
        side = 12 if x < 75 else RACK_W - 12
        colour = rng.choice(((70, 150, 220), (232, 196, 92), (90, 190, 190), (200, 210, 224), (120, 110, 200)))
        sag = rng.uniform(12, 34)
        curve = [(mix(x, side, u * u), y + 9 + sag * math.sin(u * 2.2)) for u in (i / 10 for i in range(11))]
        sheet.line(curve, mix(colour, (10, 14, 30), 0.35), 2.6)
        sheet.line([(a, b - 0.6) for a, b in curve], colour, 1.2)
    return 24


def screen(sheet, y, rng, lamps):
    face(sheet, y, 32, (64, 76, 100))
    sheet.rect(28, y + 4, 92, y + 28, (14, 40, 56), 2)
    points = [(31 + i * 4, y + 18 + rng.uniform(-8, 6)) for i in range(15)]
    sheet.line(points, (110, 230, 240), 1.6)
    for i in range(4):
        lamps.append((100 + i * 6, y + 10, BLUE, rng.randrange(5)))
        sheet.rect(98 + i * 6, y + 17, 102 + i * 6, y + 26, (150, 164, 190))
    return 32


def wall(side, z, high, low):
    """Corners of one rack front, or of its mirror image in the floor."""
    near, far = (z, z + DEEP * 0.97)
    left, right = (near, far) if side < 0 else (far, near)
    x = side * AISLE
    return see(x, high, left), see(x, high, right), see(x, low, right), see(x, low, left)


# -- the hall ----------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def bare_hall():
    """Everything that stands still, in plain daylight colours, at twice the screen size."""
    sheet = Layer(scale=2)
    sheet.rect(0, 0, W, H, (40, 52, 74))
    end = FRONT + ROWS * DEEP
    sheet.poly([see(-AISLE - 1, CEILING, FRONT * 0.7), see(AISLE + 1, CEILING, FRONT * 0.7),
                see(AISLE + 1, CEILING, end),
                see(-AISLE - 1, CEILING, end)], (52, 62, 84))
    mirror = Layer(scale=2)
    mirror.rect(0, 0, W, H, (40, 52, 74))
    for i in reversed(range(ROWS)):
        z = FRONT + i * DEEP
        for side in (-1, 1):
            front = rack((i * 2 + (side > 0)) % 4)[0]
            warp(sheet, front, wall(side, z, TOP, FLOOR))
            warp(mirror, front.transpose(Image.FLIP_TOP_BOTTOM), wall(side, z, FLOOR, 2 * FLOOR - TOP))
    floor(sheet, mirror, end)
    far_wall(sheet, end)
    overhead(sheet, end)
    return sheet.image.convert("RGB")


def floor(sheet, mirror, end):
    """Polished tiles: the racks shine back out of them, more so far away."""
    tiles = Layer(scale=2)
    tiles.poly([see(-AISLE, FLOOR, 1.0), see(AISLE, FLOOR, 1.0), see(AISLE, FLOOR, end), see(-AISLE, FLOOR, end)],
               (84, 98, 124))
    rng = random.Random(3)
    step = AISLE * 2 / 5
    z = 1.0
    while z < end:
        for i in range(5):
            x = -AISLE + i * step
            tone = rng.uniform(-0.10, 0.12)
            tiles.poly([see(x, FLOOR, z), see(x + step, FLOOR, z), see(x + step, FLOOR, z + step),
                        see(x, FLOOR, z + step)], mix((84, 98, 124),
                                                      (160, 180, 210) if tone > 0 else (20, 26, 44), abs(tone)))
        tiles.line([see(-AISLE, FLOOR, z), see(AISLE, FLOOR, z)], (36, 44, 64), max(0.5, 1.6 / z))
        tiles.line([see(-AISLE, FLOOR, z + 0.02), see(AISLE, FLOOR, z + 0.02)], (128, 146, 176), max(0.4, 0.8 / z))
        z += step
    for i in range(6):
        x = -AISLE + i * step
        tiles.line([see(x, FLOOR, 1.0), see(x, FLOOR, end)], (40, 48, 70), 0.9)
    back = mirror.image.convert("RGB").filter(ImageFilter.GaussianBlur(3))
    plain = tiles.image.convert("RGB")
    fade = gradient([(0, (190,) * 3), (0.4, (170,) * 3), (0.62, (140,) * 3), (1, (84,) * 3)], *plain.size).getchannel(0)
    sheet.image.paste(Image.composite(back, plain, fade), (0, 0), tiles.image.getchannel("A"))


def far_wall(sheet, end):
    (x0, y0), (x1, y1) = see(-AISLE, CEILING, end), see(AISLE, FLOOR, end)
    sheet.rect(x0, y0, x1, y1, (96, 126, 160))
    sheet.rect(150, y1 - 23, 170, y1, (60, 78, 108))
    sheet.rect(151, y1 - 22, 159.6, y1, (120, 150, 184))
    sheet.rect(160.4, y1 - 22, 169, y1, (120, 150, 184))
    for x in (155, 165):
        sheet.rect(x - 2, y1 - 19, x + 2, y1 - 11, (196, 230, 250))


def overhead(sheet, end):
    """Cable trays full of bundles on both sides, pipes, and frames across the ceiling."""
    rng = random.Random(9)
    for i in reversed(range(ROWS + 1)):
        z = FRONT + i * DEEP
        sheet.line([see(-AISLE - 1, CEILING, z), see(AISLE + 1, CEILING, z)], (30, 38, 56), 5 / z)
        sheet.line([see(-AISLE - 1, CEILING + 0.03, z), see(AISLE + 1, CEILING + 0.03, z)], (92, 108, 138), 1.6 / z)
    for side in (-1, 1):
        inner, outer = side * 0.86, side * 1.5
        sheet.poly([see(inner, -1.52, 0.9), see(outer, -1.52, 0.9), see(outer, -1.52, end), see(inner, -1.52, end)],
                   (34, 42, 60))
        for k in range(13):
            colour = rng.choice(((60, 120, 190), (60, 120, 190), (214, 176, 84), (70, 160, 170),
                                 (150, 160, 184), (92, 84, 160)))
            x = mix(inner, outer, (k + 0.5) / 13)
            path = []
            for j in range(26):
                z = 0.9 * (end / 0.9) ** (j / 25)
                path.append(see(x + 0.025 * math.sin(z * 3 + k), -1.51 + 0.03 * math.sin(z * 5 + k * 2), z))
            for (a, b), j in zip(zip(path, path[1:]), range(25)):
                wide = max(0.4, 6.0 / (0.9 * (end / 0.9) ** (j / 25)))
                sheet.line([a, b], mix(colour, (14, 18, 34), 0.42), wide)
                sheet.line([(a[0], a[1] + wide * 0.18), (b[0], b[1] + wide * 0.18)], colour, wide * 0.4)
        for i in reversed(range(ROWS * 2)):                   # the rungs that carry them
            z = FRONT * 0.8 + i * DEEP / 2
            sheet.line([see(inner, -1.48, z), see(outer, -1.48, z)], (112, 128, 158), 3.2 / z)
        sheet.line([see(inner, -1.54, 0.9), see(inner, -1.54, end)], (140, 158, 190), 1.4)
        sheet.line([see(inner, -1.48, 0.9), see(inner, -1.48, end)], (66, 80, 108), 1.2)


def tubes(sheet, rows):
    """The lamps in the ceiling and their long reflections."""
    for i in range(rows):
        z = FRONT + (i + 0.2) * DEEP
        for y, colour in ((CEILING + 0.02, (226, 244, 255)), (2 * FLOOR - CEILING, (90, 120, 150))):
            sheet.poly([see(-0.42, y, z), see(0.42, y, z), see(0.42, y, z + 0.5), see(-0.42, y, z + 0.5)],
                       colour)


def beyond(rows):
    """The part of the screen behind the first `rows` racks."""
    deep = FRONT + rows * DEEP
    (x0, y0), (x1, y1) = see(-AISLE, CEILING, deep), see(AISLE, FLOOR, deep)
    return tuple(round(v) for v in (max(0, x0), max(0, y0), min(W, x1), min(H, y1)))


@functools.lru_cache(maxsize=ROWS + 1)
def cold_hall(rows=ROWS):
    """Working hours: cold white lamps, blue air. Only the first `rows` lamps are on."""
    lit = rows / ROWS
    light = Light(mix((26, 34, 60), (92, 112, 160), lit), 0.35)
    for i in range(rows):
        z = FRONT + (i + 0.4) * DEEP
        light.lamp(*see(0, CEILING, z), 330 / z + 12, (74, 92, 104), 1, 300 / z + 10)
    light.lamp(165, 215, 120, (70, 80, 86), lit, 44)
    if rows < ROWS:
        light.map.paste((24, 32, 56), beyond(rows))
        light.map = light.map.filter(ImageFilter.GaussianBlur(5))
    else:
        light.lamp(EYE_X, EYE_Y, 80, (90, 120, 130), 1)
    image = light.on(bare_hall().reduce(2))
    lamps = Layer(scale=2)
    tubes(lamps, rows)
    bright = lamps.onto(Image.new("RGB", (W, H)))
    image = shine(shine(image, soft(bright, 0.6)), soft(bright, 10))
    glow(image, EYE_X, EYE_Y, 74, (56, 104, 136), lit ** 3)
    glow(image, EYE_X, EYE_Y, 24, (90, 120, 130), lit ** 3)
    return image


@functools.lru_cache(maxsize=5)
def rack_lamps(group):
    """The light of one fifth of all the little lamps, and what the floor gives back."""
    sheet, back = Layer(scale=2), Layer(scale=1)
    for i in range(ROWS):
        z = FRONT + i * DEEP
        for side in (-1, 1):
            for x, y, colour, mine in rack((i * 2 + (side > 0)) % 4)[1]:
                if mine != group:
                    continue
                along = x / RACK_W if side < 0 else 1 - x / RACK_W
                deep, high = z + DEEP * 0.97 * along, mix(TOP, FLOOR, y / RACK_H)
                r, far = max(0.35, 1.9 / deep), clamp(1.25 - deep / 9)
                sheet.ellipse(*see(side * AISLE, high, deep), r, r * 1.3, mix((0, 0, 0), colour, far))
                back.ellipse(*see(side * AISLE, 2 * FLOOR - high, deep), r, r + 2, mix((0, 0, 0), colour, far * 0.3))
    black = Image.new("RGB", (W, H))
    out = sheet.onto(black.copy())
    halo = out.filter(ImageFilter.GaussianBlur(2.2)).point([min(255, i * 2) for i in range(256)] * 3)
    return shine(shine(out, halo), back.onto(black, blur=1.6))


def blink_lamps(image, t, strength=1.0):
    for group in range(5):
        on = 0.55 + 0.45 * math.sin(t * (2.1 + group * 0.9) + group * 1.7)
        image = shine(image, rack_lamps(group), round(strength * (0.35 + 0.65 * (on > 0.4)), 2))
    return image


@functools.lru_cache(maxsize=3)
def mist_sheet(seed):
    return levels(clouds(640, 84, seed, 80, 4, wrap=True), 96, 200)


def mist(image, t, colour, strength):
    """Cold air creeping over the floor."""
    for seed, speed in ((5, 9), (6, -14)):
        cloud = drifting(mist_sheet(seed), t * speed + 90, W)
        fade = gradient([(0, (0,) * 3), (0.45, (150,) * 3), (1, (255,) * 3)], W, 84).getchannel(0)
        mask = Image.composite(cloud, Image.new("L", cloud.size), fade).point([round(i * strength) for i in range(256)])
        image.paste(colour, (0, H - 84), mask)


# -- the sign, the pedestal ------------------------------------------------------------------

DOTS = {
    "F": "11111 10000 11110 10000 10000 10000 10000", "R": "11110 10001 10001 11110 10100 10010 10001",
    "I": "111 010 010 010 010 010 111", "1": "010 110 010 010 010 010 111",
    "6": "01110 10000 11110 10001 10001 10001 01110", "5": "11111 10000 11110 00001 00001 10001 01110",
    "9": "01110 10001 10001 10001 01111 00001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "0": "01110 10001 10001 10001 10001 10001 01110", ":": "0 0 1 0 1 0 0", " ": "00 00 00 00 00 00 00",
}


@functools.lru_cache(maxsize=8)
def sign(words, lit=True):
    """The dot matrix clock that hangs from the ceiling."""
    step, columns = 2.3, sum(len(DOTS[c].split()[0]) + 1 for c in words) - 1
    wide = columns * step + 14
    x0, y0 = EYE_X - wide / 2, 18
    sheet = Layer((x0 - 6, 0, x0 + wide + 6, y0 + 34), 4)
    for x in (x0 + 14, x0 + wide - 14):
        sheet.line([(x, 0), (x, y0)], (92, 106, 134), 1.6)
        sheet.line([(x - 0.5, 0), (x - 0.5, y0)], (150, 168, 196), 0.5)
    sheet.rect(x0 - 2, y0 - 1, x0 + wide + 2, y0 + 28, (32, 38, 54), 3)
    sheet.rect(x0 - 2, y0 - 2, x0 + wide + 2, y0 + 25, (86, 98, 124), 3)
    sheet.rect(x0, y0, x0 + wide, y0 + 23, (12, 13, 20), 1.5)
    x = x0 + 7 + step / 2
    for char in words:
        rows = DOTS[char].split()
        for r, row in enumerate(rows):
            for c, on in enumerate(row):
                on = lit and on == "1"
                sheet.ellipse(x + c * step, y0 + 4.6 + r * step, 1.0, 1.0, (255, 176, 60) if on else (44, 34, 30))
        x += (len(rows[0]) + 1) * step
    return sheet.flat(), sheet.x, sheet.y


def hang_sign(image, words, strength=1.0):
    if strength <= 0:
        return
    put(image, *sign(words))
    glow(image, EYE_X, 30, 80, (92, 52, 14), strength, 34)


def pedestal(image, x, y, k, *, cover=0.0, pressed=0.0, lit=1.0, night=False, dim=1.0):
    """The button on its stand. (x, y): middle of the top. k: pixels per unit.
    cover: 0 shut .. 1 open. pressed: 0..1."""
    steel, dark = ((170, 184, 208), (38, 46, 68)) if not night else ((112, 104, 126), (22, 20, 36))
    sheet = Layer((x - 34 * k, y - 26 * k, x + 34 * k, min(H + 4, y + 50 * k)), 4 if k < 2 else 2)
    foot = y + 36 * k
    tin(sheet, x, 23 * k, foot - 2 * k, foot + 2 * k, 6 * k, steel, dark)
    sheet.ellipse(x, foot - 2 * k, 23 * k, 6 * k, mix(dark, steel, 0.55))
    tin(sheet, x, 17 * k, y + 5 * k, foot - 1 * k, 4.5 * k, steel, dark)
    plate(sheet, x, y + 21 * k, k)
    tin(sheet, x, 25 * k, y, y + 5.5 * k, 7.5 * k, (246, 200, 66), (120, 74, 26))
    for i in range(-7, 8):                                                # hazard stripes round the edge
        a, b = (clamp(i / 7 + d, -1, 1) for d in (0.0, 0.07))
        da, db = (math.sqrt(max(0, 1 - v * v)) * 7.5 * k for v in (a, b))
        lean = 0.05 * k * 25
        sheet.poly([(x + a * 25 * k, y + da), (x + b * 25 * k, y + db), (x + b * 25 * k - lean, y + 5.5 * k + db),
                    (x + a * 25 * k - lean, y + 5.5 * k + da)], (34, 32, 42))
    sheet.ellipse(x, y, 25 * k, 7.5 * k, mix(dark, steel, 0.8))
    sheet.ellipse(x - 0.5 * k, y + 0.5 * k, 23.6 * k, 6.7 * k, mix(dark, steel, 0.6))
    for a in range(6):                                                     # bolts
        bx, by = x + 21.5 * k * math.cos(a * 1.047 + 0.5), y + 5.9 * k * math.sin(a * 1.047 + 0.5)
        sheet.ellipse(bx, by, 1.1 * k, 0.6 * k, mix(dark, steel, 0.25))
        sheet.ellipse(bx - 0.2 * k, by - 0.2 * k, 0.8 * k, 0.35 * k, steel)
    tin(sheet, x, 15 * k, y - 2.4 * k, y + 0.4 * k, 4.6 * k, (236, 242, 250), (70, 78, 100))
    sheet.ellipse(x, y - 2.4 * k, 15 * k, 4.6 * k, (206, 216, 232))
    sheet.ellipse(x, y - 2.1 * k, 12.6 * k, 3.7 * k, (52, 16, 24))
    knob(sheet, x, y - 2.0 * k, k, pressed, lit)
    if dim < 1:
        sheet.shade((round(255 * dim),) * 3, (round(235 * dim),) * 3)
    sheet.onto(image)
    if lit:
        glow(image, x, y - 6 * k, 26 * k, (120, 16, 20), lit * (0.6 + 0.6 * pressed), 17 * k)
    glass(image, x, y, k, cover, dim)


def plate(sheet, x, y, k):
    """DEPLOY, stamped in brass."""
    sheet.rect(x - 14 * k, y - 4 * k, x + 14 * k, y + 5 * k, (40, 40, 58), 1.2 * k)
    sheet.rect(x - 13.6 * k, y - 4 * k, x + 13.6 * k, y + 4.4 * k, (226, 186, 96), 1 * k)
    sheet.rect(x - 13 * k, y - 0.6 * k, x + 13 * k, y + 4 * k, (198, 152, 72), 0.8 * k)
    sheet.text(x, y - 2.7 * k, "DEPLOY", 6.4 * k, (60, 38, 30))


def knob(sheet, x, y, k, pressed, lit):
    """The red button: a side and a round, glossy top."""
    high = mix(5.2, 1.2, pressed) * k
    tin(sheet, x, 11 * k, y - high, y, 3.2 * k, (226, 40, 44), (84, 8, 22))
    ball(sheet, x, y - high, 11 * k, 5.6 * k, (255, 62, 58) if lit else (150, 30, 40), (120, 10, 26), 1.0)


def glass(image, x, y, k, cover, dim):
    """The cover: a glass bell with a hinge on the right."""
    hx, hy = x + 19 * k, y - 1 * k
    c, s = math.cos(cover * 1.9), math.sin(cover * 1.9)

    def p(px, py):
        """px, py in units from the middle of the plate."""
        dx, dy = px * k - 19 * k, py * k + 1 * k
        return hx + dx * c - dy * s, hy + dx * s + dy * c

    sheet = Layer((x - 40 * k, y - 60 * k, x + 72 * k, y + 14 * k), 2 if k >= 2 else 3)
    side = [p(-19 + 38 * i / 20, -1 - 20 * math.sqrt(max(0, 1 - (i / 10 - 1) ** 2)) ** 0.55) for i in range(21)]
    low = [p(19 * math.cos(a / 14 * math.pi),
             -1 + 5.6 * (1 - 0.7 * cover) * math.sin(a / 14 * math.pi)) for a in range(15)]
    sheet.poly(side + low, (190, 226, 255, 40))
    sheet.line(side, (220, 240, 255, 190), 0.5 * k)
    sheet.line(low, (226, 242, 255, 230), 1.1 * k)
    sheet.line([p(-15.5, -6), p(-15, -12.5), p(-12.6, -16.4)], (255, 255, 255, 220), 1.5 * k)
    sheet.line([p(-11, -17.6), p(-9, -18.6)], (255, 255, 255, 190), 1.3 * k)
    sheet.line([p(14.5, -4), p(15, -10)], (255, 255, 255, 90), 1.0 * k)
    sheet.ellipse(*p(-19.6, -1.2), 1.8 * k, 1.8 * k, (226, 234, 246))        # the grip
    sheet.ellipse(hx, hy, 2.2 * k, 2.2 * k, (150, 162, 188))
    sheet.ellipse(hx - 0.5 * k, hy - 0.5 * k, 1.2 * k, 1.2 * k, (226, 234, 246))
    sheet.onto(image, alpha=0.15 + 0.85 * dim)


@still
def near_things():
    """Out of focus in front: an open rack door with its lamps, and loose cables."""
    sheet = Layer(scale=1)
    sheet.poly([(-20, -10), (30, -10), (22, 250), (-20, 250)], (9, 12, 24))
    sheet.poly([(30, -10), (34, -10), (26, 250), (22, 250)], (74, 104, 150))
    for x, sag, wide, colour in ((300, 96, 9, (12, 20, 42)), (286, 70, 6, (24, 60, 96)), (314, 150, 8, (70, 54, 34))):
        sheet.line([(x + 40 * u * u - 26 * math.sin(u * 3),
                     sag * 1.2 * math.sin(u * 1.9) - 8) for u in (i / 14 for i in range(15))],
                   colour, wide)
    out = sheet.flat(blur=3.4)
    lamps = Layer(scale=2)
    for y, colour in ((38, GREEN), (52, GREEN), (66, AMBER), (128, BLUE), (142, GREEN), (190, GREEN)):
        lamps.ellipse(9, y, 5.4, 5.4, (*mix(colour, (20, 40, 60), 0.25), 150))
        lamps.ring(9, y, 5.2, 5.2, (*colour, 190), 0.9)
    out.alpha_composite(lamps.flat(blur=0.7))
    return out


# -- before the button ---------------------------------------------------------------------------

def stand(image, clawd, light=1.0):
    """Puts Clawd on the polished floor under the cold lamps."""
    def dim(colour):
        return mix((14, 16, 30), colour, light)

    solid(clawd, dim((255, 250, 248)), dim((198, 164, 172)), dim((255, 206, 160)), dim((122, 50, 58)))
    on_floor(image, clawd, GROUND, 40)


def on_floor(image, clawd, ground, half):
    """Clawd with his shadow and his reflection in the polished floor."""
    flat = clawd.layer.flat()
    feet = round(ground - clawd.layer.y)
    under = flat.crop((0, 0, flat.width, feet)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(1.6))
    fade = gradient([(0, (110,) * 3), (0.35, (44,) * 3), (0.5, (0,) * 3)], *under.size).getchannel(0)
    under.putalpha(Image.composite(under.getchannel("A"), Image.new("L", under.size), fade))
    put(image, under, clawd.layer.x, ground)
    shadow(image, clawd.x, ground + 1, half, 5, 0.6)
    put(image, flat, clawd.layer.x, clawd.layer.y)


def shaken(image, jolt):
    """The camera jumps by `jolt` pixels; a little nearer, so that no edge shows."""
    if abs(jolt) < 0.4:
        return image
    return image.transform((W, H), Image.AFFINE, (0.96, 0, W * 0.02, 0, 0.96, H * 0.02 + jolt), Image.BILINEAR)


def wide_before(t):
    """He is alone. Quite alone? Then to work."""
    image = blink_lamps(cold_hall().copy(), t)
    hang_sign(image, "FRI 16:59")
    left, right = ease(span(t, 0.25, 0.45)), ease(span(t, 1.15, 1.4))
    down = ease(span(t, 2.1, 2.35))
    look = mix(mix(-1.1 * left, 1.1, right), 1.0, down)
    lean = mix(mix(-0.06 * ease(span(t, 0.4, 0.8)), 0.06, ease(span(t, 1.3, 1.7))), 0.03, down)
    step = span(t, 2.2, 3.0)
    legs = [max(0, math.sin(step * 9.4 + i * 1.57)) * 0.9 * (0 < step < 1) for i in range(4)]
    clawd = Clawd(HERO + 14 * ease(step), GROUND, 6.6, look=(look, 0.5 * down), tilt=lean, legs=legs,
                  blink=math.sin(span(t, 1.05, 1.25) * math.pi), squash=0.02 * math.sin(t * 3),
                  arms=((0, 0.2 * math.sin(t * 2)), (0, 0.4 * down)))
    stand(image, clawd)
    pedestal(image, STAND, GROUND - 42, 1.0, lit=0.8)
    mist(image, t, (150, 190, 226), 0.28)
    put(image, near_things(), 0, 0)
    if t > 1.5:
        bubble(image, 104, 104, "one tiny fix...", 16, (HERO + 4, GROUND - 70), t - 1.5)
    return image


# -- close to the button ---------------------------------------------------------------------------

@still
def far_away():
    """The hall behind the close-up, out of focus: the lamps become discs."""
    image = cold_hall().crop((62, 40, 258, 187)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5))
    image = Light((190, 196, 214), 0.5).on(image)
    rng = random.Random(6)
    for _ in range(5):                                       # discs on top of each other add up
        sheet = Layer(scale=2)
        for _ in range(22):
            side = rng.choice((-1, 1))
            deep = rng.random() ** 0.7
            x, y = W / 2 + side * (34 + deep * 150), 120 + rng.uniform(-1, 1) * (34 + deep * 110)
            r = 3 + deep * 6
            colour = rng.choice((GREEN, GREEN, BLUE, AMBER))
            sheet.ellipse(x, y, r, r, mix((0, 0, 0), colour, 0.16 + 0.14 * rng.random()))
            sheet.ring(x, y, r, r, mix((0, 0, 0), colour, 0.42), 0.8)
        image = shine(image, sheet.onto(Image.new("RGB", (W, H))).filter(ImageFilter.GaussianBlur(0.8)))
    return image


def reach(t):
    """((out, up) of his right arm, how far the cover is open, how far the button is down)"""
    grip = ease(span(t, CLOSE - 0.2, OPEN - 0.1))
    lift = ease(span(t, OPEN, OPEN + 0.45))
    cover = 0.42 * lift + 0.58 * spring(max(0, t - OPEN - 0.32) * 1.5, 0.9, 4.2) * (t > OPEN + 0.32)
    up = mix(mix(0.6, -2.0, grip), 1.2, lift)
    up = mix(up, -0.4, ease(span(t, OPEN + 0.6, OPEN + 1.1)))
    out = mix(mix(0, 0.1, grip), 0.9, lift)
    out = mix(out, 0.2, ease(span(t, OPEN + 0.5, OPEN + 0.9)))
    raise_it = ease(span(t, SLAM - 0.85, SLAM - 0.2))
    out, up = mix(out, 1.6, raise_it), mix(up, 3.6, raise_it) + 0.25 * math.sin(t * 34) * span(t, SLAM - 0.4,
                                                            SLAM - 0.2)
    slam = ease_in(span(t, SLAM - 0.12, SLAM + 0.02))
    up = mix(up, -1.9, slam)
    back = ease(span(t, SLAM + 0.55, SLAM + 0.85))
    return (out, mix(up, -0.6, back)), min(cover, 1.12), slam - 0.25 * back


def close_up(t):
    image = far_away()
    hand, cover, pressed = reach(t)
    after = t - SLAM
    hit = math.exp(-after * 7) * math.cos(after * 34) if after > 0 else 0.0
    bend = ease(span(t, CLOSE - 0.3, OPEN - 0.1)) * (1 - ease(span(t, OPEN + 0.05, OPEN + 0.5)))
    tall = ease(span(t, SLAM - 0.8, SLAM - 0.2)) * (1 - span(t, SLAM - 0.1, SLAM))
    up_look = ease(span(t, OPEN + 0.7, OPEN + 0.85)) * (1 - ease(span(t, SLAM - 0.75, SLAM - 0.6)))
    eyes = "open"
    if after > -0.06:
        eyes = "closed" if after < 0.2 else "happy"
    clawd = Clawd(112 + 5 * bend - 4 * tall, 200 + 10 * bend + hit * 3, 15.5, eyes=eyes,
                  look=(mix(1.0, 0.0, up_look), mix(0.9, 0.0, up_look) - 0.6 * tall),
                  blink=math.sin(span(t, OPEN + 0.95, OPEN + 1.12) * math.pi),
                  squash=0.05 * bend - 0.05 * tall + 0.10 * hit, tilt=0.05 * bend - 0.05 * tall + 0.03 * max(0, hit),
                  arms=((0, 0.3 + 1.2 * tall), hand), scale=2)
    solid(clawd, (255, 250, 248), (200, 164, 172), (255, 206, 164), (122, 50, 58), strength=0.45)
    clawd.layer.rim(-2.4, -2.0, (255, 70, 60), 0.35 + 0.65 * pressed, 2.5)
    flat = clawd.layer.flat()
    put(image, flat, clawd.layer.x, clawd.layer.y)
    top = 180
    pedestal(image, 256, top, 2.4, cover=cover, pressed=pressed, lit=1.0)
    edge = round(clawd.at(12, 4)[0] - clawd.layer.x)            # his arm is in front of the button
    put(image, flat.crop((edge, 0, flat.width, flat.height)), clawd.layer.x + edge, clawd.layer.y)
    glow(image, 236, 176, 150, (110, 14, 16), 0.45 + 0.75 * pressed * (0.75 + 0.25 * math.cos(max(0, after) * 9)))
    if 0 < after < 0.4:
        ring = Layer(scale=1)
        u = after / 0.4
        ring.ring(256, top - 8, 40 + 130 * ease_out(u), 16 + 52 * ease_out(u), (255, 190, 170, round(170 * (1 - u))), 3)
        ring.onto(image, blur=1.2)
    return shaken(image, 4.5 * hit)


# -- lights out ----------------------------------------------------------------------------------------

LIT_ROWS = (ROWS, 6, 5, 4, 3, 2, 1, 0)                # how many rows are left after every bang


def lights_out(t):
    gone = sum(t >= moment for moment in OUT)
    rows = LIT_ROWS[gone]
    if not rows:
        return darkness(t)
    image = blink_lamps(cold_hall(rows), t)
    if gone:
        box = beyond(rows)
        image.paste(cold_hall(rows).crop(box), box)
    if rows > 2:
        hang_sign(image, "FRI 16:59" if t < WIDE + 0.3 else "FRI 17:00")
    else:
        put(image, *sign("FRI 17:00", False))
    jolt = math.exp(-9 * (t - OUT[gone - 1])) if gone else 0
    look = ((0.7 if gone % 2 else -0.7), -0.8) if gone else (0, 0)
    clawd = Clawd(HERO + 14, GROUND, 6.6, eyes="happy" if t < OUT[0] + 0.12 else "wide" if gone < 3 else "open",
                  look=look, squash=0.09 * jolt, arms=((0, 0.8 * (gone > 1)), (0, 0.8 * (gone > 1))))
    light = (1, 1, 1, 0.9, 0.75, 0.5, 0.25)[gone]
    stand(image, clawd, light)
    pedestal(image, STAND, GROUND - 42, 1.0, cover=1.0, pressed=0.8, lit=0.8 * (rows > 1), dim=light)
    mist(image, t, mix((40, 52, 80), (150, 190, 226), light), 0.28 * light)
    put(image, near_things(), 0, 0)
    return image


def eyes_only(image, clawd, look, blink):
    sheet = Layer((clawd.x - 7 * clawd.u, 0, clawd.x + 7 * clawd.u, H), 3)
    for column in (2.5, 9.5):
        high = 1.5 * (1 - blink) + 0.12
        sheet.poly([clawd.at(column + a, 3 + b) for a, b in ((-1, -high), (1, -high), (1, high), (-1, high))],
                   (246, 240, 232))
        if blink < 0.7:
            mid = column + look * 0.45
            sheet.poly([clawd.at(mid + a, 3 + b) for a, b in ((-0.5, -0.9), (0.5, -0.9), (0.5, 0.9), (-0.5,
                                                            0.9))], (16, 14, 22))
    sheet.onto(image)


def darkness(t):
    """Black. Two eyes. Then the eyes again, nearer."""
    image = Image.new("RGB", (W, H), (3, 4, 8))
    near = t > 9.35
    blink = max(math.sin(span(t, 8.95, 9.1) * math.pi), span(t, 9.27, 9.34) * (not near),
                1 - span(t, 9.42, 9.5) if near else 0)
    look = mix(0, -1, ease(span(t, 9.6, 9.68))) + 2 * ease(span(t, 9.82, 9.9))
    clawd = seated(9.99) if near else Clawd(HERO + 14, GROUND, 6.6)
    eyes_only(image, clawd, look if near else 0, blink)
    return image


# -- this is fine ----------------------------------------------------------------------------------------

BEACON = (252, 26)
FALL = 11.9                                          # the sign comes down behind him


@still
def broken_hall():
    """Nearer, and only what the emergency light can show."""
    return bare_hall().crop((70, 30, 570, 405)).resize((W, H), Image.LANCZOS)


def seated(t, sip=0.0, hop=0.0, glance=0.0):
    return Clawd(134, 210, 9.0, crouch=0.75, tilt=0.07 * sip, squash=0.04 + 0.012 * math.sin(t * 2.4), lift=hop,
                 eyes="closed" if sip > 0.3 else "open", look=(-1.1 * glance, -0.4 * glance),
                 blink=math.sin(span(t, 13.0, 13.2) * math.pi), arms=((0, 0), (0.1, 0.2 + 1.6 * sip)))


def this_is_fine(t):
    image = broken_hall()
    sip = ease(span(t, 10.7, 11.05)) * (1 - ease(span(t, 11.55, 11.85))) + ease(span(t, 13.8, 14.15))
    crash = max(0.0, t - FALL - 0.4)
    jolt = math.exp(-crash * 8) * math.cos(crash * 40) * (crash > 0)
    clawd = seated(t, sip, abs(jolt) * 5, ease(span(t, 12.5, 12.62)) - ease(span(t, 13.0, 13.12)))
    turn = (t - ALARM) * 4.4 + 2.6
    across, toward = math.cos(turn), math.sin(turn)
    on = ease(span(t, ALARM, ALARM + 0.25))
    light = Light(mix((3, 4, 8), (46, 62, 116), on), 0.4)
    for way in (1, -1):                                                  # the lamp throws two beams
        light.lamp(BEACON[0] + way * across * 220, 90 + 30 * abs(across), 190, (255, 62, 44),
                   on * (0.75 + 0.6 * way * toward), 170)
    light.lamp(60, 86, 90, (70, 110, 190), spark_power(t))
    light.lamp(286, 118, 90, (220, 110, 40), on * (0.8 + 0.2 * noise(t * 6)))
    image = light.on(image)
    burning(image, t, on)
    falling_sign(image, t, on)
    beams(image, across, toward, on)
    smoke(image, t, across)
    solid(clawd, mix((10, 10, 20), (255, 244, 238), on), mix((6, 6, 14), (176, 140, 172), on), (255, 206, 180),
          (104, 34, 60))
    red = clamp(across) * 0.9 + clamp(toward) * 0.4
    clawd.layer.rim(-2.2, 1.4, (255, 74, 60), clamp(0.15 + red) * on, 1.4)
    on_floor(image, clawd, 209, 66)
    pedestal(image, 262, 172, 1.35, cover=1.0, pressed=0.8, lit=0.6 + 0.4 * math.sin(t * 9), night=True, dim=on)
    tea(image, clawd, sip, t, on)
    loose_cable(image, t)
    sparks(image, t)
    mist(image, t, mix((60, 70, 110), (190, 60, 60), clamp(0.5 + 0.5 * across)), 0.34 * on)
    if t > 13.2:
        bubble(image, 150, 84, "this is fine.", 18, (146, 122), t - 13.2)
    return shaken(image, 4 * jolt)


def spark_power(t):
    """The broken rack crackles now and then."""
    beat = t % 1.7
    return clamp(1.3 - beat * 3) * (0.55 + 0.45 * math.sin(t * 71)) if beat < 0.45 else 0.0


def beams(image, across, toward, on):
    x, y = BEACON
    sheet = Layer(scale=1)
    for way in (1, -1):
        reach_x, wide = way * across * 330, 26 + 40 * abs(toward)
        level = on * abs(across) ** 0.6 * (0.6 + 0.4 * way * toward)
        sheet.poly([(x, y - 2), (x + reach_x, y + 66 - wide), (x + reach_x, y + 66 + wide), (x, y + 4)],
                   (255, 70, 50, round(150 * level)))
    sheet.onto(image, blur=5)
    lamp = Layer((x - 16, 0, x + 16, y + 14), 3)
    lamp.rect(x - 11, 0, x + 11, 9, (70, 76, 96), 2)
    lamp.rect(x - 9, 2, x + 9, 4, (130, 140, 166), 1)
    lamp.ellipse(x, y - 6, 9, 14, (190, 22, 26))
    lamp.rect(x - 9, 4, x + 9, y - 6, (190, 22, 26))
    lamp.ellipse(x + across * 4, y - 6, 4 + 2 * abs(toward), 7, (255, 190, 160))
    lamp.line([(x - 6, y - 15), (x - 6, y - 4)], (255, 160, 150), 1.4)
    lamp.onto(image)
    glow(image, x, y - 4, 54 + 60 * clamp(toward) ** 4, (230, 40, 30), on * (0.55 + 0.6 * clamp(toward) ** 3))


@functools.lru_cache(maxsize=1)
def fire_parts():
    """(noise that joins up from top to bottom, how hot every place may get)"""
    noise_sheet = clouds(360, 84, 12, 30, 3, wrap=True).transpose(Image.ROTATE_90)

    def heat(x, y):
        """Hottest along the shelf that burns; that runs to the right and down like the rack."""
        base = 92 + (x - 42) * 0.18
        side = 1 - abs((x - 44) / 40) ** 2.2
        low = clamp(1 - (y - base + 6) / 12)
        return round(255 * clamp(side) * low * clamp(1 - (base - y) / 88))
    return noise_sheet, paint(84, 120, heat, "L")


def burning(image, t, on):
    """A rack on the right that has given up."""
    noise_sheet, heat = fire_parts()
    x, y = 242, 50
    grow = on * ease(span(t, ALARM, ALARM + 1.0))
    top = round(-t * 105 % 360)
    flow = Image.new("L", heat.size)
    for part in (-top, 360 - top):
        flow.paste(noise_sheet, (0, part))
    hot = ImageChops.add(heat.point([round(i * grow) for i in range(256)]), flow, 1, -186)
    fire = Image.merge("RGB", [levels(hot, 6, 92), levels(hot, 46, 190, 225), levels(hot, 130, 255, 190)])
    box = (x, y, min(W, x + 84), y + 120)
    image.paste(ImageChops.add(image.crop(box), fire.crop((0, 0, box[2] - x, 120))), box)
    glow(image, 288, 126, 84, (130, 54, 14), grow * (0.9 + 0.2 * noise(t * 7, 3)))


def smoke(image, t, across):
    """It rolls along the ceiling and catches the red light."""
    sheet = drifting(mist_sheet(8), t * 22, W).transpose(Image.FLIP_TOP_BOTTOM)
    fade = gradient([(0, (255,) * 3), (0.35, (190,) * 3), (1, (0,) * 3)], W, sheet.height).getchannel(0)
    thick = 0.75 * span(t, ALARM, ALARM + 2)
    mask = Image.composite(sheet, Image.new("L", sheet.size), fade).point([round(i * thick) for i in range(256)])
    image.paste(mix((66, 62, 84), (140, 60, 66), clamp(0.5 - 0.5 * across)), (0, 0), mask)


def falling_sign(image, t, on):
    """It hangs from one rod, and then from none."""
    flat, _, _ = sign("FRI 17:00", int(t * 11) % 9 != 0)
    age = t - ALARM
    angle = math.radians(11 + 5 * math.cos(age * 3.1) * math.exp(-age * 0.35))
    x = 72 + 48 * math.cos(angle) - 26 * math.sin(angle)
    y = 2 + 48 * math.sin(angle) + 26 * math.cos(angle)
    down = span(t, FALL, FALL + 0.4) ** 2
    after = max(0, t - FALL - 0.4)
    back = 7 * abs(math.sin(after * 11)) * math.exp(-after * 6)
    angle, x, y = mix(angle, math.radians(-66), down), mix(x, 84, down), mix(y, 156, down) - back
    turned = flat.rotate(-math.degrees(angle), Image.BICUBIC, expand=True)
    put(image, turned, x - turned.width / 2, y - turned.height / 2)
    glow(image, x, y, 66, (80, 44, 12), on * 0.8, 44)


def tea(image, clawd, sip, t, on):
    hx, hy = clawd.hand(1)
    x, y = hx + 3 - 13 * sip, hy + 2 - 4 * sip
    cup = mug(x, y, 13, -0.55 * sip, side=1)
    cup.shade(mix((20, 20, 30), (255, 240, 236), on), mix((10, 10, 20), (190, 160, 184), on))
    cup.onto(image)
    steam = Layer((x - 24, y - 62, x + 24, y - 4), 1)
    for i in range(9):
        u = (t * 0.42 + i / 9) % 1
        steam.ellipse(x - 2 + noise(t * 1.2 + u * 2, i % 2) * 6 * (0.4 + u), y - 14 - u * 40, 2.4 + u * 4, 3 + u * 5,
                      (255, 236, 230, round(110 * on * math.sin(math.pi * u) * (1 - 0.7 * sip))))
    steam.onto(image, blur=1.6)


def loose_cable(image, t):
    """It came down with the ceiling and still swings."""
    age = t - ALARM
    swing = 0.5 * math.cos(age * 2.7) * math.exp(-age * 0.22)
    sheet = Layer((0, -10, 110, 110), 2)
    path = [(48 + math.sin(swing * u * 1.1) * u * 92,
             -6 + math.cos(swing * u) * u * 88) for u in (i / 12 for i in range(13))]
    sheet.line(path, (10, 12, 24), 5)
    sheet.line([(a - 0.8, b) for a, b in path], (96, 76, 110), 1.6)
    x, y = path[-1]
    for dx in (-3, 0, 3):
        sheet.line([(x, y), (x + dx, y + 6)], (236, 160, 90), 1)
    sheet.onto(image)


def cable_end(t):
    age = t - ALARM
    swing = 0.5 * math.cos(age * 2.7) * math.exp(-age * 0.22)
    return 48 + math.sin(swing * 1.1) * 92, 88


def sparks(image, t):
    """Every crackle throws hot bits that fall, bounce and go out."""
    sheet = Layer(scale=2)
    for burst in range(int(ALARM / 1.7), int(t / 1.7) + 1):
        start = burst * 1.7
        x0, y0 = cable_end(max(start, ALARM))
        rng = random.Random(burst)
        for _ in range(26):
            age = t - start - rng.uniform(0, 0.3)
            life = rng.uniform(0.5, 1.2)
            vx, vy = rng.uniform(-70, 110), rng.uniform(-120, 20)
            if not 0 < age < life or start < ALARM - 1:
                continue
            spots = [(x0 + vx * a, bounce(y0 + vy * a + 190 * a * a)) for a in (age, max(0, age - 0.045))]
            heat = 1 - age / life
            sheet.line(spots, mix((255, 90, 40), (255, 246, 214), heat) + (round(255 * clamp(heat * 2)),), 1.5)
    sheet.onto(image)
    power = spark_power(t)
    if power > 0:
        x, y = cable_end(t)
        glow(image, x, y + 6, 60, (90, 130, 200), power)
        glow(image, x, y + 6, 12, (255, 255, 255), power)


def bounce(y, ground=222):
    return y if y < ground else ground - (y - ground) * 0.35


@functools.lru_cache(maxsize=1)
def prepare():
    """Paints everything that is kept, so that no cut has to wait for it."""
    for rows in LIT_ROWS[:-1]:
        blink_lamps(cold_hall(rows), 0)
    near_things(), far_away(), broken_hall(), fire_parts()


def draw(t, length):
    prepare()
    if t < CLOSE:
        return wide_before(t)
    if t < WIDE:
        return close_up(t)
    if t < ALARM:
        return lights_out(t)
    return this_is_fine(t)
