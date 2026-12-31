#!/usr/bin/env python3
"""End to end tests over the fake board. No real board, service or D-Bus is touched.

Usage: ../agent/.venv/bin/python test.py [name ...]
"""
import http.client
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "agent"), str(ROOT / "tools")]
TMP = Path(tempfile.mkdtemp(prefix="desktv-test-"))
os.environ["DESKTV_CACHE"] = str(TMP / "cache")
tempfile.tempdir = str(TMP)  # the fake boards live in here too

from PIL import Image, ImageChops, ImageStat  # noqa: E402

from desktv import config, idle as idle_module, link as link_module, text  # noqa: E402
from desktv.app import MOST, App  # noqa: E402
from desktv.cinema import Cinema  # noqa: E402
from desktv.config import load_settings, setup_logging  # noqa: E402
from desktv.director import Director  # noqa: E402
from desktv import films  # noqa: E402
from desktv.encoder import Encoder  # noqa: E402
from desktv.idle import Gif, IdleScreen  # noqa: E402
from desktv.server import Browser  # noqa: E402
from desktv.video import VideoScreen  # noqa: E402
from fake_board import FakeBoard  # noqa: E402

SCREENS = ROOT / "build"  # what the fake board showed, to look at


class FakeMusic:
    def __init__(self):
        self.players, self.commands = [], []

    def command(self, name, cmd):
        self.commands.append((name, cmd))


def player(title="A Song", playing=True, browser=False, name="org.mpris.MediaPlayer2.x"):
    return {"name": name, "playing": playing, "title": title, "artist": "Someone", "pos": 10,
            "dur": 200, "art": None, "at": time.monotonic(), "browser": browser}


def settings(**more):
    s = load_settings(TMP / "none.json")
    s.update({"http_port": 0, "gif_dir": str(TMP / "gifs")}, **more)
    return s


def wait(condition, seconds=5, what="condition"):
    end = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > end:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(0.02)


class Rig:
    """A fake board plus the real agent in a thread."""

    def __init__(self, **options):
        (TMP / "cache" / "desktv-state.json").unlink(missing_ok=True)
        config._faults.clear()
        self.board = FakeBoard()
        self.music = FakeMusic()
        self.settings = settings(port=self.board.path, **options)
        self.app = App(self.settings, music=self.music, claude=lambda: "idle", hour=lambda: 12)
        self.thread = threading.Thread(target=self.app.run, daemon=True)
        self.thread.start()
        self.http = self.app.server.server_address[1]

    def silent_for(self, seconds, what):
        time.sleep(0.6)  # up to 4096 bytes were on the line already: 0.36 s at menu speed
        before = self.board.bytes
        time.sleep(seconds)
        assert self.board.bytes == before, f"{what}: {self.board.bytes - before} bytes written"

    def casting(self, seconds=5):
        wait(lambda: self.board.casting and self.app.link.casting, seconds, "a cast")

    def post(self, path, body, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.http, timeout=5)
        c.request("POST", path, body, {"X-DeskTV": "1"} if headers is None else headers)
        reply = c.getresponse()
        data = reply.read()
        c.close()
        return reply.status, json.loads(data or b"{}"), reply.headers

    def state(self, **more):
        data = {"playing": True, "title": "Clip", "site": "example.org", "pos": 5, "dur": 100,
                "protected": False, **more}
        return self.post("/state", json.dumps(data))

    def close(self, clean=True):
        self.app.stop.set()
        self.thread.join(5)
        self.board.close()
        if clean:
            assert not self.board.violations, self.board.violations[:5]
            assert not config._faults, config._faults


def frame_jpeg(n):
    image = Image.effect_mandelbrot((426, 240), (-2 + n * 0.05, -1.2, 1, 1.2), 40).convert("RGB")
    out = io.BytesIO()
    image.save(out, "JPEG", quality=75)
    return out.getvalue()


def frame_jpeg_of(size):
    out = io.BytesIO()
    Image.new("RGB", size).save(out, "JPEG")
    return out.getvalue()


# -- tests --------------------------------------------------------------------

def test_silence_then_cast_wanted():
    rig = Rig()
    try:
        rig.board.plug(greet=False)
        rig.board.say("boot: starting a game, score 12")
        rig.board.say("opening sling")
        time.sleep(3)
        assert rig.board.bytes == 0, f"{rig.board.bytes} bytes before any invitation"
        rig.board.say("cast wanted")
        rig.casting()
        return "0 bytes in 3 s before the invitation; 'cast wanted' started a cast"
    finally:
        rig.close()


