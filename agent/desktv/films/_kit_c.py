"""Shared by dance, juggling and needs_you: key poses, a Clawd who can turn round, a camera
that can cut and zoom, light sums."""
import functools
import math

from PIL import Image, ImageChops, ImageDraw

from ..clawd import CLAY, EYE, LEGS, Clawd
from ..stage import H, W, Layer, clamp, glow, mix, put


FACE = (EYE, (104, 40, 40), (255, 250, 244))      # eye, mouth and glint, as clawd.py paints them


# -- key poses ------------------------------------------------------------------

def arrive(v):
    """0 before -1, exactly 1 at 0 with speed left over, so it shoots past and settles."""
    if v <= -1:
        return 0.0
    if v < 0:
        return (v + 1) ** 2
    return 1 + 0.4 * math.sin(5 * v) * math.exp(-5 * v)


def _step(value, before, after, w):
    if isinstance(value, tuple):
        return tuple(_step(*parts, w) for parts in zip(value, before, after))
    return value + (after - before) * w


def track(t, keys, lead):
    """The pose at t. keys: [(moment, numbers or nested tuples of them), ...]; every move
    starts `lead` before its key and hits it on the moment."""
    value = keys[0][1]
    for (_, before), (at, after) in zip(keys, keys[1:]):
        if t <= at - lead:
            break
        value = _step(value, before, after, arrive((t - at) / lead))
    return value


def hop(t, start, end):
    """0..1..0 along a throw: fast at both ends, slow at the top."""
    u = (t - start) / (end - start)
    return 4 * u * (1 - u) if 0 < u < 1 else 0.0


# -- Clawd in the round ------------------------------------------------------------

class Turned(Clawd):
    """Clawd with a third dimension: `yaw` (radians) turns him, > 0 to our right. At 0 he
    looks exactly as always; turned, one of his sides comes into view."""

    DEEP, THIN = 2.6, 1.1      # half the depth of his body, and of arms and legs, in blocks

    def __init__(self, *args, yaw=0.0, side_light=0.72, **pose):
        self.cos, self.sin = math.cos(yaw), math.sin(yaw)
        self.side_light = side_light
        self.colour, self.lifted = pose.get("colour", CLAY), pose.get("legs", (0, 0, 0, 0))
        super().__init__(*args, **pose)

    def at(self, bx, by, z=None):
        """z: blocks in front of his middle; left out, the front of his body."""
        z = self.DEEP if z is None else z
        return super().at(6 + (bx - 6) * self.cos + z * self.sin, by)

    def hand(self, side):
        out, up = self.arms[side > 0]
        return self.at(6 + side * (7.4 + out), 5 - up, 0)

    def lowest(self):
        """How far his lowest corner is under the ground, in pixels: to stand him on anything."""
        points = [self.at(x, y, 0) for x in (0, 12) for y in (0, 8)]
        points += [self.at(x + dx, 8 + self.leg - min(up, self.leg), 0)
                   for x, up in zip(LEGS, self.lifted) for dx in (0, 1)]
        for side, (out, up) in zip((-1, 1), self.arms):
            points += [self.at(6 + side * (8 + out), y, 0) for y in (4 - up, 6 - clamp(up, -2, 4))]
        return max(y for _, y in points) - self.ground

    def _block(self, x0, y0, x1, y1, colour):
        if y1 <= y0:
            return
        if colour in FACE:
            if self.cos > 0:
                super()._block(x0, y0, x1, y1, colour)
            return
        deep = self.DEEP if x1 - x0 > 11 else self.THIN
        near = math.copysign(deep, self.cos)
        if abs(self.sin) > 0.02:
            x = x0 if self.sin > 0 else x1
            self.layer.poly([self.at(x, y0, deep), self.at(x, y0, -deep), self.at(x, y1, -deep),
                             self.at(x, y1, deep)], mix((20, 10, 24), colour, self.side_light))
        self.layer.poly([self.at(x0, y0, near), self.at(x1, y0, near), self.at(x1, y1, near),
                         self.at(x0, y1, near)], colour)

    def _eye(self, column, kind, look, blink):
        if column < 6 and abs(self.sin) > 0.02:       # before the first eye: the nearer arm
            side = -1 if self.sin > 0 else 1
            self._arm(side, *self.arms[side > 0], self.colour)
        if self.cos > 0:
            super()._eye(column, kind, look, blink)


