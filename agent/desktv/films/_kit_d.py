"""Shared by friday_deploy, space, rubber_duck and clock: round things, textures in perspective, mist."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageFilter

from ..stage import Layer, clamp, mix

LAMP = (-0.46, -0.62, 0.64)  # where the light on a `ball` comes from: left, above, in front


# -- pictures made pixel by pixel (only for things that are kept) -------------------

def paint(width, height, colour_at, mode="RGB"):
    """A picture from a function of (x, y)."""
    out = Image.new(mode, (width, height))
    out.putdata([colour_at(x, y) for y in range(height) for x in range(width)])
    return out


def clouds(width, height, seed, cell=48, octaves=4, wrap=False):
    """Soft cloudy grey noise, 0..255. With `wrap` the left and right side join up."""
    rng = random.Random(seed)
    out = Image.new("L", (width, height), 128)
    for octave in range(octaves):
        step = max(1, cell >> octave)
        cols, rows = max(2, width // step), max(2, height // step + 2)
        small = Image.frombytes("L", (cols, rows), rng.randbytes(cols * rows))
        if wrap:
            wide = Image.new("L", (cols * 3, rows))
            for i in range(3):
                wide.paste(small, (i * cols, 0))
            sheet = wide.resize((width * 3, height), Image.BICUBIC).crop((width, 0, width * 2, height))
        else:
            sheet = small.resize((width, height), Image.BICUBIC)
        out = Image.blend(out, sheet, 0.62 if octave == 0 else 0.5 ** octave * 0.8)
    return out


def levels(image, low, high, top=255):
    """Stretches a grey picture so that low becomes 0 and high becomes `top`."""
    return image.point([round(top * clamp((i - low) / (high - low))) for i in range(256)])


# -- round, shiny things ----------------------------------------------------------------

@functools.lru_cache(maxsize=48)
def ball_skin(colour, dark, shine, size=72):
    """A lit ball: soft shade, light bounced up from below, a highlight and a bright edge."""
    lx, ly, lz = LAMP

    def at(px, py):
        x, y = (px + 0.5) / size * 2 - 1, (py + 0.5) / size * 2 - 1
        r = math.hypot(x, y)
        if r >= 1:
            return (*dark, 0)
        z = math.sqrt(1 - r * r)
        day = clamp((x * lx + y * ly + z * lz) * 0.72 + 0.28)
        bounce = clamp(y) * (1 - z) * 0.45
        gloss = max(0.0, 2 * (x * lx + y * ly + z * lz) * z - lz) ** 26 * shine
        edge = (1 - z) ** 4 * 0.35 * shine
        c = [d + (v - d) * clamp(day + bounce) for d, v in zip(dark, colour)]
        c = [round(min(255, v + (255 - v) * clamp(gloss + edge))) for v in c]
        return (*c, round(255 * clamp((1 - r) * size / 3)))
    return paint(size, size, at, "RGBA")


def ball(sheet, x, y, rx, ry, colour, dark, shine=0.9):
    """Puts a lit ball on a Layer."""
    w, h = max(1, round(rx * 2 * sheet.s)), max(1, round(ry * 2 * sheet.s))
    skin = ball_skin(colour, dark, shine).resize((w, h), Image.BILINEAR)
    lay(sheet, skin, x - rx, y - ry)


def lay(sheet, sprite, x, y):
    """Lays a sprite on a Layer without making holes in what is below it."""
    px, py = round((x - sheet.x) * sheet.s), round((y - sheet.y) * sheet.s)
    left, top = max(0, px), max(0, py)
    right, bottom = min(sheet.image.width, px + sprite.width), min(sheet.image.height, py + sprite.height)
    if left < right and top < bottom:
        sheet.image.alpha_composite(sprite.crop((left - px, top - py, right - px, bottom - py)), (left, top))


def tin(sheet, x, half, top, low, round_by, colour, dark):
    """The side of an upright cylinder, lit from the left. round_by: how far its edges bulge down."""
    slices = max(18, round(half * sheet.s / 3))
    for i in range(slices):
        a, b = -1 + 2 * i / slices, -1 + 2 * (i + 1) / slices
        light = clamp(1 - abs((a + b) / 2 + 0.35) * 0.95) ** 1.4
        light = max(light, 0.35 * clamp(((a + b) / 2 - 0.55) * 3))      # a cool edge on the far side
        da, db = (math.sqrt(max(0, 1 - v * v)) * round_by for v in (a, b))
        sheet.poly([(x + a * half, top + da), (x + b * half + 0.3, top + db), (x + b * half + 0.3, low + db),
                    (x + a * half, low + da)], mix(dark, colour, light))


# -- textures in perspective ----------------------------------------------------------------

def solve(rows):
    """Gauss elimination; every row ends with its right-hand side."""
    n = len(rows)
    for i in range(n):
        best = max(range(i, n), key=lambda r: abs(rows[r][i]))
        rows[i], rows[best] = rows[best], rows[i]
        rows[i] = [v / rows[i][i] for v in rows[i]]
        for r in range(n):
            if r != i and rows[r][i]:
                rows[r] = [a - rows[r][i] * b for a, b in zip(rows[r], rows[i])]
    return [row[-1] for row in rows]


def warp(sheet, texture, corners):
    """Puts a flat texture on a Layer with its corners (top left, top right, bottom right, bottom left)
    at these places."""
    points = sheet.pts(corners)
    x0, y0 = math.floor(min(p[0] for p in points)), math.floor(min(p[1] for p in points))
    x1, y1 = math.ceil(max(p[0] for p in points)), math.ceil(max(p[1] for p in points))
    size = (min(texture.width, max(2, 2 * (x1 - x0))), min(texture.height, max(2, 2 * (y1 - y0))))
    texture = texture.convert("RGBA").resize(size, Image.LANCZOS)
    left, top = max(0, x0), max(0, y0)
    w, h = min(sheet.image.width, x1) - left, min(sheet.image.height, y1) - top
    if w < 1 or h < 1:
        return
    rows = []
    for (x, y), (u, v) in zip(points, ((0, 0), (size[0], 0), size, (0, size[1]))):
        x, y = x - left, y - top
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]]
    flat = texture.transform((w, h), Image.PERSPECTIVE, solve(rows), Image.BICUBIC)
    sheet.image.alpha_composite(flat, (left, top))


# -- Clawd as a solid thing -------------------------------------------------------------------

def solid(clawd, top, bottom, lit, dark, way=-1, strength=0.55):
    """Shades him from above and rounds his edges softly. lit, dark: colour of the lamp and of the
    shade; way: the side the lamp is on (-1 left, 1 right)."""
    clawd.light(top=top, bottom=bottom)
    u = clawd.u
    clawd.layer.rim(way * 0.42 * u, -0.5 * u, dark, strength, 0.34 * u)
    clawd.layer.rim(-way * 0.3 * u, 0.34 * u, lit, strength, 0.24 * u)
    clawd.layer.rim(-way * 0.9, 1.0, lit, min(1.0, strength * 1.5), 0.3)
    return clawd


# -- light and air -------------------------------------------------------------------------

def shine(image, light, strength=1.0):
    """Adds a picture of light."""
    if strength < 1:
        light = light.point([round(i * max(0, strength)) for i in range(256)] * 3)
    return ImageChops.add(image, light)


def drifting(sheet, shift, width):
    """A window on a wide, wrapping grey picture."""
    shift = shift % sheet.width
    out = Image.new("L", (width, sheet.height))
    for x in (-shift, sheet.width - shift):
        out.paste(sheet, (round(x), 0))
    return out


def soft(mask, blur):
    return mask.filter(ImageFilter.GaussianBlur(blur))


# -- a mug, seen a little from above --------------------------------------------------------

def mug(x, y, size, tilt=0.0, colour=(236, 240, 246), dark=(120, 132, 164), side=1, full=True):
    """A Layer with a glazed mug around (x, y). size: half its height. side: where the handle is."""
    c, s = math.cos(tilt), math.sin(tilt)
    reach = size * 2.4

    def p(px, py):
        return x + (px * c - py * s) * size, y + (px * s + py * c) * size

    def oval(cy, rx, ry, n=24):
        return [p(rx * math.cos(i / n * math.tau), cy + ry * math.sin(i / n * math.tau)) for i in range(n)]

    sheet = Layer((x - reach, y - reach, x + reach, y + reach), 3)
    loop = [p(side * (0.72 + 0.62 * math.sin(a / 10 * math.pi)), -0.45 + a / 10 * 1.0) for a in range(11)]
    sheet.line(loop, mix(dark, colour, 0.45), size * 0.3)
    sheet.line(loop, mix(dark, colour, 0.9), size * 0.12)
    slices = 14
    for i in range(slices):
        a, b = -1 + 2 * i / slices, -1 + 2 * (i + 1) / slices + 0.02
        light = clamp(0.95 - abs((a + b) / 2 + 0.42) ** 1.4 * 0.8)
        foot = [0.9 + 0.17 * math.sqrt(max(0, 1 - v * v)) for v in (a, b)]
        sheet.poly([p(a * 0.86, -0.8), p(b * 0.86, -0.8), p(b * 0.76, foot[1]), p(a * 0.76, foot[0])],
                   mix(dark, colour, light))
    sheet.poly(oval(-0.8, 0.88, 0.26), mix(colour, (255, 255, 255), 0.5))
    sheet.poly(oval(-0.78, 0.76, 0.19), (74, 44, 34) if full else mix(dark, colour, 0.25))
    if full:
        sheet.poly(oval(-0.73, 0.6, 0.12), (122, 74, 50))
    sheet.line([p(-0.52, -0.42), p(-0.47, 0.6)], (255, 255, 255), size * 0.09)
    return sheet