def test_pipeline():
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        assert board.asked == [2000000]
        wait(lambda: board.images >= 10, 5, "idle pictures")
        board.canvas.save(SCREENS / "board-1-idle.png")
        assert board.lights[0] == rig.settings["light"]
        first = rig.app.director.idle.scene
        board.say("tap 100 100")
        wait(lambda: rig.app.director.idle.scene != first, 2, "next scene on tap")

        rig.music.players = [player()]
        wait(lambda: rig.app.director.screen.name == "music", 4, "the music screen")
        time.sleep(1.5)
        board.canvas.save(SCREENS / "board-2-music.png")
        board.say("tap 266 215")
        wait(lambda: rig.music.commands, 2, "the next command")
        assert rig.music.commands[-1][1] == "next"

        stop = threading.Event()
        cmds = []
        clips = [frame_jpeg(n) for n in range(20)]

        def browser():
            n = 0
            while not stop.is_set():
                reply = rig.state()[1]
                cmds.extend(reply["cmds"])  # both kinds of request can carry commands
                if reply["want"]:
                    cmds.extend(rig.post("/frame", clips[n % 20])[1]["cmds"])
                n += 1
                time.sleep(1 / 24)

        thread = threading.Thread(target=browser)
        thread.start()
        try:
            wait(lambda: rig.app.director.screen.name == "video", 4, "the video screen")
            time.sleep(1.0)
            pictures, encode = [], rig.app.encoder.encode

            def counting(*args):
                parts = encode(*args)
                pictures.extend([time.monotonic()] if parts else [])
                return parts

            rig.app.encoder.encode = counting
            sizes, started = len(board.jpeg_sizes), time.monotonic()
            time.sleep(4.0)
            rate = len(pictures) / (time.monotonic() - started)
            gaps = sorted(b - a for a, b in zip(pictures, pictures[1:]))
            sizes = board.jpeg_sizes[sizes:]
            board.canvas.save(SCREENS / "board-3-video.png")
            for x in (40, 160, 280):
                board.say(f"tap {x} 100")
            wait(lambda: len(cmds) >= 3, 3, "video commands")
            assert cmds[:3] == ["back", "playpause", "forward"], cmds
            screen = rig.app.director.video
            board.say("boot")  # does nothing on video, and must not upset it
            shown = len(pictures)
            wait(lambda: len(pictures) > shown + 6, 2, "video after BOOT")
            assert rig.app.director.screen is screen
        finally:
            stop.set()
            thread.join()
        rig.state(protected=True)
        time.sleep(1)
        board.canvas.save(SCREENS / "board-4-protected.png")
        assert not rig.state(protected=True)[1]["want"], "asked for protected frames"
        assert 10.5 < rate < 13, f"video ran at {rate:.1f} pictures/s"
        return (f"idle, music, video, protected ok; video {rate:.1f} pictures/s, JPEG avg "
                f"{sum(sizes) // len(sizes)} B, largest {max(sizes)} B, gap between pictures "
                f"median {gaps[len(gaps) // 2] * 1000:.0f} / 95% {gaps[len(gaps) * 95 // 100] * 1000:.0f} ms; "
                f"screens in build/board-*.png")
    finally:
        rig.close()


def test_bye_and_menu():
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        time.sleep(0.5)
        board.bye()
        rig.silent_for(3, "after bye")
        board.say("cast wanted")
        rig.casting()
        time.sleep(0.5)
        board.menu()  # RESET pressed: no bye, the board just goes back
        time.sleep(12)
        rig.silent_for(1.5, "after a reset into the menu")
        assert rig.app.link.baud == 2000000, "a reset must not lower the speed"
        board.say("menu ready, chosen desktv, touch calibrated, cast 1")
        rig.silent_for(1.5, "after a later menu ready")
        return "silent after bye and after later 'menu ready'; 'cast wanted' resumes"
    finally:
        rig.close()


def test_lost_ok():
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        time.sleep(0.5)
        board.lose_oks = 1
        time.sleep(7)
        assert board.casting and board.asked == [2000000], board.asked
        return "one lost 'ok' line does not end the cast"
    finally:
        rig.close()


def test_why_restarted():
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        time.sleep(0.5)
        board.menu(4)  # a crash; the line comes at a speed the agent can't read yet
        wait(lambda: rig.app.link.state == "recover", 5, "noticing the crash")
        board.menu(4)  # the board repeats it
        rig.casting()
        assert rig.app.link.baud == 2000000, "a crash must not lower the speed"
        time.sleep(0.5)
        board.menu(1)  # RESET, and once more while the agent wonders what happened
        wait(lambda: rig.app.link.state == "recover", 5, "noticing the reset")
        board.menu(1)
        rig.silent_for(3, "after RESET")
        assert rig.app.link.baud == 2000000, "RESET must not lower the speed"
        return "goes on after a crash, stays away after RESET, speed kept"
    finally:
        rig.close()


def test_lost_request():
    """After a crash the first @cast gets lost too; the board goes on repeating its line."""
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        time.sleep(0.5)
        board.menu(4)
        crashed, sent = time.monotonic(), board.bytes
        board.deaf = 1
        while not rig.app.link.casting or not board.casting:
            assert time.monotonic() - crashed < 10.5, "it asked only once"
            if rig.app.link.state == "casting":  # not noticed yet: only what was on its way
                most = board.bytes - sent
            elif not board.casting and not board._reply:
                board.say("menu ready, chosen desktv, touch calibrated, reset 4, cast 1")
            time.sleep(0.25)
        assert board.asked == [2000000] * 3, board.asked
        return f"asked again after a lost request; {most} bytes to the menu before noticing"
    finally:
        rig.close()


