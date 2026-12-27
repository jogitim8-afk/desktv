"""The station clock of a small city. It tells the real time; Clawd oils it and shares it with a pigeon."""
import datetime
import functools
import math
import random

from PIL import Image, ImageChops

from .. import text
from ..clawd import Clawd, walk
from ..stage import (H, W, Layer, Light, clamp, ease, ease_in, glow, gradient, mix, put, shadow, span,
                     spring, still)
from ._kit_d import ball, clouds, drifting, levels, shine, soft, solid

LENGTH = 14.0
BOARD = (30, 84, 290, 170)                           # the case of the big clock
FLAP_W, FLAP_H, FLAP_Y = 54, 74, 90
FLAPS = (37, 95, 171, 229)                             # left edge of every digit
TOP = 82                                               # Clawd walks on the case
STREET = 226
COG = (271, 79)

# hour: sky from top to horizon, the light on the city, how far the lamps are on, share of lit windows
DAY = (
    (0.0, (7, 11, 32), (15, 24, 58), (34, 46, 92), (66, 80, 132), 1.0, 0.24),
    (4.8, (8, 13, 38), (18, 28, 66), (44, 54, 102), (70, 84, 136), 1.0, 0.10),
    (6.2, (32, 48, 104), (104, 92, 150), (232, 146, 134), (128, 122, 168), 0.9, 0.42),
    (7.1, (82, 128, 192), (222, 180, 178), (255, 210, 146), (214, 184, 176), 0.4, 0.30),
    (8.6, (64, 138, 212), (128, 188, 232), (204, 228, 238), (250, 248, 246), 0.0, 0.0),
    (15.5, (66, 138, 208), (138, 190, 226), (222, 226, 220), (252, 246, 236), 0.0, 0.0),
    (17.6, (92, 122, 182), (236, 176, 134), (255, 206, 120), (250, 202, 156), 0.35, 0.18),
    (18.8, (40, 48, 112), (138, 90, 146), (244, 136, 104), (154, 126, 164), 0.9, 0.42),
    (20.4, (12, 18, 50), (28, 36, 84), (62, 60, 114), (78, 90, 144), 1.0, 0.46),
    (24.0, (7, 11, 32), (15, 24, 58), (34, 46, 92), (66, 80, 132), 1.0, 0.24),
)


class Hour:
    """The colours that belong to a time of day."""

    def __init__(self, key):
        self.key, hour = key, key / 6
        a, b = next((a, b) for a, b in zip(DAY, DAY[1:]) if hour <= b[0])
        u = ease((hour - a[0]) / (b[0] - a[0]))
        self.top, self.middle, self.low, self.light, self.lamps, self.windows = (mix(p, q, u) for p,
                                                            q in zip(a[1:], b[1:]))
        self.sun_up = (hour - 6.6) / 12.1                          # 0 at sunrise, 1 at sunset
        self.dark = 1 - clamp((sum(self.light) / 3 - 80) / 90)
        warm = 1 - clamp(min(abs(self.sun_up), abs(1 - self.sun_up)) * 5)
        self.sun_colour = mix((255, 250, 232), (255, 176, 96), warm)
        self.way = -1 if self.sun_up < 0.5 else 1                    # the side the light comes from

    def body(self):
        """(is it the sun, x, y): the sun by day, the moon by night, on a flat arc."""
        up = self.sun_up
        if 0 <= up <= 1:
            return True, 26 + 268 * up, 74 - 58 * math.sin(math.pi * up)
        late = (up - 1 if up > 1 else up + 0.98) / 0.98                # 0 at sunset, 1 at sunrise
        return False, 40 + 240 * late, 66 - 44 * math.sin(math.pi * late)


@functools.lru_cache(maxsize=4)
def hour_of(key):
    """key: tens of minutes since midnight."""
    return Hour(key)


# -- the sky ------------------------------------------------------------------------------

@still
def sky(key):
    now = hour_of(key)
    image = gradient([(0, now.top), (0.30, now.middle), (0.58, now.low), (1, now.low)])
    if now.dark > 0.2:
        rng = random.Random(6)
        stars = Layer(scale=3)
        for _ in range(120):
            x, y, c = rng.uniform(0, W), rng.uniform(0, 110), rng.randint(120, 255)
            r = rng.choice((0.4, 0.45, 0.6))
            stars.ellipse(x, y, r, r, (c, c, min(255, c + 20), round(255 * now.dark * (1 - y / 130))))
        stars.onto(image)
    is_sun, x, y = now.body()
    if is_sun:
        low = clamp((y - 20) / 50)
        glow(image, x, y, 130, mix((70, 66, 50), (120, 66, 24), low), 1)
        glow(image, x, y, 44, mix((120, 110, 80), (170, 96, 40), low), 1)
        disc = Layer((x - 14, y - 14, x + 14, y + 14), 4)
        disc.ellipse(x, y, 10, 10, mix((255, 254, 236), (255, 226, 160), low))
        disc.onto(image, blur=0.6)
    else:
        glow(image, x, y, 80, (46, 54, 84), now.dark)
        moon = Layer((x - 14, y - 14, x + 14, y + 14), 4)
        ball(moon, x, y, 11, 11, (252, 246, 224), (150, 156, 190), 0.0)
        for dx, dy, r in ((-3, -2, 2.4), (3, 2, 3), (-1, 5, 1.7), (4, -5, 1.4)):
            moon.ellipse(x + dx, y + dy, r, r * 0.95, (218, 212, 204))
        moon.onto(image, alpha=0.35 + 0.65 * now.dark)
    return image


