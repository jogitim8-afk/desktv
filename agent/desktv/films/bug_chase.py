"""Ant-sized in the grass: a beetle hunts Clawd, he turns and pounces, and one bug becomes two."""
import functools
import math
import random

from PIL import Image, ImageFilter

from ..clawd import Clawd
from ..stage import (H, W, Layer, Light, bubble, clamp, ease, ease_out, glow, gradient, mix,
                     noise, put, shadow, span, still)
from ._kit_b import bump, blade, clip, curve, dew, kept, keys, like, pan, puff, recolour, skin, trim, turned

PATH = 208                                 # where the runners' feet are
SPEED = 185.0                              # pixels a second
BRAKE, FACE, SQUARE = 3.6, 4.6, 6.2        # skid, close-up, side by side again
LEAP, LAND, POP, AGAIN = 7.3, 7.85, 9.7, 11.9
SPLASH = LAND + 0.68                       # the big drop reaches the ground
SPOT = 1050                                # where in the grass the fight is
RING = 128                                 # and where on the screen the beetle stands in it
SPAN = 1280                                # the grass repeats after this many pixels
LENGTH = 14.0


# -- the grass, from far to near -------------------------------------------------------------------

@kept
def far_light():
    """Sun through the leaves, far out of focus. A little wider than the screen."""
    image = gradient([(0, (206, 226, 120)), (0.35, (140, 190, 92)), (0.75, (58, 122, 78)),
                      (1, (36, 84, 62))], W + 120, H)
    rng = random.Random(5)
    for _ in range(40):
        x, y = rng.uniform(0, W + 120), rng.uniform(0, 190)
        puff(image, x, y, rng.uniform(18, 60), rng.choice(((58, 126, 82), (96, 160, 84), (34, 98, 76))), 0.5)
    glow(image, 330, 10, 190, (150, 130, 60), 1.0)
    rings = Layer((0, 0, W + 120, H), 2)
    for _ in range(26):
        x, y, r = rng.uniform(0, W + 120), rng.uniform(0, 150), rng.uniform(5, 15)
        rings.ellipse(x, y, r, r, (240, 244, 160, rng.randint(26, 64)))
    rings.onto(image, blur=1.6)
    return image


def tall_grass(seed, span, count, wide, dark, light, blur, high=(120, 260), gap=(0, 0)):
    """One row of blades that repeats after `span` pixels, as blurred as it is far away."""
    room = 40                                                    # so that the blur knows both sides of the seam
    sheet = Layer((-room, 0, span + room, H), 1 if blur > 3 else 2)
    for shift in (-span, 0, span):
        rng = random.Random(seed)
        for i in range(count):
            x = (i + rng.uniform(0.1, 0.9)) * span / count + shift
            lean, tall = rng.uniform(-50, 50), rng.uniform(*high)
            pale = rng.uniform(0, 0.5)
            if gap[0] < x % span < gap[1]:
                continue
            blade(sheet, (x, H), (x + lean, H - tall), rng.uniform(0.6, 1.3) * wide, dark,
                  mix(light, (236, 232, 130), pale), rng.uniform(-24, 24))
    return sheet.flat(blur=blur).crop((room, 0, room + span, H))


@kept
def back_row():
    return tall_grass(3, 640, 34, 8, (34, 92, 66), (112, 170, 84), 5)


@kept
def middle_row():
    sheet = tall_grass(8, 960, 30, 7, (30, 84, 50), (128, 186, 74), 1.7)
    for x, high, size in ((250, 96, 0.7), (640, 120, 0.8), (700, 84, 0.5)):
        toad = Layer((x - 60, H - high - 60, x + 60, H), 2)
        mushroom(toad, x, 214, high, size)
        sheet.alpha_composite(toad.flat(blur=1.7), (toad.x, toad.y))
    return sheet


@kept
def front_row():
    """The gap is where the camera stands during the fight."""
    return tall_grass(14, 1100, 12, 17, (8, 34, 30), (30, 84, 46), 5.5, (40, 170), (740, 1040))


def mushroom(sheet, x, ground, high, size):
    """A fly agaric, seen from an ant's height: gills below, a red cap with crumbs of white."""
    top = ground - high
    stem = like(sheet)
    stem.poly(curve([(x - 9 * size, ground), (x - 6 * size, ground - high * 0.4), (x - 5 * size, top),
                     (x + 5 * size, top), (x + 6 * size, ground - high * 0.4), (x + 10 * size, ground)]),
              (240, 232, 206))
    skin(stem, x + 5 * size, ground - high * 0.4, 18 * size, high * 1.2,
         ((0, (255, 250, 226)), (0.5, (222, 212, 178)), (1, (128, 130, 96))))
    skirt = like(sheet)
    skirt.poly(curve([(x - 5 * size, top + 16 * size), (x - 12 * size, top + 26 * size), (x, top + 23 * size),
                      (x + 12 * size, top + 27 * size), (x + 5 * size, top + 16 * size)]), (246, 240, 216))
    under = like(sheet)
    under.ellipse(x, top + 2 * size, 40 * size, 9 * size, (206, 186, 146))
    for i in range(-14, 15):
        under.line([(x + i * 0.4 * size, top + 1 * size), (x + i * 2.8 * size, top + 12 * size)],
                   (158, 134, 104), 0.6)
    cap = like(sheet)
    cap.poly(curve([(x - 42 * size, top + 3 * size), (x - 34 * size, top - 20 * size),
                    (x - 6 * size, top - 36 * size),
                    (x + 24 * size, top - 28 * size), (x + 42 * size, top + 2 * size), (x + 20 * size,
                            top - 3 * size),
                    (x - 18 * size, top - 3 * size)], closed=True), (214, 50, 40))
    skin(cap, x + 16 * size, top - 24 * size, 66 * size, 44 * size,
         ((0, (255, 170, 110)), (0.22, (240, 84, 54)), (0.6, (198, 40, 40)), (1, (92, 18, 38))))
    crumbs = like(sheet)
    for bx, by, r in ((-24, -14, 4), (-10, -26, 5), (6, -16, 6), (18, -28, 3.6), (30, -12, 5), (-34, -4, 3),
                      (-8, -9, 3), (17, -7, 3)):
        crumbs.ellipse(x + bx * size, top + by * size + 1, r * size, r * 0.8 * size, (190, 160, 140))
        crumbs.ellipse(x + bx * size, top + by * size, r * size, r * 0.75 * size, (255, 248, 228))
    clip(cap, crumbs)
    for part in (stem, skirt, under, cap):
        sheet.image.alpha_composite(part.image)


