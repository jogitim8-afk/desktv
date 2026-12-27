"""Night at the lake: an owl wakes Clawd up. He looks round and sees nobody, and soon two are asleep."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageFilter

from ..clawd import Clawd
from ..stage import (FULL, H, W, Layer, Light, clamp, ease, fill_down, glow, gradient, grain, mix, noise,
                     put, ridge, shadow, span, spring, still)

GROUND = 206
FIRE = (262, 196)
MOON = (232, 44)
HOOT, CLOSE, OPEN, SHUT, WIDE = 5.0, 5.9, 6.4, 9.0, 9.9   # the call, the close-up with one eye open, back
FLY, LAND = 10.4, 11.9             # the owl comes over
PERCH = (32, 47)
LENGTH = 17.0


@still
def backdrop():
    image = gradient([(0, (13, 17, 48)), (0.35, (28, 36, 88)), (0.62, (66, 66, 128)),
                      (0.72, (112, 92, 146)), (1, (112, 92, 146))])
    rng = random.Random(11)
    milky = Layer(scale=1)                        # the milky way, a soft slanted band
    for _ in range(420):
        u, v = rng.uniform(-0.1, 1.1), rng.gauss(0, 15)
        milky.ellipse(20 + u * 250, 118 - u * 130 + v, 4, 4, (120, 130, 210, 9 + int(14 * rng.random())))
    milky.onto(image, blur=7)
    stars = Layer()
    for _ in range(150):
        x, y = rng.uniform(0, W), rng.uniform(0, 128)
        size, c = rng.choice((0.4, 0.5, 0.5, 0.7)), rng.randint(130, 235)
        stars.ellipse(x, y, size, size, (c, c, min(255, c + 25), 255 - int(y)))
    stars.onto(image)
    glow(image, *MOON, 128, (62, 62, 84), 0.9)
    glow(image, *MOON, 58, (112, 104, 96), 0.7)
    moon = Layer((MOON[0] - 24, MOON[1] - 24, MOON[0] + 24, MOON[1] + 24), 4)
    moon.ellipse(*MOON, 19, 19, (250, 240, 208))
    for dx, dy, r in ((-6, -5, 4.5), (5, 3, 5.5), (-4, 8, 3), (8, -8, 2.5), (-11, 3, 2.2), (2, -12, 1.8)):
        moon.ellipse(MOON[0] + dx, MOON[1] + dy, r, r, (226, 212, 184))
        moon.ellipse(MOON[0] + dx + 0.6, MOON[1] + dy + 0.6, r * 0.8, r * 0.8, (236, 224, 196))
    moon.rim(-3, -2, (206, 190, 178), 0.6, 2)
    moon.onto(image)
    # Mountains, each range nearer and darker, with mist between them.
    far = Layer()
    peaks = ridge(17, 152, 60, 3, 0.62)
    fill_down(far, peaks, (86, 84, 140))
    far.onto(image)
    snow = Layer()
    for x, y in peaks:
        if y < 112:
            snow.poly([(x - 2, y), (x + 2, y), (x + 1 + rng.uniform(-3, 3), y + rng.uniform(4, 14))],
                      (150, 150, 200, 190))
    snow.onto(image)
    mist = Layer(scale=1)
    mist.rect(0, 134, W, 156, (150, 140, 190, 90))
    mist.onto(image, blur=8)
    near = Layer()
    fill_down(near, ridge(9, 158, 34, 3, 0.55), (52, 54, 104))
    near.onto(image)
    # The lake mirrors the sky and the moon.
    lake = gradient([(0, (92, 82, 142)), (1, (30, 38, 84))], W, 40)
    image.paste(lake, (0, 154))
    shine = Layer()
    for i in range(16):
        y = 156 + i * 1.6
        half = 5 + i * 0.9 + rng.uniform(-3, 5)
        x = MOON[0] - 20 + rng.uniform(-5, 5)
        shine.line([(x - half, y), (x + half, y)], (236, 226, 214, 150 - i * 6), 0.8)
    shine.onto(image, blur=0.5)
    for depth, (seed, base, tall, colour) in enumerate(((3, 160, 20, (36, 44, 88)),
                                                        (4, 170, 32, (24, 32, 66)))):
        trees = Layer()
        pine_rng = random.Random(seed)
        x = -6.0
        while x < W + 8:
            middle = abs(x - (175 if depth else 160)) / 160       # a clearing with a view of the lake
            if middle > (0.42 if depth else 0.2):
                pine(trees, x, base + pine_rng.uniform(-1, 3),
                     tall * pine_rng.uniform(0.7, 1.25) * (0.7 + middle * 0.8), colour, pine_rng)
            x += pine_rng.uniform(4, 9) * (1 + depth * 0.4)
        fill_down(trees, ridge(seed + 20, base + 5, 6, 6, 0.4) if depth else [(-5, 162), (70, 161), (110, 164)], colour)
        trees.onto(image)
    fog = Layer(scale=1)
    fog.rect(0, 158, W, 168, (120, 120, 180, 70))
    fog.onto(image, blur=5)
    meadow(image)
    return grain(image, 3)


def pine(layer, x, ground, tall, colour, rng):
    layer.rect(x - 0.6, ground - tall * 0.2, x + 0.6, ground + 2, colour)
    tiers = 5
    for i in range(tiers):
        y = ground - tall * (0.12 + 0.17 * i)
        half = tall * 0.25 * (1 - i / (tiers + 0.6))
        layer.poly([(x, y - tall * 0.30), (x + half + rng.uniform(0, 1), y + 1),
                    (x + half * 0.3, y - 0.5), (x - half * 0.3, y - 0.5), (x - half - rng.uniform(0, 1), y + 1)],
                   colour)


def meadow(image):
    rng = random.Random(21)
    top = ridge(31, 184, 12, 6, 0.35)
    ground = Layer()
    fill_down(ground, top, (70, 104, 84))
    ground.shade((255, 255, 255), (120, 120, 140), 176, H)
    ground.onto(image)
    grass = Layer()
    for _ in range(900):
        x, y = rng.uniform(-4, W + 4), 178 + 64 * rng.random() ** 0.8
        size = 1.5 + (y - 176) * 0.07
        shade = rng.uniform(0.62, 1.12) * (1 - (y - 176) / 150)
        colour = tuple(int(c * shade) for c in rng.choice(((84, 124, 88), (74, 112, 92), (98, 128, 84))))
        lean = rng.uniform(-1.4, 1.4)
        grass.line([(x, y), (x + lean, y - size)], colour, 0.8)
    for _ in range(26):                          # sleeping flowers
        x, y = rng.uniform(4, W - 4), rng.uniform(190, 236)
        grass.line([(x, y), (x + 0.5, y - 4)], (70, 100, 80), 0.7)
        grass.ellipse(x + 0.5, y - 5, 1.3, 1.2, rng.choice(((214, 196, 226), (236, 220, 180), (190, 170, 220))))
    grass.onto(image)
    dirt = Layer()
    dirt.ellipse(FIRE[0], FIRE[1] + 7, 40, 11, (92, 74, 70))
    dirt.ellipse(FIRE[0], FIRE[1] + 7, 30, 8, (72, 56, 56))
    dirt.onto(image, blur=1.2)
    tent(image)
    stones = Layer(scale=3)
    for i in range(11):
        a = i / 11 * math.tau
        x, y = FIRE[0] + math.cos(a) * 21, FIRE[1] + 7 + math.sin(a) * 6.5
        r = rng.uniform(3.4, 4.8)
        stones.ellipse(x, y, r, r * 0.74, (96, 94, 108))
        stones.ellipse(x - r * 0.15, y - r * 0.2, r * 0.72, r * 0.46, (128, 124, 134))
    stones.onto(image)


def tent(image):
    sheet = Layer((-10, 104, 92, 212), 3)
    back, side, door = (150, 96, 92), (196, 124, 98), (60, 40, 58)
    sheet.poly([(30, 116), (80, 196), (-20, 196)], side)
    sheet.poly([(30, 116), (-20, 196), (-30, 190), (8, 118)], back)
    sheet.poly([(30, 124), (49, 196), (14, 196)], door)
    sheet.poly([(30, 124), (14, 196), (4, 196)], (222, 152, 116))         # door flap, folded back
    for a, b in (((30, 116), (80, 196)), ((30, 116), (-20, 196))):
        sheet.line([a, b], (228, 160, 122), 1.2)
    for i in range(1, 5):                                                    # seams
        sheet.line([(30 + i * 3.2, 116 + i * 4), (49 + i * 6.4, 196)], (180, 110, 90), 0.6)
    sheet.line([(30, 116), (30, 107)], (120, 86, 74), 1.6)
    sheet.line([(66, 172), (88, 200)], (200, 190, 180), 0.6)
    sheet.shade((255, 255, 255), (150, 140, 160), 116, 198)
    shadow(image, 34, 197, 56, 5, 0.55)
    sheet.onto(image)


@still
def foreground():
    """Dark, out of focus grass and a branch: they push everything else back."""
    sheet = Layer()
    rng = random.Random(8)
    for _ in range(64):
        x = rng.choice((rng.uniform(-6, 60), rng.uniform(250, 326), rng.uniform(-6, 326)))
        tall = rng.uniform(9, 24) * (0.6 + abs(x - 160) / 200)
        lean = rng.uniform(-7, 7)
        sheet.poly([(x - 1.8, H + 4), (x + 1.8, H + 4), (x + lean, H - tall)], (8, 14, 26))
    return sheet.flat(blur=1.1)


@still
def perch():
    """The owl's branch."""
    sheet = Layer((-4, 20, 100, 84), 3)
    bark = (38, 34, 52)
    sheet.poly([(-4, 62), (30, 63), (62, 58), (92, 48), (93, 49.5), (64, 62), (32, 69), (-4, 72)], bark)
    sheet.poly([(44, 62), (58, 72), (70, 76), (70, 77), (56, 75), (40, 66)], bark)
    rng = random.Random(4)
    for i in range(46):
        x = rng.choice((rng.uniform(62, 96), rng.uniform(54, 74), rng.uniform(-4, 14)))
        y = (52 if x > 76 else 74 if x > 50 else 62) + rng.uniform(-7, 7)
        a = rng.uniform(0, 3.1)
        dx, dy = math.cos(a) * 4.6, math.sin(a) * 2.6
        sheet.poly([(x - dx, y - dy), (x + dy * 0.6, y - dx * 0.4), (x + dx, y + dy), (x - dy * 0.6, y + dx * 0.4)],
                   rng.choice(((30, 48, 62), (38, 58, 70), (26, 40, 56))))
    sheet.rim(1, 1.2, (116, 122, 176), 0.55, 0.4)
    return sheet.flat()