@functools.lru_cache(maxsize=1)
def cloud_sheet():
    bank = levels(clouds(640, 90, 61, 80, 5, wrap=True), 128, 196)
    return ImageChops.multiply(bank, gradient([(0, (70,) * 3), (0.35, (255,) * 3), (0.75, (190,) * 3),
                                               (1, (0,) * 3)], 640, 90).getchannel(0))


def put_clouds(image, now, t, key):
    mask = drifting(cloud_sheet(), key * 47 + t * 3.2, W)
    under = drifting(cloud_sheet(), key * 47 + t * 3.2 - now.way * 3, W)
    pale = mix(mix(now.low, (255, 255, 255), 0.62), now.middle, now.dark * 0.8)
    image.paste(mix(pale, now.middle, 0.55), (0, 2), under.point([round(i * 0.6) for i in range(256)]))
    image.paste(pale, (0, 0), mask.point([round(i * (0.85 - 0.45 * now.dark)) for i in range(256)]))


# -- the city ------------------------------------------------------------------------------------

WALLS = ((228, 222, 206), (150, 180, 184), (196, 206, 214), (172, 160, 176), (214, 196, 178), (122, 150, 168),
         (188, 206, 192))
CLEAR = (0, 0, 0, 0)
LAMP_LIGHT = ((255, 206, 118), (255, 224, 160), (255, 190, 96), (190, 214, 255))


def house(sheet, glass, x, ground, wide, high, colour, rng, now, haze, cell=5.0):
    """A model house: front, side in the shade, roof seen from above. Its lit windows go on `glass`."""
    deep = wide * 0.22
    side = now.way                                                    # the side away from the light is darker
    top = ground - high
    glass.rect(x - deep * (side > 0), top, x + wide + deep * (side < 0), ground, CLEAR)      # hides what is behind
    front = mix(colour, now.low, haze)
    shade = mix(mix(colour, (50, 54, 90), 0.42), now.low, haze)
    a, b = (x + wide, x + wide + deep) if side < 0 else (x, x - deep)
    sheet.poly([(a, top), (b, top - deep * 0.45), (b, ground), (a, ground)], shade)
    sheet.rect(x, top, x + wide, ground, front)
    sheet.poly([(x, top), (x + wide, top), (x + wide + (b - a), top - deep * 0.45), (x + (b - a), top - deep * 0.45)],
               mix(front, (255, 255, 255), 0.22))
    sheet.rect(x, top, x + wide, top + 1.2, mix(front, (255, 255, 255), 0.45))
    rooftop(sheet, x, top, wide, front, shade, rng)
    columns, rows = max(2, int(wide / cell)), int((high - 3) / (cell * 1.25))
    step = wide / columns
    for j in range(rows):
        y = top + 4 + j * cell * 1.25
        for i in range(columns):
            wx = x + (i + 0.5) * step
            w, h = step * 0.30, cell * 0.42
            sheet.rect(wx - w, y, wx + w, y + h * 2, mix(shade, (70, 96, 130), 0.6))
            sheet.rect(wx - w, y, wx + w, y + h * 0.5, mix(shade, (30, 40, 70), 0.5))
            sheet.rect(wx - w - 0.3, y + h * 2, wx + w + 0.3, y + h * 2 + 0.5, mix(front, (255, 255, 255), 0.4))
            if rng.random() < now.windows:
                glass.rect(wx - w, y, wx + w, y + h * 2, mix(rng.choice(LAMP_LIGHT), now.low, haze * 0.6))
                glass.rect(wx - w, y + h, wx + w, y + h * 2, mix(rng.choice(LAMP_LIGHT), (190, 110, 50), 0.35))


def rooftop(sheet, x, top, wide, front, shade, rng):
    kind = rng.randrange(5)
    if kind == 0:                                                      # a water tank
        cx = x + wide * 0.6
        for dx in (-3, 3):
            sheet.line([(cx + dx, top), (cx + dx, top - 5)], shade, 0.8)
        sheet.rect(cx - 4, top - 12, cx + 4, top - 4, mix(front, (120, 84, 70), 0.6))
        sheet.poly([(cx - 5, top - 12), (cx, top - 16), (cx + 5, top - 12)], mix(shade, (70, 60, 80), 0.5))
    elif kind == 1:                                                    # a mast
        sheet.line([(x + wide * 0.4, top), (x + wide * 0.4, top - 14)], shade, 0.8)
        for k in (5, 9):
            sheet.line([(x + wide * 0.4 - 3, top - k), (x + wide * 0.4 + 3, top - k)], shade, 0.6)
    elif kind == 2:                                                    # a sloping roof
        sheet.poly([(x - 1, top + 1), (x + wide / 2, top - wide * 0.34), (x + wide + 1, top + 1)],
                   mix(shade, (96, 104, 140), 0.5))
        sheet.rect(x + wide * 0.7, top - wide * 0.3, x + wide * 0.8, top - 1, shade)
    elif kind == 3:                                                    # stairs and a vent
        sheet.rect(x + wide * 0.15, top - 5, x + wide * 0.5, top, mix(front, (255, 255, 255), 0.1))
        sheet.rect(x + wide * 0.7, top - 3, x + wide * 0.82, top, shade)


