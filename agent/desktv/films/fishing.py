"""Dawn on still water: Clawd thinks nothing bites today. Below him somebody huge brings a present."""
import functools
import math
import random

from PIL import Image, ImageDraw

from ..clawd import Clawd
from ..stage import (H, W, Layer, Light, bubble, clamp, ease, ease_out, fill_down, glow, gradient,
                     mix, noise, put, ridge, soften, span, still)
from ._kit_b import bump, clip, curve, kept, keys, like, puff, ribbon, skin, trim, turned

LEVEL, SHORE = 106, 88                 # the cut through the water, and the far shore
SUN = (20, 62)
BOAT, FLOAT = 108, 236                 # where the boat and the float lie
COMES, CLOSE, BACK = 1.9, 5.5, 8.4     # the giant arrives, his face, the wide shot again
BITE, YANK, PROUD = BACK + 0.5, 10.9, 12.2
RISE, SEEN = PROUD + 1.0, PROUD + 2.5   # behind his back; he feels watched
LENGTH = 16.0
GOLD = ((0, (255, 253, 214)), (0.35, (255, 214, 92)), (0.75, (232, 146, 34)), (1, (150, 78, 18)))


# -- above the water -------------------------------------------------------------------------------

@kept
def morning():
    image = gradient([(0, (120, 152, 196)), (0.14, (176, 186, 206)), (0.27, (244, 204, 184)),
                      (0.37, (255, 226, 184)), (1, (255, 226, 184))])
    glow(image, *SUN, 150, (120, 74, 34), 0.9)
    glow(image, *SUN, 52, (130, 110, 70), 0.9)
    disc = Layer((SUN[0] - 16, SUN[1] - 16, SUN[0] + 16, SUN[1] + 16), 4)
    disc.ellipse(*SUN, 9, 9, (255, 255, 244))
    disc.onto(image, blur=0.8)
    wisps = Layer(scale=1)
    rng = random.Random(3)
    for _ in range(26):
        x, y = rng.uniform(-20, W), rng.uniform(6, 44)
        wisps.ellipse(x, y, rng.uniform(16, 50), rng.uniform(1, 3), (255, 232, 214, 70))
    wisps.onto(image, blur=2.4)
    for seed, base, tall, colour, trees in ((5, 82, 34, (190, 186, 206), 0), (12, 86, 26, (150, 158, 188), 1),
                                            (31, 90, 15, (104, 126, 156), 2)):
        hills = Layer()
        line = ridge(seed, base, tall, 3, 0.5)
        fill_down(hills, line, colour)
        if trees:
            for x, y in line[::1 if trees == 1 else 2]:
                high = rng.uniform(3, 6) * trees
                hills.poly([(x - high * 0.22, y + 2), (x + rng.uniform(-0.5, 0.5), y - high),
                            (x + high * 0.22, y + 2)], colour)
        hills.onto(image)
        for _ in range(9):                                        # mist lies in front of each row
            puff(image, rng.uniform(-10, W), base + 3, rng.uniform(40, 80), (255, 226, 204), 0.5, 8)
    # The lake up to the far shore mirrors it all.
    mirror = image.crop((0, SHORE - 34, W, SHORE)).transpose(Image.FLIP_TOP_BOTTOM).resize((W,
            LEVEL + 14 - SHORE))
    image.paste(Image.blend(mirror, Image.new("RGB", mirror.size, (150, 190, 198)), 0.35), (0, SHORE))
    glints = Layer()
    for i in range(90):
        y = SHORE + 1 + rng.random() ** 1.5 * 20
        x, half = rng.uniform(-10, W + 10), rng.uniform(2, 9) * (0.4 + (y - SHORE) / 14)
        glints.line([(x - half, y), (x + half, y)], rng.choice(((255, 240, 214, 90), (110, 150, 172, 80))), 0.7)
    glints.onto(image)
    reeds(image, rng)
    return image


def reeds(image, rng):
    """At the right edge, half in the mist."""
    sheet = Layer((256, 20, W + 4, 120), 3)
    for i in range(15):
        x = 278 + i * 3.4 + rng.uniform(-3, 3)
        top, lean = rng.uniform(34, 70), rng.uniform(-9, 5)
        line = curve([(x, 112), (x + lean * 0.3, 84), (x + lean, top)], 5)
        colour = mix((92, 116, 104), (134, 142, 110), rng.random())
        left, right = ribbon(line, [1.5 * (1 - v / len(line)) + 0.2 for v in range(len(line))])
        sheet.poly(left + right[::-1], colour)
        if i % 3 == 0:
            a, b = line[-3], line[-1]
            sheet.line([a, b], (112, 76, 58), 3.4)
            sheet.line([(a[0] - 0.8, a[1]), (b[0] - 0.8, b[1] + 1)], (186, 130, 96), 0.9)
            sheet.line([b, (b[0] + lean * 0.05, b[1] - 6)], colour, 0.7)
    sheet.rim(1, 0.4, (255, 226, 180), 0.6, 0.3)
    sheet.onto(image)


# -- below the water -------------------------------------------------------------------------------

@kept
def deep():
    image = gradient([(0, (150, 206, 184)), (0.44, (136, 200, 180)), (0.50, (84, 162, 158)),
                      (0.66, (38, 110, 130)),
                      (0.84, (18, 66, 98)), (1, (10, 38, 70))])
    glow(image, 90, LEVEL - 4, 170, (70, 60, 30), 0.8, 70)
    rng = random.Random(9)
    far = Layer()                                               # weed and rocks lost in the haze
    fill_down(far, ridge(44, 226, 34, 5, 0.5), (24, 78, 104))
    for _ in range(26):
        x, tall = rng.uniform(-5, W), rng.uniform(26, 80)
        line = curve([(x, 236), (x + rng.uniform(-9, 9), 236 - tall * 0.5),
                      (x + rng.uniform(-9, 9), 236 - tall)])
        left, right = ribbon(line, [3 * (1 - v / len(line)) + 0.4 for v in range(len(line))])
        far.poly(left + right[::-1], (26, 88, 106))
    far.onto(image, blur=2.6)
    bed = Layer(scale=2)
    floor = ridge(61, 236, 16, 5, 0.45)
    fill_down(bed, floor, (78, 108, 104))
    bed.shade((255, 255, 255), (80, 110, 140), 218, H)
    for _ in range(46):
        stone(bed, rng.uniform(0, W), rng.uniform(228, 241), rng.uniform(2, 9))
    lost(bed)
    bed.onto(image)
    return image


def stone(sheet, x, y, r):
    lump = Layer((x - r - 2, y - r - 2, x + r + 2, y + r + 2), sheet.s)
    lump.poly(curve([(x - r, y + r * 0.4), (x - r * 0.7, y - r * 0.5), (x + r * 0.2, y - r * 0.8), (x + r, y),
                     (x + r * 0.8, y + r * 0.6)], 5, True), (90, 110, 116))
    skin(lump, x - r * 0.3, y - r * 0.8, r * 1.7, r * 1.5,
         ((0, (164, 200, 180)), (0.4, (84, 122, 126)), (1, (24, 52, 78))))
    sheet.image.alpha_composite(lump.image, (max(0, (lump.x - sheet.x) * sheet.s), max(0,
            (lump.y - sheet.y) * sheet.s)),
                                (max(0, -(lump.x - sheet.x) * sheet.s), max(0, -(lump.y - sheet.y) * sheet.s)))


def lost(bed):
    """What sank before: a mossy pair of brackets and an anchor."""
    for x, string, size in ((40, "{", 40), (286, "}", 32)):
        sign = like(bed)
        sign.text(x + 2, 236 - size, string, size, (60, 84, 92))
        sign.text(x, 236 - size, string, size, (128, 160, 150))
        sign.shade((255, 255, 255), (80, 110, 140), 200, 236)
        moss = like(bed)
        rng = random.Random(x)
        for _ in range(22):
            moss.ellipse(x + rng.uniform(-12, 12), 236 - size * rng.uniform(0.1, 1), 2.6, 2, (62, 124, 88, 200))
        clip(sign, moss)
        sign.rim(1, 1, (190, 226, 196), 0.6, 0.4)
        bed.image.alpha_composite(sign.image)
    iron = like(bed)
    iron.line([(170, 206), (178, 232)], (92, 96, 104), 3)
    iron.line([(165, 212), (177, 208)], (92, 96, 104), 2.4)
    iron.line(curve([(160, 224), (166, 235), (179, 234), (190, 224), (192, 214)]), (92, 96, 104), 3)
    iron.ring(169, 203, 3.4, 3.4, (92, 96, 104), 1.6)
    iron.rim(0.8, 0.8, (196, 150, 116), 0.8, 0.3)
    bed.image.alpha_composite(iron.image)


