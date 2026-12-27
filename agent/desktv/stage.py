"""The stage Clawd's films are made on: smooth layers, soft light, glow and depth.

A film paints a still backdrop once (`still`), puts moving layers on it, then lights the
whole picture. Coordinates are screen pixels, colours (r, g, b) or (r, g, b, a).
"""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import text

W, H = 320, 240
FULL = (0, 0, W, H)


# -- numbers ------------------------------------------------------------------

def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def mix(a, b, t):
    """Between two numbers or two colours."""
    if isinstance(a, tuple):
        return tuple(round(x + (y - x) * t) for x, y in zip(a, b))
    return a + (b - a) * t


def ease(t):
    """0..1 with a soft start and stop."""
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    return 1 - (1 - clamp(t)) ** 3


def ease_in(t):
    return clamp(t) ** 3


def spring(t, swings=2.5, damp=5.0):
    """0..1 that shoots past the end and settles, for things that land or pop up."""
    t = max(0.0, t)
    return 1 - math.exp(-damp * t) * math.cos(t * swings * math.tau)


def span(t, start, end):
    """How far t is between two moments, 0..1."""
    return clamp((t - start) / (end - start))


def noise(t, seed=0):
    """Smooth wandering between -1 and 1."""
    s = seed * 12.9898
    return (math.sin(t * 1.7 + s) + math.sin(t * 2.9 + s * 1.7) * 0.6
            + math.sin(t * 5.3 + s * 0.6) * 0.3) / 1.9


# -- layers -------------------------------------------------------------------

class Layer:
    """A transparent sheet drawn at a multiple of the screen size, for smooth edges.
    Give a `box` around what is drawn: small sheets are fast."""

    def __init__(self, box=FULL, scale=2):
        x0, y0, x1, y1 = box
        self.x, self.y = math.floor(x0), math.floor(y0)
        self.w, self.h = max(1, math.ceil(x1) - self.x), max(1, math.ceil(y1) - self.y)
        self.s = scale
        self.image = Image.new("RGBA", (self.w * scale, self.h * scale), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.image)

    def pts(self, points):
        return [((x - self.x) * self.s, (y - self.y) * self.s) for x, y in points]

    def _box(self, x0, y0, x1, y1):
        """Pillow counts the last pixel in, so it is left off."""
        (a, b), (c, d) = self.pts([(min(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1))])
        return [a, b, max(a, c - 1), max(b, d - 1)]

    def rect(self, x0, y0, x1, y1, fill, radius=0):
        box = self._box(x0, y0, x1, y1)
        if radius:
            self.d.rounded_rectangle(box, radius * self.s, fill)
        else:
            self.d.rectangle(box, fill)

    def ellipse(self, x, y, rx, ry, fill):
        self.d.ellipse(self._box(x - rx, y - ry, x + rx, y + ry), fill)

    def ring(self, x, y, rx, ry, colour, width=1.5, start=0, end=360):
        self.d.arc(self._box(x - rx, y - ry, x + rx, y + ry), start, end, colour,
                   max(1, round(width * self.s)))

    def poly(self, points, fill):
        self.d.polygon(self.pts(points), fill)

    def line(self, points, colour, width=1.5):
        """With round ends and corners."""
        p, w = self.pts(points), max(1, round(width * self.s))
        self.d.line(p, colour, w, joint="curve")
        if w > 2:
            for x, y in (p[0], p[-1]):
                self.d.ellipse([x - w / 2, y - w / 2, x + w / 2 - 1, y + w / 2 - 1], colour)

    def text(self, x, y, string, size, colour, anchor="m"):
        (px, py), = self.pts([(x, y)])
        text.draw(self.d, (px, py), string, round(size * self.s), colour, anchor)

    def shade(self, top, bottom, y0=None, y1=None):
        """Colours everything drawn so far with a gradient, times what is there (255 = as is)."""
        box = self.image.getbbox()
        if not box:
            return
        first = round(((self.y if y0 is None else y0) - self.y) * self.s)
        last = round(((self.y + self.h if y1 is None else y1) - self.y) * self.s)
        ramp = Image.new("RGB", (1, self.image.height), bottom)
        ramp.paste(top, (0, 0, 1, max(0, first)))
        ramp.paste(gradient([(0, top), (1, bottom)], 1, max(2, last - first)), (0, first))
        ramp.putalpha(255)
        part = self.image.crop(box)
        ramp = ramp.crop((0, box[1], 1, box[3])).resize(part.size)
        self.image.paste(ImageChops.multiply(part, ramp), box)

    def rim(self, dx, dy, colour, strength=1.0, soft=0.0):
        """Light catching the edges that face (-dx, -dy): shift 1-3 pixels away from the lamp."""
        box = self.image.getbbox()
        if not box:
            return
        room = math.ceil(3 * soft * self.s)          # for the blur to fade out
        box = (max(0, box[0] - room), max(0, box[1] - room),
               min(self.image.width, box[2] + room), min(self.image.height, box[3] + room))
        part = self.image.crop(box)
        alpha = part.getchannel("A")
        moved = Image.new("L", alpha.size, 0)
        moved.paste(alpha, (round(dx * self.s), round(dy * self.s)))
        edge = ImageChops.subtract(alpha, moved)
        if soft:
            edge = ImageChops.darker(soften(edge, soft * self.s), alpha)
        if strength < 1:
            edge = edge.point([round(i * strength) for i in range(256)])
        part.paste((*colour[:3], 255), (0, 0), edge)
        part.putalpha(alpha)
        self.image.paste(part, box)

    def flat(self, blur=0.0, alpha=1.0):
        """The sheet at screen size."""
        out = self.image.reduce(self.s) if self.s > 1 else self.image
        if blur:
            out = soften(out.convert("RGBa"), blur).convert("RGBA")
        if alpha < 1:
            out.putalpha(out.getchannel("A").point([round(i * max(0, alpha)) for i in range(256)]))
        return out

    def onto(self, image, blur=0.0, alpha=1.0):
        if alpha > 0:
            put(image, self.flat(blur, alpha), self.x, self.y)
        return image