@still
def city(key):
    """Everything between the sky and the clock, already lit. RGBA."""
    now = hour_of(key)
    sheet, glass = Layer(scale=3), Layer(scale=3)
    for seed, base, low, high, step, haze in ((3, 140, 56, 106, 17, 0.66), (8, STREET, 130, 178, 22, 0.34)):
        rng = random.Random(seed)
        x = -8.0
        while x < W:
            wide = rng.uniform(0.7, 1.15) * step
            middle = 1 - 0.36 * math.exp(-((x + wide / 2 - 160) / 84) ** 4)      # room for Clawd against the sky
            house(sheet, glass, x, base, wide, rng.uniform(low, high) * middle, rng.choice(WALLS), rng, now,
                  haze, 4.4 + 0.6 * (haze < 0.5))
            x += wide + rng.uniform(1, 5)
    rng = random.Random(15)
    for x, wide, high in ((-10, 32, 118), (292, 36, 104)):                       # right and left of the clock
        house(sheet, glass, x, STREET, wide, high, WALLS[1] if x < 0 else WALLS[4], rng, now, 0.06, 7)
    for x, y, r in ((22, 222, 9), (34, 214, 12), (40, 223, 9), (298, 222, 9), (287, 213, 12), (280, 223, 8)):
        tree(sheet, glass, x, y, r, rng)
    station(sheet, glass, now)
    street(sheet, now)
    flat = sheet.flat()
    light = Light(now.light, 0.25)
    is_sun, sx, sy = now.body()
    if is_sun:
        light.lamp(sx, sy, 150, mix((40, 34, 20), (90, 44, 14), clamp((sy - 20) / 50)), 1)
    for x in (44, 276):
        light.lamp(x, 206, 60, (150, 104, 50), now.lamps)
    light.lamp(160, 214, 130, (120, 80, 36), now.lamps, 40)
    lit = light.on(flat.convert("RGB"))
    black = Image.new("RGB", (W, H))
    shining = glass.onto(black.copy())
    lit = ImageChops.lighter(lit, shining.point([round(i * (0.45 + 0.42 * now.lamps)) for i in range(256)] * 3))
    lit = shine(lit, soft(shining, 3), 0.42 * now.lamps)
    lit.paste(soft(lit.crop((0, 0, W, 170)), 0.7 + 0.6 * now.dark), (0, 0))              # a shallow focus: it is a model, after all
    lit.putalpha(flat.getchannel("A"))
    return lit


def station(sheet, glass, now):
    """The hall below the clock: stone, seven arches, warm light behind the glass."""
    stone, dark = (222, 212, 196), (140, 132, 142)
    glass.rect(38, 168, 282, STREET, CLEAR)
    sheet.rect(44, 172, 276, STREET, stone)
    sheet.rect(44, 172, 276, 194, mix(stone, dark, 0.35))
    sheet.rect(38, 192, 282, 196, (240, 232, 216))
    sheet.rect(38, 195.6, 282, 197.4, dark)
    for i in range(29):
        sheet.rect(46 + i * 8, 197.4, 49 + i * 8, 199, mix(stone, dark, 0.5))
    for i in range(7):
        x = 62 + i * 32.7
        sheet.rect(x - 11, 204, x + 11, STREET, mix(stone, (255, 255, 255), 0.35))
        sheet.ellipse(x, 207, 11, 8, mix(stone, (255, 255, 255), 0.35))
        sheet.rect(x - 9, 208, x + 9, STREET, (74, 92, 116))
        sheet.ellipse(x, 208, 9, 6.6, (74, 92, 116))
        warm = mix((60, 40, 20), LAMP_LIGHT[i % 3], 0.25 + 0.75 * now.lamps)
        glass.rect(x - 8, 209, x + 8, STREET, warm)
        glass.ellipse(x, 209, 8, 5.4, warm)
        for dx in (-3, 3):                                                      # the bars of the window
            glass.line([(x + dx, 203), (x + dx, STREET)], (30, 22, 14), 0.9)
        glass.line([(x - 8, 210), (x + 8, 210)], (30, 22, 14), 0.9)
        sheet.rect(x + 13.4, 199, x + 19.3, STREET, mix(stone, (255, 255, 255), 0.15))
        sheet.rect(x + 18, 199, x + 19.3, STREET, dark)


def tree(sheet, glass, x, y, r, rng):
    glass.ellipse(x, y - r * 0.4, r, r * 0.95, CLEAR)
    sheet.line([(x, y), (x, STREET + 1)], (96, 78, 74), 1.6)
    for _ in range(26):
        a, far = rng.uniform(0, math.tau), r * rng.random() ** 0.5 * 0.8
        px, py = x + far * math.cos(a), y - r * 0.4 + far * math.sin(a)
        ball(sheet, px, py, r * 0.3, r * 0.28, rng.choice(((122, 168, 128), (104, 152, 124), (142, 180, 126))),
             (40, 76, 84), 0.1)


