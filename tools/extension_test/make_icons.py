"""Draws the extension icons: ~/namecard/.venv/bin/python make_icons.py"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "extension" / "icons"
GREEN = (46, 196, 130, 255)

im = Image.new("RGBA", (512, 512))
d = ImageDraw.Draw(im)
d.line([(170, 40), (256, 140), (342, 40)], fill=GREEN, width=36, joint="curve")
d.rounded_rectangle([20, 120, 492, 440], radius=70, fill=GREEN)
d.rounded_rectangle([76, 172, 436, 388], radius=30, fill=(20, 32, 30, 255))
d.polygon([(216, 222), (216, 338), (318, 280)], fill=GREEN)
d.rounded_rectangle([110, 440, 170, 488], radius=16, fill=GREEN)
d.rounded_rectangle([342, 440, 402, 488], radius=16, fill=GREEN)
for size in (16, 48, 128):
    im.resize((size, size), Image.LANCZOS).save(OUT / f"{size}.png")