def soften(image, radius):
    """Gaussian blur. A wide one is done on a smaller copy: it looks the same and is much faster."""
    step = min(8, int(radius / 1.4))
    if step < 2 or min(image.size) < step * 4:
        return image.filter(ImageFilter.GaussianBlur(radius))
    small = image.reduce(step).filter(ImageFilter.GaussianBlur(radius / step))
    whole = (0, 0, image.width / step, image.height / step)
    return small.resize(image.size, Image.BILINEAR, whole)


def put(image, sprite, x, y):
    """Lays an RGBA sprite on a picture; it may hang over the edge."""
    image.paste(sprite, (round(x), round(y)), sprite)


def still(paint):
    """For backdrops: painted once, then copied."""
    kept = functools.lru_cache(maxsize=2)(paint)
    return functools.wraps(paint)(lambda *a: kept(*a).copy())


# -- colour and light -----------------------------------------------------------

@functools.lru_cache(maxsize=64)
def _ramp(stops, height):
    out = Image.new("RGB", (1, height))
    for y in range(height):
        t = y / max(1, height - 1)
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if t <= b or b == stops[-1][0]:
                out.putpixel((0, y), mix(ca, cb, clamp((t - a) / max(1e-6, b - a))))
                break
    return out


def gradient(stops, width=W, height=H):
    """Top to bottom. stops: [(0..1, colour), ...]"""
    return _ramp(tuple(stops), height).resize((width, height))


@functools.lru_cache(maxsize=256)
def _glow(rx, ry, colour, power):
    ball = Image.radial_gradient("L")  # 0 in the middle, 181 at the edge of the circle
    fall = [round(255 * max(0.0, 1 - i / 179) ** power) for i in range(256)]
    ball = ball.point(fall).resize((rx * 2, ry * 2), Image.BILINEAR)
    return Image.merge("RGB", [ball.point([round(i * c / 255) for i in range(256)])
                               for c in colour])


def glow(image, x, y, r, colour, strength=1.0, ry=None, power=2.0):
    """Adds soft light in place. Strength is rounded, so that flicker can use the cache."""
    level = round(clamp(strength, 0, 2) * 24) / 24
    if level <= 0:
        return image
    rx, ry = max(2, round(r)), max(2, round(ry or r))
    light = _glow(rx, ry, tuple(min(255, round(c * level)) for c in colour[:3]), power)
    x0, y0 = round(x) - rx, round(y) - ry
    box = (max(0, x0), max(0, y0), min(image.width, x0 + 2 * rx), min(image.height, y0 + 2 * ry))
    if box[0] < box[2] and box[1] < box[3]:
        part = light.crop((box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0))
        image.paste(ImageChops.add(image.crop(box), part), box)
    return image