def daisy(sheet, x, y, size, lean):
    """Seen from below and the side, with the sun shining through the petals."""
    petals, n = [], 17
    for i in range(n):
        a = i / n * math.tau + 0.1
        petals.append((math.sin(a), a))
    for depth, a in sorted(petals):
        far = 27 * size * (0.92 + 0.12 * math.sin(a * 5))
        tx, ty = x + math.cos(a) * far, y + depth * far * 0.5 + lean * math.cos(a) * 5
        wx, wy = -math.sin(a) * 4.4 * size, math.cos(a) * 3 * size + 1.5 * size
        mid = (x + (tx - x) * 0.62, y + (ty - y) * 0.62)
        leaf = curve([(x, y), (mid[0] + wx, mid[1] + wy), (tx, ty), (mid[0] - wx, mid[1] - wy)], 5, True)
        sheet.poly(leaf, mix((255, 255, 246), (196, 206, 196), clamp(0.5 - depth * 0.5)))
        sheet.line([(x, y), (mix(x, tx, 0.8), mix(y, ty, 0.8))], (206, 212, 196), 0.5)
    eye = like(sheet)
    eye.ellipse(x, y - 1.5 * size, 9.5 * size, 6.4 * size, (246, 190, 40))
    skin(eye, x + 3 * size, y - 5 * size, 15 * size, 11 * size,
         ((0, (255, 240, 130)), (0.5, (246, 184, 44)), (1, (168, 98, 24))))
    rng = random.Random(2)
    for _ in range(40):
        a, r = rng.uniform(0, 6.3), rng.random() ** 0.5
        eye.ellipse(x + math.cos(a) * r * 8.4 * size, y - 1.5 * size + math.sin(a) * r * 5.4 * size, 0.7, 0.6,
                    rng.choice(((255, 232, 120), (200, 126, 30))))
    sheet.image.alpha_composite(eye.image)


@kept
def ground_row():
    """The sharp part: mossy ground, blades with dew, clover, pebbles, a daisy and a mushroom."""
    sheet = Layer((0, 0, SPAN, H), 2)
    for shift in (-SPAN, 0, SPAN):
        rng = random.Random(21)
        for i in range(30):                                      # blades that stand behind the path
            x = (i + rng.uniform(0.1, 0.9)) * SPAN / 30 + shift
            root, tall = 194 + rng.uniform(0, 6), rng.uniform(50, 230)
            tip = (x + rng.uniform(-60, 60), root - tall)
            line = blade(sheet, (x, root), tip, rng.uniform(2.6, 5.4), (22, 74, 34),
                         mix((120, 190, 62), (214, 226, 98), rng.random()), rng.uniform(-22, 22), 14)
            for _ in range(rng.choice((0, 1, 1, 2))):
                px, py = line[rng.randrange(4, 12)]
                dew(sheet, px, py, rng.uniform(1.6, 3.4))
        stem = [(372 + shift, 200), (380 + shift, 130), (368 + shift, 70)]
        sheet.line(curve(stem), (92, 150, 58), 3.4)
        sheet.line([(px + 0.8, py) for px, py in curve(stem)], (170, 208, 92), 1)
        daisy(sheet, 368 + shift, 66, 1.05, 0.5)
        stem = [(1286 + shift, 200), (1272 + shift, 120), (1282 + shift, 52)]
        sheet.line(curve(stem), (92, 150, 58), 3.6)
        sheet.line([(px + 0.8, py) for px, py in curve(stem)], (170, 208, 92), 1)
        daisy(sheet, 1282 + shift, 50, 1.15, -0.5)
        mushroom(sheet, 742 + shift, 200, 118, 1.15)
        mushroom(sheet, 790 + shift, 202, 58, 0.55)
        soil(sheet, shift, rng)
    return sheet.flat()