@kept
def shafts(which):
    """Sunbeams in the water; two sheets that drift against each other."""
    sheet = Layer((-20, LEVEL - 8, W + 20, H + 6), 1)
    for x, wide, lean, alpha in (((40, 18, 60, 74), (130, 26, 78, 58), (238, 16, 96, 60)),
                                 ((82, 12, 66, 60), (184, 14, 84, 56), (276, 24, 104, 44)))[which]:
        sheet.poly([(x, LEVEL - 10), (x + wide, LEVEL - 10), (x + wide * 1.9 + lean, H + 10),
                    (x + lean, H + 10)],
                   (214, 250, 206, alpha))
    fade = Image.new("L", (1, 2))
    fade.putdata((255, 20))
    fade = fade.resize(sheet.image.size, Image.BILINEAR)
    out = sheet.flat(blur=5)
    empty = Image.new("RGBA", out.size, (214, 250, 206, 0))
    return Image.composite(out, empty, fade)


def weeds(image, t, front):
    """Ribbons that follow the slow swell. The giant makes them lean when he passes."""
    push = 16 * bump(t, COMES + 0.6, COMES + 3.4) if t < CLOSE else 0
    sheet = Layer((0, 130, W, H), 2)
    for i, (x, tall, near) in enumerate(((14, 84, 0), (26, 62, 1), (70, 44, 0), (150, 30, 1), (204, 36, 0),
                                         (262, 58, 1), (298, 88, 0), (312, 70, 1), (4, 50, 1))):
        if near != front:
            continue
        line = []
        for k in range(12):
            v = k / 11
            sway = 7 * math.sin(t * 1.1 + i * 1.3 - v * 2.6) + push
            line.append((x + sway * v ** 1.5, 238 - tall * v))
        dark, pale = ((26, 92, 84), (92, 168, 104)) if front else ((22, 78, 90), (52, 128, 112))
        wide = [(3.6 + 1.1 * math.sin(k * 2.1)) * (1 - (k / 11) ** 3) + 0.3 for k in range(12)]
        left, right = ribbon(line, wide)
        for k in range(11):
            tone = mix(dark, pale, k / 11)
            sheet.poly([left[k], left[k + 1], line[k + 1], line[k]], mix(tone, (190, 230, 150), 0.22))
            sheet.poly([right[k], right[k + 1], line[k + 1], line[k]], tone)
    sheet.onto(image)


def small_fry(image, t):
    """A shoal that nibbles at the hook, until something large comes near."""
    if t > COMES + 2.6:
        return
    flee = ease_out(span(t, COMES + 0.7, COMES + 2.4))
    sheet = Layer((0, 116, W, 214), 3)
    for i in range(9):
        x = FLOAT - 34 + (i * 37) % 74 + 9 * noise(t * 0.8, i) + flee * (190 + i * 11)
        y = 146 + (i * 23) % 40 + 5 * noise(t * 1.1, i + 20) - flee * (10 - i * 4)
        way = 1 if flee or math.sin(t * 0.7 + i) > -0.3 else -1
        minnow(sheet, x, y, 6.4 + i % 3, way, t * (26 if flee else 11) + i)
    sheet.onto(image)


def minnow(sheet, x, y, size, way, beat):
    wag = math.sin(beat) * size * 0.22
    tail = (x - way * size, y)
    sheet.poly([(tail[0] + way * 1.5, y), (tail[0] - way * size * 0.6, y - size * 0.42 + wag),
                (tail[0] - way * size * 0.36, y + wag),
                (tail[0] - way * size * 0.6, y + size * 0.42 + wag)], (86, 150, 156))
    body = curve([(x + way * size, y), (x + way * size * 0.3, y - size * 0.4), (x - way * size, y - 0.4),
                  (x + way * size * 0.2, y + size * 0.36)], 5, True)
    sheet.poly(body, (150, 200, 196))
    sheet.line([(x + way * size * 0.6, y - size * 0.2), (x - way * size * 0.7, y - size * 0.06)],
               (66, 120, 140), size * 0.16)
    sheet.line([(x + way * size * 0.5, y + size * 0.1), (x - way * size * 0.5, y + size * 0.1)],
               (240, 255, 236), size * 0.1)
    sheet.ellipse(x + way * size * 0.66, y - size * 0.06, size * 0.13, size * 0.13, (16, 30, 46))


# -- the giant -------------------------------------------------------------------------------------

BACK_SKIN = ((0, (120, 190, 176)), (0.25, (58, 124, 138)), (0.6, (30, 72, 104)), (1, (12, 34, 66)))


@kept
def giant():
    """300 x 160, facing right, without the eye and the side fin."""
    sheet = Layer((0, 0, 300, 160), 2)
    fins = like(sheet)
    for outline, root in (([(62, 84), (34, 62), (4, 26), (10, 58), (20, 84), (8, 112), (4, 146), (34, 112)],
                           (66, 84)),
                          ([(214, 40), (190, 20), (156, 14), (124, 24), (106, 50)], (176, 60)),
                          ([(130, 128), (112, 152), (92, 150), (100, 118)], (126, 112))):
        fin = like(sheet)
        fin.poly(curve(outline, 6, True), (40, 92, 116))
        rays = like(sheet)
        for x, y in curve(outline, 3, True)[::1]:
            rays.line([root, (x, y)], (128, 196, 186, 80), 0.7)
        clip(fin, rays)
        fins.image.alpha_composite(fin.image)
    fins.shade((230, 255, 250), (140, 160, 190), 0, 150)
    body = like(sheet)
    body.poly(curve([(50, 84), (92, 60), (140, 38), (196, 28), (246, 40), (280, 66), (292, 88), (284, 106),
                     (252, 126), (200, 136), (146, 126), (92, 104), (50, 92)], 10, True), (40, 90, 120))
    skin(body, 196, 22, 190, 120, BACK_SKIN)
    marks = like(sheet)
    marks.poly(curve([(292, 98), (250, 104), (200, 110), (140, 112), (70, 94), (120, 124), (200, 146),
                      (268, 132)], 8, True),
               (176, 214, 186, 120))                                        # pale belly
    clip(body, marks, 5)
    scales = like(sheet)
    for row in range(9):
        for col in range(17):
            x, y = 70 + col * 9 + row % 2 * 4.5, 44 + row * 8
            if x < 214:
                scales.ring(x, y, 5, 4.6, (150, 214, 200, 62), 0.7, -50, 80)
    rng = random.Random(6)
    for _ in range(40):                                                    # freckles that shine a little
        x, y = rng.uniform(90, 262), rng.gauss(58, 13)
        r = rng.uniform(0.8, 2.6)
        scales.ellipse(x, y, r, r * 0.8, (176, 240, 206, rng.randint(70, 150)))
    clip(body, scales)
    gill = like(sheet)
    gill.line(curve([(216, 58), (207, 80), (212, 106), (222, 118)]), (10, 30, 58, 190), 2.4)
    gill.line(curve([(219, 58), (210, 80), (215, 106), (225, 118)]), (130, 190, 180, 120), 1)
    clip(body, gill, 0.5)
    smile = like(sheet)
    smile.line(curve([(293, 90), (280, 100), (262, 104), (246, 98), (241, 91)]), (8, 24, 50, 230), 2)
    smile.line(curve([(290, 95), (278, 104), (260, 108), (246, 102)]), (150, 206, 190, 150), 1.4)
    clip(body, smile)
    body.rim(0, 2.6, (178, 236, 200), 0.6, 1.4)
    for part in (fins, body):
        sheet.image.alpha_composite(part.image)
    for x, y, r in ((238, 40, 5), (229, 36, 6), (247, 45, 4), (221, 34, 4)):    # moss grows on his brow
        sheet.ellipse(x, y, r, r * 0.6, (70, 134, 92))
        sheet.ellipse(x - 1, y - 1.4, r * 0.6, r * 0.3, (142, 196, 110))
    return sheet.flat()