def owl(image, x, y, *, turn=0.0, hoot=0.0, shut=0.0, wings=0.0, flap=0.0, lean=0.0):
    """turn: looks sideways. wings: 0 folded .. 1 spread, flap -1..1 moves them."""
    sheet = Layer((x - 44, y - 34, x + 44, y + 34), 3)
    puff = 1 + hoot * 0.14
    body, chest, face, dark = (104, 82, 84), (164, 136, 120), (190, 164, 142), (82, 64, 70)
    sheet.poly([(x - 7 - lean, y + 8), (x + 3, y + 8), (x - 5 - lean * 2, y + 24 - abs(lean))], (74, 58, 66))
    if wings:
        for side in (-1, 1):
            tip_x, tip_y = x + side * (12 + 26 * wings), y - 2 - flap * 16 * wings
            for i in range(5):                                   # long feathers, fanned out
                v = i / 4
                fx, fy = mix(tip_x, x + side * 10, v), mix(tip_y, y + 12, v) + 7 * math.sin(v * 3)
                sheet.poly([(x + side * 7, y - 5 + v * 9), (fx - side * 2, fy - 2.5), (fx + side * 1.5, fy + 2),
                            (x + side * 7, y + 3 + v * 9)], mix(dark, body, v * 0.6))
            sheet.poly([(x + side * 5, y - 7), (mix(x, tip_x, 0.62), mix(y - 5, tip_y, 0.7) - 2), (tip_x, tip_y),
                        (x + side * 7, y + 7)], body)
    sheet.ellipse(x, y + 4, 11 * puff, 14, body)
    sheet.ellipse(x + turn * 1.5, y + 7, 7 * puff, 10, chest)
    for row in range(4):
        for col in range(-1, 2):
            fx, fy = x + turn * 1.5 + col * 4 + (row % 2) * 2 - 1, y + 2 + row * 4
            sheet.ring(fx, fy, 1.8, 1.5, (120, 94, 88), 0.8, 10, 170)
    for side in (-1, 1):
        if wings < 0.5:
            sheet.poly([(x + side * 10 * puff, y - 3), (x + side * 12.5 * puff, y + 9), (x + side * 6, y + 16)], dark)
        sheet.poly([(x + side * 3, y - 13), (x + side * 10, y - 18), (x + side * 9.5, y - 8)], body)
    hx = x + turn * 2.2
    sheet.ellipse(x, y - 7, 11, 9, body)
    for side in (-1, 1):
        ex = hx + side * 4.6
        sheet.ellipse(ex, y - 7, 4.7, 4.9, face)
        if shut > 0.85:
            sheet.ring(ex, y - 8, 3, 2.6, (74, 54, 60), 1, 20, 160)
            continue
        sheet.ellipse(ex, y - 7, 3.4, 3.4 * (1 - shut) + 0.2, (255, 206, 92))
        if shut < 0.6:
            sheet.ellipse(ex + turn * 1.1, y - 7 + abs(turn) * 0.6, 1.9, 1.9, (22, 18, 30))
            sheet.ellipse(ex + turn * 1.1 + 0.6, y - 7.6 + abs(turn) * 0.6, 0.6, 0.6, (255, 255, 255))
    sheet.poly([(hx - 1.7, y - 5), (hx + 1.7, y - 5), (hx, y - 1.6)], (232, 168, 80))
    for side in (-2.5, 2.5):
        sheet.ellipse(x + side, y + 17.4, 2.2, 1.4, (222, 164, 84))
    sheet.rim(1.2, 1, (150, 150, 200), 0.6, 0.5)
    sheet.onto(image)


