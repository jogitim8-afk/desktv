#!/usr/bin/env python3
"""A pretend board on a pseudo-terminal that speaks PROTOCOL.md and checks the agent.

It simulates the serial speed and decode time, notices a speed mismatch by reading
the terminal's settings, and notes every rule the agent breaks in `violations`.

Alone: ../agent/.venv/bin/python fake_board.py  (then set "port" to the printed path)
"""
import io
import os
import select
import struct
import sys
import tempfile
import termios
import threading
import time
import tty
import zlib
from pathlib import Path

from PIL import Image

SPEEDS = {getattr(termios, f"B{b}"): b for b in
          (38400, 115200, 460800, 921600, 1000000, 1500000, 2000000)}
CAST_BAUDS = (460800, 921600, 1000000, 1500000, 2000000)


class FakeBoard:
    def __init__(self, folder=None, decode_ms=45, watchdog=5.0):
        self.folder = Path(folder or tempfile.mkdtemp(prefix="fakeboard-"))
        self.path = str(self.folder / "ttyFAKE")
        self.decode, self.watchdog = decode_ms / 1000, watchdog
        self.refuse = set()      # speeds answered with "cast no"
        self.flaky_above = None  # faster than this, packets get lost...
        self.lose_oks = 0        # this many "ok" lines never arrive
        self.deaf = 0            # this many @cast go unheard
        self.damage_light = 0    # this many brightness packets arrive damaged
        self.flaky_how = "lose"  # ...silently, or answered with "bad"
        self.cut = 0             # this many pictures arrive with a gap in the middle
        self.films = None        # on its card: name -> (pictures/s, pictures, stamp). None: an older menu
        self.film_time = 1.0     # how long a film takes, in parts of its real length
        self.played = []         # (when, name)
        self._film = None        # (when it ends)
        self.canvas = Image.new("RGB", (320, 240))
        self.violations = []
        self.bytes = 0           # everything the agent ever wrote
        self.asked = []          # the speeds of every @cast
        self.images, self.jpeg_sizes = 0, []
        self.pings = self.exits = 0
        self.lights = []
        self.lock = threading.RLock()
        self.master = self.slave = None
        self._stop = False
        self._reset()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _reset(self):
        self.baud, self.casting = 115200, False
        self._buffer, self._rx_at, self._queue, self._done_at = b"", 0.0, [], 0.0
        self._last_good = 0.0
        self._reply = None  # (when, speed) of a "cast ok" still to be sent
        self._film = None

    # -- what a test does to the board ------------------------------------------

    def plug(self, greet=True, timeout=5):
        """Appear as a port; once the agent opens it, restart like the real board."""
        with self.lock:
            self.master, self.slave = os.openpty()
            tty.setraw(self.slave)
            os.symlink(os.ttyname(self.slave), self.path)
            self._reset()
        end = time.monotonic() + timeout
        while self.agent_speed() != 115200:
            if time.monotonic() > end:
                raise AssertionError("the agent did not open the port")
            time.sleep(0.02)
        time.sleep(0.2)
        if greet:
            self.menu()

    def unplug(self):
        with self.lock:
            os.unlink(self.path)
            os.close(self.master)
            os.close(self.slave)
            self.master = self.slave = None

    def menu(self, why=1):
        """Restart into the menu. why: 1 RESET pressed, 3 by itself, 4 a crash."""
        with self.lock:
            self._reset()
            self.say(f"menu ready, chosen desktv, touch calibrated, reset {why}, cast 1")

    def say(self, line):
        with self.lock:
            if self.master is None:
                return
            data = (line + "\r\n").encode()
            if self.agent_speed() != self.baud:
                data = b"\xf0\x8f\x00\xfe" * (len(data) // 4)
            os.write(self.master, data)

    def bye(self):
        self.say("bye")
        time.sleep(0.05)
        self.menu(3)

    def close(self):
        self._stop = True
        self.thread.join(2)
        if self.master is not None:
            self.unplug()

    def agent_speed(self):
        with self.lock:
            return SPEEDS.get(termios.tcgetattr(self.slave)[5]) if self.slave is not None else None

    # -- being the board -------------------------------------------------------

    def _run(self):
        while not self._stop:
            with self.lock:
                if self.master is not None:
                    self._turn()
            time.sleep(0.001)

    def _turn(self):
        now = time.monotonic()
        if self._reply and now >= self._reply[0]:
            self._accept(self._reply[1])
        if self._queue and now >= self._queue[0][0]:
            _, seq, started = self._queue.pop(0)
            if self.lose_oks:
                self.lose_oks -= 1
            else:
                self.say(f"ok {seq} {int((now - started) * 1e6)}")
        if self._film and now >= self._film:
            self._film = None
            self.say("done 0")
        if self.casting and now - self._last_good > self.watchdog:
            self.menu(3)
        # Take bytes as fast as the serial line brings them: the sender sets that speed.
        if now >= self._rx_at and select.select([self.master], [], [], 0)[0]:
            speed = self.agent_speed() or self.baud
            data = os.read(self.master, max(64, speed // 4000))
            self.bytes += len(data)
            self._rx_at = max(self._rx_at, now - 0.02) + len(data) * 10 / speed
            if self.agent_speed() == self.baud:
                self._buffer += data
                self._parse()

    def _parse(self):
        while True:
            if not self.casting:
                if b"\n" not in self._buffer:
                    return
                line, self._buffer = self._buffer.split(b"\n", 1)
                words = line.split()
                if len(words) == 2 and words[0] == b"@cast":
                    self._cast(int(words[1]))
                continue
            at = self._buffer.find(b"DC")
            if at:
                if at > 0 or len(self._buffer) > 1:
                    self.violations.append(f"junk while casting: {self._buffer[:20]!r}")
                    self._buffer = self._buffer[at:] if at > 0 else b""
                    continue
                return
            if len(self._buffer) < 12:
                return
            _, kind, seq, length, crc = struct.unpack_from("<2sBBII", self._buffer)
            if length > 30008:
                self.violations.append(f"length {length}")
                self.say(f"bad {seq} length")
                self._buffer = self._buffer[2:]
                continue
            if len(self._buffer) < 12 + length:
                return
            payload, self._buffer = self._buffer[12:12 + length], self._buffer[12 + length:]
            self._packet(kind, seq, payload, crc)

    def _cast(self, baud):
        self.asked.append(baud)
        if self.deaf:
            self.deaf -= 1
            return
        if baud in self.refuse or baud not in CAST_BAUDS:
            self.say("cast no")
            return
        # Like the real board: it reopens its port, which sends junk, then answers.
        os.write(self.master, b"\x00\r\n\r\n")
        self._reply = (time.monotonic() + 0.15, baud)

    def _accept(self, baud):
        self._reply = None
        self.say(f"cast ok {baud}" + (" films" if self.films is not None else ""))
        self.baud, self.casting, self._buffer = baud, True, b""
        self._last_good = time.monotonic()

    def _packet(self, kind, seq, payload, crc):
        now = time.monotonic()
        if len(self._queue) >= 2:
            self.violations.append("more than 2 packets waiting for ok")
        if self.flaky_above and self.baud > self.flaky_above:
            if self.flaky_how == "bad":
                self.say(f"bad {seq} timeout")
            return
        if kind == 3 and self.damage_light:
            self.damage_light -= 1
            self.say(f"bad {seq} crc")
            return
        if kind == 2 and self.cut:
            self.cut -= 1
            self.say(f"bad {seq} timeout")
            return
        if zlib.crc32(payload) != crc:
            self.violations.append("bad crc")
            self.say(f"bad {seq} crc")
            return
        self._last_good = now
        if kind == 1 and not payload:
            self.pings += 1
        elif kind == 9 and payload and self.films is not None:
            self.say("card ok 60000")
            for name, film in self.films.items():
                self.say("film %s %d %d %d" % (name, *film))
        elif kind == 8 and self.films is not None:
            name = payload.decode()
            if name not in self.films:
                self.say(f"bad {seq} film")
                return
            fps, count, _ = self.films[name]
            self.played.append((now, name))
            self._film = now + count / fps * self.film_time
        elif kind == 2:
            self._film = None
            reason = self._image(payload)
            if reason:
                self.say(f"bad {seq} {reason}")
                return
        elif kind == 3 and len(payload) == 1:
            self.lights.append(payload[0])
        elif kind == 4 and not payload:
            self.exits += 1
            self.menu(3)
            return
        else:
            self.violations.append(f"packet type {kind} with {len(payload)} bytes")
            self.say(f"bad {seq} type")
            return
        cost = self.decode if kind == 2 else 0.002
        self._done_at = max(self._done_at, now) + cost
        self._queue.append((self._done_at, seq, self._done_at - cost))

    def _image(self, payload):
        x, y, w, h = struct.unpack_from("<4H", payload)
        data = payload[8:]
        if not (w and h and x + w <= 320 and y + h <= 240):
            self.violations.append(f"rectangle {x},{y} {w}x{h}")
            return "rect"
        if len(data) > 30000:
            self.violations.append(f"jpeg of {len(data)} bytes")
        try:
            image = Image.open(io.BytesIO(data))
            sampling = image.layer[0][1:3]
            image.load()
        except Exception as e:
            self.violations.append(f"unreadable jpeg: {e}")
            return "jpeg"
        if image.info.get("progressive") or image.mode != "RGB":
            self.violations.append("jpeg is not a baseline colour jpeg")
        if sampling not in ((2, 2), (1, 1)):
            self.violations.append(f"jpeg sampling {sampling}")
        if image.size != (w, h):
            self.violations.append(f"jpeg is {image.size}, rectangle {w}x{h}")
        self.canvas.paste(image, (x, y))
        self.images += 1
        self.jpeg_sizes.append(len(data))

    def save(self, name):
        self.canvas.save(self.folder / f"{name}.png")


def main():
    board = FakeBoard(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f'set "port": "{board.path}" in settings.json and start the agent')
    try:
        board.plug(timeout=3600)
        while True:
            time.sleep(2)
            board.save("screen")
            print(f"casting={board.casting} images={board.images} "
                  f"violations={board.violations[-3:]} screen={board.folder / 'screen.png'}")
    except KeyboardInterrupt:
        pass
    finally:
        board.close()


if __name__ == "__main__":
    main()
