"""Rubber duck debugging in a bubble bath: he explains the bug, and hears himself say it."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ..clawd import Clawd
from ..stage import (H, W, Layer, Light, bubble, clamp, ease, ease_out, glow, gradient, mix, noise,
                     put, shadow, span, spring, still)
from ._kit_d import ball, clouds, drifting, lay, levels, paint, shine, solid, tin, warp

LENGTH = 14.0
NEAR, STUCK, STARE, BACK = 2.8, 6.0, 6.7, 8.3                 # cuts, and the moment he stops talking
EUREKA, HAT, SQUEAK = 9.0, 10.55, 11.9

MINT, SLATE = (150, 204, 194), (70, 92, 108)
FOAM, FOAM_DARK = (238, 240, 243), (176, 194, 212)
WINDOW = (246, 58, 43)                                         # middle and radius, near shot


# -- the room -------------------------------------------------------------------------------

def tiles(sheet, x0, y0, x1, y1, size, seed, colour=MINT, grout=(216, 232, 226)):
    """Glazed tiles: every one a little different, with a bright upper edge."""
    rng = random.Random(seed)
    sheet.rect(x0, y0, x1, y1, grout)
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            tone = rng.gauss(0, 0.06)
            c = mix(colour, (255, 255, 255) if tone > 0 else (40, 80, 90), min(0.3, abs(tone)))
            a, b, e, f = x + 0.5, y + 0.5, x + size - 0.5, y + size - 0.5
            sheet.rect(a, b, e, f, mix(c, (30, 70, 80), 0.22), 1)
            sheet.rect(a, b, e - 0.6, f - 0.8, mix(c, (255, 255, 255), 0.42), 1)
            sheet.rect(a + 0.8, b + 0.9, e - 0.6, f - 0.8, c, 1)
            if rng.random() < 0.3:
                sheet.line([(a + size * 0.18, b + size * 0.42), (a + size * 0.42, b + size * 0.18)],
                           mix(c, (255, 255, 255), 0.35), size * 0.05)
            x += size
        y += size


@functools.lru_cache(maxsize=4)
def view(size):
    """What the round window looks out on: a warm evening over the roofs."""
    image = gradient([(0, (92, 124, 176)), (0.35, (186, 158, 176)), (0.6, (255, 190, 128)), (0.78, (255, 224, 164)),
                      (1, (255, 200, 140))], size, size)
    bank = levels(clouds(size, size, 51, size // 2, 4), 118, 190, 170)
    image.paste((255, 226, 200), (0, 0), bank)
    glow(image, size * 0.34, size * 0.72, size * 0.5, (120, 80, 30), 1)
    glow(image, size * 0.34, size * 0.72, size * 0.09, (255, 240, 200), 1)
    sheet = Layer((0, 0, size, size), 2)
    rng = random.Random(4)
    for depth, colour in ((0.80, (176, 128, 136)), (0.87, (112, 92, 120))):
        x = -5
        while x < size:
            w, h = rng.uniform(0.10, 0.2) * size, rng.uniform(0.02, 0.10) * size
            top = depth * size - h
            sheet.poly([(x, size), (x, top), (x + w / 2, top - w * 0.3), (x + w, top), (x + w, size)], colour)
            if rng.random() < 0.6:
                sheet.rect(x + w * 0.2, top - w * 0.36, x + w * 0.34, top, colour)
            if depth > 0.85:
                sheet.rect(x + w * 0.4, top + h * 0.3 + 2, x + w * 0.56, top + h * 0.3 + 2 + w * 0.2, (255, 214, 130))
            x += w
    sheet.onto(image)
    return image


def window(sheet, x, y, r):
    """A round window with a thick white frame."""
    sheet.ellipse(x + r * 0.03, y + r * 0.07, r * 1.24, r * 1.24, (96, 140, 142))
    sheet.ellipse(x, y, r * 1.22, r * 1.22, (222, 226, 226))
    sheet.ellipse(x - r * 0.02, y - r * 0.03, r * 1.16, r * 1.16, (252, 252, 248))
    sheet.ellipse(x, y, r * 1.03, r * 1.03, (150, 142, 146))
    pane = view(round(2 * r * sheet.s)).convert("RGBA")
    hole = Image.new("L", pane.size, 0)
    ImageDraw.Draw(hole).ellipse((0, 0, pane.width - 1, pane.height - 1), fill=255)
    pane.putalpha(hole)
    lay(sheet, pane, x - r, y - r)
    for a, b in (((x, y - r), (x, y + r)), ((x - r, y), (x + r, y))):
        sheet.line([a, b], (150, 136, 138), r * 0.11)
        sheet.line([(a[0] - r * 0.02, a[1] - r * 0.02), (b[0] - r * 0.02, b[1] - r * 0.02)], (250, 246, 238), r * 0.07)
    sheet.ring(x, y, r * 1.2, r * 1.2, (255, 255, 255), r * 0.03, 180, 300)


def bottle(sheet, x, y, wide, high, colour, cap, kind=0):
    """Something for the bath, standing on y."""
    dark = mix(colour, (20, 40, 60), 0.5)
    neck = 0.42 if kind else 0.3
    tin(sheet, x, wide * neck, y - high * 1.02, y - high * 0.78, wide * 0.06, cap, mix(cap, (20, 30, 50), 0.5))
    tin(sheet, x, wide, y - high * 0.8, y, wide * 0.14, colour, dark)
    sheet.ellipse(x, y - high * 0.8, wide, wide * 0.2, mix(colour, (255, 255, 255), 0.35))
    if kind == 1:                                                   # a pump
        sheet.line([(x, y - high), (x, y - high * 1.2), (x - wide * 1.1, y - high * 1.2)], cap, wide * 0.26)
    sheet.rect(x - wide * 0.7, y - high * 0.56, x + wide * 0.55, y - high * 0.2, (250, 248, 240), 0.8)
    sheet.line([(x - wide * 0.4, y - high * 0.44), (x + wide * 0.3, y - high * 0.44)], dark, max(0.5, wide * 0.1))
    sheet.line([(x - wide * 0.4, y - high * 0.32), (x + wide * 0.05, y - high * 0.32)], dark, max(0.5, wide * 0.08))
    sheet.line([(x - wide * 0.62, y - high * 0.7), (x - wide * 0.62, y - high * 0.1)], (255, 255, 255), wide * 0.14)


def towel(sheet, x, y, wide, high):
    """Slate blue, over a brass rail."""
    sheet.line([(x - wide * 0.7, y), (x + wide * 0.7, y)], (120, 90, 60), wide * 0.09)
    sheet.line([(x - wide * 0.7, y - wide * 0.02), (x + wide * 0.7, y - wide * 0.02)], (232, 196, 128), wide * 0.05)
    folds = 9
    for i in range(folds):
        a, b = x - wide / 2 + wide * i / folds, x - wide / 2 + wide * (i + 1) / folds
        light = 0.5 + 0.5 * math.sin(i * 2.1 + 0.6)
        low = y + high + wide * 0.02 * math.sin(i * 1.7)
        sheet.poly([(a, y - wide * 0.06), (b + 0.3, y - wide * 0.06), (b + 0.3, low), (a, low)],
                   mix((56, 78, 100), (126, 156, 176), light))
    for k in (0.72, 0.78, 0.9):
        sheet.line([(x - wide / 2, y + high * k), (x + wide / 2, y + high * k)], (222, 232, 234), wide * 0.035)


# -- foam and water ----------------------------------------------------------------------------

@functools.lru_cache(maxsize=24)
def foam(wide, high, seed, grain_size=1.0, scale=2):
    """A heap of bubbles, `wide` pixels across with its feet on the lower edge. A sprite at twice the size."""
    rng = random.Random(seed)
    edge = 10 * grain_size
    sheet = Layer((0, 0, wide + 2 * edge, high + 2 * edge), scale)
    def top_at(u):
        return (1 - abs(u) ** 2.6) * (0.80 + 0.14 * math.sin(u * 5 + seed) + 0.06 * math.sin(u * 13 + seed))
    core = [(edge + (u + 1) / 2 * wide, edge + high - 0.86 * top_at(u) * high) for u in (i / 20 - 1 for i in range(41))]
    sheet.poly(core, (226, 228, 236))
    spots = []
    for _ in range(int(wide * high / (11 * grain_size ** 2)) + 12):
        u = rng.uniform(-1, 1)
        v = rng.random() ** 0.7 * top_at(u)
        spots.append((v, u, rng.uniform(2.2, 6.4) * grain_size * (1.15 - 0.4 * v)))
    for v, u, r in sorted(spots, reverse=True):
        x, y = edge + (u + 1) / 2 * wide, edge + high - v * high
        warm = clamp(0.5 + 0.5 * u)
        ball(sheet, x, y, r, r, FOAM, mix(FOAM_DARK, (214, 178, 176), round(warm * 3) / 3), 0.9)
    for _ in range(int(wide / 5)):                                          # single clear bubbles on top
        u = rng.uniform(-0.9, 0.9)
        x, y = edge + (u + 1) / 2 * wide, edge + high - top_at(u) * high * rng.uniform(0.3, 1.05)
        r = rng.uniform(1.5, 3.2) * grain_size
        sheet.ring(x, y, r, r, (255, 255, 255, 220), 0.5)
        sheet.ellipse(x - r * 0.35, y - r * 0.35, r * 0.25, r * 0.25, (255, 255, 255))
    return sheet.image


def heap(image, x, y, wide, high, seed, grain_size=1.0, **how):
    """Foam with the middle of its foot at (x, y)."""
    sprite = foam(wide, high, seed, grain_size)
    edge = 10 * grain_size
    sheet = Layer((x - wide / 2 - edge, y - high - edge, x + wide / 2 + edge, y + edge), 2)
    lay(sheet, sprite, x - wide / 2 - edge, y - high - edge)
    sheet.onto(image, **how)


# -- the duck -------------------------------------------------------------------------------------

YELLOW, YELLOW_DARK = (255, 214, 48), (196, 108, 22)
BEAK, BEAK_DARK = (255, 138, 44), (178, 62, 22)


def duck(x, y, size, yaw, squash=0.0, tilt=0.0, scale=3):
    """A Layer with the duck; (x, y) is where it sits on the water. yaw: 0 looks right, pi left,
    pi / 2 at us. size: half its length."""
    sheet = Layer((x - size * 1.7, y - size * 2.3, x + size * 1.7, y + size * 0.6), scale)
    c, s = math.cos(yaw), math.sin(yaw)
    tc, ts = math.cos(tilt), math.sin(tilt)
    wide, tall = 1 + squash * 0.6, 1 - squash

    def at(ahead, side, up):
        """Screen place of a point on the duck, and how near it is."""
        px, py = (ahead * c - side * s) * wide, -up * tall
        near = ahead * s + side * c
        return x + (px * tc - py * ts) * size, y + (px * ts + py * tc) * size + near * size * 0.12, near

    def blob(ahead, side, up, rx, ry, colour, dark, gloss=1.0):
        px, py, _ = at(ahead, side, up)
        ball(sheet, px, py, rx * size * wide, ry * size * tall, colour, dark, gloss)

    def tail():
        for i in range(6):
            u = i / 5
            blob(-0.62 - 0.42 * u, 0, 0.42 + 0.5 * u ** 1.4, 0.40 * (1 - u) + 0.08, 0.34 * (1 - u) + 0.08,
                 YELLOW, YELLOW_DARK, 0.4)

    def body():
        blob(0, 0, 0.30, math.hypot(1.0 * c, 0.8 * s), 0.60, YELLOW, YELLOW_DARK)
        blob(0.34, 0, 0.42, math.hypot(0.62 * c, 0.66 * s), 0.52, YELLOW, YELLOW_DARK, 0.3)

    def wing(side):
        px, py, near = at(-0.12, side * 0.74, 0.40)
        if near > 0.1:
            slim = max(0.25, abs(c))
            blob(-0.14, side * 0.70, 0.36, 0.50 * slim, 0.34, mix(YELLOW, YELLOW_DARK, 0.22), YELLOW_DARK, 0.2)
            blob(-0.10, side * 0.76, 0.42, 0.46 * slim, 0.29, YELLOW, mix(YELLOW, YELLOW_DARK, 0.75), 0.9)

    def head():
        blob(0.40, 0, 0.90, 0.36, 0.22, mix(YELLOW, YELLOW_DARK, 0.45), YELLOW_DARK, 0)           # shade of the chin
        blob(0.42, 0, 1.28, 0.56, 0.54, YELLOW, YELLOW_DARK)

    def beak():
        slim = math.hypot(0.30 * c, 0.27 * s)
        blob(0.96, 0, 1.12, slim * 0.9, 0.09, BEAK, BEAK_DARK, 0.3)
        blob(1.02, 0, 1.19, slim * 1.05, 0.11, BEAK, BEAK_DARK, 1.0)
        blob(0.90, 0, 1.24, slim * 0.8, 0.10, BEAK, BEAK_DARK, 0.6)

    def eye(side):
        px, py, near = at(0.42 + 0.50 * math.cos(0.62), side * 0.50 * math.sin(0.62) * 1.15, 1.42)
        if near < 0.05:
            return
        slim = clamp(0.45 + near * 0.55, 0.3, 1)
        ball(sheet, px, py, 0.115 * size * slim, 0.15 * size * tall, (52, 40, 60), (14, 10, 22), 0.6)
        sheet.ellipse(px - 0.03 * size, py - 0.05 * size, 0.035 * size, 0.04 * size, (255, 255, 255))

    parts = [(at(-0.8, 0, 0)[2], tail), (0, body), (at(0, -0.8, 0)[2] - 0.02, lambda: wing(-1)),
             (at(0, 0.8, 0)[2] - 0.02, lambda: wing(1)),
             (0.3 + 0.1 * s, head), (at(1.0, 0, 0)[2] + 0.31, beak), (0.6, lambda: eye(-1)), (0.6, lambda: eye(1))]
    if s < -0.1:                                                             # seen from behind, the beak is hidden
        parts = [p for p in parts if p[1] is not beak]
    for _, part in sorted(parts, key=lambda p: p[0]):
        part()
    if size > 50:
        reflection(sheet, *at(-0.18, 0, 0.62)[:2], size * 0.15)
        reflection(sheet, *at(0.34, 0, 1.54)[:2], size * 0.12)
    return sheet


def reflection(sheet, x, y, r):
    """The round window in the shiny rubber."""
    pane = Layer((x - r * 1.3, y - r * 1.3, x + r * 1.3, y + r * 1.3), sheet.s)
    pane.ellipse(x, y, r, r * 0.9, (255, 252, 232))
    pane.line([(x, y - r), (x, y + r)], (255, 226, 120), r * 0.22)
    pane.line([(x - r, y), (x + r, y)], (255, 226, 120), r * 0.22)
    lay(sheet, pane.image, pane.x, pane.y)


# -- small things in the air and on the water ---------------------------------------------------------

@functools.lru_cache(maxsize=1)
def bubble_skin():
    """A soap bubble: all edge, with colours running round it."""
    size = 64

    def at(px, py):
        x, y = (px + 0.5) / size * 2 - 1, (py + 0.5) / size * 2 - 1
        r = math.hypot(x, y)
        if r >= 1:
            return (255, 255, 255, 0)
        z = math.sqrt(1 - r * r)
        a = math.atan2(y, x)
        hue = 0.5 + 0.5 * math.sin(a * 2 + r * 5)
        c = mix((255, 176, 222), (150, 236, 255), hue)
        glint = clamp(1 - math.hypot(x + 0.42, y + 0.46) * 5) + 0.6 * clamp(1 - math.hypot(x - 0.45, y - 0.5) * 7)
        return (*mix(c, (255, 255, 255), clamp(glint + 0.25)),
                round(255 * clamp(0.06 + 0.8 * (1 - z) ** 2.6 + glint) * clamp((1 - r) * 20)))
    return paint(size, size, at, "RGBA")


def soap_bubble(image, x, y, r, wobble=0.0):
    sheet = Layer((x - r - 2, y - r - 2, x + r + 2, y + r + 2), 2)
    size = (round(r * 4 * (1 + wobble)), round(r * 4 * (1 - wobble)))
    lay(sheet, bubble_skin().resize(size, Image.BILINEAR), x - r, y - r)
    sheet.onto(image)


def soap_bubbles(image, t, many=8, seed=0):
    for i in range(many):
        u = (t * (0.085 + 0.03 * (i * 7 % 4)) + i * 0.37 + seed * 0.13) % 1
        x = 24 + (i * 97 + seed * 31) % 280 + 9 * noise(t * 0.7, i)
        soap_bubble(image, x, 214 - u * 236, 3 + (i * 5 % 7), 0.05 * math.sin(t * 5 + i))


@functools.lru_cache(maxsize=2)
def steam_sheet(seed):
    return levels(clouds(640, H, seed, 90, 4, wrap=True), 104, 210)


@functools.lru_cache(maxsize=2)
def shafts(x, y, r):
    """Where the evening sun comes through the window."""
    sheet = Layer(scale=1)
    for part, strength in ((-0.55, 120), (0.45, 150)):
        cx = x + part * r
        sheet.poly([(cx - r * 0.4, y - r * 0.7), (cx + r * 0.4, y - r * 0.5), (cx - r * 1.7, H + 40),
                    (cx - r * 3.5, H + 40)],
                   (255, 255, 255, strength))
    return sheet.flat(blur=5).getchannel("A")


def air(image, t, place):
    """Steam: it shows the beams of light, and lies white over the water."""
    drift = ImageChops.lighter(drifting(steam_sheet(1), t * 7, W), drifting(steam_sheet(2), 200 - t * 5, W))
    beam = ImageChops.multiply(shafts(*place), drift.point([round(110 + i * 0.57) for i in range(256)]))
    image = shine(image, Image.merge("RGB", [beam.point([round(i * c) for i in range(256)]) for c in (0.42,
                                                            0.27, 0.12)]))
    low = gradient([(0, (20,) * 3), (0.35, (44,) * 3), (0.62, (96,) * 3), (1, (30,) * 3)]).getchannel(0)
    image.paste((244, 246, 246), (0, 0), ImageChops.multiply(drift, low))
    return image


def flame(image, x, y, size, t, seed=0):
    """A candle flame and its light."""
    lean = 0.18 * noise(t * 2.2, seed) + 0.06 * noise(t * 7, seed)
    high = size * (1 + 0.10 * noise(t * 6, seed + 5))
    sheet = Layer((x - size, y - size * 1.4, x + size, y + 3), 3)
    for k, colour in ((1.0, (255, 150, 50, 235)), (0.72, (255, 214, 110, 255)), (0.42, (255, 250, 222, 255))):
        left, right = [], []
        for i in range(9):
            v = i / 8
            half = size * 0.24 * k * math.sin(math.pi * (0.16 + 0.84 * v) ** 0.75)
            cx = x + lean * size * v * v
            left.append((cx - half, y - high * k * v))
            right.append((cx + half, y - high * k * v))
        sheet.poly(left + right[::-1], colour)
    sheet.onto(image, blur=0.5)
    beat = 0.8 + 0.12 * noise(t * 6, seed)
    glow(image, x, y - size * 0.4, size * 6, (110, 62, 20), beat)
    glow(image, x, y - size * 0.4, size * 1.6, (190, 120, 50), beat)


# -- the near shot: in the tub -----------------------------------------------------------------------------

WATER = 146


@still
def near_wall():
    sheet = Layer((0, 0, W, 160), 2)
    tiles(sheet, -8, -10, W, 104, 28, 3)
    tiles(sheet, -8, 104, W, 114, 10, 4, SLATE, (190, 210, 212))
    tiles(sheet, -8, 114, W, 160, 28, 5, (222, 236, 232), (170, 196, 196))
    window(sheet, *WINDOW)
    sheet.rect(-4, 71, 104, 77, (246, 246, 242), 1)                              # a shelf
    sheet.rect(-4, 76, 104, 78.5, (120, 160, 160))
    bottle(sheet, 14, 71, 8.5, 36, (96, 140, 156), (238, 240, 240), 1)
    bottle(sheet, 38, 71, 7, 27, (236, 240, 238), (90, 120, 132))
    bottle(sheet, 57, 71, 8, 40, (180, 216, 206), (238, 214, 160), 1)
    tin(sheet, 84, 9, 60, 71, 1.6, (250, 248, 240), (150, 160, 170))               # a jar with a sponge
    for i in range(14):
        ball(sheet, 78 + i % 5 * 3, 58 - i // 5 * 2.6, 3.4, 3, (238, 196, 116), (170, 112, 60), 0.1)
    image = Image.new("RGB", (W, H), (150, 190, 186))
    sheet.onto(image, blur=0.9)
    shadow(image, 50, 82, 60, 5, 0.25)
    light = Light((150, 160, 178), 0.42)
    light.lamp(WINDOW[0], WINDOW[1], 150, (120, 92, 60), 1)
    light.lamp(90, 120, 150, (60, 62, 60), 1)
    light.lamp(8, 190, 130, (90, 56, 24), 1)
    image = light.on(image)
    glow(image, WINDOW[0] - 6, WINDOW[1] + 12, 92, (92, 58, 24), 1)
    back_rim(image)
    return image


def back_rim(image):
    """The far edge of the tub and the inside below it."""
    sheet = Layer((0, 116, W, 160), 2)

    def edge(y):
        return [(x, y + ((x - 160) / 160) ** 2 * 5) for x in range(-8, W + 9, 8)]
    for y, colour in ((126, (118, 142, 154)), (127, (232, 236, 238)), (129, (255, 255, 252)),
                      (133, (236, 238, 240)), (136, (190, 204, 212)),
                      (138, (142, 164, 178)), (141, (176, 196, 204))):
        sheet.poly(edge(y) + [(W + 8, 170), (-8, 170)], colour)
    sheet.line([(x, y + 1.6) for x, y in edge(128)][22:36], (255, 226, 180), 2)
    sheet.onto(image, blur=0.6)


@still
def water():
    """Mint green, with the window in it. From WATER down."""
    image = gradient([(0, (150, 196, 196)), (0.3, (104, 164, 168)), (1, (58, 116, 130))], W, H - WATER)
    glow(image, 236, 8, 74, (150, 96, 50), 1, 50)
    glow(image, 226, 16, 34, (120, 90, 50), 1, 44)
    return image


def ripples(image, t, x, y, strength):
    """Slow lines of light, and rings that leave the duck."""
    sheet = Layer((120, WATER, W, H), 2)
    for i in range(11):
        yy = WATER + 6 + i * 6.4
        xx = 246 + 40 * noise(t * 0.5 + i, i) - i * 2
        half = (7 + i * 2.2) * (0.7 + 0.3 * noise(t * 1.3, i + 7))
        sheet.line([(xx - half, yy), (xx, yy + 0.9), (xx + half, yy)],
                   (255, 238, 208, 70 + round(40 * noise(t * 2, i))), 1.1)
    for i in range(3):
        u = (t * 0.45 + i / 3) % 1
        grow = 30 + u * 60
        sheet.ring(x, y + 5, grow, grow * 0.26, (240, 252, 250, round((120 * (1 - u)) * clamp(strength))), 1.2)
    sheet.onto(image, blur=0.5)


def floating_duck(image, t, x, y, size, yaw, squash=0.0, tilt=0.0, hat=False, nest=33):
    """The duck with its mirror image, some foam on its head and some round it (for a duck of size `nest`)."""
    sheet = duck(x, y, size, yaw, squash, tilt, 2)
    flat = sheet.flat()
    line = round(y - sheet.y)
    mirror = flat.crop((0, 0, flat.width, line)).transpose(Image.FLIP_TOP_BOTTOM).resize((flat.width,
                                                            round(line * 0.62)))
    mirror = mirror.filter(ImageFilter.GaussianBlur(1.4))
    mirror.putalpha(mirror.getchannel("A").point([round(i * 0.42) for i in range(256)]))
    put(image, mirror, sheet.x + 1.5 * math.sin(t * 2), y + size * 0.16)
    shadow(image, x, y + size * 0.18, size * 1.1, size * 0.2, 0.45)
    put(image, flat, sheet.x, sheet.y)
    c = math.cos(yaw)
    if hat:
        lean = math.sin(tilt)
        heap(image, x + (0.40 * c + 1.5 * lean) * size, y - (1.66 * (1 - squash)) * size + 2, 35, 16, 9, 0.75)
    heap(image, x - size * 1.15, y + size * 0.46, round(nest * 1.5), round(nest * 0.52), 21, 0.8)
    heap(image, x + size * 0.95, y + size * 0.40, round(nest * 1.7), round(nest * 0.44), 26, 0.75)


POSES = (  # when, (out, up) left, (out, up) right, tilt, look
    (NEAR - 0.6, (0.3, 2.4), (0.2, 0.2), -0.05, (0.9, 0.2)), (3.5, (0, 0.2), (1.3, 1.3), 0.07, (1.0, 0.3)),
    (4.1, (0.9, 1.6), (0.9, 1.6), 0.0, (0.4, 0)), (4.7, (0, 0.6), (0.3, 3.2), 0.05, (1.0, -0.1)),
    (5.15, (0.2, 3.2), (0.2, 0.8), -0.06, (0.9, 0.2)), (5.6, (0.7, 2.0), (1.0, 3.0), 0.04, (0.4, -0.7)))


def talk(t):
    """He goes from pose to pose, a little too far every time."""
    now = max(i for i, pose in enumerate(POSES) if t >= pose[0])
    a, b = POSES[max(0, now - 1)], POSES[now]
    u = clamp(spring((t - b[0]) * 2.2, 1.0, 4.6), -0.2, 1.3)
    pair = [tuple(mix(p, q, u) for p, q in zip(a[k], b[k])) for k in (1, 2, 4)]
    return pair[0], pair[1], mix(a[3], b[3], u), pair[2]


def bather(t):
    """(Clawd, how his foam hat sits) at every moment of the near shot."""
    x, top, u = 106, 84, 9.2
    calm = 0.012 * math.sin(t * 2.1)
    if t < EUREKA - 0.25:
        left, right, tilt, look = talk(min(t, STUCK))
        jerk = 0.03 * math.sin(clamp((t - POSES[0][0]) % 0.6 / 0.3) * math.pi) if t < STUCK else 0
        eyes = "wide" if t > BACK + 0.25 else "open"
        stare = ease(span(t, BACK + 0.2, BACK + 0.3))
        look = (mix(look[0], 0, stare), mix(look[1], 0, stare))
        blink = math.sin(span(t, 3.9, 4.05) * math.pi) + math.sin(span(t, BACK + 0.12, BACK + 0.28) * math.pi)
        return Clawd(x, top + 8 * u, u, crouch=1, squash=calm + jerk, tilt=tilt, arms=(left, right), look=look,
                     eyes=eyes, blink=clamp(blink)), 0
    down = ease(span(t, EUREKA - 0.25, EUREKA)) * (1 - span(t, EUREKA, EUREKA + 0.08))
    air_time = span(t, EUREKA, EUREKA + 0.62)
    lift = 26 * math.sin(air_time * math.pi) ** 0.8
    land = math.exp(-(t - EUREKA - 0.62) * 6) * math.cos((t - EUREKA - 0.62) * 17) if air_time >= 1 else 0
    cheer = ease_out(span(t, EUREKA - 0.05, EUREKA + 0.12)) * (1 - ease(span(t, 10.7, 11.1)))
    pat = ease(span(t, 11.2, 11.65)) * (1 - ease(span(t, 13.0, 13.4)))
    press = math.sin(span(t, SQUEAK - 0.12, SQUEAK + 0.25) * math.pi) + math.sin(span(t, SQUEAK + 0.42,
                                                            SQUEAK + 0.8) * math.pi)
    wave = 0.5 * math.sin(t * 13) * cheer
    left = (0.3 * cheer, mix(-0.4 * down, 5.2 + wave, cheer))
    right = (mix(0.3 * cheer, 3.0, pat), mix(mix(0, 5.2 - wave, cheer), -0.5 - 1.1 * press, pat))
    eyes = "happy" if EUREKA - 0.02 < t < 10.7 or t > SQUEAK - 0.1 else "wide" if t < EUREKA else "open"
    look = (1.0 * ease(span(t, 10.55, 10.75)), 0.2)
    return Clawd(x + 5 * pat, top + 8 * u, u, crouch=0 if 0 < air_time < 1 else 1,
                 squash=calm + 0.13 * down - 0.10 * math.sin(air_time * math.pi) + 0.12 * land,
                 lift=lift, tilt=0.10 * pat + 0.03 * wave, arms=(left,
                                                            right), eyes=eyes, look=look), 6 * math.sin(air_time * math.pi)


def rocking(t):
    """(up and down, tilt, squash) of the duck: his wave goes on for a while, and the hat is heavy."""
    late = max(0, t - EUREKA - 0.5)
    wave = clamp(late * 4) * math.exp(-late * 0.75)
    plop = math.exp(-(t - HAT) * 4) * math.cos((t - HAT) * 15) if t > HAT else 0
    press = math.sin(span(t, SQUEAK - 0.08, SQUEAK + 0.25) * math.pi) + math.sin(span(t, SQUEAK + 0.46,
                                                            SQUEAK + 0.8) * math.pi)
    y = 1.4 * math.sin(t * 1.6) + 8 * wave * math.sin(late * 6.5) + 5 * plop + 4 * press
    return y, 0.03 * math.sin(t * 1.2) + 0.2 * wave * math.cos(late * 6.5), 0.14 * plop + 0.26 * press


def splash(image, t, x, y):
    """Drops and bits of foam from the jump, up and to both sides."""
    sheet = Layer((0, 0, W, 226), 2)
    rng = random.Random(8)
    for start, power in ((EUREKA + 0.02, 0.75), (EUREKA + 0.6, 1.0)):
        for i in range(30):
            age = t - start
            side = 1 if i % 2 else -1
            vx, vy = side * rng.uniform(25, 150) * power, rng.uniform(-235, -90) * power
            r = rng.uniform(1.8, 4.4)
            px, py = x + side * 46 + vx * age, y + vy * age + 230 * age * age
            if not 0 < age < 1.5 or py > y + 34:
                continue
            if i % 4:
                long = 1 + min(0.7, abs(vy + 460 * age) / 330)
                sheet.ellipse(px, py, r * 0.8, r * 0.8 * long, (134, 190, 200))
                sheet.ellipse(px - 0.2, py - 0.3, r * 0.62, r * 0.62 * long, (222, 246, 246))
                sheet.ellipse(px - r * 0.25, py - r * 0.35, r * 0.24, r * 0.24, (255, 255, 255))
            else:
                for dx, dy in ((0, 0), (1.3, 0.5), (-0.9, 0.9)):
                    ball(sheet, px + dx * r, py + dy * r, r * 1.2, r * 1.2, FOAM, FOAM_DARK, 0.8)
    sheet.onto(image)


def flying_hat(image, t, end):
    u = span(t, EUREKA + 0.1, HAT)
    if 0 < u < 1:
        x = mix(118, end[0], u)
        y = mix(36, end[1], u) - 40 * math.sin(math.pi * u) + 6
        heap(image, x, y, 35, 16, 9, 0.75)


def near_shot(t):
    image = near_wall()
    image.paste(water(), (0, WATER))
    up, tilt, squash = rocking(t)
    dx, dy = 236 + 5 * math.sin(t * 0.5), 192 + up
    ripples(image, t, dx, dy, 0.6 + (t > EUREKA + 0.5))
    man, hat = bather(t)
    heap(image, 40, WATER + 12, 130, 30, 2, 0.9)
    heap(image, 196, WATER + 5, 90, 13, 12, 0.7)
    soap_bubbles(image, t)
    solid(man, (255, 250, 246), (206, 170, 184), (255, 206, 150), (128, 58, 74), way=1, strength=0.55)
    man.onto(image)
    hx, hy = man.at(5.6, 0.5)
    heap(image, hx, hy + 1 - hat, 74, 27, 7, 0.95)
    drip = man.at(1.2, 1.2)
    heap(image, drip[0], drip[1] + 3 - hat, 17, 13, 5, 0.7)
    sway = 1.6 * math.sin(t * 1.3)
    heap(image, 104 + sway, 204, 232, 64, 3, 1.1)
    heap(image, 152 + sway, 186, 92, 38, 15, 1.0)
    yaw = math.pi - 0.62 - 0.22 * math.sin(t * 0.55)
    floating_duck(image, t, dx, dy, 33, yaw, squash, tilt, hat=t >= HAT)
    if EUREKA < t < EUREKA + 2.2:
        splash(image, t, 108, 160)
        flying_hat(image, t, (dx - 12, dy - 54))
    heap(image, 30 - sway * 1.5, 246, 170, 54, 31, 1.5)
    heap(image, 196 - sway * 1.5, 250, 150, 30, 32, 1.4)
    image = air(image, t, WINDOW)
    put(image, front_rim(), 0, 176)
    flame(image, 299, 196, 17, t)
    if t > SQUEAK - 0.05:
        squeaks(image, t, dx + 8, dy - 42)
    if EUREKA + 0.05 < t < 11.4:
        bubble(image, 226, 26, "it starts at ZERO!", 16, (158, 66), t - EUREKA - 0.05, shout=True)
    return image


def squeaks(image, t, x, y):
    """Eek! Two of them."""
    sheet = Layer((x - 8, y - 40, x + 46, y + 40), 3)
    for start in (SQUEAK, SQUEAK + 0.52):
        for i in range(3):
            u = span(t, start + i * 0.05, start + 0.4 + i * 0.05)
            if 0 < u < 1:
                r = 10 + i * 7 + 9 * ease_out(u)
                sheet.ring(x, y, r, r, (255, 255, 255, round(255 * (1 - u))), 2.4, -46, 22)
    sheet.onto(image)


@still
def front_rim():
    """The edge of the tub in front of the camera, out of focus, with a candle on it."""
    sheet = Layer((0, 176, W, H + 20), 2)

    def edge(y):
        return [(x, y - ((x - 160) / 160) ** 2 * 6) for x in range(-8, W + 9, 8)]
    for y, colour in ((228, (196, 206, 212)), (230, (250, 250, 246)), (235, (226, 230, 232)),
                      (240, (170, 186, 196)), (246, (120, 142, 156))):
        sheet.poly(edge(y) + [(W + 8, 270), (-8, 270)], colour)
    tin(sheet, 299, 19, 199, 228, 4, (255, 236, 204), (170, 108, 76))
    sheet.ellipse(299, 199, 19, 4.4, (255, 222, 160))
    sheet.ellipse(299, 199.6, 15, 3.2, (255, 196, 110))
    sheet.line([(299, 200), (299, 195)], (70, 50, 50), 1.4)
    return sheet.flat(blur=1.3)


# -- the whole bathroom ----------------------------------------------------------------------------------------

FAR_WINDOW = (214, 58, 36)
TUB_X, RIM = 148, 152


@still
def bathroom():
    sheet = Layer(scale=2)
    tiles(sheet, -6, -6, W, 120, 17, 13)
    tiles(sheet, -6, 113, W, 120, 7, 14, SLATE, (190, 210, 212))
    tiles(sheet, -6, 120, W, 160, 17, 15, (222, 236, 232), (170, 196, 196))
    checks = Layer((0, 0, 240, 160), 2)
    for i in range(12):
        for j in range(8):
            c = (232, 238, 236) if (i + j) % 2 else (82, 106, 122)
            checks.rect(i * 20, j * 20, i * 20 + 20, j * 20 + 20, c)
            checks.rect(i * 20, j * 20, i * 20 + 20, j * 20 + 0.8, mix(c, (30, 50, 60), 0.5))
            checks.line([(i * 20 + 3, j * 20 + 8), (i * 20 + 8, j * 20 + 3)], mix(c, (255, 255, 255), 0.4), 1.4)
    warp(sheet, checks.image, [(-20, 160), (340, 160), (470, 250), (-150, 250)])
    sheet.rect(-4, 153, W + 4, 160, (246, 246, 242))
    sheet.rect(-4, 158.6, W + 4, 160.4, (110, 140, 146))
    window(sheet, *FAR_WINDOW)
    sheet.rect(108, 66, 166, 69.4, (246, 246, 242), 1)
    sheet.rect(108, 69, 166, 70.6, (110, 150, 150))
    bottle(sheet, 117, 66, 5, 21, (96, 140, 156), (238, 240, 240), 1)
    bottle(sheet, 131, 66, 4, 16, (236, 240, 238), (90, 120, 132))
    bottle(sheet, 143, 66, 5, 25, (180, 216, 206), (238, 214, 160), 1)
    bottle(sheet, 157, 66, 4, 13, (232, 190, 120), (240, 240, 240))
    towel(sheet, 42, 44, 40, 72)
    stool(sheet, 286, 176)
    image = Image.new("RGB", (W, H))
    sheet.onto(image, blur=0.6)
    shadow(image, 137, 74, 38, 5, 0.3)
    shadow(image, 286, 222, 26, 6, 0.6)
    light = Light((142, 154, 176), 0.4)
    light.lamp(FAR_WINDOW[0], FAR_WINDOW[1], 130, (130, 100, 64), 1)
    light.lamp(286, 170, 90, (120, 74, 30), 1)
    light.lamp(150, 150, 170, (56, 60, 60), 1)
    image = light.on(image)
    sunspot(image)
    glow(image, FAR_WINDOW[0] - 4, FAR_WINDOW[1] + 10, 80, (90, 56, 22), 1)
    tub(image)
    return image


def sunspot(image):
    """The window drawn on the floor by the sun."""
    x, y = 34, 208
    spot = Layer((x - 60, y - 24, x + 60, y + 24), 2)
    ring = [(x + 46 * math.cos(a / 30 * math.tau) - 10 * math.sin(a / 30 * math.tau),
             y + 14 * math.sin(a / 30 * math.tau)) for a in range(30)]
    spot.poly(ring, (255, 255, 255))
    spot.line([(x - 46, y), (x + 46, y)], (0, 0, 0), 2.4)
    spot.line([(x + 10, y - 15), (x - 10, y + 15)], (0, 0, 0), 4)
    black = Image.new("RGB", (W, H))
    light = spot.onto(black, blur=1.3).point([round(i * c) for c in (0.44, 0.27, 0.10) for i in range(256)])
    image.paste(ImageChops.add(image, light))


def stool(sheet, x, y):
    """White, with candles, a sponge and a book on it."""
    for dx, lean in ((-17, -4), (17, 4), (-7, -1), (7, 1)):
        sheet.line([(x + dx, y + 4), (x + dx + lean, y + 46 - abs(lean) * -0.5)],
                   (150, 166, 174) if abs(dx) < 10 else (214, 222, 224), 4)
    tin(sheet, x, 25, y, y + 5, 4, (250, 250, 246), (140, 156, 166))
    sheet.ellipse(x, y, 25, 5, (240, 240, 236))
    sheet.poly([(x - 21, y - 1), (x - 4, y + 1), (x - 4, y - 4), (x - 21, y - 6)], (74, 104, 126))
    sheet.poly([(x - 21, y - 6), (x - 4, y - 4), (x + 1, y - 6.4), (x - 15, y - 8)], (110, 146, 166))
    for dx, high in ((6, 17), (17, 10)):
        tin(sheet, x + dx, 5, y - high, y, 1.2, (255, 238, 208), (186, 132, 96))
        sheet.ellipse(x + dx, y - high, 5, 1.3, (255, 214, 150))


def tub(image):
    """The claw-foot tub, without its near edge."""
    sheet = Layer((20, 100, 290, 236), 2)
    shadow(image, TUB_X, 217, 98, 9, 0.75)
    for x, side in ((TUB_X - 66, -1), (TUB_X + 66, 1)):
        for k, colour in ((0, (112, 74, 42)), (1, (226, 180, 100))):
            sheet.poly([(x - 7 + k, 194), (x + 7 - k, 194), (x + 8 * side + 4 - k, 210),
                        (x + 9 * side + 5 - k, 217 - k), (x + 9 * side - 6 + k, 217 - k), (x + 5 * side - 3 + k,
                                                            208)], colour)
        sheet.ellipse(x + 9 * side, 215.5, 5, 2.6, (250, 214, 140))
    rows = 26
    for i in range(rows):
        v, v2 = i / rows, (i + 1) / rows + 0.01
        y, y2 = RIM + 4 + v * 48, RIM + 4 + v2 * 48
        half, half2 = (100 - 32 * k ** 2.6 for k in (v, v2))
        slices = 22
        for j in range(slices):
            a, b = -1 + 2 * j / slices, -1 + 2 * (j + 1) / slices
            light = clamp(0.94 - abs((a + b) / 2 - 0.2) ** 1.8 * 0.5 - 0.42 * v ** 1.6)
            sheet.poly([(TUB_X + a * half, y + 11 * math.sqrt(1 - a * a) * (1 - v * 0.4)),
                        (TUB_X + b * half + 0.3, y + 11 * math.sqrt(1 - b * b) * (1 - v * 0.4)),
                        (TUB_X + b * half2 + 0.3, y2 + 11 * math.sqrt(1 - b * b) * (1 - v2 * 0.4)), (TUB_X + a * half2, y2 + 11 * math.sqrt(1 - a * a) * (1 - v2 * 0.4))],
                       mix((92, 124, 142), (252, 252, 248), light))
    sheet.ellipse(TUB_X, RIM, 106, 15, (206, 214, 218))
    sheet.ellipse(TUB_X, RIM - 1.4, 105, 14, (255, 255, 252))
    sheet.ellipse(TUB_X, RIM - 0.4, 97, 11, (150, 174, 184))
    sheet.ellipse(TUB_X, RIM + 1.4, 95, 9.6, (112, 172, 174))
    tap(sheet, TUB_X - 99, RIM)
    gleam = Image.new("RGB", sheet.image.size)
    glow(gleam, (TUB_X + 66 - 20) * 2, (RIM + 26 - 100) * 2, 76, (62, 34, 8), 1, 60)        # the candles on its side
    lit = ImageChops.add(sheet.image.convert("RGB"), gleam)
    lit.putalpha(sheet.image.getchannel("A"))
    sheet.image = lit
    sheet.onto(image)


def tap(sheet, x, y):
    brass, dark = (236, 194, 112), (130, 88, 44)
    for shift, colour, wide in ((0.8, dark, 5), (0, brass, 4), (-1, (255, 238, 188), 1.2)):
        sheet.line([(x - 8 + shift, y + 62), (x - 8 + shift, y - 14), (x - 4 + shift, y - 21),
                    (x + 6 + shift, y - 21), (x + 10 + shift, y - 15), (x + 10 + shift, y - 10)], colour, wide)
    sheet.line([(x - 14, y - 9), (x - 2, y - 9)], brass, 2.4)
    for dx in (-14, -2):
        sheet.ellipse(x + dx, y - 9, 2.4, 2.4, (250, 248, 240))


@still
def near_edge():
    """The front half of the rim, over the foam, and a plant close to the camera."""
    sheet = Layer(scale=2)
    for shift, colour, wide in ((1.4, (170, 184, 192), 4), (0, (254, 254, 250), 3.4)):
        sheet.line([(TUB_X + 101.5 * math.cos(a / 24 * math.pi),
                     RIM + shift + 12.6 * math.sin(a / 24 * math.pi)) for a in range(25)], colour, wide)
    rng = random.Random(2)
    out = sheet.flat()
    leaves = Layer(scale=1)
    for i in range(12):
        a = -1.75 + i * 0.16 + rng.uniform(-0.05, 0.05)
        far = rng.uniform(56, 100)
        x0, y0 = 318, 262
        tip = (x0 + math.cos(a - 0.62) * far, y0 + math.sin(a - 0.62) * far)
        mid = (mix(x0, tip[0], 0.55), mix(y0, tip[1], 0.55) - 6)
        nx, ny = -(tip[1] - y0) / far * 8, (tip[0] - x0) / far * 8
        leaves.poly([(x0, y0), (mid[0] + nx, mid[1] + ny), tip, (mid[0] - nx, mid[1] - ny)],
                    rng.choice(((30, 66, 66), (38, 82, 76), (24, 54, 58))))
    out.alpha_composite(leaves.flat(blur=2.2))
    return out


def wide_shot(t):
    """Evening. A tub, a duck and a problem."""
    image = bathroom()
    talkie = math.sin(t * 6.3)
    beat = ease(0.5 + 0.9 * math.sin(t * 3.1))
    clawd = Clawd(136, 158, 4.3, crouch=1, squash=0.025 * talkie, tilt=0.03 + 0.03 * math.sin(t * 3.1), look=(1, 0.3),
                  blink=math.sin(span(t, 1.5, 1.65) * math.pi), arms=((0.2, 0.3 + 1.6 * (1 - beat)),
                                                            (0.6 * beat, 0.4 + 1.8 * beat)))
    solid(clawd, (255, 250, 246), (196, 160, 176), (255, 206, 150), (120, 56, 74), way=1, strength=0.55).onto(image)
    heap(image, *clawd.at(5.8, 0.6), 36, 15, 7, 0.55)
    heap(image, 92, RIM + 8, 76, 15, 2, 0.55)
    heap(image, 140, RIM + 11, 92, 13, 3, 0.55)
    bob = 0.7 * math.sin(t * 1.6)
    duck(202, RIM + 3 + bob, 12, math.pi - 0.6 - 0.2 * math.sin(t * 0.6), 0, 0.04 * math.sin(t * 1.2)).onto(image)
    heap(image, 210, RIM + 9, 62, 6, 5, 0.5)
    image = air(image, t, FAR_WINDOW)
    put(image, near_edge(), 0, 0)
    for dx, y, seed in ((6, 158, 0), (17, 165, 3)):
        flame(image, 286 + dx, y, 9, t, seed)
    soap_bubbles(image, t, 5, 3)
    if t > 0.25:
        bubble(image, 96, 88, "it starts at one, and", 14, (124, 116), t - 0.25)
    return image


# -- the look of the duck ------------------------------------------------------------------------------------------

@still
def behind_duck():
    """The bathroom far out of focus, with discs of candle light."""
    image = near_wall().crop((40, 0, 280, 180)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(7))
    spots = Layer(scale=2)
    rng = random.Random(12)
    for i in range(13):
        x, y, r = rng.uniform(0, W), rng.uniform(20, 170), rng.uniform(5, 13)
        c = mix((66, 40, 16), (26, 44, 42), rng.random())
        spots.ellipse(x, y, r, r, c)
        spots.ring(x, y, r, r, tuple(round(v * 1.5) for v in c), 0.9)
    image = shine(image, spots.onto(Image.new("RGB", (W, H)), blur=0.8))
    low = gradient([(0, (150, 196, 196)), (0.4, (104, 164, 168)), (1, (58, 116, 130))], W, 80)
    glow(low, 230, 0, 120, (150, 96, 50), 1, 50)
    image.paste(low, (0, 172))
    seam = image.crop((0, 156, W, 190)).filter(ImageFilter.GaussianBlur(6))
    image.paste(seam, (0, 156))
    return image


def stare(t):
    """It looks at him. It says nothing. It is very good at this."""
    image = behind_duck()
    u = span(t, STARE, BACK)
    size = 66 + 7 * u
    yaw = math.pi - 0.95 + 0.42 * math.sin(-1 + u * 1.4) - 0.42 * math.sin(-1)
    x, y = 158, 196 + 1.6 * math.sin(t * 1.6)
    floating_duck(image, t, x, y, size, yaw, 0, 0.025 * math.sin(t * 1.2), nest=70)
    heap(image, 24, 258, 170, 60, 31, 2.0, blur=1.2)
    heap(image, 306, 262, 150, 66, 32, 2.0, blur=1.2)
    image = air(image, t, (250, 30, 60))
    pop = span(t, STARE + 0.25, STARE + 1.05)
    bx, by, r = mix(120, 92, pop) + 3 * math.sin(t * 3), mix(190, 92, ease_out(pop)), 9
    if pop < 1:
        soap_bubble(image, bx, by, r)
    else:
        burst = span(t, STARE + 1.05, STARE + 1.3)
        sheet = Layer((bx - 30, by - 30, bx + 30, by + 30), 2)
        for i in range(9):
            a = i / 9 * math.tau
            far = r + 11 * ease_out(burst)
            sheet.ellipse(bx + far * math.cos(a), by + far * math.sin(a) + 8 * burst ** 2, 1.2, 1.2,
                          (255, 255, 255, round(255 * (1 - burst))))
        sheet.onto(image)
    return image


@functools.lru_cache(maxsize=1)
def prepare():
    """Paints everything that is kept, so that no cut has to wait for it."""
    for t in (0.5, NEAR, STARE, EUREKA + 0.5, HAT, SQUEAK):
        picture(t)


def picture(t):
    if t < NEAR:
        return wide_shot(t)
    return stare(t) if STARE <= t < BACK else near_shot(t)


def draw(t, length):
    prepare()
    return picture(t)