def settle(sheet):
    """Brings a finished drawing down to screen size and cuts off what hangs outside: large
    figures are then much faster to light."""
    x0, y0 = max(0, sheet.x), max(0, sheet.y)
    x1, y1 = min(W, sheet.x + sheet.w), min(H, sheet.y + sheet.h)
    s = sheet.s
    sheet.image = sheet.image.crop(((x0 - sheet.x) * s, (y0 - sheet.y) * s, (x1 - sheet.x) * s,
                                    (y1 - sheet.y) * s)).reduce(s)
    sheet.d = ImageDraw.Draw(sheet.image)
    sheet.x, sheet.y, sheet.w, sheet.h, sheet.s = x0, y0, x1 - x0, y1 - y0, 1


def wash(sheet, left, right):
    """Colours a Layer from left to right, times what is there, for lamps beside it."""
    ramp = Image.new("RGB", (2, 1), left)
    ramp.putpixel((1, 0), right)
    box = sheet.image.getbbox()
    part = sheet.image.crop(box)
    ramp = ramp.resize(part.size, Image.BILINEAR, (0.5, 0, 1.5, 1))
    ramp.putalpha(255)
    sheet.image.paste(ImageChops.multiply(part, ramp), box)


def spill(sheet, x, y, r, colour, strength=1.0):
    """Coloured light that falls on what is drawn on a Layer, and nowhere else."""
    size, s = round(r * sheet.s), sheet.s
    light = glow(Image.new("RGB", (size * 2, size * 2)), size, size, size, colour, strength)
    x, y = round((x - sheet.x) * s) - size, round((y - sheet.y) * s) - size
    box = (max(0, x), max(0, y), min(sheet.image.width, x + size * 2), min(sheet.image.height, y + size * 2))
    if box[0] < box[2] and box[1] < box[3]:
        light = light.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
        part = sheet.image.crop(box)
        light = ImageChops.multiply(light, part.convert("RGB"))        # dark eyes stay dark
        light.putalpha(0)
        sheet.image.paste(ImageChops.add(part, light), box)


# -- camera -----------------------------------------------------------------------

class Camera:
    """Looks at (x, y) of the scene. Backdrops are painted at twice the size, so that a
    closer shot stays sharp."""

    def __init__(self, x=W / 2, y=H / 2, zoom=1.0):
        half_w, half_h = W / 2 / zoom, H / 2 / zoom
        self.x = clamp(x, half_w, W - half_w)
        self.y = clamp(y, half_h, H - half_h)
        self.zoom = zoom

    def at(self, x, y):
        return (x - self.x) * self.zoom + W / 2, (y - self.y) * self.zoom + H / 2

    def see(self, big):
        """A backdrop of twice the screen size, as this camera shows it."""
        if self.zoom == 1:
            return big.reduce(2)
        half_w, half_h = W / self.zoom, H / self.zoom          # in pixels of the big picture
        return big.resize((W, H), Image.BILINEAR, (self.x * 2 - half_w, self.y * 2 - half_h,
                                                   self.x * 2 + half_w, self.y * 2 + half_h))


def onto_big(sheet, big, blur=0.0, alpha=1.0):
    """Puts a Layer of scale 4 on a backdrop of twice the screen size."""
    half = Layer((0, 0, 1, 1), 1)
    half.image, half.s = sheet.image.reduce(2), 1
    put(big, half.flat(blur * 2, alpha), sheet.x * 2, sheet.y * 2)


# -- light ---------------------------------------------------------------------------

def add(image, light, x=0, y=0):
    """Adds a black-backed picture of light to the image, in place; it may hang over the edge."""
    x, y = round(x), round(y)
    box = (max(0, x), max(0, y), min(image.width, x + light.width), min(image.height, y + light.height))
    if box[0] < box[2] and box[1] < box[3]:
        part = light.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
        image.paste(ImageChops.add(image.crop(box), part), box)


@functools.lru_cache(maxsize=64)
def _dim(level):
    return [round(i * level / 64) for i in range(256)] * 3


def dim(image, amount):
    """The picture times 0..1 or a bit more."""
    return image.point(_dim(round(amount * 64)))
