"""The video screen, the cartoon effect and the card for protected videos."""
import io
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from . import text
from .draw import H, INK, W, WHITE, Pen, badge, clock_time, progress

MODES = ("cartoon-fill", "cartoon-fit", "plain-fill")
LABELS = {"cartoon-fill": "Cartoon {}", "cartoon-fit": "Cartoon, whole picture",
          "plain-fill": "Plain"}
PLAIN_FPS = 12


def _bands(levels, soft, mix):
    """A tone curve with flat steps and short ramps between them (ramps stop flicker).
    `mix` is how much of the steps to use: the rest is the true brightness."""
    table = []
    for v in range(256):
        x = v / 255 * (levels - 1)
        step = math.floor(x)
        t = min(1.0, max(0.0, (x - step - 0.5) / soft + 0.5))
        value = (step + t * t * (3 - 2 * t)) / (levels - 1) * 255
        m = mix * min(1.0, v / 100)  # shadows keep their detail
        table.append(round(value * m + v * (1 - m)))
    return table


LUMA = _bands(7, 0.35, 0.6)
# A touch more colour. Never round these to steps: that turns skin yellow and greys green.
CHROMA = [min(255, max(0, round(128 + (v - 128) * 1.12))) for v in range(256)]
# How much darker than its surroundings a pixel must be to get ink: soft start at 6.
INK_CURVE = [min(255, max(0, (v - 6) * 40)) for v in range(256)]
# No lines in near black, where they would only be noise.
NOT_DARK = [min(255, max(0, (v - 28) * 10)) for v in range(256)]
# Ink this crowded (0-255, averaged over a small area) is texture, not an outline.
CALM = [min(255, max(0, 255 - (v - 34) * 9)) for v in range(256)]
# A line fills about a third of a 9x9 square around it, a speck half as much.
LONG = [min(255, max(0, (v - 46) * 12)) for v in range(256)]
BOLD_CURVE = [min(255, max(0, (v - 9) * 26)) for v in range(256)]
MOVED = [255 if v > 7 else 0 for v in range(256)]


def _mesh(seed, cell=40, amount=1.3):
    """Image.MESH data that nudges a grid by about a pixel: one hand-drawn 'take'."""
    rng = random.Random(seed)
    nudge = {(x, y): (rng.uniform(-amount, amount), rng.uniform(-amount, amount))
             for x in range(0, W + 1, cell) for y in range(0, H + 1, cell)}
    mesh = []
    for x in range(0, W, cell):
        for y in range(0, H, cell):
            quad = []
            for cx, cy in ((x, y), (x, y + cell), (x + cell, y + cell), (x + cell, y)):
                quad += [cx + nudge[cx, cy][0], cy + nudge[cx, cy][1]]
            mesh.append(((x, y, x + cell, y + cell), quad))
    return mesh


WOBBLES = [_mesh(seed) for seed in (1, 2, 3)]