def owl_on_branch(image, t):
    hoot = clamp(1 - abs(t - HOOT - 0.35) / 0.4)
    blink = 1.0 if t % 3.7 < 0.16 else hoot * 0.7
    turn = ease(span(t, 3.4, 3.8))                               # it has noticed him
    crouch = 3 * math.sin(span(t, FLY - 0.35, FLY) * math.pi)
    x, y = PERCH
    owl(image, x, y + crouch, turn=turn, hoot=hoot, shut=blink)
    if hoot > 0.05:
        waves = Layer((x, 6, 100, 66))
        for i in range(3):
            u = (t - HOOT) * 1.5 - i * 0.2
            if 0 < u < 1:
                waves.ring(x + 14, y - 5, 8 + u * 26, 8 + u * 22, (220, 220, 255, int(170 * (1 - u))), 1.4, -38, 38)
        waves.onto(image)


def visitor(image, t, clawd):
    """The owl glides over, lands on the cap, settles and falls asleep there."""
    end = clawd.at(6.4, -4.1)
    end = (end[0], end[1] - 17)
    u = span(t, FLY, LAND)
    way = ease(u)
    x = mix(PERCH[0], end[0], way)
    y = mix(PERCH[1], end[1], way) + 16 * math.sin(u * math.pi) * (0.4 - u)
    wings = clamp(min(u * 6, (1 - u) * 5)) if u < 1 else 0
    flap = math.sin(t * 17) * (1 if u < 0.35 or u > 0.72 else 0.15)
    drowsy = ease(span(t, LAND + 0.9, LAND + 2.2))
    after = t - LAND
    bounce = 3 * math.exp(-after * 5) * math.cos(after * 14) if after > 0 else 0
    owl(image, x, y + bounce, turn=1 - way if u < 1 else 0, wings=wings, flap=flap,
        lean=8 * wings, shut=drowsy if drowsy > 0.05 else float(t % 2.9 < 0.14))


