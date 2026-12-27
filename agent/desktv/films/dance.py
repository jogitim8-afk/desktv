"""Night club: Clawd dances his routine; the freeze lasts a moment too long, and he falls
over exactly on the drop."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ..stage import (FULL, H, W, Layer, Light, clamp, ease, glow, gradient, mix, noise, put, shadow,
                     span, still)
from ._kit_c import Camera, Turned, add, dim, hop, onto_big, settle, spill, track, wash

LENGTH = 12.0                 # 24 beats at 120 a minute, six bars: it loops on the beat
WALL = (60, 24, 260, 136)     # the LED wall: 50 x 28 lamps of 4 pixels
FLOOR, GROUND = 152, 188      # where the floor starts, where he dances
U = 8.4
SPIN, FREEZE, SHAKE, DROP = 8.7, 12.0, 14.2, 16.0      # in beats

TEAL, PINK, VIOLET, BLUE, WHITE = (30, 226, 214), (255, 44, 160), (126, 84, 255), (36, 96, 255), (255, 244, 226)
BARS = ((TEAL, PINK), (PINK, VIOLET), (BLUE, TEAL), (BLUE, BLUE), (PINK, TEAL), (VIOLET, TEAL))
LAMPS = (74, 122, 198, 246)   # moving heads on the truss
STACKS = (24, 296)            # the speakers


# -- the room, painted once ---------------------------------------------------

@still
def room():
    big = gradient([(0, (58, 52, 88)), (0.6, (84, 74, 120)), (0.64, (84, 74, 120))], W * 2, H * 2)
    back = Layer((0, 0, W, FLOOR + 2), 4)
    for x in range(-6, W, 27):                                     # acoustic panels
        back.rect(x + 1, 16, x + 25, FLOOR, (74, 66, 108), 1)
        back.line([(x + 2, 17), (x + 2, FLOOR)], (112, 100, 150), 0.5)
        back.line([(x + 24.5, 17), (x + 24.5, FLOOR)], (38, 32, 62), 0.7)
        for y in range(26, FLOOR, 7):
            back.line([(x + 4, y), (x + 22, y)], (58, 50, 88), 0.8)
    x0, y0, x1, y1 = WALL
    back.rect(x0 - 5, y0 - 5, x1 + 5, y1 + 5, (30, 28, 44), 2)
    back.rect(x0 - 5, y0 - 5, x1 + 5, y0 - 4, (128, 124, 160))
    back.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, (10, 9, 18))
    for x in range(x0, x1, 4):                                     # the lamps, switched off
        for y in range(y0, y1, 4):
            back.ellipse(x + 2, y + 2, 1.3, 1.3, (34, 32, 52))
    back.poly([(48, FLOOR), (56, 142), (264, 142), (272, FLOOR)], (76, 70, 104))         # the riser
    back.poly([(56, 142), (59, 139), (261, 139), (264, 142)], (142, 134, 176))
    for x in range(64, 262, 16):
        back.line([(x, 143), (160 + (x - 160) * 1.04, FLOOR)], (50, 44, 74), 0.7)
    onto_big(back, big)
    big.paste(dance_floor(), (0, FLOOR * 2))
    truss(big)
    for x in STACKS:
        stack(big, x)
    return big


def dance_floor():
    """Black glass tiles in perspective, scuffed by a long night."""
    big = gradient([(0, (64, 60, 92)), (0.25, (44, 40, 66)), (1, (26, 24, 42))], W * 2, (H - FLOOR) * 2)
    seams, rows = Layer((0, FLOOR, W, H), 4), [FLOOR + 1.5]
    while rows[-1] < H:
        rows.append(rows[-1] + 3 + (rows[-1] - FLOOR) * 0.42)
    for y in rows:
        seams.line([(0, y), (W, y)], (14, 12, 26), 0.5 + (y - FLOOR) * 0.008)
        seams.line([(0, y + 0.8), (W, y + 0.8)], (96, 90, 130, 130), 0.4)
    for i in range(-16, 17):
        a, b = 160 + i * 19, 160 + i * 19 * 2.6
        seams.line([(a, FLOOR), (b, H)], (14, 12, 26), 0.7)
        seams.line([(a + 0.8, FLOOR), (b + 1.2, H)], (96, 90, 130, 110), 0.4)
    rng = random.Random(5)
    for _ in range(46):
        x, y = rng.uniform(0, W), rng.uniform(FLOOR + 6, H)
        seams.line([(x, y), (x + rng.uniform(-16, 16), y + rng.uniform(-2, 2))], (120, 114, 150, 70), 0.4)
    big.paste(seams.image.reduce(2), (0, 0), seams.image.reduce(2))
    return big


def truss(big):
    bar = Layer((0, 0, W, 26), 4)
    for y in (4, 15):
        bar.line([(0, y), (W, y)], (150, 146, 176), 2)
        bar.line([(0, y + 0.8), (W, y + 0.8)], (74, 70, 98), 0.8)
    for x in range(-8, W, 12):
        bar.line([(x, 4), (x + 6, 15)], (120, 116, 146), 1.1)
        bar.line([(x + 6, 15), (x + 12, 4)], (92, 88, 116), 1.1)
    for x in LAMPS:
        bar.rect(x - 6, 13, x + 6, 19, (44, 42, 62), 1)
        bar.line([(x - 5, 14), (x + 5, 14)], (140, 134, 170), 0.6)
    onto_big(bar, big)


def stack(big, x):
    """Two bass bins with a horn on top, turned a little towards the middle."""
    side = 1 if x < W / 2 else -1
    box = Layer((x - 50, 36, x + 50, 176), 4)
    out, front, deep = x - side * 32, x + side * 24, x + side * 35
    box.poly([(front, 44), (deep, 48), (deep, 158), (front, 168)], (40, 36, 58))
    for top, low in ((44, 68), (69, 118), (119, 168)):
        box.rect(out, top, front, low - 0.8, (80, 76, 102), 2)
        box.rect(out + side * 1.6, top + 1.6, front - side * 1.6, low - 2.4, (56, 52, 76), 1.5)
        box.line([(out, top + 0.6), (front, top + 0.6)], (150, 146, 178), 0.7)
        for cx in (front - side * 3.4,):
            for cy in (top + 3.6, low - 4.4):
                box.ellipse(cx, cy, 1.5, 1.5, (168, 164, 190))
                box.ellipse(cx + 0.3, cy + 0.3, 0.8, 0.8, (60, 56, 80))
    box.rect(x - 22, 48, x + 16, 63, (24, 22, 36), 3)                         # the horn
    for i in range(5):
        box.rect(x - 20 + i * 2.6, 49 + i * 1.3, x + 14 - i * 2.6, 62 - i * 1.3, mix((40, 38, 56), (10, 9, 18), i / 4), 2)
    box.rect(x - 8, 114.4, x + 2, 116.4, (196, 190, 210), 0.6)                  # maker's plate
    rng = random.Random(x)
    for _ in range(26):                                                      # knocks and scratches
        px, py = x + rng.uniform(-24, 20), rng.uniform(46, 166)
        box.line([(px, py), (px + rng.uniform(-3, 3), py + rng.uniform(-1.4, 1.4))], (112, 108, 136, 200), 0.4)
    onto_big(box, big)


@functools.lru_cache(maxsize=40)
def cone(radius, push):
    """A bass speaker; push 0..6 is how far the cone stands out."""
    out = push / 6
    r = radius
    sheet = Layer((-r - 2, -r - 2, r + 2, r + 2), 3)
    sheet.ellipse(0, 0, r, r, (128, 124, 152))
    sheet.ellipse(0.4, 0.5, r * 0.95, r * 0.95, (52, 48, 70))
    for i in range(8):
        a = (i + 0.5) / 8 * math.tau
        sheet.ellipse(math.cos(a) * r * 0.93, math.sin(a) * r * 0.93, r * 0.035, r * 0.035, (190, 186, 210))
    sheet.ellipse(0, 0, r * 0.86, r * 0.86, (24, 22, 34))
    sheet.ring(0, 0, r * 0.82, r * 0.82, mix((70, 66, 92), (120, 116, 150), out), r * 0.05, 190, 330)
    size = r * (0.70 + 0.05 * out)
    for i in range(12):                                                      # paper cone, lit from above
        v = i / 11
        sheet.ellipse(0, r * 0.05 * out * v, size * (1 - 0.55 * v), size * (1 - 0.55 * v),
                      mix((88, 84, 108), (34 + 26 * out, 32 + 24 * out, 50 + 30 * out), v))
    cap = r * (0.27 + 0.05 * out)
    cy = r * 0.07 * out
    sheet.ellipse(0, cy + r * 0.03, cap * 1.1, cap * 1.1, (20, 18, 30))
    for i in range(8):
        v = i / 7
        sheet.ellipse(-cap * 0.22 * v, cy - cap * 0.28 * v, cap * (1 - 0.72 * v), cap * (1 - 0.72 * v),
                      mix((62, 58, 82), (190, 184, 214), v * (0.6 + 0.4 * out)))
    return sheet.flat()


# -- the LED wall ----------------------------------------------------------------

COLS, ROWS = 50, 28
DIGITS = {3: ("ooo", "..o", "ooo", "..o", "ooo"), 2: ("ooo", "..o", "ooo", "o..", "ooo"),
          1: (".o.", "oo.", ".o.", ".o.", "ooo")}


@still
def lamp_mask():
    """One round lamp per cell, at twice the screen size."""
    dot = Layer((0, 0, 4, 4), 8)
    dot.rect(0, 0, 4, 4, (46, 46, 46))
    dot.ellipse(2, 2, 1.65, 1.65, (255, 255, 255))
    cell = dot.image.convert("RGB").reduce(4)
    out = Image.new("RGB", (COLS * 8, ROWS * 8))
    for x in range(COLS):
        for y in range(ROWS):
            out.paste(cell, (x * 8, y * 8))
    return out


def tiny_pet(d, x, y, colour, step):
    """The official shape in lamps: 12 x 8 body, stub arms, four legs."""
    d.rectangle((x, y, x + 9, y + 6), colour)
    d.rectangle((x - 2, y + 3 - step, x - 1, y + 4 - step), colour)
    d.rectangle((x + 10, y + 2 + step, x + 11, y + 3 + step), colour)
    for i, leg in enumerate((0, 2, 7, 9)):
        d.rectangle((x + leg, y + 7, x + leg, y + 8 - (i + step) % 2), colour)
    for eye in (2, 7):
        d.rectangle((x + eye, y + 2, x + eye, y + 3), (0, 0, 0))


def pattern(b):
    """What the wall shows at this beat, one pixel per lamp."""
    small = Image.new("RGB", (COLS, ROWS))
    d = ImageDraw.Draw(small)
    left, right = BARS[int(b) // 4 % 6]
    bar, now, kick = int(b) // 4 % 6, b % 1, math.exp(-3 * (b % 1))
    if bar == 0:                                          # diamonds that run outwards
        for i in range(9, -1, -1):
            r = (i + now) * 4
            on = 0.75 * kick + 0.25 if i % 4 == int(b) % 4 else 0.10
            colour = tuple(round(c * on) for c in mix(left, right, i / 9))
            d.polygon([(25 - r, 14), (25, 14 - r), (25 + r, 14), (25, 14 + r)], colour)
    elif bar == 1:                                        # a wave that follows his arms
        for x in range(COLS):
            high = 5 + 9 * swell(b, x / COLS * 1.2 - 0.1) + 2 * math.sin(x * 0.9 + b * 3)
            for k in range(int(high)):
                colour = tuple(round(c * (0.25 + 0.6 * k / high)) for c in mix(left, right, x / COLS))
                d.point([(x, 14 + k), (x, 13 - k)], colour)
    elif bar == 2:                                        # a pinwheel that speeds up with his spin
        turn = 5 * ease(span(b, SPIN, 10.6)) + b * 0.1
        for i in range(10):
            a = turn + i * math.tau / 10
            colour = tuple(round(c * (0.62 if i % 2 else 0.10)) for c in (left if i % 4 == 1 else right))
            d.polygon([(25, 14), (25 + 40 * math.cos(a), 14 + 40 * math.sin(a)),
                       (25 + 40 * math.cos(a + 0.63), 14 + 40 * math.sin(a + 0.63))], colour)
    elif bar == 3:                                        # it counts down to the drop
        count = 16 - int(b)
        if count in DIGITS:
            on = 0.35 + 0.65 * kick
            for y, row in enumerate(DIGITS[count]):
                for x, lamp in enumerate(row):
                    if lamp == "o":
                        d.rectangle((3 + x * 5, 2 + y * 5, 7 + x * 5, 6 + y * 5),
                                    tuple(round(c * on) for c in (120, 150, 255)))
    elif bar == 4:                                        # the drop: rays and rings
        for i in range(18):
            a = i * math.tau / 18 + b * 0.4
            if (i + int(b * 2)) % 3:
                colour = tuple(round(c * (0.25 + 0.5 * kick)) for c in (left, right, VIOLET)[i % 3])
                d.polygon([(25, 14), (25 + 40 * math.cos(a), 14 + 40 * math.sin(a)),
                           (25 + 40 * math.cos(a + 0.2), 14 + 40 * math.sin(a + 0.2))], colour)
        r = now * 34
        d.ellipse((25 - r, 14 - r, 25 + r, 14 + r), outline=WHITE, width=2)
    else:                                                 # small Clawds dance along
        d.rectangle((0, 0, COLS, ROWS), (16, 10, 40))
        for row in range(3):
            for i in range(-1, 4):
                x = i * 16 + round(b * 2) % 16 + row * 8 - 8
                colour = tuple(round(c * (0.4 + 0.35 * kick)) for c in (left if (row + i) % 2 else right))
                tiny_pet(d, x, 1 + row * 9 - (int(b * 2) + i) % 2, colour, int(b * 2) % 2)
    return small


def wall(image, camera, small):
    x0, y0, x1, y1 = WALL
    size = round((x1 - x0) * camera.zoom), round((y1 - y0) * camera.zoom)
    lamps = ImageChops.multiply(small.resize((COLS * 8, ROWS * 8), Image.NEAREST), lamp_mask())
    x, y = camera.at(x0, y0)
    add(image, lamps.reduce(2) if camera.zoom == 1 else lamps.resize(size, Image.BILINEAR), x, y)
    mist = small.resize((COLS + 16, ROWS + 16), Image.BILINEAR)
    halo = Image.new("RGB", (COLS + 30, ROWS + 30))
    halo.paste(mist, (7, 7))
    halo = halo.filter(ImageFilter.GaussianBlur(4)).resize((size[0] * 80 // 50, size[1] * 58 // 28), Image.BILINEAR)
    add(image, dim(halo, 0.34), x - size[0] * 15 / 50, y - size[1] * 15 / 28)


# -- light in the haze ---------------------------------------------------------------

@still
def haze():
    """Clouds for the beams to shine through, twice as wide as the screen and it repeats."""
    rng = random.Random(3)
    sheet = Image.new("L", (W, H // 2), 120)
    d = ImageDraw.Draw(sheet)
    for _ in range(150):
        x, y, r = rng.uniform(0, W), rng.uniform(0, 120), rng.uniform(5, 20)
        for shift in (-W, 0, W):
            d.ellipse((x + shift - r * 2, y - r * 0.7, x + shift + r * 2, y + r * 0.7), rng.randint(70, 255))
    return Image.merge("RGB", [sheet.filter(ImageFilter.GaussianBlur(7))] * 3)


def swing(b, i):
    """Where lamp i points: x on the floor."""
    if b >= DROP and b < 20:                               # fanned out and pumping
        return 160 + (i - 1.5) * (120 + 60 * math.exp(-2 * (b % 1)))
    return LAMPS[i] + math.sin(b * math.pi / 4 + i * 1.7) * 74


def beams(image, b, camera, t):
    """Cones of light, drawn at half size and softened."""
    left, right = BARS[int(b) // 4 % 6]
    total = Image.new("RGB", (W // 2, H // 2))
    for i, x in enumerate(LAMPS):
        colour = left if i % 2 == 0 else right
        aim, power = swing(b, i), 0.34 + 0.3 * math.exp(-4 * (b % 1))
        if FREEZE <= b < DROP:
            if i % 2:
                continue
            aim, power = 158, 0.30
            colour = WHITE
        one = Image.new("RGB", total.size)
        d = ImageDraw.Draw(one)
        for wide, bright in ((26, 0.30), (17, 0.55), (8, 0.85)):
            top, low = camera.at(x, 20), camera.at(aim, 200)
            half = wide * camera.zoom
            d.polygon([((top[0] - 2) / 2, top[1] / 2), ((top[0] + 2) / 2, top[1] / 2),
                       ((low[0] + half) / 2, low[1] / 2), ((low[0] - half) / 2, low[1] / 2)],
                      tuple(round(c * bright * power) for c in colour))
        total = ImageChops.add(total, one)
    fade = gradient([(0, (255, 255, 255)), (0.45, (150, 150, 150)), (0.86, (60, 60, 60)), (1, (0, 0, 0))],
                    W // 2, H // 2)
    offset = int(t / LENGTH * W) % W
    clouds = Image.new("RGB", total.size)
    for shift in (0, W):
        clouds.paste(haze(), (shift - offset, 0))
    total = ImageChops.multiply(ImageChops.multiply(total.filter(ImageFilter.GaussianBlur(1.6)), fade), clouds)
    add(image, total.resize((W, H), Image.BILINEAR))
    for i, x in enumerate(LAMPS):
        colour = left if i % 2 == 0 else right
        if FREEZE <= b < DROP:
            colour = WHITE if i % 2 == 0 else (20, 20, 40)
        px, py = camera.at(x, 20)
        glow(image, px, py, 26 * camera.zoom, colour, 0.8)
        glow(image, px, py, 6 * camera.zoom, WHITE, 1.0)


# -- the wet floor ----------------------------------------------------------------

@still
def wet():
    """How much each spot of the floor mirrors: puddles, and less towards us."""
    rng = random.Random(12)
    mask = Image.new("L", (W, H - FLOOR), 120)
    d = ImageDraw.Draw(mask)
    for _ in range(60):
        x, y = rng.uniform(0, W), rng.uniform(0, H - FLOOR)
        r = 4 + y * 0.28
        d.ellipse((x - r * 2.6, y - r * 0.5, x + r * 2.6, y + r * 0.5), rng.choice((70, 90, 170, 215)))
    return mask.filter(ImageFilter.GaussianBlur(2.2))


def mirror_room(image, camera):
    """The lights of the room, smeared downwards in the floor."""
    edge = round(camera.at(0, FLOOR)[1])
    high = H - edge
    seen = image.crop((0, edge - high, W, edge)).transpose(Image.FLIP_TOP_BOTTOM)
    near = seen.filter(ImageFilter.GaussianBlur(1.2))
    far = seen.resize((W // 10, high // 14)).resize((W, high), Image.BICUBIC)
    deep = gradient([(0, (0, 0, 0)), (0.5, (255, 255, 255)), (1, (255, 255, 255))], W, high).getchannel(0)
    seen = Image.composite(far, near, deep)
    gloss = wet().resize((W, high), Image.BILINEAR)
    seen = ImageChops.multiply(seen, Image.merge("RGB", [gloss] * 3))
    add(image, seen, 0, edge)


def mirror_clawd(image, sheet, ground, t):
    """Clawd upside down in the floor: fainter and more broken up the farther from his feet."""
    sprite = sheet.flat().transpose(Image.FLIP_TOP_BOTTOM)
    top = round(2 * ground - sheet.y - sprite.height)
    sprite = sprite.crop((0, max(0, ground - top), *sprite.size))
    top = max(top, ground)
    fade = gradient([(0, (165, 165, 165)), (0.6, (90, 90, 90)), (1, (40, 40, 40))], *sprite.size)
    sprite.putalpha(ImageChops.multiply(sprite.getchannel("A"), fade.getchannel(0)))
    for y in range(0, min(sprite.height, H - top), 2):
        shift = round(math.sin(y * 0.55 + t * 5) * (0.4 + y * 0.03))
        put(image, sprite.crop((0, y, sprite.width, y + 2)), sheet.x + shift, top + y)


# -- the dance -----------------------------------------------------------------------

def swell(b, place):
    """The arm wave of bar two: 1 where it passes, place 0 = left hand, 1 = right hand."""
    u = (b - 4) % 4
    at = mix(-0.5, 1.5, u / 2) if u < 2 else mix(1.5, -0.5, (u - 2) / 2)
    return math.cos(clamp((at - place) * 1.5, -1, 1) * math.pi / 2) ** 2


HIGH, UP, OUT, LOW, IN = (0.2, 6.0), (0.4, 2.5), (0.9, 0.3), (0.2, -1.6), (-0.8, 0.0)
FLAT, LEFT, RIGHT = (0, 0, 0, 0), (1.2, 0.5, 0, 0), (0, 0, 0.5, 1.2)
# beat: (x, tilt, yaw, squash, arms, legs, look)
STEPS = [
    (-1, (22, 0.10, 0.30, 0.04, (LOW, UP), LEFT, (0.6, 0))),
    (0, (-24, -0.10, -0.35, 0.06, (UP, LOW), RIGHT, (-0.6, 0))),
    (1, (24, 0.10, 0.35, 0.06, (LOW, UP), LEFT, (0.6, 0))),
    (2, (-24, -0.12, -0.35, 0.06, (UP, OUT), RIGHT, (-0.6, 0))),
    (3, (14, 0.10, 0.35, 0.06, (OUT, UP), LEFT, (0.6, 0))),
    (4, (0, 0, 0, 0, (OUT, OUT), FLAT, (0, 0))),
    (8, (0, 0.10, 0.75, 0.20, (IN, IN), FLAT, (0.8, 0.3))),                  # winds up
    (8.7, (0, -0.05, 0.75, -0.08, (IN, IN), FLAT, (0, 0))),
    (11, (0, 0, 0, 0.14, (OUT, OUT), FLAT, (0, 0))),                         # and stands
    (11.5, (-22, -0.16, -0.2, 0.10, (UP, UP), (0, 0, 0.6, 1.4), (0.6, 0.4))),
    (12, (22, 0, 0, 0, ((0.3, 1.0), (0.6, 6.0)), (0.6, 0, 0.9, 0), (0, 0))),
    (15.9, (26, 0, 0, 0.0, (UP, UP), FLAT, (0, 0))),
    (16, (26, 0, 0, 0.24, ((0.9, 0.0), (0.9, 0.0)), FLAT, (0, 0))),
    (17, (-10, -0.10, -0.25, 0.10, (HIGH, HIGH), RIGHT, (0, -0.4))),
    (18, (12, 0.10, 0.25, 0.10, (HIGH, HIGH), LEFT, (0, -0.4))),
    (19, (0, 0, 0, 0.12, (HIGH, HIGH), FLAT, (0, -0.4))),
    (20, (10, 0.06, 0.45, 0.05, (LOW, UP), RIGHT, (0.6, 0))),
    (21, (24, -0.06, 0.45, 0.05, (UP, LOW), LEFT, (0.6, 0))),
    (22, (4, 0.06, -0.45, 0.05, (LOW, UP), RIGHT, (-0.6, 0))),
    (23, (22, 0.10, 0.30, 0.04, (LOW, UP), LEFT, (0.6, 0))),
    (24, (-24, -0.10, -0.35, 0.06, (UP, LOW), RIGHT, (-0.6, 0))),
]
HOPS = [(i - 0.45, i - 0.02, 7) for i in (1, 2, 3, 21, 22, 23, 24)] + [
    (8.62, 9.9, 20), (11.55, 11.98, 10), (15.55, 15.97, 14),
    (16.45, 16.97, 24), (17.45, 17.97, 26), (18.45, 18.97, 28), (19.5, 19.97, 14)]


def tumble(b):
    """Over onto one hand, held there, then the rest of the way round, slowly and then fast."""
    held = math.pi - 0.88
    if b < 14.9:
        up = span(b, 11.6, 12)
        return held * up ** 1.6 + 0.14 * math.sin(9 * max(0, b - 12)) * math.exp(-4 * max(0, b - 12))
    return mix(held, math.tau, span(b, 14.9, 15.95) ** 2.7)


def pose(b):
    """Everything about his body at this beat."""
    x, tilt, yaw, squash, arms, legs, look = track(b, STEPS, 0.45)
    lift = sum(high * hop(b, start, end) for start, end, high in HOPS)
    kick = math.exp(-6 * (b % 1)) - 0.45 * math.exp(-2 * (b % 1))
    if not FREEZE - 0.5 < b < DROP:
        squash += 0.09 * kick
    if 4 <= b < 8:                                         # the wave runs through all of him
        a, m, z = swell(b, 0), swell(b, 0.5), swell(b, 1)
        arms = ((0.4 + 0.5 * a, -0.6 + 4.2 * a), (0.4 + 0.5 * z, -0.6 + 4.2 * z))
        tilt += 0.10 * (a - z)
        squash -= 0.12 * m
        x += 9 * (z - a)
        look = (0.9 * (z - a), -0.5 * m)
        legs = (0.8 * z, 0, 0, 0.8 * a)
    if SPIN <= b < 11:
        yaw = 0.75 + (4 * -0.75) * (1 - (1 - span(b, SPIN, 10.9)) ** 2.2)
        squash -= 0.05 * hop(b, SPIN, 10.6)
    if 11.6 < b < DROP:
        tilt += tumble(b)
    if SHAKE < b < 15.4:                                   # his arm gives in
        tilt += 0.05 * math.sin(b * 21) * span(b, SHAKE, 15)
        legs = tuple(leg + 0.35 * math.sin(b * 23 + i * 2) for i, leg in enumerate(legs))
    tilt += 0.02 * math.sin(b * math.pi / 2)
    return x, lift, tilt, yaw, squash, arms, legs, look


def eyes(b):
    if FREEZE <= b < SHAKE:
        return ("happy", "open") if 12.9 < b < 13.6 else "open"
    if SHAKE <= b < 16.3:
        return "wide"
    if SPIN - 0.7 < b < 10.9:
        return "closed" if b > SPIN else "open"
    return "happy" if b >= 16.3 or 2 <= b < 4 or 5 < b < 7 else "open"


def dancer(b, camera):
    x, lift, tilt, yaw, squash, arms, legs, look = pose(b)
    gx, gy = camera.at(160 + x, GROUND)
    u = U * camera.zoom
    how = dict(squash=squash, tilt=tilt, yaw=yaw, arms=arms, look=look, eyes=eyes(b),
               legs=tuple(max(0, leg) for leg in legs), blink=1 if 7.4 < b < 7.65 else 0)
    under = Turned(0, 0, 1, scale=1, **how).lowest() * u
    return Turned(gx, gy, u, lift=lift * camera.zoom + under, **how), gx, gy


def paint_dancer(image, b, camera, t):
    clawd, gx, gy = dancer(b, camera)
    left, right = BARS[int(b) // 4 % 6]
    calm = FREEZE <= b < DROP
    settle(clawd.layer)
    if calm:
        clawd.layer.shade((255, 246, 236), (150, 140, 170))
        spill(clawd.layer, gx - 6, gy - 118, 96, (236, 236, 255), 0.42)
        clawd.layer.rim(1, 2, WHITE, 0.7, 0.5)
    else:
        clawd.light(top=(255, 255, 255), bottom=(216, 196, 212))
        wash(clawd.layer, mix((255, 255, 255), left, 0.16), mix((255, 255, 255), right, 0.16))
        for i, colour in ((0, left), (3, right)):          # a beam sweeps over his body
            spill(clawd.layer, swing(b, i), gy - 62, 54, colour, 0.8)
        spill(clawd.layer, gx - 22, gy - 92, 60, (255, 236, 214), 0.34)
        clawd.layer.rim(2.0, 0.6, left, 0.95, 0.6)
        clawd.layer.rim(-2.0, 0.6, right, 0.95, 0.6)
    ground = round(gy)
    shadow(image, gx, gy + 1, 50 * camera.zoom, 6 * camera.zoom, 0.5 - clawd.lift / 120)
    mirror_clawd(image, clawd.layer, ground, t)
    if SPIN < b < 10.4:                                    # the turn is faster than the eye
        dancer(b - 0.07, camera)[0].onto(image, alpha=0.45)
    clawd.onto(image)


def confetti(image, b):
    """Two cannons on the drop; the paper turns as it falls."""
    since = (b - DROP) / 2
    if not 0 < since < 3.6:
        return
    rng, sheet = random.Random(9), Layer(FULL, 2)
    for i in range(54):
        side = -1 if i % 2 else 1
        start, up = rng.uniform(60, 290), rng.uniform(120, 330)
        slow = (1 - math.exp(-2.6 * since)) / 2.6              # the air stops it, then it floats
        x = 160 - side * 172 + side * start * slow * 1.6 + 7 * math.sin(since * 3 + i)
        y = 186 - up * slow * 1.8 + rng.uniform(34, 62) * since
        turn, flat = since * rng.uniform(3, 7) + i, math.cos(since * rng.uniform(5, 10) + i)
        colour = rng.choice((TEAL, PINK, VIOLET, (255, 206, 90), WHITE))
        dx, dy = math.cos(turn) * 2.8, math.sin(turn) * 2.8
        nx, ny = -dy * 0.6 * flat, dx * 0.6 * flat
        fade = round(255 * clamp((3.6 - since) * 2.5))
        sheet.poly([(x - dx - nx, y - dy - ny), (x + dx - nx, y + dy - ny), (x + dx + nx, y + dy + ny),
                    (x - dx + nx, y - dy + ny)], mix((30, 20, 60), colour, 0.62 + 0.38 * abs(flat)) + (fade,))
    sheet.onto(image)


# -- in front ---------------------------------------------------------------------------

def crowd(image, b, camera):
    """Heads, hands and a phone, close to us and out of focus."""
    party = 1 if b < FREEZE or b >= DROP else 0
    wild = ease(span(b, DROP - 0.1, DROP + 0.3)) * (1 - ease(span(b, 19.7, 20.5)))      # hands up
    down = (camera.zoom - 1) * 60
    sheet = Layer((0, 150, W, H), 1)
    dark = (15, 11, 30)
    people = ((-2, 19, 0), (40, 16, 1), (82, 14, 2), (122, 12, 0), (212, 12, 1), (240, 15, 2), (302, 19, 0))
    for i, (x, r, hair) in enumerate(people):
        beat = b % 1 if DROP <= b < 20 else (b + i % 2) % 2
        up = party * mix(4, 9, wild) * abs(math.sin(beat * math.pi)) + 1.5 * math.sin(b * math.pi / 6 + i)
        x += 3 * math.sin(b * math.pi / 2 + i) * party
        y = H - r * 0.72 - up + down
        sheet.ellipse(x, y, r * 0.80, r, dark)
        sheet.ellipse(x, y + r * 2.3, r * 2.0, r * 1.5, dark)
        if hair == 1:
            sheet.ellipse(x + r * 0.2, y - r * 1.1, r * 0.42, r * 0.38, dark)
        if hair == 2:
            sheet.poly([(x + r * 0.5, y - r * 0.62), (x + r * 1.5, y - r * 0.5), (x + r * 1.5, y - r * 0.36),
                        (x + r * 0.5, y - r * 0.3)], dark)
        for side in (-1, 1):                                    # hands in the air
            high = party if (i, side) in ((1, 1), (6, -1)) else wild
            if high:
                wave = math.sin(b * math.pi + i * 1.3) * 4
                hx = x + side * r * 1.5 + wave
                hy = y - r * mix(-3.2, 1.5 + (i * 7 % 5) * 0.14, high)
                sheet.line([(x + side * r * 1.5, y + r * 1.4), (hx, hy)], dark, r * 0.38)
                sheet.ellipse(hx, hy - 1, r * 0.28, r * 0.32, dark)
                for f in (-1, 0, 1):
                    sheet.line([(hx, hy), (hx + f * r * 0.2, hy - r * 0.62)], dark, r * 0.13)
    left, right = BARS[int(b) // 4 % 6]
    sheet.rim(1, 2.6, mix(left, right, 0.5) if party else (90, 100, 160), 0.75, 1)
    sheet.onto(image, blur=1.3)


def phone(image, b, camera):
    """Somebody films him; the little screen shows this very picture."""
    x = 276 + math.sin(b * math.pi / 4) * 2
    y = 186 + (camera.zoom - 1) * 50 + math.sin(b * math.pi / 2) * 1.5
    film = image.crop((70, 66, 250, 202)).resize((34, 25), Image.BILINEAR)
    sheet = Layer((x - 24, y - 18, x + 26, y + 56), 2)
    dark = (15, 11, 30)
    sheet.line([(x + 10, y + 56), (x + 12, y + 12)], dark, 9)
    sheet.rect(x - 20, y - 15, x + 20, y + 15, (34, 30, 50), 3)
    sheet.rect(x - 18, y - 13.5, x + 18, y + 13.5, (8, 8, 14), 2)
    for i in range(4):
        sheet.rect(x + 14, y - 7 + i * 6, x + 23, y - 3 + i * 6, dark, 2)
    sheet.onto(image, blur=0.7)
    image.paste(film, (round(x) - 17, round(y) - 12))
    glow(image, x, y, 34, (50, 60, 90), 0.5)


def shock(image, b, camera):
    """The ring of light that runs over the floor from the drop."""
    u = span(b, DROP, DROP + 1.4)
    if not 0 < u < 1:
        return
    x, y = camera.at(172, GROUND)
    sheet = Layer((0, FLOOR, W, H))
    for k, colour in ((0, WHITE), (0.12, TEAL), (0.22, PINK)):
        v = clamp(u - k)
        if v:
            sheet.ring(x, y, 30 + v * 190, 6 + v * 46, colour + (round(230 * (1 - v) ** 1.6),), 3 - 2 * v)
    sheet.onto(image, blur=0.8)
    glow(image, x, y, 150, WHITE, 0.7 * (1 - u) ** 2, 40)


def sparkle(image, b):
    """Confetti-like specks of light in the haze while everybody holds their breath."""
    on = span(b, 12.1, 12.6) * (1 - span(b, 15.8, 16))
    for i in range(16):
        x = (i * 83 + b * 5) % (W + 20) - 10
        y = 26 + i * 47 % 120 + 4 * noise(b * 0.3, i)
        glow(image, x, y, 5, (110, 130, 210), on * (0.35 + 0.35 * math.sin(b * 1.5 + i * 2)))


def shot(b):
    """Wide for the dance, close for the freeze with a slow push in."""
    if FREEZE <= b < DROP:
        return Camera(164, 128, mix(1.18, 1.32, ease(span(b, FREEZE, DROP))))
    return Camera()


@functools.lru_cache(maxsize=1)
def room_from(x, y, zoom):
    return Camera(x, y, zoom).see(room())


def draw(t, length):
    b = t * 2 % 24
    camera = shot(b)
    calm = FREEZE <= b < DROP
    image = room_from(camera.x, camera.y, camera.zoom).copy()
    push = 0 if calm else round(6 * math.exp(-5 * (b % 1)))
    for x in STACKS:
        for y in (93.5, 143.5):
            sprite = cone(round(20 * camera.zoom), push)
            cx, cy = camera.at(x - 4, y)
            put(image, sprite, cx - sprite.width / 2, cy - sprite.height / 2)
    left, right = BARS[int(b) // 4 % 6]
    beat = 0.75 + 0.45 * math.exp(-4 * (b % 1))
    light = Light((44, 46, 84) if calm else (74, 66, 112))
    if calm:
        light.lamp(*camera.at(160, GROUND), 120, (190, 180, 170), 1, 60)
    else:
        light.lamp(10, 90, 170, left, 0.62 * beat).lamp(310, 90, 170, right, 0.62 * beat)
        light.lamp(160, GROUND, 130, (150, 130, 150), 0.8, 50)
    image = light.on(image)
    wall(image, camera, pattern(b))
    beams(image, b, camera, t)
    mirror_room(image, camera)
    if calm:
        sparkle(image, b)
    shock(image, b, camera)
    paint_dancer(image, b, camera, t)
    confetti(image, b)
    crowd(image, b, camera)
    phone(image, b, camera)
    return image
