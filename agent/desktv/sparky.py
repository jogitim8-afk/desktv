"""Sparky, the little orange spark who lives on the screen. All drawn in code."""
import math

from .draw import INK, ORANGE, WHITE, star

SHOE = (92, 52, 66)


def ease(a, b, t):
    """a to b with a soft start and stop, t clamped to 0..1."""
    t = min(1.0, max(0.0, t))
    return a + (b - a) * t * t * (3 - 2 * t)


def sparky(pen, x, ground, r=40, *, squash=0.0, lift=0.0, eyes="open", mouth="smile",
           look=(0, 0), hands=None, feet=None, turn=0.0, colour=ORANGE):
    """x, ground: between the feet. squash > 0 is flat and wide, < 0 tall and thin.
    hands / feet: ((x, y), (x, y)) in screen pixels, or None for resting.
    Returns the middle of the body."""
    sx, sy = 1 + squash, 1 - squash
    y = ground - lift - r * 0.42 - r * 0.82 * sy
    base = ground - lift
    feet = feet or ((x - r * 0.45 * sx, base), (x + r * 0.45 * sx, base))
    hands = hands or ((x - r * 1.22 * sx, y + r * 0.45), (x + r * 1.22 * sx, y + r * 0.45))
    width = max(3.5, r * 0.13)
    for side, foot in zip((-1, 1), feet):
        hip = (x + side * r * 0.32 * sx, y + r * 0.55 * sy)
        knee = ((hip[0] + foot[0]) / 2 + side * r * 0.1, (hip[1] + foot[1]) / 2)
        pen.line([hip, knee, foot], INK, width)
        pen.ellipse(foot[0] + side * r * 0.1, foot[1] - r * 0.05, r * 0.24, r * 0.14, SHOE, INK)

    def arm(side, hand):
        shoulder = (x + side * r * 0.55 * sx, y + r * 0.15 * sy)
        elbow = ((shoulder[0] + hand[0]) / 2 + side * r * 0.12,
                 (shoulder[1] + hand[1]) / 2 + r * 0.12)
        pen.line([shoulder, elbow, hand], INK, width)
        pen.ellipse(hand[0], hand[1], r * 0.14, r * 0.14, colour, INK)

    # Hands in front of the body are drawn after it, the others peek out from behind.
    front = [abs(h[0] - x) < r * 0.9 * sx for h in hands]
    for side, hand, over in zip((-1, 1), hands, front):
        if not over:
            arm(side, hand)
    pen.poly(star(x, y, r, turn=turn - 0.15, sx=sx, sy=sy), colour, INK, 3)
    face(pen, x, y, r, sx, sy, eyes, mouth, look)
    for side, hand, over in zip((-1, 1), hands, front):
        if over:
            arm(side, hand)
    return x, y


def face(pen, x, y, r, sx, sy, eyes, mouth, look):
    for side in (-1, 1):
        ex, ey = x + side * r * 0.25 * sx, y - r * 0.12 * sy
        rx, ry = r * 0.19, r * 0.24 * max(0.6, sy)
        if eyes in ("closed", "happy"):
            start, end = (200, 340) if eyes == "happy" else (20, 160)
            pen.arc(ex, ey, rx, ry * 0.6, start, end, INK, 3)
            continue
        if eyes == "wide":
            rx, ry = rx * 1.25, ry * 1.25
        pen.ellipse(ex, ey, rx, ry, WHITE, INK, 2)
        pupil = r * (0.055 if eyes == "wide" else 0.1)
        px, py = ex + look[0] * rx * 0.45, ey + look[1] * ry * 0.45
        pen.ellipse(px, py, pupil, pupil * 1.15, INK)
        if pupil > 3:
            pen.ellipse(px + pupil * 0.35, py - pupil * 0.45, pupil * 0.32, pupil * 0.32, WHITE)
        if eyes == "sleepy":  # heavy lids
            pen.poly([(ex - rx - 1, ey - ry - 1), (ex + rx + 1, ey - ry - 1),
                      (ex + rx + 1, ey), (ex - rx - 1, ey)], ORANGE)
            pen.line([(ex - rx, ey), (ex + rx, ey)], INK, 2)
        if eyes == "angry":
            pen.line([(ex - side * -rx, ey - ry - 5), (ex - side * rx, ey - ry + 1)], INK, 3.5)
    my = y + r * 0.26 * sy
    w = r * 0.22
    if mouth == "smile":
        pen.arc(x, my - r * 0.06, w, r * 0.17, 20, 160, INK, 3)
    elif mouth == "open":
        pen.ellipse(x, my + r * 0.03, w * 0.75, r * 0.16, (110, 40, 48), INK, 2)
        pen.ellipse(x, my + r * 0.12, w * 0.4, r * 0.06, (232, 108, 112))
    elif mouth == "o":
        pen.ellipse(x, my, r * 0.08, r * 0.1, (110, 40, 48), INK, 2)
    elif mouth == "flat":
        pen.line([(x - w * 0.7, my), (x + w * 0.7, my)], INK, 3)
    elif mouth == "wavy":
        pen.line([(x - w + i * w / 3, my + (i % 2) * 4 - 2) for i in range(7)], INK, 2.5)


def blink(t, every=3.1):
    return t % every > every - 0.18


def drop(pen, x, y, r=5):
    pen.poly([(x, y - r * 1.9), (x + r * 0.85, y - r * 0.3), (x - r * 0.85, y - r * 0.3)],
             (130, 206, 250))
    pen.ellipse(x, y, r, r, (130, 206, 250))
    pen.arc(x, y, r, r, 340, 200, INK, 1.5)


def bubble(pen, x, y, string, size=16, tail=None):
    """A speech bubble centred on x, y with its tail pointing at `tail`."""
    from . import text
    w = text.width(string, size) / 2 + 12
    x = min(max(x, w + 4), 316 - w)
    h = size * 0.95
    if tail:
        pen.poly([(x - 9, y), (x + 9, y), tail], WHITE, INK, 2.5)
    pen.rect((x - w, y - h, x + w, y + h), WHITE, INK, 2.5, 10)
    if tail:
        side = y + h - 3 if tail[1] > y else y - h + 3
        pen.poly([(x - 7, side - 3), (x + 7, side - 3), (x + (tail[0] - x) * 0.25, side + 2)],
                 WHITE)
    pen.text((x, y - size * 0.6), string, size, INK)


def spark_stars(pen, x, y, t, radius=34, count=3):
    """Little stars circling a dizzy head."""
    for i in range(count):
        a = t * 5 + i * math.tau / count
        pen.poly(star(x + math.cos(a) * radius, y + math.sin(a) * radius * 0.3, 7, 5, 0.55),
                 (255, 214, 70), INK, 1.5)