def blanket(image, x, ground, breath, k=1.0):
    """A patchwork quilt over the lower half, rising with every breath. k: size, 1 in the wide shot."""
    level = round(breath * 14)
    for sprite, dx, dy in _quilt(level, round(k * 40)):
        put(image, sprite, x + dx, ground + dy)


@functools.lru_cache(maxsize=60)
def _quilt(level, size):
    """The pieces and where they go, for one moment of a breath."""
    k, x = size / 40, 0
    top, half, foot = -(22 + level / 14 * 2.4) * k, 70 * k, 9 * k
    colours = ((84, 108, 184), (228, 192, 150), (122, 142, 204), (176, 108, 142), (92, 118, 190),
               (214, 206, 224), (108, 92, 160))

    def point(v, w):
        """v -1..1 across, w 0..1 from the hem down; it drapes round at the sides."""
        side = abs(v) ** 3
        upper = top + (15 * side - 1.6 * math.cos(v * 8)) * k
        lower = foot + (1.2 * math.sin(v * 21) - 7 * abs(v) ** 7) * k
        return x + v * half * (1 + 0.05 * w), mix(upper, lower, w)

    box, fine = (-80 * k, top - 18 * k, 80 * k, foot + 7 * k), 3 if k < 2 else 2
    sheet = Layer(box, fine)
    n, rows = 14, 3
    for i in range(n):
        a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        for row in range(rows):
            wa, wb = row / rows, (row + 1) / rows
            patch = ([point(mix(a, b, k / 4), wa) for k in range(5)]
                     + [point(mix(b, a, k / 4), wb) for k in range(5)])
            colour = colours[(i * 3 + row * 5) % len(colours)]
            sheet.poly(patch, colour)
            cx, cy = point((a + b) / 2, (wa + wb) / 2)
            if (i + row) % 2:                                       # a stitched star
                pale = mix(colour, (255, 255, 255), 0.45)
                for dx, dy in ((2 * k, 0), (0, 2 * k), (1.3 * k, 1.3 * k), (1.3 * k, -1.3 * k)):
                    sheet.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], pale, 0.6 * k)
            else:                                                   # or dots
                for dx in (-2 * k, 2 * k):
                    sheet.ellipse(cx + dx, cy, 0.8 * k, 0.8 * k, mix(colour, (30, 24, 60), 0.4))
            sheet.line(patch[:5], mix(colour, (30, 24, 60), 0.45), 0.5)
            sheet.line([patch[0], patch[-1]], mix(colour, (30, 24, 60), 0.45), 0.5)
    sheet.shade((255, 255, 255), (150, 138, 176), top, foot)
    folds = Layer(box)
    for v in (-0.82, -0.52, -0.16, 0.24, 0.58, 0.86):
        lean = 0.05 * (1 if v > 0 else -1)
        folds.poly([point(v, 0.25), point(v + 0.07 + lean, 1), point(v - 0.05 + lean, 1)], (30, 22, 60, 80))
        folds.poly([point(v + 0.07, 0.3), point(v + 0.13 + lean, 1), point(v + 0.07 + lean, 1)], (255, 250, 255, 46))
    cloth = sheet.flat()
    soft = folds.flat(blur=1.4 * k)
    soft.putalpha(ImageChops.multiply(soft.getchannel("A"), cloth.getchannel("A")))
    cloth.alpha_composite(soft)
    hem = Layer(box, fine)
    edge = [point(-1 + i / 20, 0) for i in range(41)]
    hem.line(edge, (248, 238, 226), 6.4 * k)
    hem.line([(px, py + 2.4 * k) for px, py in edge], (206, 190, 204), 1.4 * k)
    for px, py in edge[1::3]:
        hem.line([(px, py - 1.6 * k), (px + 0.6 * k, py + k)], (222, 206, 208), 0.6 * k)
    hem.rim(-1.2, 0.8, (255, 214, 170), 0.5, 0.5)
    return (cloth, sheet.x, sheet.y), (hem.flat(), hem.x, hem.y)


