"""The calm one: a thread of thought leaves Clawd's head, tangles, tries a few ideas in cut
paper, and ends as one simple thing."""
import functools
import math

from PIL import Image

from .. import text
from ..clawd import Clawd
from ..stage import H, W, Layer, clamp, ease, ease_in, mix, noise, shadow, span, spring
from ._kit_a import Sprite, hull

LENGTH = 16.0
IVORY, INK = (250, 249, 245), (74, 63, 55)
CLAY, SKY, SAGE = (217, 119, 87), (106, 155, 204), (130, 152, 104)
KRAFT, SAND, CLOUD, OAT = (212, 162, 127), (232, 214, 184), (255, 254, 250), (240, 232, 214)
DUSK = (120, 92, 70)                           # the colour of every shadow
X, GROUND = 160, 199
N = 150                                        # points in the thread

STARS, WHEELS, ISLAND, FOLD, FLY, REST = 3.0, 5.8, 8.6, 11.2, 12.55, 14.45


def lay(image, sheet, lift=1.0):
    """A piece of cut paper: a lit edge, a shaded edge, and a shadow that tells how high it hangs."""
    piece = Sprite(sheet).edge(1, 1, (255, 255, 252), 0.8, 0.3).edge(-1, -1, (110, 80, 66), 0.28, 0.4)
    piece.cast(image, 2 + 3 * lift, 3 + 6 * lift, 1.5 + 2.6 * lift, 0.30 - 0.05 * lift, DUSK).onto(image)


# -- the thread ------------------------------------------------------------------------------

def resample(points, n=N):
    """The same line with n points at even distances."""
    ends = [0.0]
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        ends.append(ends[-1] + math.hypot(bx - ax, by - ay))
    out, k = [], 0
    for i in range(n):
        want = ends[-1] * i / (n - 1)
        while k < len(ends) - 2 and ends[k + 1] < want:
            k += 1
        v = (want - ends[k]) / max(1e-6, ends[k + 1] - ends[k])
        out.append((mix(points[k][0], points[k + 1][0], v), mix(points[k][1], points[k + 1][1], v)))
    return out


