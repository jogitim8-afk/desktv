"""Turns pictures into the fewest, smallest JPEG rectangles that keep up with the screen."""
import io

from PIL import Image, ImageChops

from .draw import H, W
from .link import MAX_JPEG

TILE = 16
BEST, WORST = 86, 34
TARGET = 10_000  # bytes per picture: leaves the board and the line some headroom


def jpeg(image, quality):
    out = io.BytesIO()
    image.save(out, "JPEG", quality=quality, subsampling=2, optimize=True)
    return out.getvalue()


def changed_boxes(old, new, limit=2):  # two fit the window at once
    """Up to `limit` 16-pixel aligned boxes that cover every difference."""
    r, g, b = ImageChops.difference(old, new).split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    rows = []  # [x0, y0, x1, y1] per band of tiles that changed
    for y in range(0, H, TILE):
        box = diff.crop((0, y, W, y + TILE)).getbbox()
        if box:
            x0, x1 = box[0] // TILE * TILE, -(-box[2] // TILE) * TILE
            rows.append([x0, y, x1, y + TILE])

    def area(b):
        return (b[2] - b[0]) * (b[3] - b[1])

    def union(a, b):
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]

    while len(rows) > 1:
        # Join the neighbours that waste the fewest pixels, while that is cheap or needed.
        waste, i = min((area(union(rows[i], rows[i + 1])) - area(rows[i]) - area(rows[i + 1]), i)
                       for i in range(len(rows) - 1))
        # The board takes a while over every packet, so split only if it saves a lot.
        if len(rows) <= limit and waste > W * H // 4:
            break
        rows[i:i + 2] = [union(rows[i], rows[i + 1])]
    return rows


class Encoder:
    """Remembers what the board shows and picks the quality the line can carry."""

    def __init__(self):
        self.shown = None
        self.quality = 72

    def reset(self):
        self.shown = None

    def budget(self, baud, fps):
        return min(TARGET, baud / 10 / fps * 0.85)

    def encode(self, image, baud, fps):
        """[(x, y, w, h, jpeg)] that bring the board's picture up to `image`."""
        if self.shown is None:
            boxes = [[0, 0, W, H]]
        else:
            boxes = changed_boxes(self.shown, image)
        if not boxes:
            return []
        budget = self.budget(baud, fps)
        while True:
            parts = [(b[0], b[1], b[2] - b[0], b[3] - b[1], jpeg(image.crop(b), self.quality))
                     for b in boxes]
            too_big = any(len(p[4]) > MAX_JPEG for p in parts)
            if not too_big or self.quality <= 5:
                break
            self.quality = max(5, self.quality - 12)
        self.shown = image
        total = sum(len(p[4]) for p in parts)
        if total > budget:
            self.quality = max(WORST, self.quality - (8 if total > budget * 1.3 else 3))
        elif total < budget * 0.75:
            self.quality = min(BEST, self.quality + 3)
        return [p for p in parts if len(p[4]) <= MAX_JPEG]
