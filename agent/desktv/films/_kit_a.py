"""Tools shared by the typing, coffee and thinking films: lit sprites, blur along a line, steam."""
import math

from PIL import Image, ImageChops, ImageFilter

from ..stage import H, W, Layer, gradient, noise, put

MARGIN = 14  # kept around the screen, so that light on edges does not show its border


def scaled(band, strength):
    """A mask, weaker or stronger."""
    return band.point([min(255, round(i * strength)) for i in range(256)])


class Sprite:
    """A finished picture with its place, cheap to light and to lay down.

    Light is added at screen size: far faster than on the big sheet, and just as smooth."""

    def __init__(self, layer, blur=0.0):
        box = layer.image.getbbox() or (0, 0, 1, 1)
        s, room = layer.s, math.ceil(blur * 2) + 1
        x0 = max(0, box[0] // s - room, -MARGIN - layer.x)     # what is off the screen costs time
        y0 = max(0, box[1] // s - room, -MARGIN - layer.y)
        x1 = max(x0 + 1, min(layer.w, -(-box[2] // s) + room, W + MARGIN - layer.x))
        y1 = max(y0 + 1, min(layer.h, -(-box[3] // s) + room, H + MARGIN - layer.y))
        cut = layer.image.crop((x0 * s, y0 * s, x1 * s, y1 * s))
        flat = cut.convert("RGBa")                          # so that edges keep their own colour
        flat = flat.reduce(s) if s > 1 else flat
        if blur:
            flat = flat.filter(ImageFilter.GaussianBlur(blur))
        self.image = flat.convert("RGBA")
        self.x, self.y = layer.x + x0, layer.y + y0

    def _colour(self, rgb):
        rgb = rgb.convert("RGB")
        rgb.putalpha(self.image.getchannel("A"))
        self.image = rgb
        return self

    def shade(self, *colours, sideways=False):
        """Colours spread evenly from top to bottom, or from left to right, times what is there."""
        w, h = self.image.size
        stops = [(i / (len(colours) - 1), c) for i, c in enumerate(colours)]
        if sideways:
            ramp = gradient(stops, h, w).transpose(Image.TRANSPOSE)
        else:
            ramp = gradient(stops, w, h)
        return self._colour(ImageChops.multiply(self.image.convert("RGB"), ramp))

    def edge(self, dx, dy, colour, strength=1.0, soft=0.6):
        """Light on the edges that face (-dx, -dy). Small and sharp, or wide and soft for volume."""
        alpha = self.image.getchannel("A")
        moved = Image.new("L", alpha.size, 0)
        moved.paste(alpha, (round(dx), round(dy)))
        rim = ImageChops.subtract(alpha, moved)
        if soft:
            rim = ImageChops.darker(rim.filter(ImageFilter.GaussianBlur(soft)), alpha)
        return self._colour(Image.composite(Image.new("RGB", alpha.size, colour),
                                            self.image.convert("RGB"), scaled(rim, strength)))

    def onto(self, image, dx=0, dy=0, alpha=1.0):
        sprite = self.image
        if alpha < 1:
            sprite = sprite.copy()
            sprite.putalpha(scaled(sprite.getchannel("A"), max(0, alpha)))
        put(image, sprite, self.x + dx, self.y + dy)
        return image

    def cast(self, image, dx, dy, blur, dark, colour=(8, 8, 20)):
        """Its own soft shadow, on whatever lies behind it."""
        room = math.ceil(blur * 2)
        mask = Image.new("L", (self.image.width + room * 2, self.image.height + room * 2), 0)
        mask.paste(self.image.getchannel("A"), (room, room))
        mask = scaled(mask.filter(ImageFilter.GaussianBlur(blur)), dark)
        image.paste(colour, (round(self.x + dx) - room, round(self.y + dy) - room), mask)
        return self

    def lit(self, light):
        """Under a `Light`, on its own: so that a window behind it can keep its brightness."""
        w, h = self.image.size
        x, y = max(0, min(self.x, W - w)), max(0, min(self.y, H - h))      # stays on the map
        x, y = (self.x if w > W else x), (self.y if h > H else y)
        part = light.map.crop((x, y, x + w, y + h))
        return self._colour(ImageChops.multiply(self.image.convert("RGB"), part))

    def copy(self):
        twin = object.__new__(Sprite)
        twin.image, twin.x, twin.y = self.image, self.x, self.y
        return twin


def steam(image, x, y, t, tall=40, wide=5, colour=(255, 250, 240), strength=0.4, seed=0):
    """Wisps that rise, curl and thin out."""
    sheet = Layer((x - wide * 5, y - tall - 8, x + wide * 5, y + 4), 1)
    for strand in range(3):
        for i in range(14):
            u = (i / 14 + t * 0.32 + strand * 0.21) % 1
            sway = noise(t * 0.8 - u * 3.2, seed + strand * 5) * wide * (0.3 + 1.7 * u)
            thick = wide * (0.28 + 0.5 * u)
            fade = strength * math.sin(math.pi * u) ** 1.2 * 90
            sheet.ellipse(x + (strand - 1) * wide * 0.7 + sway, y - u * tall, thick, thick * 1.7,
                          colour + (int(fade),))
    sheet.onto(image, blur=wide * 0.35)
    return image


def hull(points):
    """The outline round a few points."""
    points = sorted(points)

    def half(row):
        out = []
        for p in row:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])