def street(sheet, now):
    sheet.rect(-4, STREET, W + 4, H + 4, (120, 122, 138))
    sheet.rect(-4, STREET, W + 4, STREET + 2.4, (196, 190, 184))
    for y in (232.4, 236.4):
        sheet.line([(-4, y), (W + 4, y)], (78, 82, 104), 0.9)
        sheet.line([(-4, y - 0.5), (W + 4, y - 0.5)], (206, 208, 220), 0.4)
    for x in (44, 276):                                                       # street lamps
        sheet.line([(x, STREET + 2), (x, 203)], (48, 58, 78), 1.5)
        sheet.ellipse(x, 201, 3, 3.4, (246, 240, 220))
        sheet.rect(x - 2.4, 196.8, x + 2.4, 198.4, (48, 58, 78))


# -- the clock ----------------------------------------------------------------------------------------

@still
def case(key):
    """The steel case with its brass corners, and the date plate under it. RGBA."""
    now = hour_of(key)
    x0, y0, x1, y1 = BOARD
    sheet = Layer((x0 - 8, y0 - 8, x1 + 8, 200), 3)
    for x in (62, 258):                                                       # what it stands on
        sheet.rect(x - 7, y1 - 2, x + 7, 193, (74, 84, 104))
        sheet.rect(x - 7, y1 - 2, x - 5, 193, (150, 162, 184))
    sheet.rect(x0 - 2, y0 - 5, x1 + 2, y1 + 3, (44, 50, 66), 5)
    sheet.rect(x0 - 2, y0 - 6, x1 + 2, y0 + 6, (176, 186, 204), 4)                 # the top, seen from above
    sheet.rect(x0 - 2, y0 + 0.5, x1 + 2, y1 + 2, (92, 102, 124), 4)
    sheet.rect(x0 - 1, y0 + 0.5, x1 + 1, y0 + 2, (156, 166, 188), 1)
    sheet.rect(x0 + 3, y0 + 3.4, x1 - 3, y1 - 1.4, (26, 28, 38), 3)
    for x in (x0 + 1, x1 - 1):
        for y in (y0 + 5, y1 - 2):
            sheet.ellipse(x, y, 3.4, 3.4, (128, 90, 46))
            sheet.ellipse(x - 0.4, y - 0.4, 2.8, 2.8, (232, 192, 112))
            sheet.line([(x - 1.4, y), (x + 1.4, y)], (120, 84, 44), 0.7)
    sheet.rect(52, 172.5, 268, 193.5, (30, 34, 48), 3)
    sheet.rect(52, 171.5, 268, 192, (206, 170, 98), 3)
    sheet.rect(53.6, 173, 266.4, 190.4, (30, 44, 74), 2)
    flat = sheet.flat()
    tone = mix(now.light, (255, 236, 206), 0.35)
    out = ImageChops.multiply(flat.convert("RGB"), Image.new("RGB", flat.size, tone))
    out.putalpha(flat.getchannel("A"))
    return out


@functools.lru_cache(maxsize=2)
def date_plate(words, key):
    """The date in full, in letters that are lit from behind when it is dark."""
    size = 18
    while text.width(words, size * 3) / 3 > 204:
        size -= 0.5
    sheet = Layer((52, 170, 268, 194), 3)
    sheet.text(160, 181.6 - size * 0.46, words, size, (255, 240, 206))
    return sheet.flat()


