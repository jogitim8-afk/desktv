"""The idle screen: picks Sparky scenes and the user's own GIFs, one after another."""
import random
from pathlib import Path

from PIL import Image, ImageOps

from .config import log
from .draw import H, W, Pen
from .scenes import ALL, DAY

FPS = 10
MAX_PIXELS = 4_000_000  # per GIF frame; bigger ones would stall the agent


def is_night(hour):
    return hour >= 23 or hour < 7


class Gif:
    """An animated file played frame by frame on its own timing."""

    def __init__(self, path):
        self.path = path
        self.image = Image.open(path)
        if self.image.width * self.image.height > MAX_PIXELS:
            raise ValueError("too large")
        self.times, total = [], 0.0
        for i in range(min(getattr(self.image, "n_frames", 1), 600)):
            self.image.seek(i)
            self.image.load()  # WebP only knows a frame's duration after decoding it
            ms = self.image.info.get("duration") or 100
            total += (ms if ms > 10 else 100) / 1000  # browsers treat 0 as 0.1 s too
            self.times.append(total)
        self.total = total
        # Whole loops only, between 6 and 15 seconds where the file allows.
        self.length = total * max(1, int(-(-6 // total))) if total < 15 else 15.0
        self._shown, self._frame = None, None

    def render(self, t):
        t %= self.total
        index = next((i for i, end in enumerate(self.times) if t < end), 0)
        if index != self._shown:
            self.image.seek(index)
            frame = self.image.convert("RGBA")
            flat = Image.new("RGBA", frame.size, (38, 26, 36, 255))
            flat.alpha_composite(frame)
            self._frame = ImageOps.fit(flat.convert("RGB"), (W, H), Image.BILINEAR)
            self._shown = index
        return self._frame.copy()


class IdleScreen:
    name = "idle"
    fps = FPS

    def __init__(self, gif_dir, claude=lambda: "idle", hour=lambda: 12):
        self.gif_dir = Path(gif_dir)
        self.claude, self.hour = claude, hour
        self.scene = None       # name, or a Gif
        self._start = self._length = 0.0
        self._turn = 0
        self._bag, self._gifs, self._broken = [], [], set()
        self._claude, self._claude_at = "idle", -1e9

    def _gif_files(self):
        try:
            files = sorted(p for p in self.gif_dir.iterdir()
                           if p.suffix.lower() in (".gif", ".webp") and p.is_file())
        except OSError:
            return []
        return [p for p in files if (p, p.stat().st_mtime) not in self._broken]

    def _from_bag(self, bag, items):
        """Random order, nothing twice until everything has had its turn."""
        bag[:] = [x for x in bag if x in items]
        if not bag:
            bag.extend(random.sample(items, len(items)))
            if len(bag) > 1 and bag[-1] in (self.scene, getattr(self.scene, "path", None)):
                bag.insert(0, bag.pop())
        return bag.pop()

    def _pick(self):
        self._turn += 1
        if self._claude == "working" and self._turn % 2 and self.scene != "typing":
            return "typing"
        if is_night(self.hour()) and self._turn % 2 and self.scene != "sleeping":
            return "sleeping"
        files = self._gif_files()
        # Turns alternate between our own scenes and the user's GIFs.
        while files and self._turn % 4 in (0, 3):
            path = self._from_bag(self._gifs, files)
            try:
                return Gif(path)
            except Exception as e:
                self._skip(path, e)
                files.remove(path)
        if self._turn % 7 == 0:
            return "clock"
        return self._from_bag(self._bag, list(DAY))

    def _skip(self, path, error):
        log.warning("skipping broken animation %s (%s)", path.name, type(error).__name__)
        try:
            self._broken.add((path, path.stat().st_mtime))
        except OSError:
            pass

    def play(self, scene, now):
        self.scene, self._start = scene, now
        self._length = ALL[scene][1] if isinstance(scene, str) else scene.length

    def next(self, now):
        self.play(self._pick(), now)

    def render(self, now):
        if now - self._claude_at > 1.0:
            before, self._claude, self._claude_at = self._claude, self.claude(), now
            if self._claude == "working" and before != "working":
                self._turn = 0
                self.play("typing", now)
        if self._claude == "waiting":
            if self.scene != "needs you":
                self.play("needs you", now)
        elif self.scene is None or self.scene == "needs you" or now - self._start >= self._length:
            self.next(now)
        # Scenes move in steps, like drawings held on a film.
        t = int((now - self._start) * FPS + 1e-6) / FPS
        if not isinstance(self.scene, str):
            try:
                return self.scene.render(t)
            except Exception as e:
                self._skip(self.scene.path, e)
                self.next(now)
                return self.render(now)
        pen = Pen()
        ALL[self.scene][0](pen, t, self._length)
        return pen.finish()

    def on_tap(self, x, y, now):
        self.next(now)

    def on_boot(self, now):
        self.next(now)