def soil(sheet, shift, rng):
    """The trodden path with moss on both sides."""
    floor = like(sheet)
    edge = [(x + shift, 191 + 3 * math.sin(x * math.tau / SPAN * 9) + 2 * math.sin(x * math.tau / SPAN * 23))
            for x in range(0, SPAN + 1, 8)]
    floor.poly([(shift, H), *edge, (SPAN + shift, H)], (96, 128, 62))
    floor.shade((255, 255, 236), (120, 140, 128), 188, H)
    marks = like(sheet)
    for _ in range(170):                                         # worn earth
        x, y = rng.uniform(0, SPAN) + shift, rng.gauss(211, 5)
        marks.ellipse(x, y, rng.uniform(8, 26), rng.uniform(1.5, 4), (146, 122, 78, 120))
    clip(floor, marks, 1.2)
    sheet.image.alpha_composite(floor.image)
    for _ in range(620):                                         # moss and stubble
        x, y = rng.uniform(0, SPAN) + shift, rng.choice((rng.uniform(190, 202), rng.uniform(219, 238)))
        tall = rng.uniform(3, 9)
        colour = mix((58, 104, 44), (168, 196, 84), rng.random() * (1 if y < 204 else 0.6))
        sheet.line([(x, y), (x + rng.uniform(-3, 3), y - tall)], colour, rng.uniform(0.7, 1.5))
    for _ in range(70):                                          # grit, crumbs of earth
        x, y, r = rng.uniform(0, SPAN) + shift, rng.uniform(203, 222), rng.uniform(0.8, 2)
        sheet.ellipse(x + 0.6, y + 0.8, r, r * 0.7, (74, 72, 44))
        sheet.ellipse(x, y, r, r * 0.7, rng.choice(((186, 166, 120), (150, 130, 92), (206, 194, 150))))
    for _ in range(9):
        pebble(sheet, rng.uniform(0, SPAN) + shift, rng.uniform(197, 201), rng.uniform(5, 11))
    for _ in range(16):
        clover(sheet, rng.uniform(0, SPAN) + shift, rng.uniform(196, 200), rng.uniform(0.7, 1.2), rng)
    for x, y, a in ((180, 226, 0.4), (470, 198, 2.0), (1010, 224, 1.1), (1262, 226, 0.2)):   # fallen petals
        dx, dy = math.cos(a) * 9, math.sin(a) * 3
        sheet.poly(curve([(x + shift - dx, y - dy), (x + shift + 1, y - 3), (x + shift + dx, y + dy),
                          (x + shift - 1, y + 2)], 5, True), (244, 240, 226))


def pebble(sheet, x, y, r):
    stone = like(sheet)
    stone.poly(curve([(x - r, y + r * 0.3), (x - r * 0.6, y - r * 0.6), (x + r * 0.3, y - r * 0.8),
                      (x + r, y), (x + r * 0.7, y + r * 0.55), (x - r * 0.5, y + r * 0.6)], 6, True), (150, 150,
                              150))
    skin(stone, x + r * 0.4, y - r * 0.6, r * 1.8, r * 1.4,
         ((0, (232, 230, 206)), (0.45, (150, 156, 146)), (1, (54, 70, 66))))
    sheet.image.alpha_composite(stone.image)


def clover(sheet, x, y, size, rng):
    high = rng.uniform(12, 26) * size
    top = (x + rng.uniform(-6, 6), y - high)
    sheet.line([(x, y), (mix(x, top[0], 0.3), y - high * 0.6), top], (92, 142, 62), 1.1)
    for a in (-2.6, -0.5, -1.55):
        cx, cy = top[0] + math.cos(a) * 5 * size, top[1] + math.sin(a) * 3.4 * size
        for side in (-1, 1):
            sheet.ellipse(cx - math.sin(a) * 2.2 * side * size, cy + math.cos(a) * 1.6 * side * size,
                          4 * size, 3 * size, (88, 156, 72) if side < 0 else (122, 184, 84))
        sheet.line([top, (cx + math.cos(a) * 3 * size, cy + math.sin(a) * 2 * size)], (178, 214, 128), 0.6)


@kept
def sunbeams():
    sheet = Layer(scale=1)
    for x, wide, alpha in ((150, 26, 46), (214, 40, 58), (290, 22, 44)):
        sheet.poly([(x + 60, -10), (x + 60 + wide, -10), (x - 130 + wide * 1.7, H + 10), (x - 130, H + 10)],
                   (250, 244, 170, alpha))
    return sheet.flat(blur=7)


# -- the beetle ------------------------------------------------------------------------------------

SHELL = ((0, (255, 250, 206)), (0.10, (206, 244, 130)), (0.24, (66, 206, 150)), (0.42, (30, 150, 190)),
         (0.62, (64, 84, 200)), (0.82, (112, 44, 156)), (1, (44, 16, 66)))
HORN, SHINE = (44, 28, 62), (142, 120, 190)


@kept
def shell():
    """The body without legs, 104 x 72, facing right."""
    sheet = Layer((0, 0, 104, 72), 4)
    belly = like(sheet)
    belly.poly(curve([(8, 46), (30, 54), (66, 54), (88, 46), (60, 42), (30, 42)], 6, True), (58, 34, 66))
    belly.shade((210, 180, 220), (255, 255, 200), 42, 56)
    wings = like(sheet)
    wings.poly(curve([(66, 49), (69, 34), (64, 18), (48, 7), (28, 9), (11, 24), (3, 44), (14, 49), (40, 51)], 8,
                     True),
               (60, 160, 180))
    skin(wings, 50, 11, 62, 50, SHELL)
    marks = like(sheet)
    for k in range(5):                                                  # grooves along the wing case
        u = 0.18 + k * 0.17
        line = curve([(66 - u * 2, 20 + u * 27), (44, 8 + u * 38), (22, 14 + u * 34), (7, 42 + u * 7)], 9)
        marks.line(line, (20, 14, 60, 110), 0.7)
        marks.line([(x, y + 0.8) for x, y in line], (220, 255, 240, 70), 0.5)
        for x, y in line[2::3]:
            marks.ellipse(x, y + 3, 0.55, 0.5, (14, 10, 50, 120))
    clip(wings, marks)
    shine = like(sheet)
    shine.poly(curve([(34, 13), (46, 10), (57, 15), (60, 22), (50, 17), (38, 17)], 6, True),
               (255, 255, 250, 235))
    shine.ellipse(23, 21, 3.6, 2, (255, 255, 255, 150))
    clip(wings, shine, 0.5)
    bounce = like(sheet)
    bounce.line(curve([(8, 45), (30, 48.5), (64, 47)]), (190, 240, 120, 150), 1.8)
    clip(wings, bounce, 0.7)
    neck = like(sheet)
    neck.poly(curve([(65, 48), (68, 30), (67, 19), (78, 22), (86, 33), (86, 46), (76, 50)], 7, True),
              (70, 80, 190))
    skin(neck, 76, 23, 26, 32, SHELL)
    neck.rim(1.2, 0.4, (30, 16, 66), 0.7, 0.4)
    head = like(sheet)
    head.poly(curve([(83, 33), (92, 31), (99, 38), (98, 47), (90, 51), (82, 47)], 7, True), (50, 60, 160))
    skin(head, 92, 32, 20, 22, SHELL[2:3] + SHELL[3:])
    for part in (belly, wings, neck, head):
        sheet.image.alpha_composite(part.image)
    sheet.rim(-1, 1, (255, 252, 190), 0.55, 0.5)
    return sheet.image


