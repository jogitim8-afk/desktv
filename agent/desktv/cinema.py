"""The card for protected videos: a small cinema with the show's name on the big screen
and Clawd in the front row, with popcorn."""
import math

from PIL import Image, ImageChops

from . import text
from .clawd import Clawd
from .controls import WHITE, bar, clock_time
from .stage import H, W, Layer, Light, clamp, ease, glow, gradient, mix, noise, put, shadow, span, still

SCREEN = (40, 14, 280, 142)          # the cinema's screen: x0, y0, x1, y1
CLAWD_X, SEAT = 64, 235
BUCKET = (122, 237)                  # bottom middle of the popcorn
TOSS = 6.0                           # seconds between two kernels thrown up


def curtain(image, x0, x1, seed):
    """Heavy velvet in soft folds; the hem swings out a little."""
    sheet = Layer((x0 - 4, -2, x1 + 4, 172), 2)
    for px in range((x1 - x0) * 2):
        u = px / 2
        fold = 0.5 + 0.32 * math.sin(u * 0.72 + seed) + 0.18 * math.sin(u * 1.63 + seed * 2)
        colour = mix((66, 10, 26), (196, 44, 52), fold)
        low = 160 + 3 * math.sin(u * 0.72 + seed)
        sheet.rect(x0 + u, -2, x0 + u + 0.6, low, colour)
        sheet.rect(x0 + u, low - 5, x0 + u + 0.6, low - 1.5, mix((120, 78, 30), (250, 204, 110), fold))
    sheet.shade((120, 110, 130), (255, 255, 255), 0, 120)
    sheet.onto(image)


def seat(sheet, x, y, w, h, colour):
    """The back of a cinema chair, padded and buttoned."""
    sheet.rect(x - w / 2, y - h, x + w / 2, y + 12, mix(colour, (0, 0, 0), 0.45), 9)
    sheet.rect(x - w / 2 + 2, y - h + 2, x + w / 2 - 2, y + 12, colour, 8)
    sheet.rect(x - w / 2 + 6, y - h + 5, x + w / 2 - 6, y + 12, mix(colour, (255, 190, 170), 0.13), 6)


@still
def hall():
    """Everything that never moves, already lit by the screen."""
    image = gradient([(0, (44, 34, 58)), (0.62, (70, 52, 78)), (0.64, (58, 42, 60)), (1, (44, 32, 50))])
    panels = Layer(scale=2)
    for i in range(9):                                            # sound panels on the wall
        x = -6 + i * 38
        panels.rect(x, 0, x + 34, 150, (82, 62, 92), 2)
    panels.shade((160, 150, 180), (255, 255, 255), 0, 150)
    panels.onto(image)
    stage = Layer((0, 146, W, 186), 3)
    stage.rect(0, 150, W, 158, (150, 98, 74))                     # edge of the stage
    stage.rect(0, 157, W, 182, (92, 54, 50))
    for i in range(27):
        stage.rect(i * 12.4, 158, i * 12.4 + 0.7, 182, (66, 38, 40))
    stage.rim(0, 1, (255, 214, 170), 0.5)
    stage.onto(image)
    x0, y0, x1, y1 = SCREEN
    shadow(image, W / 2, (y0 + y1) / 2 + 4, 146, 78, 0.8)
    frame = Layer((x0 - 8, y0 - 8, x1 + 8, y1 + 8), 3)
    frame.rect(x0 - 5, y0 - 5, x1 + 5, y1 + 5, (34, 28, 40), 5)
    frame.rim(0.8, 0.8, (170, 150, 180), 0.6)
    frame.onto(image)
    curtain(image, -2, 32, 0.4)
    curtain(image, 288, 322, 2.1)
    rows = Layer((0, 170, W, H + 4), 3)                           # empty chairs, then the front row
    for i in range(8):
        seat(rows, 4 + i * 45, 206, 40, 25, (52, 74, 122))
    rows.shade((255, 255, 255), (120, 110, 130), 180, 212)
    rows.onto(image)
    light = Light((138, 124, 158), 0.35)
    light.lamp(W / 2, 80, 260, (150, 150, 166), 1, 190)
    image = light.on(image)
    glow(image, W / 2, 78, 190, (30, 32, 50), 1, 120)
    front = Layer((0, 180, W, H + 14), 3)
    for x in (CLAWD_X, CLAWD_X + 108, CLAWD_X + 216):
        seat(front, x, 236, 98, 36, (48, 70, 124))
    front.shade((255, 236, 236), (96, 84, 108), 190, 240)
    front.rim(0, 1.2, (190, 206, 255), 0.6, 0.3)
    front.onto(image)
    return image