def curve(points, steps=6):
    """A smooth line through all the points (Catmull-Rom)."""
    out = []
    ends = [points[0], *points, points[-1]]
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t
                                    + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return [*out, points[-1]]


def nightcap(sheet, clawd, t, breath):
    """The tail hangs over the side and swings after every breath."""
    def p(bx, by):
        return clawd.at(bx, by)
    k = clawd.u / 8
    swing = 0.7 * math.sin(t * 1.9 - 0.9)
    blue, dark, light = (86, 116, 206), (66, 90, 174), (128, 156, 232)
    outline = [p(2.2, 0.3), p(3.0, -2.2), p(5.0, -3.9), p(7.6, -4.2), p(10.6, -3.1),
               p(12.9 + swing * 0.3, -0.8), p(14.1 + swing * 0.7, 1.6), p(12.9 + swing * 0.6, 1.5),
               p(11.2, -0.2), p(9.8, 0.3)]
    sheet.poly(curve(outline), blue)
    shine = Layer((sheet.x, sheet.y, sheet.x + sheet.w, sheet.y + sheet.h), 1)
    shine.ellipse(*p(5.6, -2.6), 17 * k, 7 * k, (*light, 190))
    under = curve([p(10.4, -3.0), p(12.6 + swing * 0.3, -0.7), p(13.9 + swing * 0.7, 1.6)])
    shine.poly([*under, p(12.9 + swing * 0.6, 1.5), p(11.2, -0.2), p(10.0, 0.2)], (*dark, 210))
    soft = shine.flat(blur=3.2 * k).resize(sheet.image.size, Image.BILINEAR)
    soft.putalpha(ImageChops.multiply(soft.getchannel("A"), sheet.image.getchannel("A")))
    sheet.image.alpha_composite(soft)
    for fold in (((9.6, -3.1), (10.5, -1.8), (10.3, 0)), ((3.6, -2.4), (4.0, -1.2), (3.7, -0.4)),
                 ((7.4, -1.6), (7.7, -0.9), (7.5, -0.3))):
        sheet.line(curve([p(*q) for q in fold]), mix(blue, dark, 0.9), 0.9 * k)
    for bx, by in ((4.2, -1.8), (6.6, -2.4), (9.4, -1.7), (11.6, -1.0)):       # stars on the cloth
        sx, sy = p(bx, by)
        sheet.poly([(sx + dx * k, sy + dy * k) for dx, dy in (
            (0, -2.6), (0.8, -0.8), (2.6, 0), (0.8, 0.8), (0, 2.6), (-0.8, 0.8), (-2.6, 0), (-0.8, -0.8))],
            (255, 236, 170))
    a, b = p(1.4, -0.7), p(10.6, 0.9)
    sheet.rect(a[0], a[1], b[0], b[1], (250, 244, 236), 5 * k)
    for i in range(12):                                                     # fluff on the brim
        fx, fy = p(1.9 + i * 0.74, -0.5 + (i % 2) * 1.2)
        sheet.ellipse(fx, fy, 3 * k, 2.4 * k, (250, 244, 236))
    bx, by = p(13.7 + swing * 0.8, 2.4)
    for dx, dy, r in ((0, 0, 5.4), (-3, 1.6, 3), (3, 1.4, 3), (0, -3, 3), (1, 3.6, 3)):
        sheet.ellipse(bx + dx * k, by + dy * k, r * k, r * k, (252, 246, 240))


