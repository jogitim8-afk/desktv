"""The idle screen: picks Clawd's films and the user's own GIFs, one after another."""
import bisect
import io
import math
import random
import threading
import time
from pathlib import Path

from PIL import Image, ImageOps

from .config import log
from .films import ALL, DAY, load
from .stage import H, W

FPS = 60                # as many as the line takes: a film can be drawn at any moment
EARLY = 3.0             # seconds before the end the next one is made ready
MAX_PIXELS = 4_000_000  # per GIF frame
LONGEST = 15.0          # seconds shown of a long GIF
READ_TIME = 10.0        # a GIF that takes longer to read is cut there


def is_night(hour):
    return hour >= 23 or hour < 7


class Gif:
    """An animated file on its own timing, read completely and kept as small pictures.

    Reading a big one takes seconds, so do it in a thread."""

    def __init__(self, path):
        self.path = path
        self.times, self._pictures, total = [], [], 0.0
        with Image.open(path) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ValueError("too large")
            give_up = time.monotonic() + READ_TIME
            for i in range(getattr(image, "n_frames", 1)):
                image.seek(i)
                frame = image.convert("RGBA")  # WebP only knows a frame's duration after this
                ms = image.info.get("duration") or 100
                total += (ms if ms > 10 else 100) / 1000  # browsers treat 0 as 0.1 s too
                self.times.append(total)
                self._pictures.append(self._small(frame))
                if total >= LONGEST or time.monotonic() > give_up:
                    break
                time.sleep(0.002)  # the screen goes on meanwhile
        self.total = total
        # Whole loops only, between 6 and 15 seconds where the file allows.
        self.length = min(LONGEST, total * max(1, math.ceil(6 / total)))
        self._shown, self._frame = None, None

    @staticmethod
    def _small(frame):
        flat = Image.new("RGBA", frame.size, (38, 26, 36, 255))
        flat.alpha_composite(frame)
        out = io.BytesIO()
        ImageOps.fit(flat.convert("RGB"), (W, H), Image.BILINEAR).save(out, "JPEG", quality=95, subsampling=0)
        return out.getvalue()

    def render(self, t):
        index = min(bisect.bisect_right(self.times, t % self.total), len(self.times) - 1)
        if index != self._shown:
            self._shown, self._frame = index, Image.open(io.BytesIO(self._pictures[index])).convert("RGB")
        return self._frame.copy()


class Coming:
    """What is shown next, made ready in a thread while the present film goes on."""

    def __init__(self, what, ready=False):
        self.what, self.scene, self.error, self.done = what, what, None, ready
        if not ready:
            threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            if isinstance(self.what, Path):
                self.scene = Gif(self.what)
            else:
                self.scene = self.what
                film = load(self.what)
                film.draw(0.0, film.LENGTH)  # paints its backdrop
        except Exception as e:  # a film's fault is reported when its turn comes
            self.error = e
        self.done = True