def picture(info, note):
    """What is on the cinema's screen: the name of the show."""
    x0, y0, x1, y1 = SCREEN
    w, h = x1 - x0, y1 - y0
    sheet = Layer((0, 0, w, h), 3)
    sheet.rect(0, 0, w, h, (22, 26, 50), 2)
    sheet.shade((255, 255, 255), (150, 140, 190))
    title = info["title"] or "Something good"
    episode = info.get("episode") or ""
    room = w - 22
    size = next((s for s in (34, 29, 25, 21) if len(text.wrap(title, 3 * s, 3 * room, 9)) <= 2), 19)
    lines = text.wrap(title, 3 * size, 3 * room, 2 if size > 19 else 3)
    small = text.wrap(episode, 3 * 14, 3 * room, 2 if len(lines) < 3 else 1) if episode else []
    high = 20 + len(lines) * size * 1.14 + (6 + len(small) * 17 if small else 0)
    y = max(6, (h - high) / 2 - 1)
    head = note or ("NOW PLAYING" if info["playing"] else "PAUSED")
    if info["site"] and not note:
        head = f"{info['site'].upper()}  ·  {head}"
    sheet.text(w / 2, y, head, 11.5, (255, 196, 104))
    y += 19
    for line in lines:
        sheet.text(w / 2, y, line, size, WHITE)
        y += size * 1.14
    y += 6
    for line in small:
        sheet.text(w / 2, y, line, 14, (198, 204, 232))
        y += 17
    out = sheet.flat()
    base = gradient([(0, (30, 36, 72)), (0.6, (24, 24, 52)), (1, (38, 26, 52))], w, h)
    glow(base, w / 2, h / 2, w * 0.62, (30, 34, 66), 1, h * 0.8)
    base.paste(out, (0, 0), Image.merge("RGBA", out.split()).getchannel("A"))
    halo = out.convert("RGB").resize((w // 4, h // 4)).resize((w, h), Image.BICUBIC)
    lit = ImageChops.add(base, halo.point([max(0, i - 60) // 5 for i in range(256)] * 3))
    return lit


class Cinema:
    def __init__(self):
        self._shown = None

    def _hall(self, info, note):
        """The hall with this show's name on the screen; painted again only when that changes."""
        key = (info["title"], info.get("episode"), info["site"], info["playing"], note)
        if key != self._shown:
            self._shown = key
            self._image = hall()
            self._image.paste(picture(info, note), SCREEN[:2])
        return self._image.copy()

    def render(self, now, info, note=""):
        image = self._hall(info, note)
        playing = info["playing"]
        light = 0.75 + 0.25 * noise(now * 0.7, 3) if playing else 0.6   # the film's light on his face
        self._beam(image, now, light)
        self._viewer(image, now, playing, light)
        if info["dur"]:
            under = Layer((146, 194, 316, 238), 2)
            under.rect(150, 200, 312, 234, (16, 10, 22, 170), 10)
            under.onto(image, blur=2)
            bar(image, 162, 300, 210, info["pos"] / info["dur"], (255, 170, 92))
            text.draw(image, (160, 217), clock_time(info["pos"]), 13, WHITE)
            text.draw(image, (302, 217), clock_time(info["dur"]), 13, WHITE, "r")
        return image

    @staticmethod
    def _beam(image, now, light):
        """Dust in the light between the screen and the seats."""
        sheet = Layer((36, 146, 284, 200), 2)
        for i in range(12):
            x = 44 + (i * 83 + now * (3 + i % 3)) % 232
            y = 170 + 18 * noise(now * 0.22, i)
            on = clamp(0.5 + 0.5 * math.sin(now * 0.9 + i * 2))
            sheet.ellipse(x, y, 0.7, 0.7, (220, 220, 255, round(150 * on * light)))
        sheet.onto(image)

    @staticmethod
    def _viewer(image, now, playing, light):
        """He eats, throws a kernel up, follows it with his eyes and catches it."""
        t = now % TOSS
        fly = span(t, 1.0, 2.3)
        up = 0 < fly < 1 and playing
        chew = playing and 2.3 < t < 3.6
        reach = math.sin(span(t, 0.2, 1.0) * math.pi) if playing else 0
        breath = math.sin(now * 1.7)
        kernel = (mix(CLAWD_X + 46, CLAWD_X, fly), mix(196, 214, fly) - 200 * fly * (1 - fly))
        look, eyes = (0.3, -0.9), "open"
        if up:
            look, eyes = (mix(1, 0, fly), -1), "wide"
        elif chew:
            eyes = "happy"
        elif reach > 0.1:
            look = (1, 0.8)
        elif not playing:
            look, eyes = (math.sin(now * 0.6), 0.2), "sleepy" if now % 9 > 5 else "open"
        squash = 0.012 * breath + (0.05 * abs(math.sin(t * 11)) if chew else 0)
        clawd = Clawd(CLAWD_X, SEAT, 6.4, squash=squash, crouch=1, eyes=eyes, look=look,
                      blink=1 if now % 4.3 < 0.13 else 0, mouth=0.9 * span(t, 1.6, 2.1) if up else 0,
                      arms=((0, 0), (0.5 + reach * 0.4, 0.4 - reach * 1.2 + (2 if t > 1.0 and up and fly < 0.3 else 0))),
                      scale=3)
        cool = mix((150, 146, 190), (214, 214, 246), light)
        clawd.light(top=cool, bottom=mix(cool, (90, 70, 110), 0.55), rim=(0, 1.3, (214, 222, 255), 0.5 + 0.4 * light))
        shadow(image, CLAWD_X, 222, 54, 26, 0.5)
        clawd.onto(image)
        popcorn(image, light, reach)
        if up:
            sheet = Layer((kernel[0] - 8, kernel[1] - 8, kernel[0] + 8, kernel[1] + 8), 4)
            piece(sheet, *kernel, 3.4, int(now * 10))
            sheet.onto(image)


def piece(sheet, x, y, r, turn=0):
    """One popped kernel."""
    for i, colour in enumerate(((214, 178, 112), (255, 240, 200), (255, 246, 216), (244, 218, 156))):
        a = turn + i * 1.7
        sheet.ellipse(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.5, r * 0.72, r * 0.68, colour)
    sheet.ellipse(x, y, r * 0.35, r * 0.3, (206, 150, 76))


def popcorn(image, light, reach):
    sprite = _bucket(round(light * 6))
    put(image, sprite, BUCKET[0] - 28 + reach, BUCKET[1] - 62)


@still
def _bucket(level):
    x, y = 28, 62
    sheet = Layer((0, 0, 56, 68), 4)
    for i in range(30):                                           # a heap of kernels, back to front
        row = i // 10
        piece(sheet, x - 17 + (i % 10) * 3.8 + (row % 2) * 1.6, y - 41 + row * 3.4 - 6 * math.sin((i % 10) / 9 * math.pi),
              3.8, i * 1.3)
    n = 9
    for i in range(n):                                            # striped card, darker round the sides
        a, b = i / n * 2 - 1, (i + 1) / n * 2 - 1
        colour = (252, 244, 232) if i % 2 else (214, 48, 50)
        colour = mix(colour, (70, 20, 50), 0.62 * abs((a + b) / 2) ** 2.2)
        sheet.poly([(x + a * 21, y - 36), (x + b * 21, y - 36), (x + b * 15.5, y), (x + a * 15.5, y)], colour)
        cx = x + (a + b) / 2 * 21
        sheet.ellipse(cx, y - 36, 21 / n, 2.6, colour)            # the scalloped edge
    cool = mix((140, 136, 176), (222, 220, 246), level / 6)
    sheet.shade(cool, mix(cool, (80, 60, 100), 0.5), y - 48, y)
    sheet.rim(0, 1, (236, 238, 255), 0.55, 0.3)
    return sheet.flat()
