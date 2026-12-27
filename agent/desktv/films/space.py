"""Coffee break in orbit: the sun comes up, the mug floats off, and a helmet has no opening."""
import functools
import math
import random

from PIL import Image, ImageChops

from ..clawd import Clawd
from ..stage import (H, W, Layer, bubble, clamp, ease, ease_in, ease_out, glow, gradient, mix, put, span,
                     spring, still)
from ._kit_d import ball, clouds, lay, levels, mug, paint, shine, soft, solid, tin

LENGTH = 15.0
NEAR = 3.4                                                     # cut from the wide shot
DONE, MISS, JUMP, CATCH = 5.0, 5.7, 6.7, 7.9                    # bolt tight, no mug!, push off, got it
DAWN = 7.7                                                     # the sun comes over the edge
CLONK, AGAIN, OH, SPLAT = 10.0, 10.9, 11.6, 13.3

WIDE_EARTH, NEAR_EARTH = (120, 640, 500), (276, 566, 436)      # middle and radius on the screen
SUN = (262, 128)


# -- the Earth --------------------------------------------------------------------------

STEPS = 24                                                     # how many steps the dawn has
GRAIN = 300                                                    # texture pixels per radian
SHEET = (420, 460)


@functools.lru_cache(maxsize=1)
def ground():
    """(the surface with its clouds in daylight, the lights of its cities)"""
    size = SHEET
    lands = clouds(*size, 31, 150, 6)
    fine = clouds(*size, 7, 26, 4)
    land = levels(ImageChops.add(lands, fine, 2), 128, 138)
    sea = Image.composite(Image.new("RGB", size, (26, 84, 150)), Image.new("RGB", size, (10, 40, 98)),
                          levels(fine, 90, 190))
    dry = levels(clouds(*size, 13, 70, 4), 100, 160)
    soil = Image.composite(Image.new("RGB", size, (176, 146, 96)), Image.new("RGB", size, (58, 104, 66)), dry)
    soil = ImageChops.multiply(soil, Image.merge("RGB", [levels(fine, -120, 170)] * 3))
    coast = ImageChops.subtract(soft(land, 3), land)
    out = shine(Image.composite(soil, sea, land), Image.merge("RGB", [coast.point([i * c // 255 for i in range(256)])
                                                                for c in (30, 100, 90)]))
    white = weather(size)
    shade = ImageChops.offset(soft(white, 1.5), 3, 5).point([255 - i * 120 // 255 for i in range(256)])
    out = ImageChops.multiply(out, Image.merge("RGB", [shade] * 3))
    out.paste((246, 248, 255), (0, 0), white)
    return out, cities(size, land, white)


def weather(size):
    """Clouds: torn banks, long streets and fine ripples."""
    big, torn, thin = clouds(*size, 41, 120, 5), clouds(*size, 42, 34, 5), clouds(*size, 43, 12, 3)
    ridges = torn.point([255 - min(255, abs(i - 128) * 5) for i in range(256)])
    mass = ImageChops.add(levels(big, 118, 176), levels(ImageChops.multiply(ridges, big), 70, 150), 1.7)
    return ImageChops.multiply(levels(mass, 40, 230), levels(thin, 20, 150))


def cities(size, land, white):
    rng = random.Random(5)
    sheet = Layer((0, 0, *size), 2)
    towns = []
    for _ in range(900):
        x, y = rng.randrange(size[0]), rng.randrange(size[1])
        if land.getpixel((x, y)) > 200:
            towns.append((x, y))
    for x, y in towns[:150]:
        many = int(3 + 26 * rng.random() ** 3)
        for _ in range(many):
            dx, dy = rng.gauss(0, 1 + many * 0.16), rng.gauss(0, 1 + many * 0.16)
            sheet.ellipse(x + dx, y + dy, 0.7, 0.7, rng.choice(((255, 196, 104), (255, 220, 160), (255, 168, 76))))
        if many > 8:                                                 # roads to a neighbour
            nx, ny = min((p for p in towns if p != (x, y)), key=lambda p: abs(math.hypot(p[0] - x, p[1] - y) - 28))
            for i in range(14):
                sheet.ellipse(mix(x, nx, i / 14) + rng.uniform(-1, 1), mix(y, ny, i / 14) + rng.uniform(-1, 1),
                              0.45, 0.45,
                              (214, 150, 80))
    lights = sheet.onto(Image.new("RGB", size))
    lights = shine(lights, soft(lights, 1.6))
    return ImageChops.multiply(lights, Image.merge("RGB", [ImageChops.invert(white)] * 3))


@functools.lru_cache(maxsize=2)
def bend(earth):
    """(box, [(piece of the screen, corners in the texture before it scrolls)]): a grid over the ball."""
    cx, cy, r = earth
    top = int(cy - r) - 2
    step = 16

    def source(x, y):
        dx, dy = (x - cx) / r, (y - cy) / r
        far = math.hypot(dx, dy)
        if far > 0.9995:
            dx, dy = dx / far * 0.9995, dy / far * 0.9995
        dz = math.sqrt(1 - dx * dx - dy * dy)
        return (dx * 0.8 + 0.5) * SHEET[0], math.atan2(dz, -dy) * GRAIN + 70

    grid = []
    for y in range(0, H - top, step):
        for x in range(0, W, step):
            box = (x, y, min(W, x + step), min(H - top, y + step))
            corners = [source(a, b + top) for a, b in ((box[0], box[1]), (box[0], box[3]), (box[2], box[3]),
                                                       (box[2], box[1]))]
            grid.append((box, corners))
    return top, grid


@functools.lru_cache(maxsize=2)
def edge(earth):
    """Mask of the ball."""
    cx, cy, r = earth
    top = bend(earth)[0]
    sheet = Layer((0, top, W, H), 4)
    sheet.ellipse(cx, cy, r, r, (255, 255, 255))
    return sheet.flat().getchannel("A")


def dawning(paint_it):
    """For things that look different at night (0) and by day (1): the steps in between are blended and kept."""
    ends = functools.lru_cache(maxsize=4)(paint_it)

    @functools.lru_cache(maxsize=4 * STEPS)
    def between(earth, level):
        return Image.blend(ends(earth, 0), ends(earth, 1), level / STEPS)
    return between


@dawning
def sunlight(earth, dawn):
    """What falls on the Earth: a little moonlight, and by day a glow that starts at the sun."""
    cx, cy, r = earth
    top = bend(earth)[0]

    def at(x, y):
        deep = r - math.hypot(x * 2 - cx, y * 2 + top - cy)
        side = math.exp(-((x * 2 - SUN[0]) / 170) ** 2)
        near = math.exp(-max(0, deep) / 34) * side
        wide = math.exp(-max(0, deep) / 90) * (0.4 + 0.6 * side)
        c = (44 + 10 * wide, 60 + 20 * wide, 112 + 40 * wide)
        if dawn:
            c = (58 + 90 * near + 84 * wide, 76 + 40 * near + 92 * wide, 126 + 100 * wide)
        return tuple(min(255, round(v)) for v in c)
    return paint(W // 2, (H - top + 1) // 2, at).resize((W, H - top), Image.BICUBIC)


@dawning
def air(earth, dawn):
    """The thin blue shell of the atmosphere, brightest where the sun is."""
    cx, cy, r = earth

    def at(x, y):
        high = math.hypot(x - cx, y - cy) - r
        side = math.exp(-((x - SUN[0]) / 120) ** 2)
        power = (0.34 + 0.7 * side) if not dawn else (0.56 + 0.42 * side)
        if high > 0:
            thin, wide = math.exp(-high / 3.2), math.exp(-high / 15)
            c = (70 * thin + 14 * wide, 160 * thin + 46 * wide, 255 * thin + 120 * wide)
        else:
            haze, wide = math.exp(high / 5), math.exp(high / 26)
            c = (90 * haze + 16 * wide, 170 * haze + 44 * wide, 240 * haze + 92 * wide)
        warm = side ** 2.2 * math.exp(-abs(high) / 9) * (0.5 if not dawn else 0.8)
        return tuple(min(255, round(v * power + w * warm)) for v, w in zip(c, (230, 110, 30)))
    return paint(W, H, at)


def put_earth(image, earth, t, level):
    top, grid = bend(earth)
    slide = -t * 3.2
    mesh = [(box, [v + (slide if i % 2 else 0) for c in corners for i, v in enumerate(c)]) for box, corners in grid]
    day, lights = ground()
    size = (W, H - top)
    land = ImageChops.multiply(day.transform(size, Image.MESH, mesh, Image.BILINEAR), sunlight(earth, level))
    towns = lights.transform(size, Image.MESH, mesh, Image.BILINEAR)
    image.paste(shine(land, towns, 1 - 0.55 * level / STEPS), (0, top), edge(earth))
    return shine(image, air(earth, level))


# -- the sky -------------------------------------------------------------------------------

@still
def sky():
    image = gradient([(0, (5, 7, 18)), (1, (9, 14, 36))])
    dust = levels(clouds(W, H, 77, 90, 5), 120, 220, 60)
    band = gradient([(0, (0,) * 3), (0.3, (20,) * 3), (0.45, (255,) * 3), (0.7, (0,) * 3), (1, (0,) * 3)], W * 2, H * 2)
    band = band.getchannel(0).rotate(24, Image.BICUBIC).crop((W // 2, H // 2, W // 2 + W, H // 2 + H))
    image = shine(image, Image.merge("RGB", [ImageChops.multiply(dust, band).point([round(i * c) for i in range(256)])
                                          for c in (0.8, 0.7, 1.3)]))
    rng = random.Random(19)
    stars = Layer(scale=3)
    for _ in range(330):
        x, y = rng.uniform(0, W), rng.uniform(0, 190)
        c = int(70 + 185 * rng.random() ** 2.4)
        r = 0.32 + 0.5 * rng.random() ** 5
        stars.ellipse(x, y, r, r, rng.choice(((c, c, c), (c, int(c * 0.9), int(c * 0.78)),
                                              (int(c * 0.8), int(c * 0.9), c))))
    stars.onto(image)
    for _ in range(7):
        x, y = rng.uniform(0, W), rng.uniform(0, 120)
        glow(image, x, y, 5, (90, 110, 170), 0.8)
        glow(image, x, y, 1.8, (255, 255, 255), 1)
    return image


@functools.lru_cache(maxsize=STEPS)
def sunburst(level):
    """The light of the sun in the lens, `level` steps after it came over the edge."""
    up = level / STEPS
    image = Image.new("RGB", (W, H))
    x, y = SUN[0], SUN[1] + 6 - 13 * up
    glow(image, x, y, 170, (104, 58, 26), up)
    glow(image, x, y, 64, (190, 116, 50), up)
    glow(image, x, y, 20, (255, 240, 200), min(1.0, up * 1.6))
    glow(image, x, y, 190, (90, 120, 190), up * 0.7, 3, 1.4)
    glow(image, x, y, 110, (190, 170, 150), up * 0.7, 2, 1.2)
    glow(image, x, y, 2, (150, 130, 110), up * 0.8, 60, 1.2)
    return shine(image, ghosts(), up)


@functools.lru_cache(maxsize=1)
def ghosts():
    """Reflections of the sun in the lens, on a line through the middle of the picture."""
    sheet = Layer(scale=2)
    for far, r, colour in ((0.45, 9, (60, 90, 60)), (0.8, 5, (110, 80, 40)), (1.3, 20, (22, 40, 62)),
                           (1.62, 12, (62, 34, 52)),
                           (2.05, 30, (20, 34, 28))):
        x, y = mix(SUN[0], W / 2, far), mix(SUN[1] - 7, H / 2 + 14, far)
        sheet.ellipse(x, y, r, r, colour)
        sheet.ring(x, y, r, r, tuple(min(255, round(v * 1.7)) for v in colour), 0.8)
    return sheet.onto(Image.new("RGB", (W, H)), blur=1.2)


# -- the station -------------------------------------------------------------------------------

WHITE, DARK, GOLD = (226, 230, 240), (52, 58, 86), (216, 164, 84)


def turned(x, y, angle, size=1.0):
    """A function from the drawing of a thing to the screen."""
    c, s = math.cos(angle) * size, math.sin(angle) * size
    return lambda px, py: (x + px * c - py * s, y + px * s + py * c)


def tube(sheet, p, x0, x1, y, half, colour=WHITE, dark=DARK):
    """A lying cylinder, lit from above."""
    for i in range(10):
        a, b = -1 + i / 5, -1 + (i + 1) / 5
        light = clamp(1.02 - abs((a + b) / 2 + 0.38) * 0.82)
        sheet.poly([p(x0, y + a * half), p(x1, y + a * half), p(x1, y + b * half + 0.2), p(x0, y + b * half + 0.2)],
                   mix(dark, colour, light))


def solar_wing(sheet, p, x0, y0, x1, y1, cols, rows, light=1.0):
    """Blue cells in a golden frame, brighter towards one corner."""
    sheet.poly([p(x0 - 0.8, y0 - 0.8), p(x1 + 0.8, y0 - 0.8), p(x1 + 0.8, y1 + 0.8), p(x0 - 0.8, y1 + 0.8)],
               mix((40, 30, 30), GOLD, 0.8 * light))
    w, h = (x1 - x0) / cols, (y1 - y0) / rows
    for i in range(cols):
        for j in range(rows):
            tone = clamp(0.25 + 0.5 * (i / cols) * (1 - j / rows) + 0.06 * ((i * 7 + j * 3) % 4)) * light
            x, y = x0 + i * w, y0 + j * h
            sheet.poly([p(x + w * 0.08, y + h * 0.08), p(x + w * 0.92, y + h * 0.08),
                        p(x + w * 0.92, y + h * 0.92), p(x + w * 0.08, y + h * 0.92)],
                       mix((16, 22, 62), (84, 120, 214), tone))


@still
def far_station():
    """The whole station for the wide shot: truss, wings, modules, radiators."""
    sheet = Layer((0, 0, W, 170), 4)
    p = turned(124, 70, -0.16)
    for x in (-92, 62):                                                  # four pairs of wings
        for side in (-1, 1):
            y0, y1 = (-50, -7) if side < 0 else (7, 50)
            solar_wing(sheet, p, x, y0, x + 13, y1, 3, 12, 1.0 if side < 0 else 0.72)
            solar_wing(sheet, p, x + 16, y0, x + 29, y1, 3, 12, 0.9 if side < 0 else 0.62)
        sheet.line([p(x + 14.5, -50), p(x + 14.5, 50)], (190, 196, 214), 1)
    for i in range(24):                                                  # the truss that carries it all
        a, b = -84 + i * 7, -77 + i * 7
        sheet.line([p(a, -2.6), p(b, 2.6)], (150, 156, 180), 0.6)
        sheet.line([p(a, 2.6), p(b, -2.6)], (110, 116, 146), 0.6)
    for y, c in ((-2.8, (226, 230, 240)), (2.8, (126, 132, 160))):
        sheet.line([p(-86, y), p(86, y)], c, 1.1)
    for x in (-46, 34):                                                  # white radiators
        for k in range(3):
            sheet.poly([p(x + k * 5, 4), p(x + k * 5 + 4.2, 4), p(x + k * 5 + 4.2, 30), p(x + k * 5, 30)],
                       (206, 212, 228))
            sheet.poly([p(x + k * 5 + 2.4, 4), p(x + k * 5 + 4.2, 4), p(x + k * 5 + 4.2, 30),
                        p(x + k * 5 + 2.4, 30)], (154, 162, 188))
    tube(sheet, p, -22, 24, 13, 7)
    tube(sheet, p, -27, -22, 13, 4.4, (170, 176, 196))
    tube(sheet, p, 24, 29, 13, 4.6, (170, 176, 196))
    tube(sheet, p, 29, 47, 13, 6, (214, 206, 190))
    for x in (-14, -4, 6, 16):
        sheet.line([p(x, 6.4), p(x, 19.6)], (120, 126, 152), 0.6)
    for x in (-10, 0, 10, 35, 41):
        sheet.ellipse(*p(x, 12), 1.5, 1.5, (255, 214, 140))
    for i in range(10):                                                  # a module that hangs below
        a = -1 + i / 5
        sheet.poly([p(1 + a * 6, 19), p(2.3 + a * 6, 19), p(2.3 + a * 6, 40), p(1 + a * 6, 40)],
                   mix(DARK, WHITE, clamp(1 - abs(a + 0.3) * 0.8)))
    sheet.poly([p(-5, 40), p(8.3, 40), p(5, 46), p(-2, 46)], (120, 126, 152))
    sheet.ellipse(*p(-36, 15), 5, 5, (208, 212, 226))                      # dish
    sheet.ellipse(*p(-35.2, 15.8), 3.6, 3.6, (138, 144, 172))
    sheet.line([p(-36, 15), p(-38.6, 11)], (240, 240, 246), 0.7)
    sheet.rim(-0.8, 0.8, (150, 190, 255), 0.35, 0.4)
    sheet.shade((255, 255, 255), (150, 160, 200), 10, 130)
    return sheet.flat()


@functools.lru_cache(maxsize=9)
def near_station(sun):
    """The end of a module at the left edge, seen from arm's length, with a hatch open for repairs."""
    sheet = Layer((0, -4, 168, H + 4), 3)
    tin(sheet, 14, 62, -20, 250, 5, (222, 226, 238), (34, 40, 66))
    rng = random.Random(23)

    def bow(y, x):
        """Height on the round wall of something at x."""
        return y + 5 * math.sqrt(max(0, 1 - ((x - 14) / 62) ** 2))

    def band(y, colour, wide):
        sheet.line([(x, bow(y, x)) for x in range(-48, 77, 3)], colour, wide)

    for y in (22, 58, 94, 176, 212):                                      # the plates and their rivets
        band(y, (112, 120, 150), 1.1)
        band(y + 1.2, (244, 246, 252), 0.6)
        for x in range(-2, 74, 5):
            sheet.ellipse(x, bow(y - 3.4, x), 0.6, 0.6, (120, 126, 154))
    for x, top, low in ((8, 22, 58), (40, 22, 94), (24, 58, 94), (12, 176, 212), (52, 176, 240)):
        sheet.line([(x, bow(top, x)), (x, bow(low, x))], (122, 130, 160), 0.9)
    for i in range(24):                                                   # scratches and soot
        x, y = rng.uniform(0, 70), rng.uniform(0, 236)
        sheet.line([(x, y), (x + rng.uniform(-4, 4), y + rng.uniform(1, 5))], (158, 164, 188), 0.4)
    band(200, (36, 62, 122), 7)
    band(195, (232, 140, 72), 1.6)
    sheet.text(38, 183, "CLD-1", 9, (60, 70, 104))
    porthole(sheet)
    tin(sheet, 14, 68, 104, 110, 5.5, (186, 192, 212), (30, 34, 58))
    tin(sheet, 14, 68, 160, 167, 5.5, (186, 192, 212), (30, 34, 58))
    for i in range(12):
        sheet.rect(-4 + i * 7, bow(106, i * 7), -1 + i * 7, bow(109, i * 7), (96, 102, 130))
        sheet.rect(-4 + i * 7, bow(162, i * 7), -1 + i * 7, bow(166, i * 7), (96, 102, 130))
    hatch(sheet, rng)
    for x0, y0, x1, y1 in ((30, 70, 66, 70), (64, 218, 64, 236), (20, 118, 20, 152)):   # rails to hold on to
        sheet.line([(x0, y0 + 3), (x1, y1 + 3)], (70, 60, 60), 2)
        sheet.line([(x0, y0), (x1, y1)], (238, 186, 72), 2.6)
        sheet.line([(x0, y0 - 0.7), (x1, y1 - 0.7)], (255, 232, 160), 0.8)
        for x, y in ((x0, y0), (x1, y1)):
            sheet.ellipse(x, y + 1, 2, 2, (150, 110, 60))
    night, day = (150, 164, 214), (255, 246, 236)
    sheet.shade(mix(night, day, sun / 8), mix((128, 146, 210), (226, 214, 226), sun / 8))
    sheet.rim(-1.8, 0.6, (255, 214, 150), sun / 9, 0.5)
    return sheet.flat()


def porthole(sheet):
    """Somebody left the light on."""
    x, y = 40, 41
    sheet.ellipse(x + 1, y + 1.6, 17, 17, (90, 96, 126))
    sheet.ellipse(x, y, 17, 17, (196, 202, 220))
    sheet.ring(x, y, 16.4, 16.4, (248, 250, 255), 1.2, 170, 290)
    for i in range(12):
        a = i / 12 * math.tau
        sheet.ellipse(x + 14.4 * math.cos(a), y + 14.4 * math.sin(a), 0.9, 0.9, (96, 102, 132))
    sheet.ellipse(x, y, 12, 12, (60, 50, 60))
    for i in range(6):
        sheet.ellipse(x, y + 1, 11.2 - i, 11.2 - i, mix((214, 128, 60), (255, 222, 150), i / 5))
    sheet.rect(x - 7, y + 4, x + 7, y + 5.4, (120, 70, 48))                    # a shelf with a plant and a book
    sheet.poly([(x - 5, y + 4), (x - 1, y + 4), (x - 1.6, y + 0.6), (x - 4.4, y + 0.6)], (190, 96, 66))
    for dx, dy in ((-3.4, -5), (-0.4, -4), (0.6, -1.4), (-1.8, -6)):
        sheet.line([(x - 3, y + 0.6), (x - 3 + dx, y + dy)], (70, 120, 70), 1.4)
    sheet.rect(x + 2, y - 1, x + 3.6, y + 4, (70, 100, 160))
    sheet.rect(x + 4, y - 0.4, x + 5.6, y + 4, (230, 230, 224))
    sheet.line([(x - 8, y - 5), (x - 4.4, y - 8.4)], (255, 255, 255), 1.4)


def hatch(sheet, rng):
    """A box of electronics on the wall, its lid swung up."""
    for y in (122, 152):                                                  # what holds it
        sheet.line([(30, y), (54, y)], (70, 76, 104), 5)
        sheet.line([(30, y - 1.4), (54, y - 1.4)], (190, 196, 214), 1.6)
    sheet.poly([(98, 116), (106, 112), (106, 158), (98, 164)], (92, 98, 126))         # its side
    sheet.poly([(50, 116), (58, 112), (106, 112), (98, 116)], (240, 242, 250))
    sheet.poly([(56, 113), (104, 113), (100, 90), (60, 90)], (120, 126, 154))             # the lid, from below
    sheet.poly([(59, 111), (101, 111), (98, 92.6), (62, 92.6)], (176, 182, 204))
    sheet.line([(60, 90), (100, 90)], (250, 252, 255), 1.4)
    sheet.poly([(70, 108), (90, 108), (88.8, 96), (71.2, 96)], (246, 240, 216))               # a list on it
    for i in range(4):
        sheet.line([(73, 98.4 + i * 2.5), (rng.uniform(80, 87), 98.4 + i * 2.5)], (120, 116, 130), 0.7)
    sheet.rect(50, 116, 98, 164, (190, 196, 214), 2)
    sheet.rect(50, 116, 98, 118, (246, 248, 255), 1)
    sheet.rect(54, 120, 94, 160, (16, 20, 38), 1)
    for i in range(3):                                                    # boards
        y = 124 + i * 12
        sheet.rect(57, y, 91, y + 8.5, (26, 84, 78), 1)
        sheet.rect(57, y, 91, y + 1, (70, 150, 130))
        for j in range(6):
            sheet.rect(59.5 + j * 5.2, y + 2.4, 62.5 + j * 5.2, y + 6,
                       rng.choice(((14, 22, 34), (196, 204, 214), (214, 166, 76))))
    for colour, a, b in (((226, 70, 70), 122, 152), ((90, 170, 240), 128, 142), ((246, 206, 90), 134, 156),
                         ((240, 240, 246), 146, 126)):
        path = [(mix(58, 92, u), mix(a, b, u) + 6 * math.sin(u * 3.1)) for u in (i / 9 for i in range(10))]
        sheet.line(path, mix(colour, (10, 10, 30), 0.6), 2.2)
        sheet.line(path, colour, 1.2)


@functools.lru_cache(maxsize=9)
def overhead_wing(sun):
    """A solar wing right above the camera, a little out of focus."""
    sheet = Layer((0, -6, W, 60), 2)
    c = [(96, -30), (330, -40), (340, 24), (150, 30)]

    def p(u, v):
        top = (mix(c[0][0], c[1][0], u), mix(c[0][1], c[1][1], u))
        low = (mix(c[3][0], c[2][0], u), mix(c[3][1], c[2][1], u))
        return mix(top[0], low[0], v), mix(top[1], low[1], v)

    sheet.poly([p(-0.01, 0), p(1, 0), p(1, 1.05), p(-0.01, 1.05)], (156, 116, 70))
    for i in range(14):
        for j in range(5):
            tone = clamp(0.2 + 0.5 * i / 14 + 0.12 * ((i * 5 + j * 3) % 4))
            sheet.poly([p((i + 0.06) / 14, (j + 0.07) / 5), p((i + 0.94) / 14, (j + 0.07) / 5),
                        p((i + 0.94) / 14, (j + 0.93) / 5), p((i + 0.06) / 14,
                                                            (j + 0.93) / 5)], mix((14, 20, 56), (70, 100, 196),
                                                            tone))
    sheet.line([(66, 40), (150, 30)], (150, 156, 180), 4)
    sheet.line([(66, 38.6), (150, 28.6)], (226, 230, 242), 1.2)
    low = mix((160, 172, 220), (255, 255, 255), sun / 8)
    sheet.shade(low, low)
    out = sheet.flat(blur=0.8)
    if sun:                                                               # the sun runs along the cells
        x = 250 - sun * 9
        gleam = Image.new("RGB", out.size)
        glow(gleam, x, 26, 84, (190, 130, 60), sun / 8, 26)
        lit = ImageChops.add(out.convert("RGB"), gleam)
        lit.putalpha(out.getchannel("A"))
        return lit
    return out


# -- the astronaut -----------------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def helmet():
    """A glass ball: clear in the middle, bright at the edge, with the Earth and the station in it."""
    size = 160

    def at(px, py):
        x, y = (px + 0.5) / size * 2 - 1, (py + 0.5) / size * 2 - 1
        r = math.hypot(x, y)
        if r >= 1:
            return (200, 226, 255, 0)
        z = math.sqrt(1 - r * r)
        fresnel = (1 - z) ** 2.2
        window = clamp(1 - abs(math.hypot(x + 0.12, y + 0.1) - 0.80) * 13) * clamp(1 - abs(math.atan2(y + 0.1,
                                                            x + 0.12) + 2.3) * 2.4) ** 0.5
        spot = clamp(1 - math.hypot(x - 0.52, y + 0.58) * 11)
        blue = clamp(1 - abs(math.hypot(x, y - 0.1) - 0.78) * 7) * clamp(y * 1.6 - 0.2)
        a = 0.05 + 0.5 * fresnel + 0.75 * window + 0.9 * spot + 0.34 * blue
        c = mix((176, 208, 255), (255, 255, 255), clamp(window + spot + fresnel * 0.6))
        return (*mix(c, (90, 170, 255), clamp(blue)), round(255 * clamp(a) * clamp((1 - r) * size / 3)))
    return paint(size, size, at, "RGBA")


class Astronaut:
    """Clawd in his suit. (x, y): the middle of his body."""

    def __init__(self, x, y, u, sun=0.0, **pose):
        self.u = u
        self.body = Clawd(x, y + 6 * u, u, scale=2, **pose)
        self.sun = sun

    def pack(self, sheet):
        """The box with the air, on his back."""
        at = self.body.at
        for x0, y0, x1, y1, colour in ((2.4, 5, 9.6, 9.6, (136, 142, 170)), (3.4, 9.6, 8.6, 10.1, (90, 96, 126)),
                                       (4.4, 9, 7.6, 9.3, (84, 90, 120))):
            sheet.poly([at(x0, y0), at(x1, y0), at(x1, y1), at(x0, y1)], colour)

    def suit(self, sheet):
        """Boots, sleeves, gloves and the ring the glass stands on."""
        at, u = self.body.at, self.u
        for left, up in zip((1.0, 3.0, 8.0, 10.0), self.lifted):
            for x0, y0, x1, y1, colour in ((-0.2, 8.4, 1.2, 10.4, WHITE), (0.7, 8.4, 1.2, 10.4, (150, 156, 184)),
                                           (-0.35, 10.1, 1.35, 10.7, (96, 102, 132)), (-0.2, 9.35, 1.2, 9.65,
                                                            (232, 140, 72))):
                sheet.poly([at(left + x0, y0 - up), at(left + x1, y0 - up), at(left + x1, y1 - up),
                            at(left + x0, y1 - up)], colour)
        for side, (out, up) in zip((-1, 1), self.body.arms):
            tip = 8.25 + out

            def arm(a, b, y0, y1, colour):
                sheet.poly([at(6 + side * a, y0 - up), at(6 + side * b, y0 - up), at(6 + side * b, y1 - up),
                            at(6 + side * a, y1 - up)], colour)
            arm(6.9, tip, 3.85, 6.15, (150, 156, 184))
            arm(6.9, tip, 3.85, 5.5, WHITE)
            arm(tip - 1.1, tip, 3.85, 6.15, (112, 118, 146))
            arm(tip - 1.1, tip, 3.85, 5.0, (176, 182, 204))
            arm(tip - 1.45, tip - 1.15, 3.85, 6.15, (232, 140, 72))
            cx, cy = at(6 + side * 7.0, 5 - up)
            sheet.ellipse(cx, cy, u * 0.42, u * 1.4, (120, 126, 154))
            sheet.ellipse(cx - 0.12 * u, cy - 0.1 * u, u * 0.26, u * 1.2, (206, 212, 228))
        def front(y, wide):
            """The near half of a ring round his middle."""
            return [at(6 - wide * math.cos(a / 16 * math.pi), y + 0.6 * math.sin(a / 16 * math.pi)) for a in range(17)]
        sheet.poly(front(7.7, 6.5) + [at(12.4, 7.7), at(-0.4, 7.7)], (70, 60, 84))
        sheet.poly(front(7.62, 6.75) + front(8.5, 6.6)[::-1], (128, 134, 164))
        sheet.poly(front(7.62, 6.75) + front(8.15, 6.7)[::-1], (214, 220, 234))
        sheet.line(front(7.7, 6.7), (252, 253, 255), 0.16 * u)
        for i in range(3):
            sheet.ellipse(*at(4.7 + i * 1.3, 8.72), 0.26 * u, 0.22 * u,
                          ((255, 90, 80), (255, 206, 90), (100, 220, 150))[i])

    def onto(self, image, legs=(0, 0, 0, 0)):
        self.lifted = legs
        body, u = self.body, self.u
        box = (body.x - 11 * u, body.ground - 14.5 * u, body.x + 11 * u, body.ground + 2 * u)
        back, front = Layer(box, 2), Layer(box, 2)
        self.pack(back)
        back.onto(image)
        solid(body, (255, 244, 238), (200, 160, 176), (255, 190, 136), (110, 44, 60), strength=0.5)
        body.layer.rim(-0.3 * u, 0.12 * u, (255, 222, 160), self.sun * 0.9, 0.12 * u)
        body.onto(image)
        self.suit(front)
        glass = helmet().rotate(-math.degrees(body.tilt), Image.BICUBIC)
        r = 7.75 * u
        cx, cy = body.at(6, 3.6)
        glass = glass.resize((round(r * 4), round(r * 0.88 * 4)), Image.BILINEAR)
        cut = round((body.at(6, 7.9)[1] - cy + r * 0.88) * 2)
        under = Layer(box, 2)
        lay(under, glass.crop((0, 0, glass.width, min(cut, glass.height))), cx - r, cy - r * 0.88)
        under.image.alpha_composite(front.image)
        under.rim(-1.2, 0.9, (255, 226, 170), self.sun * 0.9, 0.4)
        under.onto(image)
        return self


def rope(image, a, b, length, t, wide=1.7):
    """The tether: it hangs in loops while there is slack and goes straight when there is none."""
    gap = math.hypot(b[0] - a[0], b[1] - a[1])
    slack = math.sqrt(max(0.0, length ** 2 - gap ** 2)) * 0.36
    nx, ny = (b[1] - a[1]) / max(1, gap), -(b[0] - a[0]) / max(1, gap)
    path = []
    for i in range(33):
        u = i / 32
        off = slack * (0.75 * math.sin(math.pi * u) * math.sin(5.2 * u + t * 0.5) + 0.35 * math.sin(math.tau * u) * math.cos(t * 0.8 + 3 * u))
        path.append((mix(a[0], b[0], u) - nx * off, mix(a[1], b[1], u) - ny * off))
    xs, ys = [p[0] for p in path], [p[1] for p in path]
    sheet = Layer((min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4), 3)
    sheet.line(path, (92, 74, 70), wide)
    sheet.line([(x - 0.3, y - 0.4) for x, y in path], (244, 214, 160), wide * 0.55)
    for x, y in path[::2]:
        sheet.ellipse(x, y, wide * 0.28, wide * 0.28, (190, 110, 70))
    sheet.onto(image)


# -- shots ----------------------------------------------------------------------------------------------

def wide_shot(t):
    """Something very big, and someone very small."""
    image = put_earth(sky(), WIDE_EARTH, t, 0)
    x, y = 34 - t * 3.4, 4 + t * 1.1
    put(image, far_station(), x, y)
    if t % 1.4 < 0.16:
        glow(image, x + 210, y + 56, 8, (255, 60, 50), 1)
    hero = (x + 214 + 3 * math.sin(t), y + 104 + 2 * math.sin(t * 1.3))
    rope(image, (x + 176, y + 76), hero, 70, t, 0.8)
    Astronaut(*hero, 1.9, tilt=0.2 + 0.1 * math.sin(t * 0.9), arms=((0, 1), (0, 1 + math.sin(t * 2)))).onto(image)
    return image


ANCHOR, TETHER = (78, 196), 107


def spanner(x, y, turn, lit):
    """The tool: a ring at one end, a jaw at the other."""
    p = turned(x, y, turn)
    sheet = Layer((x - 20, y - 20, x + 20, y + 20), 3)
    steel, dark = mix((150, 162, 196), (255, 240, 220), lit), (74, 80, 108)
    sheet.line([p(-9, 0.8), p(9, 0.8)], dark, 4)
    sheet.line([p(-9, 0), p(9, 0)], steel, 3)
    sheet.line([p(-6, -0.7), p(6, -0.7)], (250, 252, 255), 0.7)
    sheet.ellipse(*p(-10.5, 0), 4.4, 4.4, dark)
    sheet.ellipse(*p(-10.7, -0.4), 4, 4, steel)
    sheet.ellipse(*p(-10.5, 0), 1.9, 1.9, (24, 28, 48))
    sheet.poly([p(8, -3.6), p(14.6, -4.4), p(13.4, -1.4), p(10.6, -0.9), p(10.6, 1.4), p(13.4, 1.8),
                p(14.6, 4.6), p(8, 3.8)], steel)
    return sheet


def hero(t):
    """(his place, how he turns, his arms, legs and eyes) at every moment."""
    bob = (1.6 * math.sin(t * 1.1), 2.2 * math.sin(t * 0.8 + 1))
    back = ease(span(t, JUMP - 0.5, JUMP - 0.05))
    fly = ease_in(span(t, JUMP - 0.05, JUMP + 0.25)) * 0.12 + 0.88 * ease_out(span(t, JUMP + 0.1, CATCH))
    tug = math.exp(-(t - CATCH) * 2.4) * math.sin((t - CATCH) * 7) if t > CATCH else 0        # the end of the rope
    x = 158 - 7 * back + 45 * fly - 9 * tug - 5 * ease(span(t, CATCH + 0.6, CATCH + 2.4)) + bob[0]
    y = 122 + 3 * back - 14 * fly + 2 * tug + bob[1]
    knock = sum(math.exp(-(t - hit) * 5) * math.sin((t - hit) * 13) for hit in (CLONK, AGAIN) if t > hit)
    tilt = 0.05 * math.sin(t * 0.7) - 0.10 * back + 0.26 * fly * (1 - ease(span(t, CATCH,
                                                            CATCH + 1.1))) - 0.10 * tug - 0.09 * knock

    left = [1.1, -0.2 + 0.5 * math.sin(t * 9) * (t < DONE)]                                          # at the box
    free = ease(span(t, DONE + 0.1, DONE + 0.6))
    left = [mix(left[0], 0.1, free), mix(left[1], 0.9 + 0.6 * math.sin(t * 1.7), free)]
    grope = ease(span(t, DONE + 0.35, DONE + 0.6)) * (1 - ease(span(t, MISS + 0.1, MISS + 0.4)))
    feel = grope * 0.5 * math.sin((t - DONE) * 16)
    stretch = ease(span(t, JUMP - 0.1, CATCH - 0.2))
    drink = sip(t)
    right = [mix(0.8 * grope + feel, 1.7, stretch), mix(0.3 + 0.3 * math.sin(t * 1.3) * (1 - grope), 1.4, stretch)]
    right = [mix(right[0], 0.45, drink), mix(right[1], 1.5, drink)]
    kick = clamp(span(t, JUMP, JUMP + 0.2) - span(t, CATCH - 0.1, CATCH + 0.3))
    legs = [clamp(0.15 + 0.2 * math.sin(t * 1.4 + i) * (1 - kick) + kick * 0.7 * math.sin(t * 15 + i * 1.6), 0,
                  1) for i in range(4)]
    return (x, y), tilt, (tuple(left), tuple(right)), legs


def sip(t):
    """How near the mug is to his face, 0..1. Twice it gets as far as the glass."""
    first = ease(span(t, 9.3, 9.8)) * 0.8 + 0.2 * ease_in(span(t, 9.8, CLONK))
    first -= 0.5 * ease_out(span(t, CLONK, CLONK + 0.35)) - 0.5 * ease_in(span(t, AGAIN - 0.32, AGAIN))
    return first - 0.6 * ease_out(span(t, AGAIN, AGAIN + 0.7))


def face(t):
    """(eyes, look, blink)"""
    if t < DONE:
        return "open", (-1.0, 0.5), math.sin(span(t, 4.1, 4.3) * math.pi)
    if t < DONE + 0.3:
        return "happy", (0, 0), 0
    if t < MISS - 0.15:
        return "open", (0.3, -0.2), 0                                                # feels about, without looking
    if t < MISS + 0.5:
        return "wide", (1.1 * ease(span(t, MISS - 0.15, MISS)), 0), 0
    if t < CATCH:
        return "open", (1.1, -0.4), 0
    if t < CLONK:
        return ("closed" if t > 9.7 else "happy"), (0, 0), 0
    if t < AGAIN - 0.12:
        return ("open" if t > CLONK + 0.12 else "closed"), (1.0, 0.1), math.sin(span(t, 10.45, 10.6) * math.pi)
    if t < AGAIN + 0.55:
        return "wide", (1.0, 0), 0
    if t < SPLAT:
        return "open", (0, 0), math.sin(span(t, 12.0, 12.2) * math.pi)
    back = ease(span(t, 14.0, 14.15))
    return ("closed" if t < SPLAT + 0.25 else "open"), (-0.9 + 0.9 * back,
                                                        0.1 - 0.1 * back), math.sin(span(t, 14.3,
                                                            14.5) * math.pi)


def mug_at(t, hand, body):
    """(place, turn) of the mug: loose, in his hand, or against the glass."""
    if t < CATCH:
        (x, y), tilt, arms, _ = hero(CATCH)
        end = Clawd(x, y + 6 * 6.6, 6.6, tilt=tilt, arms=arms).hand(1)
        u = span(t, NEAR - 0.6, CATCH) ** 0.8
        return (mix(226, end[0] + 9, u), mix(112, end[1] - 1, u) + 3 * math.sin(t * 1.1) * (1 - u)), mix(-0.5, 0.35, u)
    drink = sip(t)
    settle = 0.35 * math.exp(-(t - CATCH) * 3) * math.cos((t - CATCH) * 9)
    return (hand[0] + 9 - 1.5 * drink, hand[1] - 1 - 5 * drink), settle - 0.75 * clamp(drink) + body.body.tilt * 0.5


def coffee_drops(image, t, dawn):
    """Coffee does not fall here. It goes for a walk."""
    if t < CLONK:
        return
    sheet = Layer((196, 0, W, 170), 2)
    for i, (start, dx, dy, r) in enumerate(((CLONK, 7, -15, 4.2), (CLONK, 15, -5, 2.4), (AGAIN, 13, -17, 5.4),
                                            (AGAIN, 3, -9, 3), (AGAIN, 19, 1, 2),
                                            (AGAIN, 17, 11, 3.4))):
        age = t - start
        if age <= 0:
            continue
        far = age * 0.55 + 0.9 * (1 - math.exp(-age * 3))
        x, y = 249 + dx * far, 92 + dy * far * 0.8
        grow = ease_out(age * 3)
        wobble = 0.24 * math.exp(-age * 0.7) * math.sin(age * 11 + i)
        rx, ry = r * grow * (1 + wobble), r * grow * (1 - wobble)
        ball(sheet, x, y, rx, ry, mix((132, 76, 44), (186, 110, 60), dawn), (44, 20, 18), 1.0)
    sheet.onto(image)


def splat(image, t, body):
    """The last drop has been on its way for a while. It lands on the glass, in front of one eye."""
    end = body.body.at(9.6, 3.0)
    if t < SPLAT:
        u = span(t, AGAIN + 0.15, SPLAT)
        if u <= 0:
            return
        x, y = mix(248, end[0], u ** 1.3), mix(84, end[1], u) - 42 * math.sin(u * math.pi) ** 1.2
        r = 3.2 + 4.6 * u
        wobble = 0.13 * math.sin(t * 9)
        sheet = Layer((x - 12, y - 12, x + 12, y + 12), 3)
        ball(sheet, x, y, r * (1 + wobble), r * (1 - wobble), (170, 98, 54), (50, 24, 20), 1.0)
        sheet.onto(image)
        return
    age = t - SPLAT
    wide = 0.45 + 0.55 * clamp(spring(age * 2.4, 1.1, 5), 0, 1.2)
    sheet = Layer((end[0] - 34, end[1] - 34, end[0] + 34, end[1] + 34), 3)

    def puddle(size, dy=0.0):
        """Its uneven outline; it runs out into a few arms."""
        out = []
        for i in range(48):
            a = i / 48 * math.tau
            far = 1 + 0.09 * math.sin(3 * a + 1) + 0.08 * math.sin(5 * a + 0.6) + 0.05 * math.sin(8 * a)
            out.append((end[0] + 11.5 * size * wide * far * math.cos(a),
                        end[1] + dy + 10 * size * wide * far * math.sin(a)))
        return out
    sheet.poly(puddle(1.08, 1.0), (44, 20, 18))
    for size, colour in ((1.0, (104, 56, 34)), (0.86, (134, 76, 42)), (0.6, (152, 90, 50))):
        sheet.poly(puddle(size, 1.2 * (1 - size)), colour)
    for dx, dy, r in ((-17, 7, 2), (15, -11, 1.6), (9, 15, 2.2), (-9, -14, 1.4)):
        ball(sheet, end[0] + dx * wide, end[1] + dy * wide, r, r, (156, 90, 50), (52, 24, 20))
    sheet.line([(end[0] - 7 * wide, end[1] - 1.5), (end[0] - 6 * wide, end[1] - 4.6),
                (end[0] - 3 * wide, end[1] - 6.6)],
               (250, 222, 190), 1.7)
    sheet.line([(end[0] + 5 * wide, end[1] + 6), (end[0] + 7.6 * wide, end[1] + 3)], (206, 146, 96), 1.2)
    sheet.onto(image, alpha=0.95)


def bang(image, t, x, y):
    """Clonk."""
    for hit, big in ((CLONK, 1.0), (AGAIN, 1.35)):
        u = span(t, hit, hit + 0.3)
        if 0 < u < 1:
            glow(image, x, y, 16 * big, (200, 220, 255), 1 - u)
            sheet = Layer((x - 30, y - 30, x + 30, y + 30), 3)
            for i in range(7):
                a = -2.6 + i * 0.52
                d0, d1 = (4 + 10 * ease_out(u)) * big, (7 + 15 * ease_out(u)) * big
                sheet.line([(x + math.cos(a) * d0, y + math.sin(a) * d0), (x + math.cos(a) * d1, y + math.sin(a) * d1)],
                           (255, 255, 255, round(255 * (1 - u))), 1.5)
            sheet.onto(image)


def near_shot(t):
    dawn = ease(span(t, DAWN - 0.4, DAWN + 2.2))
    image = put_earth(sky(), NEAR_EARTH, t, round(dawn * STEPS))
    up = round(STEPS * ease(span(t, DAWN - 0.7, DAWN + 1.6)))
    if up:
        image = shine(image, sunburst(up))
    put(image, overhead_wing(round(dawn * 8)), 0, -6)
    put(image, near_station(round(dawn * 8)), 0, -4)
    for i, x in enumerate((60, 66, 72)):                                      # the box is alive
        if math.sin(t * (5 + i * 2) + i) > 0:
            glow(image, x + 14, 158, 5, ((60, 220, 120), (240, 150, 50), (80, 160, 255))[i], 1)
    place, tilt, arms, legs = hero(t)
    eyes, look, blink = face(t)
    man = Astronaut(*place, 6.6, sun=dawn, tilt=tilt, arms=arms, eyes=eyes, look=look, blink=blink)
    rope(image, ANCHOR, man.body.at(1.4, 9.2), TETHER, t)
    hand = man.body.hand(1)
    (mx, my), turn = mug_at(t, hand, man)
    cup = mug(mx, my, 9.5, turn, full=t < AGAIN)
    cup.shade(mix((190, 200, 240), (255, 246, 236), dawn), mix((130, 146, 206), (216, 200, 214), dawn))
    cup.rim(-1.2, 0.5, (255, 226, 170), dawn, 0.3)
    if t < CATCH:
        cup.onto(image)
    man.onto(image, legs)
    if t >= CATCH:
        cup.onto(image)
        glove(image, man, dawn)
    tool(image, t, man, dawn)
    bang(image, t, *man.body.at(13.2, 3.0))
    coffee_drops(image, t, dawn)
    if t > AGAIN:
        splat(image, t, man)
    if OH < t < SPLAT - 0.15:
        bubble(image, 176, 48, "oh. right.", 17, (man.body.x, 74), t - OH)
    return image


def glove(image, man, dawn):
    """His fingers lie over the side of the mug."""
    x, y = man.body.hand(1)
    sheet = Layer((x - 8, y - 9, x + 10, y + 9), 3)
    ball(sheet, x + 1.6, y, 4.6, 5.6, mix((190, 196, 226), (255, 244, 232), dawn), (96, 100, 132), 0.3)
    sheet.onto(image)


def tool(image, t, man, dawn):
    if t < DONE + 0.1:
        x, y = man.body.hand(-1)
        spanner(x - 9, y + 1, 0.2 + 0.35 * math.sin(t * 9), dawn).onto(image)
    else:
        age = t - DONE - 0.1
        spanner(104 - 1.5 * age, 122 - 8 * age, 0.2 + age * 0.7, dawn).onto(image)


@functools.lru_cache(maxsize=1)
def prepare():
    """Paints everything that is kept, so that no cut has to wait for it."""
    put_earth(sky(), WIDE_EARTH, 0, 0)
    for level in range(STEPS + 1):
        sunlight(NEAR_EARTH, level), air(NEAR_EARTH, level), level and sunburst(level)
    far_station(), helmet(), bend(NEAR_EARTH), edge(NEAR_EARTH)
    for sun in range(9):
        near_station(sun), overhead_wing(sun)


def draw(t, length):
    prepare()
    return wide_shot(t) if t < NEAR else near_shot(t)
