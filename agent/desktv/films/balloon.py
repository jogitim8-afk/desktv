"""Clawd drifts over the evening land on one red balloon, until a curious bird has a closer look."""
import functools
import math
import random

from PIL import Image, ImageFilter

from ..clawd import Clawd
from ..stage import (H, W, Layer, Light, bubble, clamp, ease, ease_in, ease_out, fill_down, glow, gradient, mix,
                     put, ridge, shadow, soften, span, still)
from ._kit_b import bump, clip, curve, kept, keys, like, puff, ribbon, skin, trim, turned

ARRIVE, PERCH, CLOSE = 2.3, 3.9, 4.8       # the bird comes, sits down, and has a closer look
TOK, POP = CLOSE + 1.55, CLOSE + 3.45      # a careful tap, and the real one
DROP, FIELD = POP + 1.25, POP + 3.0        # gravity remembers him; the hay field
HIT, PEEP, GUEST = FIELD + 0.55, FIELD + 1.45, FIELD + 2.3
LENGTH = 15.6
HORIZON, TALL = 128, 340                   # of the painted land, which is taller than the screen
SUN = (292, 104)
WARM, SHADE = (255, 232, 206), (164, 158, 192)


# -- clouds ----------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=24)
def cloud(seed, wide, high, blur=0.8, warm=WARM, shade=SHADE):
    """A heaped cloud, lit from the right: towers of balls, every pass smaller and nearer the sun.
    The sheet is 30 pixels larger on all sides."""
    rng = random.Random(seed)
    sheet = Layer((0, 0, wide + 60, high + 60), 2)
    floor, balls = 30 + high, []
    for i in range(13):                                                # a flat foot
        u = (i - 6) / 6.5
        r = high * (0.15 + 0.09 * rng.random()) * (1 - 0.4 * abs(u))
        balls.append((30 + wide / 2 + u * wide / 2 * 0.86, floor - r * 0.75, r))
    highest = rng.randrange(1, 4)
    for i in range(5):                                                 # towers
        u = (i - 2) / 2.6 + rng.uniform(-0.12, 0.12)
        top = 1.0 if i == highest else (1 - abs(u) ** 1.5) * rng.uniform(0.6, 0.95)
        for k in range(8):
            v = k / 7 * top
            r = high * (0.24 - 0.07 * v) * rng.uniform(0.8, 1.15)
            balls.append((30 + wide / 2 + u * wide * 0.38 + rng.uniform(-0.09, 0.09) * wide * (1 - v * 0.4),
                          floor - r - v * (high - 2 * r), r))
    for x, y, r in list(balls):                                        # small billows on the big ones
        for _ in range(5):
            a = rng.uniform(-3.1, 0.0)
            balls.append((x + math.cos(a) * r * 0.86, min(y + math.sin(a) * r * 0.86, floor - r * 0.4),
                          r * rng.uniform(0.26, 0.48)))
    balls.sort(key=lambda ball: ball[1] - ball[2])
    for x, y, r in balls:
        sheet.ellipse(x, y, r, r * 0.96, shade)
    for step, tone in enumerate((mix(shade, warm, 0.3), mix(shade, warm, 0.62), warm, (255, 253, 240)), 1):
        part = like(sheet)
        for x, y, r in balls:
            part.ellipse(x + r * 0.13 * step, y - r * 0.10 * step, r * (1 - 0.18 * step),
                         r * (0.96 - 0.18 * step), tone)
        clip(sheet, part, 0.02 * high + 0.4)
    foot = like(sheet)
    foot.rect(0, floor - high * 0.24, wide + 60, floor + 30, (*shade, 210))
    clip(sheet, foot, high * 0.12)
    return sheet.flat(blur=blur)