def beetle(image, x, ground, size, way, t, *, pace=0.0, tilt=0.0, rear=0.0, snap=0.0, flat=0.0, look=0.0,
           dazed=False):
    """way: 1 looks right. pace: steps a second. rear: front up. snap: jaws open 0..1. flat: squashed."""
    s = size
    phase = t * pace
    bob = abs(math.sin(phase * math.tau)) * 2.2 * s if pace else math.sin(t * 3) * 0.6 * s
    angle = tilt - rear * 0.5
    c, sn = math.cos(angle), math.sin(angle)
    cx, cy = x, ground - (34 - 16 * flat) * s - bob - rear * 9 * s

    def at(bx, by):
        dx, dy = (bx - 52) * s, (by - 36) * s * (1 - flat * 0.6)
        return cx + way * (dx * c - dy * sn), cy + dx * sn + dy * c

    box = (x - 84 * s, ground - 92 * s, x + 84 * s, ground + 8 * s)
    far, near = Layer(box, 3), Layer(box, 3)
    for k, hip in enumerate((26, 48, 70)):
        for sheet, side in ((far, 0.5), (near, 0.0)):
            step = math.sin((phase + side + k * 0.5) * math.tau) if pace else 0.0
            lift = max(0.0, math.cos((phase + side + k * 0.5) * math.tau)) if pace else 0.0
            out = (-24, -2, 22)[k] + (5 if side else 0)
            reach = rear * (18 if k == 2 else 0)
            foot = (x + way * (hip - 52 + out + step * 12 + reach * 0.4) * s,
                    ground - (lift * 9 + reach * (1.7 + 0.2 * math.sin(t * 17 + side * 5)) + 4 * side) * s)
            leg(sheet, at(hip, 49), foot, way * (-1 if k == 0 else 1), s, side > 0)
    far.onto(image)
    feelers(near, at, s, t, pace, snap)
    near.onto(image)
    body = turned(shell(), s / 4 * (1 + flat * 0.18), s / 4 * (1 - flat * 0.6), angle)
    if way < 0:
        body = body.transpose(Image.FLIP_LEFT_RIGHT)
    put(image, body, cx - body.width / 2, cy - body.height / 2)
    face = Layer((min(at(80, 40)[0], at(108, 40)[0]) - 14 * s, cy - 40 * s,
                  max(at(80, 40)[0], at(108, 40)[0]) + 14 * s,
                  ground + 6 * s), 4)
    for low in (0, 1):                                                   # jaws, open and shut
        gape = (0.25 + snap * 0.9) * (1 if low else -0.8)
        a, tip = (96, 45 + low * 2), (109, 46 + gape * 9)
        jaw = curve([at(*a), at(104, 45 + gape * 12), at(*tip)], 5)
        face.line(jaw, HORN, 2.6 * s)
        face.line(jaw[1:-2], SHINE, 0.8 * s)
    ex, ey = at(91, 39)
    face.ellipse(ex, ey, 5.2 * s, 5.4 * s, (30, 18, 50))
    face.ellipse(ex, ey, 4.4 * s, 4.6 * s, (255, 208, 74))
    if dazed:
        face.ring(ex, ey, 2.8 * s, 2.8 * s, (40, 20, 50), 1.1 * s, 40, 330)
    else:
        face.ellipse(ex + way * (1.4 + look) * s, ey + 0.6 * s, 2.1 * s, 2.6 * s, (26, 14, 34))
        face.ellipse(ex + way * (0.6 + look) * s, ey - 0.8 * s, 0.9 * s, 0.9 * s, (255, 255, 255))
        face.poly([at(84, 31), at(99, 38.4), at(98, 34), at(90, 29)], (38, 74, 150))   # a cross lid
        face.line([at(85, 33), at(98, 38.6)], (150, 226, 210), 0.7 * s)
    face.onto(image)