def pillow(image, x):
    sheet = Layer((x - 80, 150, x + 80, 214), 3)
    cloth = (214, 204, 226)
    pts = []
    for i in range(48):                                                     # a squashed square with ears
        a = i / 48 * math.tau
        c, s = math.cos(a), math.sin(a)
        ear = abs(math.sin(2 * a)) ** 5 * 0.12
        pts.append((x + (abs(c) ** 0.5 * math.copysign(1, c)) * 68 * (1 + ear),
                    186 + (abs(s) ** 0.6 * math.copysign(1, s)) * 17 * (1 + ear * 2)))
    sheet.poly(pts, cloth)
    sheet.shade((255, 255, 255), (150, 140, 176), 168, 206)
    for side in (-1, 1):
        sheet.line([(x + side * 60, 178), (x + side * 48, 184)], (176, 164, 196), 1)
        sheet.line([(x + side * 62, 194), (x + side * 50, 190)], (176, 164, 196), 1)
    sheet.onto(image)


def fire(image, t):
    x, y = FIRE
    logs = Layer((x - 26, y - 10, x + 26, y + 14), 3)
    for a, b, c in (((-17, 9), (11, -2), (104, 66, 50)), ((17, 9), (-11, -2), (84, 54, 46)), ((-14, 5), (15, 6), (118, 76, 54))):
        logs.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], c, 6.4)
        logs.line([(x + a[0], y + a[1] - 1.8), (x + b[0], y + b[1] - 1.8)], tuple(min(255, v + 34) for v in c), 1.2)
        logs.ellipse(x + a[0], y + a[1], 3, 3.1, (190, 140, 96))
        logs.ellipse(x + a[0], y + a[1], 1.5, 1.6, (150, 100, 70))
    for i in range(7):                                                      # embers under the logs
        hot = 0.5 + 0.5 * math.sin(t * 4 + i * 2)
        logs.ellipse(x - 12 + i * 4, y + 6 + i % 2 * 2, 1.7, 1.2, mix((190, 50, 30), (255, 190, 90), hot))
    logs.onto(image)
    flames = Layer((x - 24, y - 52, x + 24, y + 10), 2)
    for size, colour, seed in ((1.0, (236, 78, 38, 225), 0), (0.76, (255, 136, 44, 240), 3),
                               (0.5, (255, 204, 92, 250), 6), (0.27, (255, 246, 208, 255), 9)):
        for tongue, (dx, tall) in enumerate(((-7, 24), (7, 27), (0, 40))):
            tall = tall * size * (1 + 0.20 * noise(t * 5, seed + tongue * 4))
            left, right, wide = [], [], 9.5 * size
            for i in range(9):
                v = i / 8
                sway = noise(t * 4 - v * 2.4, seed + tongue) * 5.5 * v * v
                half = wide * math.sin(math.pi * (0.22 + 0.78 * v)) ** 0.9 * (1 - v * 0.35)
                left.append((x + dx * size + sway - half, y + 6 - tall * v))
                right.append((x + dx * size + sway + half, y + 6 - tall * v))
            flames.poly(left + right[::-1], colour)
    flames.onto(image, blur=0.7)
    sparks = Layer((x - 44, 70, x + 40, y))
    for i in range(12):
        u = (t * (0.24 + i % 4 * 0.05) + i * 0.37) % 1
        px = x + noise(t * 0.9 + i, i) * 12 * (0.3 + u) - u * 14
        r = 1.1 * (1 - u) + 0.25
        sparks.ellipse(px, y - 14 - u * 96, r, r, mix((255, 214, 120), (232, 70, 40), u) + (int(255 * (1 - u) ** 0.7),))
    sparks.onto(image)
    smoke = Layer((x - 60, 40, x + 30, y - 20), 1)
    for i in range(7):
        u = (t * 0.11 + i / 7) % 1
        smoke.ellipse(x - u * 24 + noise(t * 0.5, i) * 6, y - 38 - u * 100, 5 + u * 13, 4 + u * 9,
                      (150, 146, 180, int(30 * math.sin(math.pi * u))))
    smoke.onto(image, blur=4)


