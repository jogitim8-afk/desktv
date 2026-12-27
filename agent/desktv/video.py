"""The video screen."""
import io
import re

from PIL import Image, ImageOps

from . import text
from .cinema import Cinema
from .controls import WHITE, badge, bar, clock_time
from .stage import H, W, Layer

FPS = 12
OLD_PICTURE = 1.0   # seconds that the last video's picture may wait for the next one's


def _words(title):
    title = re.sub(r"^\(\d+\)\s*", "", title.casefold())
    return re.sub(r"\s+[-|–—]\s+(youtube|netflix|youtube music|twitch|vimeo)$", "", title).strip()


def same_title(one, other):
    a, b = _words(one), _words(other)
    return bool(a and b) and (a in b or b in a)


def decode(jpeg):
    image = Image.open(io.BytesIO(jpeg))
    return image.convert("RGB")


def fill(image):
    return ImageOps.fit(image, (W, H), Image.BILINEAR)


def panel(image, x0, y0, x1, y1):
    """Dark glass behind small text, readable on any picture."""
    glass = Layer((x0 - 2, y0 - 2, x1 + 2, y1 + 2), 4)
    glass.rect(x0, y0, x1, y1, (18, 14, 24, 190), 8)
    glass.onto(image)


class VideoScreen:
    name = "video"

    def __init__(self, browser):
        self.browser = browser
        self.title_card = Cinema()
        self._number = self._picture = None
        self._title, self._old_until = "", None
        self._rendered = 0.0
        self._bar_until = self._flash_until = 0.0
        self._flash = None

    @property
    def fps(self):
        info = self.browser.video()
        return 8 if info and info["protected"] else FPS

    def render(self, now):
        info = self.browser.video() or {"playing": False, "title": "", "site": "", "pos": 0,
                                        "dur": 0, "protected": False}
        self._take_picture(now, info["title"])
        if info["protected"]:
            image = self.title_card.render(now, info)
        else:
            if self._picture is None:
                image = self.title_card.render(now, info, "Starting…")
            else:
                image = self._picture.copy()
        self._overlay(image, now, info)
        return image

    def _take_picture(self, now, title):
        """Keep the newest picture, but not for long after another video has begun."""
        if now - self._rendered > OLD_PICTURE:  # this screen was away
            self._number = self._picture = self._old_until = None
        elif title and title != self._title and not same_title(title, self._title):
            self._old_until = now + OLD_PICTURE
        self._rendered, self._title = now, title or self._title
        number, jpeg = self.browser.frame()
        if jpeg and number != self._number:
            try:
                self._picture = fill(decode(jpeg))
            except (OSError, ValueError, SyntaxError):
                pass  # a damaged frame: keep the last one
            self._number, self._old_until = number, None
        elif self._old_until and now > self._old_until:
            self._picture = self._old_until = None

    def _name(self, image, info):
        """The show's name, small, in the top left corner."""
        name = " · ".join(filter(None, (info["title"], info.get("episode"))))
        name = text.fit(name, 13, W - 36)
        panel(image, 6, 6, 22 + text.width(name, 13), 27)
        text.draw(image, (14, 9), name, 13, WHITE)

    def _overlay(self, image, now, info):
        if info["site"] == "Netflix" and not info["protected"]:
            self._name(image, info)
        flashing = now < self._flash_until
        if flashing:
            name, x, label = self._flash
            badge(image, name, x, H // 2, 34, label)
        elif not info["playing"] and not info["protected"]:
            badge(image, "pause", W // 2, H // 2, 30)
        if now < self._bar_until and info["dur"] and not info["protected"]:
            panel(image, 6, H - 38, W - 6, H - 6)
            bar(image, 18, W - 18, H - 15, info["pos"] / info["dur"], (255, 170, 92))
            text.draw(image, (16, H - 35), clock_time(info["pos"]), 12, WHITE)
            text.draw(image, (W - 16, H - 35), clock_time(info["dur"]), 12, WHITE, "r")

    def on_tap(self, x, y, now):
        self._bar_until = now + 2.0
        self._flash_until = now + 0.6
        info = self.browser.video()
        jumps = not info or info["site"] != "Netflix"  # its player breaks when moved from outside
        if jumps and x < W // 3:
            self.browser.command("back")
            self._flash = ("", 54, "-10")
        elif jumps and x >= W - W // 3:
            self.browser.command("forward")
            self._flash = ("", W - 54, "+10")
        else:
            self.browser.command("playpause")
            self._flash = ("pause" if info and info["playing"] else "play", W // 2, "")

    def on_boot(self, now):
        pass  # one look only, nothing to switch