def test_crash_is_not_a_lost_ok():
    """Once the board has crashed no new picture may be sent to it."""
    rig = Rig()
    board, link = rig.board, rig.app.link
    pictures, real = [], link._transmit

    def transmit(kind, payload=b""):
        pictures.append((time.monotonic(), kind))
        real(kind, payload)

    link._transmit = transmit
    try:
        board.plug()
        for _ in range(3):
            rig.casting(8)
            time.sleep(0.6)
            board.menu(4)
            crashed = time.monotonic()
            wait(lambda: link.state == "recover", 5, "noticing the crash")
            # What the window still allows may go at the next slot of a slow film, but no more later.
            late = [k for at, k in pictures if at > crashed + 1.5 and k == link_module.IMAGE]
            assert not late, f"{len(late)} pictures sent to the menu"
            board.menu(4)
        return "3 crashes: no picture went to the menu"
    finally:
        rig.close()


def test_woken():
    """The computer sleeps, the board keeps its power and goes back to its menu."""
    rig = Rig()
    board, director = rig.board, rig.app.director
    try:
        board.plug()
        rig.casting()
        time.sleep(0.5)
        real = director.update

        def sleep():
            director.update = real
            time.sleep(6.5)

        director.update = sleep
        wait(lambda: not board.casting, 7, "the board giving up")
        wait(lambda: rig.app.link.state == "listen", 5, "opening the port again")
        board.menu(1)  # opening the port restarts the real board
        rig.casting()
        assert rig.app.link.baud == 2000000, "sleeping must not lower the speed"
        return "casts again by itself after 6.5 s of sleep"
    finally:
        rig.close()


def test_two_ports():
    """Another device with the same USB chip comes first in the list."""
    stranger, board = FakeBoard(), FakeBoard()
    real = link_module.find_ports
    link_module.find_ports = lambda: [stranger.path, board.path]
    app = App(settings(port=""), music=FakeMusic(), claude=lambda: "idle", hour=lambda: 12)
    thread = threading.Thread(target=app.run, daemon=True)
    thread.start()
    try:
        stranger.plug(greet=False)
        board.plug(timeout=10)
        wait(lambda: board.images > 3, 5, "pictures")
        assert stranger.bytes == 0, "bytes sent to a stranger"
        return "moved on from a silent device to the board"
    finally:
        app.stop.set()
        thread.join(5)
        link_module.find_ports = real
        stranger.close()
        board.close()


def test_faults():
    """A fault while drawing is logged once and must not end the cast."""
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        rig.music.players = [{**player(), "dur": float("inf")}]
        wait(lambda: rig.app.director.screen.name == "music", 4, "the music screen")
        images = board.images
        wait(lambda: board.images > images + 15, 4, "pictures in spite of the fault")
        rig.music.players = [{}]
        time.sleep(6)
        assert board.casting and board.asked == [2000000], board.asked
        assert len(config._faults) == 2, config._faults
        rig.music.players = [player()]
        images = board.images
        wait(lambda: board.images > images + 15, 4, "pictures afterwards")
        config._faults.clear()
        return "a faulty screen and a faulty main loop: cast kept, each logged once"
    finally:
        rig.close()


def test_damaged_light():
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        wait(lambda: board.lights == [200], 3, "the brightness")
        board.damage_light = 1
        rig.app.director.light_level = 90
        wait(lambda: board.lights[-1] == 90, 3, "the brightness sent again")
        return "a damaged brightness packet is sent again"
    finally:
        rig.close()


def test_unplug():
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        time.sleep(0.5)
        board.unplug()
        wait(lambda: rig.app.link.state == "closed", 3, "noticing the unplugging")
        cpu = time.process_time()
        time.sleep(4)
        cpu = time.process_time() - cpu
        board.plug()
        rig.casting()
        images = board.images
        wait(lambda: board.images > images + 3, 5, "pictures after replugging")
        return f"recovered after replug; {cpu * 250:.1f} ms CPU per second with no board"
    finally:
        rig.close()


def test_refused_speed():
    rig = Rig()
    try:
        rig.board.refuse = {2000000}
        rig.board.plug()
        rig.casting()
        assert rig.board.asked == [2000000, 1500000], rig.board.asked
        saved = json.loads((TMP / "cache" / "desktv-state.json").read_text())
        assert saved["baud"] == 1500000
        return "'cast no' at 2000000 fell back to 1500000 and remembered it"
    finally:
        rig.close()


