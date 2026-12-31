"""The music screen: the album cover with its record sliding out, Clawd listening next to it,
or (BOOT) a record player wearing the cover as its label. Without a cover: the record player."""
import colorsys
import functools
import math

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from . import text
from .clawd import CLAY, Clawd
from .config import clock
from .controls import WHITE, bar, clock_time, icon
from .stage import H, W, Layer, clamp, ease, glow, gradient, mix, put, shadow

TURN_STEPS = 96                              # poses in one turn of the record
TURN_TIME, PULL_TIME = 2.0, 0.75             # seconds for one turn, and to come out of its sleeve
BUTTONS = (("prev", 54), ("play", 160), ("next", 266))  # centres; each 90 wide
FLOOR = 137                                  # where the cover and Clawd stand
SIDE, COVER_X, COVER_Y = 122, 16, 14
DISC_R, DISC_OUT, DISC_IN = 57, 142, 84      # the record behind the cover: centre x playing / paused
DECK_X, DECK_Y, DECK_R = 88, 74, 59          # the record on the player
CLAWD_X = 256
TEXT_X, TEXT_W = 14, 292
VINYL = (22, 20, 26)


def palette(art):
    """(dark, middle, accent) taken from the art."""
    if art is None:
        return (20, 32, 48), (54, 92, 112), (255, 178, 96)
    small = art.resize((48, 48)).quantize(6)
    colours = small.getpalette()
    best = max(small.getcolors(), key=lambda c: c[0] * (0.15 + colorsys.rgb_to_hsv(
        *(v / 255 for v in colours[c[1] * 3:c[1] * 3 + 3]))[1]))[1]
    h, s, _ = colorsys.rgb_to_hsv(*(v / 255 for v in colours[best * 3:best * 3 + 3]))

    def rgb(sat, val):
        return tuple(round(v * 255) for v in colorsys.hsv_to_rgb(h, sat, val))

    if s < 0.12:
        return rgb(s, 0.13), rgb(s, 0.42), (235, 230, 222)
    return rgb(min(s, 0.6), 0.15), rgb(min(s, 0.55), 0.5), rgb(min(max(s, 0.4), 0.55), 1.0)


