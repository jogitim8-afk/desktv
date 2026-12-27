"""Paint box for bug_chase, fishing and balloon: round shading, curves, leaves, wide sheets."""
import functools
import math

from PIL import Image, ImageChops, ImageDraw

from ..stage import H, W, Layer, clamp, ease, mix, soften

kept = functools.lru_cache(maxsize=4)      # for sheets that are painted once and only looked at


def keys(t, *frames):
    """Eased between (time, value) pairs; holds the first and the last."""
    if t <= frames[0][0]:
        return frames[0][1]
    for (t0, a), (t1, b) in zip(frames, frames[1:]):
        if t < t1:
            return mix(a, b, ease((t - t0) / (t1 - t0)))
    return frames[-1][1]


def bump(t, start, end):
    """0, up to 1 and back to 0."""
    return math.sin(clamp((t - start) / (end - start)) * math.pi)


def curve(points, steps=6, closed=False):
    """A smooth line through all the points."""
    n = len(points)
    p = (lambda i: points[i % n]) if closed else (lambda i: points[min(max(i, 0), n - 1)])
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = p(i - 1), p(i), p(i + 1), p(i + 2)
        for k in range(steps):
            u = k / steps
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * u
                                    + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u
                                    + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3) for j in (0, 1)))
    return out if closed else out + [points[-1]]


def ribbon(points, widths):
    """The two sides of a line that changes thickness. widths: one half width per point."""
    left, right = [], []
    for i, (x, y) in enumerate(points):
        (ax, ay), (bx, by) = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        far = math.hypot(bx - ax, by - ay) or 1
        nx, ny = (by - ay) / far * widths[i], (ax - bx) / far * widths[i]
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left, right


# -- round shading --------------------------------------------------------------

@functools.lru_cache(maxsize=64)
def _tables(stops):
    """Colour stops over 0..1 as three lookup tables; 1 is at 181, see `radial`."""
    out = [[], [], []]
    for i in range(256):
        v = i / 181
        colour = stops[-1][1]
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if v <= b:
                colour = mix(ca, cb, clamp((v - a) / (b - a)))
                break
        for band, c in zip(out, colour):
            band.append(c)
    return out


def radial(size, x, y, rx, ry, stops):
    """A picture coloured by the distance from x, y: stops go from 0 there to 1 on the ellipse."""
    a, e = 128 / rx, 128 / ry
    ball = Image.radial_gradient("L").transform(
        size, Image.AFFINE, (a, 0, 128 - x * a, 0, e, 128 - y * e), Image.BILINEAR, fillcolor=255)
    return Image.merge("RGB", [ball.point(band) for band in _tables(tuple(stops))])


def recolour(layer, picture):
    """Fills all that is drawn on a layer with a picture; the shape stays."""
    picture.putalpha(layer.image.getchannel("A"))
    layer.image = picture
    layer.d = ImageDraw.Draw(picture)


def skin(layer, x, y, rx, ry, stops):
    """Gives all that is drawn on a layer round shading, lightest at x, y."""
    (px, py), = layer.pts([(x, y)])
    recolour(layer, radial(layer.image.size, px, py, rx * layer.s, ry * layer.s, stops))


def clip(layer, top, blur=0.0):
    """Lays the sheet `top` (same box and scale) on a layer, only where the layer is painted."""
    sheet = top.image
    if blur:
        sheet = soften(sheet.convert("RGBa"), blur * top.s).convert("RGBA")
    sheet.putalpha(ImageChops.multiply(sheet.getchannel("A"), layer.image.getchannel("A")))
    layer.image.alpha_composite(sheet)


def like(layer):
    """An empty sheet with the same box and scale."""
    return Layer((layer.x, layer.y, layer.x + layer.w, layer.y + layer.h), layer.s)