def _flaky(how):
    rig = Rig()
    board = rig.board
    try:
        board.flaky_above, board.flaky_how = 921600, how
        board.plug()
        steps = [2000000, 1500000, 921600]
        wait(lambda: board.asked == steps and board.casting and board.images > 3,
             30, "a slower cast")
        assert rig.app.link.baud == 921600
    finally:
        rig.close(clean=False)


def test_missing_ok():
    _flaky("lose")
    return "no 'ok' above 921600: stepped 2000000 -> 1500000 -> 921600"


def test_repeated_bad():
    _flaky("bad")
    return "repeated 'bad' above 921600: stepped 2000000 -> 1500000 -> 921600"


def test_silence_keeps_speed():
    """A cast that worked and goes silent: this computer stood still, the speed is fine."""
    rig = Rig()
    board, link = rig.board, rig.app.link
    try:
        board.plug()
        rig.casting()
        for n in range(1, 4):
            wait(lambda: link._oks > link_module.PROVEN, 15, "enough good packets")
            board.lose_oks = 2
            wait(lambda: link.state == "recover", 8, "noticing the silence")
            board.lose_oks = 0
            wait(lambda: len(board.asked) == n + 1, 9, "asking again")
            rig.casting()
        assert board.asked == [2000000, 2000000, 2000000, 1500000], board.asked
        return "silent twice: speed kept; a third time soon after: one step down"
    finally:
        rig.close()


def test_pauses_keep_cast():
    """Pictures cut off by a busy computer, with good ones in between, are no reason to stop."""
    rig = Rig()
    board = rig.board
    try:
        board.plug()
        rig.casting()
        for _ in range(6):
            time.sleep(0.6)
            board.cut = 1
        time.sleep(1)
        assert board.casting and board.asked == [2000000], board.asked
        return "6 pauses in 4 s: cast and speed kept"
    finally:
        rig.close()


def test_speed_comes_back():
    """A lowered speed is remembered for a day, then the top one is tried again."""
    state = TMP / "cache" / "desktv-state.json"
    state.parent.mkdir(parents=True, exist_ok=True)

    def start(**more):
        state.write_text(json.dumps({"setting": 2000000, "baud": 460800, **more}))
        return link_module.Link("none").baud

    now = int(time.time())
    assert start(since=now - 3600) == 460800
    assert start(since=now - 90000) == 2000000
    assert start(since=now + 9999) == 2000000, "a clock that was set back"
    assert start() == 2000000, "a file from before this was written down"
    state.write_text("[1]")
    assert link_module.Link("none").baud == 2000000
    state.unlink()
    return "kept for a day, then tried again; odd files ignored"


def test_junk_http():
    rig = Rig()
    try:
        port = rig.http
        ok = {"X-DeskTV": "1"}
        cases = [
            ("no header", "/state", "{}", {}, 403),
            ("foreign host", "/state", "{}", {**ok, "Host": "evil.example"}, 403),
            ("unknown path", "/nothing", "{}", ok, 404),
            ("not json", "/state", "}{", ok, 400),
            ("json list", "/state", "[1]", ok, 400),
            ("deep json", "/state", "[" * 8000, ok, 400),
            ("big state", "/state", "x" * 9000, ok, 413),
            ("big frame", "/frame", b"x" * (201 * 1024), ok, 413),
            ("not a jpeg", "/frame", b"GIF89a" + bytes(50), ok, 400),
            ("huge picture", "/frame", frame_jpeg_of((900, 900)), ok, 400),
            ("odd numbers", "/state", '{"playing":1,"pos":1e999,"dur":"x","title":5}', ok, 200),
        ]
        for name, path, body, headers, expected in cases:
            try:
                status, _, reply = rig.post(path, body, headers)
            except (BrokenPipeError, ConnectionResetError):
                status, reply = expected, {}  # refused before the body was all sent
            assert status == expected, f"{name}: {status}, not {expected}"
            assert not any(k.lower().startswith("access-control") for k in reply), "CORS header"
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request("OPTIONS", "/state")
        assert c.getresponse().status == 403
        for junk in (b"\x00\xff garbage\r\n\r\n", b"POST /state HTTP/1.1\r\nHost: localhost\r\n"
                     b"X-DeskTV: 1\r\nContent-Length: -5\r\n\r\n", b"GET / HTTP/9\r\n\r\n"):
            with socket.create_connection(("127.0.0.1", port), timeout=8) as s:
                s.sendall(junk)
                s.recv(200)
        assert rig.state()[0] == 200, "the server stopped answering"
        assert rig.app.server.socket.getsockname()[0] == "127.0.0.1"
        return f"{len(cases) + 4} hostile requests refused or cleaned, server still answers"
    finally:
        rig.close()


