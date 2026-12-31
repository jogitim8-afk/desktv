#!/usr/bin/env python3
"""Records Clawd's films and puts them on the memory card in the board, over USB.

    card.py            records what is missing or old, then sends what the card doesn't have yet
    card.py record     only records (to build/films/)
    card.py list       says what is on the card
The board then plays them without this computer. Other files on the card are left alone.
The Desk TV agent holds the USB port: stop it first.
"""
import concurrent.futures
import os
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))

from desktv import clips, link as link_module  # noqa: E402
from desktv.config import load_settings, setup_logging  # noqa: E402
from desktv.films import ALL  # noqa: E402

OUT = ROOT / "build/films"
NAMES = [name for name in ALL if name != "clock"]  # that one shows the time of this computer
PIECE = 28672


def calm():
    """Recording must not slow down what the user is doing."""
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    else:
        os.nice(10)


def current(name):
    try:
        return clips.header(OUT / f"{name}.film")[2] == clips.stamp(name)
    except (OSError, ValueError, struct.error):
        return False


def record_one(name):
    return name, clips.record(name, OUT / f"{name}.film")


def record():
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [name for name in NAMES if not current(name)]
    if not missing:
        return
    workers = max(1, min(4, (os.cpu_count() or 2) // 3))
    with concurrent.futures.ProcessPoolExecutor(workers, initializer=calm) as pool:
        for name, (count, size, slowest) in pool.map(record_one, missing):
            print(f"recorded {name:14} {count} pictures, {size / 1e6:.1f} MB, slowest {slowest:.0f} ms", flush=True)


class Board:
    def __init__(self):
        settings = load_settings()
        self.link = link_module.Link(settings["port"], settings["baud"])
        self.events = []
        self.wait(lambda: self.link.casting, 20, "the board (is the agent still running?)")
        self.wait(self.quiet, 8, "the card")
        time.sleep(0.05)
        self.link.poll()

    def quiet(self):
        return not self.link._waiting and not self.link._pending

    def wait(self, condition, seconds, what):
        end = time.monotonic() + seconds
        while not condition():
            self.events += self.link.poll()
            if time.monotonic() > end:
                raise SystemExit(f"timed out waiting for {what}")
            time.sleep(0.001)

    def send(self, kind, payload):
        """False if the board refused or a packet got lost."""
        self.wait(self.link.ready, 6, "the board to take more")
        self.link._transmit(kind, payload)
        return not self.link.fresh and self.link.card == "ok" and self.link.casting

    def put(self, name):
        data = (OUT / f"{name}.film").read_bytes()
        for _ in range(3):
            self.link.fresh, self.link.card = False, "ok"
            good = self.send(link_module.CREATE, struct.pack("<I", len(data)) + name.encode())
            for at in range(0, len(data), PIECE):
                good = good and self.send(link_module.DATA, data[at:at + PIECE])
                if not good:
                    break
            good = good and self.send(link_module.FINISH, b".")
            self.wait(self.quiet, 10, "the last piece")
            if good and self.link.card == "ok" and not self.link.fresh:
                return True
            print(f"  {name}: a piece got lost, once more", flush=True)
            self.wait(lambda: self.link.casting, 15, "the board")
        return False

    def look(self):
        self.link.look()
        self.wait(self.quiet, 8, "the card")
        return self.link.films


def main(args):
    setup_logging()
    if args[:1] != ["list"]:
        record()
    if args[:1] == ["record"]:
        return 0
    board = Board()
    try:
        if board.link.card != "ok":
            print("no memory card found" if board.link.card else "this board's menu knows no films yet: update it first")
            return 1
        if args[:1] != ["list"]:
            for name in NAMES:
                count, mark = clips.header(OUT / f"{name}.film")[1:3]
                if board.link.films.get(name, (0, 0, 0))[1:] == (count, mark):
                    continue
                start, size = time.monotonic(), (OUT / f"{name}.film").stat().st_size
                if not board.put(name):
                    print(f"{name}: could not be written")
                    return 1
                took = time.monotonic() - start
                print(f"sent {name:14} {size / 1e6:.1f} MB in {took:.0f} s ({size / took / 1000:.0f} KB/s)", flush=True)
            board.look()
        for name, (fps, count, mark) in sorted(board.link.films.items()):
            state = "" if name in NAMES and mark == clips.stamp(name) else "  (old)"
            print(f"on the card: {name:14} {count / fps:5.1f} s at {fps} pictures/s{state}")
        return 0
    finally:
        board.link.leave()
        board.link.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
