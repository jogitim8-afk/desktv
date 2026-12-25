"""Decides which screen is up, and wipes from one to the next."""
import datetime
import re
import time

from PIL import Image, ImageDraw

from .claude import claude_state
from .draw import H, INK, ORANGE, W
from .idle import IdleScreen, is_night
from .music import MusicScreen
from .video import VideoScreen

PAUSE_KEEP = 60.0
LEAVE_AFTER = 1.5   # a change must last this long before the screen follows
WAKE_AFTER = 0.4    # leaving idle can be quicker
WIPE = (0.62, 0.28, 0.0, 0.3, 0.68)  # size of the iris in each frame
WIPE_FPS = 12


def _words(title):
    title = re.sub(r"^\(\d+\)\s*", "", title.casefold())
    return re.sub(r"\s+[-|–—]\s+(youtube|netflix|youtube music|twitch|vimeo)$", "", title).strip()


def same_video(player, video):
    a, b = _words(player["title"]), _words(video["title"])
    return bool(a and b) and (a in b or b in a)


def iris(image, size):
    """The picture seen through a round hole with a cartoon rim."""
    out = Image.new("RGB", (W, H), INK)
    r = int(size * 205)
    if r > 0:
        box = (W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse(box, 255)
        out.paste(image, (0, 0), mask)
        d = ImageDraw.Draw(out)
        d.ellipse(box, outline=ORANGE, width=7)
        d.ellipse(box, outline=INK, width=2)
    return out


class Director:
    def __init__(self, browser, music, settings, claude=claude_state,
                 hour=lambda: datetime.datetime.now().hour, clock=time.monotonic):
        self.browser, self.music_source = browser, music
        self.hour, self.clock = hour, clock
        self.light_level = settings["light"]
        self.use_music = settings["music"]
        self.video = VideoScreen(browser, settings)
        self.music = MusicScreen(self._music_command)
        self.idle = IdleScreen(settings["gif_dir"], claude, hour)
        self.screen = self.idle
        self._candidate, self._since = self.idle, 0.0
        self._player = None       # name of the MPRIS player on the music screen
        self._music_seen = None   # (info, paused since)
        self._wipe, self._old, self._last = [], None, None

    def reset(self):
        """A new cast: no transition left over, no stale picture."""
        self._wipe, self._last = [], None
        self.video.cartoon.reset()
        self.idle.scene = None

    def _music_command(self, cmd):
        self.music_source.command(self._player, cmd)

    def _find_music(self, now, video):
        players = [p for p in (self.music_source.players if self.use_music else ())
                   if not (video and p["browser"] and same_video(p, video))]
        if not players:
            return None
        # Stay with the current player while it plays; otherwise any that plays.
        player = max(players, key=lambda p: (p["playing"], p["name"] == self._player))
        if not player["playing"]:
            player = next((p for p in players if p["name"] == self._player), None)
            if player is None:
                return None  # something paused that we never showed
        self._player = player["name"]
        return player

    def _wanted(self, now):
        video = self.browser.video()
        player = self._find_music(now, video)
        paused_for = 0.0
        if player:
            if player["playing"]:
                self._music_seen = None
            else:
                if self._music_seen is None:
                    self._music_seen = now
                paused_for = now - self._music_seen
            self.music.show(player)
        if video and video["playing"]:
            return self.video
        if player and player["playing"]:
            return self.music
        paused = []
        if video and video["paused_for"] < PAUSE_KEEP:
            paused.append(self.video)
        if player and paused_for < PAUSE_KEEP:
            paused.append(self.music)
        if paused:
            return self.screen if self.screen in paused else paused[0]
        return self.idle

    def update(self):
        now = self.clock()
        wanted = self._wanted(now)
        if wanted is not self._candidate:
            self._candidate, self._since = wanted, now
        hold = WAKE_AFTER if self.screen is self.idle else LEAVE_AFTER
        if wanted is not self.screen and now - self._since >= hold:
            self.screen = wanted
            self._old = self._last
            self._wipe = list(WIPE) if self._last else []
            if wanted is self.idle:
                self.idle.scene = None
        # Ask the browser for pictures as soon as video is on its way up.
        video = self.browser.video()
        self.browser.want = bool(video and not video["protected"]
                                 and (self.screen is self.video or wanted is self.video))
        # Twice our rate, so every held pose has a new picture to take.
        self.browser.fps = min(24, self.video.presets[self.video.preset][1] * 2)

    @property
    def fps(self):
        return WIPE_FPS if self._wipe else self.screen.fps

    @property
    def light(self):
        if self.screen is self.idle and is_night(self.hour()) and self.idle.scene != "needs you":
            return max(1, self.light_level // 4)
        return self.light_level

    def render(self):
        now = self.clock()
        if self._wipe:
            size = self._wipe.pop(0)
            if len(self._wipe) >= 2:      # closing over the old picture
                return iris(self._old, size)
            self._last = self.screen.render(now)
            return iris(self._last, size)
        self._last = self.screen.render(now)
        return self._last

    def on_tap(self, x, y):
        self.screen.on_tap(x, y, self.clock())

    def on_boot(self):
        self.screen.on_boot(self.clock())