@functools.lru_cache(maxsize=16)
def _ambient(colour, vignette):
    out = Image.new("RGB", (W, H), colour)
    if vignette:
        dark = Image.radial_gradient("L").point(
            [round(255 - vignette * 255 * (i / 255) ** 2.4) for i in range(256)])
        dark = dark.resize((round(W * 1.25), round(H * 1.25))).crop(
            (W // 8, H // 8, W // 8 + W, H // 8 + H))
        out = ImageChops.multiply(out, Image.merge("RGB", [dark] * 3))
    return out


class Light:
    """What falls on the scene: a dim colour everywhere plus lamps. White = colours as painted."""

    def __init__(self, ambient, vignette=0.0):
        self.map = _ambient(tuple(ambient), vignette).copy()

    def lamp(self, x, y, r, colour, strength=1.0, ry=None, power=1.6):
        glow(self.map, x, y, r, colour, strength, ry, power)
        return self

    def on(self, image):
        return ImageChops.multiply(image, self.map)


def shadow(image, x, y, rx, ry, dark=0.5):
    """A soft contact shadow on the ground."""
    ball = _glow(max(2, round(rx * 1.3)), max(2, round(ry * 1.5)), (255, 255, 255), 0.9)
    mask = ball.getchannel(0).point([round(min(255, i * 1.3) * clamp(dark)) for i in range(256)])
    image.paste((8, 8, 20), (round(x) - mask.width // 2, round(y) - mask.height // 2), mask)
    return image


def grain(image, amount=5, seed=1):
    """Fine still texture for backdrops, so flat areas look painted."""
    rng = random.Random(seed)
    small = Image.frombytes("L", (W, H), rng.randbytes(W * H)).filter(ImageFilter.GaussianBlur(0.8))
    small = small.point([round(128 + (i - 128) * amount / 24) for i in range(256)])
    return ImageChops.add(image, Image.merge("RGB", [small] * 3), 1, -128)


def ridge(seed, base, height, step=4, rough=0.5, x0=-8, x1=W + 8):
    """Points of a natural skyline: hills when rough is small, crags when large."""
    rng = random.Random(seed)
    waves = [(rng.uniform(0.6, 1.4) * 2 ** o, rng.uniform(0, 6.3), rough ** o) for o in range(5)]
    total = sum(a for *_, a in waves)
    return [(x, base - height * (0.5 + 0.5 * sum(
        math.sin(x / W * math.tau * f + p) * a for f, p, a in waves) / total))
        for x in range(x0, x1 + 1, step)]


def fill_down(layer, points, colour, bottom=H + 4):
    layer.poly([(points[0][0], bottom), *points, (points[-1][0], bottom)], colour)


# -- talking ----------------------------------------------------------------------

def bubble(image, x, y, string, size=16, tail=None, age=9.0, shout=False):
    """A speech bubble centred on x, y that pops up; `tail` is the point it comes from."""
    grow = clamp(spring(age * 2.2, 1.0, 6.0), 0, 1.15)
    if grow < 0.1:
        return image
    half = text.width(string, size * 2) / 4 + 13
    high = size * 0.98
    x = min(max(x, half + 6), W - 6 - half)
    y = max(y, high + 5)
    w, h = half * grow, high * grow
    ink, paper = (30, 26, 38), (255, 251, 242)
    sheet = Layer((x - half * 1.2 - 6, min(y - high * 1.3 - 4, (tail or (0, y))[1]),
                   x + half * 1.2 + 6, max(y + high * 1.3 + 8, (tail or (0, y))[1] + 2)), 3)

    def shape(grown, colour):
        sheet.rect(x - w - grown, y - h - grown, x + w + grown, y + h + grown, colour,
                   min(h, 11) + grown)
        if tail:
            tx = min(max(tail[0], x - w + 18), x + w - 18)
            tip = (mix(x, tail[0], grow), mix(y, tail[1], grow))
            side = 1 if tail[1] > y else -1
            sheet.poly([(tx - 7 - grown, y + side * (h - 3)), (tx + 7 + grown, y + side * (h - 3)),
                        (tip[0], tip[1] + side * grown)], colour)

    shape(1.8, ink)
    shape(0, (255, 226, 150) if shout else paper)
    letters = size * min(1.0, grow)
    sheet.text(x, y - letters * 0.62, string, letters, ink)
    flat = sheet.flat()
    under = Image.new("RGBA", flat.size, (0, 0, 0, 0))   # a soft shadow below it
    under.putalpha(flat.getchannel("A").filter(ImageFilter.GaussianBlur(2)).point([i // 3 for i in range(256)]))
    put(image, under, sheet.x + 1, sheet.y + 3)
    put(image, flat, sheet.x, sheet.y)
    return image
