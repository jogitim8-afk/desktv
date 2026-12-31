"""The serial link to the board, exactly as PROTOCOL.md says.

The board is only written to after it has invited us, and never more than two
packets wait for their `ok`. Writing happens in a thread so the next picture can
be drawn while the last one is still on the wire.
"""
import json
import os
import queue
import re
import struct
import threading
import time
import zlib

from .config import BAUDS, FALLBACK, cache_dir, log

# Bytes written at a time. On Windows a whole packet: its driver goes on by itself, so a busy
# computer can't leave a gap in the middle of a picture, and a write there can be cut off halfway.
CHUNK = 65536 if os.name == "nt" else 512
MENU_BAUD = 115200
USB_IDS = {(0x1A86, 0x7523), (0x1A86, 0x55D4), (0x10C4, 0xEA60), (0x303A, 0x1001)}
PING, IMAGE, LIGHT, EXIT, CREATE, DATA, FINISH, PLAY, LIST = range(1, 10)
WINDOW = 2
MAX_JPEG = 30000
OK_TIMEOUT = 2.5     # seconds after a packet left
REPLY_TIMEOUT = 3.0  # for "cast ok"; junk lines may come before it
RECOVER_TIME = 8.0   # the board returns to its menu after 5 s without a good packet
BAD_LIMIT, BAD_SPAN = 3, 10.0
AWAY = 5.0           # after a longer break of ours the board has given up
KNOWN_AFTER = 6.0    # a board that starts says so within this time
RESET_REASON = re.compile(r"reset (\d+)")  # in "menu ready": why the board restarted
RESET_BUTTON, GAVE_UP = 1, 3
PROVEN = 20          # this many "ok" in one cast: the speed itself works
HICCUPS, HICCUP_SPAN = 3, 600.0  # so many silences within this time and it doesn't after all
RETRY_AFTER = 86400  # a lowered speed gets another chance after a day


def packet(kind, seq, payload=b""):
    return struct.pack("<2sBBII", b"DC", kind, seq, len(payload), zlib.crc32(payload)) + payload


def find_ports():
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    return [p.device for p in list_ports.comports() if (p.vid, p.pid) in USB_IDS]


def real_time():
    """Seconds that go on while the computer sleeps, which monotonic() doesn't do on Linux."""
    clock = getattr(time, "CLOCK_BOOTTIME", None)
    return time.monotonic() if clock is None else time.clock_gettime(clock)