def test_director():
    """Priorities, holding, pausing, the browser's own player and the wipe (fake clock)."""
    now = [1000.0]
    browser, music = Browser(), FakeMusic()
    hour = [12]
    d = Director(browser, music, settings(), claude=lambda: "idle", hour=lambda: hour[0],
                 clock=lambda: now[0])
    real = time.monotonic
    time.monotonic = lambda: now[0]
    try:
        video = [None]

        def run(seconds):
            for _ in range(int(seconds * 10)):
                now[0] += 0.1
                if video[0] is not None:
                    browser.set_state(video[0])
                d.update()
            return d.screen.name

        assert run(1) == "idle"
        d.render()
        video[0] = {"playing": True, "title": "My Film", "site": "youtube.com"}
        music.players = [player("My Film - YouTube", browser=True)]
        assert run(1) == "video", "video should win"
        assert browser.want
        for _ in range(6):
            d.render()
        video[0] = {**video[0], "playing": False}
        assert run(30) == "video", "a short pause keeps the screen"
        music.players = [player("My Film - YouTube", browser=True, playing=False)]
        assert run(35) == "idle", "a long pause goes idle"
        music.players = [player("Other Song")]
        assert run(1) == "music"
        for _ in range(6):
            d.render()
        music.players = []
        assert run(1.2) == "music", "left too early: that would flicker"
        assert run(1) == "idle"
        steps = 0
        d.render()
        while d._wipe:
            assert d.fps == d.rate == 15
            d.render()
            steps += 1
        assert steps == 6
        film = d.idle.scene
        d.on_boot()
        for _ in range(500):  # it is made ready in a thread
            d.render()
            if d.idle.scene != film:
                break
            time.sleep(0.01)
        assert d.idle.scene != film and d._wipe, "the next film fades in too"
        hour[0] = 23
        assert d.light == d.light_level // 4
        hour[0] = 7
        assert d.light == d.light_level
    finally:
        time.monotonic = real
    return "priority, 1.5 s hold, 60 s pause, browser entry ignored, half-second fade, night dim"