def snore(image, clawd, t, breath):
    """The bubble grows with each breath out and pops when the owl calls."""
    x, y = clawd.at(6.6, 4.1)
    if t < HOOT + 0.45 or t > LAND + 1.2:
        r = 3.5 + 8 * (0.5 - 0.5 * breath)
        sheet = Layer((x - 4, y - 18, x + 32, y + 18), 3)
        cx = x + r * 0.9
        sheet.ellipse(cx, y, r, r, (190, 224, 255, 92))
        sheet.ring(cx, y, r, r, (226, 242, 255, 230), 1)
        sheet.ring(cx, y, r * 0.74, r * 0.74, (255, 255, 255, 235), 1.3, 200, 258)
        sheet.ellipse(cx + r * 0.42, y + r * 0.44, r * 0.13, r * 0.13, (255, 255, 255, 200))
        sheet.onto(image)
    elif t < HOOT + 0.8:
        u = span(t, HOOT + 0.45, HOOT + 0.8)
        sheet = Layer((x - 20, y - 30, x + 40, y + 30))
        for i in range(9):
            a = i / 9 * math.tau
            d0, d1 = 7 + u * 14, 9 + u * 18
            sheet.line([(x + 9 + math.cos(a) * d0, y + math.sin(a) * d0),
                        (x + 9 + math.cos(a) * d1, y + math.sin(a) * d1)], (220, 240, 255, int(255 * (1 - u))), 1.3)
        sheet.onto(image)
    if HOOT + 0.2 < t < LAND + 0.8:
        return
    for i in range(3):                                                      # Z z z
        u = (t * 0.28 + i / 3) % 1
        fade = clamp(min(u * 6, (1 - u) * 3))
        sheet = Layer((170, 40, 250, 170))
        sheet.text(190 + u * 32 + math.sin(u * 7 + i) * 5, 138 - u * 84, "z" if i else "Z", 13 + u * 15,
                   (226, 232, 255, int(235 * fade)))
        sheet.onto(image)


def fireflies(image, t):
    for i in range(9):
        x = (8 + i * 11 if i % 2 else 224 + i * 10) + noise(t * 0.35, i) * 20      # not in front of him
        y = 168 + (i * 37) % 52 + noise(t * 0.45, i + 20) * 14
        on = clamp(math.sin(t * 1.3 + i * 1.9) * 1.6)
        if on:
            glow(image, x, y, 12, (150, 220, 90), on * 0.55)
            glow(image, x, y, 3.2, (255, 255, 190), on)


def draw(t, length):
    return close_up(t) if CLOSE <= t < WIDE else camp(t)


def flicker(t):
    return 1 + 0.10 * noise(t * 5, 2) + 0.05 * noise(t * 11, 5)


def camp(t):
    """The wide shot."""
    image = backdrop()
    twinkle(image, t)
    ripples(image, t)
    put(image, perch(), -4, 20)
    if t < FLY:
        owl_on_branch(image, t)
    breath = math.sin(t * 1.9)                                             # 1 = lungs full
    jump = math.sin(span(t, HOOT + 0.5, HOOT + 0.85) * math.pi) * 3         # startled by the pop
    weight = 0.05 * math.exp(-(t - LAND) * 4) * math.cos((t - LAND) * 12) if t > LAND else 0
    x = 142
    shadow(image, x, GROUND + 4, 84, 8, 0.75)
    pillow(image, x)
    clawd = Clawd(x, GROUND - 8, 8.0, squash=0.05 - breath * 0.028 + weight, lift=jump, crouch=1,
                  eyes="closed", arms=((-0.3, -0.6), (-0.3, -0.6)))
    clawd.light(bottom=(206, 176, 192), rim=(-1.6, 0.6, (255, 196, 140), 0.85)).onto(image)
    over = Layer((60, 104, 250, 218), 3)
    nightcap(over, clawd, t, breath)
    over.rim(-1.4, 0.9, (255, 206, 160), 0.55, 0.7)
    over.onto(image)
    blanket(image, x, GROUND, breath)
    if t >= FLY:
        visitor(image, t, clawd)
    snore(image, clawd, t, breath)

    light = Light((122, 132, 190), 0.42)
    light.lamp(*MOON, 160, (60, 70, 90), 1)
    light.lamp(FIRE[0], FIRE[1] - 10, 236, (200, 110, 38), flicker(t), 160)
    light.lamp(FIRE[0], FIRE[1] - 6, 96, (120, 80, 30), flicker(t), 72)
    light.lamp(30, 150, 84, (90, 50, 20), 0.6)
    image = light.on(image)

    fire(image, t)
    glow(image, FIRE[0], FIRE[1] - 14, 100, (92, 42, 12), flicker(t))
    fireflies(image, t)
    put(image, foreground(), 0, 0)
    return image