def room(art, dark, middle):
    """The whole picture as light: the cover, far out of focus, on a wall and a glossy floor."""
    if art is None:
        wall = gradient([(0, dark), (0.55, middle), (1, dark)])
    else:
        wall = ImageOps.fit(art.convert("RGB"), (80, 60)).filter(ImageFilter.GaussianBlur(9))
        wall = ImageEnhance.Color(wall.resize((W, H), Image.BICUBIC)).enhance(1.25)
        level = sum(wall.resize((1, 1), Image.BOX).getpixel((0, 0))) / 3
        wall = ImageEnhance.Brightness(wall).enhance(min(1.6, 92 / max(20, level)))
        calm = Image.linear_gradient("L").rotate(90).resize((W, H)).point([60 + i // 2 for i in range(256)])
        wall.paste(middle, (0, 0), calm)                       # calmer towards Clawd, so that he stands out
    fall = gradient([(0, (150, 150, 158)), (0.40, (214, 210, 214)), (0.565, (120, 116, 126)),
                     (0.575, (104, 100, 112)), (0.70, (70, 68, 80)), (1, (44, 42, 54))])
    image = ImageChops.multiply(wall, fall)
    glow(image, 200, 60, 150, mix(dark, middle, 0.7), 0.7)
    return image


def record(radius, hole=0.36):
    """A black record with grooves and the two fans of light that real vinyl has."""
    c = radius + 2
    sheet = Layer((-c, -c, c, c), 4)
    sheet.ellipse(0, 0, radius, radius, VINYL)
    disc = sheet.image.getchannel("A")
    shine = Image.new("L", sheet.image.size, 0)
    d = ImageDraw.Draw(shine)
    middle = shine.width / 2
    for i in range(180):
        a = i * 2
        away = min(abs((a - m + 180) % 360 - 180) for m in (-52, 128))
        level = 120 * math.exp(-(away / 15) ** 2) + 34 * math.exp(-(((a + 160) % 180 - 90) / 9) ** 2)
        d.pieslice((-9, -9, shine.width + 8, shine.width + 8), a - 1.2, a + 1.2, round(level))
    shine = shine.filter(ImageFilter.GaussianBlur(3))
    grooves = Image.new("L", shine.size, 150)
    d = ImageDraw.Draw(grooves)
    r, i = radius * 4 - 6, 0
    while r > radius * 4 * hole:
        gap = i % 9 == 8                                        # the quiet rings between songs
        d.ellipse((middle - r, middle - r, middle + r, middle + r), outline=40 if gap else 255 - i % 3 * 55,
                  width=3)
        r, i = r - 5, i + 1
    light = ImageChops.multiply(shine, grooves)
    rgb = ImageChops.add(sheet.image.convert("RGB"), Image.merge("RGB", (light, light, light)))
    rgb.putalpha(disc)
    sheet.image = rgb
    sheet.d = ImageDraw.Draw(rgb)
    sheet.ring(0, 0, radius - 0.3, radius - 0.3, (92, 88, 102), 0.8)
    return sheet.flat()


def label_poses(art, accent, radius):
    """The paper label in the middle of the record: a function that turns it to one of its poses."""
    size = radius * 8
    if art is None:
        face = Image.new("RGB", (size, size), (238, 226, 204))
        d = ImageDraw.Draw(face)
        d.rectangle((0, 0, size, size * 0.46), CLAY)
        d.rectangle((0, size * 0.46, size, size * 0.50), (70, 44, 48))
        for i in range(3):
            d.rounded_rectangle((size * 0.26, size * (0.66 + i * 0.07), size * (0.74 - i * 0.08),
                                 size * (0.685 + i * 0.07)), 4, (150, 124, 112))
        d.rectangle((size * 0.36, size * 0.17, size * 0.64, size * 0.35), (70, 34, 34))
        for x in (0.42, 0.55):
            d.rectangle((size * x, size * 0.21, size * (x + 0.03), size * 0.28), (250, 226, 204))
    else:
        face = ImageOps.fit(art.convert("RGB"), (size, size), Image.LANCZOS)
    d = ImageDraw.Draw(face)
    c = size / 2
    d.ellipse((c - 10, c - 10, c + 10, c + 10), (226, 222, 230))
    d.ellipse((c - 6, c - 6, c + 6, c + 6), (24, 20, 28))
    d.ellipse((4, 4, size - 5, size - 5), outline=mix(accent, (0, 0, 0), 0.35), width=5)
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse((2, 2, size - 3, size - 3), 255)
    @functools.lru_cache(maxsize=TURN_STEPS)
    def pose(i):  # made when first needed: all at once would hold up the screen
        turned = face.rotate(-i * 360 / TURN_STEPS, Image.BICUBIC)
        turned.putalpha(mask)
        return turned.reduce(4)
    return pose


def sleeve(art):
    """The album cover as a real card sleeve: rounded, a light edge, a little wear at the opening."""
    cover = Layer((0, 0, SIDE, SIDE), 4)
    cover.rect(0, 0, SIDE, SIDE, (255, 255, 255), 2.5)
    face = ImageOps.fit(art.convert("RGB"), cover.image.size, Image.LANCZOS)
    face.putalpha(cover.image.getchannel("A"))
    cover.image, cover.d = face, ImageDraw.Draw(face)
    cover.shade((255, 255, 255), (214, 210, 220))
    cover.rim(0.7, 0.7, (255, 255, 255), 0.45)
    cover.rim(-0.7, -0.7, (0, 0, 0), 0.4)
    out = cover.flat()
    sheen = Layer((0, 0, SIDE, SIDE), 2)
    sheen.poly([(0, 0), (58, 0), (0, 82)], (255, 255, 255, 20))
    out.alpha_composite(sheen.flat(blur=3))
    return out


def player(accent):
    """The record player without its record and arm, seen from above."""
    x0, y0, x1, y1 = 12, 8, 194, 141
    sheet = Layer((x0, y0, x1, y1), 4)
    sheet.rect(x0, y0, x1, y1, (150, 98, 66), 9)
    for i in range(34):                                           # wood grain
        y = y0 + 2 + i * 3.9
        wave = [(x, y + math.sin(x * 0.03 + i * 0.9) * 1.6) for x in range(x0 + 2, x1 - 1, 6)]
        sheet.line(wave, mix((150, 98, 66), (110, 66, 46) if i % 2 else (178, 122, 84), 0.55), 0.6)
    sheet.rect(x0 + 5, y0 + 5, x1 - 5, y1 - 5, (58, 56, 64), 6)
    sheet.rect(x0 + 5.8, y0 + 5.8, x1 - 5.8, y1 - 5.8, (40, 39, 46), 5.4)
    sheet.shade((255, 255, 255), (170, 164, 176))
    sheet.rim(0.8, 0.8, (255, 226, 190), 0.5)
    r = DECK_R + 3.4
    sheet.ellipse(DECK_X, DECK_Y, r, r, (156, 154, 164))
    sheet.ellipse(DECK_X, DECK_Y, r - 1.2, r - 1.2, (92, 90, 100))
    for i in range(72):                                           # the dots on the platter's edge
        a = i / 72 * math.tau
        sheet.ellipse(DECK_X + math.cos(a) * (r - 1.4), DECK_Y + math.sin(a) * (r - 1.4), 0.7, 0.7, (222, 220, 228))
    sheet.rect(175, 84, 179, 126, (22, 21, 27), 2)                # speed slider
    sheet.rect(171.5, 100, 182.5, 107, (188, 186, 196), 1.5)
    sheet.rect(171.5, 103, 182.5, 104, accent)
    sheet.ellipse(28, 126, 6.5, 6.5, (82, 80, 90))                # start button
    sheet.ellipse(28, 125.4, 5.4, 5.4, (58, 56, 66))
    sheet.ellipse(168, 28, 13, 13, (30, 29, 36))                  # foot of the arm
    sheet.ellipse(168, 27, 11, 11, (120, 118, 130))
    sheet.ellipse(168, 27, 8.6, 8.6, (76, 74, 84))
    return sheet.flat()


def tonearm(down, accent):
    """The arm on the record, or parked beside it: (picture, shadow)."""
    px, py = 168, 27
    tip = (124, 104) if down else (163, 116)
    bend = (164, 82) if down else (171, 88)
    pieces = []
    for dark in (False, True):
        sheet = Layer((106, 6, 192, 136), 4)
        metal, light = ((0, 0, 0), (0, 0, 0)) if dark else ((176, 174, 186), (244, 242, 250))
        back = (px + (px - bend[0]) * 0.25, py - 13)
        sheet.line([back, (px, py)], metal, 6.5)
        sheet.line([(px, py), bend, tip], metal, 3.2)
        sheet.line([(px - 0.6, py), (bend[0] - 0.6, bend[1] - 0.4), (tip[0] - 0.5, tip[1] - 0.6)], light, 1.0)
        a = math.atan2(tip[1] - bend[1], tip[0] - bend[0])
        dx, dy = math.cos(a), math.sin(a)
        sheet.line([(tip[0] - dx * 3, tip[1] - dy * 3), (tip[0] + dx * 7, tip[1] + dy * 7)],
                   (0, 0, 0) if dark else (48, 46, 54), 7)
        sheet.line([(tip[0] + dx * 1, tip[1] + dy * 1), (tip[0] + dx * 6, tip[1] + dy * 6)],
                   (0, 0, 0) if dark else accent, 3)
        sheet.ellipse(px, py, 5, 5, (0, 0, 0) if dark else (224, 222, 232))
        sheet.ellipse(px, py, 2, 2, (0, 0, 0) if dark else (96, 94, 106))
        pieces.append(sheet.flat(blur=2.2, alpha=0.55) if dark else sheet.flat())
    return pieces


class MusicScreen:
    name = "music"
    fps = 60              # as many as the line takes

    def __init__(self, command):
        self.command = command  # command("prev" | "playpause" | "next")
        self.info = {"title": "", "artist": "", "pos": 0, "dur": 0, "playing": False,
                     "art": None, "at": 0}
        self._track = None
        self._pressed, self._pressed_until = None, 0.0
        self._now = 0.0       # the moment of the last picture
        self._turn = 0.0      # 0..1, how far the record has turned
        self.big_cover = True
        self._out = 0.0       # 0..1, how far the record has slid out and Clawd has woken up

    def show(self, info):
        self.info = info
        track = (info["title"], info["artist"], info.get("album"), id(info["art"]))
        if track != self._track:
            self._track = track
            self._since = clock()
            self._build(info)

    def _build(self, info):
        """Everything that stays the same for this track."""
        art = info["art"]
        dark, middle, self.accent = palette(art)
        self.cover = sleeve(art) if self.big_cover and art else None
        self.base = room(art, dark, middle)
        shadow(self.base, CLAWD_X, FLOOR + 1, 46, 6, 0.7)
        self.labels = label_poses(art, self.accent, 21 if self.cover else 25)
        if self.cover:
            self.disc = record(DISC_R)
            shadow(self.base, COVER_X + SIDE / 2 + 14, FLOOR + 1, 98, 7, 0.8)
        else:
            shadow(self.base, 103, 142, 112, 9, 0.8)
            put(self.base, player(self.accent), 12, 8)
            shadow(self.base, DECK_X + 2, DECK_Y + 3, DECK_R + 2, DECK_R + 2, 0.4)
            put(self.base, record(DECK_R, 0.44), DECK_X - DECK_R - 2, DECK_Y - DECK_R - 2)
            self.arms = [tonearm(on, self.accent) for on in (False, True)]
        self.buttons = {(name, down): self._button(name, x, down)
                        for name, x in (*BUTTONS, ("pause", 160)) for down in (False, True)}

    def _button(self, name, x, down):
        """A key of frosted glass; pressed it sinks and lights up."""
        sheet = Layer((x - 48, 198, x + 48, 240), 3)
        y = 218 + (1.5 if down else 0)
        colour = self.accent if down else mix((255, 255, 255), self.accent, 0.16)
        if not down:
            sheet.rect(x - 45, 202, x + 45, 237, (8, 6, 14, 150), 13)
        sheet.rect(x - 45, y - 17, x + 45, y + 17, (*colour, 255 if down else 232), 13)
        sheet.shade((255, 255, 255), (206, 200, 212), y - 17, y + 17)
        sheet.rim(0, 1, (255, 255, 255), 0.8)
        icon(sheet, name, x, y, 15, (38, 30, 42))
        return sheet.flat()

    def _record(self, image, playing):
        """Pulls the record out of its sleeve while playing, and puts it back."""
        x = round(mix(DISC_IN, DISC_OUT, ease(self._out)))
        y = COVER_Y + SIDE // 2
        put(image, self.disc, x - DISC_R - 2, y - DISC_R - 2)
        self._label(image, x, y)
        edge = Layer((COVER_X + SIDE - 4, COVER_Y, COVER_X + SIDE + 12, COVER_Y + SIDE), 1)
        edge.rect(COVER_X + SIDE - 4, COVER_Y + 3, COVER_X + SIDE + 3, COVER_Y + SIDE - 1, (0, 0, 0, 150))
        edge.onto(image, blur=2.5)       # the sleeve's shadow on the vinyl
        put(image, self.cover, COVER_X, COVER_Y)

    def _label(self, image, x, y):
        label = self.labels(int(self._turn * TURN_STEPS) % TURN_STEPS)
        put(image, label, x - label.width // 2, y - label.height // 2)

    def _listener(self, image, now, playing):
        """Clawd with headphones: nods and steps from side to side, dozes when it is paused."""
        on = self._out
        beat = now * 1.75
        hit = abs(math.sin(beat * math.pi)) ** 0.7            # 0 on the beat
        side = math.sin(beat * math.pi / 2)
        x = CLAWD_X + side * 5 * on
        breath = math.sin(now * 1.6) * (1 - on)
        lifts = tuple(on * max(0.0, side * w) * 0.8 for w in (-1, -1, 1, 1))
        eyes = "closed" if on < 0.5 else "open" if beat % 16 > 12 else "happy"
        clawd = Clawd(x, FLOOR + 2, 5.2, squash=on * (0.09 - 0.13 * hit) + 0.03 * breath,
                      tilt=side * 0.09 * on, eyes=eyes, look=(-0.8, 0), legs=lifts, crouch=1 - ease(on),
                      blink=1 if beat % 16 > 15.7 else 0,
                      arms=((0, on * (0.8 + 1.6 * side)), (0, on * (0.8 - 1.6 * side))), scale=3)
        clawd.light(bottom=(196, 176, 190), rim=(1.0, 0.6, mix(self.accent, (255, 255, 255), 0.35), 0.8))
        clawd.onto(image)
        self._headphones(image, clawd, now)
        if playing and on > 0.9:
            self._notes(image, now)

    def _headphones(self, image, clawd, now):
        sheet = Layer((clawd.x - 50, 60, clawd.x + 50, 150), 3)
        band = [clawd.at(6 - 6.7 * math.cos(a), 1.6 - 3.3 * math.sin(a)) for a in
                (i / 14 * math.pi for i in range(15))]
        sheet.line(band, (44, 42, 54), 4)
        sheet.line([(x - 0.4, y - 0.8) for x, y in band[2:-2]], (112, 110, 128), 1)
        for bx in (-0.7, 12.7):
            corners = [clawd.at(bx + dx, dy) for dx, dy in ((-1, 1.1), (1, 1.1), (1, 4.3), (-1, 4.3))]
            sheet.poly(corners, (44, 42, 54))
            sheet.poly([clawd.at(bx + dx, dy) for dx, dy in ((-0.45, 1.7), (0.45, 1.7), (0.45, 3.7), (-0.45, 3.7))],
                       self.accent)
        sheet.rim(0.7, 0.7, (170, 168, 190), 0.6)
        sheet.onto(image)

    def _notes(self, image, now):
        """Two notes drift up from him, swaying."""
        for i in range(2):
            u = (now * 0.3 + i / 2) % 1
            x = CLAWD_X + (-26 if i else 30) + math.sin(u * 7 + i * 2) * 6
            y = 74 - u * 58
            fade = clamp(min(u * 5, (1 - u) * 2.5)) * 0.9
            sheet = Layer((x - 9, y - 14, x + 11, y + 6), 3)
            sheet.ellipse(x - 2, y, 3.4, 2.6, WHITE)
            sheet.line([(x + 0.8, y), (x + 0.8, y - 10)], WHITE, 1.3)
            sheet.poly([(x + 0.4, y - 11), (x + 6, y - 7), (x + 5, y - 3.6), (x + 0.6, y - 7)], WHITE)
            sheet.onto(image, alpha=fade)

    def _marquee(self, image, x, y, room_, string, size, colour, now):
        """One line of text; it scrolls if it is too long."""
        width = text.width(string, size)
        if width <= room_:
            text.draw(image, (x, y), string, size, colour)
            return
        gap, high = 44, int(size * 1.45)
        travel = max(0, now - self._since - 1.5) * 30 % (width + gap)
        strip = image.crop((x, y, x + room_, y + high))
        for at in (-travel, -travel + width + gap):
            text.draw(strip, (at, 0), string, size, colour)
        fade = Image.linear_gradient("L").rotate(90).resize((14, high))   # soft ends
        mask = Image.new("L", strip.size, 255)
        mask.paste(ImageOps.mirror(fade), (room_ - 14, 0))
        if travel:
            mask.paste(fade, (0, 0))
        image.paste(strip, (x, y), mask)

    def _words(self, image, now):
        info = self.info
        self._marquee(image, TEXT_X, 143, TEXT_W, info["title"], 20, WHITE, now)
        artist, album = info["artist"], info.get("album") or ""
        if album == info["title"]:      # a single is often its own album
            album = ""
        half = min(text.width(artist, 14), TEXT_W if not album else 170)
        self._marquee(image, TEXT_X, 167, math.ceil(half), artist, 14, self.accent, now)
        if album:
            x = TEXT_X + math.ceil(half) + (10 if artist else 0)
            text.draw(image, (x, 167), text.fit(album, 14, W - 14 - x), 14, (196, 190, 204))

    def position(self, now):
        info = self.info
        pos = info["pos"] + (now - info["at"] if info["playing"] and info["at"] else 0)
        return min(pos, info["dur"]) if info["dur"] else pos

    def render(self, now):
        info, playing = self.info, self.info["playing"]
        passed = min(0.13, max(0.0, now - self._now))  # after a hold-up it goes on where it was
        self._now = now
        if playing:
            self._turn = (self._turn + passed / TURN_TIME) % 1
        self._out = clamp(self._out + (1 if playing else -1) * passed / PULL_TIME)
        image = self.base.copy()
        if self.cover:
            self._record(image, playing)
        else:
            self._label(image, DECK_X, DECK_Y)
            arm, under = self.arms[playing]
            put(image, under, 109, 11)
            put(image, arm, 106, 6)
        self._listener(image, now, playing)
        self._words(image, now)

        pos = self.position(now)
        if info["dur"]:
            text.draw(image, (14, 185), clock_time(pos), 12, WHITE)
            text.draw(image, (W - 14, 185), clock_time(info["dur"]), 12, WHITE, "r")
            edge = max(text.width(clock_time(info["dur"]), 12), 24) + 24
            bar(image, edge, W - edge, 191, pos / info["dur"], self.accent)
        for name, x in BUTTONS:
            down = self._pressed == name and now < self._pressed_until
            shown = "pause" if name == "play" and playing else name
            put(image, self.buttons[shown, down], x - 48, 198)
        return image

    def on_tap(self, x, y, now):
        if y >= 180:
            name = "prev" if x < 107 else "play" if x < 214 else "next"
        elif y < FLOOR + 5:
            name = "play"
        else:
            return
        self._pressed, self._pressed_until = name, now + 0.3
        self.command("playpause" if name == "play" else name)

    def on_boot(self, now):
        self.big_cover = not self.big_cover
        self._build(self.info)
