"""Turns pictures into the fewest, smallest JPEG rectangles that keep up with the screen."""
import io

from PIL import Image, ImageChops

from .link import MAX_JPEG
from .stage import H, W

TILE = 16
BEST, WORST = 86, 34
FINE = 78               # still parts sent rougher than this are sent again when there is room
TARGET = 10_000  # bytes per picture: leaves the board and the line some headroom


def on_line(size, baud):
    """Seconds that a picture is under way, measured: the USB chip adds its own time to every byte."""
    return 0.003 + size * (10 / baud + 1.56e-6)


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
        self._sent = {}     # tile (column, row): the quality it was last sent with

    def reset(self):
        self.shown = None

    def budget(self, baud, fps):
        return min(TARGET, (0.92 / fps - on_line(0, baud)) / (on_line(1, baud) - on_line(0, baud)))

    def encode(self, image, baud, fps):
        """[(x, y, w, h, jpeg)] that bring the board's picture up to `image`."""
        if self.shown is None:
            boxes = [[0, 0, W, H]]
        else:
            boxes = changed_boxes(self.shown, image)
        budget = self.budget(baud, fps)
        if not boxes:
            return self._sharpen(image, boxes, budget)
        while True:
            parts = [(b[0], b[1], b[2] - b[0], b[3] - b[1], jpeg(image.crop(b), self.quality))
                     for b in boxes]
            too_big = any(len(p[4]) > MAX_JPEG for p in parts)
            if not too_big or self.quality <= 5:
                break
            self.quality = max(5, self.quality - 12)
        self.shown = image
        for box in boxes:
            self._mark(box, self.quality)
        total = sum(len(p[4]) for p in parts)
        if total > budget:
            self.quality = max(WORST, self.quality - (8 if total > budget * 1.3 else 3))
        elif total < budget * 0.75:
            self.quality = min(BEST, self.quality + 3)
        parts = [p for p in parts if len(p[4]) <= MAX_JPEG]
        if len(parts) < 2 and total < budget * 0.75:
            parts += self._sharpen(image, boxes, budget - total)
        return parts

    def _mark(self, box, quality):
        for y in range(box[1] // TILE, box[3] // TILE):
            for x in range(box[0] // TILE, box[2] // TILE):
                self._sent[x, y] = quality

    def _sharpen(self, image, moving, room):
        """One more strip with a still part that went out rough, if it fits in the room left."""
        def still(x, y):
            return not any(b[0] <= x * TILE < b[2] and b[1] <= y * TILE < b[3] for b in moving)

        rows = {}
        for (x, y), quality in self._sent.items():
            if quality < FINE and still(x, y):
                rows.setdefault(y, []).append(x)
        if not rows:
            return []
        y = max(rows, key=lambda row: len(rows[row]))
        left = min(rows[y])
        right = next((b[0] // TILE for b in sorted(moving) if b[1] <= y * TILE < b[3] and b[0] // TILE > left),
                     W // TILE)
        right = min(right, max(rows[y]) + 1)
        while right > left:
            box = (left * TILE, y * TILE, right * TILE, (y + 1) * TILE)
            data = jpeg(image.crop(box), BEST)
            if len(data) <= min(room, MAX_JPEG):
                self._mark(box, BEST)
                return [(box[0], box[1], box[2] - box[0], TILE, data)]
            right = left + (right - left) // 2
        return []