def leg(sheet, hip, foot, out, s, far):
    """Thigh, shin and a hooked foot. The knee stands high, as insects have it."""
    knee = ((hip[0] + foot[0]) / 2 + out * 7 * s, min(hip[1] - 7 * s, (hip[1] + foot[1]) / 2 - 12 * s))
    dark = (30, 20, 46) if far else HORN
    sheet.line([hip, knee], dark, 4.4 * s)
    sheet.line([knee, foot], dark, 2.7 * s)
    sheet.line([foot, (foot[0] + out * 5 * s, foot[1] + 1.2 * s)], dark, 1.6 * s)
    for v in (0.45, 0.7):                                                # thorns on the shin
        px, py = mix(knee[0], foot[0], v), mix(knee[1], foot[1], v)
        sheet.line([(px, py), (px + out * 3 * s, py + 1 * s)], dark, 0.9 * s)
    if not far:
        sheet.line([(mix(hip[0], knee[0], 0.25), mix(hip[1], knee[1], 0.25) - 0.9 * s),
                    (mix(hip[0], knee[0], 0.85), mix(hip[1], knee[1], 0.85) - 0.9 * s)], (112, 150,
                            206), 1.1 * s)
        sheet.line([(knee[0], knee[1] + 1 * s), (mix(knee[0], foot[0], 0.7), mix(knee[1], foot[1], 0.7))],
                   SHINE, 0.7 * s)


def feelers(sheet, at, s, t, pace, snap):
    for i in (0, 1):
        wag = 5 * noise(t * (5 if pace else 3), 30 + i) - snap * 4
        line = curve([at(94, 34), at(98 + i * 3, 20 + wag * 0.4), at(110 + i * 5, 12 + wag + i * 4),
                      at(118 + i * 4, 14 + wag * 1.4 + i * 5)], 6)
        sheet.line(line, HORN, 1.5 * s)
        for px, py in line[8::3]:
            sheet.ellipse(px, py, 1.5 * s, 1.5 * s, (70, 48, 96))
        sheet.ellipse(*line[-1], 2.6 * s, 2.2 * s, (108, 70, 130))


# -- Clawd -----------------------------------------------------------------------------------------

EARTH = ((122, 96, 58), (150, 122, 76), (96, 136, 60), (190, 168, 116))
WATER = ((222, 246, 236), (170, 220, 200), (255, 255, 255))
SUN_EDGE = (-1.5, 1.3, (255, 240, 150), 0.9)


def running(x, t, way, look, u=6.2, eyes="wide"):
    """A gallop: hind legs push, all four in the air, front legs land."""
    phase = t * 2.7 % 1
    air = max(0.0, math.sin(phase * math.tau))
    push = math.cos(phase * math.tau)
    hind, front = max(0.0, push) * 1.3, max(0.0, -push) * 1.3
    legs = (hind, hind * 0.7, front * 0.7, front) if way > 0 else (front, front * 0.7, hind * 0.7, hind)
    flap = 1.5 * math.sin(phase * math.tau + 0.9)
    return Clawd(x, PATH, u, lift=air * 16, squash=0.09 * push - 0.08 * air, tilt=way * (0.09 - 0.19 * push),
                 eyes=eyes, look=look, legs=legs, arms=((0.5, 2.6 + flap), (0.5, 2.6 - flap)))


def lit(clawd):
    trim(clawd.layer)
    clawd.light(top=(255, 255, 250), bottom=(206, 188, 190))
    clawd.layer.rim(-3.4, 3, (255, 184, 112), 0.6, 1.6)                # warm sun round the corner
    clawd.layer.rim(*SUN_EDGE, 0.6)
    return clawd


# -- grass that moves ------------------------------------------------------------------------------