def smooth(points, steps=8):
    """A soft curve through a few points."""
    out = []
    p = [points[0], *points, points[-1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out + [points[-1]]


def size(t):
    """The camera starts close, draws back when there is more to see, and comes near for the end."""
    return 8.4 + 2.2 * (1 - ease(span(t, STARS - 0.5, STARS + 1.3))) + 1.8 * ease(span(t, FLY + 0.4, REST))


def crown(t):
    """Where the thread leaves his head."""
    return clawd_at(t).at(6, 0)


def tangle(t):
    """A knot that turns over and over, and never quite comes loose."""
    x0, y0 = crown(t)
    knot = []
    for i in range(150):                                                      # round loops, their middle wanders
        a = i / 150 * math.tau * 5.4 + t * 0.35
        r = 19 + 6 * math.sin(a * 0.37 + t * 0.5)
        knot.append((158 + 24 * math.sin(a * 0.43 + t * 0.31) + r * 1.15 * math.cos(a),
                     46 + 9 * math.cos(a * 0.29 - t * 0.42) + r * 0.92 * math.sin(a)))
    x1, y1 = knot[0]
    end = knot[-1]
    dx, dy = knot[1][0] - x1, knot[1][1] - y1                                 # arrives along the first loop
    before = x1 - 15 * dx / math.hypot(dx, dy), y1 - 15 * dy / math.hypot(dx, dy)
    neck = [(x0, y0), (mix(x0, before[0], 0.25), mix(y0, before[1], 0.55)), before, (x1, y1)]
    return resample(smooth(neck, 6) + knot[1:] + [(end[0] + 6, end[1] + 3)])


SKY_MAP = ((46, 104), (62, 52), (112, 70), (148, 26), (204, 62), (258, 30), (274, 96))


def constellation(t):
    x0, y0 = crown(t)
    stops = [(x + 1.5 * noise(t * 0.6, i), y + 1.5 * noise(t * 0.7, i + 9)) for i, (x, y) in enumerate(SKY_MAP)]
    return resample([(x0, y0), *stops])


GEARS = ((98, 58, 31, 14, KRAFT, SAND, 1), (164, 38, 17, 9, SKY, CLOUD, 1), (221, 62, 26, 12, SAGE, OAT, 1))


def belt(t):
    """Round all the wheels, like a driving belt."""
    x0, y0 = crown(t)
    rim = hull([(x + (r + 5) * math.cos(a), y + (r + 5) * math.sin(a))
                for x, y, r, *_ in GEARS for a in (i / 28 * math.tau for i in range(28))])
    start = min(range(len(rim)), key=lambda i: math.hypot(rim[i][0] - 160, rim[i][1] - 100))
    return resample([(x0, y0), *rim[start:], *rim[:start + 1]])


def smoke(t):
    """Along the island, up through the chimney, and away in curls."""
    x0, y0 = crown(t)
    curls = [(190 + i * 1.05 + 7 * math.sin(i * 0.42 - t * 1.6) * min(1, i / 10),
              35 - i * 0.62 + 5 * math.cos(i * 0.42 - t * 1.6) * min(1, i / 10))
             for i in range(46)]
    return resample(smooth([(x0, y0), (138, 108), (104, 98), (98, 84), (120, 77), (150, 74), (182, 70), (190, 58),
                            (190, 40)]) + curls)


def flight(t):
    """The plane's place at time t."""
    u = span(t, FLY, REST)
    return along(ROUTE, ease(u) * 0.55 + u * 0.45)


ROUTE = resample(smooth([(160, 56), (214, 74), (268, 58), (270, 22), (232, 16), (216, 50), (252, 84), (284, 128),
                         (240, 168), (160, 172), (74, 164), (30, 118), (58, 60), (112, 56), (150, 76), (164, 90)], 10), 200)


def along(route, u):
    place = clamp(u) * (len(route) - 1)
    k = min(len(route) - 2, int(place))
    return mix(route[k][0], route[k + 1][0], place - k), mix(route[k][1], route[k + 1][1], place - k)


def tail(t):
    """The thread flies along behind the plane."""
    return [flight(max(FLY, t - 0.9 * (1 - i / (N - 1)))) for i in range(N)]


def underline(t):
    """At rest: one straight line."""
    return [(118 + 84 * i / (N - 1), 221 + 1.2 * math.sin(i / 9 + t * 5) * math.exp(-(t - REST) * 3))
            for i in range(N)]


CHANGES = ((STARS, 1.1, constellation), (WHEELS, 1.0, belt), (ISLAND, 1.1, smoke))


def thread(t):
    if t > FLY:
        return follow(tail(t), underline(t), t, REST - 0.1, 0.65) if t > REST - 0.1 else tail(t)
    line = tangle
    for start, takes, shape in CHANGES:
        if t < start:
            break
        if t < start + takes * 1.6:
            return follow(line(t), shape(t), t, start, takes)
        line = shape
    points = line(t)
    if t > FOLD:                                                              # pulled in by what is being folded
        points = [(mix(x, 160, k), mix(y, 56, k)) for (x, y), k in
                  ((p, ease(span(t, FOLD + 0.25 * i / N, FOLD + 0.5 + 0.25 * i / N))) for i, p in enumerate(points))]
    return points


def follow(old, new, t, start, takes):
    """From one shape to the next: the near end goes first and the rest is drawn along."""
    out = []
    for i, ((ax, ay), (bx, by)) in enumerate(zip(old, new)):
        v = i / (N - 1)
        u = ease(span(t, start + v * takes * 0.6, start + takes + v * takes * 0.6))
        swell = math.sin(math.pi * u) * 7
        out.append((mix(ax, bx, u) + swell * math.sin(v * 9 + t * 2),
                    mix(ay, by, u) - swell * math.cos(v * 7 + t * 2)))
    return out


def draw_thread(image, points):
    if len(points) < 3:
        return
    x0, y0 = min(x for x, _ in points) - 6, min(y for _, y in points) - 6
    x1, y1 = max(x for x, _ in points) + 6, max(y for _, y in points) + 6
    sheet = Layer((x0, y0, x1, y1), 3)
    for i in range(0, len(points) - 1, 2):
        part = points[i:i + 3]
        sheet.line(part, (196, 182, 164, 255), 2.9)                          # a strand on top shades the one below
        sheet.line(part, mix(INK, CLAY, 0.25), 1.7)
        if i % 4 == 0:
            sheet.line([(x - 0.3, y - 0.4) for x, y in part[:2]], mix(INK, (255, 236, 214), 0.5), 0.5)
    Sprite(sheet).cast(image, 4, 7, 2.6, 0.30, DUSK).onto(image)


# -- ideas in paper --------------------------------------------------------------------------------

def shown(t, start, end, order=0.0):
    """0..1 and a bit more: pops up at `start`, folds away before `end`."""
    late = start + order
    if t < late or t > end + order * 0.3 + 0.3:
        return 0.0
    return min(clamp(spring((t - late) * 1.5, 1.1, 5.0), 0, 1.3),
               1 - ease_in(span(t, end + order * 0.3, end + order * 0.3 + 0.3)))


def origami_star(sheet, x, y, r, angle, colour):
    """Five points, each folded down the middle."""
    for i in range(5):
        a = angle + i * math.tau / 5
        tip = (x + math.cos(a) * r, y + math.sin(a) * r)
        for side, tone in ((-1, mix(colour, (255, 255, 255), 0.34)), (1, mix(colour, (70, 40, 40), 0.14))):
            b = a + side * math.tau / 10
            sheet.poly([(x, y), tip, (x + math.cos(b) * r * 0.46, y + math.sin(b) * r * 0.46)], tone)


def stars(image, t):
    colours = (SKY, KRAFT, CLAY, SAGE, SKY, KRAFT, CLAY)
    for i, ((x, y), colour) in enumerate(zip(SKY_MAP, colours)):
        grown = shown(t, STARS + 0.35, WHEELS + 0.1, i * 0.16)
        if grown < 0.05:
            continue
        x, y = x + 1.5 * noise(t * 0.6, i), y + 1.5 * noise(t * 0.7, i + 9)
        r = (12, 10, 15, 11, 14, 11, 13)[i] * grown
        sheet = Layer((x - 21, y - 21, x + 21, y + 21), 4)
        origami_star(sheet, x, y, r, -math.pi / 2 + (1 - min(1, grown)) * 3 + 0.12 * math.sin(t * 0.9 + i), colour)
        lay(image, sheet, 0.7)


def gear(sheet, x, y, r, high, teeth, angle, colour):
    ring = []
    for i in range(teeth):
        a = angle + i / teeth * math.tau
        for part, far in ((-0.30, r), (-0.19, r + high), (0.19, r + high), (0.30, r)):
            b = a + part * math.tau / teeth
            ring.append((x + math.cos(b) * far, y + math.sin(b) * far))
    sheet.poly(ring, colour)
    for i in range(5):                                                       # windows cut out of the wheel
        a = angle + i / 5 * math.tau
        sheet.ellipse(x + math.cos(a) * r * 0.62, y + math.sin(a) * r * 0.62, r * 0.19, r * 0.19, (0, 0, 0, 0))


def wheels(image, t):
    """Three wheels of card, each held by a brass pin."""
    for i, (x, y, r, teeth, colour, hub, way) in enumerate(GEARS):
        grown = shown(t, WHEELS + 0.3, ISLAND + 0.05, i * 0.2)
        if grown < 0.05:
            continue
        step = (t - WHEELS) * 1.4                                              # goes on with soft ticks
        angle = way * (int(step) + ease(step % 1) * 0.8 + (step % 1) * 0.2) * 22 / r + i * 0.4
        k = r * grown
        box = (x - r * 1.5 - 6, y - r * 1.5 - 6, x + r * 1.5 + 6, y + r * 1.5 + 6)
        sheet = Layer(box, 3)
        gear(sheet, x, y, k, 4.6 * grown, teeth, angle, colour)
        lay(image, sheet, 0.8)
        top = Layer(box, 3)
        petals = [(x + math.cos(a) * k * (0.34 + 0.05 * math.cos(6 * (a - angle))),
                   y + math.sin(a) * k * (0.34 + 0.05 * math.cos(6 * (a - angle))))
                  for a in (j / 36 * math.tau for j in range(36))]
        top.poly(petals, hub)
        lay(image, top, 0.15)
        pin = Layer((x - 5, y - 5, x + 5, y + 5), 4)
        pin.ellipse(x, y, 2.6 * grown, 2.6 * grown, (190, 146, 84))
        pin.ellipse(x - 0.6, y - 0.7, 1.2 * grown, 1.1 * grown, (250, 226, 170))
        lay(image, pin, 0.05)


def bead(image, t):
    """A small bead that rides the belt."""
    grown = shown(t, WHEELS + 1.3, ISLAND - 0.1)
    if grown > 0.05:
        x, y = along(belt(t)[12:], (t - WHEELS) * 0.23 % 1)
        sheet = Layer((x - 7, y - 7, x + 7, y + 7), 4)
        sheet.ellipse(x, y, 4 * grown, 4 * grown, CLAY)
        sheet.ellipse(x - 1.2, y - 1.3, 1.3 * grown, 1.2 * grown, (250, 200, 176))
        lay(image, sheet, 0.4)


def island(image, t):
    """A very small world that unfolds: strata, hills, a house, trees, a sun and a cloud."""
    up = [shown(t, ISLAND + 0.25, FOLD + 0.05, order) for order in (0, 0.12, 0.45, 0.55, 0.7, 0.8)]
    if up[0] < 0.05:
        return
    bob = 1.6 * math.sin(t * 1.5)
    sun = Layer((206, 10, 262, 80), 3)
    sun.ellipse(232, 54 + bob * 0.5 - 14 * up[4], 13 * clamp(up[4]), 13 * clamp(up[4]), (240, 190, 110))
    lay(image, sun, 0.9)

    def hill(points, colour, lift, size):
        sheet = Layer((84, 30, 244, 116), 3)
        base = 88 + bob
        sheet.poly([(x, base + (y - 88) * size) for x, y in points], colour)
        lay(image, sheet, lift)
    hill(smooth([(100, 88), (118, 74), (142, 64), (166, 70), (196, 60), (220, 74), (232, 88)]),
         mix(SAGE, CLOUD, 0.42), 0.5, up[1])
    for i, (x, y, tall, colour) in enumerate(((124, 77, 22, SAGE), (138, 74, 16, (98, 126, 92)),
                                              (216, 78, 18, (98, 126, 92)), (164, 75, 13, SAGE))):
        tree(image, x, y + bob, tall * up[2 + i % 2], colour, i % 2, 0.03 * math.sin(t * 1.8 + i))
    hill(smooth([(94, 90), (112, 78), (146, 77), (184, 74), (214, 78), (238, 90)]), SAGE, 0.25, up[0])
    hill([(94, 88), (238, 88), (225, 97), (200, 106), (172, 101), (146, 109), (118, 100), (107, 96)], KRAFT, 0.9,
         up[0])
    hill([(94, 88), (238, 88), (230, 92), (204, 95), (176, 92), (148, 97), (116, 93), (102, 92)], (186, 128, 98),
         0.12, up[0])
    if up[5] > 0.05:
        drift = 6 * math.sin(t * 0.7)
        cloud = Layer((90, 14, 176, 56), 3)
        for dx, dy, r in ((-13, 3, 7), (-4, -2, 10), (8, 0, 8.5), (16, 4, 6)):
            cloud.ellipse(128 + drift + dx * up[5], 34 + dy, r * clamp(up[5]), r * clamp(up[5]), CLOUD)
        cloud.rect(112 + drift, 34, 146 + drift, 41 * clamp(up[5]) + 34 * (1 - clamp(up[5])), CLOUD, 3)
        lay(image, cloud, 1.0)


def house(image, t):
    """Stands in front of the thread, which leaves by the chimney."""
    x, ground, size = 190, 74 + 1.6 * math.sin(t * 1.5), shown(t, ISLAND + 0.25, FOLD + 0.05, 0.3)
    if size < 0.05:
        return
    sheet = Layer((x - 22, ground - 46, x + 22, ground + 6), 4)

    def y(high):
        return ground - high * size
    sheet.rect(x - 2.6, y(33), x + 2.6, y(18), (176, 110, 88))                   # the chimney, for the thread
    sheet.rect(x - 13, y(17), x + 11, ground + 3, OAT)
    sheet.poly([(x + 3, y(17)), (x + 11, y(17)), (x + 11, ground + 3), (x + 3, ground + 3)], (222, 206, 180))
    sheet.poly([(x - 16, y(16)), (x - 9, y(27)), (x + 7, y(27)), (x + 14, y(16))], CLAY)
    sheet.poly([(x + 7, y(27)), (x + 14, y(16)), (x + 2, y(16))], (190, 98, 72))
    sheet.rect(x - 10, y(12), x - 4, y(6), (250, 214, 130), 0.6)
    sheet.line([(x - 7, y(12)), (x - 7, y(6))], OAT, 0.7)
    sheet.rect(x + 4.5, y(10), x + 9, ground + 3, (104, 128, 146), 0.8)
    lay(image, sheet, 0.35)


def tree(image, x, ground, tall, colour, pointed, lean):
    if tall < 1.5:
        return
    sheet = Layer((x - 14, ground - 34, x + 14, ground + 5), 4)
    sheet.line([(x, ground + 3), (x + lean * tall, ground - tall * 0.5)], (150, 108, 84), 1.6)
    if pointed:
        for i in range(3):
            y, half = ground - tall * (0.25 + 0.25 * i), tall * (0.36 - 0.08 * i)
            top = (x + lean * tall, y - tall * 0.42)
            sheet.poly([top, (x + half, y), (x - half, y)], mix(colour, CLOUD, 0.10 * i))
            sheet.poly([top, (x + half, y), (x + 0.4, y)], mix(colour, (60, 60, 60), 0.14 - 0.03 * i))
    else:
        cx, cy, r = x + lean * tall, ground - tall * 0.75, tall * 0.36
        sheet.ellipse(cx, cy, r, r * 1.1, colour)
        sheet.ellipse(cx - r * 0.2, cy - r * 0.2, r * 0.66, r * 0.72, mix(colour, CLOUD, 0.2))
    lay(image, sheet, 0.25)


# -- the answer ---------------------------------------------------------------------------------------

def plane(sheet, x, y, size, angle, bank=1.0):
    """A folded dart seen from the side; `bank` shows more or less of the wing."""
    c, s = math.cos(angle), math.sin(angle)
    flip = math.copysign(clamp(abs(c) * 2.5, 0.3), c)                          # rolls over when it turns back

    def p(a, b):
        b *= flip
        return x + (a * c - b * s) * size, y + (a * s + b * c) * size
    sheet.poly([p(1.3, 0), p(-0.95, -0.62 * bank), p(-0.7, -0.06)], mix(SKY, CLOUD, 0.20))              # far wing
    sheet.poly([p(1.3, 0), p(-0.7, -0.06), p(-0.62, 0.42), p(-0.3, 0.26)], mix(SKY, (40, 50, 90), 0.34))   # keel
    sheet.poly([p(1.3, 0), p(-0.7, -0.06), p(-1.05, 0.34 * bank + 0.04)], mix(SKY, CLOUD, 0.48))         # near wing
    sheet.line([p(1.3, 0), p(-0.7, -0.06)], mix(SKY, CLOUD, 0.75), 0.5)


def folding(image, t):
    """A sheet flutters up out of the little world and folds itself: corners, sides, a plane."""
    r = 21 * clamp(spring((t - FOLD - 0.4) * 2.0, 1.0, 5), 0, 1.2)
    corners, sides, turn = (ease(span(t, FOLD + at, FOLD + at + 0.24)) for at in (0.62, 0.84, 1.04))
    x, y = 160, 56 - 4 * math.sin(math.pi * span(t, FOLD + 0.4, FLY))
    sheet = Layer((x - 40, y - 40, x + 40, y + 40), 4)
    if turn > 0.4:
        plane(sheet, x, y, 21, 0.10 * turn, mix(0.8, 1, turn))
        lay(image, sheet, 0.8)
        return
    pale, mid = mix(SKY, CLOUD, 0.42), mix(SKY, CLOUD, 0.14)
    back, waist = mix(1, 0.44, sides), mix(1, 0.24, sides)
    shape = [(-1, -back), (0, -waist), (1, 0), (0, waist), (-1, back)]
    sheet.poly([(x + a * r, y + b * r) for a, b in shape], pale)
    for side in (-1, 1):                                                       # each corner swings over to the middle
        tip = (mix(1, 0, corners), side * mix(1, 0.04, corners))
        sheet.poly([(x + a * r, y + b * r) for a, b in ((1, 0), (0, side * waist), tip)], mix(pale, mid, corners))
    if sides:
        sheet.poly([(x + a * r, y + b * r) for a, b in ((1, 0), (-1, -0.44 * sides), (-1, -0.06), (-1, 0.06))],
                   mix(pale, mid, sides * 0.7))
    sheet.line([(x - r, y), (x + r, y)], mix(SKY, (40, 50, 90), 0.12), 0.7)
    lay(image, sheet, 0.8)


def flying(image, t):
    """Once round him, and down on his head."""
    if t < REST:
        (x, y), (ax, ay) = flight(t), flight(t + 0.03)
        angle = math.atan2(ay - y, ax - x)
        near = 1 + 0.32 * math.sin(span(t, FLY, REST) * math.pi) * (y < 120)
        flare = ease(span(t, REST - 0.35, REST))                              # levels out to land
        sheet = Layer((x - 42, y - 42, x + 42, y + 42), 3)
        plane(sheet, x, y - 2 * flare, mix(21 * near, 24, flare), mix(angle, -0.06, flare),
              mix(0.8 + 0.5 * math.sin(t * 3), 1, flare))
        lay(image, sheet, 1.3)
        return
    age = t - REST
    x, y = clawd_at(t).at(6.4, 0)
    sheet = Layer((x - 34, y - 34, x + 34, y + 20), 3)
    rock = 0.16 * math.exp(-age * 4) * math.cos(age * 13)
    plane(sheet, x, y - 10, 24, -0.06 + rock, 1)
    lay(image, sheet, 0.25)


# -- Clawd -----------------------------------------------------------------------------------------------

@functools.lru_cache(maxsize=4)
def clawd_at(t):
    """He looks where his thoughts go. Everything is slow and small."""
    blink = max(clamp(1 - abs(t - m) / 0.11) for m in (1.0, 2.75, 5.2, 7.4, 8.8, 10.7, 11.95, 14.1))
    breath = 0.010 * math.sin(t * 1.9)
    pose = dict(eyes="open", arms=((0, 0), (0, 0)), tilt=0.0, legs=(0, 0, 0, 0), lift=0.0)
    if t < STARS + 0.4:                                                       # weighs it: left, and right
        side = math.sin(t * 1.35 + 0.6)
        pose.update(look=(0.7 * side, -0.9), tilt=0.035 * side, arms=((0, 0), (0, 0.6 + 0.5 * math.sin(t * 1.35))))
    elif t < WHEELS + 0.3:                                                    # from star to star
        u = span(t, STARS + 0.4, STARS + 1.9)
        pose.update(look=(mix(-1, 1, ease(u)) if u < 1 else 0.3 * math.sin(t), -1), tilt=mix(-0.04, 0.03, ease(u)),
                    arms=((0, 0.3), (0, 0.3)))
    elif t < ISLAND + 0.3:                                                    # nods along with the wheels
        tick = ((t - WHEELS) * 1.4) % 1
        pose.update(look=(0.9 * math.sin(t * 1.44 * 1.1), -0.9), lift=2.4 * math.sin(math.pi * span(tick, 0, 0.5)))
        breath += -0.02 * math.exp(-span(tick, 0.5, 1) * 4) * (tick > 0.5)
    elif t < FLY:                                                             # charmed
        rise = ease(span(t, ISLAND + 0.8, ISLAND + 1.4)) * (1 - ease(span(t, FOLD - 0.1, FOLD + 0.3)))
        pose.update(look=(0.25 * math.sin(t * 0.9), -1), lift=2 * rise, tilt=0.02 * math.sin(t * 1.1),
                    arms=((0, 1.6 * rise), (0, 1.6 * rise)))
    elif t < REST:                                                            # turns to see it pass, also behind him
        x, y = flight(t)
        pose.update(look=(clamp((x - X) / 90, -1, 1), clamp((y - 130) / 60, -1, 0.8)),
                    tilt=clamp((x - X) / 1800, -0.05, 0.05))
    else:
        age = t - REST
        pose.update(look=(0, -0.7 + 0.7 * ease(span(age, 0.25, 0.5))), eyes="open" if age < 0.55 else "happy",
                    arms=((0, 0.8 * ease(span(age, 0.5, 0.8))), (0, 0.8 * ease(span(age, 0.5, 0.8)))))
        breath += 0.045 * math.exp(-age * 6) * math.cos(age * 17)
    return Clawd(X, GROUND, size(t), squash=breath, blink=blink if pose["eyes"] == "open" else 0, scale=3, **pose)


def him(image, t):
    clawd = clawd_at(t)
    u = size(t)
    shadow(image, X + u * 2, GROUND + 1, u * 8.8, 9, 0.16)
    shadow(image, X, GROUND, u * 5.7, 4, 0.34)
    body = Sprite(clawd.layer).shade((255, 255, 255), (232, 212, 206))
    body.edge(4, 4, (255, 226, 200), 0.32, 3).edge(1, 1, (255, 240, 226), 0.8, 0.4)
    body.edge(-4, -2, (150, 70, 60), 0.30, 3).cast(image, 9, 10, 8, 0.13, DUSK).onto(image)


WORDS = ((0.0, STARS, "Pondering"), (STARS, WHEELS, "Noodling"), (WHEELS, ISLAND, "Percolating"),
         (ISLAND, FLY + 0.2, "Brewing"))


def word(image, t):
    """One small word; its letters come and go one after the other."""
    sheet = Layer((90, 206, 230, 232), 3)
    for start, end, string in WORDS:
        if not start - 0.1 < t < end + 0.6:
            continue
        x = X - text.width(string, 42) / 6 - len(string) * 0.25
        for i, letter in enumerate(string):
            here = ease(span(t, start + 0.25 + i * 0.04, start + 0.6 + i * 0.04)) if start else 1
            gone = ease(span(t, end - 0.25 + i * 0.03, end + 0.05 + i * 0.03))
            wide = text.width(letter, 42) / 3
            if here * (1 - gone) > 0.02:
                sheet.text(x + wide / 2, 211 + 5 * (1 - here) - 5 * gone, letter, 14,
                           INK + (round(215 * here * (1 - gone)),))
            x += wide + 0.5
    sheet.onto(image)


def draw(t, length):
    image = Image.new("RGB", (W, H), IVORY)
    points = thread(t)
    if FLY < t < REST:                                                        # the round goes behind him
        low = [y > 120 for _, y in points]
        first = low.index(True) if any(low) else N
        after = N - low[::-1].index(True) if any(low) else N
        draw_thread(image, points[first:after])
        if low[-1]:
            flying(image, t)
        him(image, t)
        draw_thread(image, points[:first + 1])
        draw_thread(image, points[max(0, after - 1):])
        if not low[-1]:
            flying(image, t)
    elif t >= REST:                                                           # and the thread sinks down behind him
        draw_thread(image, points)
        him(image, t)
        flying(image, t)
    else:
        him(image, t)
        wheels(image, t)
        island(image, t)
        draw_thread(image, points)
        house(image, t)
        stars(image, t)
        bead(image, t)
        if t > FOLD + 0.4:
            folding(image, t)
    word(image, t)
    return image
