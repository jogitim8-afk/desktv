"""The main loop: board events in, pictures out."""
import threading
import time

from .config import fault
from .director import Director
from .encoder import Encoder
from .link import Link
from .music_source import create_source
from .server import Browser, serve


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
        self._next = 0.0
        self._light = None

    def _start_cast(self):
        self.encoder.reset()
        self.director.reset()
        self._light, self._next = None, 0.0

    def step(self):
        """One turn of the loop. Returns how long it may sleep."""
        for event in self.link.poll():
            if event[0] == "cast":
                self._start_cast()
            elif event[0] == "tap":
                self.director.on_tap(event[1], event[2])
                self._next = 0.0  # answer a touch at once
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
            self._light = None  # it may have been the brightness
        self.director.update()
        now = time.monotonic()
        if now >= self._next and self.link.ready():
            fps = self.director.fps
            image = self.director.render()
            light = self.director.light
            if light != self._light:
                self.link.send_light(light)
                self._light = light
            for x, y, w, h, data in self.encoder.encode(image, self.link.baud, fps):
                self.link.send_image(x, y, w, h, data)
            # An even beat: count from the last slot, not from now.
            period = 1 / fps
            self._next = self._next + period if now - self._next < period else now + period
        return min(0.008, max(0.001, self._next - time.monotonic()))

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
