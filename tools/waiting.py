#!/usr/bin/env python3
"""Paints the board's own waiting screen: ~/boot-menu/firmware/src/waiting.jpg (then build the menu)."""
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

from PIL import Image  # noqa: E402

from desktv.clawd import Clawd  # noqa: E402
from desktv.stage import H, W, Layer, Light, glow, gradient, grain, mix, shadow  # noqa: E402

OUT = Path.home() / "boot-menu/firmware/src/waiting.jpg"
FLOOR = 172


def curve(a, b, c, d, steps=40):
    """A cable: a cubic curve from a to d."""
    return [tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t ** 3 * s
                  for p, q, r, s in zip(a, b, c, d)) for t in (i / steps for i in range(steps + 1))]


def television(image, x, y):
    """A small old set with snow on its screen."""
    rng = random.Random(3)
    shadow(image, x, FLOOR + 1, 58, 6, 0.8)
    sheet = Layer((x - 60, y - 66, x + 60, y + 54), 4)
    for side in (-1, 1):
        sheet.line([(x + side * 3, y - 34), (x + side * 24, y - 62)], (176, 180, 192), 1.4)
        sheet.ellipse(x + side * 24, y - 62, 2, 2, (220, 222, 232))
        sheet.poly([(x + side * 30, y + 30), (x + side * 37, y + 30), (x + side * 41, y + 45), (x + side * 37, y + 45)],
                   (116, 78, 58))
    sheet.rect(x - 48, y - 36, x + 48, y + 34, (84, 142, 138), 9)
    sheet.rect(x - 44, y - 32, x + 44, y + 30, (106, 168, 160), 7)
    sheet.rect(x - 40, y - 28, x + 20, y + 26, (38, 44, 54), 9)
    for i, dy in enumerate((-18, -2)):
        sheet.ellipse(x + 32, y + dy, 7, 7, (52, 62, 72))
        sheet.ellipse(x + 32, y + dy - 0.6, 5.6, 5.6, (228, 220, 204))
        a = 0.7 + i * 2
        sheet.line([(x + 32, y + dy - 0.6), (x + 32 + math.cos(a) * 4.4, y + dy - 0.6 + math.sin(a) * 4.4)], (90, 80, 84), 1.3)
    for i in range(5):
        sheet.rect(x + 25, y + 12 + i * 3, x + 39, y + 13.4 + i * 3, (62, 104, 104))
    sheet.shade((255, 255, 255), (150, 140, 160), y - 36, y + 34)
    sheet.rim(1.2, 1.2, (214, 255, 246), 0.5, 0.4)
    sheet.onto(image)
    glass = Layer((x - 40, y - 28, x + 20, y + 26), 4)
    glass.rect(x - 37, y - 25, x + 17, y + 23, (150, 164, 188), 8)
    mask = glass.flat().getchannel("A")
    snow = Image.new("RGB", (60, 54))
    snow.putdata([mix((58, 72, 104), (206, 220, 240), rng.random() ** 1.6) for _ in range(60 * 54)])
    image.paste(snow, (x - 40, y - 28), mask)


def picture():
    image = gradient([(0, (54, 72, 104)), (0.70, (92, 108, 138)), (0.705, (96, 74, 78)), (1, (58, 44, 56))])
    boards = Layer()
    for i in range(-6, 22):                                        # floor boards, in perspective
        boards.line([(160 + (i - 7.5) * 26, 169), (160 + (i - 7.5) * 62, H)], (70, 52, 60), 0.8)
    boards.rect(0, 163, W, 169, (128, 140, 164))
    boards.onto(image)
    cable = Layer(scale=3)
    points = curve((44, 160), (-10, 196), (110, 214), (176, 176)) + curve((176, 176), (200, 164), (200, 150), (206, 143))
    cable.line([(px + 1.5, py + 3) for px, py in points], (30, 22, 34), 3)
    cable.onto(image, blur=1.5, alpha=0.6)
    television(image, 88, 127)
    cable = Layer(scale=3)
    cable.line(points, (44, 44, 54), 3.4)
    cable.line([(px - 0.5, py - 0.8) for px, py in points], (110, 112, 128), 0.9)
    cable.onto(image)
    shadow(image, 246, FLOOR + 2, 50, 7, 0.8)
    clawd = Clawd(246, FLOOR + 2, 5.6, eyes="open", look=(-1, 0.4), tilt=-0.03, arms=((0.4, 1), (0, -0.4)), scale=3)
    clawd.light(bottom=(204, 180, 196), rim=(1.6, 0.6, (214, 230, 255), 0.9)).onto(image)
    hx, hy = clawd.hand(-1)
    plug = Layer((hx - 24, hy - 20, hx + 14, hy + 14), 4)
    plug.rect(hx - 6, hy - 5, hx + 5, hy + 4, (58, 58, 70), 1.6)
    plug.rect(hx - 14, hy - 3.6, hx - 6, hy + 2.6, (196, 200, 212))
    for dy in (-2, 0.6):
        plug.rect(hx - 12, hy + dy, hx - 9.6, hy + dy + 1.4, (70, 72, 84))
    plug.rim(0, 1, (236, 240, 255), 0.6)
    plug.onto(image)

    light = Light((112, 116, 150), 0.45)
    light.lamp(80, 124, 210, (120, 140, 176), 1)
    light.lamp(246, 90, 150, (90, 74, 62), 1)
    image = light.on(image)
    glow(image, 78, 126, 80, (60, 76, 110), 0.8)
    words = Layer(scale=3)
    words.text(W / 2, 12, "Desk TV", 27, (255, 244, 226))
    words.text(W / 2, 189, "Waiting for your computer", 18, (255, 250, 242))
    words.text(W / 2, 215, "Hold BOOT for the menu", 13, (188, 186, 206))
    words.onto(image)
    return grain(image, 2)


if __name__ == "__main__":
    picture().save(OUT, "JPEG", quality=90, subsampling=2, optimize=True)
    print(OUT, OUT.stat().st_size, "bytes")
