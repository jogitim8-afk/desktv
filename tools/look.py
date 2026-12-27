#!/usr/bin/env python3
"""Shows films as the board shows them: after JPEG and in its 65,536 colours.

    look.py <film> sheet [rows cols]     pictures spread over the whole film
    look.py <film> strip <from> [count]  pictures one after another, to judge movement
    look.py <film> big <t> [<t> ...]     single pictures at three times the size
    look.py all figures                  time and bytes of every film (runs them side by side)
Pictures go to build/look/. Add `raw` at the end to skip the board's losses.
"""
import concurrent.futures
import importlib
import io
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

from PIL import Image  # noqa: E402

from desktv.stage import H, W  # noqa: E402
from desktv.encoder import Encoder  # noqa: E402

OUT = ROOT / "build/look"
FPS, BAUD = 15, 2000000
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def film(name):
    module = importlib.import_module(f"desktv.films.{name}")
    return module.draw, getattr(module, "LENGTH", 14.0)


def screen565(image):
    """The board's colours: 5, 6 and 5 bits with the same ordered dither as cast_host.cpp."""
    small = Image.new("L", (4, 4))
    small.putdata([v for row in BAYER for v in row])
    tile = Image.new("L", (W, H))
    for y in range(0, H, 4):
        for x in range(0, W, 4):
            tile.paste(small, (x, y))
    from PIL import ImageChops
    out = []
    for band, bits in zip(image.split(), (5, 6, 5)):
        step = 256 >> bits
        band = ImageChops.add(band, tile.point([v * step // 16 for v in range(256)]))
        out.append(band.point([(v // step) * step * 255 // (256 - step) for v in range(256)]))
    return Image.merge("RGB", out)


def play(name, times, raw=False):
    """The pictures at these times (in order), sent through the real encoder."""
    draw, length = film(name)
    encoder, shown, out = Encoder(), Image.new("RGB", (W, H)), []
    for t in times:
        image = draw(t, length)
        assert image.size == (W, H) and image.mode == "RGB", (image.size, image.mode)
        for x, y, w, h, data in encoder.encode(image, BAUD, FPS):
            shown.paste(Image.open(io.BytesIO(data)), (x, y))
        out.append(image if raw else screen565(shown))
    return out


def figures(name):
    draw, length = film(name)
    draw(0, length)  # paints the backdrop, once
    encoder, sizes, took, worst, low = Encoder(), [], [], 0, 100
    for i in range(int(length * FPS)):
        start = time.perf_counter()
        image = draw(i / FPS, length)
        took.append(1000 * (time.perf_counter() - start))
        parts = encoder.encode(image, BAUD, FPS)
        sizes.append(sum(len(p[4]) + 20 for p in parts))
        low = min(low, encoder.quality)
    return (f"{name:14} {length:4.0f} s  draw {sum(took) / len(took):5.1f} ms (max {max(took):4.0f})  "
            f"{sum(sizes) / len(sizes):6.0f} B/picture (max {max(sizes)})  lowest quality {low}")


def grid(pictures, cols, scale=1):
    rows = -(-len(pictures) // cols)
    out = Image.new("RGB", (cols * (W * scale + 4), rows * (H * scale + 4)), (90, 90, 90))
    for i, p in enumerate(pictures):
        p = p.resize((W * scale, H * scale), Image.NEAREST) if scale > 1 else p
        out.paste(p, (i % cols * (W * scale + 4), i // cols * (H * scale + 4)))
    return out


def main(args):
    raw = "raw" in args
    args = [a for a in args if a != "raw"]
    name, what, *rest = args
    OUT.mkdir(parents=True, exist_ok=True)
    if what == "figures":
        films = sorted(p.stem for p in (ROOT / "agent/desktv/films").glob("[a-z]*.py")
                       if "def draw(t, length)" in p.read_text()) if name == "all" else [name]
        with concurrent.futures.ProcessPoolExecutor(6) as pool:
            for line in pool.map(figures, films):
                print(line, flush=True)
        return
    length = film(name)[1]
    if what == "sheet":
        rows, cols = map(int, rest or (3, 4))
        n = rows * cols
        image = grid(play(name, [round(length * (i + 0.5) / n * FPS) / FPS for i in range(n)], raw), cols)
    elif what == "strip":
        count = int(rest[1]) if len(rest) > 1 else 16
        image = grid(play(name, [float(rest[0]) + i / FPS for i in range(count)], raw), 4)
    else:
        image = grid(play(name, [float(t) for t in rest], raw), 2 if len(rest) > 1 else 1, 3)
    path = OUT / f"{name}-{what}.png"
    image.save(path)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1:])
