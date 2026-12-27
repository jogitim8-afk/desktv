"""An old travelling theatre: Clawd juggles brackets of glowing glass on a balance board. He throws them
all out of sight, takes his bow too early, and they come back. One flower lands beside him."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ..stage import (H, W, Layer, Light, clamp, ease, ease_out, glow, gradient, grain, mix, noise, put,
                     shadow, span, still)
from ._kit_c import Camera, Turned, add, hop, onto_big, settle, spill, track

LENGTH = 14.0
STAGE, FLOOR, LIP = 178, 206, 222         # back of the boards, where he plays, front edge
BALL, U = 15, 6.0                         # the ball under his board, one block of Clawd
DECK = FLOOR - 2 * BALL - 5               # top of the board when it lies level
PULL = 700.0                              # gravity, pixels per second per second

BEAT, HOLD = 0.27, 0.30                   # a throw every BEAT; how long a hand holds on
LAST = 16                                 # throws LAST .. LAST + 4 go up out of sight
BOW, LOOK_UP, BONK, SLIP, PLOP = 5.5, 6.9, 7.6, 8.2, 8.53
CLOSE, FLOWER, SEEN = 9.4, 10.9, 11.62    # close-up, a flower is thrown, it lies still

GOLD, ICE, ROSE = (255, 190, 64), (150, 226, 255), (255, 104, 190)
ITEMS = (("{", GOLD), ("(", ICE), ("[", ROSE), ("}", GOLD), (")", ICE))
JOINS = {3: -1, 4: 1}                     # these two are thrown in from the wings (side)
RESTS = {1: (96, 7.95), 2: (244, 8.1), 3: (62, 8.3), 4: (270, 8.4)}    # x and moment they land
CREAM, NAVY = (250, 236, 206), (44, 62, 122)


# -- the theatre, painted once ------------------------------------------------------

def velvet(width, height, seed, loose=1.0):
    """Hanging folds: a light ridge and a deep valley each, wandering a little on the way down."""
    rng = random.Random(seed)
    row = Image.new("RGB", (width + 120, 1))
    x = 0
    while x < row.width:
        fold, tone = rng.randint(17, 40), rng.uniform(0.8, 1.1)
        for i in range(min(fold, row.width - x)):
            v = i / fold
            ridge = math.sin(math.pi * v) ** 1.5 * (1 - 0.45 * v) * tone
            sheen = max(0.0, 1 - abs(v - 0.30) / 0.13) * 0.42 * tone
            row.putpixel((x + i, 0), mix(mix((7, 26, 42), (38, 122, 142), ridge), (136, 214, 216), sheen))
        x += fold
    out = Image.new("RGB", (width, height))
    for y in range(0, height, 4):
        v = y / height
        shift = 40 + loose * (9 * math.sin(v * 3.1 + seed) + 5 * math.sin(v * 7.3 + seed * 2))
        spread = loose * 14 * math.sin(v * 2.2 + 1)
        out.paste(row.resize((width, 4), Image.BILINEAR, (shift - spread, 0, shift + width + spread, 1)), (0, y))
    return out.filter(ImageFilter.GaussianBlur(1))


@still
def theatre():
    big = velvet(W * 2, H * 2, 4)
    fall = gradient([(0, (70, 70, 90)), (0.24, (190, 190, 200)), (0.6, (235, 235, 240)), (0.74, (255, 236, 214)),
                     (1, (255, 236, 214))], W * 2, H * 2)
    big = ImageChops.multiply(big, fall)
    hem = Layer((0, STAGE - 12, W, STAGE + 6), 4)                       # gold braid along the hem
    hem.rect(0, STAGE - 9, W, STAGE - 7, (206, 158, 84))
    hem.rect(0, STAGE - 7, W, STAGE - 6, (118, 82, 48))
    for x in range(0, W, 3):
        hem.line([(x, STAGE - 6), (x + 0.5, STAGE - 1)], (190, 142, 74) if x % 2 else (136, 96, 54), 1.1)
    onto_big(hem, big, blur=0.3)
    big.paste(boards(), (0, STAGE * 2))
    for i in range(6):
        swag(big, -16 + i * 59, 45 + i * 59, 33 + (i % 2) * 5)
    pillar(big, 6, 1)
    pillar(big, 314, -1)
    return big


def boards():
    """The stage: planks that run towards us, worn pale where everybody stands."""
    high = H - STAGE
    big = gradient([(0, (70, 50, 48)), (0.3, (122, 86, 66)), (0.7, (146, 102, 74)), (1, (12, 14, 26))], W * 2, high * 2)
    rng, sheet = random.Random(2), Layer((0, STAGE, W, H), 4)
    for i in range(-15, 16):
        tone = rng.uniform(-1, 0.9)
        a0, a1 = 160 + i * 15, 160 + (i + 1) * 15
        b0, b1 = 160 + i * 25, 160 + (i + 1) * 25
        colour = (28, 14, 16, round(-80 * tone)) if tone < 0 else (255, 206, 150, round(34 * tone))
        sheet.poly([(a0, STAGE), (a1, STAGE), (b1, LIP), (b0, LIP)], colour)
    planks = sheet.image.reduce(2)
    big.paste(planks, (0, 0), planks)
    lines = Layer((0, STAGE, W, H), 4)
    for i in range(-15, 16):
        a, b = 160 + i * 15, 160 + i * 25
        lines.line([(a, STAGE), (b, LIP)], (38, 24, 26), 0.8)
        lines.line([(a + 0.9, STAGE), (b + 1.3, LIP)], (196, 150, 112, 120), 0.4)
        for _ in range(5):                                                # grain
            v, w = rng.random(), rng.random()
            x0, x1 = mix(a, a + 15, w), mix(b, b + 25, w)
            lines.line([(mix(x0, x1, v), mix(STAGE, LIP, v)), (mix(x0, x1, min(1, v + 0.3)), mix(STAGE, LIP, min(1, v + 0.3)))],
                       (74, 48, 42, 150), 0.4)
        v = rng.uniform(0.2, 0.9)                                         # a joint with two nails
        y, x0, x1 = mix(STAGE, LIP, v), mix(a, b, v), mix(a + 15, b + 25, v)
        lines.line([(x0, y), (x1, y)], (38, 24, 26), 0.7)
        for x in (mix(x0, x1, 0.25), mix(x0, x1, 0.75)):
            lines.ellipse(x, y + 1.8, 0.8, 0.6, (40, 30, 34))
            lines.ellipse(x - 0.2, y + 1.6, 0.3, 0.3, (220, 200, 180))
    for _ in range(70):                                                   # scuffs of many shows
        x, y = rng.gauss(160, 60), rng.uniform(STAGE + 8, LIP - 2)
        lines.line([(x, y), (x + rng.uniform(-9, 9), y + rng.uniform(-2, 2))], (212, 172, 132, 70), 0.5)
    lines.poly([(156, 208), (164, 208), (161, 212), (165, 216), (155, 212)], (230, 226, 210, 90))       # old tape
    lines.rect(0, LIP, W, LIP + 7, (150, 106, 60))                          # carved and gilded edge
    lines.rect(0, LIP, W, LIP + 1.4, (240, 196, 120))
    lines.rect(0, LIP + 5.4, W, LIP + 7, (84, 56, 42))
    for x in range(4, W, 9):
        lines.ellipse(x, LIP + 3.4, 2.6, 1.7, (214, 166, 92))
        lines.ellipse(x - 0.5, LIP + 2.9, 1.2, 0.7, (255, 226, 160))
    flat = lines.image.reduce(2)
    big.paste(flat, (0, 0), flat)
    return big


def swag(big, x0, x1, drop):
    """One scallop of the valance, with curved folds, a gold fringe and a tassel."""
    def sag(v, depth):
        return mix(x0, x1, v), -4 + depth * (1 - (2 * v - 1) ** 2) ** 0.8 + 4
    sheet = Layer((x0 - 8, -4, x1 + 8, drop + 34), 4)
    steps, folds = 24, 22
    for i in range(folds, 0, -1):
        depth = drop * i / folds
        fold = 0.5 + 0.5 * math.sin(i * 1.45)
        colour = mix(mix((8, 28, 46), (32, 104, 126), fold), (120, 196, 204), max(0, fold - 0.8) * 1.6)
        sheet.poly([sag(k / steps, depth) for k in range(steps + 1)], colour)
    edge = [sag(k / 40, drop) for k in range(41)]
    for x, y in edge:
        sheet.line([(x, y), (x + 0.3, y + 5)], (150, 106, 56), 1.3)
    for x, y in edge[::2]:
        sheet.line([(x, y), (x + 0.3, y + 4.6)], (236, 186, 104), 0.7)
    sheet.line(edge, (244, 202, 126), 1.8)
    sheet.line([(x, y + 1.1) for x, y in edge], (132, 92, 52), 0.7)
    sheet.line([(x1, 0), (x1, drop * 0.42)], (232, 184, 104), 1.6)            # the tassel
    sheet.ellipse(x1, drop * 0.42 + 2, 3, 3, (240, 194, 114))
    for i in range(-3, 4):
        sheet.line([(x1 + i * 0.6, drop * 0.42 + 4), (x1 + i * 1.1, drop * 0.42 + 16)],
                   mix((140, 98, 54), (250, 208, 128), 0.5 + 0.5 * math.cos(i)), 1.1)
    onto_big(sheet, big)


def pillar(big, x, light):
    """A gilded, fluted pillar of the frame, close to us."""
    half = 17
    sheet = Layer((x - 30, 0, x + 30, H), 4)
    for i in range(int(half * 8)):
        v = i / (half * 8) * 2 - 1
        body = (1 - v * v) ** 0.5
        flute = 0.5 + 0.5 * math.sin(v * 21)
        lit = clamp(0.16 + 0.62 * body * (0.45 + 0.55 * flute) + 0.3 * v * light)
        colour = mix((58, 36, 38), (238, 186, 104), lit)
        px = x + v * half
        sheet.rect(px, 0, px + 0.3, H, colour)
    for y, high, wide in ((56, 5, 21), (62, 3, 19), (176, 4, 20), (181, 9, 23), (191, 60, 26)):
        for i in range(int(wide * 4)):
            v = i / (wide * 4) * 2 - 1
            lit = clamp(0.2 + 0.7 * (1 - v * v) ** 0.5 * (0.7 + 0.3 * v * light))
            sheet.rect(x + v * wide, y, x + v * wide + 0.6, y + high, mix((58, 36, 38), (244, 194, 112), lit))
        sheet.rect(x - wide, y, x + wide, y + 0.8, (255, 224, 156))
        sheet.rect(x - wide, y + high - 1, x + wide, y + high, (74, 48, 40))
    for side in (-1, 1):                                                       # carved scrolls
        for r in (8, 5.4, 2.6):
            sheet.ring(x + side * 13, 46, r, r, mix((150, 104, 60), (255, 218, 144), 1 - r / 9), 1.8)
    onto_big(sheet, big, blur=0.5)


@still
def shells():
    """Tin hoods of the footlights, seen from behind, at twice the size."""
    sheet = Layer((0, 208, W, H + 4), 4)
    for x in range(22, W, 46):
        for i in range(9):                                                     # scalloped like a shell
            a = math.pi * (1 + (i + 0.5) / 9)
            tip = (x + math.cos(a) * 13, 236 + math.sin(a) * 16)
            sheet.poly([(x - 2, 240), (x + 2, 240), (tip[0] + 2.6, tip[1]), (tip[0], tip[1] - 1.8), (tip[0] - 2.6, tip[1])],
                       (54, 44, 52) if i % 2 else (72, 58, 62))
            sheet.line([(tip[0] - 2, tip[1] - 0.6), (tip[0], tip[1] - 1.8), (tip[0] + 2, tip[1] - 0.6)], (255, 214, 140), 0.8)
        sheet.rect(x - 5, 236, x + 5, 246, (44, 36, 46), 1.5)
    sheet.rect(0, 238, W, 246, (16, 14, 24))
    return sheet.image.reduce(2)


# -- glass brackets -----------------------------------------------------------------------

def outline(kind):
    """The middle line of a bracket, 2 high; closing ones are the mirror image."""
    if kind in "()":
        points = [(0.42 - 0.62 * math.cos(a), math.sin(a)) for a in (i / 8 * 1.18 for i in range(-8, 9))]
        points = [(x, y / math.sin(1.18)) for x, y in points]
    elif kind in "[]":
        points = [(0.42, -1), (-0.22, -1), (-0.22, 1), (0.42, 1)]
    else:
        half = [(0.45, -1), (0.18, -0.97), (0.04, -0.82), (0.02, -0.5), (0.0, -0.24), (-0.12, -0.07), (-0.36, 0)]
        points = half + [(x, -y) for x, y in half[-2::-1]]
    return points if kind in "([{" else [(-x, y) for x, y in points]


@functools.lru_cache(maxsize=400)
def bracket(kind, colour, turn, size, bright):
    """Glass tube with a glowing thread inside. turn: 1/48 of a circle, bright: 0..8."""
    a, on = turn / 48 * math.tau, bright / 8
    c, s = math.cos(a) * size, math.sin(a) * size
    line = [(x * c - y * s, x * s + y * c) for x, y in outline(kind)]
    half = size * 1.25 + 3
    sheet = Layer((-half, -half, half, half), 4)
    glass = mix((90, 104, 128), colour, 0.25 + 0.75 * on)
    sheet.line(line, mix((24, 26, 48), glass, 0.55), size * 0.46)
    sheet.line(line, glass, size * 0.36)
    sheet.line(line, mix(glass, (255, 255, 255), 0.25 + 0.6 * on), size * 0.15)
    shine = [(x - size * 0.09, y - size * 0.10) for x, y in line]
    sheet.line(shine, (255, 255, 255), size * 0.05)
    return sheet.flat()


def show(image, camera, i, x, y, angle, bright=1.0, size=12.5):
    kind, colour = ITEMS[i]
    px, py = camera.at(x, y)
    if not -40 < py < H + 40:
        return
    glow(image, px, py, 34 * camera.zoom, colour, 0.62 * bright)
    sprite = bracket(kind, colour, round(angle / math.tau * 48) % 48, round(size * camera.zoom, 1), round(clamp(bright) * 8))
    put(image, sprite, px - sprite.width / 2, py - sprite.height / 2)


# -- who is where, when -----------------------------------------------------------------------

def roll(t):
    """x of the ball: to and fro under the board, and away when he slips."""
    x = 158 + 19 * math.sin(t * 1.9) + 5 * math.sin(t * 4.1 + 1)
    if t > SLIP - 0.1:
        x += 330 * (t - SLIP + 0.1) ** 1.7
    return x


def board(t):
    """(x, y, tilt) of the middle of the board: the side away from the ball sinks."""
    t = min(t, SLIP)
    x = 158 + 5 * math.sin(t * 1.9 - 0.5)
    tilt = -0.0052 * (roll(min(t, SLIP - 0.1)) - x) + 0.025 * noise(t * 2, 7)
    if t > BONK:
        tilt += 0.13 * math.sin((t - BONK) * 13) * span(t, BONK, SLIP)
    return x, DECK - math.tan(tilt) * (roll(min(t, SLIP - 0.1)) - x), tilt


def hand(side, t):
    """Where that hand is while he juggles: scoops outside, throws inside. In blocks."""
    cycle = 2 * BEAT
    since = (t - (BEAT if side > 0 else 0)) % cycle                         # since its last throw
    if since < cycle - HOLD:                                                # up and out to the catch
        u = ease(since / (cycle - HOLD))
        return mix(0.0, 1.3, u), mix(2.6, 0.6, u)
    u = (since - cycle + HOLD) / HOLD
    return 1.3 * math.cos(u * math.pi / 2), 0.6 - 1.8 * math.sin(u * math.pi) ** 1.2 + 2.0 * u ** 3


def palm(side, t):
    """The same as a spot on the stage, just above the hand."""
    out, up = hand(side, t)
    x, y, tilt = board(t)
    across, high = side * (7.2 + out) * U, (5 + up) * U + 7
    return x + across + high * tilt, y - high + across * tilt


def flight(t, start, end, a, b):
    """On a throw from a to b: gravity decides how high it has to go."""
    u, long = (t - start) / (end - start), end - start
    speed = (b[1] - a[1]) / long - PULL * long / 2
    return mix(a[0], b[0], u), a[1] + speed * (t - start) + PULL * (t - start) ** 2 / 2


def juggled(i, t):
    """(x, y, angle) of bracket i until its last throw comes down; None while it is not there."""
    joined = i + 5 * (2 if i in JOINS else 0)                               # its first throw from a hand
    k = i + 5 * math.floor((t / BEAT - i) / 5)
    start, end, side = k * BEAT, (k + 5) * BEAT - HOLD, 1 if k % 2 else -1
    if i in JOINS and k < joined - 5:
        return None
    if i in JOINS and k == joined - 5:                                       # comes in from the wings
        start = end - 0.95
        if t < start:
            return None
        if t < end:
            spot = flight(t, start, end, (160 + JOINS[i] * 200, 120), palm(-side, end))
            return *spot, spin(i, t)
    if k >= LAST:
        start, side = (LAST + (i - LAST) % 5) * BEAT, 1 if (LAST + (i - LAST) % 5) % 2 else -1
        x, end = RESTS.get(i, (board(BONK)[0], BONK))
        y = FLOOR + 4 if i in RESTS else DECK - 10 * U - 5
        if t >= end:
            return None
        return *flight(t, start, end, palm(side, start), (x, y)), spin(i, t)
    if t < end:
        return *flight(t, start, end, palm(side, start), palm(-side, end)), spin(i, t)
    return *palm(-side, t), spin(i, t)


def spin(i, t):
    return t * (5.4 if i % 2 else -4.6) + i


def lying(i, t):
    """After the crash: it hops a few times and comes to rest on its side."""
    x, start = RESTS[i]
    since, side = t - start, -1 if x < 160 else 1
    y, at, long = 0.0, 0.0, 0.34
    for _ in range(4):
        y += 170 * long * long * hop(since, at, at + long)
        at, long = at + long, long * 0.6
    settle = ease_out(since / 0.8)
    final = math.pi / 2 * side + 0.22 * (i - 2.5)
    return x + side * 18 * settle, FLOOR + 6 + i - y, mix(spin(i, start) % math.tau, final, settle)


# -- Clawd ------------------------------------------------------------------------------------

WIDE, BOTH_UP, REST = ((0.9, 1.0), (0.9, 1.0)), ((0.3, 5.2), (0.3, 5.2)), ((0.0, -0.8), (0.0, -0.8))
# moment: (tilt, squash, arms, look)
ACTS = [
    (BOW - 0.4, (0, 0.10, REST, (0, -0.9))),
    (BOW + 0.72, (0, -0.06, BOTH_UP, (0, 0))),                                 # ta-daa
    (6.45, (0.05, 0.16, WIDE, (0, 0.5))),                                       # and a bow
    (LOOK_UP, (0, 0.0, WIDE, (0, 0))),
    (LOOK_UP + 0.25, (-0.05, -0.03, REST, (0.1, -1))),
    (BONK, (0, 0.34, ((1.0, 0.4), (1.0, 0.4)), (0, 0.4))),
    (BONK + 0.25, (0, 0.04, WIDE, (0, 0))),
    (SLIP + 0.2, (-0.2, -0.10, BOTH_UP, (0, 0.4))),
    (PLOP, (0, 0.30, ((0.9, 1.4), (0.9, 1.4)), (0, 0))),
    (PLOP + 0.35, (0, 0.03, ((0, -1.2), (0, -1.2)), (0, 0))),
    (10.35, (0, 0.03, ((0, -1.2), (0, -1.2)), (-0.9, 0.1))),
    (10.8, (0, 0.03, ((0, -1.2), (0, -1.2)), (0.9, -0.2))),
    (SEEN - 0.1, (0.02, 0.03, ((0, -1.2), (0, -1.2)), (0.9, 0.7))),
    (12.6, (0.0, -0.03, ((0, -1.0), (0.5, -1.2)), (0, 0))),
    (13.3, (-0.05, 0.05, ((0.2, 0.6), (0.4, 0.6)), (0, 0))),
]


def eyes(t):
    if BOW < t < LOOK_UP or 2.9 < t < 4.1 or t > 12.55:
        return "happy"
    if BONK <= t < SLIP - 0.1:
        return "dizzy"
    if LOOK_UP + 0.25 < t < BONK or SLIP - 0.1 <= t < PLOP:
        return "wide"
    return "closed" if PLOP <= t < 8.95 else "open"


def blink(t):
    return max(clamp(1 - abs(t - at) / 0.09) for at in (0.7, 2.2, 9.75, 10.0, 11.95))


def actor(t, camera):
    tilt, squash, arms, look = track(t, ACTS, 0.28)
    x, foot, lean = board(t)
    yaw, legs = 0.0, (0, 0, 0, 0)
    if t < BOW - 0.3:
        arms = (hand(-1, t), hand(1, t))
        high = 1 if t < LAST * BEAT else 1.6                                 # puts his back into the last ones
        squash = high * (0.035 * math.sin(t / BEAT * math.tau) + (0.02 if high > 1 else 0))
        proud = ease(span(t, 2.7, 3.0)) * (1 - ease(span(t, 4.0, 4.3)))
        look = (0.6 * math.sin(t / BEAT * math.pi) * (1 - proud), -0.9 * (1 - proud))
        yaw = 0.16 * math.sin(t / BEAT * math.pi / 2)
    tilt += lean * (1 - ease(span(t, SLIP, PLOP)))
    if BOW < t < BOW + 0.7:                                                    # a pirouette on the board
        yaw = math.tau * ease(span(t, BOW, BOW + 0.7))
        legs = (0, 0.8, 0.8, 0)
    if t > SLIP:
        foot += min(1, ((t - SLIP) / (PLOP - SLIP)) ** 2) * (FLOOR - foot)
        x += 5 * span(t, SLIP, PLOP)
        legs = tuple(1.2 * (t < PLOP) * max(0, math.sin(t * 40 + i * 2)) for i in range(4))
    if t > SEEN:
        yaw = 0.42 * ease(span(t, SEEN, SEEN + 0.3)) * (1 - ease(span(t, 12.4, 12.7)))
    middle = 6 * U * (1 - squash)                                               # he turns round his feet
    gx, gy = camera.at(x + math.sin(tilt) * middle, foot + (1 - math.cos(tilt)) * middle)
    sit = ease(span(t, PLOP - 0.05, PLOP + 0.05))
    body = Turned(gx, gy, U * camera.zoom, squash=squash, tilt=tilt, yaw=yaw, look=look, eyes=eyes(t),
                  blink=blink(t), arms=arms, legs=legs, crouch=sit)
    return body, x, foot


def paint_actor(image, body, camera, t, lights):
    """Lit by the spot from the left, the footlights below and every bracket close to him."""
    settle(body.layer)
    body.layer.shade((255, 255, 246), (212, 202, 196))
    z = camera.zoom
    head = body.at(3, 1)
    spill(body.layer, *head, 60 * z, (255, 240, 200), 0.16)
    for x, y, colour, bright in lights:
        px, py = camera.at(x, y)
        if math.hypot(px - body.x, py - head[1]) < 95 * z:
            spill(body.layer, px, py, 54 * z, colour, 0.75 * bright)
    body.layer.rim(1.3, 1.0, (255, 244, 214), 0.8, 0.5)
    body.layer.rim(0, -1.4, (255, 184, 96), 0.55, 0.7)
    body.onto(image)


def crown(image, body, camera, t):
    """The bracket on his head: the tube blinks like an old sign before it burns steadily again."""
    x, y = body.at(6.4, -0.1)
    since = t - BONK
    jolt = 0.35 * math.exp(-5 * since) * math.sin(since * 22) + 0.09
    if t > 12.6:
        bright = 1.0
    elif t > PLOP:
        bright = 0.32 + 0.5 * (noise(t * 7, 3) > 0.35)
    else:
        bright = 0.8
    size = 12.5 * camera.zoom
    kind, colour = ITEMS[0]
    glow(image, x, y - size * 0.3, 40 * camera.zoom, colour, 0.7 * bright)
    turn = round((math.pi / 2 + jolt + body.tilt) / math.tau * 48) % 48
    sprite = bracket(kind, colour, turn, round(size, 1), round(bright * 8))
    put(image, sprite, x - sprite.width / 2, y - size * 0.42 - sprite.height / 2)


@functools.lru_cache(maxsize=48)
def ball_skin(turn, radius):
    """Stripes and stars, turned by 1/48 of a circle; the light is put on afterwards."""
    r, a0 = radius, turn / 48 * math.tau
    sheet = Layer((-r - 1, -r - 1, r + 1, r + 1), 4)
    sheet.ellipse(0, 0, r, r, CREAM)
    for i in range(0, 10, 2):
        a, b = a0 + i / 10 * math.tau, a0 + (i + 1) / 10 * math.tau
        arc = [(math.cos(mix(a, b, k / 6)) * r, math.sin(mix(a, b, k / 6)) * r) for k in range(7)]
        sheet.poly([(0, 0), *arc], NAVY if i % 4 else (206, 158, 74))
    sheet.ellipse(0, 0, r * 0.46, r * 0.46, CREAM)
    star = [(math.cos(a0 + k * math.pi / 5) * r * (0.36 if k % 2 else 0.15),
             math.sin(a0 + k * math.pi / 5) * r * (0.36 if k % 2 else 0.15)) for k in range(10)]
    sheet.poly(star, NAVY)
    sheet.ring(0, 0, r, r, (120, 92, 70), r * 0.05)
    flat = sheet.flat()
    shade = gradient([(0, (255, 250, 236)), (0.45, (232, 220, 220)), (0.8, (120, 104, 138)), (1, (176, 122, 96))], *flat.size)
    lit = ImageChops.multiply(flat.convert("RGB"), shade)
    glow(lit, flat.width * 0.34, flat.height * 0.26, r * 0.62, (120, 116, 104), 1)
    lit.putalpha(flat.getchannel("A"))
    return lit


def ball(image, t, camera):
    x = roll(t)
    if x > W + 40:
        return
    shadow(image, *camera.at(x + 6, FLOOR), 22 * camera.zoom, 5 * camera.zoom, 0.8)
    sprite = ball_skin(round((x - 160) / BALL / math.tau * 48) % 48, round(BALL * camera.zoom))
    px, py = camera.at(x, FLOOR - BALL)
    put(image, sprite, px - sprite.width / 2, py - sprite.height / 2)


def plank(image, t, camera):
    """The balance board; when he slips it flips up on the left and clatters down behind him."""
    x, y, tilt = board(t)
    if t > SLIP:
        since = t - SLIP
        x -= 44 * ease_out(since / 0.6)
        y = mix(y, FLOOR - 7, min(1, (since / 0.34) ** 2)) - 26 * hop(since, 0, 0.6)
        tilt += (math.tau - 0.05 - tilt) * ease(since / 0.6) + 0.10 * math.exp(-4 * since) * math.sin(since * 30)
    c, s = math.cos(tilt), math.sin(tilt)
    y = min(y, FLOOR - 4 - 46 * abs(s)) if t > SLIP else y                       # never through the stage
    shadow(image, *camera.at(x, FLOOR), 44 * camera.zoom, 5 * camera.zoom, 0.55)

    def p(across, down):
        return camera.at(x + across * c - down * s, y + across * s + down * c)

    sheet = Layer((*camera.at(x - 52, y - 52), *camera.at(x + 52, y + 52)), 3)
    sheet.poly([p(-46, 0), p(46, 0), p(46, 5), p(-46, 5)], (176, 118, 78))
    sheet.poly([p(-46, 0), p(46, 0), p(46, 1.2), p(-46, 1.2)], (250, 204, 146))
    sheet.poly([p(-46, 3.9), p(46, 3.9), p(46, 5), p(-46, 5)], (96, 58, 48))
    for side in (-1, 1):                                                        # painted ends
        sheet.poly([p(side * 46, 0), p(side * 38, 0), p(side * 38, 5), p(side * 46, 5)], NAVY)
        sheet.poly([p(side * 37, 0), p(side * 35.4, 0), p(side * 35.4, 5), p(side * 37, 5)], CREAM)
        sheet.poly([p(side * 46, 0), p(side * 38, 0), p(side * 38, 0.9), p(side * 46, 0.9)], (150, 172, 232))
    sheet.onto(image)


# -- light and air --------------------------------------------------------------------------------

def cone(image, x, camera, t, power):
    """The spotlight, from high on the left, with dust that drifts through it."""
    half = Image.new("L", (W // 2, H // 2))
    d = ImageDraw.Draw(half)
    top = camera.at(x - 116, -70)
    for wide, bright in ((44, 34), (38, 46), (30, 58)):
        a, b = camera.at(x - wide, FLOOR + 3), camera.at(x + wide, FLOOR + 3)
        d.polygon([(top[0] / 2 - 3, top[1] / 2), (top[0] / 2 + 3, top[1] / 2), (b[0] / 2, b[1] / 2), (a[0] / 2, a[1] / 2)],
                  round(bright * power))
    soft = half.filter(ImageFilter.GaussianBlur(2)).resize((W, H), Image.BILINEAR)
    beam = Image.merge("RGB", [soft, soft.point([round(i * 0.93) for i in range(256)]),
                               soft.point([round(i * 0.78) for i in range(256)])])
    add(image, beam)
    rng = random.Random(6)
    for i in range(26):
        v = rng.random()
        y = (rng.uniform(0, 200) + t * rng.uniform(2, 6)) % 200
        mid = mix(x - 116, x, (y + 70) / (FLOOR + 70))
        px, py = camera.at(mid + (v * 2 - 1) * 40 * (y + 70) / 276 + 5 * noise(t * 0.4, i), y)
        glow(image, px, py, 2.4 * camera.zoom, (255, 240, 206), power * (0.35 + 0.35 * math.sin(t * 1.4 + i * 2)), power=1.2)


def cast(image, body, camera):
    """His shadow on the curtain, low and to the right."""
    mask = body.layer.flat().getchannel("A").resize((body.layer.w // 3, body.layer.h // 3), Image.BILINEAR)
    mask = mask.filter(ImageFilter.GaussianBlur(1.6)).resize((body.layer.w, body.layer.h), Image.BILINEAR)
    mask = mask.point([round(i * 0.75) for i in range(256)])
    limit = round(camera.at(0, STAGE)[1]) - body.layer.y - round(8 * camera.zoom)
    if limit > 0:
        mask = mask.crop((0, 0, mask.width, min(mask.height, limit)))
        image.paste((3, 12, 24), (body.layer.x + round(30 * camera.zoom), body.layer.y + round(8 * camera.zoom)), mask)


def footlights(image, camera, t, hush):
    """In front of everything; in the close-up they are out of focus."""
    x, y = camera.at(0, 208)
    for i, lamp in enumerate(range(22, W, 46)):
        px, py = camera.at(lamp, 224)
        glow(image, px, py, 34 * camera.zoom, (255, 176, 86), (0.62 + 0.05 * noise(t * 6, i)) * (1 - 0.35 * hush), 20 * camera.zoom)
    row = shells()
    if camera.zoom == 1:
        row = row.reduce(2)
    else:
        row = row.reduce(2).filter(ImageFilter.GaussianBlur(1.3)).resize(
            (round(W * camera.zoom), round(36 * camera.zoom)), Image.BILINEAR)
        y += 12
    put(image, row, x, y)


# -- the flower --------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=64)
def rose(turn, size):
    """A pale rose on its stem, turned by 1/48 of a circle; size is the radius of the bloom."""
    a = turn / 48 * math.tau
    c, s = math.cos(a) * size, math.sin(a) * size
    half = size * 5
    sheet = Layer((-half, -half, half, half), 4)

    def p(x, y):
        return x * c - y * s, x * s + y * c

    sheet.line([p(0, 0.6), p(0.12, 2.2), p(-0.05, 4.4)], (52, 104, 70), size * 0.24)
    sheet.line([p(0.03, 0.8), p(0.16, 2.2), p(0, 4.2)], (116, 172, 110), size * 0.08)
    for side, y in ((1, 2.0), (-1, 2.9)):
        sheet.poly([p(0.05, y), p(side * 0.6, y - 0.75), p(side * 1.5, y - 0.8), p(side * 0.95, y - 0.05)], (74, 138, 86))
        sheet.line([p(0.05, y), p(side * 1.3, y - 0.65)], (150, 200, 132), size * 0.06)
    for i in range(5):
        b = i / 5 * math.tau + 0.3
        x, y = p(math.cos(b) * 0.42, math.sin(b) * 0.38)
        sheet.ellipse(x, y, size * 0.66, size * 0.62, mix((214, 116, 148), (255, 200, 212), 0.3 + 0.35 * (i % 2)))
    for i, r in enumerate((0.74, 0.56, 0.38, 0.2)):
        x, y = p(0.06 * (i % 2), -0.05 * i)
        sheet.ellipse(x, y, size * r, size * r * 0.94, mix((246, 170, 188), (255, 226, 226), 0.8 - i * 0.2))
        sheet.ring(x, y, size * r, size * r * 0.94, (206, 108, 140), size * 0.09, i * 100, i * 100 + 190)
    return sheet.flat()


def flower(image, t, camera):
    """Thrown from the stalls: large and close at first, then it lies beside him."""
    if t < FLOWER:
        return
    u = (t - FLOWER) / (SEEN - 0.25 - FLOWER)
    floor = FLOOR + 7
    if u < 1:
        x, y = mix(262, 208, u), mix(262, floor, u) - 88 * 4 * u * (1 - u) * 0.9
        turn, size = -2.4 + u * 6.8, mix(11, 5.4, ease_out(u))
    else:
        after = t - (SEEN - 0.25)
        x, y = 208 + 9 * ease_out(after / 0.35), floor - 8 * hop(after, 0, 0.22) - 2.5 * hop(after, 0.22, 0.34)
        turn, size = 4.4 + 0.5 * ease_out(after / 0.35), 5.4
        shadow(image, *camera.at(x + 9, floor + 4), 19 * camera.zoom, 3 * camera.zoom, 0.6)
    px, py = camera.at(x, y)
    sprite = rose(round(turn / math.tau * 48) % 48, round(size * camera.zoom))
    put(image, sprite, px - sprite.width / 2, py - sprite.height / 2)
    petals(image, t, camera)


def petals(image, t, camera):
    """A few petals came loose on the way and rock down after it."""
    sheet = Layer((0, 0, W, H), 2)
    for i, (x, y, late) in enumerate(((226, 130, 0.0), (238, 112, 0.2), (214, 104, 0.45), (246, 140, 0.6))):
        since = t - SEEN + 0.5 - late
        floor = FLOOR + 3 + i * 3
        y += since * 30
        if since > 0:
            swing = math.sin(since * 3.4 + i) * (y < floor)
            px, py = camera.at(x + 9 * swing, min(y, floor) - 3 * abs(swing))
            r, a = 3.0 * camera.zoom * clamp(since * 5), swing * 0.7 + i
            c, s = math.cos(a) * r, math.sin(a) * r * 0.6
            sheet.poly([(px - c, py - s), (px + s * 0.8, py - r * 0.5), (px + c, py + s), (px - s * 0.8, py + r * 0.5)],
                       (252, 190, 204))
            sheet.line([(px - c * 0.6, py - s * 0.6), (px + c * 0.7, py + s * 0.7)], (255, 226, 230), 0.5 * camera.zoom)
    sheet.onto(image)


def dust(image, t, camera):
    """The boards have not been swept: he lands in a cloud."""
    u = (t - PLOP) / 1.0
    if not 0 < u < 1:
        return
    sheet = Layer((60, 160, 260, 226), 1)
    for i in range(12):
        side = -1 if i % 2 else 1
        far = 26 + (18 + i * 3.4) * ease_out(u)
        sheet.ellipse(163 + side * far, FLOOR - 1 - (i % 4) * 5 * ease_out(u), 5 + 9 * u, 3 + 6 * u,
                      (236, 206, 168, round(120 * (1 - u) ** 1.4)))
    sheet.onto(image, blur=3)


# -- the picture ----------------------------------------------------------------------------------------

def shot(t):
    if t < CLOSE:
        return Camera()
    return Camera(172, 170, mix(1.66, 1.78, ease(span(t, CLOSE, LENGTH))))


@functools.lru_cache(maxsize=1)
def seen_from(x, y, zoom):
    return Camera(x, y, zoom).see(theatre())


def draw(t, length):
    camera = shot(t)
    image = seen_from(camera.x, camera.y, camera.zoom).copy()
    body, x, foot = actor(t, camera)
    flying = [(i, *spot) for i in range(5) if (spot := juggled(i, t))]
    fallen = [(i, *lying(i, t)) for i in RESTS if t >= RESTS[i][1]]
    hush = ease(span(t, PLOP, CLOSE)) * (1 - 0.6 * ease(span(t, 12.4, 13)))
    follow = board(min(t, SLIP) - 0.15)[0]
    z = camera.zoom

    cast(image, body, camera)
    light = Light(mix((92, 100, 132), (58, 66, 104), hush), 0.3)
    light.lamp(*camera.at(follow, 150), 112 * z, (190, 176, 150), 1.0, 96 * z)
    light.lamp(*camera.at(follow, FLOOR + 2), 78 * z, (150, 130, 96), 1.0, 22 * z)
    for px in (40, 160, 280):
        light.lamp(*camera.at(px, LIP + 4), 100 * z, (190, 118, 60), 0.8 * (1 - 0.5 * hush), 58 * z)
    for px in (4, 316):                                                          # gold wants warm light
        light.lamp(*camera.at(px, 110), 100 * z, (176, 128, 60), 0.9, 150 * z)
    lamps = [(px, py, ITEMS[i][1], 1.0) for i, px, py, _ in flying if py > -30]
    lamps += [(px, py, ITEMS[i][1], 0.6) for i, px, py, _ in fallen]
    for px, py, colour, bright in lamps:
        light.lamp(*camera.at(px, py), 46 * z, colour, 0.6 * bright)
    image = light.on(image)
    cone(image, follow, camera, t, 1.0 - 0.15 * hush)

    if t > SLIP:
        plank(image, t, camera)
    ball(image, t, camera)
    if t <= SLIP:
        plank(image, t, camera)
    if t > SLIP:
        shadow(image, *camera.at(x, FLOOR + 1), 46 * z, 6 * z, 0.75 * span(t, SLIP, PLOP))
    if t >= BONK:
        lamps.append((x, foot - 70, GOLD, 0.6))
    paint_actor(image, body, camera, t, lamps)
    if t >= BONK:
        crown(image, body, camera, t)
    for i, px, py, angle in fallen:
        shadow(image, *camera.at(px, FLOOR + 10 + i), 13 * z, 3 * z, 0.5)
        show(image, camera, i, px, py, angle, 0.62 + 0.1 * noise(t * 4, i))
    for i, px, py, angle in flying:
        show(image, camera, i, px, py, angle)
    dust(image, t, camera)
    flower(image, t, camera)
    footlights(image, camera, t, hush)
    return image