def swimming(phase, strong):
    """The giant with a wave running down to his tail."""
    fish = giant()
    w, h = fish.size

    def bend(x):
        v = 1 - x / w
        return strong * 11 * v ** 2.2 * math.sin(phase + v * 2.4)

    edges = [round(w * i / 14) for i in range(15)]
    mesh = [((a, 0, b, h), (a, bend(a), a, h + bend(a), b, h + bend(b), b, bend(b)))
            for a, b in zip(edges, edges[1:])]
    return fish.transform(fish.size, Image.MESH, mesh, Image.BILINEAR)


def big_friend(image, t):
    if t < COMES:
        return
    x = keys(t, (COMES - 0.5, -190), (CLOSE, 92), (BACK, 92), (YANK, 86), (YANK + 1.2, 92))
    y = 187 + 3 * math.sin(t * 0.9)
    going = 1 - ease(span(t, CLOSE - 1.6, CLOSE))
    joy = ease(span(t, YANK + 0.4, YANK + 0.8))
    fish = swimming(t * (2.6 + 0.6 * going) - 1, 0.55 + 0.45 * going + 0.4 * joy)
    left, top = x - 150, y - 84
    puff(image, x + 10, 226, 120, (8, 30, 58), 0.4, 14)
    put(image, fish, left, top)
    fin = Layer((left + 160, top + 90, left + 236, top + 160), 2)             # side fin, paddling
    flap = 9 * math.sin(t * 2.1)
    fin.poly(curve([(left + 212, top + 102), (left + 192, top + 118 + flap * 0.4),
                    (left + 170, top + 132 + flap),
                    (left + 178, top + 114 + flap * 0.6), (left + 196, top + 98)], 6, True), (54, 116, 132))
    fin.shade((255, 255, 255), (120, 140, 176), top + 96, top + 140)
    fin.rim(0, 1.2, (170, 230, 200), 0.7, 0.6)
    fin.onto(image)
    beard = Layer((left + 236, top + 90, left + 296, top + 160), 3)
    for i in (0, 1):
        wag = 4 * noise(t * 1.1, i + 3)
        feeler = curve([(left + 284 - i * 22, top + 98 + i * 5), (left + 284 - i * 24, top + 116 + wag * 0.4),
                        (left + 274 - i * 24 + wag, top + 132)], 6)
        beard.line(feeler, (46, 100, 122), 1.5)
        beard.line([(px + 0.5, py) for px, py in feeler[:-4]], (130, 196, 184), 0.5)
    beard.onto(image)
    look = keys(t, (COMES, 0.4), (CLOSE - 1.2, 0.9), (YANK, 0.7)), keys(t, (COMES, 0), (CLOSE - 1, -0.6),
            (YANK, -0.8))
    eye = Layer((left + 230, top + 50, left + 276, top + 96), 4)
    fish_eye(eye, left + 252, top + 73, 9.5, look, bump(t % 3.1, 0.2, 0.4), t > YANK + 0.6)
    eye.onto(image)


def fish_eye(sheet, x, y, r, look, shut, happy=False, skin_tone=(40, 88, 114)):
    """A big calm eye with an amber ring."""
    if happy:
        sheet.line(curve([(x - r * 0.9, y + r * 0.3), (x, y - r * 0.6), (x + r * 0.9, y + r * 0.3)]),
                   (8, 22, 46), r * 0.3)
        return
    sheet.ellipse(x, y, r * 1.18, r * 1.16, (16, 42, 72))
    sheet.ellipse(x, y, r, r, (232, 196, 120))
    sheet.ellipse(x, y + r * 0.12, r * 0.9, r * 0.86, (196, 138, 66))
    for i in range(18):
        a = i / 18 * math.tau
        sheet.line([(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55),
                    (x + math.cos(a) * r * 0.84, y + math.sin(a) * r * 0.84)], (240, 204, 130), r * 0.05)
    px, py = x + look[0] * r * 0.28, y + look[1] * r * 0.28
    sheet.ellipse(px, py, r * 0.62, r * 0.64, (12, 18, 34))
    sheet.ellipse(px + r * 0.24, py - r * 0.28, r * 0.2, r * 0.2, (255, 255, 246))
    sheet.ellipse(px - r * 0.2, py + r * 0.26, r * 0.1, r * 0.1, (170, 220, 220))
    lid = clamp(0.2 + shut)                                                   # the heavy lid
    if lid > 0:
        edge = y - r * 1.18 + lid * r * 2.3
        steps = 14
        top = [(x + r * 1.2 * math.cos(math.pi * (1 + i / steps)),
                y + r * 1.2 * math.sin(math.pi * (1 + i / steps)))
               for i in range(steps + 1)]
        arch = r * 0.5 * (1 - clamp(shut * 1.6))                                # round while open: a kind look
        low = [(x + r * 1.2 * (1 - 2 * i / steps), clamp(edge + arch * (0.6 - math.sin(math.pi * i / steps)),
                y - math.sqrt(max(0, 1 - (1 - 2 * i / steps) ** 2)) * r * 1.2,
                y + math.sqrt(max(0, 1 - (1 - 2 * i / steps) ** 2)) * r * 1.2)) for i in range(steps + 1)]
        sheet.poly(top + low, skin_tone)
        sheet.line(top[2:-2], (74, 134, 148), r * 0.07)
        sheet.line(low[1:-1], (20, 54, 84), r * 0.1)
        if shut > 0.6:
            sheet.line(curve([(x - r * 0.9, y + r * 0.1), (x, y + r * 0.5), (x + r * 0.9, y + r * 0.1)]),
                       (8, 26, 52), r * 0.22)


# -- the boat --------------------------------------------------------------------------------------

def rock(t):
    """(angle, height) of the boat: swell, the giant's wave, the fight, and rocking out."""
    angle = 0.022 * math.sin(t * 1.25) + 0.05 * bump(t, COMES + 1.4, COMES + 3.4) * math.sin(t * 2.2)
    high = 1.4 * math.sin(t * 1.5) + 4 * bump(t, COMES + 1.2, COMES + 3.2)
    if BITE < t < YANK:
        pull = tension(t)
        angle += 0.2 * pull + 0.015 * math.sin(t * 23) * pull
        high -= 3 * pull
    late = t - YANK
    if late > 0:
        angle += 0.17 * math.exp(-1.7 * late) * math.cos(late * 6.2)
        high += 5 * math.exp(-1.6 * late) * math.sin(late * 7)
    return angle, high


def tension(t):
    """How hard the line pulls: a nibble, a tug, then all his weight against it."""
    if not BITE < t < YANK:
        return 0.0
    return keys(t, (BITE, 0), (BITE + 0.12, 0.35), (BITE + 0.3, 0.1), (BITE + 0.5, 0.95), (BITE + 0.8, 0.5),
                (BITE + 1.05, 1.05), (BITE + 1.35, 0.6), (YANK - 0.3, 1.0), (YANK - 0.12, 1.2), (YANK, 0.95))


def aboard(t):
    """A function that turns boat coordinates (0, 0 = middle, at the water) into the screen."""
    angle, high = rock(t)
    c, s = math.cos(angle), math.sin(angle)
    return lambda x, y: (BOAT + x * c - y * s, LEVEL - high + x * s + y * c)


HULL = [(-66, -20), (-60, 2), (-50, 12), (30, 13), (52, 6), (68, -14), (72, -27), (48, -19), (0, -16),
        (-40, -17)]


