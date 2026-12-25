"""Reads pretend Windows media sessions with music_windows. Runs on any system."""
import io
import sys
import time
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agent"))

from PIL import Image  # noqa: E402

pressed = []
PLAYING, PAUSED, STOPPED = 4, 5, 3


def png(colour):
    out = io.BytesIO()
    Image.new("RGB", (600, 600), colour).save(out, "PNG")
    return out.getvalue()


class Stream:
    def __init__(self, data):
        self.data, self.size = data, len(data)

    async def read_async(self, buffer, size, options):
        buffer[:] = self.data


class Thumbnail:
    def __init__(self, data):
        self.data = data

    async def open_read_async(self):
        return Stream(self.data)


class Session:
    def __init__(self, app, title, status, cover=None, broken=False):
        self.source_app_user_model_id, self.status, self.broken = app, status, broken
        self.props = NS(title=title, artist="One", album_title="Test Album",
                        thumbnail=Thumbnail(cover) if cover else None)

    def get_playback_info(self):
        if self.broken:
            raise OSError("gone")
        return NS(playback_status=self.status)

    async def try_get_media_properties_async(self):
        return self.props

    def get_timeline_properties(self):
        return NS(position=timedelta(seconds=40), start_time=timedelta(0),
                  end_time=timedelta(seconds=180),
                  last_updated_time=datetime.now(timezone.utc) - timedelta(seconds=2))

    async def try_skip_next_async(self):
        pressed.append(self.source_app_user_model_id)


sessions = [Session("Broken", "x", PLAYING, broken=True),
            Session("AppleInc.AppleMusicWin_nzyj5cx40ttqa!App", "Test Song", PLAYING, png("red")),
            Session("Chrome", "A Video", PAUSED), Session("Chrome", "Another", PAUSED, b"junk"),
            Session("Stopped", "Old", STOPPED)]


class Manager:
    @staticmethod
    async def request_async():
        return Manager()

    def get_sessions(self):
        return sessions


for name in ("winrt", "winrt.windows", "winrt.windows.media", "winrt.windows.media.control",
             "winrt.windows.storage", "winrt.windows.storage.streams"):
    sys.modules[name] = types.ModuleType(name)
control = sys.modules["winrt.windows.media.control"]
control.GlobalSystemMediaTransportControlsSessionManager = Manager
control.GlobalSystemMediaTransportControlsSessionPlaybackStatus = NS(PLAYING=4, PAUSED=5)
streams = sys.modules["winrt.windows.storage.streams"]
streams.Buffer, streams.InputStreamOptions = bytearray, NS(READ_AHEAD=2)

from desktv.music_windows import WindowsMusic  # noqa: E402


def until(condition):
    end = time.monotonic() + 6
    while not condition():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.05)


music = WindowsMusic(lambda: True)
until(lambda: music.players)
apple, video, other = music.players
assert (apple["title"], apple["artist"], apple["album"], apple["dur"], apple["playing"],
        apple["browser"]) == ("Test Song", "One", "Test Album", 180, True, False), apple
assert 41.5 < apple["pos"] < 43, apple["pos"]
assert apple["art"].size == (320, 320) and apple["art"].getpixel((9, 9)) == (255, 0, 0)
assert (video["name"], video["browser"], video["playing"], video["pos"], video["art"]) == \
    ("Chrome", True, False, 40, None), video
assert other["name"] == "Chrome#2" and other["art"] is None, other
music.command(apple["name"], "next")
music.command("nobody", "next")
until(lambda: pressed)
assert pressed == [apple["name"]], pressed
# The next song's cover arrives late, as with Apple Music.
sessions[1].props = NS(title="Song 2", artist="One", album_title="B", thumbnail=None)
until(lambda: music.players[0]["title"] == "Song 2")
assert music.players[0]["art"] is None
sessions[1].props.thumbnail = Thumbnail(png("blue"))
until(lambda: music.players[0]["art"])
assert music.players[0]["art"].getpixel((9, 9)) == (0, 0, 255)
print("players, position, covers (also late ones) and 'next' work with pretend Windows sessions")
