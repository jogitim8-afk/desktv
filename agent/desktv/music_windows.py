"""Music on Windows through the system media controls, polled in a thread of its own."""
import asyncio
import io
import threading
import time
from datetime import datetime, timezone

from PIL import Image

from .config import log
from .music_source import tidy

# In the app ids Windows gives; Firefox's is a bare number.
BROWSERS = ("chrome", "chromium", "msedge", "microsoftedge", "firefox", "308046b0af4a39cb",
            "brave", "opera", "vivaldi")
ART_WINDOW, ART_EVERY = 12, 2  # Apple Music hands over the right cover a moment late
MAX_ART = 8 * 1024 * 1024


def shrink(raw):
    """The cover as a small picture, or None."""
    try:
        image = Image.open(io.BytesIO(raw))
        image.draft("RGB", (320, 320))
        image = image.convert("RGB")
        image.thumbnail((320, 320))
        return image
    except Exception as e:
        log.info("no album art (%s)", type(e).__name__)
        return None


class Cover:
    """The cover of one player's current track, read again for a while after a change."""

    def __init__(self):
        self.track = self.raw = self.image = None
        self.since = self.read_at = 0.0

    async def update(self, track, props):
        now = time.monotonic()
        if track != self.track:
            self.track, self.since, self.read_at = track, now, now - ART_EVERY
            # Another album: better no cover than the wrong one.
            self.raw = self.image = None
        if now - self.since < ART_WINDOW and now - self.read_at >= ART_EVERY:
            self.read_at = now
            try:
                raw = await asyncio.wait_for(self._read(props), 1.5)
            except asyncio.TimeoutError:  # the song counts more than its cover
                raw = None
            if raw and raw != self.raw:
                self.raw, self.image = raw, await asyncio.to_thread(shrink, raw)
        return self.image

    async def _read(self, props):
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        try:
            if props.thumbnail is None:
                return None
            stream = await props.thumbnail.open_read_async()
            size = int(stream.size)
            if not 0 < size <= MAX_ART:
                return None
            buffer = Buffer(size)
            await stream.read_async(buffer, size, InputStreamOptions.READ_AHEAD)
            return bytes(memoryview(buffer))
        except Exception as e:
            log.info("no album art (%s)", type(e).__name__)
            return None


class WindowsMusic:
    def __init__(self, active):
        self.players = []
        self._active = active
        self._covers = {}    # name -> Cover
        self._sessions = {}  # name -> the Windows object
        self._loop = self._manager = None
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
                if self._manager is None:
                    from winrt.windows.media.control import \
                        GlobalSystemMediaTransportControlsSessionManager as Manager
                    self._manager = await Manager.request_async()
                self.players = await asyncio.wait_for(self._read(), 6)
            except Exception as e:
                log.info("music: Windows media controls unavailable (%s)", type(e).__name__)
                self.players, self._manager = [], None
                await asyncio.sleep(10)
            await asyncio.sleep(0.5)

    async def _read(self):
        players, sessions, covers = [], {}, {}
        for session in list(self._manager.get_sessions()):
            try:
                app = session.source_app_user_model_id or "player"
                name, n = app, 2
                while name in sessions:  # one program can have several
                    name, n = f"{app}#{n}", n + 1
                sessions[name] = session
                covers[name] = self._covers.get(name) or Cover()
                info = await asyncio.wait_for(self._describe(session, covers[name]), 3)
                if info:
                    players.append({"name": name, **info, "browser": any(
                        b in app.lower() for b in BROWSERS)})
            except Exception:
                continue  # one odd player must not hide the others
        self._sessions, self._covers = sessions, covers
        return players

    async def _describe(self, session, cover):
        from winrt.windows.media.control import \
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status
        status = session.get_playback_info().playback_status
        if status not in (Status.PLAYING, Status.PAUSED):
            return None
        props = await session.try_get_media_properties_async()
        if not props or not props.title:
            return None
        playing = status == Status.PLAYING
        track = (props.title, props.artist, props.album_title)
        art = await cover.update(track, props)

        line = session.get_timeline_properties()
        pos = line.position.total_seconds()
        dur = max((line.end_time - line.start_time).total_seconds(), 0)
        updated = line.last_updated_time
        if playing and updated and updated.year > 2000:  # players report only now and then
            pos += (datetime.now(timezone.utc) - updated).total_seconds()
        pos = max(pos, 0)
        return tidy({"playing": playing, "title": props.title, "artist": props.artist,
                     "album": props.album_title, "pos": min(pos, dur) if dur else pos,
                     "dur": dur, "art": art, "at": time.monotonic()})

    def command(self, name, cmd):
        member = {"playpause": "try_toggle_play_pause_async", "next": "try_skip_next_async",
                  "prev": "try_skip_previous_async"}.get(cmd)
        session = self._sessions.get(name)
        if member and session and self._loop:
            asyncio.run_coroutine_threadsafe(self._press(session, member), self._loop)

    async def _press(self, session, member):
        try:
            await getattr(session, member)()
        except Exception as e:
            log.info("music: button failed (%s)", type(e).__name__)