@kept
def hull():
    """The near side of the boat, 160 x 60 round (80, 36)."""
    sheet = Layer((-80, -36, 80, 24), 4)
    wood = like(sheet)
    wood.poly(curve(HULL, 7, True), (150, 96, 62))
    planks = like(sheet)
    rng = random.Random(13)
    for i, tone in enumerate(((168, 58, 52), (238, 226, 202), (158, 104, 68), (142, 90, 60), (126, 78, 54))):
        def seam(u, k=i):
            sag = 7 * (1 - abs(u) ** 2.2)
            return u * 74 + 2, -26 + k * 8.4 + sag - (4 if u > 0.5 else 0) * (u - 0.5) * 3
        upper = [seam(k / 10 - 1) for k in range(21)]
        lower = [(x, y + 9) for x, y in upper]
        planks.poly(upper + lower[::-1], tone)
        for _ in range(26):                                                 # grain and worn paint
            u = rng.uniform(-0.95, 0.9)
            x, y = seam(u)
            y += rng.uniform(1, 7)
            planks.line([(x, y), (x + rng.uniform(4, 12), y - 0.2)],
                        mix(tone, rng.choice(((60, 34, 30), (255, 230, 190))), 0.22), 0.5)
        planks.line([(x, y + 8.2) for x, y in upper], (62, 34, 32), 0.9)
        planks.line([(x, y + 0.6) for x, y in upper], mix(tone, (255, 240, 214), 0.5), 0.6)
        for u in (-0.72, -0.3, 0.12, 0.5):
            x, y = seam(u)
            planks.ellipse(x, y + 4.4, 0.7, 0.7, (72, 44, 40))
    clip(wood, planks)
    wood.shade((255, 250, 240), (120, 100, 116), -20, 14)
    sheet.image.alpha_composite(wood.image)
    rail = curve([(-68, -21), (-40, -17.5), (0, -16), (48, -19.5), (73, -28)])
    sheet.line(rail, (96, 58, 44), 4.4)
    sheet.line([(x, y - 0.9) for x, y in rail], (206, 150, 100), 2)
    sheet.line([(x, y - 1.8) for x, y in rail], (246, 206, 150), 0.7)
    sheet.ring(61, -17, 2.6, 2.6, (206, 196, 180), 1)
    sheet.line(curve([(61, -14), (58, -5), (63, 2), (60, 8)]), (222, 202, 160), 1.1)     # a rope end
    sheet.rim(1.2, 0.8, (255, 224, 176), 0.6, 0.4)
    return sheet.image.reduce(2)


@kept
def inside():
    """The far side of the boat, the tackle box and the lantern pole; same size as `hull`."""
    sheet = Layer((-80, -80, 80, 24), 4)
    sheet.poly(curve([(-67, -21), (-30, -23), (20, -23), (56, -26), (73, -28), (50, -14), (0, -10), (-50, -12)],
                     6, True), (84, 52, 46))
    sheet.line(curve([(-67, -21), (-30, -23.5), (20, -23.5), (56, -26), (73, -28)]), (160, 112, 78), 2.2)
    sheet.line([(-55, -14), (-55, -66), (-44, -70)], (92, 62, 48), 2.4)                 # pole
    sheet.line([(-55.6, -16), (-55.6, -65)], (196, 142, 98), 0.8)
    box = like(sheet)                                                              # tackle box
    box.rect(26, -31, 52, -12, (74, 118, 124), 2)
    box.rect(26, -31, 52, -25.5, (98, 148, 150), 2)
    box.rect(26, -25.8, 52, -24.8, (38, 66, 78))
    box.rect(37, -27.5, 41, -22.5, (232, 190, 98), 0.8)
    box.line(curve([(33, -31), (35, -35), (43, -35), (45, -31)]), (56, 80, 88), 1.6)
    box.shade((255, 255, 250), (150, 140, 160), -32, -14)
    box.rim(1.2, 0.8, (255, 226, 180), 0.7, 0.3)
    sheet.image.alpha_composite(box.image)
    return sheet.image.reduce(2)


def lantern(image, x, y, t):
    """Still burning from the night, and swinging with the boat."""
    a = 0.16 * math.sin(t * 2.1 + 0.6) - 2.0 * rock(t)[0]
    c, s = math.cos(a), math.sin(a)

    def at(bx, by):
        return x + bx * c - by * s, y + bx * s + by * c

    sheet = Layer((x - 16, y - 4, x + 16, y + 28), 4)
    sheet.line([at(0, 0), at(0, 4)], (70, 60, 66), 0.9)
    sheet.poly([at(-3, 4), at(3, 4), at(5, 8), at(-5, 8)], (58, 66, 80))
    sheet.poly([at(-4, 8), at(4, 8), at(4.6, 17), at(-4.6, 17)], (255, 224, 146))
    sheet.poly([at(-1.2, 16), at(0, 10), at(1.2, 16)], (255, 255, 240))
    for bx in (-4.4, 0, 4.4):
        sheet.line([at(bx, 8), at(bx, 17)], (58, 66, 80), 0.8)
    sheet.poly([at(-5.4, 17), at(5.4, 17), at(4.6, 20), at(-4.6, 20)], (58, 66, 80))
    sheet.rim(0.8, 0.5, (255, 230, 190), 0.6, 0.3)
    sheet.onto(image)
    lx, ly = at(0, 13)
    glow(image, lx, ly, 34, (120, 76, 28), 0.8 + 0.1 * noise(t * 6))


def place(sprite, t, x, y):
    """A boat part (2 pixels to 1) with its point x, y in boat coordinates in the middle."""
    part = turned(sprite, 0.5, 0.5, rock(t)[0])
    px, py = aboard(t)(x, y)
    return part, round(px - part.width / 2), round(py - part.height / 2)


def boat_front(image, t):
    """The hull; what is under water takes the colour of the lake."""
    part, x, y = place(hull(), t, 0, -6)
    wet = LEVEL - y
    if 0 < wet < part.height:
        low = part.crop((0, wet, part.width, part.height))
        tint = Image.new("RGBA", low.size, (52, 138, 140, 255))
        tint.putalpha(low.getchannel("A").point([round(i * 0.5) for i in range(256)]))
        low.alpha_composite(tint)
        part.paste(low, (0, wet))
    put(image, part, x, y)


# -- rod, line and the find ------------------------------------------------------------------------

def rod_tip(t):
    pull = tension(t)
    rest = (228 + 1.5 * math.sin(t * 1.3), 40 + 2 * math.sin(t * 1.3 + 0.5))
    if t < YANK:
        return mix(rest[0], 214, pull) + pull * math.sin(t * 31), mix(rest[1], 78,
                pull) + 1.4 * pull * math.sin(t * 27)
    up = ease_out(span(t, YANK, YANK + 0.22))
    spring_back = 12 * math.exp(-3 * (t - YANK)) * math.sin((t - YANK) * 15)
    return mix(214, 196, up), mix(78, 26, up) + spring_back + 3


def rod(image, hand, t):
    tip, pull = rod_tip(t), tension(t)
    sheet = Layer((90, 6, 246, 126), 3)
    dx, dy = tip[0] - hand[0], tip[1] - hand[1]
    belly = (hand[0] + dx * 0.55, hand[1] + dy * 0.62 - 6 - 34 * pull)
    line = curve([(hand[0] - 15, hand[1] + 9 + 5 * pull), hand, belly, tip], 9)
    wide = [mix(1.7, 0.45, i / len(line)) for i in range(len(line))]
    left, right = ribbon(line, wide)
    sheet.poly(left + right[::-1], (108, 66, 44))
    sheet.line([(x - 0.3, y - 0.5) for x, y in line[10:]], (232, 178, 116), 0.5)
    sheet.line(line[:9], (226, 190, 140), 4)                                      # cork grip
    sheet.line([(x, y + 1) for x, y in line[:9]], (172, 126, 86), 1.4)
    rx, ry = line[10][0], line[10][1] + 3.6
    sheet.ellipse(rx, ry, 3.6, 3.6, (74, 86, 98))                                  # reel
    sheet.ellipse(rx - 0.7, ry - 0.7, 2, 2, (184, 200, 206))
    crank = t * (14 if pull > 0.3 else 0)
    sheet.line([(rx, ry), (rx + 4.6 * math.cos(crank), ry + 4.6 * math.sin(crank))], (40, 46, 56), 1)
    for k in (15, 20, 25):
        sheet.ring(line[k][0], line[k][1] + 1.4, 1.2, 1.2, (210, 210, 200), 0.5)
    sheet.onto(image)
    return tip


