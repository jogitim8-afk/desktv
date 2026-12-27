"""Text in any script: Outfit first, system fonts for the glyphs it doesn't have."""
import os
import struct
import sys
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

from PIL import ImageDraw, ImageFont

OUTFIT = Path(__file__).with_name("outfit.ttf")

# Fallback files in order of preference; whatever exists on this computer is used.
FALLBACKS = [
    "NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "segoeuib.ttf", "arialbd.ttf",
    "NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", "DroidSansFallbackFull.ttf",
    "msyhbd.ttc", "msyh.ttc", "malgunbd.ttf", "meiryob.ttc", "YuGothB.ttc",
    *(f"NotoSans{script}-Bold.ttf" for script in (
        "Arabic", "Hebrew", "Devanagari", "Bengali", "Tamil", "Telugu", "Kannada",
        "Malayalam", "Gujarati", "Gurmukhi", "Sinhala", "Thai", "Lao", "Khmer",
        "Myanmar", "Ethiopic", "Armenian", "Georgian")),
    "Nirmala.ttf", "LeelawUI.ttf", "NotoSansSymbols-Regular.ttf",
    "NotoSansSymbols2-Regular.ttf", "DejaVuSans.ttf", "seguisym.ttf",
]


@lru_cache(maxsize=1)
def fallback_paths():
    if sys.platform == "win32":
        roots = [Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"]
    else:
        roots = [Path("/usr/share/fonts"), Path.home() / ".local/share/fonts"]
    found = {}
    for root in roots:
        for folder, _, files in os.walk(root):
            for name in files:
                found.setdefault(name.lower(), os.path.join(folder, name))
    return [found[n.lower()] for n in FALLBACKS if n.lower() in found]


@lru_cache(maxsize=None)
def coverage(path):
    """The code point ranges a font file has glyphs for, read from its cmap table."""
    try:
        with open(path, "rb") as f:
            data = f.read()
        base = struct.unpack_from(">I", data, 12)[0] if data[:4] == b"ttcf" else 0
        for i in range(struct.unpack_from(">H", data, base + 4)[0]):
            tag, _, offset, _ = struct.unpack_from(">4sIII", data, base + 12 + 16 * i)
            if tag == b"cmap":
                return _cmap(data, offset)
    except (OSError, struct.error):
        pass
    return ()


def _cmap(data, cmap):
    tables = {}
    for i in range(struct.unpack_from(">H", data, cmap + 2)[0]):
        offset = cmap + struct.unpack_from(">HHI", data, cmap + 4 + 8 * i)[2]
        tables[struct.unpack_from(">H", data, offset)[0]] = offset
    if 12 in tables:  # all of Unicode
        at = tables[12]
        count = struct.unpack_from(">I", data, at + 12)[0]
        return tuple(struct.unpack_from(">II", data, at + 16 + 12 * i) for i in range(count))
    if 4 in tables:  # the basic plane only
        at = tables[4]
        n = struct.unpack_from(">H", data, at + 6)[0] // 2
        ends = struct.unpack_from(f">{n}H", data, at + 14)
        starts = struct.unpack_from(f">{n}H", data, at + 16 + 2 * n)
        return tuple((s, e) for s, e in zip(starts, ends) if s != 0xFFFF)
    return ()


def has(path, char):
    code, ranges = ord(char), coverage(path)  # sorted, as the font format demands
    i = bisect_right(ranges, (code, 0x110000)) - 1
    return i >= 0 and code <= ranges[i][1]


@lru_cache(maxsize=64)
def font(size, path=str(OUTFIT)):
    try:
        loaded = ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default(size)
    if path == str(OUTFIT):
        try:
            loaded.set_variation_by_axes([700])  # bold reads best on a small screen
        except (OSError, ValueError):
            pass
    return loaded


@lru_cache(maxsize=256)
def runs(text):
    """[(font file, piece of text)]. Characters that no font has are dropped."""
    text = "".join(c for c in text if c.isprintable())
    primary = str(OUTFIT)
    if all(has(primary, c) for c in text):
        return ((primary, text),) if text else ()
    out = []
    for char in text:
        current = out[-1][0] if out else primary
        if char == " " or has(current, char):
            path = current
        else:
            path = next((p for p in (primary, *fallback_paths()) if has(p, char)), None)
        if path is None:
            continue
        if out and out[-1][0] == path:
            out[-1][1] += char
        else:
            out.append([path, char])
    return tuple((p, s) for p, s in out)


def width(text, size):
    return sum(font(size, p).getlength(s) for p, s in runs(text))


def draw(image_or_draw, xy, text, size, fill, anchor="l", **style):
    """Draw with the baseline placed so that xy[1] is the top of the capitals' line.
    anchor: l = xy is the left edge, m = the middle, r = the right edge."""
    d = image_or_draw if hasattr(image_or_draw, "text") else ImageDraw.Draw(image_or_draw)
    x, y = xy
    if anchor != "l":
        x -= width(text, size) / (2 if anchor == "m" else 1)
    for path, piece in runs(text):
        f = font(size, path)
        d.text((x, y + size * 0.82), piece, font=f, fill=fill, anchor="ls", **style)
        x += f.getlength(piece)


def _room(text, size, limit, end=""):
    """How many letters of text, followed by end, are no wider than limit."""
    low, high = 0, len(text)
    while low < high:
        middle = (low + high + 1) // 2
        if width(text[:middle] + end, size) <= limit:
            low = middle
        else:
            high = middle - 1
    return low


def fit(text, size, limit):
    """text, cut short with an ellipsis if it is wider than limit."""
    if width(text, size) <= limit:
        return text
    return text[:_room(text, size, limit, "…")].rstrip() + "…"


def wrap(text, size, limit, lines=2):
    out, rest = [], text.strip()
    while rest and len(out) < lines - 1 and width(rest, size) > limit:
        cut = max(1, _room(rest, size, limit))
        space = rest.rfind(" ", 0, cut + 1)
        cut = space if space > cut // 2 else cut
        out.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        out.append(fit(rest, size, limit))
    return out
