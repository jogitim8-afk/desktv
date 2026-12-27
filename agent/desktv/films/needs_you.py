"""Clawd lives behind the glass of this very screen and wants something: he knocks, breathes on
the pane, writes a question mark, fetches a run-up and hits the glass."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .. import text
from ..stage import (FULL, H, W, Layer, clamp, ease, ease_in, ease_out, glow, gradient, mix, put,
                     shadow, span, still)
from ._kit_c import Turned, add, dim, hop, settle, spill, track

LENGTH = 12.0
KNOCKS = (0.35, 0.65, 0.95, 11.55, 11.85)
BREATH, WRITE, HOPE, BACK, RUN, BUMP, PEEL = 1.7, 3.05, 4.6, 6.2, 8.35, 8.95, 10.3
FOG = (262, 172)                          # the patch he breathes on
FEET = 262                                # his feet when he stands at the glass: below the frame
AMBER = (255, 190, 96)                    # the light of the letters


# -- the room behind him, out of focus ------------------------------------------------

@still
def room():
    """A bedroom at night: moonlight from the left, one warm lamp on the right."""
    image = gradient([(0, (13, 20, 50)), (0.5, (26, 42, 92)), (0.765, (32, 50, 104)), (0.77, (22, 30, 66)),
                      (1, (16, 20, 48))])
    sheet = Layer(FULL, 2)
    sheet.rect(6, 26, 108, 156, (18, 28, 66))                                    # the window, a town below it
    for x0, x1 in ((12, 55), (59, 102)):
        sheet.poly([(x0, 32), (x1, 32), (x1, 150), (x0, 150)], (52, 88, 158))
        sheet.rect(x0, 118, x1, 150, (34, 56, 112))
    for x, top, wide in ((12, 126, 12), (26, 112, 11), (42, 122, 13), (59, 108, 12), (73, 124, 14), (90, 114, 12)):
        sheet.rect(x, top, x + wide, 150, (22, 36, 80))
    sheet.rect(12, 88, 102, 91, (18, 28, 66))
    sheet.rect(2, 152, 112, 158, (62, 84, 146))
    for x, lean in ((0, 5), (106, -5)):                                          # curtains
        sheet.poly([(x - 4, 20), (x + 14, 20), (x + 12 + lean, 178), (x - 6, 178)], (52, 62, 122))
        sheet.line([(x + 4, 22), (x + 5 + lean / 2, 176)], (80, 96, 164), 2.4)
    sheet.rect(150, 74, 246, 79, (74, 78, 128))                                  # shelf, books, a cactus
    rng, x = random.Random(5), 154.0
    while x < 216:
        wide, high = rng.uniform(4, 8), rng.uniform(17, 28)
        sheet.rect(x, 74 - high, x + wide, 74, rng.choice(((84, 120, 180), (126, 96, 150), (62, 136, 152), (150, 142, 184))))
        x += wide + 0.8
    sheet.rect(228, 63, 240, 74, (150, 116, 150))
    sheet.rect(230, 48, 238, 64, (70, 140, 126), 4)
    sheet.rect(196, 142, 312, 180, (50, 62, 122), 9)                              # a sofa with a cushion
    sheet.rect(188, 156, 328, 192, (62, 76, 142), 9)
    sheet.rect(206, 140, 236, 164, (96, 118, 190), 6)
    sheet.line([(290, 190), (290, 112)], (104, 96, 130), 2.4)                      # the lamp
    sheet.onto(image, blur=2.6)
    light = Layer(FULL, 1)
    light.poly([(60, 190), (128, 190), (190, 240), (80, 240)], (92, 140, 214, 70))     # moonlight on the floor
    light.ellipse(172, 214, 78, 13, (120, 110, 170, 80))                              # a round rug
    light.onto(image, blur=4)
    glow(image, 58, 84, 84, (24, 44, 84), 0.8)
    glow(image, 290, 118, 110, (150, 88, 40), 0.9)
    shade = Layer((262, 84, 318, 126), 3)
    shade.poly([(280, 90), (300, 90), (310, 118), (270, 118)], (255, 206, 136))
    shade.shade((236, 214, 190), (255, 255, 255), 90, 118)
    shade.onto(image, blur=1.8)
    for x, y, r, colour in ((22, 134, 5, (255, 190, 110)), (34, 124, 4, (140, 200, 255)), (48, 138, 5, (255, 160, 96)),
                            (66, 122, 5, (255, 206, 130)), (80, 136, 4, (190, 170, 255)), (95, 128, 5, (255, 180, 104))):
        bokeh(image, x, y, r, colour)
    return image


def bokeh(image, x, y, r, colour):
    """A lamp that is out of focus: a flat disc with a brighter edge."""
    sheet = Layer((x - r - 2, y - r - 2, x + r + 2, y + r + 2), 4)
    sheet.ellipse(x, y, r, r, colour + (120,))
    sheet.ring(x, y, r, r, mix(colour, (255, 255, 255), 0.4) + (170,), 1)
    sheet.onto(image, blur=0.8)


# -- the words ------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def sign():
    """Thick cream letters on the glass, lit from inside: (sprite, its light). Painted at
    twice the size."""
    face = Image.new("L", (W * 2, 110 * 2))
    d = ImageDraw.Draw(face)
    text.draw(d, (W, 6 * 2), "CLAUDE", 50 * 2, 255, "m")
    text.draw(d, (W, 53 * 2), "NEEDS YOU", 50 * 2, 255, "m")
    out = Image.new("RGBA", face.size, (0, 0, 0, 0))
    under = Image.new("L", face.size)
    under.paste(face, (2, 9))
    under = under.filter(ImageFilter.GaussianBlur(5)).point([round(i * 0.7) for i in range(256)])
    out.paste((4, 6, 20, 255), (0, 0), under)
    out.putalpha(under)
    for i in range(7, 0, -1):                                              # the sides of the letters
        side = Image.new("RGBA", face.size, (*mix((214, 120, 60), (110, 54, 48), i / 7), 255))
        moved = Image.new("L", face.size)
        moved.paste(face, (0, i))
        out.paste(side, (0, 0), moved)
    front = gradient([(0, (255, 255, 246)), (0.45, (255, 246, 220)), (0.5, (255, 255, 246)), (1, (255, 236, 200))], *face.size)
    out.paste(front.convert("RGBA"), (0, 0), face)
    halo = Image.new("RGB", face.size)
    halo.paste(AMBER, (0, 0), face)
    return out.reduce(2), halo.reduce(8).filter(ImageFilter.GaussianBlur(2.6)).resize((W, 110), Image.BILINEAR)


def words(image, t, jolt):
    """They hang on the glass: every knock makes them jump, and they always stay readable."""
    sprite, halo = sign()
    pulse = 0.42 + 0.10 * math.sin(t * math.tau / 3) + 0.5 * jolt
    add(image, dim(halo, pulse), 0, 0)
    put(image, sprite, 0, round(-2.4 * jolt))


# -- the glass -----------------------------------------------------------------------------

def tremble(t):
    """(dx, dy) of the whole picture and how hard the pane was hit, 0..1."""
    hard = 0.0
    for at, force in [(k, 0.42) for k in KNOCKS] + [(BUMP, 1.0)]:
        if at <= t < at + 0.7:
            hard = max(hard, force * math.exp(-7 * (t - at)))
    return round(3.2 * hard * math.sin(t * 60)), round(3.6 * hard * math.cos(t * 47)), hard


def rings(image, t):
    """The pane bends: rings of light run out from where it was hit."""
    for at, x, y, size in [(k, 47, 160, 62) for k in KNOCKS] + [(BUMP, 160, 176, 190)]:
        u = (t - at) / (0.42 if size < 100 else 0.62)
        if not 0 <= u < 1:
            continue
        sheet = Layer((x - size - 6, y - size - 6, x + size + 6, y + size + 6), 2)
        for k in (0.0, 0.22, 0.44):
            v = u - k * 0.7
            if v > 0:
                r = 8 + size * ease_out(v)
                sheet.ring(x, y, r, r * 0.94, (214, 236, 255, round(210 * (1 - u) * (1 - k))), 2.6 - 1.6 * v)
                sheet.ring(x + 1, y + 1.4, r - 1.8, (r - 1.8) * 0.94, (30, 50, 100, round(120 * (1 - u) * (1 - k))), 1.2)
        sheet.onto(image, blur=0.4)


@still
def reflections():
    """What lies on our side of the glass: soft slanted streaks."""
    light = Image.new("L", (W, H))
    d = ImageDraw.Draw(light)
    for x, wide, bright in ((36, 34, 13), (84, 9, 10), (236, 54, 11), (304, 7, 9)):
        d.polygon([(x + 70, 0), (x + 70 + wide, 0), (x + wide - 50, H), (x - 50, H)], bright)
    light = light.filter(ImageFilter.GaussianBlur(3))
    return Image.merge("RGB", [light.point([round(i * k) for i in range(256)]) for k in (0.75, 0.9, 1.0)])


STROKE = [(-14, -14), (-12, -23), (-4, -28), (5, -27), (12, -21), (12, -12), (6, -5), (0, 0), (0, 8)]
DOT = (0, 20)


def smooth(points, steps=6):
    """A soft curve through the points."""
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(len(points) - 1, i + 2)]
        for k in range(steps):
            v = k / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * v + (2 * p - 5 * q + 4 * r - s) * v * v
                                    + (3 * q - p - 3 * r + s) * v ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [points[-1]]


CURVE = smooth(STROKE)


def finger(t):
    """Where he writes, on the screen, or None: first the hook, then he lifts his hand for the dot."""
    if not WRITE <= t < HOPE - 0.2:
        return None
    u = ease(span(t, WRITE, WRITE + 0.95))
    x, y = CURVE[round(u * (len(CURVE) - 1))]
    down = ease(span(t, WRITE + 1.0, WRITE + 1.2))
    return FOG[0] + mix(x, DOT[0], down), FOG[1] + mix(y, DOT[1], down)


@functools.lru_cache(maxsize=30)
def fog_shape(level):
    """The patch of breath at 0..24 of its size: denser in the middle, with a ragged edge."""
    grow = level / 24
    mask = Image.new("L", (128, 144))
    d, rng = ImageDraw.Draw(mask), random.Random(8)
    for _ in range(60):
        a, far = rng.uniform(0, math.tau), rng.random() ** 0.5
        r = rng.uniform(8, 15) * grow
        x, y = 64 + math.cos(a) * far * 34 * grow, 72 + math.sin(a) * far * 42 * grow
        d.ellipse((x - r, y - r, x + r, y + r), 225)
    return mask.filter(ImageFilter.GaussianBlur(5))


def fog(image, t):
    """Breath on the pane; what the hand wiped shows the room again, and the drops run down."""
    grow = ease_out(span(t, BREATH + 0.35, BREATH + 1.2))
    stay = 1 - ease(span(t, 8.2, 11.2))
    if grow <= 0 or stay <= 0:
        return
    mask = fog_shape(round(24 * grow)).point([round(i * 0.80 * stay) for i in range(256)])
    x0, y0 = FOG[0] - 64, FOG[1] - 72
    if t > WRITE:
        wiped = Layer((x0, y0, x0 + 128, y0 + 144), 3)
        done = CURVE[:1 + round(ease(span(t, WRITE, WRITE + 0.95)) * (len(CURVE) - 1))]
        ink = (255, 255, 255)
        if len(done) > 1:
            wiped.line([(FOG[0] + x, FOG[1] + y) for x, y in done], ink, 7.5)
        if t > WRITE + 1.2:
            wiped.ellipse(FOG[0] + DOT[0], FOG[1] + DOT[1], 4.6, 4.6, ink)
        for x, y, start, far in ((-13, -14, 4.3, 34), (12, -14, 4.9, 26), (1, 24, 4.7, 24)):          # drops
            run = far * ease_in(span(t, start, start + 3.4)) + 4 * span(t, start, start + 0.3)
            if t > start:
                wiped.line([(FOG[0] + x, FOG[1] + y), (FOG[0] + x, FOG[1] + y + run)], ink, 1.5)
                wiped.ellipse(FOG[0] + x, FOG[1] + y + run, 1.6, 2.1, ink)
        hole = wiped.flat().getchannel("A")
        edge = ImageChops.subtract(hole.filter(ImageFilter.MaxFilter(3)), hole)
        mask = ImageChops.subtract(mask, hole.point([round(i * 0.78) for i in range(256)]))
        mask = ImageChops.add(mask, edge.point([round(i * 0.25 * stay) for i in range(256)]))
    image.paste((176, 204, 232), (x0, y0), mask)


def print_of_face(image, t):
    """The pane mists over where he is pressed against it, and clears after he comes off."""
    mist = ease(span(t, BUMP + 0.1, BUMP + 0.9)) * (1 - ease(span(t, PEEL + 0.1, PEEL + 1.1)))
    if mist <= 0:
        return
    sheet = Layer((40, 100, 280, H), 1)
    sheet.rect(84, 140, 236, 226, (206, 222, 240, round(58 * mist)), 22)
    sheet.onto(image, blur=9)


# -- Clawd ------------------------------------------------------------------------------------

DOWN, KNOCK = (0.0, -0.6), (0.3, 2.6)
# moment: (x, feet, block size, tilt, yaw, squash, arms, look)
AT_GLASS = (146, FEET, 14.6, -0.02, -0.10, 0, (KNOCK, DOWN), (0, 0))
ACTS = [
    (-0.2, AT_GLASS),
    (1.45, (146, FEET, 14.4, 0.07, 0.05, 0, (DOWN, DOWN), (0.2, 0))),                     # listens
    (BREATH + 0.05, (210, FEET, 14.0, -0.05, 0.12, -0.06, (DOWN, DOWN), (0.5, -0.2))),       # takes a breath
    (BREATH + 0.45, (248, FEET + 8, 15.8, 0.05, 0.22, 0.04, (DOWN, DOWN), (0.7, 0.4))),      # haaa
    (WRITE - 0.05, (132, FEET, 14.4, 0.0, 0.30, 0, (DOWN, (0.4, 1.0)), (0.9, 0.2))),
    (HOPE, (130, FEET, 14.6, -0.07, 0.12, 0, (DOWN, (0.2, 0.4)), (0, 0))),                 # well?
    (HOPE + 0.8, (130, FEET - 2, 14.8, 0.08, -0.05, -0.02, (DOWN, (0.2, 0.4)), (0, -0.2))),
    (BACK, (136, FEET, 14.4, 0.0, 0.0, 0.05, (DOWN, DOWN), (0, 0.2))),
    (BACK + 0.65, (156, 206, 6.6, 0.0, 0.0, 0.0, (DOWN, DOWN), (0, 0))),                    # a run-up
    (RUN, (156, 206, 6.4, 0.0, 0.0, 0.12, ((0, -1.4), (0, -1.4)), (0, 0.4))),
]


def pose(t):
    """(x, feet, block size, tilt, yaw, squash, arms, look), lift and legs."""
    x, feet, u, tilt, yaw, squash, arms, look = track(t, ACTS, 0.42)
    lift, legs = 0.0, (0, 0, 0, 0)
    if t < 1.2 or t > 11.2:
        u, tilt, arms = knock(t, u, tilt, arms)
    if BACK < t < BACK + 0.65:                                             # trots backwards
        legs = trot(t * 4)
        lift = 4 * abs(math.sin(t * 4 * math.tau))
    elif BACK + 0.65 <= t < RUN - 0.15:                                      # look at me!
        phase = (t - BACK - 0.65) / 0.5
        up = hop(phase % 1, 0.12, 0.95)
        lift = 24 * up
        squash += 0.13 * math.exp(-12 * (phase % 1)) * (phase > 0.9) - 0.05 * up
        wave = 1.2 * math.sin(t * 17)
        high = ease(span(t, BACK + 0.65, BACK + 0.85)) * (1 - ease(span(t, RUN - 0.4, RUN - 0.2)))
        arms = tuple((0.2, mix(-0.6, 6.0 + side * wave, high)) for side in (-1, 1))
    elif RUN <= t < BUMP:                                                    # nearer ever faster
        v = span(t, RUN, BUMP) ** 2.1
        x, feet, u, squash = 156 + 4 * v, mix(206, FEET, v), 1 / mix(1 / 6.4, 1 / 15.8, v), -0.06
        legs, lift = trot(t * 5), 5 * abs(math.sin(t * 5 * math.tau))
        arms, look = ((0.6, 1.6), (0.6, 1.6)), (0, 0)
    elif BUMP <= t < PEEL:                                                    # flat against it, and slowly down
        since = t - BUMP
        flat = 0.20 + 0.17 * math.exp(-5 * since) * math.cos(since * 17)
        x, feet, u, tilt, yaw = 160, FEET - 14 + 16 * ease_in(span(since, 0.25, 1.35)), 15.8, 0.05 * span(since, 0.3, 1.3), 0
        squash, arms, look = flat, ((-0.2, 2.8), (-0.2, 2.8)), (0, 0)
    elif t >= PEEL:                                                           # comes off, shakes his head
        v = ease(span(t, PEEL, PEEL + 0.9))
        x, feet, u, tilt = mix(160, AT_GLASS[0], v), FEET + 2 * (1 - v), mix(15.8, AT_GLASS[2], ease_out(v)), -0.02
        yaw = 0.42 * math.sin((t - PEEL - 0.15) * 17) * (span(t, PEEL + 0.1, PEEL + 0.3) - span(t, 10.8, 11.1)) - 0.10 * v
        squash = 0.20 * (1 - ease_out(span(t, PEEL, PEEL + 0.25)))
        rise = ease(span(t, 11.0, 11.4))
        arms, look = ((0.3 * rise, mix(2.8 * (1 - v) - 0.6 * v, 2.6, rise)), (0, mix(2.8, -0.6, v))), (0, 0)
        u, tilt, arms = knock(t, u, tilt, arms)
    return x, feet, u, tilt, yaw, squash, arms, look, lift, legs


def knock(t, u, tilt, arms):
    """The left hand swings out, hits the pane and springs back; his body goes with it."""
    swing = max(0.0, *(1 - abs(t - at + 0.15) / 0.13 for at in KNOCKS))
    hit = max(0.0, *(1 - abs(t - at - 0.02) / 0.12 for at in KNOCKS))
    (out, up), other = arms
    return u - 0.15 * swing + 0.5 * hit, tilt + 0.02 * swing - 0.03 * hit, (
        (out + 0.7 * swing - 0.7 * hit, up + 1.3 * swing - 0.5 * hit), other)


def trot(phase):
    return tuple(1.1 * max(0.0, math.sin((phase + p) * math.tau)) for p in (0, 0.5, 0.25, 0.75))


def reach(t, x, feet, u):
    """The right arm that puts his hand on the spot he writes at."""
    spot = finger(t)
    out = (spot[0] - x) / u - 7.4
    return clamp(out, 0, 3.2), clamp(5 - (spot[1] - (feet - 10 * u)) / u, -2, 6)


def eyes(t):
    if BUMP <= t < BUMP + 0.9:
        return "dizzy"
    if BUMP + 0.9 <= t < PEEL + 0.2 or BREATH + 0.3 < t < BREATH + 1.0:
        return "closed"
    if HOPE + 0.35 < t < BACK - 0.3:
        return "wide"
    if BACK + 0.8 < t < RUN - 0.3:
        return "happy"
    return "open"


def blink(t):
    return max(clamp(1 - abs(t - at) / 0.09) for at in (1.35, 2.85, 6.1, 11.15))


def paint_clawd(image, t, jolt):
    x, feet, u, tilt, yaw, squash, arms, look, lift, legs = pose(t)
    if finger(t):
        arms = (arms[0], reach(t, x, feet, u))
    breath = 0.010 * math.sin(t * 3)
    haaa = ease(span(t, BREATH + 0.25, BREATH + 0.45)) * (1 - ease(span(t, BREATH + 0.95, BREATH + 1.15)))
    body = Turned(x, feet, u, tilt=tilt, yaw=yaw, squash=squash + breath, arms=arms, look=look, lift=lift, legs=legs,
                  eyes=eyes(t), blink=blink(t), mouth=1.15 * haaa)
    near = clamp((u - 6) / 9)                                            # 0 at the back of the room, 1 at the glass
    if feet < 240:
        shadow(image, x, feet + 1, 6.4 * u, 0.9 * u, 0.7 - lift / 60)
    settle(body.layer)
    dark = mix(0.94, 1.0, near)
    body.layer.shade(tuple(round(c * dark) for c in (255, 250, 240)), tuple(round(c * dark) for c in (214, 202, 204)))
    for lamp in (90, 160, 230):                                               # the letters shine on his head
        spill(body.layer, lamp, 104, 86, (255, 214, 150), (0.42 + 0.3 * jolt) * near)
    if near < 0.5:
        spill(body.layer, x + 8 * u, feet - 9 * u, 11 * u, (255, 196, 130), 0.7)          # the lamp by the sofa
    body.layer.rim(0, 1.8, (255, 232, 180), 0.85 * near + 0.1, 0.8)
    body.layer.rim(-1, 0, (255, 186, 116), 0.55, 0.9)
    body.layer.rim(1, 0, (120, 170, 255), 0.55, 0.9)
    body.onto(image, blur=0.7 * (1 - near) if near < 0.8 else 0)


def draw(t, length):
    dx, dy, jolt = tremble(t)
    image = room()
    paint_clawd(image, t, jolt)
    fog(image, t)
    print_of_face(image, t)
    rings(image, t)
    add(image, reflections())
    if dx or dy:
        still_there = image.copy()                                          # fills the edge that comes free
        still_there.paste(image, (dx, dy))
        image = still_there
    words(image, t, jolt)
    return image