def test_even_beat():
    """Films move on by the same step for every picture, and the pictures arrive evenly."""
    rig = Rig()
    board, idle = rig.board, rig.app.director.idle
    idle_module.load = lambda name: SimpleNamespace(LENGTH=60, draw=drawn)
    moments = []

    def drawn(t, length):
        moments.append(t)
        time.sleep(0.09 if len(moments) % 40 == 39 else 0.015)  # now and then a slow one
        picture = Image.new("RGB", (320, 240), (40, 60, 90))
        picture.paste((255, 200, 80), (int(t * 60) % 280, 100, int(t * 60) % 280 + 40, 140))
        return picture

    try:
        board.decode = 0.02
        board.plug()
        rig.casting()
        wait(lambda: len(moments) > 20, 5, "the film")
        arrived, taken = [], board._image

        def arrival(payload):
            arrived.append(time.monotonic())
            return taken(payload)

        board._image = arrival
        first = len(moments)
        time.sleep(6)
        steps = [b - a for a, b in zip(moments[first:], moments[first + 1:])]
        gaps = sorted(b - a for a, b in zip(arrived, arrived[1:]))
        uneven = sum(abs(s - 1 / MOST) > 0.003 for s in steps)
        assert len(steps) > 6 * MOST * 0.85, f"only {len(steps)} pictures in 6 s"
        assert uneven <= 1, f"{uneven} of {len(steps)} steps were uneven"
        low, high = gaps[len(gaps) // 20], gaps[len(gaps) * 19 // 20]
        assert high < 2 / MOST, f"gaps {low * 1000:.0f}-{high * 1000:.0f} ms"
        return (f"{len(steps) / 6:.1f} pictures/s, {uneven} of {len(steps)} steps uneven, "
                f"90% of the gaps {low * 1000:.0f}-{high * 1000:.0f} ms")
    finally:
        rig.close()


def test_board_films():
    """Films on the board's card are played there; everything else still comes from here."""
    from desktv import clips
    rig = Rig()
    board, idle, claude = rig.board, rig.app.director.idle, ["idle"]
    idle.claude = lambda: claude[0]
    held = {n: (30, 60, clips.stamp(n)) for n in films.ALL if n not in ("clock", "coffee")}
    board.films = {**held, "coffee": (30, 60, 12345)}  # that one is from an older version
    idle._bag[:] = ["coffee"] + [n for n in films.DAY if n != "coffee"]  # what is drawn here comes last
    idle._failed.add("clock")
    try:
        board.plug()
        rig.casting()
        wait(lambda: len(board.played) >= 3, 12, "three films")
        assert board.images == 0, f"{board.images} pictures sent as well"
        assert idle.held.keys() == held.keys(), set(held) ^ set(idle.held)
        names = [n for _, n in board.played]
        assert len(set(names)) == len(names), f"a repeat: {names}"
        gaps = [b[0] - a[0] - 2 for a, b in zip(board.played, board.played[1:])]
        assert max(gaps) < 0.15, f"{max(gaps):.2f} s between two films"
        count = len(board.played)
        board.say("tap 100 100")
        wait(lambda: len(board.played) > count, 0.5, "the next film after a tap")
        claude[0] = "waiting"
        wait(lambda: board.played[-1][1] == "needs_you", 2, "the film for a waiting Claude")
        count = len(board.played)
        wait(lambda: len(board.played) > count, 4, "it to be shown again")
        assert board.played[-1][1] == "needs_you"
        claude[0] = "idle"
        rig.music.players = [player()]
        wait(lambda: board.images > 10, 4, "the music screen")
        assert rig.app.director.screen.name == "music" and board.canvas.getbbox()
        count, rig.music.players = len(board.played), []
        wait(lambda: len(board.played) > count, 5, "films after the music")
        idle._failed.discard("clock")
        idle.play("clock", rig.app.director.clock())  # drawn here, as the board has no clock
        images = board.images
        wait(lambda: board.images > images + 10, 3, "the clock")
        assert idle.scene == "clock"
        # A card that can't be read any more: every film is over at once.
        board.film_time = 0.01
        images = board.images
        board.say("tap 100 100")
        wait(lambda: board.images > images + 20, 5, "pictures from here instead")
        assert not idle.held
        return f"{len(board.played)} films played by the board, longest gap {max(gaps) * 1000:.0f} ms; music, clock, a broken card ok"
    finally:
        rig.close()


def test_recording():
    """A film's file gives the same pictures back, and no picture asks too much of the board."""
    from desktv import clips
    real = clips.load
    clips.load = lambda name: SimpleNamespace(LENGTH=1.5, draw=films.load("typing").draw)
    path = TMP / "typing.film"
    try:
        count, size, slowest = clips.record("typing", path)
    finally:
        clips.load = real
    assert clips.header(path) == (clips.FPS, count, clips.stamp("typing"), True) and count == 45
    assert slowest < 1000 / clips.FPS, f"{slowest:.1f} ms"
    assert size % 512 == 0
    worst = 0
    for k, shown in enumerate(clips.pictures(path)):
        difference = ImageChops.difference(shown, films.load("typing").draw(k / clips.FPS, 1.5))
        worst = max(worst, sum(ImageStat.Stat(difference).mean) / 3)
    assert k == count - 1 and worst < 4, f"{worst:.1f}"
    return f"{count} pictures, {size // count} B each, slowest {slowest:.0f} ms, worst error {worst:.1f} of 255"


def test_next_video():
    """The last video's picture must not stand for the next one, but a gap must not flicker."""
    def plain(colour):
        out = io.BytesIO()
        Image.new("RGB", (320, 240), colour).save(out, "JPEG")
        return out.getvalue()

    browser = Browser()
    screen = VideoScreen(browser)

    def show(at, frame=None, **state):
        if state:
            browser.set_state({"playing": True, "site": "x.org", "dur": 0, **state})
        if frame:
            browser.set_frame(plain(frame))
        r, g, b = screen.render(1000 + at).getpixel((4, 120))
        return "red" if r > 200 and b < 60 else "blue" if b > 200 and r < 60 else "card"

    assert show(0, title="First") == "card"
    assert show(0.1, (255, 0, 0)) == "red"
    assert show(0.2, title="Second") == "red", "a flicker between two videos"
    assert show(1.0) == "red" and show(1.3) == "card", "an old picture stayed"
    assert show(1.4, (0, 0, 255)) == "blue"
    assert show(2.0, title="Third", playing=False) == "blue"
    assert show(2.1, (255, 0, 0)) == "red", "a video opened paused"
    assert show(2.2, (0, 0, 255)) == "blue", "jumping while paused"
    assert show(3.1) == show(4.0) == "blue", "a pause keeps the picture"
    assert show(4.9, title="\u25b6 Third", playing=False) == show(5.8) == show(6.7) == "blue", "same video"
    browser.set_state({"gone": True})
    assert show(60, title="Fourth") == "card", "an old picture after a break"
    commands = browser.reply()["cmds"]
    for site, x, want in (("x.org", 10, "back"), ("x.org", 310, "forward"), ("Netflix", 10, "playpause")):
        browser.set_state({"playing": True, "title": "T", "site": site})
        screen.on_tap(x, 100, 61)
        commands = browser.reply()["cmds"]
        assert commands == [want], (site, x, commands)
    return "old pictures leave after 1 s, paused videos update, Netflix taps only pause"


def test_long_titles():
    """Long titles in any script are cut quickly and correctly."""
    japanese = "".join(chr(0x4E00 + i * 37 % 5000) for i in range(300))
    for string in (japanese[:90], "An ordinary but really rather long English title " * 4, "abc", "", "\U0001F600" * 80):
        for limit in (5, 60, 250):
            got = text.fit(string, 20, limit)
            slow = string
            if text.width(slow, 20) > limit:
                while slow and text.width(slow + "…", 20) > limit:
                    slow = slow[:-1]
                slow = slow.rstrip() + "…"
            assert got == slow, (got, slow)
    began = time.monotonic()
    for playing in (True, False):
        Cinema().render(5.0, {"title": japanese, "episode": japanese[:200], "site": "Netflix", "playing": playing,
                              "pos": 1, "dur": 2, "protected": True})
    took = (time.monotonic() - began) / 2
    assert took < 0.8, f"{took:.1f} s"
    return f"300 Japanese letters: card painted in {took * 1000:.0f} ms, cuts as before"


def test_settings():
    path = TMP / "odd.json"
    path.write_text(json.dumps({"http_port": 70000, "gif_dir": "~/x", "light": 900, "baud": 5, "music": 1}))
    s = load_settings(path)
    assert s == {**config.DEFAULTS, "gif_dir": os.path.expanduser("~/x"), "light": 255}, s
    return "wrong values replaced, ~ understood"


def test_sharpening():
    """After a rough patch the still parts are sent again, once, without breaking the limits."""
    encoder, shown = Encoder(), Image.new("RGB", (320, 240))
    detail = Image.effect_noise((320, 240), 40).convert("RGB")

    def send(picture):
        parts = encoder.encode(picture, 2000000, 15)
        for x, y, w, h, data in parts:
            assert x % 16 == y % 16 == 0 and 0 < w <= 320 - x and 0 < h <= 240 - y
            shown.paste(Image.open(io.BytesIO(data)), (x, y))
        return sum(len(p[4]) for p in parts), len(parts)

    def error():
        difference = ImageChops.difference(shown, detail).crop((0, 64, 320, 240))
        return sum(ImageStat.Stat(difference).mean)

    encoder.quality = 34
    send(detail)
    before = error()
    for i in range(400):  # a small thing moves at the top meanwhile
        moving = detail.copy()
        moving.paste((255, 255, i % 256), (i % 200, 8, i % 200 + 30, 38))
        size, count = send(moving)
        assert size <= encoder.budget(2000000, 15) * 1.4 and count <= 2
    assert error() < before * 0.6, f"{before:.1f} -> {error():.1f}"
    for _ in range(60):
        size, _ = send(moving)
    assert size == 0, "it never comes to rest"
    return f"error of still parts {before:.1f} -> {error():.1f}, then silence"


def test_films():
    """Every film draws whole pictures from start to end; a faulty one is left out, not shown."""
    for name in films.ALL:
        film = films.load(name)
        assert 5 <= film.LENGTH <= 30, name
        for i in range(12):
            t = min(i / 11 * film.LENGTH, film.LENGTH - 1 / 24)
            picture = film.draw(t, film.LENGTH)
            assert picture.size == (320, 240) and picture.mode == "RGB", f"{name} at {t:.2f}"
        first = film.draw(2.0, film.LENGTH).tobytes()
        if name != "clock":
            film.draw(5.0, film.LENGTH)
            assert film.draw(2.0, film.LENGTH).tobytes() == first, f"{name} remembers something"
    folder = TMP / "no-gifs"
    folder.mkdir()
    idle = IdleScreen(folder, lambda: "idle", lambda: 12)
    real, broken = films.load("coffee").draw, []

    def fault(t, length):
        broken.append(t)
        raise ValueError("a test fault")

    films.load("coffee").draw = fault
    try:
        idle.play("coffee", 100)
        assert idle.render(100).size == (320, 240)
        assert idle.scene != "coffee"
        for i in range(40):
            idle.next(200 + i)
            assert idle.scene != "coffee", "the faulty film came back"
        assert len(broken) == 1
    finally:
        films.load("coffee").draw = real
    return f"{len(films.ALL)} films draw cleanly, a faulty one is skipped"


def test_idle_and_gifs():
    folder = TMP / "idle-gifs"
    folder.mkdir()
    frames = [Image.new("RGB", (64, 64), c) for c in ((255, 0, 0), (0, 255, 0))]
    for name in ("good.gif", "good.webp"):
        frames[0].save(folder / name, save_all=True, append_images=frames[1:], duration=300)
    (folder / "broken.gif").write_bytes(b"GIF89a nonsense")
    claude, hour = ["idle"], [12]
    idle = IdleScreen(folder, lambda: claude[0], lambda: hour[0])
    films_at = idle_module.load
    idle_module.load = lambda name: SimpleNamespace(LENGTH=10, draw=lambda t, length: Image.new("RGB", (320, 240)))

    def turn(now):
        idle.on_tap(0, 0, now)
        end = time.monotonic() + 5
        while idle._hurry:
            assert time.monotonic() < end, "the next one never came"
            assert idle.render(now), "no picture meanwhile"
            time.sleep(0.001)
        return idle.scene if isinstance(idle.scene, str) else idle.scene.path.name

    idle.render(0)
    idle_first = idle.scene
    seen = [turn(i) for i in range(40)]
    gifs = [s for s in seen if "." in s]
    assert 15 <= len(gifs) <= 21, f"{len(gifs)} of 40 turns were GIFs"
    assert set(gifs) == {"good.gif", "good.webp"}
    ours = [s for s in seen if "." not in s and s != "clock"]
    n = len(films.DAY)
    assert len(ours) >= n
    ours = [idle_first] + ours
    assert all(len(set(ours[i:i + n])) == n for i in range(0, len(ours) - n + 1, n)), "a repeat"
    gif = Gif(folder / "good.gif")
    assert gif.render(0.1).getpixel((5, 5))[0] > 200
    assert gif.render(0.4).getpixel((5, 5))[1] > 200, "GIF timing"
    claude[0] = "waiting"
    idle.render(100)
    assert idle.scene == "needs_you"
    claude[0] = "working"
    idle.render(102)
    assert idle.scene == "typing"
    claude[0], hour[0] = "idle", 23
    idle.render(110)  # notices that Claude has finished
    night = [turn(200 + i) for i in range(20)]
    assert night.count("sleeping") >= 9
    hour[0] = 12
    # A big file is read while the present film goes on.
    noise = Image.effect_noise((800, 600), 90)
    big = [ImageChops.offset(noise, i * 9) for i in range(40)]
    for path in folder.iterdir():
        path.unlink()
    big[0].save(folder / "big.gif", save_all=True, append_images=big[1:], duration=50)
    longest, end = 0, time.monotonic() + 20
    while getattr(getattr(idle.scene, "path", None), "name", "") != "big.gif":
        assert time.monotonic() < end, "the big GIF never came"
        idle.on_tap(0, 0, 300)
        began = time.monotonic()
        idle.render(300)
        longest = max(longest, time.monotonic() - began)
        time.sleep(0.005)
    assert longest < 0.3, f"a stall of {longest:.1f} s"
    idle_module.load = films_at
    return (f"{len(gifs)}/40 turns GIFs, broken one skipped, Claude and night scenes ok, "
            f"big GIF: longest wait {longest * 1000:.0f} ms")


def test_mpris():
    """The real Linux music module against a pretend player on a private D-Bus."""
    if not sys.platform.startswith("linux") or not shutil.which("dbus-run-session"):
        return "skipped: needs Linux and dbus-run-session"
    script = str(ROOT / "tools" / "fake_player.py")
    done = subprocess.run(["dbus-run-session", "--", sys.executable, script],
                          capture_output=True, text=True, timeout=20)
    assert done.returncode == 0, done.stdout[-300:] + done.stderr[-600:]
    return done.stdout.strip()


def test_windows_music():
    """The Windows music module against pretend media sessions."""
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "fake_windows_player.py")],
                          capture_output=True, text=True, timeout=25)
    assert done.returncode == 0, done.stdout[-300:] + done.stderr[-600:]
    return done.stdout.strip()