class IdleScreen:
    name = "idle"
    fps = FPS

    def __init__(self, gif_dir, claude=lambda: "idle", hour=lambda: 12):
        self.gif_dir = Path(gif_dir)
        self.claude, self.hour = claude, hour
        self.scene = None       # name, or a Gif
        self._t = self._now = self._length = 0.0  # how far the scene is; when that was
        self.step = 0.13        # most seconds that a scene moves on per picture
        self._turn = 0
        self._bag, self._gifs, self._broken = [], [], set()
        self._claude, self._claude_at = "idle", -1e9
        self._next = None                 # a Coming
        self._hurry = False               # a tap: don't wait for the end
        self._failed = set()              # films with a fault: not shown again
        self.held = {}                    # films on the board's card: name -> seconds
        self.turns = 0                    # counts every start of a scene
        self._over, self._began = False, 0.0  # a film that the board plays has ended; it started then

    def _gif_files(self):
        try:
            found = sorted(self.gif_dir.iterdir())
        except OSError:
            return []
        files = []
        for path in found:
            try:
                if (path.suffix.lower() in (".gif", ".webp") and path.is_file()
                        and (path, path.stat().st_mtime) not in self._broken):
                    files.append(path)
            except OSError:
                pass  # deleted this very moment
        return files

    def _from_bag(self, bag, items):
        """Random order, nothing twice until everything has had its turn."""
        bag[:] = [x for x in bag if x in items]
        if not bag:
            bag.extend(random.sample(items, len(items)))
            if len(bag) > 1 and bag[-1] in (self.scene, getattr(self.scene, "path", None)):
                bag.insert(0, bag.pop())
        return bag.pop()

    def _pick(self):
        """What to show next: the name of a film, the path of a GIF, or None."""
        self._turn += 1
        if self._claude == "working" and self._turn % 2 and self._usable("typing"):
            return "typing"
        if is_night(self.hour()) and self._turn % 2 and self._usable("sleeping"):
            return "sleeping"
        files = self._gif_files()
        if files and self._turn % 4 in (0, 3):  # turns alternate between films and GIFs
            return self._from_bag(self._gifs, files)
        if self._turn % 7 == 0 and self._usable("clock"):
            return "clock"
        return self._film()

    def _film(self):
        films = [name for name in DAY if name not in self._failed]
        return self._from_bag(self._bag, films) if films else None

    def _usable(self, name):
        return name != self.scene and name not in self._failed

    def _skip(self, path, error):
        log.warning("skipping broken animation %s (%s)", path.name, type(error).__name__)
        try:
            self._broken.add((path, path.stat().st_mtime))
        except OSError:
            pass

    def _fault(self, name, error):
        log.warning("film %s failed (%s: %s)", name, type(error).__name__, error)
        self._failed.add(name)

    def play(self, scene, now):
        """scene: the name of a film, a Gif, or None for a dark screen."""
        self.scene, self._t, self._now, self._length = scene, 0.0, now, 10.0
        self.turns, self._over, self._began = self.turns + 1, False, now
        if isinstance(scene, str):
            try:
                self._length = load(scene).LENGTH
            except Exception as e:
                self._fault(scene, e)
        elif scene:
            self._length = scene.length

    def next(self, now):
        """Go on at once, to a film: a GIF would have to be read first."""
        what, self._next, self._hurry = self._pick(), None, False
        if isinstance(what, Path):
            self._gifs.append(what)  # its turn comes later
            self._turn -= 1
            what = self._film()
        self.play(what, now)

    def _go_on(self, now):
        """Change to what was made ready, as soon as it is."""
        if self._next is None:
            what = self._pick()
            if what is None:
                return self.next(now)
            self._next = Coming(what, what in self.held)
        if not self._next.done:
            return
        ready, self._next = self._next, None
        if isinstance(ready.what, Path) and ready.error:
            self._skip(ready.what, ready.error)  # and choose another one with the next picture
            return
        self._hurry = False
        self.play(ready.scene, now)

    def _advance(self, now):
        """After a hold-up the scene goes on where it was: a jump looks worse than a pause."""
        self._t += min(max(0.0, now - self._now), self.step)
        self._now = now

    def on_board(self, now):
        """The film that the board should play from its card, or None: then render() is needed.
        Every new value of `turns` means: start it now."""
        if self.scene is not None and self.scene not in self.held:
            return None
        over = self._over or now - self._began > self.held.get(self.scene, 0) + 4
        self._t = self._length if over else min(now - self._began, self._length - 0.01)
        self._now = now
        turns = self.turns
        self._change(now)
        if over and self.turns == turns and self._next is None:  # nothing else to show: once more
            self.play(self.scene, now)
        return self.scene if self.scene in self.held else None

    def ended(self, now):
        """The board has played its film. False if that was much too soon: it can't read its card."""
        self._over = True
        return self.scene not in self.held or now - self._began > self.held[self.scene] / 2

    def render(self, now):
        self._advance(now)
        self._change(now)
        for _ in range(len(ALL) + 1):  # a film with a fault makes room for the next one
            picture = self._picture(now)
            if picture:
                return picture
            self.next(now)
        return Image.new("RGB", (W, H))

    def _change(self, now):
        """Another scene, if it is time for one."""
        if now - self._claude_at > 1.0:
            before, self._claude, self._claude_at = self._claude, self.claude(), now
            if self._claude == "working" and before != "working":
                self._turn, self._next, self._hurry = 0, None, False
                self.play("typing", now)
        if self._claude == "waiting" and "needs_you" not in self._failed:
            if self.scene != "needs_you":
                self.play("needs_you", now)
        elif self.scene is None or self.scene == "needs_you":
            self.next(now)
        elif self._hurry or self._t >= self._length:
            self._go_on(now)
        elif self._next is None and self._t > self._length - EARLY:
            what = self._pick()
            self._next = Coming(what, what in self.held) if what else None

    def _picture(self, now):
        """This moment of the scene, or None if it can't be drawn."""
        if self.scene is None or self.scene in self._failed:
            return None
        try:
            if isinstance(self.scene, str):
                return load(self.scene).draw(self._t % self._length, self._length)
            return self.scene.render(self._t)
        except Exception as e:
            if isinstance(self.scene, str):
                self._fault(self.scene, e)
            else:
                self._skip(self.scene.path, e)
            return None

    def on_tap(self, x, y, now):
        self._hurry = True

    def on_boot(self, now):
        self._hurry = True