def tackle(image, tip, t):
    """Line, float and hook, while they are in the water."""
    if t >= YANK:
        return
    pull = tension(t)
    fx = FLOAT - 6 * pull + pull * math.sin(t * 26)
    fy = wave(FLOAT, t) + 13 * pull + (2.4 * bump(t, BITE - 0.3, BITE - 0.1) if t < BITE else 0)
    sheet = Layer((190, 20, 262, 200), 3)
    slack = (1 - clamp(pull * 2)) * 9
    thread = curve([tip, ((tip[0] + fx) / 2 + slack, (tip[1] + fy) / 2 + slack * 0.6), (fx, fy - 9)], 8)
    sheet.line(thread, (250, 246, 236), 0.7)
    drift = 3 * noise(t * 0.8, 4) * (1 - pull)
    hy = 156 + 6 * pull
    sheet.line(curve([(fx, fy + 6), (fx + drift, 130), (fx + drift * 0.5, hy - 6)]), (206, 236, 226, 170), 0.6)
    hx = fx + drift * 0.5
    sheet.line([(hx, hy - 6), (hx, hy + 1)], (214, 226, 226), 1)
    sheet.line(curve([(hx, hy), (hx - 0.6, hy + 4), (hx - 4, hy + 4.4), (hx - 5, hy + 1)]), (214, 226, 226), 1)
    sheet.line([(fx, fy - 9), (fx, fy + 6)], (70, 50, 46), 0.9)                       # float
    sheet.ellipse(fx, fy, 4, 5, (244, 238, 224))
    sheet.ring(fx, fy, 4, 5, (196, 190, 180), 0.6, 0, 100)
    sheet.d.pieslice(sheet._box(fx - 4, fy - 5, fx + 4, fy + 5), 180, 360, (222, 58, 48))
    sheet.ellipse(fx - 1.5, fy - 2.4, 1, 1.2, (255, 190, 170))
    sheet.onto(image)
    if t >= BACK:                                                                  # the present shines below
        treasure(image, hx - 3, hy + 15, 13, 0.06 * math.sin(t * 9), t, 0.75)


@kept
def semicolon():
    """A thick golden ; of 40 x 72, polished on the edges."""
    sheet = Layer((0, 0, 40, 72), 4)
    side = like(sheet)
    for part, colour in ((side, (150, 84, 20)), (sheet, (246, 190, 66))):
        shift = 2 if part is side else 0
        part.ellipse(20 + shift, 16 + shift, 10, 10, colour)
        part.ellipse(20 + shift, 41 + shift, 10, 10, colour)
        tail = curve([(29.8, 41), (29, 51), (18, 62), (12, 62), (17, 54), (18, 49)], 7, True)
        part.poly([(x + shift, y + shift) for x, y in tail], colour)
    skin(sheet, 15, 12, 30, 58, GOLD)
    for y in (16, 41):
        sheet.ring(20, y, 7, 7, (255, 244, 180), 1.2, 170, 290)
        sheet.ellipse(16.4, y - 4, 2.2, 1.6, (255, 255, 246))
    sheet.rim(1, 1, (255, 250, 210), 0.8, 0.4)
    side.image.alpha_composite(sheet.image)
    return side.image


def treasure(image, x, y, size, angle, t, shine=1.0):
    """The semicolon `size` pixels wide, with its own light. x, y is its middle."""
    glow(image, x, y, size * 3.6, (120, 82, 22), shine)
    part = turned(semicolon(), size / 80, size / 80, angle)
    put(image, part, x - part.width / 2, y - part.height / 2)
    glow(image, x, y, size * 1.5, (90, 66, 24), 0.5 * shine)
    for i in range(4):                                                             # sparks that turn round it
        a = t * 1.7 + i * 1.6
        on = clamp(math.sin(t * 3.1 + i * 2.3))
        sx, sy = x + math.cos(a) * size * 1.3, y + math.sin(a) * size * 1.2
        glow(image, sx, sy, 5, (255, 236, 160), on * shine)


def caught(image, tip, t):
    """It leaps out of the water and swings on the line."""
    age = t - YANK
    if age < 0:
        return
    fly = ease_out(age / 0.42)
    swing = 0.75 * math.exp(-0.7 * age) * math.cos(age * 4.2 - 0.3) + 0.04 * math.sin(t * 2)
    long = 40
    goal = tip[0] + math.sin(swing) * long, tip[1] + math.cos(swing) * long
    x, y = mix(FLOAT, goal[0], fly), mix(150, goal[1], fly) - 24 * bump(fly, 0, 1)
    sheet = Layer((150, 6, 262, 156), 3)
    sheet.line([tip, (x + (tip[0] - x) * 0.3, y - 13)], (255, 250, 236), 0.7)
    sheet.onto(image)
    treasure(image, x, y, 21, -swing * 0.7, t, 0.9)
    rng = random.Random(4)
    drops = Layer((160, 20, 270, 130), 3)
    for i in range(7):                                                             # it drips
        u = (age * 1.3 + i / 7) % 1
        if age > 0.3 and i < 7 - age * 2.4:
            drops.ellipse(x + rng.uniform(-6, 6), y + 14 + u * u * 46, 0.9, 1.4 + u, (220, 246, 244))
    drops.onto(image)


# -- water line ------------------------------------------------------------------------------------

def wave(x, t):
    """Height of the water at x, with the rings that run out from the float and the boat."""
    y = LEVEL + 1.5 * math.sin(x / 41 + t * 1.2) + 0.8 * math.sin(x / 17 - t * 1.8)
    for start, power, reach in ((BITE + 0.4, 2.0, 80), (YANK, 7.0, 130)):
        age = t - start
        if 0 < age < 3:
            far = abs(x - FLOAT)
            y += power * math.exp(-age * 1.4) * math.exp(-far / reach) * math.sin(far / 13 - age * 9)
    swell = bump(t, COMES + 1.2, COMES + 3.4)
    return y - 4 * swell * math.exp(-((x - 110) / 80) ** 2)


def split(over, under, t):
    """Puts the two worlds together along the water line."""
    line = [(x, wave(x, t)) for x in range(-4, W + 5, 6)]
    mask = Image.new("L", (W * 2, 48), 0)
    top = LEVEL - 12
    ImageDraw.Draw(mask).polygon([(-8, 60), *((x * 2, (y - top) * 2) for x, y in line), (W * 2 + 8, 60)], 255)
    over.paste(under.crop((0, top + 24, W, H)), (0, top + 24))
    over.paste(under.crop((0, top, W, top + 24)), (0, top), mask.reduce(2))
    return line


def surface(image, line, t):
    """The bright skin of the water, and glints on it."""
    sheet = Layer((0, LEVEL - 14, W, LEVEL + 22), 2)
    sheet.line([(x, y + 1.6) for x, y in line], (214, 246, 226, 120), 3)
    sheet.line(line, (255, 250, 228, 235), 1.1)
    for i in range(13):
        x = (i * 27 + 8 * noise(t * 0.5, i)) % W
        half = 5 + 4 * math.sin(t * 1.7 + i * 2)
        if half > 2:
            y = wave(x, t) + 4 + i % 3 * 3
            sheet.line([(x - half, y), (x + half, y)], (226, 252, 232, 84), 0.9)
    sheet.onto(image)
    # the sun's path behind the cut
    gleam = Layer((0, SHORE, W, LEVEL), 2)
    for i in range(9):
        y = SHORE + 2 + i * 1.7
        half = 3 + i * 1.6 + 3 * noise(t * 1.6, i)
        x = SUN[0] + 4 * noise(t * 0.9, i + 30)
        gleam.line([(x - half, y), (x + half, y)], (255, 246, 206, 150), 0.9)
    gleam.onto(image)