def test_entry_point():
    board = FakeBoard()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    config = TMP / "settings.json"
    config.write_text(json.dumps({"port": board.path, "http_port": port, "music": False}))
    env = {**os.environ, "DESKTV_SETTINGS": str(config), "DESKTV_CACHE": str(TMP / "cache2")}
    proc = subprocess.Popen([sys.executable, str(ROOT / "agent" / "desktv_agent.py")], env=env)
    try:
        board.plug()
        wait(lambda: board.images > 5, 8, "pictures")
        proc.terminate()
        proc.wait(5)
        wait(lambda: board.exits == 1, 2, "EXIT")
        assert proc.returncode == 0 and not board.violations, board.violations
        assert (TMP / "cache2" / "desktv.log").stat().st_size
        return "desktv_agent.py casts, and SIGTERM sends EXIT and ends cleanly"
    finally:
        proc.kill()
        board.close()


def main():
    setup_logging()
    SCREENS.mkdir(exist_ok=True)
    tests = {n[5:]: f for n, f in globals().items() if n.startswith("test_")}
    chosen = sys.argv[1:] or list(tests)
    start = time.monotonic()
    if len(chosen) > 1:  # most of them sit and wait, so they run side by side, each in its own process
        def run(name):
            done = subprocess.run([sys.executable, __file__, name], stdout=subprocess.PIPE, text=True, timeout=90)
            print("\n".join(done.stdout.splitlines()[:1 if done.returncode == 0 else 20]), flush=True)
            return done.returncode

        with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
            failed = sum(code != 0 for code in pool.map(run, chosen))
        print(f"{len(chosen) - failed} passed, {failed} failed in {time.monotonic() - start:.0f} s")
        shutil.rmtree(TMP, ignore_errors=True)
        return 1 if failed else 0
    try:
        note = tests[chosen[0]]()
        print(f"PASS {chosen[0]:24} {time.monotonic() - start:5.1f}s  {note}", flush=True)
    except Exception as e:
        frame = e.__traceback__.tb_next
        print(f"FAIL {chosen[0]:24} {type(e).__name__}: {e} (test.py line {frame.tb_lineno if frame else 0})\n"
              f"log and fake boards kept in {TMP}", flush=True)
        return 1
    shutil.rmtree(TMP, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
