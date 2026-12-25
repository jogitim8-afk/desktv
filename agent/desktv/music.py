"""The music screen: the album cover with its record spinning behind it, or (BOOT) a big
record wearing the cover. Without a cover it is always the record."""
import colorsys
import math
import time

from PIL import Image, ImageDraw, ImageOps

from . import text
from .draw import H, INK, ORANGE, W, WHITE, Pen, clock_time, icon, progress

CX, CY, R, LABEL = 90, 94, 82, 43
TURN_STEPS = 24                       # poses in one turn of the record
BUTTONS = (("prev", 54), ("play", 160), ("next", 266))  # centres; each 90 wide
TEXT_X, TEXT_W = 186, 126
SIDE, COVER_X, COVER_Y = 142, 10, 22   # the album cover
DISC_R, DISC_OUT, DISC_IN = 64, 112, 84  # the record behind it: centre x playing / paused


def palette(art):
    """(background, stripe, accent) taken from the art."""
    if art is None:
        return (44, 66, 92), (52, 77, 106), ORANGE
    small = art.resize((48, 48)).quantize(6)
    colours = small.getpalette()
    best = max(small.getcolors(), key=lambda c: c[0] * (0.15 + colorsys.rgb_to_hsv(
        *(v / 255 for v in colours[c[1] * 3:c[1] * 3 + 3]))[1]))[1]
    h, s, _ = colorsys.rgb_to_hsv(*(v / 255 for v in colours[best * 3:best * 3 + 3]))

    def rgb(sat, val):
        return tuple(round(v * 255) for v in colorsys.hsv_to_rgb(h, sat, val))

    grey = s < 0.12
    return (rgb(min(s, 0.6), 0.34), rgb(min(s, 0.6), 0.40),
            (235, 232, 224) if grey else rgb(max(s, 0.65), 1.0))


def default_label():
    size = LABEL * 4
    image = Image.new("RGB", (size, size), ORANGE)
    d = ImageDraw.Draw(image)
    c = size / 2
    for i in range(8):
        d.pieslice((0, 0, size, size), i * 45, i * 45 + 22, (250, 196, 84))
    d.ellipse((c - 46, c - 46, c + 46, c + 46), WHITE, INK, 6)
    d.ellipse((c - 6, c + 2, c + 22, c + 24), INK)   # a note
    d.line((c + 19, c + 14, c + 19, c - 30), INK, 7)
    d.line((c + 19, c - 30, c + 32, c - 18), INK, 7)
    return image


