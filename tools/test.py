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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "agent"), str(ROOT / "tools")]
TMP = Path(tempfile.mkdtemp(prefix="desktv-test-"))
os.environ["DESKTV_CACHE"] = str(TMP / "cache")
tempfile.tempdir = str(TMP)  # the fake boards live in here too

from PIL import Image  # noqa: E402

from desktv.app import App  # noqa: E402
from desktv.config import load_settings, setup_logging  # noqa: E402
from desktv.director import Director  # noqa: E402
from desktv.idle import Gif, IdleScreen  # noqa: E402
from desktv.server import Browser  # noqa: E402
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
        self.board = FakeBoard()
        self.music = FakeMusic()
        self.settings = settings(port=self.board.path, **options)
        self.app = App(self.settings, music=self.music, claude=lambda: "idle", hour=lambda: 12)
        self.thread = threading.Thread(target=self.app.run, daemon=True)
        self.thread.start()
        self.http = self.app.server.server_address[1]

    def silent_for(self, seconds, what):
        time.sleep(0.3)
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
            for expected in (("cartoon-fill", 8), ("cartoon-fit", 12), ("plain-fill", 12),
                             ("cartoon-fill", 12)):
                board.say("boot")
                wait(lambda: (screen.mode, screen.fps) == expected, 2, f"BOOT to {expected}")
        finally:
            stop.set()
            thread.join()
        rig.state(protected=True)
        time.sleep(1)
        board.canvas.save(SCREENS / "board-4-protected.png")
        assert not rig.state(protected=True)[1]["want"], "asked for protected frames"
        assert 10.5 < rate < 13, f"cartoon video ran at {rate:.1f} pictures/s"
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
        assert len(d._wipe) == 5 and d.fps == 12
        for _ in range(5):
            d.render()
        assert not d._wipe
        hour[0] = 23
        assert d.light == d.light_level // 4
        hour[0] = 7
        assert d.light == d.light_level
    finally:
        time.monotonic = real
    return "priority, 1.5 s hold, 60 s pause, browser entry ignored, 5-frame wipe, night dim"


def test_idle_and_gifs():
    folder = TMP / "idle-gifs"
    folder.mkdir()
    frames = [Image.new("RGB", (64, 64), c) for c in ((255, 0, 0), (0, 255, 0))]
    for name in ("good.gif", "good.webp"):
        frames[0].save(folder / name, save_all=True, append_images=frames[1:], duration=300)
    (folder / "broken.gif").write_bytes(b"GIF89a nonsense")
    claude, hour = ["idle"], [12]
    idle = IdleScreen(folder, lambda: claude[0], lambda: hour[0])
    seen = []
    for i in range(40):
        idle.next(i)
        seen.append(idle.scene if isinstance(idle.scene, str) else idle.scene.path.name)
    gifs = [s for s in seen if "." in s]
    assert 15 <= len(gifs) <= 21, f"{len(gifs)} of 40 turns were GIFs"
    assert set(gifs) == {"good.gif", "good.webp"}
    ours = [s for s in seen if "." not in s and s != "clock"]
    assert all(len(set(ours[i:i + 8])) == 8 for i in range(0, len(ours) - 7, 8)), "a repeat"
    gif = Gif(folder / "good.gif")
    assert gif.render(0.1).getpixel((5, 5))[0] > 200
    assert gif.render(0.4).getpixel((5, 5))[1] > 200, "GIF timing"
    claude[0] = "waiting"
    idle.render(100)
    assert idle.scene == "needs you"
    claude[0] = "working"
    idle.render(102)
    assert idle.scene == "typing"
    claude[0], hour[0] = "idle", 23
    idle.render(110)  # notices that Claude has finished
    night = []
    for i in range(20):
        idle.next(200 + i)
        night.append(idle.scene)
    assert night.count("sleeping") >= 9
    return f"{len(gifs)}/40 turns GIFs, broken one skipped, Claude and night scenes ok"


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


# These mostly sit and wait, so they run side by side, each in its own process.
WAITING = ("silence_then_cast_wanted", "bye_and_menu", "missing_ok", "repeated_bad")


def main():
    setup_logging()
    SCREENS.mkdir(exist_ok=True)
    chosen = sys.argv[1:]
    side = [] if chosen else [subprocess.Popen([sys.executable, __file__, n],
                                               stdout=subprocess.PIPE, text=True)
                              for n in WAITING]
    tests = [(n, f) for n, f in globals().items()
             if n.startswith("test_") and (n[5:] in chosen if chosen else n[5:] not in WAITING)]
    failed, start = 0, time.monotonic()
    for name, test in tests:
        began = time.monotonic()
        try:
            note = test()
            print(f"PASS {name[5:]:24} {time.monotonic() - began:5.1f}s  {note}", flush=True)
        except Exception as e:
            failed += 1
            print(f"FAIL {name[5:]:24} {type(e).__name__}: {e} (test.py line "
                  f"{e.__traceback__.tb_next.tb_lineno if e.__traceback__.tb_next else 0})", flush=True)
    for proc in side:
        print(proc.communicate(timeout=60)[0].splitlines()[0], flush=True)
        failed += proc.returncode != 0
    print(f"{len(tests) + len(side) - failed} passed, {failed} failed "
          f"in {time.monotonic() - start:.0f} s")
    if failed:
        print(f"log and fake boards kept in {TMP}")
    else:
        shutil.rmtree(TMP, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