@kept
def rushing(seed, wide, high):
    """A cloud smeared upwards, for the fall."""
    sharp = cloud(seed, wide, high, 0.8, (255, 248, 234), (214, 206, 226))
    room = Image.new("RGBA", (sharp.width, sharp.height + 160), (0, 0, 0, 0))
    room.paste(sharp, (0, 80))
    small = room.convert("RGBa").resize((room.width // 3, room.height // 12), Image.BOX)
    return small.filter(ImageFilter.GaussianBlur(1.3)).resize(room.size, Image.BICUBIC).convert("RGBA")


# -- the land far below ----------------------------------------------------------------------------

def ground(gx, gz):
    """A point of the flat land on the picture; gz is how far away it is."""
    return 160 + gx * 150 / gz, HORIZON + 126 / gz


@kept
def country():
    """Evening over fields, a river and a village. 320 x 340, so that the camera can climb."""
    image = Image.new("RGB", (W, TALL), (120, 150, 110))
    image.paste(gradient([(0, (66, 116, 176)), (0.4, (128, 166, 200)), (0.78, (238, 208, 180)),
                          (1, (255, 222, 170))],
                         W, HORIZON + 2), (0, 0))
    glow(image, *SUN, 170, (110, 66, 24), 1.0)
    glow(image, *SUN, 46, (150, 130, 90), 1.0)
    hills = Layer((0, 90, W, HORIZON + 8), 2)
    fill_down(hills, ridge(3, HORIZON + 1, 17, 4, 0.5), (190, 176, 190), HORIZON + 6)
    fill_down(hills, ridge(8, HORIZON + 3, 9, 4, 0.5), (164, 164, 176), HORIZON + 6)
    hills.onto(image)
    land = Layer((0, HORIZON, W, TALL), 2)
    land.rect(0, HORIZON, W, TALL, (74, 112, 84))
    fields(land)
    river(land)
    rng = random.Random(77)
    woods(land, rng)
    village(land)
    land.onto(image)
    haze = gradient([(0, (250, 218, 186)), (1, (196, 200, 196))], W, TALL - HORIZON)
    veil = gradient([(0, (232, 232, 232)), (0.16, (150, 150, 150)), (0.5, (62, 62, 62)), (1, (22, 22, 22))],
                    W, TALL - HORIZON).convert("L")
    image.paste(haze, (0, HORIZON), veil)
    glow(image, SUN[0], HORIZON + 10, 120, (90, 50, 14), 0.9, 50)
    return image


def fields(land):
    """A crooked patchwork, turned a little, with hedges between and furrows in some."""
    turn, cell = 0.42, 0.5
    crops = ((120, 160, 84), (158, 178, 92), (92, 140, 90), (206, 186, 108), (178, 166, 104), (108, 150, 104),
             (134, 128, 92), (186, 196, 116), (84, 128, 98), (222, 200, 122))

    def corner(i, j):
        rng = random.Random(i * 971 + j * 37)
        x, z = (i + rng.uniform(-0.24, 0.24)) * cell, (j + rng.uniform(-0.24, 0.24)) * cell
        return x * math.cos(turn) - z * math.sin(turn), x * math.sin(turn) + z * math.cos(turn)

    for i in range(-24, 26):
        for j in range(-14, 26):
            quad = [corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)]
            if min(z for _, z in quad) < 0.5 or max(z for _, z in quad) > 11:
                continue
            cx, cz = sum(x for x, _ in quad) / 4, sum(z for _, z in quad) / 4
            if abs(cx) > cz * 1.5 + 0.6:
                continue
            rng = random.Random(i * 31 + j * 1009)
            inside = [ground(mix(cx, x, 0.95), mix(cz, z, 0.95)) for x, z in quad]
            tone = mix(rng.choice(crops), (255, 236, 170), rng.uniform(0, 0.18))
            land.poly(inside, tone)
            if cz < 4 and rng.random() < 0.7:
                a, b, c, d = inside
                n = rng.choice((7, 9, 12))
                stripe = mix(tone, rng.choice(((60, 90, 60), (255, 244, 190))), 0.22)
                for k in range(1, n):
                    land.line([mix(a, b, k / n), mix(d, c, k / n)], stripe, 0.5 if cz > 1.6 else 0.9)


def river(land):
    way = curve([(-0.6, 0.45), (-0.25, 0.75), (-0.75, 1.15), (-0.35, 1.7), (0.55, 2.2), (0.5, 3.0), (1.6, 4.0),
                 (2.1, 6.0), (4.2, 9.5)], 10)
    points = [ground(x, z) for x, z in way]
    for extra, colour in ((1.5, (76, 112, 82)), (0, (196, 206, 206))):
        left, right = ribbon(points, [11 / z + extra for _, z in way])
        land.poly(left + right[::-1], colour)
    left, right = ribbon(points, [6 / z for _, z in way])
    land.poly(left + right[::-1], (250, 228, 184))


def woods(land, rng):
    """Hedges, single trees and copses, all with the long shadows of the evening."""
    spots = []
    for _ in range(330):
        z = 0.56 * 16 ** rng.random()
        spots.append((rng.uniform(-1.3, 1.3) * z, z))
    spots = [(x, z) for x, z in spots if z < 5]
    for cx, cz in ((-0.9, 1.0), (0.95, 0.95), (0.5, 1.45), (-1.5, 2.4), (1.9, 2.7), (0.2, 0.62)):
        spots += [(cx + rng.gauss(0, 0.09), cz + rng.gauss(0, 0.05)) for _ in range(26)]
    dark = like(land)
    for x, z in spots:
        px, py = ground(x, z)
        r = 3.6 / z
        dark.poly([(px, py + r * 0.4), (px, py - r * 0.5), (px - r * 6, py + r * 0.5),
                   (px - r * 6.4, py + r * 1.0)], (34, 66, 78, 130))
    land.image.alpha_composite(dark.image)
    for x, z in sorted(spots, key=lambda s: -s[1]):
        px, py = ground(x, z)
        r = 3.6 / z * rng.uniform(0.7, 1.2)
        land.ellipse(px, py - r * 0.6, r, r, (44, 86, 70))
        land.ellipse(px + r * 0.3, py - r * 0.85, r * 0.62, r * 0.6, (108, 146, 80))
        land.ellipse(px + r * 0.5, py - r * 1.0, r * 0.3, r * 0.3, (206, 200, 116))


def village(land):
    rng = random.Random(19)
    homes = [(0.42 + rng.uniform(-0.28, 0.28), 1.12 + rng.uniform(-0.12, 0.14)) for _ in range(15)]
    for x, z in sorted(homes, key=lambda h: -h[1]):
        house(land, *ground(x, z), 5.6 / z, rng)
    px, py = ground(0.40, 1.1)                                    # the church
    house(land, px, py, 7.5, rng)
    land.poly([(px - 4, py - 5), (px - 60, py + 2), (px - 58, py + 4), (px - 4, py - 1)], (44, 74, 86))
    land.rect(px - 6, py - 14, px - 1, py, (214, 202, 190))
    land.rect(px - 2.6, py - 14, px - 1, py, (255, 240, 206))
    land.poly([(px - 6.6, py - 14), (px - 0.4, py - 14), (px - 3.5, py - 26)], (92, 96, 120))
    land.poly([(px - 3.2, py - 14), (px - 0.4, py - 14), (px - 3.5, py - 26)], (232, 184, 140))


def house(land, x, y, s, rng):
    roof = rng.choice(((178, 84, 66), (196, 104, 74), (150, 78, 74)))
    land.poly([(x - s * 0.8, y), (x - s * 4, y + s * 0.4), (x - s * 4, y + s * 0.7),
               (x - s * 0.6, y + s * 0.3)], (52, 82, 84))
    land.rect(x - s * 0.8, y - s * 0.8, x + s * 0.8, y + s * 0.2, (214, 200, 188))
    land.rect(x + s * 0.35, y - s * 0.8, x + s * 0.8, y + s * 0.2, (255, 242, 210))
    land.poly([(x - s, y - s * 0.75), (x - s * 0.6, y - s * 1.5), (x + s * 0.7, y - s * 1.5),
               (x + s, y - s * 0.75)], roof)
    land.poly([(x + s * 0.2, y - s * 0.75), (x + s * 0.3, y - s * 1.5), (x + s * 0.7, y - s * 1.5),
               (x + s, y - s * 0.75)],
              mix(roof, (255, 206, 150), 0.5))


# -- the balloon -----------------------------------------------------------------------------------

@kept
def rubber(scale):
    """120 x 150 units, middle at (60, 66): thin red skin with the sun behind it."""
    sheet = Layer((0, 0, 120, 150), scale)
    neck = like(sheet)
    neck.poly(curve([(55, 126), (57, 131), (52, 137), (60, 139), (68, 137), (63, 131), (65, 126)], 5, True),
              (190, 26, 40))
    neck.line([(56, 131), (64, 131)], (120, 8, 30), 1.4)
    neck.line([(63, 133), (65, 136.6)], (255, 150, 120), 0.9)
    sheet.image.alpha_composite(neck.image)
    ball = like(sheet)
    ball.poly(curve([(60, 4), (88, 13), (108, 38), (111, 66), (98, 96), (77, 119), (60, 128), (43, 119),
                     (22, 96), (9, 66),
                     (12, 38), (32, 13)], 9, True), (224, 40, 48))
    skin(ball, 78, 36, 84, 98, ((0, (255, 132, 104)), (0.25, (246, 72, 66)), (0.55, (222, 34, 46)),
                                (0.82, (176, 14, 42)), (1, (128, 8, 40))))
    through = like(ball)
    through.ellipse(38, 88, 24, 26, (255, 140, 84, 190))                   # light that came through
    clip(ball, through, 9)
    land = like(ball)                                                      # the world mirrored in it, small
    land.poly(curve([(12, 78), (40, 88), (80, 88), (109, 76), (96, 100), (60, 122), (26, 102)], 6, True),
              (120, 20, 50, 90))
    land.poly(curve([(22, 96), (60, 104), (98, 94), (78, 116), (60, 122), (42, 116)], 6, True),
              (255, 160, 110, 70))
    clip(ball, land, 2.4)
    shine = like(ball)
    shine.poly(curve([(78, 17), (92, 27), (101, 44), (100, 56), (92, 44), (82, 30)], 7, True),
               (255, 246, 232, 240))
    shine.ellipse(97, 66, 3, 5, (255, 236, 220, 200))
    clip(ball, shine, 0.7)
    soft = like(ball)
    soft.poly(curve([(24, 34), (34, 20), (48, 14), (40, 26), (30, 42)], 6, True), (255, 190, 190, 110))
    clip(ball, soft, 1.6)
    ball.rim(-1.4, 0.8, (255, 190, 130), 0.8, 0.8)
    ball.rim(1.0, 0, (255, 120, 120), 0.4, 0.8)
    sheet.image.alpha_composite(ball.image)
    return sheet.image


def red_balloon(image, x, y, size, angle, wide=0.0):
    """x, y is the middle of the skin. Gives back where the knot is."""
    part = turned(rubber(3), size / 3 * (1 + wide), size / 3 * (1 - wide), angle)
    c, s = math.cos(angle), math.sin(angle)
    # the sheet's middle is below the skin's
    drop = 9 * size * (1 - wide)
    put(image, part, x - s * drop - part.width / 2, y + c * drop - part.height / 2)
    return x - s * 71 * size, y + c * 71 * size * (1 - wide)


# -- the bird --------------------------------------------------------------------------------------

BLUE, CAP, CREAM, YOLK, INK = (74, 134, 178), (42, 92, 156), (248, 244, 232), (248, 206, 92), (26, 30, 48)


@kept
def bird_body(folded):
    """A blue tit without head and legs, 110 x 100, facing right."""
    sheet = Layer((0, 0, 110, 100), 4)
    tail = like(sheet)
    tail.poly(curve([(36, 50), (12, 62), (0, 72), (4, 79), (20, 74), (42, 66)], 5, True), (60, 112, 160))
    for k in range(4):
        tail.line([(34, 54 + k * 3), (4 + k * 2, 71 + k * 2)], mix((38, 76, 124), (150, 196, 220), k % 2), 0.8)
    sheet.image.alpha_composite(tail.image)
    body = like(sheet)
    body.poly(curve([(66, 20), (82, 34), (87, 52), (78, 72), (60, 82), (40, 74), (28, 56), (34, 40), (50, 24)],
                    8, True), YOLK)
    skin(body, 84, 42, 58, 52, ((0, (255, 240, 160)), (0.4, (250, 208, 92)), (0.75, (216, 158, 66)),
                                (1, (132, 104, 78))))
    down = like(sheet)
    rng = random.Random(3)
    for _ in range(260):                                                    # chest feathers
        x, y = rng.uniform(34, 88), rng.uniform(28, 82)
        down.line([(x, y), (x - 2.6, y + rng.uniform(1, 3))],
                  mix((255, 246, 190), (190, 130, 56), rng.random()) + (110,), 0.6)
    down.poly(curve([(66, 44), (70, 60), (62, 80), (60, 62)], 5, True), (70, 80, 110, 120))
    clip(body, down, 0.3)
    sheet.image.alpha_composite(body.image)
    if folded:
        wing = like(sheet)
        wing.poly(curve([(56, 34), (64, 44), (58, 58), (36, 70), (12, 74), (22, 58), (34, 42)], 7, True), BLUE)
        plume = like(sheet)
        for k in range(8):
            plume.line(curve([(58 - k * 1.4, 40 + k * 2.6), (42 - k * 2, 54 + k * 2.2),
                              (16 + k * 1.5, 71 + k * 0.6)]),
                       mix((34, 74, 124), (142, 190, 214), k % 2), 1)
        plume.line(curve([(60, 47), (50, 52), (40, 53)]), CREAM, 2.6)
        clip(wing, plume, 0.2)
        wing.shade((255, 255, 255), (150, 160, 200), 34, 74)
        sheet.image.alpha_composite(wing.image)
    sheet.rim(-1.3, 0.9, (255, 238, 190), 0.7, 0.6)
    return sheet.image


@kept
def bird_head(shut):
    """50 x 44, middle of the skull at (20, 22)."""
    sheet = Layer((0, 0, 50, 44), 6)
    beak = like(sheet)
    beak.poly(curve([(34, 19), (41, 21), (47, 25), (40, 26.4), (34, 27)], 5, True), (70, 72, 92))
    beak.line([(35, 23.6), (46, 25)], (30, 30, 46), 0.6)
    beak.line([(35, 20.4), (42, 22.2)], (170, 176, 190), 0.8)
    sheet.image.alpha_composite(beak.image)
    skull = like(sheet)
    skull.ellipse(20, 22, 17, 16, CREAM)
    marks = like(sheet)
    marks.poly(curve([(4, 14), (12, 4), (24, 4), (35, 14), (24, 13), (12, 14)], 6, True), CAP)
    marks.poly(curve([(0, 21), (12, 19.5), (30, 19.5), (38, 22.5), (30, 22.5), (12, 22.5), (0, 25)], 6, True),
               INK)
    marks.poly(curve([(26, 32), (36, 28), (34, 42), (20, 42), (4, 40), (2, 30), (14, 35)], 6, True),
               (40, 52, 84))
    clip(skull, marks, 0.35)
    skull.shade((255, 255, 255), (206, 202, 222), 6, 40)
    if shut:
        skull.ellipse(26, 20, 5.2, 4.6, (206, 212, 226))
        skull.line(curve([(21.6, 20), (26, 22.6), (30.4, 20)]), INK, 1.2)
    else:
        skull.ellipse(26, 20, 5.4, 5.5, CREAM)
        skull.ellipse(26, 20, 4.5, 4.6, (14, 16, 28))
        skull.ellipse(27.6, 18.2, 1.7, 1.7, (255, 255, 255))
        skull.ellipse(24.6, 22, 0.8, 0.8, (150, 180, 220))
    skull.rim(-1.2, 0.9, (255, 238, 196), 0.75, 0.5)
    sheet.image.alpha_composite(skull.image)
    return sheet.image


def bird(image, x, y, size, way=1, lean=0.0, nod=0.0, reach=(0, 0), flap=None, shut=False):
    """x, y: under the feet. lean turns the body, nod the head, reach moves the head forward and down.
    flap: None with folded wings, or the phase of the wing beat."""
    c, s = math.cos(lean), math.sin(lean)

    def at(bx, by):
        dx, dy = (bx - 58) * size, (by - 96) * size
        return x + way * (dx * c - dy * s), y + dx * s + dy * c

    def lay(sprite, scale, angle, bx, by):
        part = turned(sprite, size / scale, size / scale, angle)
        if way < 0:
            part = part.transpose(Image.FLIP_LEFT_RIGHT)
        px, py = at(bx, by)
        put(image, part, px - part.width / 2, py - part.height / 2)

    box = (x - 90 * size, y - 150 * size, x + 90 * size, y + 14 * size)
    beat = None if flap is None else math.sin(flap * math.tau)
    if beat is None:
        legs = Layer(box, 3)
        for bx in (54, 64):
            legs.line([at(bx, 76), at(bx + 1, 95)], (92, 90, 110), 2.2 * size)
            for toe in (-6, 5, 8):
                legs.line([at(bx + 1, 95), at(bx + 1 + toe, 96.5)], (92, 90, 110), 1.7 * size)
        legs.onto(image)
    else:
        lay_wing(image, box, at, size, beat, (44, 88, 132))
    lay(bird_body(beat is None), 4, lean, 55, 50)
    lay(bird_head(shut), 6, lean + nod, 72 + reach[0], 26 + reach[1])
    if beat is not None:
        lay_wing(image, box, at, size, beat * 0.9 - 0.1, BLUE)


def lay_wing(image, box, at, size, beat, colour):
    """An open wing: up at beat 1, down at -1, the tips lag behind."""
    sheet = Layer(box, 3)
    high = 44 * beat
    edge = curve([at(60, 42), at(56, 40 - high * 0.7), at(40, 34 - high * 1.35), at(20, 38 - high * 1.5),
                  at(14, 48 - high * 1.1),
                  at(20, 54 - high * 0.6), at(36, 58)], 5, True)
    sheet.poly(edge, colour)
    for k in range(5):
        tip = at(16 + k * 7, 42 - high * (1.4 - k * 0.12) + k * 2)
        sheet.line([at(54 - k * 2, 46), tip], mix(colour, (190, 220, 235) if k % 2 else (24, 52, 96), 0.45),
                   1.5 * size)
    sheet.onto(image)


# -- Clawd in the air ------------------------------------------------------------------------------

def lit(clawd, warm=0.6):
    trim(clawd.layer)
    clawd.light(top=(255, 255, 252), bottom=(206, 184, 204))
    clawd.layer.rim(-3, 1.2, (255, 206, 140), warm, 1.4)                          # low sun from the right
    clawd.layer.rim(-1.1, 0.6, (255, 244, 206), 0.9, 0.4)
    return clawd


def string(image, points, width=0.9):
    line = curve(points, 7)
    x0, x1 = min(p[0] for p in line), max(p[0] for p in line)
    y0, y1 = min(p[1] for p in line), max(p[1] for p in line)
    sheet = Layer((x0 - 3, y0 - 3, x1 + 3, y1 + 3), 3)
    sheet.line(line, (250, 240, 226), width)
    sheet.onto(image)


def drift(t):
    """How he and the balloon move: (x of the balloon, y of the balloon, swing of the string)."""
    pressed = 5 * ease(span(t, PERCH, PERCH + 0.15)) - 3 * ease(span(t, PERCH + 0.15, PERCH + 0.6))
    return (150 + 10 * math.sin(t * 0.7) + 3 * math.sin(t * 1.7),
            54 + tilt_up(t) + 3.5 * math.sin(t * 1.1) + pressed,
            0.17 * math.sin(t * 1.35 - 0.8))


def tilt_up(t):
    """The camera looks up a little when the bird comes."""
    return 26 * ease(span(t, ARRIVE + 0.2, PERCH - 0.1))


def sky_view(t):
    """Land and clouds behind him; everything sinks slowly while he climbs."""
    up = tilt_up(t)
    image = country().crop((0, round(50 - t * 3 - up), W, round(50 - t * 3 - up) + H))
    pale = (250, 226, 206), (186, 176, 200)
    for seed, wide, high, x, y, speed, along in ((4, 110, 78, 196, -14, 1.6, 1.2),
                                                 (9, 96, 66, -44, -4, 1.4, 0.9)):
        put(image, cloud(seed, wide, high, 1.3, *pale), x - t * along, y + t * speed + up)
    far_birds(image, t)
    put(image, cloud(13, 170, 170), -138 - t * 2, 76 + t * 5.5 + up)
    put(image, cloud(33, 180, 120), 214 - t * 2.4, 146 + t * 6 + up)
    return image


def far_birds(image, t):
    sheet = Layer((0, 30, W, 140), 3)
    for i in range(6):
        x = 236 - t * 9 - abs(i - 2) * 9 - i * 2
        y = 62 + t * 1.5 + tilt_up(t) + (i - 2) * 6 * (1 if i % 2 else -1) * 0.7
        beat = 2.4 * math.sin(t * 9 + i * 0.8)
        sheet.line([(x - 4, y - beat), (x, y), (x + 4, y - beat)], (74, 84, 122), 0.9)
    sheet.onto(image)


def near_mist(image, t, speed=26.0):
    """Wisps close to the lens slide down as he rises."""
    for i in range(3):
        y = (i * 150 + t * speed) % 430 - 90
        puff(image, (40, 300, 170)[i] + 8 * math.sin(t * 0.4 + i), y, 120, (255, 240, 224), 0.26, 34)


def grade(image, x, y):
    """Evening sun over everything."""
    light = Light((226, 222, 234), 0.40)
    light.lamp(SUN[0] + 20, 96, 230, (90, 56, 14), 1.0)
    light.lamp(x, y, 90, (40, 34, 26))
    return light.on(image)


def floating(t):
    image = sky_view(t)
    bx, by, swing = drift(t)
    wobble = 0.012 * math.sin(t * 2.3)
    if t > PERCH:
        wobble += 0.07 * math.exp(-4 * (t - PERCH)) * math.cos((t - PERCH) * 16)
    kx, ky = red_balloon(image, bx, by, 0.62, 0.06 * math.sin(t * 0.9), wobble)
    hx, hy = kx + math.sin(swing) * 40, ky + math.cos(swing) * 34
    # his legs trail behind the swing
    late = 0.17 * math.sin(t * 1.35 - 1.6)
    looking = keys(t, (0, 0.8), (1.2, 0.8), (1.6, -0.9), (2.5, -0.9), (2.9, 0.9), (PERCH - 0.2, 0.3))
    alarm = t > PERCH + 0.15
    clawd = Clawd(hx - 24 + 40 * math.sin(late) * 0.3, hy + 67, 5.2, tilt=-late * 1.1,
                  squash=-0.03 + 0.02 * math.sin(t * 2.7),
                  eyes="wide" if alarm else "happy" if 0.5 < t < 1.2 or 1.8 < t < 2.4 else "open",
                  look=(looking, -1 if alarm else 0.5 if t < 2.6 else -0.3), blink=bump(t, 2.5, 2.7),
                  arms=((0.2, 1.1 + 0.9 * math.sin(t * 2.2)), (0.1, 7.6)),
                  legs=[0.5 + 0.5 * math.sin(t * 2.6 + i * 1.7) for i in range(4)])
    lit(clawd)
    hand = clawd.at(13.1, -2.3)
    string(image, [(kx, ky), (kx + (hand[0] - kx) * 0.35 - 5 * math.cos(t * 1.2), mix(ky, hand[1], 0.4)),
                   (hand[0] - 1.5 * math.sin(t), mix(ky, hand[1], 0.8)), hand])
    clawd.onto(image)
    string(image, [hand, (hand[0] + 3, hand[1] + 10), (hand[0] + 5 + 4 * math.sin(t * 1.9), hand[1] + 22),
                   (hand[0] + 3 + 7 * math.sin(t * 1.9 - 0.8), hand[1] + 34)])
    if t > ARRIVE:
        visitor(image, t, bx, by - 38.6 * (1 - wobble))
    near_mist(image, t)
    return grade(image, hx, hy + 30)


def visitor(image, t, x, y):
    """A long curve out of the sun, brakes with open wings, and sits."""
    u = ease_out(span(t, ARRIVE, PERCH))
    if u < 1:
        px, py = mix(352, x, u), mix(120, y, u) - 70 * math.sin(u * math.pi) * (1 - u * 0.4)
        brake = ease(span(u, 0.7, 1))
        bird(image, px, py, 0.34, -1, lean=-0.35 * brake + 0.15, flap=t * (3.4 + 2 * brake), nod=0.3 * brake)
    else:
        settle = math.exp(-5 * (t - PERCH)) * math.sin((t - PERCH) * 18)
        bird(image, x, y, 0.34, -1, lean=0.2 * settle, nod=0.5 * ease(span(t, PERCH + 0.3, PERCH + 0.5)),
             reach=(1, 2))


# -- a closer look ---------------------------------------------------------------------------------

@still
def far_below():
    """Straight down past the balloon: fields, out of focus."""
    image = country().crop((30, 176, 230, 326)).resize((W, H), Image.BICUBIC)
    image = soften(image, 5)
    puff(image, 40, 60, 110, (250, 232, 214), 0.5, 60)
    puff(image, 290, 200, 100, (244, 226, 214), 0.45, 60)
    glow(image, 320, 0, 220, (96, 60, 22), 0.9)
    return image


@kept
def big_rubber():
    """The balloon as large as the screen allows, 288 x 360."""
    return rubber(5).resize((288, 360), Image.LANCZOS)


def stare(t):
    """The bird's face, the thin skin, and somebody small behind it."""
    u = t - CLOSE
    image = far_below()
    tap = t - TOK
    shiver = math.exp(-4 * tap) * math.sin(tap * 26) if tap > 0 else 0
    lean_in = ease(span(u, 2.35, 3.1))
    strike = ease(span(t, POP - 0.21, POP - 0.07))
    left, top = 160 - 144, 90 + 1.5 * math.sin(t * 1.4) + 2 * shiver
    part = big_rubber()
    if abs(shiver) > 0.03:
        part = part.resize((round(288 * (1 + 0.02 * shiver)), round(360 * (1 - 0.02 * shiver))), Image.BILINEAR)
    behind(image, part, left, top, t, tap)
    foot = top + 9.6 * (1 - 0.02 * shiver)
    # its weight makes a dent
    puff(image, 166, foot + 5, 34, (110, 4, 30), 0.55, 9)

    # Head: look, tilt, look from the other side, tap, think, wind up, strike.
    nod = keys(u, (0, 0.55), (0.25, 0.55), (0.45, -0.25), (0.8, -0.25), (1.0, 0.75), (1.35, 0.75), (1.55, 0.95),
               (1.7, 0.6),
               (2.0, 0.0), (2.35, 0.0), (2.6, 0.7), (3.1, 0.35)) + 0.6 * strike
    down = keys(u, (0, 6), (0.45, 9), (1.0, 14), (1.35, 12), (1.55, 44), (1.7, 10), (2.0, 0), (2.35, 0),
                (2.6, 12), (3.2, -7)) + 58 * strike
    ahead = keys(u, (0, 4), (1.0, 8), (1.35, 6), (1.55, 14), (1.7, 5), (2.0, 0), (2.6, 7),
                 (3.2, -5)) + 26 * strike
    body = (0.16 * math.sin(min(u, 1) * 3) + 0.42 * bump(u, 1.33, 1.77) - 0.22 * lean_in + 0.72 * strike
            + 0.015 * math.sin(t * 9))
    bird(image, 160, foot + 2, 1.02, 1, lean=body, nod=nod, reach=(ahead, down),
         shut=2.08 < u < 2.2 or 0.62 < u < 0.7)
    if 0 <= tap < 0.35:
        ring = Layer((140, foot - 50, 280, foot + 50), 2)
        for k in range(5):
            a = -2.3 + k * 0.5
            d = 9 + tap * 60
            ring.line([(204 + math.cos(a) * d, foot + 7 + math.sin(a) * d),
                       (204 + math.cos(a) * (d + 7), foot + 7 + math.sin(a) * (d + 7))],
                      (255, 244, 226, round(255 * (1 - tap / 0.35))), 1.6)
        ring.onto(image)
    image = Light((230, 224, 232), 0.42).lamp(300, 10, 230, (90, 56, 16)).on(image)
    if TOK + 0.35 < t < POP - 0.12:
        bubble(image, 82, 206, "please don't.", 16, (134, 180), t - TOK - 0.35)
    return image


def behind(image, part, left, top, t, tap):
    """Clawd hangs below: we see him darkly through the red skin."""
    skin_now = part.copy()
    scared = tap > 0.05
    clawd = Clawd(172 - left, 214 - top + 3 * math.sin(t * 1.35), 6.2, tilt=0.06 * math.sin(t * 1.35),
                  eyes="wide" if scared else "open",
                  look=(0.3 * math.sin(t * 2), -1), arms=((0.2, 3 if scared else 1), (0.1, 7)), colour=(196, 60,
                          40),
                  squash=-0.08 * bump(tap, 0,
                                      0.3), legs=[0.5 + 0.5 * math.sin(t * 2.6 + i * 1.7) for i in range(4)])
    trim(clawd.layer, skin_now.size)
    ghost = clawd.layer.flat(blur=0.9, alpha=0.62)
    skin_now.alpha_composite(ghost, (max(0, clawd.layer.x), max(0, clawd.layer.y)))
    put(image, skin_now, left, top)


# -- pop -------------------------------------------------------------------------------------------

def bang(image, x, y, age):
    """Flash, ring and torn rubber."""
    if age < 0.3:
        glow(image, x, y, 60 + age * 460, (255, 236, 200), 1.6 * (1 - age / 0.3))
    rng = random.Random(9)
    sheet = Layer((0, 0, W, H), 2)
    if age < 0.34:
        v = age / 0.34
        for k in range(16):
            a = k / 16 * math.tau + 0.1
            d0, d1 = 30 + 90 * ease_out(v), 44 + 112 * ease_out(v)
            sheet.line([(x + math.cos(a) * d0, y + math.sin(a) * d0),
                        (x + math.cos(a) * d1, y + math.sin(a) * d1)],
                       (255, 250, 236, round(230 * (1 - v))), 2.4 * (1 - v) + 0.4)
    for k in range(15):                                                                 # rags, spinning down
        a, v = rng.uniform(0, 6.28), rng.uniform(60, 210)
        px = x + math.cos(a) * v * (1 - math.exp(-3 * age)) / 2
        py = y + math.sin(a) * v * (1 - math.exp(-3 * age)) / 2 + 34 * age * age + 8 * math.sin(age * 5 + k)
        spin, r = age * rng.uniform(5, 12) + k, rng.uniform(3, 8)
        thin = 0.35 + 0.65 * abs(math.cos(spin * 1.3))
        rag = [(px + math.cos(spin + q) * r * l, py + math.sin(spin + q) * r * l * thin)
               for q, l in ((0, 1.2), (1.1, 0.7), (2.2, 1), (3.4, 0.5), (4.6, 0.9))]
        sheet.poly(curve(rag, 4, True), mix((226, 36, 46), (255, 130, 100), clamp(math.sin(spin))))
        sheet.line([rag[0], rag[1]], (255, 190, 170), 0.6)
    sheet.onto(image)


def hanging(t):
    """Nothing holds him any more. It takes him a moment to notice."""
    age = t - POP
    image = sky_view(CLOSE)
    bx, by, _ = drift(CLOSE)
    fall = max(0.0, t - DROP)
    sink = 560 * fall * fall
    x, feet = 172, 222 + 2 * math.sin(age * 9) * math.exp(-3 * age) + sink
    look = keys(age, (0.1, 0), (0.25, 0.7), (0.55, 0.7), (0.72, 0)), keys(age, (0, -1), (0.55, -1), (0.72, 0.1))
    down = 0.95 < age < 1.12
    clawd = Clawd(x, feet, 5.2, squash=-0.06 * bump(age, 0, 0.2) - 0.24 * ease(fall * 5),
                  tilt=0.02 * math.sin(age * 7),
                  eyes="wide" if age < 0.6 or age > 1.12 else "open", look=(0,
                          1) if down else look, blink=bump(age, 0.78, 0.92),
                  arms=((0.1, 1.0 + 3 * ease(fall * 6)),
                        (0.1, 7.6 - 3 * ease(span(age, 0.5, 0.8)) + 2 * ease(fall * 6))),
                  legs=[0.5 + 0.5 * math.sin(t * (3 + 24 * (age > 1.1)) + i * 1.7) for i in range(4)])
    lit(clawd)
    hand = clawd.at(13.1, 4.4 - 7.0 * (1 - ease(span(age, 0.5, 0.8))) - 0.8)
    # the string sinks over his arm
    limp = ease(span(age, 0.05, 0.5))
    clawd.onto(image)
    string(image, [(mix(bx, hand[0] + 16, limp), mix(by + 44, hand[1] + 34, limp)),
                   (hand[0] + 13 * limp, hand[1] + mix(-22, 12, limp)),
                   (hand[0] + 4 * limp, hand[1] - 3 * limp), hand, (hand[0] - 3, hand[1] + 10),
                   (hand[0] - 2 + 3 * math.sin(age * 5), hand[1] + 22)])
    gone = ease_in(span(age, 0.0, 1.2))
    bird(image, bx - 10 - 150 * gone - age * 20, by - 41 - 46 * bump(age, 0, 1.6) - 50 * gone, 0.34, -1,
         lean=0.5 * math.exp(-3 * age), flap=t * 6.5,
         nod=-0.4)
    image = grade(image, x, 190)
    bang(image, bx, by, age)
    return image


# -- the fall --------------------------------------------------------------------------------------

def plunge(p, t):
    """The land rushing up, p = 0..1 through the fall: the camera tips forward, turns and dives at a haystack."""
    near = 1.05 * 4.6 ** (p ** 1.25)
    roll = 0.42 * p * p + 0.05 * p * math.sin(t * 5)
    hay = (168, 268)
    goal = (hay[0] - 74 / near, hay[1] - 76 / near)
    dive = ease(p * 1.15)
    cx, cy = mix(160 + 1.2 * math.sin(t * 39) * (1 - p), goal[0], dive), mix(HORIZON + 32, goal[1], dive)
    c, s = math.cos(roll) / near, math.sin(roll) / near
    image = country().transform((W, H), Image.AFFINE, (c, s, cx - c * W / 2 - s * H / 2,
                                                       -s, c, cy + s * W / 2 - c * H / 2), Image.BICUBIC)
    image = soften(image, 1.2 + 1.2 * p)
    dx, dy = (hay[0] - cx) * near, (hay[1] - cy) * near
    x, y = W / 2 + dx * math.cos(roll) - dy * math.sin(roll), H / 2 + dx * math.sin(roll) + dy * math.cos(roll)
    size = 3.4 * near
    stack = Layer((x - size * 3, y - size * 2, x + size * 3, y + size * 2), 3)
    stack.ellipse(x - size * 0.7, y + size * 0.35, size * 1.5, size * 0.6, (52, 74, 62, 150))
    stack.ellipse(x, y, size, size * 0.8, (196, 150, 74))
    stack.ellipse(x + size * 0.14, y - size * 0.14, size * 0.74, size * 0.56, (236, 196, 108))
    stack.ellipse(x + size * 0.2, y - size * 0.24, size * 0.38, size * 0.26, (255, 226, 150))
    return stack.onto(image, blur=0.8)


def tumble(t):
    """The camera falls beside him, and the land comes nearer and nearer."""
    u = t - (DROP + 0.35)
    whole = FIELD - DROP - 0.35
    image = plunge(clamp(u / whole), t)
    for seed, w, h, x, speed, start in ((4, 150, 90, 190, 300, 60), (9, 130, 80, -50, 340, 230),
                                        (13, 130, 90, 70, 380, 470)):
        put(image, rushing(seed, w, h), x, (start - u * speed) % 560 - 260)
    wind = Layer(scale=1)
    rng = random.Random(12)
    for _ in range(15):
        x, long, wide = rng.uniform(0, W), rng.uniform(50, 130), rng.uniform(1.4, 3.6)
        y = (rng.uniform(0, 400) - u * rng.uniform(700, 1000)) % 400 - 130
        wind.poly([(x, y), (x + wide, y + long * 0.6), (x, y + long), (x - wide, y + long * 0.6)],
                  (255, 250, 240, 95))
    wind.onto(image, blur=1.2)
    x = 160 + 15 * math.sin(t * 4.3)
    feet = keys(u, (0, 60), (0.45, 196), (0.8, 178), (whole, 190)) + 3 * math.sin(t * 13)
    # a look down, a look at us
    peek = bump(u, 0.55, 0.95)
    clawd = Clawd(x, feet, 7.6, squash=-0.13 + 0.03 * math.sin(t * 17), tilt=0.24 * math.sin(t * 5.2 + 0.6),
                  eyes="wide",
                  look=(0.9 * math.sin(t * 4), 1.0 * peek - 0.2), arms=((0.5, 5.4 + 1.4 * math.sin(t * 19)),
                          (0.5, 5.4 - 1.4 * math.sin(t * 19))),
                  legs=[0.9 + 0.9 * math.sin(t * 21 + i * 1.6) for i in range(4)])
    lit(clawd)
    hand = clawd.at(13.4, 0)
    clawd.onto(image)
    string(image, [hand] + [(hand[0] + 5 * k * math.sin(t * 9 - k * 0.9) * 0.55 + k,
                             hand[1] - 13 * k) for k in range(1, 7)], 1.1)
    close = rushing(33, 260, 130)
    put(image, close, -190, 300 - (u * 760) % 900)
    put(image, close, 214, 620 - (u * 820) % 900)
    image = Light((232, 226, 234), 0.40).lamp(320, 120, 230, (84, 52, 14)).on(image)
    # into the last cloud
    white = ease_in(span(u, whole - 0.22, whole))
    if white:
        image = Image.blend(image, Image.new("RGB", (W, H), (255, 246, 232)), white)
    return image


# -- the hay ---------------------------------------------------------------------------------------

STACK = 150


@kept
def meadow():
    """A mown field in the last light, seen from close to the ground."""
    image = gradient([(0, (96, 142, 190)), (0.3, (176, 192, 204)), (0.56, (250, 214, 170)),
                      (1, (250, 214, 170))])
    glow(image, 286, 118, 190, (110, 64, 20), 1.0)
    for args, x, y in (((9, 150, 80), -60, 30), ((33, 120, 52, 1.2), 120, 66), ((13, 190, 116), 190, -26)):
        put(image, cloud(*args), x, y)
    glow(image, 286, 118, 40, (150, 120, 76), 0.9)
    trees = Layer()
    fill_down(trees, ridge(14, 142, 20, 4, 0.5), (152, 152, 164))
    line = ridge(27, 146, 9, 3, 0.6)
    fill_down(trees, line, (98, 124, 116))
    rng = random.Random(6)
    for x, y in line:
        if rng.random() < 0.8:
            r = rng.uniform(2, 6) * (1.5 if x < 90 else 0.8)
            trees.ellipse(x, y, r, r, (84, 112, 106))
            trees.ellipse(x + r * 0.4, y - r * 0.4, r * 0.5, r * 0.5, (166, 164, 118))
    trees.onto(image, blur=0.7)
    field = Layer((0, 138, W, H), 2)
    field.rect(0, 144, W, H, (158, 156, 88))
    # swaths run to the horizon
    for k in range(-26, 27):
        a, b = 160 + k * 5, 160 + k * 44
        field.poly([(a, 144), (a + 2.4, 144), (b + 22, H), (b, H)],
                   (190, 178, 100) if k % 2 else (142, 148, 84))
    field.shade((255, 236, 220), (196, 196, 180), 144, H)
    for _ in range(1500):
        v = rng.random() ** 0.6
        x, y, long = rng.uniform(-4, W), 146 + v * 96, 1.5 + v * 7
        tone = mix((226, 206, 122), (112, 124, 70), rng.random())
        field.line([(x, y), (x + rng.uniform(-0.5, 0.5) * long, y - long)], tone, 0.5 + 0.6 * v)
    field.onto(image, blur=0.4)
    # more stacks far away
    for x, y, r in ((44, 158, 9), (246, 154, 7), (292, 164, 12)):
        shadow(image, x - r * 1.6, y + r * 0.5, r * 2.6, r * 0.3, 0.5)
        far = Layer((x - r * 2, y - r * 2, x + r * 2, y + r), 3)
        far.poly(curve([(x - r * 1.1, y + r * 0.5), (x - r * 0.8, y - r * 0.6), (x, y - r * 1.4),
                        (x + r * 0.8, y - r * 0.6), (x + r * 1.1, y + r * 0.5)], 6), (204, 170, 92))
        skin(far, x + r * 0.7, y - r * 0.8, r * 2.2, r * 2.2,
             ((0, (255, 226, 140)), (0.5, (206, 166, 88)), (1, (122, 104, 90))))
        far.onto(image)
    return image


@kept
def haystack():
    """Thousands of straws, 220 x 150, foot in the middle at (110, 140)."""
    sheet = Layer((0, 0, 220, 150), 2)
    outline = curve([(12, 142), (18, 112), (38, 76), (66, 44), (96, 26), (124, 26), (154, 44), (182, 76),
                     (202, 112), (208, 142)], 8)
    heap = like(sheet)
    heap.poly(outline, (206, 166, 88))
    skin(heap, 168, 46, 170, 140, ((0, (255, 224, 132)), (0.4, (222, 178, 88)), (0.75, (164, 122, 78)),
                                   (1, (104, 82, 84))))
    straw = like(sheet)
    rng = random.Random(23)
    for _ in range(1900):
        x, y = rng.uniform(10, 210), rng.uniform(24, 146)
        # they hang down the sides
        slope = (x - 110) / 100
        long = rng.uniform(6, 17)
        a = math.pi / 2 - slope * 0.9 + rng.gauss(0, 0.45)
        sun = clamp(0.35 + slope * 0.4 + (90 - y) / 160 + rng.uniform(-0.4, 0.4))
        straw.line([(x, y), (x + math.cos(a) * long, y + math.sin(a) * long)],
                   mix((132, 96, 66), (255, 232, 148), sun) + (170,), rng.uniform(0.6, 1.3))
    clip(heap, straw, 0.2)
    heap.rim(-2, 1.4, (255, 240, 176), 0.6, 1.2)
    sheet.image.alpha_composite(heap.image)
    # loose ends on the outline
    for _ in range(170):
        x, y = outline[rng.randrange(len(outline))]
        a, long = rng.uniform(-2.8, -0.3), rng.uniform(3, 9)
        sheet.line([(x, y), (x + math.cos(a) * long, y + math.sin(a) * long)],
                   mix((190, 150, 84), (255, 234, 158), clamp(x / 220 + rng.uniform(-0.3, 0.3))), 0.7)
    # the foot frays into the stubble
    for _ in range(240):
        x = rng.uniform(4, 216)
        a, long = rng.uniform(-2.9, -0.2), rng.uniform(4, 13)
        y = 143 + rng.uniform(-2, 4)
        sheet.line([(x, y), (x + math.cos(a) * long, y + math.sin(a) * long)],
                   mix((112, 90, 62), (232, 196, 116), clamp(x / 300 + rng.uniform(-0.2, 0.3))), 0.9)
    return sheet.image


def straws(image, x, y, age):
    """Hay in the air. It is light: it rises fast and comes down slowly, turning."""
    if not 0 < age < 3.2:
        return
    rng = random.Random(31)
    sheet = Layer(scale=2)
    for _ in range(170):
        a, v, late = rng.uniform(0.35, 2.79), rng.uniform(130, 520), rng.uniform(0.6, 1.3)
        far = (1 - math.exp(-3.2 * age)) / 3.2
        px = x + math.cos(a) * v * far + 9 * math.sin(age * 2.4 + v)
        py = y - math.sin(a) * v * far + 24 * late * age ** 1.7
        if py > 226 or age > 2.4 * late + 0.7:
            continue
        turn, long = age * rng.uniform(-6, 6) + v, rng.uniform(4, 10)
        dx, dy = math.cos(turn) * long / 2, math.sin(turn) * long / 2
        sheet.line([(px - dx, py - dy), (px + dx, py + dy)], mix((190, 146, 78), (255, 236, 156), rng.random()),
                   rng.uniform(0.8, 1.5))
    sheet.onto(image)


def landing(t):
    """Fwump. Then two eyes, then a guest who has learned nothing."""
    age = t - HIT
    image = meadow().copy()
    near = clamp(1 + age / 0.55) if age < 0 else 0
    squeeze = 0.34 * math.exp(-4.2 * age) * math.cos(age * 13) if age > 0 else 0
    shake = 3 * math.exp(-8 * age) * math.sin(age * 40) if age > 0 else 0
    wide = 1 + squeeze * 0.55 + 0.004 * math.sin(t * 2)
    high = 1 - squeeze
    base = 224
    shadow(image, STACK - 46, base - 2, 150, 9, 0.6)
    part = haystack().resize((round(220 * wide), round(150 * high)), Image.BILINEAR, reducing_gap=2)
    # where he sits in it
    crown = base - 106 * high
    # he has knocked its hat off
    if age > 0:
        part.paste((0, 0, 0, 0), (0, 0, part.width, round(52 * high)))

    up = ease(span(t, PEEP, PEEP + 0.35)) + 0.12 * bump(t, PEEP + 0.25, PEEP + 0.6)
    popped = ease(span(t, PEEP + 0.75, PEEP + 1.0))
    if age < 0:
        feet, squash, tilt = mix(-20, crown + 6, near ** 1.5), -0.2, 0.05 * math.sin(t * 20)
    else:
        feet, squash, tilt = crown + 86 - 47 * up - 14 * popped, 0.05 * squeeze - 0.05 * bump(t, PEEP + 0.7,
                PEEP + 1.1), 0.03 * math.sin(t * 1.5)
    guest = t > GUEST + 0.5
    side = keys(t, (PEEP + 0.35, 0), (PEEP + 0.5, -1), (PEEP + 0.62, -1), (PEEP + 0.75, 1))
    stare_up = ease(span(t, GUEST + 0.62, GUEST + 0.85))
    happy = PEEP + 0.85 < t < GUEST + 0.42
    clawd = Clawd(STACK, feet, 6.4, squash=squash + (0.09 * bump(t, GUEST + 0.45, GUEST + 0.75)), tilt=tilt,
                  eyes="wide" if age < 0 or t > GUEST + 0.85 else "happy" if happy else "open",
                  look=(side if t < PEEP + 0.8 else 0.5 * stare_up, -stare_up if guest else 0), blink=bump(t,
                          PEEP + 0.15, PEEP + 0.35),
                  arms=((0.4, 5 + math.sin(t * 20)), (0.4, 5 - math.sin(t * 20))) if age < 0 else ((0.1,
                          1.5 * popped), (0.1, 1.5 * popped)),
                  legs=[0.8 + 0.8 * math.sin(t * 21 + i * 1.6) for i in range(4)] if age < 0 else (0, 0, 0, 0))
    lit(clawd)
    left, top = round(STACK - part.width / 2 + shake), round(base - 142 * high)
    if age < 0:
        put(image, part, left, top)
        shadow(image, STACK, crown + 4, 44 * near, 8, 0.55 * near)
        clawd.onto(image)
    else:
        put(image, part, left, top)
        hole = Layer((STACK - 60, crown - 8, STACK + 60, crown + 30), 2)
        hole.ellipse(STACK, crown + 16, 44, 7, (92, 62, 58, 235))
        hole.onto(image, blur=1.6)
        # now he is in front of them
        if t >= PEEP:
            straws(image, STACK, crown + 8, age)
        cut_below(clawd, crown + 17)
        clawd.onto(image)
        nest(image, STACK + shake, crown, t)
        hair(image, clawd, t)
    if t < PEEP:
        straws(image, STACK, crown + 8, age)
    if age > 0:
        for k in range(7):                                                                             # chaff
            v = ease_out(age / 1.4)
            puff(image, STACK + (k - 3) * (15 + 30 * v), crown + 4 - (26 + 13 * (k % 3)) * v, 22 + 30 * v,
                 (255, 236, 184), 0.85 * (1 - v))
    if t > GUEST - 0.5:
        guest_bird(image, clawd, t)
    rag(image, t)
    return Light((236, 226, 226), 0.42).lamp(310, 110, 240, (80, 48, 10)).on(image)


def nest(image, x, y, t):
    """The rim of the hole he made, in front of him."""
    sheet = Layer((x - 80, y - 14, x + 80, y + 40), 3)
    rng = random.Random(2)
    for i in range(230):
        px = rng.uniform(-58, 58)
        a, long = rng.uniform(-2.5, -0.6), rng.uniform(6, 16)
        sway = 0.06 * math.sin(t * 2 + px)
        py = y + 17 + i / 230 * 13 - 6 * math.cos(px / 30)
        tone = mix((150, 108, 68), (255, 232, 148), clamp(rng.random() * 0.75 + px / 200 + i / 900))
        sheet.line([(x + px, py), (x + px + math.cos(a + sway) * long, py + math.sin(a + sway) * long * 0.8)],
                   tone, rng.uniform(0.8, 1.5))
    sheet.onto(image)


def cut_below(clawd, y):
    """What is deep in the hay is not seen."""
    sheet = clawd.layer
    row = round((y - sheet.y) * sheet.s)
    if row < sheet.image.height:
        sheet.image.paste((0, 0, 0, 0), (0, max(0, row), sheet.image.width, sheet.image.height))


def hair(image, clawd, t):
    """Straws on his head."""
    x0, y0 = clawd.at(0, 0)
    sheet = Layer((x0 - 14, y0 - 18, x0 + 96, y0 + 16), 3)
    for bx, a, long in ((1.6, -2.2, 13), (2.4, -1.2, 10), (4.6, -2.7, 14), (8.8, -0.6, 13), (9.6, -1.7, 11),
                        (10.8, -0.3, 10)):
        px, py = clawd.at(bx, 0.5)
        a += 0.05 * math.sin(t * 2.2 + bx)
        sheet.line([(px - math.cos(a) * 3, py - math.sin(a) * 3),
                    (px + math.cos(a) * long, py + math.sin(a) * long)], (232, 192, 104), 1.4)
        sheet.line([(px, py - 0.5), (px + math.cos(a) * long, py + math.sin(a) * long - 0.5)], (255, 240, 176),
                   0.5)
    sheet.onto(image)


def guest_bird(image, clawd, t):
    u = ease_out(span(t, GUEST - 0.5, GUEST + 0.45))
    x, y = clawd.at(6.4, 0.2)
    if u < 1:
        brake = ease(span(u, 0.7, 1))
        bird(image, mix(350, x, u), mix(10, y, u) - 26 * math.sin(u * math.pi), 0.42, -1,
             lean=0.15 - 0.4 * brake, flap=t * (3.4 + 2 * brake), nod=0.3 * brake)
        return
    look = t - GUEST - 0.45
    nod = keys(look, (0.1, 0), (0.3, 0.8), (0.62, 0.8), (0.75, 0.4), (0.95, 0.4))
    down = keys(look, (0.1, 0), (0.3, 16), (0.62, 16), (0.75, 20))
    settle = math.exp(-6 * look) * math.sin(look * 20)
    bird(image, x, y, 0.42, -1, lean=0.16 * settle + 0.12 * ease(span(look, 0.1, 0.3)), nod=nod,
         reach=(8 * ease(span(look, 0.1, 0.3)), down))


def rag(image, t):
    """The last bit of the balloon comes down like a leaf."""
    v = t - HIT - 0.2
    if v < 0:
        return
    x = 84 + 26 * math.sin(v * 2.1) * math.exp(-0.2 * v)
    y = min(-20 + v * 62, 206)
    a = 0.7 * math.cos(v * 2.1) if y < 206 else 0.1
    sheet = Layer((x - 24, y - 16, x + 24, y + 26), 3)
    c, s = math.cos(a), math.sin(a)

    def at(bx, by):
        return x + bx * c - by * s, y + bx * s + by * c

    tail = [at(0, 6), at(-3, 11), at(2 + 3 * math.sin(v * 5), 16), at(4 * math.sin(v * 5 - 1), 22)]
    # the knot still has its bit of string
    sheet.line(curve(tail), (250, 240, 226), 0.9)
    sheet.poly(curve([at(-1.5, 4), at(-9, -1), at(-11, -8), at(-5, -5), at(-2, -11), at(3, -5), at(10, -9),
                      at(8, 0), at(1.5, 4)], 3, True), (222, 40, 50))
    sheet.poly([at(1.5, 3), at(3, -4), at(9, -7), at(7, 0)], (255, 120, 100))
    sheet.ellipse(*at(0, 5), 2.2, 1.8, (166, 18, 40))
    sheet.onto(image)


@functools.lru_cache(maxsize=1)
def prepare():
    """Paints all sheets before the film needs them."""
    for t in (0.0, ARRIVE + 0.1, CLOSE, POP, DROP + 0.4, HIT + 0.1):
        shot(t)
    rushing(33, 260, 130)


def shot(t):
    if t < CLOSE:
        return floating(t)
    if t < POP:
        return stare(t)
    if t < DROP + 0.35:
        return hanging(t)
    return tumble(t) if t < FIELD else landing(t)


def draw(t, length):
    prepare()
    return shot(t)
