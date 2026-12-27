"""Music on Linux through MPRIS over D-Bus, polled in a thread of its own."""
import asyncio
import base64
import io
import threading
import time
import urllib.parse
import urllib.request

from PIL import Image

from .config import log, number
from .music_source import tidy

PREFIX = "org.mpris.MediaPlayer2."
PATH = "/org/mpris/MediaPlayer2"
PLAYER = "org.mpris.MediaPlayer2.Player"
BROWSERS = ("chrom", "firefox", "brave", "edge", "vivaldi", "opera", "plasma-browser")
MAX_ART = 8 * 1024 * 1024
ART_TIME = 10.0      # seconds a cover may take
ART_AGAIN = 60.0     # before a cover that failed is tried again


def load_art(url):
    """The picture behind an MPRIS artUrl, shrunk, or None."""
    try:
        if url.startswith("file://"):
            path = urllib.request.url2pathname(urllib.parse.urlparse(url).path)
            with open(path, "rb") as f:
                raw = f.read(MAX_ART)
        elif url.startswith(("http://", "https://")):
            raw, end = b"", time.monotonic() + ART_TIME
            with urllib.request.urlopen(url, timeout=5) as reply:
                while len(raw) < MAX_ART and (piece := reply.read1(65536)):
                    raw += piece
                    if time.monotonic() > end:
                        raise TimeoutError
        elif url.startswith("data:image/"):
            raw = base64.b64decode(url.split(",", 1)[1])
        else:
            return None
        image = Image.open(io.BytesIO(raw))
        image.draft("RGB", (320, 320))
        image = image.convert("RGB")
        image.thumbnail((320, 320))
        return image
    except Exception as e:  # the message could hold the address: log the kind only
        log.info("no album art (%s)", type(e).__name__)
        return None


class LinuxMusic:
    def __init__(self, active):
        self.players = []
        self._active = active
        self._art = {}  # url -> (image or None, when to try again)
        self._fetching = set()
        self._loop = self._bus = None
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        self._loop = asyncio.new_event_loop()
        self._loop.run_until_complete(self._poll())

    async def _poll(self):
        while True:
            if not self._active():
                self.players = []
                await asyncio.sleep(1)
                continue
            try:
                if self._bus is None:
                    from dbus_next.aio import MessageBus
                    self._bus = await MessageBus().connect()
                self.players = await asyncio.wait_for(self._read(), 4)
            except Exception as e:
                log.info("music: D-Bus unavailable (%s)", type(e).__name__)
                if self._bus is not None:
                    self._bus.disconnect()
                self.players, self._bus = [], None
                await asyncio.sleep(10)
            await asyncio.sleep(0.5)

    async def _call(self, dest, path, iface, member, signature="", body=None):
        from dbus_next import Message
        from dbus_next.constants import MessageType
        reply = await self._bus.call(Message(destination=dest, path=path, interface=iface,
                                             member=member, signature=signature,
                                             body=body or []))
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.error_name)
        return reply.body

    async def _read(self):
        names = (await self._call("org.freedesktop.DBus", "/org/freedesktop/DBus",
                                  "org.freedesktop.DBus", "ListNames"))[0]
        names = [n for n in names if n.startswith(PREFIX) and not n.endswith(".playerctld")]
        return [p for p in await asyncio.gather(*map(self._describe, names)) if p]

    async def _describe(self, name):
        """One player, or None. An odd or silent one must not hide the others."""
        try:
            body = await asyncio.wait_for(self._call(
                name, PATH, "org.freedesktop.DBus.Properties", "GetAll", "s", [PLAYER]), 1)
            props = {k: v.value for k, v in body[0].items()}
            meta = {k: v.value for k, v in props.get("Metadata", {}).items()}
            status, title = props.get("PlaybackStatus"), str(meta.get("xesam:title") or "")
            if status not in ("Playing", "Paused") or not title:
                return None
            artist = meta.get("xesam:artist") or []
            return tidy({
                "name": name, "playing": status == "Playing", "title": title,
                "artist": ", ".join(map(str, artist)) if isinstance(artist, list) else artist,
                "album": meta.get("xesam:album"),
                "pos": number(props.get("Position"), 1e18) / 1e6,
                "dur": number(meta.get("mpris:length"), 1e18) / 1e6,
                "art": self._art_for(str(meta.get("mpris:artUrl") or "")), "at": time.monotonic(),
                "browser": any(b in name[len(PREFIX):].lower() for b in BROWSERS)})
        except Exception:
            return None

    def _art_for(self, url):
        """The cover if it is here. If not it is fetched meanwhile, and the song shown without."""
        image, again = self._art.get(url, (None, 0.0))
        if url and image is None and time.monotonic() >= again:
            if url not in self._art and len(self._art) > 8:
                self._art.pop(next(iter(self._art)))
            self._art[url] = None, time.monotonic() + ART_AGAIN
            task = asyncio.ensure_future(self._fetch(url))
            self._fetching.add(task)  # or it could be thrown away while it runs
            task.add_done_callback(self._fetching.discard)
        return image

    async def _fetch(self, url):
        image = await asyncio.to_thread(load_art, url)
        if image and url in self._art:
            self._art[url] = image, 0.0

    def command(self, name, cmd):
        member = {"playpause": "PlayPause", "next": "Next", "prev": "Previous"}.get(cmd)
        if member and name and self._bus and self._loop:
            asyncio.run_coroutine_threadsafe(
                self._call(name, PATH, PLAYER, member), self._loop)