class Link:
    """States: closed, listen (silent, 115200), asked, casting, recover."""

    def __init__(self, port="", baud=2000000):
        self.fixed_port = port
        self.wanted_baud = baud
        self.baud = self._remembered(baud)
        self._oks = 0         # in this cast
        self._hiccups = []    # when a cast that worked went silent
        self._blame = False   # the speed is why the last cast failed
        self.serial = None
        self.state = "closed"
        self.fresh = True   # the board's screen is unknown: send a whole picture
        self.films = {}     # on the board's memory card: name -> (pictures/s, pictures, stamp)
        self.card = ""      # "ok", "none", "?" = asked, or empty if this board knows no films
        self._listing = {}
        self._list_seq, self._card_there = None, False
        self._seq = 0
        self._next_scan, self._polled = 0.0, real_time()
        self._open_error = None
        self._strangers = set()  # ports with some other device on them
        self._turn = 0
        self._recover_until = 0.0

    # -- remembering the speed -------------------------------------------------

    def _remembered(self, wanted):
        try:
            saved = json.loads((cache_dir() / "desktv-state.json").read_text())
            age = time.time() - saved.get("since", 0)  # older versions didn't write it
            if saved["setting"] == wanted and saved["baud"] in BAUDS and 0 <= age < RETRY_AFTER:
                return min(saved["baud"], wanted)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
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
                json.dumps({"setting": self.wanted_baud, "baud": self.baud, "since": int(time.time())}))
        except OSError:
            log.warning("could not save the speed")
        return True

    # -- the port --------------------------------------------------------------

    @property
    def casting(self):
        return self.state == "casting"

    def _choose(self):
        """The port to try. Each one that turned out to be something else is left alone."""
        if self.fixed_port:
            return self.fixed_port
        ports = find_ports()
        self._strangers &= set(ports)  # plugged in again it gets another chance
        ports = [p for p in ports if p not in self._strangers]
        return ports[self._turn % len(ports)] if ports else None

    def _is_stranger(self):
        """No word since the port was opened, and there are others to try."""
        if self._known or self.fixed_port or time.monotonic() - self._opened < KNOWN_AFTER:
            return False
        self._opened = time.monotonic()  # look again later, not at every turn
        if set(find_ports()) <= self._strangers | {self.port}:
            return False
        self._strangers.add(self.port)
        return True

    def _open(self):
        port = self._choose()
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
            self._turn += 1  # the next one, if there are several
            return
        self._open_error = None
        try:  # restart the board: its "menu ready" may have gone by before the port was open
            s.reset_input_buffer()
            s.rts = True
            time.sleep(0.1)
            s.rts = False
        except Exception:  # a test port has no such wire; termios has an error of its own
            pass
        log.info("port %s open", port)
        self.serial, self.port, self.state = s, port, "listen"
        self._auto = True  # only the first "menu ready" after opening starts by itself
        self._known, self._opened = False, time.monotonic()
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
        self._got_through = 0.0  # when the newest packet left that got its ok

    def close(self):
        if self.serial is None:
            return
        self._reset_window()
        self._queue.put(None)
        try:
            self.serial.close()
        except Exception:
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
            if os.name == "nt":
                self.serial.reset_output_buffer()  # cuts off the write that is going on
            with self._writing:  # the writer is between pieces and will not send another
                self.serial.reset_output_buffer()
        except Exception:
            pass
        self._set_baud(MENU_BAUD)
        self.state = state
        self._deadline = time.monotonic() + RECOVER_TIME
        self._recover_until = self._deadline if state == "recover" else 0.0

    # -- sending ----------------------------------------------------------------

    def _transmit(self, kind, payload=b""):
        self._seq = (self._seq + 1) % 256
        entry = {"sent": None}
        self._waiting[self._seq] = entry
        self._last_tx = time.monotonic()
        self._queue.put((packet(kind, self._seq, payload), entry, self._generation))
        return self._seq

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

    def look(self):
        """Asks what is on the board's card. `card` is "?" until the whole answer is there."""
        self.card, self._listing, self._list_seq = "?", {}, self._transmit(LIST, b"?")

    def play(self, name):
        """The board shows this film from its card. ("done", late pictures) follows at its end."""
        if self.casting:
            self._pending.append((PLAY, name.encode()))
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
        ("cast",), ("tap", x, y), ("hold", x, y), ("boot",), ("bye",), ("done", late pictures)."""
        now = time.monotonic()
        before, self._polled = self._polled, real_time()
        away = self._polled - before
        if self.casting and away > AWAY:
            # The computer slept. The board is back in its menu and has stopped saying so:
            # begin again as if it had just been plugged in.
            log.info("back after %d s", away)
            self.close()
            self._next_scan = now
        if self.serial is None:
            if now >= self._next_scan:
                self._next_scan = now + 1.0
                try:
                    self._open()
                except Exception as e:
                    log.info("cannot open the port (%s)", type(e).__name__)
                    self.close()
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
            if self.state == "listen" and self._is_stranger():
                log.info("no Desk TV board on %s, trying the next port", self.port)
                self.close()
        except Exception as e:
            log.info("board lost (%s)", type(e).__name__)
            self.close()
        return events

    def _ask(self):
        self.state = "asked"
        self._deadline = time.monotonic() + REPLY_TIMEOUT
        # The first newline ends whatever is left of a picture, or the board would read both as one line.
        self._queue.put((f"\n@cast {self.baud}\n".encode(), None, self._generation))

    def _line(self, line, events):
        # Garbage from a speed change can precede a real line, so search inside it.
        menu = "menu ready" in line
        if menu:
            log.info("board: %s", line[-90:])  # says why it restarted
        wanted = line.endswith("cast wanted")
        self._known = self._known or menu or wanted
        if self.state == "listen":
            if menu:
                auto, self._auto = self._auto, False
                if auto and line.endswith("cast 1"):
                    self._ask()
            elif wanted:
                self._auto = False
                self.baud = max(self.baud, self._remembered(self.wanted_baud))
                self._ask()
        elif self.state == "recover":
            if menu:
                why = RESET_REASON.search(line)
                why = int(why[1]) if why else GAVE_UP
                if why == RESET_BUTTON:  # the user left: stay quiet until "cast wanted"
                    self.state = "listen"
                    return
                if why == GAVE_UP and self._blame:  # it was still casting, but heard nothing good
                    self._slower()
                self._ask()          # after a crash or low power: just go on
            elif wanted:
                self._ask()
        elif self.state == "asked":
            # The board reopens its port first, which sends junk: skip anything unknown.
            if "cast ok" in line:
                self._set_baud(self.baud)
                time.sleep(0.05)
                self.state, self.fresh = "casting", True
                self._last_tx, self._last_ok, self._oks = 0.0, time.monotonic(), 0
                self._transmit(PING)
                self.films, self.card = {}, ""
                if "films" in line:
                    self.look()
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
            entry = self._waiting.pop(int(args[0]), None)
            if int(args[0]) == self._list_seq and self.card == "?":
                self.films, self._list_seq = self._listing, None
                self.card = "ok" if self._card_there else "none"
            if entry is not None:
                self._last_ok = time.monotonic()
                self._oks += 1
                self._bads = [b for b in self._bads if b[1] != "timeout"]  # a pause, and it is over
                self._got_through = max(self._got_through, entry["sent"] or self._last_ok)
                self._flush()
        elif word == "card" and args:
            self._card_there = args[0] == "ok"
        elif word == "film" and len(args) == 4 and all(a.isdigit() for a in args[1:]):
            self._listing[args[0]] = tuple(int(a) for a in args[1:])
        elif word == "done":
            events.append(("done", int(args[0]) if args and args[0].isdigit() else 0))
        elif word == "bad" and args[1:] and args[1] in ("film", "card", "memory"):
            log.info("board: %s", line[:60])  # it understood, but can't
            self._waiting.pop(int(args[0]) if args[0].isdigit() else -1, None)
            self.films, self.card = {}, "none"  # better pictures from here than nothing
            self._flush()
        elif word == "bad":
            if self.card == "?":  # do without
                self.card = ""
            log.info("board: %s", line[:60])
            self.fresh = True
            seq = int(args[0]) if args and args[0].isdigit() else -1
            if self._waiting.pop(seq, None) is None and self._waiting:
                self._waiting.pop(next(iter(self._waiting)))
            self._damaged(args[1] if len(args) > 1 else "")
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

    def _damaged(self, why=""):
        """A packet was lost. A few are no problem: a whole picture follows."""
        now = time.monotonic()
        self._bads = [b for b in self._bads if now - b[0] < BAD_SPAN] + [(now, why)]
        if len(self._bads) >= BAD_LIMIT:
            self._trouble("too many damaged packets", any(b[1] != "timeout" for b in self._bads))
        else:
            self._flush()

    def _trouble(self, why, garbled=False):
        """End this cast. Silence after many good packets says nothing about the speed (this
        computer or its USB stood still): only garbled packets, a speed that never worked or
        silence again and again do."""
        now = time.monotonic()
        self._hiccups = [t for t in self._hiccups if now - t < HICCUP_SPAN] + [now]
        self._blame = garbled or self._oks < PROVEN or len(self._hiccups) >= HICCUPS
        if self._blame:
            self._hiccups = []
        log.info("link trouble: %s after %d good packets (%d waiting, last ok %.1f s ago)",
                 why, self._oks, len(self._waiting), now - self._last_ok)
        self._to_listen("recover")

    def _timers(self, events):
        now = time.monotonic()
        if self.state in ("asked", "recover") and now > self._deadline:
            # After a crash the board repeats its line, so a lost request can be made again.
            self.state = "recover" if now < self._recover_until else "listen"
            self._deadline = self._recover_until
        elif self.state == "casting":
            late = [q for q, e in self._waiting.items() if e["sent"] and now - e["sent"] > OK_TIMEOUT]
            lost = [q for q in late if self._waiting[q]["sent"] < self._got_through]
            if late and now - self._last_ok > OK_TIMEOUT:
                self._trouble("no ok")
            elif lost:  # a later one got through: only this packet or its ok was lost
                log.info("no ok for one packet")
                self.fresh = True
                for q in lost:
                    del self._waiting[q]
                self._damaged()
            elif not self._pending and len(self._waiting) < WINDOW and now - self._last_tx > 0.8:
                self._transmit(PING)