def splash(image, x, age, big):
    if not 0 < age < 1.0:
        return
    rng = random.Random(17)
    sheet = Layer((x - 70, LEVEL - 100, x + 70, LEVEL + 10), 2)
    for i in range(30):
        a, v = rng.uniform(0.9, 2.25), rng.uniform(60, 190) * big
        px, py = x + math.cos(a) * v * age, LEVEL - math.sin(a) * v * age + 230 * age * age
        if py < LEVEL + 3:
            r = rng.uniform(0.7, 2.6) * (1.2 - age * 0.5)
            sheet.ellipse(px, py, r, r * 1.2, rng.choice(((236, 252, 246), (178, 224, 220), (255, 236, 196))))
    crown = 1 - age / 0.4
    if crown > 0:
        for side in (-1, 1):
            sheet.poly(curve([(x + side * 3, LEVEL + 2), (x + side * 9, LEVEL - 20 * big * crown),
                              (x + side * (16 + age * 30), LEVEL - 34 * big * crown),
                              (x + side * 15, LEVEL - 8 * crown), (x + side * 18, LEVEL + 2)], 5, True), (206,
                                      240, 234))
    sheet.onto(image)


def bubbles(image, t):
    sheet = Layer((0, LEVEL, W, H), 2)
    for i in range(16):
        x = (24, 150, 262, 206)[i % 4] + 5 * noise(t * 1.3, i)
        u = (t * (0.16 + i % 3 * 0.03) + i * 0.29) % 1
        y = 236 - u * 124
        if y > wave(x, t) + 4:
            r = 0.8 + i % 4 * 0.6 + u
            sheet.ring(x, y, r, r, (216, 250, 240, 190), 0.5)
            sheet.ellipse(x - r * 0.35, y - r * 0.4, r * 0.3, r * 0.3, (255, 255, 255, 230))
    sheet.onto(image)


# -- shots -----------------------------------------------------------------------------------------

def crew(t):
    """Clawd's pose: drowsy, startled, pulling, proud."""
    at = aboard(t)
    angle, pull, late = rock(t)[0], tension(t), t - YANK
    x, y = at(-10, -3)
    breath = math.sin(t * 2)
    pose = dict(squash=0.012 * breath, tilt=angle, arms=((0, 0), (0.3, 0.6)), eyes="open", look=(0.8, 0.2),
                blink=0)
    # nothing happens. he nods off
    if t < CLOSE:
        doze = ease(span(t, 2.9, 3.6))
        pose.update(eyes="sleepy" if doze > 0.5 else "open", tilt=angle + 0.05 * doze,
                    blink=bump(t, 0.9, 1.1) + bump(t, 2.7, 2.95),
                    squash=0.012 * breath + 0.03 * doze)
    elif t < BITE + 0.35:
        pose.update(eyes="sleepy" if t < BITE + 0.15 else "wide", look=(1, 0.4),
                    squash=-0.08 * bump(t, BITE + 0.15, BITE + 0.45))
    elif late < 0:
        pose.update(eyes="angry", look=(1, 0.2), tilt=angle - 0.30 * pull + 0.02 * math.sin(t * 29),
                    squash=0.05 * pull,
                    arms=((0.2, 1.2), (0.7, 1.4)))
    else:
        hop = 7 * abs(math.sin(late * 7)) * math.exp(-1.6 * late)
        pose.update(eyes="wide" if late < 0.45 else "happy", look=(1, -0.2),
                    tilt=angle + 0.04 * math.sin(t * 3),
                    arms=((0.3, 2.4 + 0.5 * math.sin(t * 6)), (0.6, 2.0)), squash=-0.05 * bump(late, 0, 0.4))
        y -= hop
    return Clawd(x, y, 4.7, scale=3, **pose)


def wide(t):
    """The cut through the lake: he above, the giant below."""
    under = deep().copy()
    for which, speed in ((0, 0.5), (1, -0.7)):
        beam = shafts(which)
        put(under, beam, -20 + 9 * math.sin(t * speed + which), LEVEL - 8)
    weeds(under, t, 0)
    small_fry(under, t)
    big_friend(under, t)
    weeds(under, t, 1)
    bubbles(under, t)
    image = morning().copy()
    mist(image, t)
    line = split(image, under, t)

    at = aboard(t)
    back, bx, by = place(inside(), t, 0, -28)
    put(image, back, bx, by)
    clawd = crew(t)
    trim(clawd.layer)
    clawd.light(top=(255, 252, 246), bottom=(214, 178, 184))
    clawd.layer.rim(3, 1.6, (255, 206, 150), 0.7, 1.4)
    clawd.layer.rim(1, 0.7, (255, 242, 206), 0.9, 0.4)
    clawd.onto(image)
    boat_front(image, t)
    surface(image, line, t)
    lantern(image, *at(-44, -70), t)
    mug(image, *at(-32, -19), t)
    tip = rod(image, clawd.hand(1), t)
    splash(image, FLOAT, t - YANK, 1.0)
    splash(image, FLOAT - 5, t - BITE - 0.35, 0.45)
    tackle(image, tip, t)
    caught(image, tip, t)
    image = Light((255, 250, 246), 0.38).on(image)
    if 1.2 < t < 3.4:
        bubble(image, 146, 22, "quiet today.", 15, (112, 50), t - 1.2)
    return image


def mug(image, x, y, t):
    """Tea on the rail."""
    sheet = Layer((x - 9, y - 12, x + 9, y + 3), 4)
    sheet.ring(x - 4.4, y - 4, 2.4, 2.6, (70, 128, 150), 1.1)
    sheet.rect(x - 4, y - 8, x + 4, y, (92, 160, 176), 1.2)
    sheet.rect(x - 4, y - 5, x + 4, y - 3.6, (240, 232, 214))
    sheet.ellipse(x, y - 8, 4, 1.1, (92, 54, 40))
    sheet.rim(1, 0.5, (255, 236, 200), 0.7, 0.3)
    sheet.onto(image)
    steam = Layer((x - 14, y - 46, x + 14, y - 8), 2)
    for i in range(6):
        u = (t * 0.32 + i / 6) % 1
        steam.ellipse(x + 5 * math.sin(u * 6 + i) * u, y - 10 - u * 26, 1.4 + u * 3, 2 + u * 3,
                      (255, 250, 240, round(110 * math.sin(math.pi * u))))
    steam.onto(image, blur=1.2)


def mist(image, t):
    for i in range(6):
        x = (i * 74 + t * (3 + i % 3 * 2)) % 460 - 70
        puff(image, x, SHORE + 3 + i % 2 * 6, 62, (255, 236, 220), 0.42, 8 + i % 3 * 2)


# -- close to the giant's face ---------------------------------------------------------------------

@still
def dark_water():
    image = gradient([(0, (54, 132, 142)), (0.35, (28, 88, 112)), (1, (8, 32, 62))])
    beams = Layer(scale=1)
    for x, wide_, alpha in ((150, 20, 60), (206, 34, 50), (282, 16, 56)):
        beams.poly([(x, -10), (x + wide_, -10), (x + wide_ * 1.8 + 60, H + 10), (x + 60, H + 10)],
                   (190, 244, 210, alpha))
    beams.onto(image, blur=8)
    rng = random.Random(2)
    for _ in range(12):
        puff(image, rng.uniform(180, W), rng.uniform(150, H), rng.uniform(20, 50), (16, 66, 84), 0.5)
    return image