class MusicScreen:
    name = "music"
    fps = 12

    def __init__(self, command):
        self.command = command  # command("prev" | "playpause" | "next")
        self.info = {"title": "", "artist": "", "pos": 0, "dur": 0, "playing": False,
                     "art": None, "at": 0}
        self._track = None
        self._pressed, self._pressed_until = None, 0.0
        self._last_step = 0
        self._turn = 0
        self.big_cover = True
        self._disc_x = DISC_IN

    def show(self, info):
        self.info = info
        track = (info["title"], info["artist"], info.get("album"), id(info["art"]))
        if track != self._track:
            self._track = track
            self._since = time.monotonic()
            self._build(info)

    def _build(self, info):
        """Everything that stays the same for this track."""
        background, stripe, self.accent = palette(info["art"])
        pen = Pen(background)
        self.cover = self._cover(info["art"]) if self.big_cover and info["art"] else None
        for i in range(18):
            a, b = i / 18 * math.tau, (i + 0.5) / 18 * math.tau
            pen.poly([(CX, CY), (CX + 500 * math.cos(a), CY + 500 * math.sin(a)),
                      (CX + 500 * math.cos(b), CY + 500 * math.sin(b))], stripe)
        if not self.cover:
            pen.ellipse(CX + 5, CY + 6, R, R, tuple(v // 2 for v in background))
            pen.ellipse(CX, CY, R, R, (30, 24, 34), INK, 3)
            for r in range(LABEL + 7, R - 4, 6):
                pen.ellipse(CX, CY, r, r, outline=(56, 48, 62), width=1)
            for start in (200, 20):  # light on the vinyl does not turn
                for r in range(LABEL + 10, R - 6, 6):
                    pen.arc(CX, CY, r, r, start, start + 34, (132, 122, 148), 2)
        pen.rect((0, 180, W, H + 5), (30, 22, 34))
        self.base = pen.finish()
        self.title_lines = self._title(info["title"])
        if self.cover:
            self.shadow = tuple(v // 2 for v in background)
            self.discs = [self._disc(i) for i in range(TURN_STEPS)]
            return

        art = info["art"]
        label = default_label() if art is None else art
        side = min(label.size)
        label = label.crop(((label.width - side) // 2, (label.height - side) // 2,
                            (label.width + side) // 2, (label.height + side) // 2))
        label = label.resize((LABEL * 4, LABEL * 4), Image.BICUBIC)
        d = ImageDraw.Draw(label)
        c = LABEL * 2
        d.ellipse((c - 9, c - 9, c + 9, c + 9), WHITE, INK, 5)
        d.ellipse((c - 3, LABEL * 4 - 22, c + 3, LABEL * 4 - 10), WHITE)  # shows the spin
        mask = Image.new("L", label.size, 0)
        ImageDraw.Draw(mask).ellipse((2, 2, LABEL * 4 - 3, LABEL * 4 - 3), 255)
        self.label_mask = mask.reduce(2)
        self.labels = [label.rotate(-i * 360 / TURN_STEPS, Image.BILINEAR).reduce(2)
                       for i in range(TURN_STEPS)]
        self.arms = [self._arm(on) for on in (False, True)]

    def _cover(self, art):
        """The whole picture as a square card; anything not square is cut at the sides."""
        cover = ImageOps.fit(art.convert("RGB"), (SIDE, SIDE), Image.LANCZOS)
        ImageDraw.Draw(cover).rectangle((0, 0, SIDE - 1, SIDE - 1), outline=INK, width=3)
        return cover

    def _disc(self, step):
        """One pose of the record behind the cover: (picture, mask)."""
        size, c = DISC_R * 4 + 4, DISC_R * 2 + 2
        disc, mask = Image.new("RGB", (size, size), INK), Image.new("L", (size, size), 0)
        d = ImageDraw.Draw(disc)
        ImageDraw.Draw(mask).ellipse((2, 2, size - 3, size - 3), 255)
        d.ellipse((8, 8, size - 9, size - 9), (30, 24, 34))
        for r in range(56, DISC_R * 2 - 10, 11):
            d.ellipse((c - r, c - r, c + r, c + r), outline=(64, 55, 71), width=2)
        for i in range(3):  # marks in the cover's colour that show the spin
            angle = step * 360 / TURN_STEPS + i * 120
            for r in (118, 102, 86):
                d.arc((c - r, c - r, c + r, c + r), angle, angle + 26, self.accent, 5)
        return disc.reduce(2), mask.reduce(2)

    def _paste_cover(self, image, playing):
        """The record slides out while playing and back in when paused."""
        goal = DISC_OUT if playing else DISC_IN
        self._disc_x += max(-7, min(7, goal - self._disc_x))
        disc, mask = self.discs[self._turn]
        half = disc.width // 2
        image.paste(disc, (self._disc_x - half, COVER_Y + SIDE // 2 - half), mask)
        d = ImageDraw.Draw(image)
        d.rectangle((COVER_X + 4, COVER_Y + SIDE, COVER_X + SIDE, COVER_Y + SIDE + 4),
                    self.shadow)
        image.paste(self.cover, (COVER_X, COVER_Y))

    def _arm(self, playing):
        """The tonearm as an overlay: (picture, mask)."""
        pen, shade = Pen(), Pen()
        px, py = 172, 20
        ex, ey = (143, 108) if playing else (176, 116)
        mx, my = (px + ex) / 2 + 12, (py + ey) / 2
        for target, colour, extra in ((pen, INK, 0), (shade, (255, 255, 255), 0)):
            white = target is shade
            target.line([(px, py), (mx, my), (ex, ey)], INK if not white else colour, 8)
            target.line([(px, py), (mx, my), (ex, ey)], (222, 218, 230) if not white else colour, 3)
            target.ellipse(px, py, 13, 13, colour if white else (222, 218, 230), INK)
            target.ellipse(px, py, 4, 4, colour if white else INK)
            target.line([(ex, ey), (ex - 9, ey + 12)], INK if not white else colour, 13)
            target.line([(ex, ey), (ex - 9, ey + 12)],
                        self.accent if not white else colour, 7)
        return pen.finish(), shade.finish().convert("L")

    def _title(self, title):
        """Up to two lines; a longer title becomes one scrolling line."""
        lines = text.wrap(title, 19, TEXT_W, 2)
        return [title] if lines and lines[-1].endswith("…") and not title.endswith("…") else lines

    def _marquee(self, image, y, string, size, colour, now):
        width = text.width(string, size)
        if width <= TEXT_W:
            text.draw(image, (TEXT_X, y), string, size, colour, stroke_width=1,
                      stroke_fill=INK)
            return
        gap = 40
        travel = max(0, now - self._since - 1.5) * 30 % (width + gap)
        strip = Image.new("RGB", (TEXT_W, int(size * 1.45)), 0)
        strip.paste(image.crop((TEXT_X, y, TEXT_X + TEXT_W, y + strip.height)))
        for x in (-travel, -travel + width + gap):
            text.draw(strip, (x, 0), string, size, colour, stroke_width=1, stroke_fill=INK)
        image.paste(strip, (TEXT_X, y))

    def position(self, now):
        info = self.info
        pos = info["pos"] + (now - info["at"] if info["playing"] and info["at"] else 0)
        return min(pos, info["dur"]) if info["dur"] else pos

    def render(self, now):
        info = self.info
        step = int(now * self.fps)
        if info["playing"]:
            self._turn = (self._turn + min(1, step - self._last_step)) % TURN_STEPS
        self._last_step = step
        image = self.base.copy()
        if self.cover:
            self._paste_cover(image, info["playing"])
        else:
            image.paste(self.labels[self._turn], (CX - LABEL, CY - LABEL), self.label_mask)
            d = ImageDraw.Draw(image)
            d.ellipse((CX - LABEL - 1, CY - LABEL - 1, CX + LABEL, CY + LABEL),
                      outline=INK, width=2)
            arm, mask = self.arms[info["playing"]]
            image.paste(arm, (0, 0), mask)

        y = 34
        many = len(self.title_lines) > 1
        for line in self.title_lines:
            self._marquee(image, y, line, 19, WHITE, now)
            y += 24
        y += 6 if many else 10
        self._marquee(image, y, info["artist"], 15, self.accent, now)
        album = info.get("album") or ""
        if album and album != info["title"]:  # a single is often its own album
            self._marquee(image, y + 22, album, 13, (226, 220, 232), now)

        pos = self.position(now)
        if info["dur"]:
            text.draw(image, (TEXT_X, 148), f"{clock_time(pos)} / {clock_time(info['dur'])}",
                      13, WHITE, stroke_width=1, stroke_fill=INK)
        d = ImageDraw.Draw(image)
        progress(d, (10, 182, 310, 189), pos / info["dur"] if info["dur"] else 0, self.accent)

        for name, x in BUTTONS:
            down = self._pressed == name and now < self._pressed_until
            shift = 3 if down else 0
            if not down:
                d.rounded_rectangle((x - 45, 201, x + 45, 237), 16, INK)
            d.rounded_rectangle((x - 45, 196 + shift, x + 45, 232 + shift), 16,
                                self.accent if down else (248, 242, 230), INK, 2)
            shown = ("pause" if info["playing"] else "play") if name == "play" else name
            icon(d, shown, x, 214 + shift, 19, INK)
        if not info["playing"]:
            x, y = (COVER_X + SIDE // 2, COVER_Y + SIDE // 2) if self.cover else (CX, CY)
            d.rounded_rectangle((x - 17, y - 17, x + 17, y + 17), 17, INK, WHITE, 2)
            icon(d, "pause", x, y, 17)
        return image

    def on_tap(self, x, y, now):
        if y >= 186:
            name = "prev" if x < 107 else "play" if x < 214 else "next"
        elif x < TEXT_X - 6 if self.cover else math.dist((x, y), (CX, CY)) <= R:
            name = "play"
        else:
            return
        self._pressed, self._pressed_until = name, now + 0.3
        self.command("playpause" if name == "play" else name)

    def on_boot(self, now):
        self.big_cover = not self.big_cover
        self._build(self.info)