def trim(layer, screen=(W, H)):
    """Cuts a sheet down to what is painted and on the screen, so that light and blur are quick."""
    x0, y0, x1, y1 = layer.image.getbbox() or (0, 0, 1, 1)
    s = layer.s
    x0, y0 = max(x0 // s, -layer.x, 0), max(y0 // s, -layer.y, 0)
    x1, y1 = min(-(-x1 // s), screen[0] - layer.x), min(-(-y1 // s), screen[1] - layer.y)
    layer.w, layer.h = max(1, x1 - x0), max(1, y1 - y0)
    layer.image = layer.image.crop((x0 * s, y0 * s, (x0 + layer.w) * s, (y0 + layer.h) * s))
    layer.d = ImageDraw.Draw(layer.image)
    layer.x, layer.y = layer.x + x0, layer.y + y0


@functools.lru_cache(maxsize=256)
def _puff(rx, ry, level):
    ball = Image.radial_gradient("L").point(
        [round(255 * level / 24 * max(0.0, 1 - i / 179) ** 1.3) for i in range(256)])
    return ball.resize((rx * 2, ry * 2), Image.BILINEAR)


def puff(image, x, y, r, colour, alpha=1.0, ry=None):
    """A soft ball of dust, mist or cloud, in place."""
    level = round(clamp(alpha) * 24)
    if level:
        mask = _puff(max(2, round(r)), max(2, round(ry or r)), level)
        image.paste(colour, (round(x) - mask.width // 2, round(y) - mask.height // 2), mask)


# -- things that grow -------------------------------------------------------------

def blade(layer, root, tip, wide, dark, light, bend=0.0, steps=10):
    """A leaf of grass: a lit half and a shaded half, darker at the root, bending sideways."""
    (x0, y0), (x1, y1) = root, tip
    middle = ((x0 + x1) / 2 - bend, (y0 + y1) / 2 - abs(bend) * 0.3)
    line = [((1 - v) ** 2 * x0 + 2 * v * (1 - v) * middle[0] + v * v * x1,
             (1 - v) ** 2 * y0 + 2 * v * (1 - v) * middle[1] + v * v * y1)
            for v in (i / steps for i in range(steps + 1))]
    left, right = ribbon(line, [wide * (0.62 + 0.38 * math.sin(min(1, v * 2.2) * 1.57)) * (1 - v ** 2.6) + 0.15
                                for v in (i / steps for i in range(steps + 1))])
    for i in range(steps):
        v = (i + 0.5) / steps
        layer.poly([left[i], left[i + 1], line[i + 1], line[i]], mix(dark, light, 0.25 + 0.75 * v))
        layer.poly([right[i], right[i + 1], line[i + 1], line[i]], mix(dark, light, 0.62 * v))
    return line


def dew(sheet, x, y, r, tint=(120, 170, 90)):
    """A drop of water: dark where the light goes in, bright where it comes out."""
    ball = Layer((x - r - 1, y - r - 1, x + r + 1, y + r + 1), sheet.s)
    ball.ellipse(x, y, r, r * 0.96, tint)
    skin(ball, x + r * 0.35, y + r * 0.5, r * 1.55, r * 1.5,
         ((0, mix(tint, (255, 255, 235), 0.85)), (0.45, tint), (1, mix(tint, (10, 40, 30), 0.65))))
    ball.ellipse(x - r * 0.38, y - r * 0.42, r * 0.24, r * 0.2, (255, 255, 255))
    sheet.image.alpha_composite(ball.image, ((ball.x - sheet.x) * sheet.s, (ball.y - sheet.y) * sheet.s))


# -- wide sheets and turned sprites --------------------------------------------------

def pan(image, sheet, x, period=0):
    """Shows the part of a wide sheet that starts at x; with a period it repeats for ever."""
    x = round(x % period if period else x)
    part = sheet.crop((x, 0, x + image.width, sheet.height))
    if period and x + image.width > period:
        part.paste(sheet.crop((0, 0, x + image.width - period, sheet.height)), (period - x, 0))
    image.paste(part, (0, 0), part if part.mode == "RGBA" else None)


def turned(sprite, sx, sy, angle):
    """A sprite made smaller or bigger and turned (radians, clockwise) round its middle."""
    rough = int(0.75 / max(sx, sy) + 0.01)  # shrink the bulk first, fine lines would flicker
    if rough > 1:
        sprite, sx, sy = sprite.reduce(rough), sx * rough, sy * rough
    c, s = math.cos(angle), math.sin(angle)
    w, h = sprite.width * sx, sprite.height * sy
    wide = math.ceil(abs(w * c) + abs(h * s)) + 2
    high = math.ceil(abs(w * s) + abs(h * c)) + 2
    return sprite.transform((wide, high), Image.AFFINE, (
        c / sx, s / sx, sprite.width / 2 - (c * wide + s * high) / 2 / sx,
        -s / sy, c / sy, sprite.height / 2 - (c * high - s * wide) / 2 / sy), Image.BICUBIC)
