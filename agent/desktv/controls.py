"""Buttons, bars and touch feedback, shared by the music and the video screen."""
import functools

from .stage import Layer, clamp, put

WHITE = (255, 252, 244)


def clock_time(seconds):
    seconds = max(0, int(seconds))
    h, m, s = seconds // 3600, seconds % 3600 // 60, seconds % 60
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def icon(layer, name, x, y, size, colour=WHITE):
    """play, pause, prev or next, centred on x, y."""
    s = size / 2

    def triangle(cx, w):
        layer.poly([(cx - w, y - s), (cx + w, y), (cx - w, y + s)], colour)

    if name == "play":
        triangle(x + s * 0.15, s * 0.8)
    elif name == "pause":
        for side in (-0.52, 0.52):
            layer.rect(x + (side - 0.27) * s, y - s, x + (side + 0.27) * s, y + s, colour, s * 0.18)
    elif name in ("next", "prev"):
        way = 1 if name == "next" else -1
        for at in (-0.72, 0.18):
            triangle(x + way * at * s, way * s * 0.45)
        layer.rect(x + way * s * 0.72, y - s, x + way * s * 0.98, y + s, colour)


def bar(image, x0, x1, y, part, colour, thick=4):
    """A progress bar with a round handle."""
    part = clamp(part)
    sheet = Layer((x0 - 8, y - 8, x1 + 8, y + 8), 4)
    half = thick / 2
    sheet.rect(x0, y - half, x1, y + half, (128, 122, 134), half)
    x = x0 + (x1 - x0) * part
    if x - x0 > thick:
        sheet.rect(x0, y - half, x, y + half, colour, half)
    sheet.ellipse(x, y, thick * 1.15, thick * 1.15, WHITE)
    sheet.onto(image)


@functools.lru_cache(maxsize=16)
def _badge(name, radius, label):
    size = radius + 8
    under = Layer((-size, -size, size, size), 2)
    under.ellipse(0, 2, radius, radius, (0, 0, 0, 120))
    out = under.flat(blur=3)
    glass = Layer((-size, -size, size, size), 4)
    glass.ellipse(0, 0, radius, radius, (24, 20, 30, 205))
    glass.ring(0, 0, radius, radius, (255, 255, 255, 120), 1.2)
    if label:
        glass.text(0, -radius * 0.36, label, radius * 0.7, WHITE)
    else:
        icon(glass, name, 0, 0, radius * 0.85)
    out.alpha_composite(glass.flat())
    return out


def badge(image, name, x, y, radius=30, label=""):
    """A round glass sign with an icon or a short label."""
    put(image, _badge(name, radius, label), x - radius - 8, y - radius - 8)
