"""Run inside dbus-run-session: offers an MPRIS player and reads it with music_linux."""
import asyncio
import socket
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agent"))

from dbus_next import Variant  # noqa: E402
from dbus_next.aio import MessageBus  # noqa: E402
from dbus_next.service import PropertyAccess, ServiceInterface, dbus_property, method  # noqa
from PIL import Image  # noqa: E402

from desktv.music_linux import LinuxMusic  # noqa: E402

pressed = []


class Player(ServiceInterface):
    def __init__(self, art):
        super().__init__("org.mpris.MediaPlayer2.Player")
        self.art = art

    @dbus_property(access=PropertyAccess.READ)
    def PlaybackStatus(self) -> "s":
        return "Playing"

    @dbus_property(access=PropertyAccess.READ)
    def Position(self) -> "x":
        return 42_000_000

    @dbus_property(access=PropertyAccess.READ)
    def Metadata(self) -> "a{sv}":
        return {"xesam:title": Variant("s", "Test Song"),
                "xesam:artist": Variant("as", ["One", "Two"]),
                "xesam:album": Variant("s", "Test Album"),
                "mpris:length": Variant("x", 180_000_000),
                "mpris:artUrl": Variant("s", self.art)}

    @method()
    def Next(self):
        pressed.append("next")


async def until(condition):
    end = time.monotonic() + 6
    while not condition():
        assert time.monotonic() < end, "timed out"
        await asyncio.sleep(0.05)


async def main():
    with tempfile.TemporaryDirectory() as folder:
        art = Path(folder) / "cover art.png"
        Image.new("RGB", (500, 500), (10, 200, 30)).save(art)
        bus = await MessageBus().connect()
        offered = Player(art.as_uri())
        bus.export("/org/mpris/MediaPlayer2", offered)
        await bus.request_name("org.mpris.MediaPlayer2.chromium.instance7")
        music = LinuxMusic(lambda: True)
        await until(lambda: music.players)
        p = music.players[0]
        assert (p["title"], p["artist"], p["pos"], p["dur"], p["playing"], p["browser"]) == \
            ("Test Song", "One, Two", 42, 180, True, True), p
        await until(lambda: music.players[0]["art"])
        assert music.players[0]["art"].size == (320, 320)
        assert p["album"] == "Test Album", p
        music.command(p["name"], "next")
        await until(lambda: pressed)
        with socket.create_server(("127.0.0.1", 0)) as silent:  # takes the call and never answers
            offered.art = f"http://127.0.0.1:{silent.getsockname()[1]}/cover.jpg"
            await until(lambda: music.players and not music.players[0]["art"])
            for _ in range(120):
                assert music.players, "the song vanished while its cover was awaited"
                await asyncio.sleep(0.05)
        print("title, artist, position, file art and 'next' work over D-Bus; a silent cover server hides nothing")


asyncio.run(main())
