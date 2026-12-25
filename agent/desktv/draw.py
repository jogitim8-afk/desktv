"""Drawing bits shared by the screens. Everything is flat colour with dark ink lines."""
import math

from PIL import Image, ImageDraw

from . import text

W, H = 320, 240
INK = (38, 26, 36)
WHITE = (255, 252, 244)
ORANGE = (240, 128, 56)


class Pen:
    """Draws in screen pixels on a double-size canvas, for smooth edges."""
    S = 2

    def __init__(self, background=(0, 0, 0), image=None):
        self.image = (image.resize((W * 2, H * 2)) if image else
                      Image.new("RGB", (W * 2, H * 2), background))
        self.d = ImageDraw.Draw(self.image)

    def finish(self):
        return self.image.reduce(2)

    def _box(self, x0, y0, x1, y1):
        s = self.S
        return [min(x0, x1) * s, min(y0, y1) * s, max(x0, x1) * s, max(y0, y1) * s]

    def rect(self, box, fill=None, outline=None, width=2, radius=0):
        self.d.rounded_rectangle(self._box(*box), radius * self.S, fill, outline,
                                 int(width * self.S))

    def ellipse(self, x, y, rx, ry, fill=None, outline=None, width=2):
        self.d.ellipse(self._box(x - rx, y - ry, x + rx, y + ry), fill, outline,
                       int(width * self.S))

    def arc(self, x, y, rx, ry, start, end, fill=INK, width=2):
        self.d.arc(self._box(x - rx, y - ry, x + rx, y + ry), start, end, fill,
                   int(width * self.S))

    def poly(self, points, fill=None, outline=None, width=2):
        pts = [(x * self.S, y * self.S) for x, y in points]
        if fill:
            self.d.polygon(pts, fill)
        if outline:
            self.d.line(pts + pts[:2], outline, int(width * self.S), joint="curve")

    def line(self, points, fill=INK, width=3):
        """A thick line with round ends."""
        pts = [(x * self.S, y * self.S) for x, y in points]
        w = int(width * self.S)
        self.d.line(pts, fill, w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill)

    def text(self, xy, string, size, fill=INK, anchor="m", **style):
        if "stroke_width" in style:
            style["stroke_width"] *= self.S
        text.draw(self.d, (xy[0] * self.S, xy[1] * self.S), string, size * self.S, fill,
                  anchor, **style)


def clock_time(seconds):
    s = max(0, int(seconds or 0))
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def progress(d, box, part, colour=ORANGE):
    """d is an ImageDraw at screen size."""
    x0, y0, x1, y1 = box
    r = (y1 - y0) // 2
    d.rounded_rectangle(box, r, (70, 58, 68), INK, 1)
    x = x0 + (x1 - x0) * min(1.0, max(0.0, part))
    if x - x0 >= 2 * r:
        d.rounded_rectangle((x0, y0, x, y1), r, colour, INK, 1)
    d.ellipse((x - r - 2, y0 - 2, x + r + 2, y1 + 2), WHITE, INK, 2)


def icon(d, name, x, y, size, fill=WHITE):
    """play, pause, prev, next, centred on x, y. d is an ImageDraw."""
    s = size / 2

    def tri(cx, w, direction):
        d.polygon([(cx - direction * w, y - s), (cx + direction * w, y),
                   (cx - direction * w, y + s)], fill)

    if name == "play":
        tri(x + s * 0.15, s * 0.75, 1)
    elif name == "pause":
        for off in (-0.55, 0.55):
            d.rounded_rectangle((x + off * s - s * 0.28, y - s, x + off * s + s * 0.28, y + s),
                                2, fill)
    elif name in ("next", "prev"):
        way = 1 if name == "next" else -1
        tri(x - way * s * 0.35, s * 0.55, way)
        d.rounded_rectangle((x + way * s * 0.55 - 2, y - s, x + way * s * 0.55 + 3, y + s), 2, fill)


def badge(image, name, x, y, radius=30, label=""):
    """A round sticker with an icon or a short label, used for touch feedback."""
    d = ImageDraw.Draw(image)
    d.ellipse((x - radius, y - radius, x + radius, y + radius), INK, WHITE, 3)
    if label:
        text.draw(d, (x, y - radius * 0.35), label, int(radius * 0.7), WHITE, "m")
    else:
        icon(d, name, x, y, radius * 0.95)


def star(cx, cy, r, rays=9, depth=0.3, turn=0.0, sx=1.0, sy=1.0):
    """Outline of a chunky spark: rounded rays of slightly uneven length."""
    pts = []
    for i in range(rays * 10):
        a = turn + i / (rays * 10) * math.tau
        phase = (i % 10) / 10
        ray = i // 10
        bump = math.sin(phase * math.pi) ** 0.8
        length = r * (1 - depth + depth * bump * (1.18 if ray % 2 else 0.95) * 1.35)
        pts.append((cx + math.cos(a) * length * sx, cy + math.sin(a) * length * sy))
    return pts