@still
def far_away():
    """The same night behind his face, out of focus."""
    part = backdrop().crop((52, 60, 212, 180)).resize((W, H), Image.BICUBIC)
    return part.filter(ImageFilter.GaussianBlur(5))


def close_up(t):
    """One eye opens, looks left, looks right, sees nobody and gives up."""
    image = far_away()
    push = ease(span(t, CLOSE, WIDE)) * 0.9                                 # the camera creeps nearer
    awake = ease(span(t, OPEN, OPEN + 0.14)) * (1 - ease(span(t, SHUT - 0.5, SHUT)))
    breath = math.sin(t * 1.9) * (1 - 0.6 * awake)
    left, right = ease(span(t, OPEN + 0.5, OPEN + 0.7)), ease(span(t, OPEN + 1.4, OPEN + 1.65))
    look = (-left + 2 * right, -0.5 * left)
    u = 19 + push
    clawd = Clawd(146, 222, u, squash=0.02 - breath * 0.012, crouch=1,
                  eyes=("closed", "open" if awake > 0.05 else "closed"), look=look, blink=1 - awake,
                  arms=((-0.3, -0.6), (-0.3, -0.6)))
    if awake > 0.6:                                                         # moon and fire in his eye
        ex, ey = 9.5 + look[0] * 0.8, 3 + look[1] * 0.7
        for dx, dy, size, colour in ((-0.22, -0.55, 0.34, (226, 230, 255)), (0.2, 0.5, 0.24, (255, 158, 72))):
            corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            clawd.layer.poly([clawd.at(ex + dx + a * size / 2, ey + dy + b * size / 2) for a, b in corners], colour)
    clawd.light(bottom=(204, 170, 190), rim=(-3.4, 1.2, (255, 200, 140), 0.9)).onto(image)
    cap = Layer((0, 0, W + 12, 164), 2)
    nightcap(cap, clawd, t, breath)
    cap.rim(-2.6, 1.6, (255, 206, 160), 0.55, 1.4)
    cap.onto(image)
    blanket(image, 146, 224, breath, u / 8)

    light = Light((112, 120, 178), 0.35)
    light.lamp(330, 190, 330, (214, 122, 48), flicker(t), 260)
    light.lamp(-10, 0, 220, (40, 54, 84), 1)
    image = light.on(image)
    glow(image, 330, 200, 120, (180, 84, 26), flicker(t))
    bokeh(image, t)
    return image


def bokeh(image, t):
    """Sparks and fireflies too near for the camera to be sharp."""
    sheet = Layer(FULL, 1)
    for i in range(9):
        u = (t * (0.10 + i % 3 * 0.03) + i * 0.29) % 1
        x, y = 262 + (i * 37) % 62 - u * 30 + noise(t * 0.6, i) * 10, 226 - u * 210
        r = 5 + i % 4 * 2
        sheet.ellipse(x, y, r, r, (255, 150 + i % 3 * 30, 70, int(80 * math.sin(math.pi * u))))
    sheet.onto(image, blur=1.2)


def twinkle(image, t):
    rng = random.Random(40)
    for i in range(12):
        x, y = rng.uniform(8, 312), rng.uniform(6, 96)
        on = clamp(math.sin(t * rng.uniform(0.9, 2.2) + i * 2.1))
        if on > 0.1:
            glow(image, x, y, 6, (150, 160, 220), on * 0.8)
            glow(image, x, y, 2.2, (255, 255, 255), on)
    u = span(t, 2.4, 3.1)                                                     # a shooting star
    if 0 < u < 1:
        sheet = Layer((90, 0, 220, 70))
        x, y = 112 + u * 84, 14 + u * 34
        for i in range(14):
            v = i / 14
            sheet.ellipse(x - v * 30, y - v * 12, 1.3 * (1 - v) + 0.2, 1.3 * (1 - v) + 0.2,
                          (255, 255, 240, int(255 * (1 - v) * math.sin(math.pi * u))))
        sheet.onto(image)


def ripples(image, t):
    sheet = Layer((100, 154, 260, 184))
    for i in range(9):
        y = 157 + i * 2.6
        x = 212 + noise(t * 0.8, i) * 6
        half = 4 + i * 0.8 + 3 * noise(t * 1.4, i + 9)
        sheet.line([(x - half, y), (x + half, y)], (255, 244, 224, 110 + int(60 * noise(t * 2, i))), 0.8)
    sheet.onto(image, blur=0.4)