def near_blades(image, cam, runners, t, gust=0.0):
    """Sharp blades beside the path; they are swept along and swing back behind the runners."""
    sheet = Layer((0, 120, W, H), 2)
    first = int((cam - 60) // 46)
    for i in range(first, first + 10):
        rng = random.Random(i * 7 + 3)
        x = i * 46 + rng.uniform(-18, 18) - cam
        tall, y = rng.uniform(26, 64), rng.uniform(218, 232)
        push = 5 * noise(t * 0.9, i)
        for rx, way in runners:
            behind = (rx - x) * way
            if behind > -26:
                push += way * 34 * math.exp(-max(0.0, behind) / 70) * math.cos(max(0.0, behind) / 30) * (
                    1 if behind > 0 else 1 + behind / 26)
        if gust:
            push += math.copysign(gust * 40 * math.exp(-abs(x - RING) / 120), x - RING)
        tip = (x + rng.uniform(-14, 14) + push, y - tall + abs(push) * 0.35)
        line = blade(sheet, (x, y + 8), tip, rng.uniform(2.6, 4.4), (24, 78, 36),
                     mix((134, 196, 66), (210, 222, 96), rng.random()), -push * 0.35 + rng.uniform(-6, 6), 7)
        if i % 3 == 0:
            dew(sheet, *line[5], 2.6)
    sheet.onto(image)


def dust(image, x, ground, age, way, seed, big=1.0):
    """One kick of earth: crumbs fly, the cloud grows and thins out."""
    if not 0 < age < 0.7:
        return
    u = age / 0.7
    rng = random.Random(seed)
    for _ in range(3):
        puff(image, x - way * (4 + 20 * ease_out(u)) * rng.uniform(0.6, 1.3) * big,
             ground - 3 - rng.uniform(4, 14) * u * big, (5 + 11 * ease_out(u)) * big, (236, 222,
                     170), 0.75 * (1 - u))


def spray(image, x, y, age, seed, count, force, colours, wide=0):
    """Bits of earth or water thrown up, falling back."""
    if not 0 < age < 1.2:
        return
    rng = random.Random(seed)
    sheet = Layer((x - 120, y - 130, x + 120, y + 12), 2)
    for _ in range(count):
        a, v, r = rng.uniform(0.2, 1.15), force * rng.uniform(0.45, 1.1), rng.uniform(0.8, 2.3)
        a = rng.choice((a, math.pi - a))                              # to both sides, not in his face
        px, py = x + math.cos(a) * (wide + v * 0.8 * age), y - math.sin(a) * v * age + 260 * age * age
        if py < y + 6:
            sheet.ellipse(px, py, r, r, rng.choice(colours))
    sheet.onto(image)


def motes(image, cam, t):
    for i in range(9):
        x = (i * 83 + noise(t * 0.4, i) * 26 - cam * (0.5 + i % 3 * 0.2)) % 380 - 30
        y = 40 + (i * 47) % 130 + 12 * noise(t * 0.6, i + 40)
        glow(image, x, y, 4 + i % 3 * 2, (255, 246, 170), 0.5 + 0.3 * noise(t * 2, i))


# -- shots -----------------------------------------------------------------------------------------

def world(cam, t):
    """Everything behind the runners."""
    image = Image.new("RGB", (W, H))
    pan(image, far_light(), 60 + 55 * math.sin(cam * 0.002))
    pan(image, back_row(), cam * 0.22, 640)
    pan(image, middle_row(), cam * 0.5, 960)
    beams = sunbeams()
    image.paste(beams, (round(6 * math.sin(t * 0.5)), 0), beams)
    motes(image, cam, t)
    pan(image, ground_row(), cam, SPAN)
    return image


def finish(image, cam, shake=0.0):
    """Sun and leaf shade over the picture, then the blurred blades in front."""
    light = Light((210, 206, 186), 0.36)
    light.lamp(290, -10, 230, (100, 90, 30), 1.0)
    for i in range(3):                                               # patches of sun on the path
        x = (i * 190 - cam) % 570 - 110
        light.lamp(x, 196, 74, (120, 104, 36), 1.0, 46)
    image = light.on(image)
    pan(image, front_row(), cam * 1.75 + shake, 1100)
    return image


def camera(t):
    """How far the camera has run; it brakes late and swings back."""
    if t >= AGAIN:
        return SPOT + 120 + SPEED * (t - AGAIN)
    late = t - BRAKE
    start = SPOT - 60 - SPEED * BRAKE
    if late < 0:
        return start + SPEED * t
    return SPOT - 60 + 60 * math.sin(clamp(late / 0.9) * math.pi / 2) * 1.35 - 21 * ease(span(late, 0.55, 1.0))


def chase(t):
    cam = camera(t)
    image = world(cam, t)
    two = t >= AGAIN
    stop = 0 if two else span(t, BRAKE, BRAKE + 0.55)
    if two:
        me = keys(t, (AGAIN, 196), (AGAIN + 1.0, 250), (LENGTH, 238))
    else:
        me = keys(t, (0, 214), (1.4, 196), (2.6, 226), (BRAKE, 214)) + 6 * math.sin(t * 3)
        me += (1185 - camera(t) - me) * ease(stop) if stop else 0
    hunters = ((me - 108 + 6 * math.sin(t * 4), 0.8), (me - 188 + 8 * math.sin(t * 3 + 2), 0.74)) if two else (
        (me - 122 + keys(t, (0, 0), (1.5, 16), (2.2, -6), (3.3, 22), (BRAKE + 0.5, 4)), 1.0),)
    runs = [(me, 1), *((x, 1) for x, _ in hunters)]
    for x, size in ((me, 1.0), *hunters):
        shadow(image, x - 6, PATH + 2, 40 * size, 7 * size, 0.6)
    beat = 1 / 2.7
    for x, seed in ((me - 26, 0), *((x - 22, k + 9) for k, (x, _) in enumerate(hunters))):
        for k in range(2):
            age = t % beat + k * beat
            if t - age >= 0:
                dust(image, x - SPEED * age * (1 - stop), PATH, age, 1, int(t / beat) - k + seed)
    for x, size in hunters[::-1]:
        beetle(image, x, PATH + 1, size, 1, t + x * 0.001, pace=3.4 * (1 - stop),
               tilt=0.05 * math.sin(t * 21) - 0.14 * bump(stop, 0, 1),
               snap=0.5 + 0.5 * math.sin(t * 13 + size * 9))
    if stop:
        skid = bump(stop, 0, 1)
        turn = ease(span(t, BRAKE + 0.5, BRAKE + 0.75))
        clawd = Clawd(me, PATH, 6.2, tilt=-0.24 * skid, squash=0.10 * skid, look=(mix(1, -1, turn), 0),
                      eyes="wide" if turn < 0.5 else "angry",
                      arms=((0.4, 2.5 - turn * 2.5), (0.4, 2.5 - turn * 2.5)),
                      legs=(0, 0, 0.5 * skid, 0.8 * skid))
        dust(image, me + 30, PATH, t - BRAKE, -1, 77, 1.5)
        dust(image, me + 22, PATH, t - BRAKE - 0.18, -1, 78, 1.5)
    else:
        back = bump(t % 1.7, 0.7, 1.35)                               # a look over the shoulder
        clawd = running(me, t, 1, (1 - 2.2 * back, 0))
    lit(clawd).onto(image)
    near_blades(image, cam, runs, t)
    return finish(image, cam)


@still
def close_backdrop():
    """The same grass seen through a longer lens."""
    image = world(SPOT - 40, 0).crop((40, 30, 200, 150)).resize((W, H), Image.BICUBIC)
    image = image.filter(ImageFilter.GaussianBlur(6))
    rng = random.Random(3)
    dots = Layer()
    for _ in range(16):
        x, y, r = rng.uniform(0, W), rng.uniform(0, 130), rng.uniform(7, 17)
        dots.ellipse(x, y, r, r, (246, 246, 170, rng.randint(26, 60)))
    dots.onto(image, blur=1)
    return image


def close_up(t):
    """Enough is enough. Past the beetle's feelers we see him get angry."""
    u = span(t, FACE, SQUARE)
    image = close_backdrop()
    motes(image, 0, t)
    push = ease(u)
    size = 15 + 2.2 * push
    puffed = 0.03 * math.sin(t * 11) * u
    cross = t > FACE + 0.42
    clawd = Clawd(186 - 6 * push, 268 + 10 * push, size,
                  squash=puffed - 0.06 * bump(t, FACE + 0.42, FACE + 0.7),
                  tilt=-0.03 * push, eyes="angry" if cross else "open", look=(-1, 0.1),
                  blink=bump(t, FACE + 0.22, FACE + 0.42), arms=((-0.2, 0), (-0.2, 0)))
    trim(clawd.layer)
    clawd.light(top=(255, 255, 250), bottom=(196, 164, 172))
    clawd.layer.rim(-7, 6, (255, 190, 120), 0.75, 3.5)                 # the sun behind him
    clawd.layer.rim(-1.6, 1.4, (255, 244, 170), 0.9, 0.7)
    dapple = like(clawd.layer)
    for x, wide, lean in ((70, 26, 74), (150, 9, 30), (196, 34, 96), (262, 12, 40)):   # shade of the leaves
        x += 9 * noise(t * 1.1, x)
        dapple.poly([(x, 80), (x + wide * 0.4, 80), (x + wide - lean, 270), (x - lean, 270)], (110, 34, 60, 70))
    clip(clawd.layer, dapple, 4)
    clawd.onto(image)
    light = Light((176, 188, 172), 0.45).lamp(270, 20, 220, (110, 96, 40))
    image = light.on(image)
    near = Layer((-60, 40, 190, H + 30), 1)
    beetle_head(near, t)
    near.onto(image, blur=3.4)
    if t > FACE + 0.75:
        bubble(image, 92, 40, "that's it.", 17, (120, 84), t - FACE - 0.75)
    return image


def beetle_head(sheet, t):
    """The beetle's brow and feelers, close to the lens."""
    sway = 6 * noise(t * 1.4, 3)
    sheet.poly(curve([(-60, 250), (-40, 176), (10, 160), (56, 186), (78, 236), (60, 280)], 6, True),
               (40, 60, 130))
    skin(sheet, 20, 158, 100, 100, SHELL[1:2] + SHELL[2:])
    sheet.ellipse(52, 206, 25, 27, (40, 24, 70))                        # his eye, a sun in it
    sheet.ellipse(54, 207, 21, 23, (250, 190, 60))
    sheet.ellipse(63, 209, 11, 13, (34, 18, 40))
    sheet.ellipse(58, 200, 5, 5, (255, 255, 240))
    sheet.poly([(18, 176), (66, 172), (86, 206), (60, 196), (22, 200)], (46, 110, 170))
    for i in (0, 1):
        wag = 12 * noise(t * 4, i + 5)
        line = curve([(44, 180), (70 + i * 14, 130 + sway), (112 + i * 26, 112 + wag + i * 20),
                      (140 + i * 24, 122 + wag * 1.5 + i * 24)], 7)
        sheet.line(line, HORN, 6)
        sheet.ellipse(*line[-1], 8, 6, (108, 70, 130))


def hanging_drop(image, t):
    """A big drop at a leaf tip; the whole scene stands on its head in it."""
    hit = t - LAND
    fall = max(0.0, hit - 0.12)
    wobble = 3 * math.exp(-2.4 * hit) * math.sin(hit * 19) if hit > 0 else 0
    leaf = Layer((0, 0, 120, 110), 2)
    blade(leaf, (-14, 8), (60, 46 - (6 * ease_out(fall * 3) - wobble if hit > 0 else 0)), 9, (40, 110, 44),
          (196, 220, 92), 16, 14)
    leaf.onto(image)
    x, y, r = 60, 64 + 420 * fall * fall, 18
    if t > SPLASH:
        return
    lens = image.crop((x - 50, 96, x + 170, 236)).transpose(Image.ROTATE_180).resize((r * 8, r * 10),
            Image.BILINEAR)
    ball = Layer((x - r - 2, y - r - 8, x + r + 2, y + r + 2), 4)
    stretch = 1 + clamp(fall * 3) * 0.12
    ball.poly(curve([(x, y - r - 6 / stretch), (x + r * 0.62, y - r * 0.6), (x + r, y + r * 0.15),
                     (x + r * 0.62, y + r * 0.86),
                     (x, y + r), (x - r * 0.62, y + r * 0.86), (x - r, y + r * 0.15), (x - r * 0.62,
                             y - r * 0.6)], 6, True),
              (120, 180, 120))
    scene = Image.new("RGB", ball.image.size, (120, 170, 100))
    scene.paste(lens.point([min(255, round(24 + i * 1.25)) for i in range(256)] * 3), (8, 0))
    recolour(ball, scene)
    edge = like(ball)
    edge.ring(x, y, r, r, (10, 50, 40, 170), 3.5, 150, 330)
    edge.ring(x, y, r - 1, r - 1, (240, 255, 220, 200), 2, 20, 110)
    clip(ball, edge, 0.8)
    ball.ellipse(x - 5, y - 6, 3.2, 2.4, (255, 255, 255))
    ball.ellipse(x - 8.5, y - 1.5, 1.2, 1.2, (255, 255, 255))
    ball.onto(image)


def duel(t):
    """From the side: the pounce, the pride, and what crawls out."""
    hit = t - LAND
    jolt = 7 * math.exp(-5 * hit) * math.sin(hit * 34) if hit > 0 else 0
    cam = SPOT - 10 + 6 * ease(span(t, SQUARE, LEAP)) + jolt * 0.5
    image = world(cam, t)
    if t < LAND:
        image = before(image, t)
    else:
        image = after(image, t)
    hanging_drop(image, t)
    near_blades(image, cam, (), t, math.exp(-3 * hit) * math.cos(hit * 9) if hit > 0 else 0)
    image = finish(image, cam, jolt)
    if LAND + 0.55 < t < POP - 0.25:
        bubble(image, 226, 88, "fixed it.", 18, (172, 122), t - LAND - 0.55)
    return image


def before(image, t):
    crouch = ease(span(t, SQUARE + 0.2, SQUARE + 0.6)) * (1 - span(t, LEAP - 0.08, LEAP))
    fly = span(t, LEAP, LAND)
    wiggle = math.sin(t * 24) * crouch * bump(t, SQUARE + 0.45, LEAP)
    x = mix(246, RING, fly) + wiggle * 2.5
    up = 4 * fly * (1 - fly) * 74 + 26 * fly
    scared = ease(span(t, LEAP + 0.1, LEAP + 0.3))
    shadow(image, RING, PATH + 3, 46, 7, 0.6)
    shadow(image, x, PATH + 3, 40 - up * 0.12, 7, 0.6 - up * 0.003)
    beetle(image, RING, PATH + 1, 1.0, 1, t, rear=0.7 * ease(span(t, SQUARE, SQUARE + 0.4)) * (1 - scared),
           snap=0.5 + 0.5 * math.sin(t * 18), flat=scared * 0.35)
    clawd = Clawd(x, PATH, 6.2, lift=up, crouch=crouch * 0.75, squash=0.10 * crouch - 0.16 * bump(fly, 0, 0.7),
                  tilt=wiggle * 0.03 + 0.10 * crouch - 0.34 * bump(fly, 0, 1), eyes="angry", look=(-1,
                          0.4 * fly),
                  arms=((0.6 * fly, 3.4 * fly - crouch), (0.6 * fly, 3.4 * fly - crouch)),
                  legs=(1.2 * bump(fly, 0, 1),) * 4)
    lit(clawd).onto(image)
    dust(image, 256, PATH, t - LEAP, -1, 31, 1.4)
    return image


def after(image, t):
    age, out = t - LAND, t - POP
    ring = ease_out(age / 0.7)
    for side in (-1, 1):
        for k in range(3):
            puff(image, RING + side * (46 + ring * (22 + k * 24)), PATH - 4 - k * 4 * ring, 13 + 13 * ring,
                 (238, 226, 178), 0.85 * (1 - ring))
    press = 0.34 * math.exp(-4.5 * age) * math.cos(age * 17)
    tremble = math.sin(t * 40) * 1.4 * span(t, POP - 0.65, POP) * (out < 0)
    hop = 4 * clamp(out / 0.45) * (1 - clamp(out / 0.45)) * 40 if out > 0 else 0
    gone = clamp(out / 0.4)
    high = 13 * (1 - gone)
    shadow(image, RING, PATH + 3, 48, 7, 0.7)
    if out < 0:
        beetle(image, RING, PATH + 2, 0.98, 1, t, flat=0.95, dazed=True, pace=0)
    for side in (-1, 1):
        if out > 0:
            far = (84, 108)[side > 0] * ease_out(out / 0.8)
            x = RING + side * far
            facing = side if out < 0.62 else -side                   # they run out, then turn to him
            shadow(image, x, PATH + 3, 30, 5, 0.6)
            dust(image, x, PATH, out, side, 50 + side)
            beetle(image, x, PATH + 1, 0.72, facing, t + side, pace=4 * (1 - span(out, 0.5, 0.8)),
                   rear=0.5 * ease(span(out, 1.0,
                                        1.3)), snap=0.5 + 0.5 * math.sin(t * 16 + side) if out > 0.9 else 0)
    if out < 0:
        eyes, look = ("happy", (0, 0)) if t > LAND + 0.3 and t < POP - 0.5 else ("open", (0, 0.8))
    else:
        eyes, look = "wide", (keys(out, (0.5, 0), (0.7, -1), (1.05, -1), (1.25, 1), (1.7, 1), (1.9, 0)), 0.3)
    proud = ease(span(t, LAND + 0.5, LAND + 0.75)) * (1 - ease(span(t, POP - 0.7, POP - 0.5)))
    panic = ease(span(out, 1.75, 1.95))
    clawd = Clawd(RING + tremble, PATH, 6.2, lift=high + hop,
                  squash=press - 0.10 * panic + 0.02 * math.sin(t * 5),
                  eyes=eyes, look=look, arms=((0.2, 2.2 * proud + 3 * panic), (0.2, 2.2 * proud + 3 * panic)),
                  blink=bump(out, 0.3, 0.45) if out > 0 else 0, crouch=0.5 * clamp(1 - age * 2))
    lit(clawd).onto(image)
    spray(image, RING, PATH, age, 5, 44, 230, EARTH, 46)
    spray(image, 60, PATH + 4, t - SPLASH, 8, 30, 170, WATER)
    return image


@functools.lru_cache(maxsize=1)
def prepare():
    """Paints all sheets before the film needs them."""
    for t in (0.0, FACE + 1, LEAP, LAND + 0.1, POP + 0.5):
        shot(t)


def shot(t):
    if FACE <= t < SQUARE:
        return close_up(t)
    if SQUARE <= t < AGAIN:
        return duel(t)
    return chase(t)


def draw(t, length):
    prepare()
    return shot(t)
