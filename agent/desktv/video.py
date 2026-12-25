"""The video screen and the card for protected videos."""
import io
import math

from PIL import Image, ImageDraw, ImageOps

from . import text
from .draw import H, INK, W, WHITE, Pen, badge, clock_time, progress

FPS = 12


def decode(jpeg):
    image = Image.open(io.BytesIO(jpeg))
    return image.convert("RGB")


def fill(image):
    return ImageOps.fit(image, (W, H), Image.BILINEAR)


class VideoScreen:
    name = "video"

    def __init__(self, browser):
        self.browser = browser
        self.title_card = ProtectedCard()
        self._number = self._picture = None
        self._bar_until = self._flash_until = 0.0
        self._flash = None

    @property
    def fps(self):
        info = self.browser.video()
        return 8 if info and info["protected"] else FPS

    def render(self, now):
        info = self.browser.video() or {"playing": False, "title": "", "site": "", "pos": 0,
                                        "dur": 0, "protected": False}
        number, jpeg = self.browser.frame()
        if info["protected"]:
            image = self.title_card.render(now, info)
        else:
            if jpeg and number != self._number and (info["playing"] or self._picture is None):
                try:
                    self._picture = fill(decode(jpeg))
                except (OSError, ValueError, SyntaxError):
                    pass  # a damaged frame: keep the last one
                self._number = number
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
        pass  # one look only, nothing to switch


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