class Cartoon:
    """Turns successive frames into drawings. Keeps still areas perfectly still."""

    def __init__(self, wobble=True):
        self.wobble = wobble
        self.held = None
        self.pose = 0

    def reset(self):
        self.held = None

    def __call__(self, frame):
        """frame: RGB, any size up to 320x240. Returns the same size."""
        size = frame.size
        half = frame.resize((size[0] // 2, size[1] // 2), Image.BOX)
        half = half.filter(ImageFilter.MedianFilter(3))
        if self.held is not None and self.held.size == half.size:
            # Sensor and codec noise must not redraw the picture: take only what moved.
            r, g, b = ImageChops.difference(half, self.held).split()
            moved = ImageChops.lighter(ImageChops.lighter(r, g), b).point(MOVED)
            half = Image.composite(half, self.held, moved.filter(ImageFilter.MaxFilter(3)))
        self.held = half
        self.pose += 1

        # Colour: smooth at half size, enlarge, then cut into flat bands, which gives
        # round, clean shapes. Only brightness is banded, so hues stay true.
        smooth = half.resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.1))
        y, cb, cr = smooth.convert("YCbCr").split()
        flat = Image.merge("YCbCr", (y.point(LUMA), cb.point(CHROMA),
                                     cr.point(CHROMA))).convert("RGB")

        # Ink: where a pixel is darker than its neighbourhood (the dark side of an edge).
        gray = frame.convert("L").filter(ImageFilter.MedianFilter(3))
        fine = gray.filter(ImageFilter.GaussianBlur(0.7))
        wide = gray.filter(ImageFilter.GaussianBlur(2.4))
        lines = ImageChops.subtract(wide, fine).point(INK_CURVE)
        lines = ImageChops.multiply(lines, wide.point(NOT_DARK))
        lines = lines.filter(ImageFilter.MedianFilter(3))  # drops specks
        lines = ImageChops.multiply(lines, lines.filter(ImageFilter.BoxBlur(4)).point(LONG))
        # Leaves, grass and hair would turn into blots: there, only big shapes get a line.
        calm = lines.filter(ImageFilter.BoxBlur(9)).point(CALM).filter(ImageFilter.BoxBlur(3))
        bold = ImageChops.subtract(gray.filter(ImageFilter.GaussianBlur(7)),
                                   gray.filter(ImageFilter.GaussianBlur(2.6))).point(BOLD_CURVE)
        bold = ImageChops.multiply(bold, wide.point(NOT_DARK)).point(lambda v: v * 7 // 10)
        lines = Image.composite(lines, bold, calm)
        if self.wobble and size == (W, H):
            lines = lines.transform(size, Image.MESH, WOBBLES[self.pose % 3], Image.BILINEAR)
        flat.paste(INK, (0, 0), lines)
        return flat


def decode(jpeg):
    image = Image.open(io.BytesIO(jpeg))
    return image.convert("RGB")


def fill(image):
    return ImageOps.fit(image, (W, H), Image.BILINEAR)


class VideoScreen:
    name = "video"

    def __init__(self, browser, settings):
        self.browser = browser
        fps = settings["cartoon_fps"]
        # What BOOT steps through: (mode, pictures per second).
        self.presets = [("cartoon-fill", 12), ("cartoon-fill", fps if fps < 12 else 8),
                        ("cartoon-fit", fps), ("plain-fill", PLAIN_FPS)]
        self.preset = next(i for i, (mode, rate) in enumerate(self.presets)
                           if mode == settings["video_mode"]
                           and (mode != "cartoon-fill" or (rate == 12) == (fps == 12)))
        self.mode = settings["video_mode"]
        self.cartoon = Cartoon(settings["wobble"])
        self.title_card = ProtectedCard()
        self._key = self._picture = None
        self._bar_until = self._label_until = self._flash_until = 0.0
        self._flash = None

    @property
    def fps(self):
        info = self.browser.video()
        if info and info["protected"]:
            return 8
        return self.presets[self.preset][1]

    def _draw_frame(self, frame):
        if self.mode == "plain-fill":
            return fill(frame)
        if self.mode == "cartoon-fill":
            return self.cartoon(fill(frame))
        inner = ImageOps.contain(frame, (W, H), Image.BILINEAR)
        inner = inner.crop((0, 0, inner.width & ~1, inner.height & ~1))
        canvas = Image.new("RGB", (W, H), (0, 0, 0))
        canvas.paste(self.cartoon(inner), ((W - inner.width) // 2, (H - inner.height) // 2))
        return canvas

    def render(self, now):
        info = self.browser.video() or {"playing": False, "title": "", "site": "", "pos": 0,
                                        "dur": 0, "protected": False}
        number, jpeg = self.browser.frame()
        if info["protected"]:
            image = self.title_card.render(now, info)
        else:
            key = (number, self.mode)
            if jpeg and key != self._key and (info["playing"] or self._picture is None
                                              or self._key[1] != self.mode):
                try:
                    self._picture = self._draw_frame(decode(jpeg))
                except (OSError, ValueError, SyntaxError):
                    pass  # a damaged frame: keep the last one
                self._key = key
            if self._picture is None:
                image = self.title_card.render(now, info, "Starting…")
            else:
                image = self._picture.copy()
        self._overlay(image, now, info)
        return image

    def _overlay(self, image, now, info):
        flashing = now < self._flash_until
        if flashing:
            name, x, label = self._flash
            badge(image, name, x, H // 2, 34, label)
        elif not info["playing"] and not info["protected"]:
            badge(image, "pause", W // 2, H // 2, 30)
        d = ImageDraw.Draw(image)
        if now < self._bar_until and info["dur"] and not info["protected"]:
            d.rounded_rectangle((6, H - 34, W - 6, H - 5), 9, INK)
            progress(d, (14, H - 15, W - 14, H - 9), info["pos"] / info["dur"])
            text.draw(d, (14, H - 32), clock_time(info["pos"]), 12, WHITE)
            text.draw(d, (W - 14, H - 32), clock_time(info["dur"]), 12, WHITE, "r")
        if now < self._label_until and not info["protected"]:
            label = LABELS[self.mode].format(self.presets[self.preset][1])
            w = text.width(label, 16) + 24
            d.rounded_rectangle(((W - w) / 2, 8, (W + w) / 2, 34), 13, INK, WHITE, 2)
            text.draw(d, (W / 2, 12), label, 16, WHITE, "m")

    def on_tap(self, x, y, now):
        self._bar_until = now + 2.0
        self._flash_until = now + 0.6
        info = self.browser.video()
        if x < W // 3:
            self.browser.command("back")
            self._flash = ("", 54, "-10")
        elif x >= W - W // 3:
            self.browser.command("forward")
            self._flash = ("", W - 54, "+10")
        else:
            self.browser.command("playpause")
            self._flash = ("pause" if info and info["playing"] else "play", W // 2, "")

    def on_boot(self, now):
        self.preset = (self.preset + 1) % len(self.presets)
        self.mode = self.presets[self.preset][0]
        self.cartoon.reset()
        self._label_until = now + 1.5


class ProtectedCard:
    """'Now playing' with a popping popcorn bucket, for when there is no picture."""

    def render(self, now, info, note=""):
        step = int(now * 8)
        pen = Pen((48, 30, 62))
        for i in range(12):  # slow spotlight rays behind the bucket
            a = i / 12 * math.tau + step * 0.015
            pen.poly([(70, 150), (70 + 420 * math.cos(a), 150 + 420 * math.sin(a)),
                      (70 + 420 * math.cos(a + 0.26), 150 + 420 * math.sin(a + 0.26))],
                     (60, 38, 76))
        self._popcorn(pen, step)
        pen.text((228, 22), note or ("NOW PLAYING" if info["playing"] else "PAUSED"), 15,
                 (255, 200, 90))
        y = 50
        for line in text.wrap(info["title"] or "Something good", 40, 2 * 166, 4):
            pen.text((228, y), line, 20, WHITE)
            y += 25
        if info["site"]:
            pen.text((228, y + 4), text.fit(info["site"], 28, 2 * 160), 14, (190, 170, 205))
        image = pen.finish()
        if info["dur"]:
            d = ImageDraw.Draw(image)
            progress(d, (146, 196, 308, 204), info["pos"] / info["dur"])
            text.draw(d, (146, 211), clock_time(info["pos"]), 14, WHITE)
            text.draw(d, (308, 211), clock_time(info["dur"]), 14, WHITE, "r")
        return image

    def _popcorn(self, pen, step):
        def kernel(x, y, r):
            for dx, dy in ((-0.7, 0), (0.7, 0), (0, -0.7), (0, 0.4)):
                pen.ellipse(x + dx * r, y + dy * r, r, r, outline=INK, width=2.5)
            for dx, dy in ((-0.7, 0), (0.7, 0), (0, -0.7), (0, 0.4)):
                pen.ellipse(x + dx * r, y + dy * r, r - 2, r - 2, (255, 236, 170))

        for i in range(5):  # flying kernels, each on its own loop
            t = ((step + i * 5) % 16) / 16
            x = 70 + (i - 2) * 30 * t * 1.2
            y = 128 - math.sin(t * math.pi) * (58 + i % 3 * 16)
            kernel(x, y, 6)
        for i in range(9):
            kernel(34 + i * 9, 134 - (i % 3) * 7, 9)
        pen.poly([(24, 140), (116, 140), (104, 222), (36, 222)], (232, 62, 60))
        for i in (1, 3):
            pen.poly([(24 + i * 18.4, 140), (24 + (i + 1) * 18.4, 140),
                      (36 + (i + 1) * 13.6, 222), (36 + i * 13.6, 222)], WHITE)
        pen.poly([(24, 140), (116, 140), (104, 222), (36, 222)], outline=INK, width=3)
        blink = step % 24 == 0
        for x in (56, 84):
            if not blink:
                pen.ellipse(x, 172, 8, 9, WHITE, INK)
            if blink:
                pen.arc(x, 170, 8, 5, 20, 160, INK, 3)
            else:
                pen.ellipse(x + 2, 169, 3.5, 4, INK)
        pen.arc(70, 185, 12, 9, 20, 160, INK, 3)
