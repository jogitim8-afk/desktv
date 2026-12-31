"""The main loop: board events in, pictures out."""
import threading
import time

from . import clips
from .config import clock, fault, log
from .director import Director
from .encoder import Encoder, on_line
from .films import ALL
from .link import Link
from .music_source import create_source
from .server import Browser, serve


MOST = 20          # pictures per second when the line is fast: the board needs up to 46 ms for each
PICTURE = 5500     # bytes a picture needs to look good
RATES = (MOST, 15, 12, 10, 8)


def rate(baud):
    """The most pictures per second that the line carries without spoiling them."""
    return next((r for r in RATES if Encoder().budget(baud, r) >= PICTURE), RATES[-1])


class App:
    def __init__(self, settings, music=None, **director):
        self.link = Link(settings["port"], settings["baud"])
        self.browser = Browser()
        self.server = serve(self.browser, settings["http_port"])
        if music is None:
            music = create_source(lambda: self.link.casting and settings["music"])
        self.director = Director(self.browser, music, settings, **director)
        self.encoder = Encoder()
        self.stop = threading.Event()
        self._next = 0.0      # when the next picture should be on the board
        self._made = None     # that picture, ready to go: (its moment, parts, seconds on the line)
        self._light = None
        self._playing = None  # (turn, film) that the board shows from its card

    def _start_cast(self):
        self._playing = None
        self.director.idle.held = {}
        self.encoder.reset()
        self.director.reset()
        self.director.rate = rate(self.link.baud)
        self._light, self._next, self._made = None, 0.0, None

    def _films(self):
        """Which films the board has on its card. Old versions of a film don't count."""
        films = self.link.films
        if bool(films) == bool(self.director.idle.held):
            return
        held = {name: count / fps for name, (fps, count, mark) in films.items()
                if name in ALL and mark == clips.stamp(name)}
        if len(held) < len(films):
            log.info("%d films on the card are old: run tools/card.py", len(films) - len(held))
        self.director.idle.held, self.link.films = held, films if held else {}

    def _on_board(self):
        """True while the board plays one of its own films: nothing has to be drawn or sent."""
        film = self.director.on_board()
        if film is None:
            if self._playing:  # the board's picture is unknown now
                self._playing, self._made = None, None
                self.encoder.reset()
                self.director.from_dark()
            return False
        if film != self._playing:
            self._playing, self._made = film, None
            self.link.play(film[1])
        return True

    def _dim(self):
        light = self.director.light
        if light != self._light and self.link.ready():
            self.link.send_light(light)
            self._light = light

    def _make(self, now):
        """Draws the next picture for the moment it will be seen, not for the moment we got to it."""
        period = 1 / self.director.fps
        slot = self._next if now - self._next < period else now
        image = self.director.render(slot)
        parts = self.encoder.encode(image, self.link.baud, self.director.fps)
        self._made = slot, parts, sum(on_line(len(p[4]) + 20, self.link.baud) for p in parts)

    def _send(self, now):
        slot, parts, wire = self._made
        self._made = None
        for x, y, w, h, data in parts:
            self.link.send_image(x, y, w, h, data)
        period, there = 1 / self.director.fps, now + wire
        self._next = slot + period if there - slot < period else there + period

    def step(self):
        """One turn of the loop. Returns how long it may sleep."""
        for event in self.link.poll():
            if event[0] == "cast":
                self._start_cast()
            elif event[0] == "tap":
                self.director.on_tap(event[1], event[2])
                self._next = 0.0  # answer a touch at once
            elif event[0] == "done":
                if not self.director.idle.ended(clock()):
                    log.warning("the board broke off a film: drawing them here from now on")
                    self.link.films = {}
                if event[1]:
                    log.info("film %s: %d pictures late", self._playing and self._playing[1], event[1])
            elif event[0] == "boot":
                self.director.on_boot()
                self._next = 0.0
        if not self.link.casting:
            self.browser.want = False
            if self.link.state == "closed":
                return 0.5
            return 0.01 if self.link.state == "asked" else 0.05
        if self.link.fresh:  # just started, or a packet was damaged
            self.link.fresh = False
            self.encoder.reset()
            self._made = self._playing = None
            self._light = None  # it may have been the brightness
        self.director.update()
        if self.link.card == "?":  # it is looking through its card
            return 0.005
        self._films()
        if self._on_board():
            self._dim()
            return 0.01
        # Films and music are known in advance: their next picture is made at once, and leaves so
        # early that it has arrived on the beat, whether it is large or small.
        ahead = 1 / self.director.fps if self.director.foreseen else 0.0
        if self._made is None and clock() >= self._next - ahead:
            self._make(clock())
        if self._made is None:
            return min(0.008, max(0.001, self._next - ahead - clock()))
        self._dim()
        due = self._made[0] - (self._made[2] if ahead else 0.0)
        now = clock()
        if now >= due and self.link.ready():
            self._send(now)
            return 0.001
        return min(0.008, max(0.001, due - now))

    def run(self):
        try:
            while not self.stop.is_set():
                try:
                    pause = self.step()
                except Exception as e:  # one fault must not switch the screen off
                    fault("main loop", e)
                    pause = 0.5
                time.sleep(pause)
        finally:
            self.link.leave()
            self.link.close()
            self.server.shutdown()
            self.server.server_close()