@kept
def face():
    """The head in close-up, 300 x 260, without the eye and the lower jaw."""
    sheet = Layer((-60, -20, 240, 240), 2)
    head = like(sheet)
    head.poly(curve([(-90, -20), (-10, -10), (70, 8), (140, 48), (188, 98), (204, 126), (196, 140), (150, 146),
                     (96, 152),
                     (60, 180), (30, 260), (-90, 280)], 9, True), (40, 90, 120))
    skin(head, 60, -10, 260, 230, BACK_SKIN)
    pale = like(sheet)
    pale.poly(curve([(204, 132), (150, 122), (90, 134), (30, 170), (-60, 200), (-60, 280), (60, 270),
                     (100, 170)], 7, True), (150, 200, 180, 100))
    clip(head, pale, 9)
    skin_marks = like(sheet)
    rng = random.Random(12)
    for _ in range(150):
        x, y = rng.uniform(-50, 190), rng.uniform(0, 130)
        r = rng.uniform(0.8, 3.8) * (1.2 - y / 200)
        skin_marks.ellipse(x, y, r, r * 0.8, (170, 236, 206, rng.randint(40, 130)))
    for i in range(3):                                                  # wrinkles round the eye
        skin_marks.ring(96, 86, 38 + i * 5, 36 + i * 5, (10, 34, 62, 100), 1.2, 30, 130)
        skin_marks.ring(96, 88, 38 + i * 5, 36 + i * 5, (150, 214, 196, 60), 0.8, 30, 130)
    skin_marks.line(curve([(168, 98), (172, 94), (178, 97)]), (8, 26, 50, 220), 2.4)          # nostril
    clip(head, skin_marks, 0.4)
    head.rim(-1, 4, (180, 240, 204), 0.55, 2.4)
    head.rim(-3, -4, (8, 28, 54), 0.8, 3)                                # the cheek lies over the throat
    sheet.image.alpha_composite(head.image)
    for x, y, r in ((24, -2, 13), (44, 4, 11), (62, 9, 8), (8, -5, 12), (76, 15, 5)):         # his mossy brow
        for k in range(9):
            a = k / 9 * math.pi
            sheet.line([(x, y + 3), (x + math.cos(a) * r, y + 2 - math.sin(a) * r * 0.8)],
                       mix((44, 104, 78), (140, 200, 112), k % 3 / 2), 1.6)
    lip = curve([(206, 128), (196, 141), (160, 143), (124, 143), (92, 132)])
    sheet.line(lip, (62, 124, 138), 4.4)
    sheet.line([(x, y - 1) for x, y in lip], (138, 200, 186), 1.2)
    return sheet.flat()


def close_up(t):
    """He has carried it a long way. Very carefully he hangs it on the hook."""
    u = t - CLOSE
    gape = keys(u, (0.55, 0), (1.05, 1), (1.65, 1), (2.15, 0.08))
    out = ease(span(u, 0.95, 1.75))
    drift, bob = 5 * ease(span(u, 0, 2.9)), 2 * math.sin(t * 1.3)
    image = dark_water()
    motes(image, t)
    hook = 238 + 3 * math.sin(t * 1.1), 118 + 2 * math.sin(t * 0.9)
    left, top = -60 + drift, -20 + bob
    x0, y0 = left + 60, top + 20                                              # face coordinates 0, 0
    find = mix(x0 + 150, hook[0] - 2, out), mix(y0 + 150, hook[1] + 27, out) + 4 * bump(out, 0, 1)
    shine = clamp(gape * 0.9 + out)

    jaw(image, x0, y0, gape, shine)
    if out < 0.8 and gape > 0.25:                                             # still behind his lip
        treasure(image, *find, 26, 0.5 * (1 - out), t, shine)
    put(image, face(), left, top)
    looks = keys(u, (0, 0.7), (0.5, 0.9), (1.8, 0.8), (2.2, 0.5)), keys(u, (0, 0.2), (0.9, 0.7), (1.7, 0.5),
            (2.3, -0.9))
    eye = Layer((x0 + 58, y0 + 44, x0 + 136, y0 + 126), 3)
    fish_eye(eye, x0 + 96, y0 + 86, 29, looks, bump(u, 0.25, 0.45) + 0.22 * bump(u, 1.8, 2.9))
    gleam = like(eye)
    gleam.ring(x0 + 96, y0 + 86, 20, 20, (255, 214, 110, round(210 * shine)), 3, -10, 60)     # gold in his eye
    eye.image.alpha_composite(gleam.image)
    eye.onto(image)
    whisker(image, x0, y0, t)
    line(image, hook, u, t)
    if out >= 0.8:
        treasure(image, *find, 26, 0.5 * (1 - out) + 0.08 * math.sin(t * 5) * out, t, shine)

    light = Light((168, 184, 196), 0.5)
    light.lamp(find[0], find[1], 170, (150, 104, 36), shine)
    light.lamp(200, -20, 170, (60, 70, 60))
    image = light.on(image)
    glow(image, *find, 74, (92, 58, 14), shine * 0.8)
    return image


def jaw(image, x0, y0, gape, shine):
    """The lower lip drops, and light comes out."""
    drop = 34 * gape
    sheet = Layer((x0 - 20, y0 + 110, x0 + 210, H + 6), 2)
    sheet.poly(curve([(x0 + 92, y0 + 130), (x0 + 200, y0 + 130), (x0 + 190, y0 + 146 + drop),
                      (x0 + 140, y0 + 154 + drop), (x0 + 80, y0 + 146)], 6, True),
               mix((10, 26, 48), (110, 62, 40), shine))
    chin = like(sheet)
    chin.poly(curve([(x0 + 60, y0 + 140), (x0 + 110, y0 + 143 + drop * 0.7), (x0 + 150, y0 + 146 + drop),
                     (x0 + 192, y0 + 138 + drop),
                     (x0 + 196, y0 + 146 + drop), (x0 + 176, y0 + 166 + drop), (x0 + 120,
                             y0 + 186 + drop), (x0 + 60, y0 + 210),
                     (x0 - 10, y0 + 260), (x0 - 20, y0 + 160)], 6, True), (80, 140, 150))
    skin(chin, x0 + 150, y0 + 140 + drop, 150, 90, ((0, (166, 212, 192)), (0.22, (92, 150, 154)),
                                                    (0.55, (36, 86, 112)), (1, (16, 48, 80))))
    chin.rim(-0.6, 2.2, (206, 246, 216), 0.6, 1)
    sheet.image.alpha_composite(chin.image)
    sheet.onto(image)


def whisker(image, x0, y0, t):
    """One from the tip of the nose, one from the corner of the mouth."""
    sheet = Layer((x0 + 40, y0 + 110, x0 + 250, H + 4), 2)
    for i, points in enumerate((((196, 134), (214, 146), (218, 172), (208, 200), (214, 222)),
                                ((92, 142), (84, 164), (92, 188), (84, 212), (90, 232)))):
        hair = curve([(x0 + x + 7 * noise(t * 0.9 - k * 0.5, i + 3) * k / 2, y0 + y) for k,
                      (x, y) in enumerate(points)], 6)
        left, right = ribbon(hair, [1.9 * (1 - k / len(hair)) + 0.4 for k in range(len(hair))])
        sheet.poly(left + right[::-1], (56, 112, 130))
        sheet.line(right[:-3], (150, 212, 196), 0.6)
    sheet.onto(image)


def line(image, hook, u, t):
    """The hook, big and shiny; it dips when the weight comes on it."""
    x, y = hook[0], hook[1] + 5 * bump(u, 1.7, 2.1) - 16 * bump(u, 2.45, 2.65)
    sheet = Layer((x - 30, -4, x + 20, y + 22), 3)
    sheet.line(curve([(x + 6, -6), (x + 2 * math.sin(t), y * 0.5), (x, y - 8)]), (222, 246, 236, 200), 1)
    sheet.ring(x, y - 6, 2.4, 2.4, (214, 226, 230), 1.4)
    bend = curve([(x, y - 4), (x, y + 10), (x - 4, y + 17), (x - 11, y + 16), (x - 13, y + 8)], 7)
    sheet.line(bend, (120, 138, 150), 3)
    sheet.line([(px - 0.6, py - 0.4) for px, py in bend], (240, 250, 250), 1)
    sheet.poly([(x - 14.6, y + 9), (x - 13, y + 3), (x - 9, y + 9)], (200, 214, 220))
    sheet.onto(image)


def motes(image, t):
    for i in range(14):
        x = (i * 47 + 9 * noise(t * 0.4, i) + t * 3) % (W + 20) - 10
        y = (i * 71 + 7 * noise(t * 0.5, i + 9) - t * 5) % (H + 20) - 10
        glow(image, x, y, 2 + i % 3 * 1.5, (150, 210, 190), 0.5 + 0.3 * math.sin(t + i))


# -- the proud angler, and who looks over his shoulder ---------------------------------------------

SEA = 172                                                                  # water line in this shot


