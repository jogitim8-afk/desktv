"""Clawd, the block-shaped pet from Claude Code: 12 x 8 blocks, two tall eyes, stub arms, four legs."""
import math

from .stage import Layer, clamp

CLAY = (217, 119, 87)
EYE = (28, 20, 24)
LEGS = (1.0, 3.0, 8.0, 10.0)  # left edge of each, in blocks from the left of the body


def walk(phase, high=0.9):
    """Leg lifts for a trot; phase 1.0 = one whole step cycle."""
    return tuple(max(0.0, math.sin((phase + p) * math.tau)) * high for p in (0, 0.5, 0.25, 0.75))


class Clawd:
    """One pose. Draw with `onto`, or use `.layer` to add light first.

    x, ground: between the feet. u: size of one block in pixels (body = 12u wide, 8u high,
    standing on legs of 2u). squash > 0 is wide and flat, < 0 tall and thin. tilt: radians.
    arms: ((out, up), (out, up)) in blocks, how far each stub arm is stretched and raised.
    legs: how many blocks each of the four is lifted. crouch: 0..1, body sinks onto the floor.
    eyes: open, closed, happy, wide, sleepy, angry, dizzy, or a (left, right) pair of those.
    """

    def __init__(self, x, ground, u=6.0, *, squash=0.0, lift=0.0, tilt=0.0, eyes="open",
                 look=(0, 0), arms=((0, 0), (0, 0)), legs=(0, 0, 0, 0), crouch=0.0, blink=0.0,
                 mouth=0.0, colour=CLAY, scale=2):
        self.u, self.x, self.ground = u, x, ground
        self.sx, self.sy = 1 + squash, 1 - squash
        self.tilt, self.lift = tilt, lift
        self.leg = 2 * (1 - clamp(crouch))
        self.arms = arms
        reach = u * 12
        self.layer = Layer((x - reach, ground - lift - reach * 1.35, x + reach, ground - lift + u * 4),
                           scale)
        dark = tuple(round(c * 0.80) for c in colour)
        # Far to near: legs, arms, body, face.
        for left, up in zip(LEGS, legs):
            if self.leg > 0.05 or up:
                self._block(left, 7.5, left + 1, 8 + self.leg - min(up, self.leg + 0.4), dark)
        for side, (out, up) in zip((-1, 1), arms):
            self._arm(side, out, up, colour)
        self._block(0, 0, 12, 8, colour)
        pair = eyes if isinstance(eyes, tuple) else (eyes, eyes)
        for column, kind in zip((2.5, 9.5), pair):
            self._eye(column, kind, look, blink)
        if mouth > 0:  # only for yawns and shouts, he has no mouth of his own
            self._block(6 - 0.9 * mouth ** 0.5, 4.4, 6 + 0.9 * mouth ** 0.5, 4.4 + 1.9 * mouth,
                        (104, 40, 40))

    def at(self, bx, by):
        """Screen position of a point on the body, in blocks from its top left corner."""
        u = self.u
        px, py = (bx - 6) * u * self.sx, (by - 8 - self.leg) * u * self.sy
        middle = -(4 + self.leg) * u * self.sy
        c, s = math.cos(self.tilt), math.sin(self.tilt)
        dx, dy = px * c - (py - middle) * s, px * s + (py - middle) * c
        return self.x + dx, self.ground - self.lift + middle + dy

    def hand(self, side):
        """Where something held by this arm goes (-1 left, 1 right)."""
        out, up = self.arms[side > 0]
        return self.at(6 + side * (7.4 + out), 5 - up)

    def _block(self, x0, y0, x1, y1, colour):
        if y1 > y0:
            self.layer.poly([self.at(x0, y0), self.at(x1, y0), self.at(x1, y1), self.at(x0, y1)], colour)

    def _arm(self, side, out, up, colour):
        """A stub that slides up and down the side of the body; above the head it grows a post."""
        slide = clamp(up, -2.0, 4.0)
        root, tip = 5 * side + 6, 6 + side * (8 + out)
        self._block(min(root, tip), 4 - slide, max(root, tip), 6 - slide, colour)
        if up > slide:
            post = tip - side * 1.6
            self._block(min(post, tip), 4 - up, max(post, tip), 6 - slide, colour)

    def _eye(self, column, kind, look, blink):
        x, y = column + look[0] * 0.8, 3.0 + look[1] * 0.7
        if kind == "open" and blink:
            y, tall = y + blink * 0.8, 1.0 - 0.8 * blink
            self._block(x - 0.5, y - tall, x + 0.5, y + tall, EYE)
        elif kind == "open":
            self._block(x - 0.5, y - 1, x + 0.5, y + 1, EYE)
        elif kind == "wide":
            self._block(x - 0.75, y - 1.4, x + 0.75, y + 1.4, EYE)
            self._block(x - 0.35, y - 1.0, x + 0.25, y - 0.4, (255, 250, 244))
        elif kind == "closed":
            self._block(x - 0.9, y + 0.45, x + 0.9, y + 0.95, EYE)
        elif kind == "sleepy":
            self._block(x - 0.5, y + 0.1, x + 0.5, y + 1, EYE)
            self._block(x - 0.8, y - 0.3, x + 0.8, y + 0.15, EYE)
        elif kind == "happy":
            self._bent(x, y + 0.5, -1.0)
        elif kind == "angry":
            self._block(x - 0.5, y - 0.6, x + 0.5, y + 1, EYE)
            way = 1 if column < 6 else -1
            self._poly([(x - 1.0, y - 1.0 - way * 0.6), (x + 1.0, y - 1.0 + way * 0.6),
                        (x + 1.0, y - 0.35 + way * 0.6), (x - 1.0, y - 0.35 - way * 0.6)])
        elif kind == "dizzy":
            for way in (-1, 1):
                self._poly([(x - 0.95, y - 0.95 * way - 0.25), (x - 0.95, y - 0.95 * way + 0.25),
                            (x + 0.95, y + 0.95 * way + 0.25), (x + 0.95, y + 0.95 * way - 0.25)])

    def _bent(self, x, y, up):
        """A ^ made of two slanted strokes."""
        for way in (-1, 1):
            self._poly([(x, y + up), (x, y + up + 0.7), (x + way, y + 0.7), (x + way, y)])

    def _poly(self, blocks):
        self.layer.poly([self.at(*b) for b in blocks], EYE)

    def light(self, *, top=(255, 255, 255), bottom=(214, 196, 200), rim=None):
        """Soft shading from above, and `rim` = (dx, dy, colour, strength) for a lamp's edge."""
        head = self.at(6, 0)[1]
        self.layer.shade(top, bottom, head, max(head + 4, self.ground - self.lift))
        if rim:
            dx, dy, colour, strength = rim
            self.layer.rim(dx, dy, colour, strength, 0.6)
        return self

    def onto(self, image, **how):
        self.layer.onto(image, **how)
        return self