@functools.lru_cache(maxsize=24)
def card(digit, scale=2):
    """One split flap card: warm white on black, with the crack through the middle."""
    w, h = FLAP_W * scale, FLAP_H * scale
    big = Layer((0, 0, 120, 120), 3)
    big.text(60, 14, digit, 110, (255, 255, 255))
    ink = big.image.getchannel("A")
    ink = ink.crop(ink.getbbox())
    wide = min(0.82, 0.78 * ink.width / ink.height * 1.1)
    ink = ink.resize((round(w * wide), round(h * 0.80)), Image.LANCZOS)
    image = gradient([(0, (58, 60, 72)), (0.46, (34, 35, 44)), (0.5, (20, 20, 28)), (0.52, (48, 50, 60)),
                      (1, (30, 31, 40))], w, h)
    place = ((w - ink.width) // 2, (h - ink.height) // 2)
    image.paste(gradient([(0, (255, 250, 232)), (0.49, (238, 226, 200)), (0.51, (255, 248, 228)),
                          (1, (240, 230, 206))], *ink.size), place, ink)
    sheet = Layer((0, 0, FLAP_W, FLAP_H), scale)
    mask = Layer((0, 0, FLAP_W, FLAP_H), scale)
    mask.rect(0, 0, FLAP_W, FLAP_H, (255, 255, 255), 3.4)
    sheet.image.paste(image, (0, 0), mask.image.getchannel("A"))
    sheet.rect(0, FLAP_H / 2 - 0.5, FLAP_W, FLAP_H / 2 + 0.5, (8, 8, 12))
    for x in (0, FLAP_W - 3):                                                  # the hinges
        sheet.rect(x, FLAP_H / 2 - 4, x + 3, FLAP_H / 2 + 4, (8, 8, 12))
        sheet.rect(x + 0.6, FLAP_H / 2 - 3, x + 2.4, FLAP_H / 2 + 3, (206, 172, 106))
    sheet.line([(3, 0.8), (FLAP_W - 3, 0.8)], (108, 112, 128), 0.8)
    return sheet.image


@functools.lru_cache(maxsize=16)
def still_card(digit):
    return card(digit).reduce(2)


def flip(image, x, old, new, age):
    """The upper half of the old card falls over the lower half; behind it the new one appears."""
    if age >= 0.62 or old == new:
        put(image, still_card(new), x, FLAP_Y)
        return
    half = FLAP_H // 2
    a, b = still_card(new), still_card(old)
    if age < 0:
        put(image, b, x, FLAP_Y)
        return
    put(image, a.crop((0, 0, FLAP_W, half)), x, FLAP_Y)
    put(image, b.crop((0, half, FLAP_W, FLAP_H)), x, FLAP_Y + half)
    fall = ease_in(age / 0.34) if age < 0.34 else 1 - 0.12 * abs(math.sin((age - 0.34) * 22)) * (1 - (age - 0.34) / 0.28)
    turn = math.cos(fall * math.pi)
    part = card(old).crop((0, 0, FLAP_W * 2, FLAP_H)) if turn > 0 else card(new).crop((0, FLAP_H, FLAP_W * 2,
                                                            FLAP_H * 2))
    tall = max(1, round(half * abs(turn)))
    wide = FLAP_W + round(4 * (1 - abs(turn)))                                  # it comes towards us as it falls
    leaf = part.resize((wide, tall), Image.BILINEAR)
    tone = round(255 * (0.55 + 0.45 * abs(turn)))
    leaf = ImageChops.multiply(leaf, Image.new("RGBA", leaf.size, (tone, tone, tone, 255)))
    put(image, leaf, x - (wide - FLAP_W) / 2, FLAP_Y + half - (tall if turn > 0 else 0))


def digits(image, now):
    since = now.second + now.microsecond / 1e6
    before = now - datetime.timedelta(minutes=1)
    new, old = f"{now.hour:02}{now.minute:02}", f"{before.hour:02}{before.minute:02}"
    for i, x in enumerate(FLAPS):
        flip(image, x, old[i], new[i], since - (3 - i) * 0.06)
    on = 0.35 + 0.65 * clamp(1.6 - abs((since % 1) * 2 - 0.6) * 2.4)
    dots = Layer((150, FLAP_Y, 171, FLAP_Y + FLAP_H), 3)
    for y in (FLAP_Y + 23, FLAP_Y + 49):
        dots.ellipse(160.5, y, 4.4, 4.4, (96, 70, 40))
        dots.ellipse(160.5, y, 3.6, 3.6, mix((110, 60, 24), (255, 190, 84), on))
        dots.ellipse(159.6, y - 1, 1.1, 1.1, mix((160, 110, 70), (255, 246, 214), on))
    dots.onto(image)
    for y in (FLAP_Y + 23, FLAP_Y + 49):
        glow(image, 160, y, 13, (150, 84, 24), on * 0.8)


def marquee(image, t, look):
    """A row of bulbs along the top; in the dark a ripple of light runs through them."""
    sheet = Layer((BOARD[0], BOARD[1] - 6, BOARD[2], BOARD[1] + 4), 3)
    for i in range(15):
        x = 41 + i * 17
        on = look.lamps * (0.72 + 0.28 * math.sin(t * 2.4 - i * 0.7))
        sheet.ellipse(x, 84.4, 2.6, 2.0, (92, 74, 60))
        sheet.ellipse(x, 83.6, 2.1, 2.1, mix((214, 208, 190), (255, 226, 150), on))
        sheet.ellipse(x - 0.6, 82.9, 0.6, 0.6, (255, 255, 246))
        glow(image, x, 83, 15, (150, 92, 34), on * 0.8, 11)
    sheet.onto(image)


def cog(image, seconds, colour, shift=0.0):
    """It takes one step every second."""
    turn = (int(seconds) + clamp(spring((seconds % 1) * 4, 1.2, 6), 0, 1.2) + shift) * math.tau / 12
    x, y = COG
    sheet = Layer((x - 14, y - 14, x + 14, y + 14), 3)
    brass, dark = mix((226, 184, 100), colour, 0.2), (120, 82, 44)
    for shift_y, c in ((0.9, dark), (0, brass)):
        for i in range(12):
            a = turn + i / 12 * math.tau
            ca, sa = math.cos(a), math.sin(a)
            sheet.poly([(x + ca * 8 - sa * 1.7, y + shift_y + sa * 8 + ca * 1.7),
                        (x + ca * 11.4 - sa * 1.1, y + shift_y + sa * 11.4 + ca * 1.1),
                        (x + ca * 11.4 + sa * 1.1, y + shift_y + sa * 11.4 - ca * 1.1), (x + ca * 8 + sa * 1.7,
                                                            y + shift_y + sa * 8 - ca * 1.7)], c)
        sheet.ellipse(x, y + shift_y, 9, 9, c)
    sheet.ellipse(x, y, 6.4, 6.4, dark)
    for i in range(3):
        a = turn + i / 3 * math.tau
        sheet.line([(x, y), (x + 7 * math.cos(a), y + 7 * math.sin(a))], brass, 2)
    sheet.ellipse(x, y, 2.4, 2.4, (250, 226, 160))
    sheet.ring(x, y, 8.4, 8.4, (255, 236, 184), 0.7, 180, 290)
    sheet.shade(colour, mix(colour, (60, 60, 90), 0.4))
    sheet.onto(image)


# -- life on the street ------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=2)
def tram(key):
    now = hour_of(key)
    sheet, glass = Layer((0, 0, 92, 30), 3), Layer((0, 0, 92, 30), 3)
    sheet.line([(40, 6), (46, 0), (52, 6)], (60, 66, 86), 0.9)
    sheet.rect(3, 6, 89, 25, (34, 104, 118), 3)
    sheet.rect(3, 6, 89, 17, (238, 230, 210), 3)
    sheet.rect(2, 5, 90, 8, (206, 214, 220), 1.5)
    sheet.rect(3, 17, 89, 18, (226, 178, 90))
    for i in range(9):
        x = 6.5 + i * 9.1
        door = i in (2, 6)
        sheet.rect(x, 9, x + 7.4, 24 if door else 16, (70, 92, 118), 0.6)
        glass.rect(x + 0.4, 9.4, x + 7, 23 if door else 15.6, mix((70, 80, 90), (255, 220, 150), now.lamps))
        if not door and i % 2:
            glass.ellipse(x + 3.6, 13.6, 1.4, 1.6, (66, 56, 66))
            glass.rect(x + 1.6, 14.6, x + 5.6, 15.6, (66, 56, 66))
    for x in (16, 26, 66, 76):
        sheet.ellipse(x, 25.4, 3, 3, (40, 44, 60))
        sheet.ellipse(x, 25.4, 1.2, 1.2, (170, 178, 196))
    flat = sheet.flat()
    out = ImageChops.multiply(flat.convert("RGB"), Image.new("RGB", flat.size, mix(now.light, (255, 240, 220), 0.12)))
    out = ImageChops.lighter(out, glass.onto(Image.new("RGB", flat.size)))
    out.putalpha(flat.getchannel("A"))
    return out


def traffic(image, t, look):
    """A tram, two walkers and a cyclist, all very small."""
    sheet = Layer((0, 208, W, STREET + 6), 3)
    for start, speed, coat in ((60, 7, (70, 96, 150)), (212, -6, (190, 180, 100)), (150, 9, (120, 80, 120))):
        x = start + speed * t
        y = STREET + 1.6 - 0.5 * abs(math.sin(t * 7 + start))
        step = 1.3 * math.sin(t * 7 + start)
        tone = mix(look.light, (255, 236, 206), 0.3 * look.lamps)
        c = tuple(round(v * w / 255) for v, w in zip(coat, tone))
        sheet.line([(x, y - 3), (x + step, y)], (40, 40, 60), 0.9)
        sheet.line([(x, y - 3), (x - step, y)], (40, 40, 60), 0.9)
        sheet.rect(x - 1.4, y - 7, x + 1.4, y - 2.6, c, 0.9)
        sheet.ellipse(x, y - 8.2, 1.3, 1.4, tuple(round(v * w / 255) for v, w in zip((232, 190, 160), tone)))
    sheet.onto(image)
    x = 336 - 40 * (t - 2.6)
    if -96 < x < W:
        put(image, tram(look.key), x, 209)
        glow(image, x + 3, 228, 26, (150, 120, 70), look.lamps, 8)


@still
def near_trees(key):
    """Close to the camera and out of focus."""
    now = hour_of(key)
    sheet = Layer(scale=1)
    rng = random.Random(4)
    for x0 in (-6, 326):
        for _ in range(26):
            a, far = rng.uniform(0, math.tau), rng.uniform(0, 22)
            c = mix((22, 54, 52), (70, 112, 84), rng.random())
            sheet.ellipse(x0 + far * math.cos(a), 246 + far * 0.8 * math.sin(a), 9, 8,
                          tuple(round(v * w / 255) for v, w in zip(c, now.light)))
    return sheet.flat(blur=2)


def air_traffic(image, t, look):
    """Birds by day; at night a plane, and twinkling stars."""
    if look.dark < 0.5:
        sheet = Layer((0, 0, W, 70), 3)
        for i in range(5):
            x, y = (t * 15 + 40 + i * 13) % 360 - 20, 9 + abs(i - 2) * 4 + 1.5 * math.sin(t + i)
            flap = 2.6 * math.sin(t * 9 + i * 1.3)
            sheet.line([(x - 4, y - flap), (x - 1.4, y - 0.5), (x, y), (x + 1.4, y - 0.5), (x + 4, y - flap)],
                       mix(look.middle, (30, 40, 70), 0.65), 1)
        sheet.onto(image)
        return
    x, y = 330 - t * 13, 14 + t * 0.7
    if t % 1.1 < 0.14:
        glow(image, x, y, 5, (255, 80, 70), 1)
    glow(image, x + 3, y, 1.6, (255, 255, 255), 1)
    for i in range(6):
        on = clamp(math.sin(t * (1.3 + i * 0.4) + i * 2))
        glow(image, (i * 67 + 24) % W, 8 + i * 23 % 60, 3.4, (170, 180, 220), on)


# -- the caretaker and the pigeon ------------------------------------------------------------------------------

STOP, WHIRL, LANDS, SHOO, UP, HEAD, SIT = 3.0, 5.4, 6.4, 7.3, 8.8, 10.0, 11.5
U = 4.4


def stomp(seconds):
    """(lift, squash): just before a new minute he jumps, and his landing turns the card."""
    left = 60 - seconds
    if left < 0.45:
        return 17 * math.sin((0.45 - left) / 0.45 * math.pi) ** 0.8, -0.06
    if left < 0.75:
        return 0, 0.16 * ease((0.75 - left) / 0.25)
    return 0, 0.2 * math.exp(-seconds * 6) * math.cos(seconds * 20)


def caretaker(t, seconds, look):
    """Clawd's pose, from his walk to the cog until the pigeon has won."""
    go, back = span(t, -2.2, STOP), span(t, SHOO, UP - 0.1)
    x = mix(46, 232, 1 - (1 - go) ** 1.35) - 66 * ease(back)
    pace = 0 if go >= 1 and not 0 < back < 1 else 1
    legs = tuple(v * pace for v in walk(x / 21, 0.9))
    stop = math.exp(-(t - STOP) * 5) * math.sin((t - STOP) * 13) if t > STOP else 0
    pour = ease(span(t, 3.4, 3.8)) * (1 - ease(span(t, 5.1, 5.4)))
    wave = ease(span(t, SHOO, SHOO + 0.2)) * (1 - ease(span(t, UP + 0.1, UP + 0.4)))
    glad = WHIRL < t < LANDS + 0.4
    thump = math.exp(-(t - HEAD) * 5) * math.cos((t - HEAD) * 16) if t > HEAD else 0
    sit = ease(span(t, SIT, SIT + 0.35))
    eyes, gaze = "open", (0.9, 0.1)
    if glad:
        eyes = "happy"
    elif t > HEAD + 0.05:
        eyes = "wide" if t < HEAD + 0.5 else "sleepy" if t > SIT - 0.35 else "open"
        gaze = (0, -1)
    elif t > UP:
        gaze = (mix(-1, 0, span(t, UP, HEAD)), -1)
    elif t > LANDS + 0.4:
        gaze = (-1.1, 0)
    elif t > STOP:
        gaze = (1.1, 0.3)
    lift, squash = stomp(seconds)
    bounce = 0.02 * math.sin(t * 2.2) + 0.03 * pace * math.sin(x / 21 * math.tau * 2)
    flutter = 1.4 * math.sin(t * 22) * wave
    left = (0.5 * wave, 0.3 + (3.4 + flutter) * wave + (2.2 if glad else 0) * ease(span(t, WHIRL, WHIRL + 0.2)))
    right = (0.2 + 0.9 * pour, 0.2 + 1.2 * pour + (3.0 - flutter) * wave)
    lean = 0.04 * pace * (1 if back == 0 else -1.6) + 0.09 * pour + 0.09 * stop
    man = Clawd(x, TOP, U, lift=lift, squash=squash + bounce + 0.17 * thump, tilt=lean, legs=legs,
                arms=(left, right), eyes=eyes, look=gaze,
                crouch=sit, blink=math.sin(span(t % 3.1, 1.9, 2.05) * math.pi), scale=3)
    light = mix((255, 252, 248), (222, 196, 190), look.dark)
    return solid(man, light, mix(light, (190, 128, 140), 0.42), mix(look.sun_colour, (255, 206, 144), look.lamps),
                 mix((164, 80, 62), (104, 46, 62), look.dark), way=look.way, strength=0.42), pour


def oil_can(image, t, man, pour, tone):
    """In his hand until the cog runs; then it stands beside it."""
    x, y = man.hand(1)
    down = ease(span(t, WHIRL + 0.9, WHIRL + 1.2))
    x, y, tilt = mix(x + 5, 252, down), mix(y - 2, TOP - 5.4, down), 0.5 * pour
    c, s = math.cos(tilt), math.sin(tilt)

    def p(px, py):
        return x + px * c - py * s, y + px * s + py * c
    sheet = Layer((x - 14, y - 16, x + 22, y + 12), 3)
    red, dark = (74, 112, 178), (36, 56, 104)
    sheet.line([p(-4, -2), p(-8, -1), p(-7.4, 4), p(-3, 4)], dark, 1.4)
    sheet.line([p(2, -4), p(9, -9), p(13, -9)], (150, 160, 184), 1.3)
    sheet.poly([p(-5, 6), p(5, 6), p(5, -1), p(2, -5), p(-2, -5), p(-5, -1)], red)
    sheet.poly([p(1, 6), p(5, 6), p(5, -1), p(2, -5), p(1, -5)], dark)
    sheet.line([p(-3.4, 4.6), p(-3.4, -0.4)], (170, 200, 240), 1)
    sheet.rect(*p(-1.4, -7.4), *p(1.4, -4.8), (210, 178, 110)) if not pour else sheet.poly([p(-1.4, -7),
                                                            p(1.4, -7), p(1.4, -4.8), p(-1.4, -4.8)], (210, 178,
                                                            110))
    sheet.shade(tone, tone)
    sheet.onto(image)
    tip = p(13, -8.6)
    drops = Layer((COG[0] - 20, 20, COG[0] + 20, COG[1] + 4), 3)
    for start in (3.9, 4.35, 4.8):
        age = t - start
        if 0 < age < 0.3:
            drops.ellipse(tip[0], tip[1] + 210 * age * age, 1.5, 2.1, (240, 190, 80))
            drops.ellipse(tip[0] - 0.4, tip[1] + 210 * age * age - 0.6, 0.5, 0.6, (255, 250, 220))
    drops.onto(image)


def pigeon(image, t, man, tone):
    """It comes, it sees, it sits down on his head."""
    if t < LANDS - 1.3:
        return
    perch = (104, TOP)
    crown = man.at(6, -0.05)
    fly, way = 0.0, 1
    if t < LANDS:
        u = ease_in(1 - span(t, LANDS - 1.3, LANDS)) ** 0.6
        x, y, fly = perch[0] - 130 * u, perch[1] - 66 * u - 7 * math.sin(math.pi * u), 1
    elif t < UP - 0.1:
        x, y = perch
        hop = span(t, SHOO + 0.5, SHOO + 0.8)
        x, y = x - 9 * ease(hop), y - 5 * math.sin(math.pi * hop)
        way = 1
    elif t < HEAD:
        u = ease(span(t, UP - 0.1, HEAD))
        x, y, fly = mix(perch[0] - 9, crown[0], u), mix(perch[1], crown[1], u) - 34 * math.sin(math.pi * u ** 0.8), 1
    else:
        x, y = crown
        way = 1 if t < 12.4 else -1
    peck = math.sin(span(t % 1.6, 0.9, 1.25) * math.pi) * (not fly)
    settle = 0.25 * math.exp(-(t - HEAD) * 5) * math.cos((t - HEAD) * 14) if t > HEAD else 0
    sheet = Layer((x - 20, y - 26, x + 20, y + 8), 4)
    grey, dark = (226, 230, 240), (128, 140, 176)                          # a pale one, to be seen at night too
    beat = math.sin(t * 30)
    if fly:                                                                 # the far wing
        sheet.poly([(x - 1, y - 9), (x - 9 * way, y - 10 - 11 * beat), (x - 7 * way, y - 6)], dark)
    else:
        for dx in (-1, 1.6):
            sheet.line([(x + dx, y - 3), (x + dx, y)], (226, 120, 90), 0.9)
    sheet.poly([(x - 4 * way, y - 9), (x - 13 * way, y - 5.4), (x - 12 * way, y - 3.4), (x - 3 * way, y - 4)], dark)
    ball(sheet, x, y - 6.4, 7.4 * (1 + settle), 5 * (1 - settle), grey, dark, 0.2)
    hx, hy = x + (5.6 + 1.4 * peck) * way, y - 12.4 * (1 - settle * 0.4) + 1.6 * peck
    sheet.line([(x + 4 * way, y - 8), (hx, hy + 1)], (92, 140, 142), 4.4)
    ball(sheet, hx, hy, 3.5, 3.4, (206, 214, 232), dark, 0.3)
    sheet.poly([(hx + 2.6 * way, hy - 0.8), (hx + 6.2 * way, hy + 0.8), (hx + 2.6 * way, hy + 1.5)], (236, 190, 110))
    sheet.ellipse(hx + 1.3 * way, hy - 0.6, 1.1, 1.1, (246, 150, 70))
    sheet.ellipse(hx + 1.4 * way, hy - 0.6, 0.6, 0.6, (24, 20, 30))
    if fly:
        sheet.poly([(x + 3 * way, y - 8), (x - 5 * way, y - 9 - 13 * beat), (x - 8 * way, y - 7 - 9 * beat),
                    (x - 5 * way, y - 5)], (246, 248, 252))
    else:
        sheet.poly([(x + 2 * way, y - 8.6), (x - 9 * way, y - 6), (x - 7 * way, y - 4), (x, y - 3.6)], (186, 196, 218))
        sheet.line([(x - 2 * way, y - 4.2), (x - 7 * way, y - 5.6)], dark, 0.9)
    sheet.shade(tone, mix(tone, (80, 80, 120), 0.3))
    sheet.rim(0.6 * way, -0.7, (255, 214, 150), 0.5)                         # the bulbs below
    sheet.onto(image)


def picture(t, length, now):
    """The film at t, with the clock at `now`."""
    start = now - datetime.timedelta(seconds=t)                               # one look for the whole film
    key = (start.hour * 60 + start.minute) // 10
    look = hour_of(key)
    seconds = now.second + now.microsecond / 1e6
    tone = mix(look.light, (255, 238, 214), 0.34 + 0.24 * look.dark)
    image = sky(key)
    put_clouds(image, look, t, key)
    air_traffic(image, t, look)
    put(image, city(key), 0, 0)
    whirl = 14 * ease(span(t, WHIRL, WHIRL + 1.3))
    cog(image, seconds, tone, whirl)
    put(image, case(key), BOARD[0] - 8, BOARD[1] - 8)
    put(image, date_plate(f"{now:%A} {now.day} {now:%B}", key), 52, 170)
    digits(image, now)
    marquee(image, t, look)
    man, pour = caretaker(t, seconds, look)
    shadow(image, man.x, TOP + 1, 28, 2.6, 0.5 - 0.02 * man.lift)
    man.onto(image)
    oil_can(image, t, man, pour, tone)
    pigeon(image, t, man, tone)
    traffic(image, t, look)
    put(image, near_trees(key), 0, 0)
    return image


def draw(t, length):
    return picture(t, length, datetime.datetime.now())
