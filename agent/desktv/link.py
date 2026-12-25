"""The serial link to the board, exactly as PROTOCOL.md says.

The board is only written to after it has invited us, and never more than two
packets wait for their `ok`. Writing happens in a thread so the next picture can
be drawn while the last one is still on the wire.
"""
import json
import os
import queue
import struct
import threading
import time
import zlib

from .config import BAUDS, FALLBACK, cache_dir, log

CHUNK = 512           # bytes written at a time
MENU_BAUD = 115200
USB_IDS = {(0x1A86, 0x7523), (0x1A86, 0x55D4), (0x10C4, 0xEA60), (0x303A, 0x1001)}
PING, IMAGE, LIGHT, EXIT = 1, 2, 3, 4
WINDOW = 2
MAX_JPEG = 30000
OK_TIMEOUT = 2.5     # seconds after a packet left
REPLY_TIMEOUT = 3.0  # for "cast ok"; junk lines may come before it
RECOVER_TIME = 8.0   # the board returns to its menu after 5 s without a good packet
BAD_LIMIT, BAD_SPAN = 3, 10.0


def packet(kind, seq, payload=b""):
    return struct.pack("<2sBBII", b"DC", kind, seq, len(payload), zlib.crc32(payload)) + payload


def find_port():
    try:
        from serial.tools import list_ports
    except ImportError:
        return None
    return next((p.device for p in list_ports.comports() if (p.vid, p.pid) in USB_IDS), None)


