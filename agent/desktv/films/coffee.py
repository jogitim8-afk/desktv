"""Early morning in an old cafe: one sip, a long beat, and the world goes to warp speed."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageFilter

from ..clawd import CLAY, Clawd, walk
from ..stage import (H, W, Layer, bubble, clamp, ease, ease_in, ease_out, glow, gradient, mix,
                     noise, put, shadow, span, spring, still)
from ._kit_a import Sprite, hull, steam

LENGTH = 16.0
SAGE, GREEN = (164, 184, 154), (40, 78, 66)
WHITE, GOLD = (255, 251, 240), (214, 170, 92)
CUP = (232, 186)                              # under the machine


# -- the cafe -----------------------------------------------------------------------

@still
def cafe():
    """The room behind the counter, in low sun from the left."""
    image = gradient([(0, (226, 216, 190)), (0.5, (248, 236, 206)), (0.8, (224, 212, 184))])
    tiles = Layer((150, 0, W, 190))
    for row in range(16):                                                     # glazed tiles, each a little different
        for col in range(14):
            tone = 0.94 + 0.06 * random.Random(row * 31 + col).random()
            x, y = 148 + col * 13 + (row % 2) * 6.5, row * 11 - 4
            tiles.rect(x, y, x + 12.4, y + 10.4, tuple(round(c * tone) for c in (214, 224, 202)), 1)
            tiles.rect(x + 1, y + 0.8, x + 11, y + 1.8, (232, 238, 218))
    tiles.onto(image)
    window(image)
    for x, y, r, colour in ((90, 76, 150, (70, 54, 26)), (180, 60, 90, (40, 30, 12))):
        glow(image, x, y, r, colour, 1)
    furniture(image)
    shelves(image)
    menu(image)
    return image


def window(image):
    """An arched window, and a street that is almost lost in the light."""
    street = gradient([(0, (206, 228, 232)), (0.35, (248, 240, 206)), (0.6, (255, 236, 186)), (1, (232, 206, 160))])
    houses = Layer(scale=1)
    rng = random.Random(4)
    for x, wide, top, colour in ((0, 36, 60, (206, 190, 170)), (34, 30, 44, (222, 196, 160)),
                                 (62, 26, 70, (186, 192, 178)),
                                 (112, 40, 52, (214, 180, 150))):
        houses.rect(x, top, x + wide, 150, colour)
        for wy in range(top + 8, 140, 13):
            for wx in range(x + 5, x + wide - 5, 10):
                houses.rect(wx, wy, wx + 5, wy + 8, mix(colour, (120, 130, 140), 0.35))
    for _ in range(60):                                                       # a plane tree
        houses.ellipse(98 + rng.gauss(0, 14), 62 + rng.gauss(0, 14), 6, 5,
                       rng.choice(((148, 172, 120), (176, 192, 128), (126, 156, 116))))
    houses.line([(98, 70), (97, 150)], (138, 120, 100), 5)
    houses.onto(street, blur=1.7)
    glow(street, 40, 30, 120, (110, 84, 40), 1)
    glow(street, 40, 30, 44, (120, 110, 80), 1)
    hole = Layer((8, -4, 148, 156), 3)
    arch(hole, 12, 144, 6, 150, (255, 255, 255))
    glass = hole.flat()
    image.paste(street.crop((8, -4, 148, 152)), (8, -4), glass.getchannel("A").crop((0, 0, 140, 156)))
    frame = Layer((0, -4, 156, 166), 3)
    arch(frame, 6, 150, 0, 153, GREEN)
    cut = Layer((0, -4, 156, 166), 3)
    for x0, x1 in ((13, 56), (59, 98), (101, 143)):                           # what is left are the bars
        for y0, y1 in ((-10, 46), (49, 98), (101, 148)):
            cut.rect(x0, y0, x1, y1, (255, 255, 255))
    inside = Layer((0, -4, 156, 166), 3)
    arch(inside, 13, 143, 7, 148, (255, 255, 255))
    holes = ImageChops.multiply(cut.image.getchannel("A"), inside.image.getchannel("A"))
    frame.image.putalpha(ImageChops.subtract(frame.image.getchannel("A"), holes))
    Sprite(frame).edge(-1, -1, (120, 160, 130), 0.7, 0.4).cast(image, 2, 3, 2, 0.3, (90, 70, 40)).onto(image)
    sill = Layer((0, 148, 160, 162), 3)
    sill.rect(2, 150, 154, 156, (232, 222, 194), 1)
    sill.rect(2, 155, 154, 158, (170, 160, 132), 1)
    sill.onto(image)


def arch(sheet, x0, x1, y0, y1, colour):
    middle, r = (x0 + x1) / 2, (x1 - x0) / 2
    top = [(middle + r * math.cos(a), y0 + 34 - 34 * math.sin(a)) for a in (math.pi * i / 24 for i in range(25))]
    sheet.poly([(x1, y1), *top, (x0, y1)], colour)


def furniture(image):
    """Tables and chairs in the back, soft."""
    sheet = Layer((0, 104, 210, 192))
    wood, dark = (150, 104, 74), (104, 74, 58)
    for x in (34, 112, 178):
        sheet.line([(x - 26, 128), (x - 24, 190)], dark, 2)
        sheet.ring(x - 32, 142, 9, 14, dark, 2, 180, 360)
        sheet.line([(x - 41, 142), (x - 41, 190)], dark, 2)
        sheet.rect(x - 42, 158, x - 22, 161, wood)
        sheet.ellipse(x, 150, 24, 4, (222, 206, 176))
        sheet.ellipse(x, 151.5, 24, 4, (176, 150, 118))
        sheet.ellipse(x, 150, 23, 3.4, (238, 226, 198))
        sheet.line([(x, 154), (x, 192)], (60, 80, 70), 3)
        sheet.rect(x - 3, 140, x + 2, 149, (196, 214, 190), 1)
        sheet.line([(x - 1, 140), (x, 130)], (110, 140, 100), 1)
        sheet.ellipse(x, 129, 3, 2.6, (240, 206, 130))
    sheet.onto(image, blur=0.9)


def shelves(image):
    sheet = Layer((204, 6, W + 6, 80), 3)
    rng = random.Random(8)
    for y in (32, 66):
        sheet.rect(206, y, W + 6, y + 3.4, (176, 124, 84))
        sheet.rect(206, y + 3, W + 6, y + 5, (120, 82, 62))
    x = 211.0
    while x < W:                                                              # jars and tins above
        wide, tall = rng.uniform(9, 13), rng.uniform(13, 20)
        colour = rng.choice(((94, 126, 104), (228, 214, 180), (146, 104, 72), (176, 194, 168), (62, 96, 84)))
        sheet.rect(x, 32 - tall, x + wide, 32, colour, 1.6)
        sheet.rect(x + 1, 32 - tall - 2.4, x + wide - 1, 32 - tall + 0.8, GOLD, 0.8)
        sheet.rect(x + 1.6, 32 - tall * 0.66, x + wide - 1.6, 32 - tall * 0.3, (246, 238, 214), 0.6)
        sheet.rect(x + 1, 32 - tall + 2, x + 2.2, 31, mix(colour, (255, 255, 255), 0.5))
        x += wide + rng.uniform(1.5, 4)
    for i in range(8):                                                        # plates and cups below
        cup(sheet, 216 + i * 14, 66, 5, 1 if i % 3 else 2)
    Sprite(sheet).cast(image, 4, 5, 2.5, 0.35, (90, 70, 40)).onto(image)


def cup(sheet, x, ground, r, pile=1, tilt=0.0, band=SAGE, glaze=WHITE):
    """A small cup of old porcelain, or a few in a pile. r: half its width."""
    dim = mix(glaze, (90, 80, 70), 0.24)
    c, s = math.cos(tilt), math.sin(tilt)
    for k in range(pile):
        base = ground - k * r * 0.95

        def p(a, b):
            return x + (a * c - b * s) * r, base + (a * s + b * c) * r
        sheet.line([p(0.9, -1.15), p(1.45, -1.05), p(1.4, -0.6), p(0.8, -0.45)], dim, r * 0.2)
        side = [(1 - 0.5 * v ** 2.6, -1.5 + 1.5 * v) for v in (i / 8 for i in range(9))]    # a round belly
        sheet.poly([p(-a, b) for a, b in side] + [p(a, b) for a, b in side[::-1]], glaze)
        sheet.poly([p(a * 0.3, b) for a, b in side] + [p(a, b) for a, b in side[::-1]], dim)
        sheet.poly([p(-0.98, -1.2), p(0.98, -1.2), p(0.95, -0.95), p(-0.95, -0.95)], band)
        sheet.poly([p(-0.78, -0.86), p(-0.6, -0.86), p(-0.5, -0.4), p(-0.62, -0.5)],
                   mix(glaze, (255, 255, 255), 0.45))


def menu(image):
    sheet = Layer((156, 52, 204, 116), 3)
    sheet.rect(159, 56, 201, 110, (150, 104, 72), 1.5)
    sheet.rect(161.5, 58.5, 198.5, 107.5, (52, 70, 62))
    chalk = (226, 230, 214)
    sheet.line([(170, 66), (174, 78), (186, 78), (190, 66), (170, 66)], chalk, 1)
    sheet.ring(190, 71, 4, 4, chalk, 1, -90, 120)
    for i in range(3):
        sheet.line([(175 + i * 5, 63), (174 + i * 5, 61), (176 + i * 5, 59.5)], chalk, 0.7)
    for i in range(4):
        sheet.line([(166, 85 + i * 5.4), (180 + (i * 5) % 7, 85 + i * 5.4)], mix(chalk, (52, 70, 62), 0.3), 0.9)
        sheet.line([(189, 85 + i * 5.4), (194, 85 + i * 5.4)], (236, 196, 130), 0.9)
    Sprite(sheet).cast(image, 3, 4, 2, 0.35, (90, 70, 40)).onto(image)


# -- the counter and the machine ---------------------------------------------------------

@still
def counter():
    """Marble with a worn brass edge on dark green panels."""
    image = Image.new("RGB", (W, H))
    image.paste(gradient([(0, (206, 196, 176)), (0.25, (242, 234, 216)), (1, (250, 244, 228))], W, 28), (0, 180))
    veins = Layer((0, 180, W, 208))
    rng = random.Random(6)
    for _ in range(16):
        x, y = rng.uniform(-20, W), rng.uniform(182, 206)
        points = [(x, y)]
        for _ in range(7):
            points.append((points[-1][0] + rng.uniform(6, 16), points[-1][1] + rng.uniform(-2, 2.6)))
        veins.line(points, (150, 152, 146, 120), rng.choice((0.5, 0.7, 1.2)))
    veins.onto(image, blur=0.4)
    for x, colour in ((60, (40, 32, 14)), (150, (36, 28, 10))):                # sun on the stone
        glow(image, x, 194, 70, colour, 1, 16)
    front = Layer((0, 204, W, H), 2)
    front.rect(0, 206, W, H, GREEN)
    for x in range(-6, W, 14):
        front.rect(x, 212, x + 1, H, (24, 52, 46))
        front.rect(x + 1, 212, x + 2, H, (74, 116, 96))
    front.rect(0, 205, W, 210.5, (196, 150, 84))
    front.rect(0, 205.4, W, 207, (250, 224, 160))
    front.rect(0, 210, W, 214, (24, 48, 42))
    Sprite(front).shade((255, 255, 255), (190, 190, 200), (150, 150, 170)).onto(image)
    return image


def metal(layer, *tones):
    """Copper or steel: dark and light bands, as a rounded shape mirrors the room."""
    return Sprite(layer).shade(*tones)


SHINE = ((110, 60, 46), (255, 222, 184), (214, 124, 80), (168, 86, 56), (128, 60, 44), (220, 142, 98), (104, 52, 42))
STEEL = ((120, 128, 128), (255, 255, 250), (190, 200, 196), (120, 130, 132), (220, 226, 220), (110, 116, 120))
LOUD = (255, 255, 255)


@functools.lru_cache(maxsize=1)
def machine():
    """The old copper espresso machine; the needles, drops and steam are added live."""
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def add(sprite):
        full.alpha_composite(sprite.image.crop((0, 0, min(sprite.image.width, W - sprite.x), sprite.image.height)),
                             (sprite.x, sprite.y))
    legs = Layer((200, 150, W, 192), 3)
    for x in (212, 300):
        legs.rect(x, 170, x + 9, 187, LOUD, 2)
    add(metal(legs, (90, 90, 96), (200, 206, 204), (90, 92, 98)))
    back = Layer((206, 140, W, 182), 3)
    back.rect(214, 146, 314, 176, (92, 72, 64))
    back.shade((130, 120, 120), (255, 255, 255), 146, 176)
    add(Sprite(back))
    dome = Layer((236, 62, 292, 114), 4)                                      # the boiler's dome with its knob
    dome.ellipse(264, 106, 25, 30, LOUD)
    add(metal(dome, (255, 226, 190), (240, 170, 124), (196, 104, 66), (150, 78, 54))
        .edge(4, 0, (255, 236, 210), 0.8, 2)
        .edge(-5, 0, (104, 50, 44), 0.6, 3))
    knob = Layer((254, 58, 274, 82), 4)
    knob.ellipse(264, 69, 4.6, 4.6, LOUD)
    knob.rect(261, 72, 267, 80, LOUD)
    add(metal(knob, (255, 244, 200), (214, 168, 90), (130, 92, 48)))
    body = Layer((200, 96, W, 152), 4)
    body.rect(206, 100, 314, 147, LOUD, 12)
    add(metal(body, *SHINE).edge(2, 0, (255, 226, 190), 0.9, 1).edge(-3, 0, (90, 44, 40), 0.7, 2))
    trim = Layer((200, 92, W, 186), 4)
    trim.rect(208, 95, 312, 100, LOUD, 2)
    trim.rect(204, 143, 316, 149, LOUD, 3)
    add(metal(trim, *STEEL[:3], *STEEL[1:]))
    tray = Layer((200, 172, W, 192), 4)
    tray.rect(206, 176, 316, 187, LOUD, 2)
    add(metal(tray, *STEEL))
    grille = Layer((200, 172, W, 192), 3)
    for x in range(210, 314, 5):
        grille.rect(x, 177.5, x + 2.6, 180, (60, 62, 68))
    plate = Layer((240, 118, 290, 138), 4)                                    # the maker's plate
    plate.rect(246, 121, 282, 134, (60, 40, 36), 3)
    plate.rect(247, 122, 281, 133, GOLD, 2.4)
    plate.text(264, 122.5, "CLAWDIA", 7, (84, 50, 40))
    groups = Layer((210, 140, 314, 172), 4)
    for x in (CUP[0], 292):
        groups.rect(x - 9, 146, x + 9, 154, (206, 212, 208), 2)
        groups.rect(x - 9, 146, x - 5, 154, WHITE, 1)
        groups.rect(x - 7, 154, x + 7, 160, (120, 126, 128), 1.4)
        groups.rect(x - 6.6, 154.6, x - 4, 159.6, (226, 232, 228), 1)
        groups.rect(x - 1.8, 160, x + 1.8, 164, (150, 156, 156))
        groups.rect(x + 7, 154.6, x + 20, 159.4, (74, 46, 38), 2.2)
        groups.rect(x + 8, 155.2, x + 19, 156.4, (170, 112, 80), 0.6)
    for layer in (grille, plate, groups):
        add(Sprite(layer))
    for x in (224, 304):
        add(dial(x, 121))
    for i, x in enumerate((216, 230, 298, 311)):                              # cups keep warm on top
        warm = Layer((x - 12, 74, x + 14, 98), 4)
        cup(warm, x, 95, 5.4, 2 if i in (1, 2) else 1, band=GREEN if i % 2 else SAGE)
        add(Sprite(warm))
    out = Layer(scale=1)
    out.image = full
    return Sprite(out)


def dial(x, y):
    sheet = Layer((x - 13, y - 13, x + 13, y + 13), 4)
    sheet.ellipse(x, y, 11, 11, (110, 76, 44))
    sheet.ellipse(x - 0.4, y - 0.5, 10.2, 10.2, (240, 206, 130))
    sheet.ellipse(x, y, 8.6, 8.6, (96, 74, 54))
    sheet.ellipse(x + 0.2, y + 0.3, 8.2, 8.2, (252, 246, 226))
    for i in range(9):
        a = math.radians(150 + i * 30)
        sheet.line([(x + math.cos(a) * 6, y + math.sin(a) * 6), (x + math.cos(a) * 7.4, y + math.sin(a) * 7.4)],
                   (200, 60, 50) if i > 6 else (70, 66, 60), 0.8)
    return Sprite(sheet)


def needles(image, t, power):
    for x, wander in ((224, 0.0), (304, 1.7)):
        a = math.radians(205 + 120 * power + 9 * clamp(power * 2 - 0.3) * noise(t * 6, wander))
        sheet = Layer((x - 9, 112, x + 9, 130), 4)
        sheet.line([(x - math.cos(a) * 2, 121 - math.sin(a) * 2), (x + math.cos(a) * 6.6, 121 + math.sin(a) * 6.6)],
                   (176, 44, 38), 0.9)
        sheet.ellipse(x, 121, 1.4, 1.4, (60, 50, 46))
        sheet.onto(image)


# -- in front ----------------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def pastry_dome():
    """Croissants under glass, right in front of the camera and soft."""
    sheet = Layer((-60, 120, 110, H + 20), 2)
    sheet.ellipse(14, 238, 74, 12, (226, 214, 190))
    sheet.ellipse(14, 235, 74, 11, (252, 246, 230))
    for x, y, r in ((-12, 222, 26), (40, 224, 25), (14, 204, 24)):
        for i in range(7):
            v = i / 6 * 2 - 1
            size = r * 0.42 * (1 - v * v * 0.6)
            sheet.ellipse(x + v * r, y + v * v * 9, size * 0.72, size,
                          mix((176, 104, 50), (236, 176, 96), 1 - abs(v)))
            sheet.ellipse(x + v * r - 1.5, y + v * v * 9 - size * 0.4, size * 0.4, size * 0.4, (250, 212, 142))
    solid = Sprite(sheet, 1.8)
    glass = Layer((-60, 120, 110, H + 20), 2)
    glass.poly([(14 + 66 * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), 230 - 82 * abs(math.sin(a)) ** 0.7)
                for a in (math.pi * i / 40 for i in range(41))], (255, 255, 250, 46))
    glass.ring(14, 226, 65, 78, (255, 255, 255, 150), 2, 182, 262)
    glass.ring(14, 226, 58, 70, (255, 255, 255, 120), 6, 196, 226)
    glass.ring(14, 226, 65, 78, (120, 140, 130, 90), 2, 280, 358)
    glass.ellipse(14, 144, 7, 6, (206, 156, 90, 255))
    glass.ellipse(12, 142, 3, 2.4, (255, 236, 180, 255))
    shine = Sprite(glass, 1.6)
    return solid, shine


@still
def sunbeams():
    """Light that comes in slanting, as something to add."""
    sheet = Layer(scale=1)
    for x, wide, alpha in ((18, 24, 84), (60, 28, 100), (104, 26, 76)):
        sheet.poly([(x, 0), (x + wide, 0), (x + wide + 190, 214), (x + 150, 214)], (255, 224, 150, alpha))
    out = Image.new("RGB", (W, H))
    sheet.onto(out, blur=6)
    fade = gradient([(0, (40, 40, 40)), (0.35, (112, 112, 112)), (0.6, (104, 104, 104)), (0.88, (64, 64, 64)),
                     (1, (8, 8, 8))])
    return ImageChops.multiply(out, fade)


def dust(image, t, count=40, wide=240):
    """Motes that only show where the sun is."""
    sheet = Layer((0, 10, wide, 200))
    for i in range(count):
        x = (i * 67.3 + t * (2 + i % 5) + 14 * noise(t * 0.3, i)) % wide
        y = 14 + (i * 41.7 - t * (1.5 + i % 3) + 12 * noise(t * 0.26, i + 50)) % 180
        beam = (x - y * 0.78) % 43
        if 14 < x - y * 0.78 < 136:
            shine = (0.35 + 0.65 * (beam > 14)) * (0.6 + 0.4 * math.sin(t * 2 + i))
            r = 0.5 + (i % 4) * 0.22
            sheet.ellipse(x, y, r, r, (255, 250, 224, int(230 * shine)))
    sheet.onto(image)


def bar_scene(t, power=0.5):
    """Everything on the counter that is always there, behind Clawd."""
    image = cafe()
    image.paste(counter().crop((0, 180, W, H)), (0, 180))
    shadow(image, 268, 189, 66, 6, 0.6)
    machine().onto(image)
    needles(image, t, power)
    return image


def in_front(image, t, count=40, wide=240):
    image = ImageChops.add(image, sunbeams())
    dust(image, t, count, wide)
    for sprite in pastry_dome():
        sprite.onto(image)
    return image


# -- Clawd ----------------------------------------------------------------------------------------

def standing(image, x, ground=197, u=6.6, dust_shadow=1.0, **pose):
    """Clawd in the sun: a warm edge on the left, and a long shadow to the right."""
    lift = pose.get("lift", 0)
    shadow(image, x + 12 + lift * 0.4, ground, 52, 6, 0.42 * dust_shadow * clamp(1 - lift / 60))
    shadow(image, x, ground, 38, 3, 0.5 * clamp(1 - lift / 40))
    clawd = Clawd(x, ground, u, **pose)
    body = Sprite(clawd.layer).shade((255, 255, 255), (222, 196, 200))
    body.edge(3, 1, (255, 190, 120), 0.4, 2).edge(1, 1, (255, 236, 190), 0.8, 0.5).onto(image)
    return clawd


def doze(t):
    """He nods off, jerks awake, nods off again, until the machine is done."""
    a, b = ease(span(t, -0.4, 1.35)), ease(span(t, 1.5, DING))
    up = spring(t - 1.35, 1.6, 7) if t > 1.35 else 0
    if t > DING:
        jolt = spring(t - DING, 2.0, 7)
        go = span(t, DING + 0.35, BITE)
        x = 124 + 44 * ease(go)
        steps = walk(t * 2.6) if 0 < go < 1 else (0, 0, 0, 0)
        return x, dict(eyes="open", blink=0.45, look=(0.8, 0.1), tilt=0.13 * (1 - jolt),
                       squash=-0.10 * math.exp(-(t - DING) * 6),
                       lift=max(0, 7 * math.sin(span(t, DING, DING + 0.25) * math.pi)), legs=steps,
                       arms=((0, 0), (0.8 * go, 0.3 * go)))
    nod = 0.15 * a * (1 - up) + 0.13 * b
    shut = a > 0.6 and t < 1.35 or b > 0.55
    return 124, dict(eyes="closed" if shut else "sleepy", tilt=nod,
                     squash=0.05 * (a * (1 - up) + b) + 0.012 * math.sin(t * 3),
                     look=(0.3, 0.2), arms=((-0.3, -1), (-0.3, -1)))


# -- first picture: waiting ---------------------------------------------------------------------------

DING, BITE = 2.5, 3.8


def waiting(t):
    image = bar_scene(t, 0.35 + 0.5 * ease(span(t, 0, DING)) - 0.3 * span(t, DING, DING + 0.3))
    pour(image, t)
    hiss = 1 - span(t, DING, DING + 1.1)
    if t > DING:
        steam(image, 318, 150, t * 2.2, 70, 11, (255, 255, 250), 1.6 * hiss, 4)
    lamp = (90, 230, 110) if t > DING else (250, 120, 60)
    glow(image, 264, 141, 6, lamp, 1 if t > DING else 0.6 + 0.4 * math.sin(t * 7))
    x, pose = doze(t)
    standing(image, x, **pose)
    return in_front(image, t)


def pour(image, t):
    """Two thin streams, then drops, and the cup that catches them."""
    x, _ = CUP
    sheet = Layer((x - 16, 160, x + 18, 190), 4)
    if t < DING - 0.3:
        for dx in (-1.6, 1.6):
            wave = 0.35 * math.sin(t * 17 + dx)
            sheet.line([(x + dx, 163), (x + dx * 0.8 + wave, 169), (x + dx * 0.7 - wave, 176)], (104, 60, 36), 1.3)
            sheet.line([(x + dx - 0.3, 163), (x + dx * 0.7 - 0.3, 175)], (196, 132, 80), 0.4)
    else:
        fall = (t * 1.7) % 1
        sheet.ellipse(x, 164 + 12 * fall * fall, 1, 1.5, (104, 60, 36))
    cup(sheet, x, 187, 8, band=WHITE, glaze=GLAZES[3])
    sheet.onto(image)
    steam(image, x, 175, t, 34, 3.4, strength=0.9)


# -- second picture: the sip -------------------------------------------------------------------------

UP, DOWN, SNAP, WARP = 4.5, 5.45, 6.45, 7.6
FACE, REST = 160, 172


@still
def near_cafe():
    view = cafe().crop((20, 26, 260, 206)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    view.paste(gradient([(0, (232, 224, 204)), (1, (250, 244, 228))], W, 50), (0, 190))
    return ImageChops.add(view, sunbeams()).filter(ImageFilter.GaussianBlur(2.5))


def zoomed(image, x, y, reach, steps=10):
    """Blurred outward from a point, as if the camera shoots forward."""
    out = image
    for i in range(1, steps):
        k = 1 + reach * i / steps
        w, h = W / k, H / k
        part = image.resize((W, H), Image.BILINEAR, (x - x / k, y - y / k, x - x / k + w, y - y / k + h))
        out = Image.blend(out, part, 1 / (i + 1))
    return out


@still
def rushing_cafe():
    return zoomed(near_cafe(), FACE, 84, 0.9)


@functools.lru_cache(maxsize=24)
def big_cup(lean, coffee):
    """The cup from close by. `lean` 0..8: tipped towards him, until we see its foot."""
    k = lean / 8
    x, y, rx = FACE, REST, 62
    rim = max(0.6, 15 * (1 - 1.5 * k))
    sheet = Layer((60, 140, 280, 270), 3)
    sheet.ring(x + rx + 9, y + 32, 22, 23, LOUD, 9, 0, 360)
    outline = [(x - rx, y)] + [(x - rx * (1 - 0.62 * v ** 2.6), y + 70 * v) for v in (i / 14 for i in range(15))]
    outline += [(2 * x - px, py) for px, py in reversed(outline)]
    sheet.poly(outline, LOUD)
    if k:
        sheet.ellipse(x, y + 70, rx * 0.4, 12 * k, LOUD)
    porcelain = Sprite(sheet).shade((255, 252, 240), (255, 246, 226), (236, 220, 192), (190, 176, 156), sideways=True)
    porcelain.shade((255, 255, 255), (255, 255, 255), (224, 214, 204))
    paint = Layer((60, 140, 280, 270), 3)
    paint.image.paste(porcelain.image.resize((porcelain.image.width * 3, porcelain.image.height * 3), Image.BICUBIC),
                      ((porcelain.x - 60) * 3, (porcelain.y - 140) * 3))

    colour = (58, 106, 88)
    for v0, v1 in ((0.16, 0.30), (0.35, 0.38)):                               # painted bands follow the round
        band = [(x + rx * 0.995 * v, y + 70 * v0 + rim * math.sqrt(max(0, 1 - v * v)))
                for v in (2 * i / 20 - 1 for i in range(21))]
        low = [(px, py + 70 * (v1 - v0)) for px, py in reversed(band)]
        paint.poly(band + low, colour)
        paint.line(band[2:9], mix(colour, (255, 255, 255), 0.4), 0.8)
    paint.ellipse(x, y, rx, rim, (255, 253, 244))
    if rim > 2:
        paint.ellipse(x, y + 0.6, rx - 3, rim - 2, (206, 190, 164))
        level = 2.2 if coffee else 5.5
        paint.ellipse(x, y + level, rx - 5 - level * 0.7, rim - 3.4 - level * 0.3, (110, 62, 38))
        paint.ellipse(x, y + level + 0.3, rx - 8 - level * 0.7, rim - 4.6 - level * 0.3, (186, 116, 66))
        milk, my = (250, 230, 194), y + level                                  # a heart in the crema
        paint.ellipse(x - 8, my - 1.6, 9.5, 3, milk)
        paint.ellipse(x + 8, my - 1.6, 9.5, 3, milk)
        paint.poly([(x - 16.6, my - 0.2), (x, my - 2), (x + 16.6, my - 0.2), (x, my + 6)], milk)
        paint.ellipse(x - 8, my - 1.4, 5, 1.4, (222, 170, 118))
    paint.line([(x - rx + 7, y + 26), (x - rx + 13, y + 50)], (255, 255, 252), 3.4)          # the window mirrored
    return Sprite(paint)


def sip(t):
    """Close by: up goes the cup, down it comes. Nothing. Then one eye, then the other."""
    raised = ease(span(t, UP, UP + 0.4)) - ease(span(t, DOWN, DOWN + 0.35))
    awake = ease_in(span(t, SNAP + 0.3, WARP))
    image = Image.blend(near_cafe(), rushing_cafe(), awake) if awake else near_cafe()
    shake = awake * 2.4
    x, y = FACE + shake * noise(t * 40, 1), 252 + shake * noise(t * 43, 2)
    pop = sum(0.07 * math.exp(-(t - m) * 7) * math.cos((t - m) * 22) for m in (SNAP, SNAP + 0.3) if t > m)
    clawd = Clawd(x, y, 21 + 2.4 * awake, eyes=gaze(t, raised), look=(0, mix(0.4 * (t < UP) + 0.1, -0.9, raised)),
                  blink=0.5 if t < SNAP else 0, squash=0.015 * math.sin(t * 2.4) - pop - 0.02 * raised,
                  tilt=0.03 * math.sin(t * 1.3) * (t < SNAP), arms=((-3, 0), (-3, 0)))
    if t > DOWN:
        foam(clawd)
    body = Sprite(clawd.layer).shade((255, 255, 255), (226, 200, 204))
    body.shade((255, 250, 240), (216, 200, 208), sideways=True)
    body.edge(9, 2, (255, 214, 160), 0.5, 5).edge(2, 2, (255, 240, 200), 0.8, 0.8).onto(image)
    dy = -48 * raised + 34 * awake
    rest = clamp(1 - (raised * 2)) * (1 - awake)
    shadow(image, x + 16, 238, 92, 12, 0.45 * rest)
    china = big_cup(round(8 * clamp((raised - 0.45) * 1.8)), t < DOWN)
    china.copy().cast(image, 6, 10, 7, 0.28 * (0.4 + raised), (120, 40, 30)).onto(image, x - FACE, dy)
    for side in (-1, 1):
        big_arm(image, clawd, side, x + side * 72, 204 + dy)
    if raised < 0.5:
        steam(image, FACE, REST + dy, t, 110, 12, strength=1.3 * (1 - raised * 2) * (1 - awake * 0.8))
    image = ImageChops.add(image, sunbeams().point([i // 3 for i in range(256)] * 3))
    dust(image, t, 16)
    return image


def gaze(t, raised):
    if t > SNAP + 0.3:
        return "wide"
    if t > SNAP:
        return "wide", "open"
    return "closed" if raised > 0.5 else "open"


def foam(clawd):
    """A dab of milk foam where his nose would be."""
    for down, size, colour in ((0.07, 1.1, (222, 190, 168)), (0, 1.0, (255, 251, 240))):
        for bx, by, r in ((5.3, 4.75, 0.36), (5.85, 4.55, 0.5), (6.45, 4.7, 0.42), (6.0, 4.95, 0.4)):
            x, y = clawd.at(bx, by + down)
            clawd.layer.ellipse(x, y, r * clawd.u * size, r * clawd.u * 0.85 * size, colour)


def big_arm(image, clawd, side, x, y):
    """His stub arm, reaching forward: a block that runs from the side of the body to the cup."""
    u = clawd.u
    sx, sy = clawd.at(6 + side * 6.7, 5.0)
    far, near = u * 0.85, u * 1.02
    sheet = Layer((min(x, sx) - u * 1.3, min(y, sy) - u * 1.3, max(x, sx) + u * 1.3, max(y, sy) + u * 1.3), 2)
    sheet.poly(hull([(sx + a * far, sy + b * far) for a in (-1, 1) for b in (-1, 1)]
                    + [(x + a * near, y + b * near) for a in (-1, 1) for b in (-1, 1)]),
               mix(CLAY, (90, 30, 40), 0.24))
    Sprite(sheet).edge(1, 2, (244, 160, 120), 0.7, 1).cast(image, 4, 6, 4, 0.3, (100, 30, 30)).onto(image)
    hand = Layer((x - u * 1.3, y - u * 1.3, x + u * 1.3, y + u * 1.3), 2)
    hand.rect(x - near, y - near, x + near, y + near, mix(CLAY, (255, 200, 150), 0.1))
    Sprite(hand).edge(2, 2, (255, 226, 180), 0.7, 1).edge(-3, -3, (160, 74, 60), 0.5, 3).onto(image)


# -- third picture: warp speed ---------------------------------------------------------------------------

LAND = 9.4
FAR = (160, 92)                                # everything rushes to this point


@still
def tunnel():
    """The cafe along the counter, smeared by the speed."""
    image = gradient([(0, (250, 238, 206)), (1, (226, 214, 188))])
    sheet = Layer()
    rng = random.Random(3)

    def wedge(a, b, colour):
        sheet.poly([FAR, *((FAR[0] + 330 * math.cos(math.radians(v)),
                            FAR[1] + 330 * math.sin(math.radians(v))) for v in (a, b))], colour)
    a = 0.0
    while a < 360:
        step = rng.uniform(2, 7)
        if a < 30 or a > 312:                                                 # right: tiles, copper, jars
            colour = rng.choice((SAGE, (212, 224, 200), (198, 212, 188), (126, 92, 72), GREEN, (236, 206, 140)))
        elif a < 150:                                                         # the marble
            colour = rng.choice(((240, 232, 212), (250, 244, 228), (222, 214, 196)))
        elif a < 232:                                                         # left: windows
            colour = rng.choice(((255, 244, 200), (255, 250, 226), GREEN, (240, 214, 150), SAGE))
        else:
            colour = rng.choice(((250, 240, 214), (236, 224, 196), (226, 236, 214)))
        wedge(a, a + step + 0.5, colour)
        a += step
    wedge(27, 33, (196, 150, 84))
    wedge(147, 152, (196, 150, 84))
    sheet.onto(image, blur=1)
    for k in range(9):                                                        # posts and lamps, short smears
        r = 30 * 1.36 ** k
        ring = Layer(scale=1)
        ring.ring(*FAR, r, r * 0.8, (70, 96, 80, 60), 1 + r * 0.05, 152, 388)
        ring.onto(image)
    image = zoomed(zoomed(image, *FAR, 0.7, 9), *FAR, 0.25, 6)
    soft = Layer(scale=1)                                                     # calmer where he runs
    soft.poly([FAR, (W + 80, 208), (W + 80, H), (-80, H), (-80, 208)], (246, 238, 220, 120))
    soft.onto(image, blur=5)
    glow(image, *FAR, 130, (110, 90, 50), 1)
    glow(image, *FAR, 46, (160, 150, 120), 1)
    return image


def warp(t):
    image = tunnel()
    streaks(image, t)
    flying(image, t, range(0, 5))
    age = t - WARP
    x, bounce = 160 + 16 * math.sin(age * 5.2), abs(math.sin(age * 15))
    pose = dict(eyes="wide", legs=walk(age * 4.6, 1.5), lift=bounce * 9, tilt=0.09 * math.sin(age * 5.2 + 1.2),
                squash=0.07 * (0.5 - bounce), arms=((0.6, 1.5 + 2.4 * math.sin(age * 15)),
                                                    (0.6, 1.5 - 2.4 * math.sin(age * 15))),
                look=(0.25 * noise(age * 9, 2), 0.2 * noise(age * 11, 4)))
    size = mix(4, 10.5, spring(age * 1.1, 1.2, 5))
    clawd = Clawd(x, 214, size, **pose)
    foam(clawd)
    body = Sprite(clawd.layer).shade((255, 255, 255), (220, 194, 200))
    for i in range(5, 0, -1):    # where he was a moment ago, smaller and fainter
        echo(image, body, 1 - 0.13 * i, 0.34 - 0.055 * i, 160 + 16 * math.sin((age - i * 0.05) * 5.2) - x)
    shadow(image, x, 214, size * 9, 9, 0.5)
    body.edge(5, 1, (255, 220, 160), 0.6, 2.5).edge(-3, 1, (255, 230, 190), 0.6, 1).onto(image)
    flying(image, t, range(5, 9))
    return image


def echo(image, body, k, alpha, sideways):
    w, h = max(2, round(body.image.width * k)), max(2, round(body.image.height * k))
    small = body.image.resize((w, h), Image.BILINEAR)
    small.putalpha(small.getchannel("A").point([round(v * alpha) for v in range(256)]))
    put(image, small, FAR[0] + (body.x + sideways - FAR[0]) * k, FAR[1] + (body.y - FAR[1]) * k)


def streaks(image, t):
    sheet = Layer(scale=1)
    rng = random.Random(7)
    for _ in range(46):
        a, speed, start = rng.uniform(0, math.tau), rng.uniform(1.6, 2.8), rng.random()
        u = (t * speed + start) % 1
        near, far = 30 + 300 * (1 - u) ** 2, 26 + 210 * (1 - u) ** 2.4
        colour = rng.choice(((255, 255, 244), (255, 236, 180), (255, 255, 255)))
        wide = 0.6 + 3.2 * (1 - u) ** 2
        c, s = math.cos(a), math.sin(a) * 0.85
        sheet.poly([(FAR[0] + c * far, FAR[1] + s * far),
                    (FAR[0] + c * near - s * wide, FAR[1] + s * near + c * wide),
                    (FAR[0] + c * near + s * wide, FAR[1] + s * near - c * wide)],
                   colour + (int(170 * math.sin(math.pi * min(1, u * 1.2 + 0.05))),))
    sheet.onto(image, blur=0.7)


def flying(image, t, which):
    """Cups, beans and sugar that he has already overtaken."""
    for i in which:
        rng = random.Random(i + 40)
        a, speed = -3.5 + (i * 4 % 9) * 0.46, rng.uniform(0.9, 1.3)
        u = ((t - WARP) * speed + i * 0.23) % 1
        away = 1 / (0.10 + u * 0.8)
        x, y, r = FAR[0] + math.cos(a) * 34 * away, FAR[1] + math.sin(a) * 26 * away, 6 * away
        if not (-60 < x < W + 60 and -60 < y < H + 60):
            continue
        r = min(r, 30)
        sheet = Layer((x - r * 3, y - r * 3, x + r * 3, y + r * 3), 2)
        spin = t * rng.uniform(4, 9) * rng.choice((-1, 1))
        if i % 3 == 0:
            cup(sheet, x, y + r * 0.6, r, tilt=spin, band=GREEN)
        elif i % 3 == 1:
            bean(sheet, x, y, r * 0.6, spin)
        else:
            c, s = math.cos(spin) * r * 0.6, math.sin(spin) * r * 0.6
            sheet.poly([(x + c, y + s), (x - s, y + c), (x - c, y - s), (x + s, y - c)], (255, 254, 248))
            sheet.poly([(x + c, y + s), (x - s, y + c), (x, y)], (216, 210, 206))
        sheet.onto(image, blur=max(0, r - 14) * 0.16)


def bean(sheet, x, y, r, angle):
    c, s = math.cos(angle), math.sin(angle)
    ring = [(x + math.cos(a) * r * 1.3 * c - math.sin(a) * r * s, y + math.cos(a) * r * 1.3 * s + math.sin(a) * r * c)
            for a in (i / 20 * math.tau for i in range(20))]
    sheet.poly(ring, (104, 64, 44))
    sheet.ellipse(x - r * 0.3, y - r * 0.4, r * 0.4, r * 0.25, (176, 122, 86))
    sheet.line([(x - r * 1.1 * c, y - r * 1.1 * s), (x - r * 0.2 * s, y + r * 0.2 * c),
                (x + r * 1.1 * c, y + r * 1.1 * s)], (62, 36, 28), r * 0.2)


# -- last picture: what he has done, and what it costs --------------------------------------------------------

STOP, TIRED, DROP, NEAR = 11.6, 12.75, 13.35, 13.75
STACK, CUPS, SPOT = 189, 8, 112
GLAZES = ((150, 178, 148), (122, 82, 64), (226, 178, 96), (56, 108, 90))
PASSES = ((9.4, 1, 197), (9.62, -1, 197), (9.82, 1, 110), (10.0, -1, 197), (10.2, 1, 70), (10.4, -1, 150),
          (10.58, 1, 197),
          (10.76, -1, 100), (10.94, 1, 197), (11.12, -1, 197), (11.3, 1, 140))


@functools.lru_cache(maxsize=2)
def smear(way):
    """Clawd too fast to see: his picture pulled out sideways, fading at the back."""
    body = Sprite(Clawd(160, 120, 6.6, eyes="wide").layer)
    w, h = body.image.size
    long = body.image.convert("RGBa").resize((6, h), Image.BOX).resize((w * 3, h), Image.BICUBIC).convert("RGBA")
    ramp = gradient([(0, (0, 0, 0)), (0.6, (230, 230, 230)), (1, (255, 255, 255))], h,
                    w * 3).transpose(Image.TRANSPOSE).convert("L")
    if way < 0:
        ramp = ramp.transpose(Image.FLIP_LEFT_RIGHT)
    long.putalpha(ImageChops.multiply(long.getchannel("A"), ramp))
    return long


def blurs(image, t):
    for start, way, ground in PASSES:
        u = (t - start) / 0.2
        if 0 <= u < 1.3:
            sprite = smear(way)
            x = mix(-260, W + 40, u) if way > 0 else mix(W + 20, -sprite.width, u)
            put(image, sprite, x, ground - sprite.height + 1)


def tidied(t):
    """How many cups are on the pile already."""
    return sum(t > start + 0.1 for start, *_ in PASSES[:CUPS])


def pile(image, t):
    count = tidied(t)
    last = max((start + 0.1 for start, *_ in PASSES[:CUPS] if t > start + 0.1), default=0)
    shake = 0.05 * math.exp(-(t - last) * 2.2) * math.sin((t - last) * 13) + 0.012 * math.sin(t * 2.6)
    if t > DROP:
        shake += -0.075 * math.exp(-(t - DROP) * 1.8) * math.sin((t - DROP) * 10)
    sheet = Layer((STACK - 50, 84, STACK + 46, 200), 3)
    shadow(image, STACK + 10, 196, 26, 4, 0.5 * (count > 0))
    for k in range(count):
        x, y = STACK + shake * k * k * 1.7 + (k * 37 % 5 - 2) * 0.8, 196 - k * 11
        cup(sheet, x, y, 10, tilt=shake * k * 0.3, band=WHITE, glaze=GLAZES[k % 4])
    sheet.onto(image)


def bunting(image, t):
    """Flags that he hangs up in passing."""
    u = span(t, 10.2, 10.42)
    if not u:
        return
    idle = 1 - span(t, 11.0, 12.2)                                            # hangs still in the end
    swing = 6 * math.exp(-(t - 10.3) * 1.2) * math.sin((t - 10.3) * 9) * idle
    sheet = Layer((0, 0, W, 70), 2)
    points = [(x, 8 + 34 * math.sin(math.pi * x / W) + swing * math.sin(math.pi * x / W))
              for x in range(0, W + 1, 16)]
    seen = [p for p in points if p[0] <= u * W]
    if len(seen) > 1:
        sheet.line(seen, (120, 96, 74), 1)
    for i, (x, y) in enumerate(seen[1:]):
        colour = (GREEN, (240, 206, 120), SAGE, (232, 226, 206))[i % 4]
        lean = swing * 0.3 + math.sin(t * 5 + i) * idle
        sheet.poly([(x - 6.4, y), (x + 6.4, y), (x + lean, y + 14)], colour)
        sheet.poly([(x + 1, y), (x + 6.4, y), (x + lean, y + 14)], mix(colour, (40, 40, 40), 0.18))
    Sprite(sheet).cast(image, 3, 5, 2.5, 0.25, (90, 70, 40)).onto(image)


def aftermath(t):
    image = bar_scene(t, 0.9 if t < STOP else mix(0.9, 0.12, ease(span(t, STOP, STOP + 0.3))))
    bunting(image, t)
    pile(image, t)
    blurs(image, t)
    if t > STOP:
        proud_then_tired(image, t)
    image = in_front(image, t, 20, 170)
    if STOP + 0.25 < t < TIRED + 0.1:
        bubble(image, 100, 78, "I can hear colours", 14, (114, 122), min(t - STOP - 0.25, (TIRED + 0.1 - t) * 0.8))
    return image


def proud_then_tired(image, t):
    age, x = t - STOP, SPOT
    if age < 0.35:                                                            # skids to a halt
        x = mix(10, SPOT, spring(age, 1.0, 9))
    puffs(image, x + 34, age)
    puffs(image, x - 30, t - DROP)
    if t < TIRED:
        up = ease_out(span(age, 0.12, 0.35))
        pose = dict(eyes="happy" if age > 0.15 else "wide", arms=((0.4, 4.4 * up), (0.4, 4.4 * up)),
                    squash=0.10 * math.exp(-age * 5) * math.cos(age * 20),
                    lift=max(0, 9 * math.sin((age - 0.12) * 12)) * (0.12 < age < 0.4) + 0.8 * abs(math.sin(age * 30)),
                    tilt=-0.16 * math.exp(-age * 7))
    elif t < DROP:
        sag = span(t, TIRED, DROP)
        pose = dict(eyes="open", blink=mix(0, 0.9, sag), arms=((0.2, 4.4 - 6 * ease(sag)),
                                                               (0.2, 4.4 - 6 * ease(sag * 1.2))),
                    tilt=0.05 * math.sin(sag * 9) * sag, squash=0.06 * sag, look=(0, 0.5 * sag))
    else:
        fall = t - DROP
        pose = dict(eyes="closed", crouch=ease_in(span(fall, 0, 0.12)), arms=((0.5, -2), (0.5, -2)), look=(0, 0.6),
                    squash=0.05 + 0.13 * math.exp(-fall * 6) * math.cos(fall * 17))
    standing(image, x, **pose)


def puffs(image, x, age):
    if not 0 < age < 0.7:
        return
    sheet = Layer((x - 50, 160, x + 50, 204), 1)
    for i in range(9):
        side = 1 if i % 2 else -1
        far = ease_out(age / 0.7) * (12 + i * 4)
        r = 3 + 6 * ease_out(age / 0.7)
        sheet.ellipse(x + side * far * 0.8, 196 - i % 3 * 4 * age / 0.7, r, r * 0.8,
                      (255, 250, 236, int(150 * (1 - age / 0.7))))
    sheet.onto(image, blur=2)


# -- and from close by: the hat ---------------------------------------------------------------------

HAT, PEEP = 14.45, 14.85


@still
def soft_cafe():
    """The counter and the window behind him, near and out of focus, with the flags and the pile."""
    view = cafe()
    view.paste(counter().crop((0, 180, W, H)), (0, 180))
    bunting(view, NEAR)
    pile(view, NEAR + 1)
    view = view.crop((44, 86, 212, 212)).resize((W, H), Image.BICUBIC)
    near = view.crop((0, 200, W, H)).filter(ImageFilter.GaussianBlur(0.8))
    view = view.filter(ImageFilter.GaussianBlur(2.6))
    view.paste(near, (0, 200))
    return ImageChops.add(view, sunbeams().point([i // 2 for i in range(256)] * 3))


def asleep(t):
    image = soft_cafe()
    age = t - HAT
    hit = 0.10 * math.exp(-age * 6) * math.cos(age * 19) if age > 0 else 0
    peep = PEEP < t < PEEP + 0.75
    breath = 0.016 * math.sin((t - NEAR) * 2.6)
    shadow(image, 154, 210, 104, 10, 0.5)
    clawd = Clawd(142, 210, 13.5, crouch=1, eyes=("closed", "open" if peep else "closed"),
                  look=(0.15 * peep, -0.6 if peep else 0.5), blink=clamp(1 - (t - PEEP) * 9) if peep else 0,
                  squash=0.05 + hit + breath, arms=((-3, 0), (-3, 0)))
    body = Sprite(clawd.layer).shade((255, 255, 255), (226, 200, 204))
    body.edge(6, 2, (255, 196, 130), 0.45, 4).edge(1, 1, (255, 240, 200), 0.85, 0.6).onto(image)
    for side in (-1, 1):                                                       # flat out, over the edge of the bar
        big_arm(image, clawd, side, 142 + side * 92, 220)
    drip(image, clawd, t)
    falling_cup(image, clawd, t)
    snores(image, clawd, t - PEEP - 0.8)
    dust(image, t, 24)
    return image


def drip(image, clawd, t):
    """The last of the coffee runs down his face."""
    u = ease(span(t, HAT + 0.15, HAT + 1.3))
    if not u:
        return
    x, y0 = clawd.at(7.3, 0)
    y = mix(y0, clawd.at(7.3, 5.2)[1], u)
    sheet = Layer((x - 5, y0 - 2, x + 5, y + 6), 4)
    sheet.line([(x, y0), (x + 0.5, y0 + (y - y0) * 0.5), (x, y)], (112, 62, 40), 2.4)
    sheet.ellipse(x, y, 2.8, 3.5, (112, 62, 40))
    sheet.ellipse(x - 0.7, y - 0.8, 0.7, 0.8, (226, 170, 120))
    sheet.onto(image)


def falling_cup(image, clawd, t):
    """One more cup comes tumbling down, and makes a fine hat."""
    u, r = span(t, NEAR + 0.12, HAT), 21
    if not u:
        return
    age = t - HAT
    hop = 9 * math.exp(-age * 5) * abs(math.sin(age * 14)) if age > 0 else 0
    rock = 0.22 * math.exp(-age * 5) * math.sin(age * 17) if age > 0 else 0
    end = clawd.at(8.6, 0.12)
    x, y = mix(262, end[0], u ** 0.85), mix(-34, end[1], u * u) - hop
    turn = -math.pi + 5.2 * (1 - u) + rock + 0.10 * u
    # It turns about its middle; upside down, the rim is what rests on his head.
    middle = y - r * 0.75
    sheet = Layer((x - r * 2.2, middle - r * 2.2, x + r * 2.2, middle + r * 2.2), 3)
    cup(sheet, x - math.sin(turn) * r * 0.75, middle + math.cos(turn) * r * 0.75, r, tilt=turn, band=WHITE,
        glaze=GLAZES[3])
    china = Sprite(sheet).edge(3, 2, (190, 226, 196), 0.5, 1.6).edge(-4, 0, (24, 54, 48), 0.5, 3)
    china.cast(image, 3, 4, 3, 0.3 * u, (90, 40, 30)).onto(image)


def snores(image, clawd, age):
    for i in range(2):
        u = age * 0.8 - i * 0.45
        if 0 < u < 1:
            x, y = clawd.at(1.8, -0.6)
            sheet = Layer((x - 60, y - 84, x + 40, y + 24))
            sheet.text(x - u * 26 + 5 * math.sin(u * 7), y - 16 - u * 44, "Z" if i else "z", 17 + u * 13,
                       (52, 92, 78, int(255 * clamp(min(u * 5, (1 - u) * 3)))))
            sheet.onto(image)


def draw(t, length):
    if t < BITE:
        return waiting(t)
    if t < WARP:
        return sip(t)
    if t < LAND:
        return warp(t)
    return aftermath(t) if t < NEAR else asleep(t)
