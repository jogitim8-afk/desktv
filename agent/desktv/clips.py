"""Clawd's films as files for the board's memory card (PROTOCOL.md, section 3).

The board plays them by itself: smoother than the USB line allows, and without a computer.
Each picture holds one or two JPEGs with what has changed, one for each of the board's cores.
"""
import hashlib
import struct
from pathlib import Path

from .encoder import changed_boxes, jpeg
from .films import DAY, load
from .stage import H, W

FPS = 30
BLOCK = 20480           # the board's room for one picture
SECTOR = 512
BEST, WORST, SPARE = 92, 60, 0.86   # JPEG quality; how much of a picture's time the decoding may take
LEAST = 32              # a strip lower than this isn't worth splitting
FILMS = Path(__file__).with_name("films")


def cost(box, size):
    """Milliseconds that one core needs for a part, measured on the board."""
    return 0.2 + (box[2] - box[0]) * (box[3] - box[1]) * 0.000474 + size * 0.00137


def reading(size):
    """Milliseconds for reading from the card. Core 0 does that too, so its part is the smaller one."""
    return 0.5 + size * 0.0006


def stamp(name):
    """Changes with everything that has a say in how the film looks."""
    parts = [FILMS / f"{name}.py", *sorted(FILMS.glob("_*.py")), Path(__file__),
             *(Path(__file__).with_name(f) for f in ("stage.py", "clawd.py", "text.py", "outfit.ttf"))]
    # Line ends differ between computers and mean nothing.
    data = b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in parts)
    return int.from_bytes(hashlib.sha256(data).digest()[:4], "little")


def _split(box, share):
    """An upper part with this share of the rows, and the rest; cut where JPEG blocks end."""
    rows = (box[3] - box[1]) // 16
    if rows * 16 < LEAST:
        return [box]
    cut = box[1] + min(rows - 1, max(1, round(rows * share))) * 16
    return [[box[0], box[1], box[2], cut], [box[0], cut, box[2], box[3]]]


def _pack(image, boxes, quality):
    parts = [(b, jpeg(image.crop(b), quality)) for b in boxes]
    size = 8 + sum(12 + len(data) for _, data in parts)
    times = [cost(b, len(data)) for b, data in parts] + [0.0]
    return parts, size, times


def picture(image, old, fps=FPS):
    """The parts that turn `old` into `image`: as good as the board can decode in time."""
    boxes = [[0, 0, W, H]] if old is None else changed_boxes(old, image)
    if not boxes:
        return [], 8
    whole = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
    limit, quality, share = 1000 / fps * SPARE, BEST, 0.55
    while True:
        ways = [_split(whole, share)] + ([boxes] if len(boxes) == 2 else [])
        packed = [_pack(image, way, quality) for way in ways]
        parts, size, times = min(packed, key=lambda p: max(p[2][0], p[2][1] + reading(p[1])))
        lower = times[1] + reading(size)
        if len(parts) == 2 and len(ways) == 1 and abs(times[0] - lower) > 2.5:   # share the work better
            better = min(0.85, max(0.2, share + (lower - times[0]) / (times[0] + lower) / 2))
            if abs(better - share) > 0.04:
                share = better
                parts, size, times = _pack(image, _split(whole, share), quality)
                lower = times[1] + reading(size)
        if (max(times[0], lower) <= limit and size <= BLOCK) or quality <= WORST:
            if size > BLOCK:
                raise ValueError(f"a picture of {size} bytes")
            return parts, size
        quality -= 4


def record(name, to, fps=FPS, tell=lambda part: None):
    """Draws the whole film and writes it to the file `to`. Returns (pictures, bytes, worst quality time)."""
    film = load(name)
    count = round(film.LENGTH * fps)
    blocks, old, slowest = [], None, 0.0
    for k in range(count):
        image = film.draw(k / fps, film.LENGTH)
        parts, _ = picture(image, old, fps)
        body = b"".join(struct.pack("<4HI", b[0], b[1], b[2] - b[0], b[3] - b[1], len(data)) + data
                        for b, data in parts)
        blocks.append((len(parts), body))
        times = [cost(b, len(data)) for b, data in parts] + [0.0, 0.0]
        slowest = max(slowest, times[0], times[1] + reading(len(body) + 8))
        old = image
        tell((k + 1) / count)
    sizes = [8 + len(body) for _, body in blocks] + [0]
    data = bytearray(struct.pack("<4sHHIIII", b"CLWD", 1, fps, count, sizes[0], stamp(name), int(name in DAY)))
    data += bytes(SECTOR - len(data))
    for (parts, body), following in zip(blocks, sizes[1:]):
        data += struct.pack("<IB3x", following, parts) + body
        data += bytes(-len(data) % SECTOR)
    part = Path(to).with_suffix(".part")
    part.write_bytes(data)
    part.replace(to)
    return count, len(data), slowest


def header(path):
    """(pictures per second, pictures, stamp, whether it is an everyday film) of a film's file."""
    with open(path, "rb") as file:
        magic, version, fps, count, _, mark, flags = struct.unpack("<4sHHIIII", file.read(24))
    if magic != b"CLWD" or version != 1:
        raise ValueError("no film")
    return fps, count, mark, bool(flags & 1)


def pictures(path):
    """The film as the board shows it, for checking: whole pictures, one after another."""
    import io

    from PIL import Image
    data = Path(path).read_bytes()
    size, at = struct.unpack_from("<I", data, 12)[0], SECTOR
    shown = Image.new("RGB", (W, H))
    while size:
        following, parts = struct.unpack_from("<IB", data, at)
        place = at + 8
        for _ in range(parts):
            x, y, w, h, length = struct.unpack_from("<4HI", data, place)
            part = Image.open(io.BytesIO(data[place + 12:place + 12 + length]))
            if part.size != (w, h):
                raise ValueError("a part of the wrong size")
            shown.paste(part, (x, y))
            place += 12 + length
        if place != at + size:
            raise ValueError("lengths don't add up")
        yield shown.copy()
        at += -(-size // SECTOR) * SECTOR
        size = following