class Link:
    """States: closed, listen (silent, 115200), asked, casting, recover."""

    def __init__(self, port="", baud=2000000):
        self.fixed_port = port
        self.wanted_baud = baud
        self.baud = self._remembered(baud)
        self.serial = None
        self.state = "closed"
        self.decode_us = 0
        self.fresh = True   # the board's screen is unknown: send a whole picture
        self._seq = 0
        self._next_scan = 0.0
        self._open_error = None

    # -- remembering the speed -------------------------------------------------

    def _remembered(self, wanted):
        try:
            saved = json.loads((cache_dir() / "desktv-state.json").read_text())
            if saved["setting"] == wanted and saved["baud"] in BAUDS:
                return min(saved["baud"], wanted)
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return wanted

    def _slower(self):
        lower = [b for b in FALLBACK if b < self.baud]
        if not lower:
            return False
        self.baud = lower[-1]
        log.info("falling back to %d baud", self.baud)
        try:
            cache_dir().mkdir(parents=True, exist_ok=True)
            (cache_dir() / "desktv-state.json").write_text(
                json.dumps({"setting": self.wanted_baud, "baud": self.baud}))
        except OSError:
            log.warning("could not save the speed")
        return True

    # -- the port --------------------------------------------------------------

    @property
    def casting(self):
        return self.state == "casting"

    def _open(self):
        port = self.fixed_port or find_port()
        if not port or (os.name == "posix" and not os.path.exists(port)):
            return
        try:
            import serial
            s = serial.Serial()
            s.port, s.baudrate, s.timeout, s.write_timeout = port, MENU_BAUD, 0, 3
            s.dtr = s.rts = False
            if os.name == "posix":
                s.exclusive = True
            s.open()
        except Exception as e:  # pyserial raises several kinds
            if type(e).__name__ != self._open_error:  # once, not every second
                self._open_error = type(e).__name__
                log.info("cannot open %s: %s", port, self._open_error)
            return
        self._open_error = None
        try:  # restart the board: its "menu ready" may have gone by before the port was open
            s.reset_input_buffer()
            s.rts = True
            time.sleep(0.1)
            s.rts = False
        except OSError:  # a test port has no such wire
            pass
        log.info("port %s open", port)
        self.serial, self.port, self.state = s, port, "listen"
        self._auto = True  # only the first "menu ready" after opening starts by itself
        self._buffer = b""
        self._reset_window()
        self._queue = queue.Queue()
        self._writing = threading.Lock()
        self._failed = threading.Event()
        threading.Thread(target=self._writer, args=(s, self._queue, self._failed, self._writing),
                         daemon=True).start()

    def _writer(self, port, jobs, failed, writing):
        while True:
            job = jobs.get()
            if job is None:
                return
            data, entry, generation = job
            if generation != self._generation:
                continue  # the cast it belonged to is over
            try:
                # Small pieces, so that a picture stops halfway when the cast ends: the menu
                # and other programs would take what is left of it for commands.
                for at in range(0, len(data), CHUNK):
                    with writing:
                        if generation != self._generation:
                            break
                        port.write(data[at:at + CHUNK])
            except Exception:
                if generation == self._generation:
                    failed.set()
                continue
            if entry:
                entry["sent"] = time.monotonic()

    def _reset_window(self):
        self._generation = getattr(self, "_generation", 0) + 1
        self._waiting = {}  # seq -> {"sent": time or None}
        self._pending = []  # (kind, payload) not yet inside the window
        self._bads = []

    def close(self):
        if self.serial is None:
            return
        self._reset_window()
        self._queue.put(None)
        try:
            self.serial.close()
        except OSError:
            pass
        self.serial, self.state = None, "closed"
        log.info("port closed")

    def _set_baud(self, baud):
        self.serial.baudrate = baud
        self._buffer = b""

    def _to_listen(self, state="listen"):
        """Stop talking at once and listen at menu speed."""
        self._reset_window()
        try:
            with self._writing:  # the writer is between pieces and will not send another
                self.serial.reset_output_buffer()
        except Exception:
            pass
        self._set_baud(MENU_BAUD)
        self.state = state
        self._deadline = time.monotonic() + RECOVER_TIME

    # -- sending ----------------------------------------------------------------

    def _transmit(self, kind, payload=b""):
        self._seq = (self._seq + 1) % 256
        entry = {"sent": None}
        self._waiting[self._seq] = entry
        self._last_tx = time.monotonic()
        self._queue.put((packet(kind, self._seq, payload), entry, self._generation))

    def _flush(self):
        while self._pending and len(self._waiting) < WINDOW:
            self._transmit(*self._pending.pop(0))

    def ready(self):
        """True when a new picture would go out without queueing behind others."""
        return self.casting and not self._pending and len(self._waiting) < WINDOW

    def send_image(self, x, y, w, h, jpeg):
        if self.casting:
            self._pending.append((IMAGE, struct.pack("<4H", x, y, w, h) + jpeg))
            self._flush()

    def send_light(self, value):
        if self.casting:
            self._pending.append((LIGHT, bytes([value])))
            self._flush()

    def leave(self):
        """Send the board back to its menu (used when the agent stops)."""
        if not self.casting:
            return
        self._pending = [(EXIT, b"")]
        end = time.monotonic() + 1.0
        while self._pending and time.monotonic() < end:
            self.poll()
            time.sleep(0.01)
        time.sleep(0.2)

    # -- receiving --------------------------------------------------------------

    def poll(self):
        """Handle what arrived and what is due. Returns events for the app:
        ("cast",), ("tap", x, y), ("hold", x, y), ("boot",), ("bye",)."""
        now = time.monotonic()
        if self.serial is None:
            if now >= self._next_scan:
                self._next_scan = now + 1.0
                self._open()
            return []
        events = []
        try:
            if self._failed.is_set() or (os.name == "posix" and not os.path.exists(self.port)):
                raise OSError("gone")
            waiting = self.serial.in_waiting
            if waiting:
                self._buffer += self.serial.read(waiting)
            while b"\n" in self._buffer:
                line, self._buffer = self._buffer.split(b"\n", 1)
                self._line(line.decode("ascii", "replace").strip(), events)
            self._buffer = self._buffer[-500:]
            self._timers(events)
        except Exception as e:
            log.info("board lost (%s)", type(e).__name__)
            self.close()
        return events

    def _ask(self):
        self.state = "asked"
        self._deadline = time.monotonic() + REPLY_TIMEOUT
        self._queue.put((f"@cast {self.baud}\n".encode(), None, self._generation))

    def _line(self, line, events):
        # Garbage from a speed change can precede a real line, so search inside it.
        menu = "menu ready" in line
        wanted = line.endswith("cast wanted")
        if self.state == "listen":
            if menu:
                auto, self._auto = self._auto, False
                if auto and line.endswith("cast 1"):
                    self._ask()
            elif wanted:
                self._auto = False
                self._ask()
        elif self.state == "recover":
            if menu:  # it was still casting and gave up on us: the speed is the problem
                self._slower()
                self._ask()
            elif wanted:
                self._ask()
        elif self.state == "asked":
            # The board reopens its port first, which sends junk: skip anything unknown.
            if "cast ok" in line:
                self._set_baud(self.baud)
                time.sleep(0.05)
                self.state, self.fresh, self.decode_us = "casting", True, 0
                self._last_tx = 0.0
                self._transmit(PING)
                log.info("casting at %d baud", self.baud)
                events.append(("cast",))
            elif line.endswith("cast no"):
                if self._slower():
                    self._ask()
                else:
                    self.state = "listen"
        elif self.state == "casting":
            self._cast_line(line, events)

    def _cast_line(self, line, events):
        word, *args = line.split() or [""]
        if word == "ok" and len(args) == 2 and all(a.isdigit() for a in args):
            if self._waiting.pop(int(args[0]), None) is not None:
                self.decode_us = int(args[1])
                self._flush()
        elif word == "bad":
            log.info("board: %s", line[:60])
            self.fresh = True
            seq = int(args[0]) if args and args[0].isdigit() else -1
            if self._waiting.pop(seq, None) is None and self._waiting:
                self._waiting.pop(next(iter(self._waiting)))
            now = time.monotonic()
            self._bads = [t for t in self._bads if now - t < BAD_SPAN] + [now]
            if len(self._bads) >= BAD_LIMIT:
                self._trouble("too many damaged packets")
            else:
                self._flush()
        elif word in ("tap", "hold") and len(args) == 2 and all(a.isdigit() for a in args):
            events.append((word, int(args[0]), int(args[1])))
        elif line == "boot":
            events.append(("boot",))
        elif line == "bye":
            log.info("the board said bye")
            self._to_listen()
            events.append(("bye",))
        elif "menu ready" in line:
            self._to_listen()
        elif line.endswith("cast wanted"):
            self._to_listen()
            self._ask()

    def _trouble(self, why):
        log.info("link trouble: %s", why)
        self._to_listen("recover")

    def _timers(self, events):
        now = time.monotonic()
        if self.state in ("asked", "recover") and now > self._deadline:
            self.state = "listen"
        elif self.state == "casting":
            if any(e["sent"] and now - e["sent"] > OK_TIMEOUT for e in self._waiting.values()):
                self._trouble("no ok")
            elif not self._pending and not self._waiting and now - self._last_tx > 0.8:
                self._transmit(PING)