@still
def soft_morning():
    """The same bay behind him, out of focus."""
    image = morning().crop((60, 14, 260, 100)).resize((W, SEA + 4), Image.BICUBIC)
    out = Image.new("RGB", (W, H))
    out.paste(image, (0, 0))
    out.paste(gradient([(0, (232, 214, 206)), (0.3, (150, 190, 196)), (1, (84, 146, 158))], W, H - SEA),
              (0, SEA))
    out = soften(out, 4)
    glow(out, 10, 60, 170, (110, 70, 34), 0.9)
    streaks = Layer((0, SEA, W, H), 1)
    rng = random.Random(8)
    for _ in range(40):
        x, y, half = rng.uniform(0, W), rng.uniform(SEA + 3, H), rng.uniform(8, 30)
        streaks.line([(x - half, y), (x + half, y)], rng.choice(((255, 244, 220, 120), (88, 140, 156, 110))), 2)
    streaks.onto(out, blur=1.6)
    return out


@kept
def rail():
    """The edge of the boat right in front of us."""
    sheet = Layer((0, 176, W, H), 2)
    top = [(x, 199 - ((x - 150) / 60) ** 2 * 0.9) for x in range(-8, W + 9, 8)]
    rng = random.Random(5)
    for drop, tone, thick in ((9, (172, 60, 54), 22), (30, (236, 224, 200), 34)):
        sheet.poly([(x, y + drop) for x, y in top] + [(x, y + drop + thick) for x, y in top[::-1]], tone)
        for _ in range(70):
            i = rng.randrange(1, len(top) - 5)
            x, y = top[i][0], top[i][1] + drop + rng.uniform(2, thick - 2)
            sheet.line([(x, y), (x + rng.uniform(8, 30), y - 0.5)],
                       mix(tone, rng.choice(((70, 40, 36), (255, 236, 200))), 0.2), 0.8)
        sheet.line([(x, y + drop + thick) for x, y in top], (70, 40, 38), 1.6)
        for i in range(3, len(top), 7):
            sheet.ellipse(top[i][0], top[i][1] + drop + 9, 1.8, 1.8, (86, 52, 46))
            sheet.ellipse(top[i][0] - 0.5, top[i][1] + drop + 8.4, 0.7, 0.7, (240, 190, 150))
    sheet.line([(x, y + 6) for x, y in top], (92, 54, 42), 9)
    sheet.line(top, (172, 114, 74), 11)
    sheet.line([(x, y - 2.6) for x, y in top], (222, 166, 112), 4)
    sheet.line([(x, y - 5) for x, y in top], (255, 224, 170), 1.2)
    for _ in range(60):
        i = rng.randrange(1, len(top) - 4)
        x, y = top[i][0], top[i][1] + rng.uniform(-4, 4)
        sheet.line([(x, y), (x + rng.uniform(6, 26), y - 0.3)], (140, 90, 60), 0.6)
    return sheet.flat()


@kept
def visitor():
    """The giant's head in the morning haze, a little out of focus."""
    head = Image.new("RGBA", face().size, (0, 0, 0, 0))
    jaw(head, 60, 20, 0.06, 0)
    head.alpha_composite(face())
    head = head.resize((228, 198), Image.BICUBIC)
    haze = Image.new("RGBA", head.size, (226, 206, 206, 255))
    haze.putalpha(head.getchannel("A").point([round(i * 0.30) for i in range(256)]))
    head = Image.alpha_composite(head, haze)
    return soften(head.convert("RGBa"), 0.8).convert("RGBA")


def onlooker(image, t):
    """He comes up without a sound and looks at it too."""
    up = keys(t, (RISE, 0), (RISE + 1.1, 1.04), (RISE + 1.6, 1))
    if up <= 0:
        return
    left, top = -64, round(-4 + 200 * (1 - up) + 2 * math.sin(t * 1.4))
    head = Image.new("RGBA", (W, SEA), (0, 0, 0, 0))
    head.paste(visitor(), (left, top))
    eye = Layer((left + 80, top + 40, left + 156, top + 122), 2)
    look = keys(t, (RISE + 1, 1), (SEEN - 0.2, 1), (SEEN + 0.1, 0.6)), keys(t, (RISE + 1, 0.3), (SEEN, 0.3),
            (SEEN + 0.2, 0.7))
    fish_eye(eye, left + 118, top + 80, 22, look, bump(t, SEEN + 0.55, SEEN + 0.85), skin_tone=(92, 126, 146))
    part = eye.flat()
    if eye.y < SEA:
        head.alpha_composite(part, (max(0, eye.x), eye.y), (max(0, -eye.x), 0))
    image.paste(head, (0, 0), head)
    foam = Layer((0, SEA - 12, 190, SEA + 10), 2)
    for i in range(9):                                                             # water runs off him
        x = 8 + i * 17 + 3 * noise(t * 2, i)
        foam.ellipse(x, SEA + 1 + noise(t * 1.6, i + 5), 13, 2.6, (250, 246, 236, 200))
    foam.onto(image, blur=1.4, alpha=clamp(up * 2))


def proud(t):
    """Close to him: the find swings in front of his eyes and shines on him."""
    u = t - PROUD
    image = soft_morning()
    onlooker(image, t)
    nudge = 0.03 * bump(t, RISE + 0.2, RISE + 1.8)                                    # the boat feels it
    rocking = 0.025 * math.sin(t * 1.5) + nudge
    swing = 0.30 * math.exp(-0.35 * u) * math.cos(u * 3.4) + 0.03 * math.sin(t * 2)
    gx, gy = 281 + 60 * swing, 92 + 2 * math.sin(t * 1.5)
    watched = ease(span(t, SEEN - 0.35, SEEN - 0.1))
    frozen = t > SEEN + 0.25
    aside = keys(t, (SEEN - 0.35, 1), (SEEN - 0.1, -1), (SEEN + 1.0, -1), (SEEN + 1.15, 0))
    clawd = Clawd(166, 214 + 2 * math.sin(t * 1.5), 10.5, tilt=rocking,
                  squash=0.012 * math.sin(t * 2.4) - 0.07 * bump(t, SEEN + 0.2, SEEN + 0.6),
                  eyes="wide" if frozen else "open" if watched else "happy",
                  look=(aside, -0.2 if watched else 0), arms=((0, 1.4 - 1.4 * watched), (0.2, 1.2)))
    trim(clawd.layer)
    clawd.light(top=(255, 250, 244), bottom=(206, 168, 176))
    clawd.layer.rim(5, 3, (255, 206, 160), 0.5, 2)                                     # the morning on his left
    clawd.layer.rim(-6, 0, (255, 208, 90), 0.6 + 0.25 * math.sin(swing * 5), 2)          # the gold on his right
    clawd.layer.rim(1.2, 1, (255, 240, 214), 0.8, 0.4)
    clawd.onto(image)
    pole = Layer((230, -6, W + 6, 176), 3)
    hx, hy = clawd.hand(1)
    pole.line([(hx - 10, hy + 26), (hx + 10, hy - 12)], (222, 184, 132), 8)
    pole.line([(hx - 7, hy + 26), (hx + 13, hy - 12)], (168, 120, 80), 2)
    pole.line([(hx + 10, hy - 12), (hx + 34, hy - 62), (326, -20)], (112, 70, 48), 4)
    pole.line([(hx + 9, hy - 13), (hx + 33, hy - 63), (325, -21)], (226, 172, 112), 1)
    pole.onto(image)
    front = rail()
    image.paste(front, (0, 176 + round(2 * math.sin(t * 1.5 + 0.5))), front)
    thread = Layer((230, -4, W, 90), 3)
    thread.line([(290, -4), (gx + 2, gy - 34)], (255, 250, 236), 1.1)
    thread.onto(image)

    light = Light((236, 228, 232), 0.42).lamp(gx, gy, 150, (120, 84, 30), 1.0)
    image = light.on(image)
    treasure(image, gx, gy, 40, -swing * 0.8, t, 0.8)
    if 0.25 < u < 2.1:
        bubble(image, 118, 30, "found it.", 18, (150, 88), u - 0.25)
    return image


@functools.lru_cache(maxsize=1)
def prepare():
    """Paints all sheets before the film needs them."""
    for t in (0.0, COMES + 0.5, CLOSE + 1.2, BITE + 0.5, YANK + 0.1, RISE + 1.0):
        shot(t)


def shot(t):
    if CLOSE <= t < BACK:
        return close_up(t)
    return wide(t) if t < PROUD else proud(t)


def draw(t, length):
    prepare()
    return shot(t)
