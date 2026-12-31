"""Decides which screen is up, and fades from one to the next."""
import datetime

from PIL import Image

from .claude import claude_state
from .config import clock, fault
from .idle import IdleScreen, is_night
from .music import MusicScreen
from .stage import H, W, ease
from .video import VideoScreen, same_title

PAUSE_KEEP = 60.0
LEAVE_AFTER = 1.5   # a change must last this long before the screen follows
WAKE_AFTER = 0.4    # leaving idle can be quicker
WIPE = 0.47         # seconds for a change of screen


def same_video(player, video):
    """Whether a browser's own player is the video that the extension reports."""
    return (same_title(player["title"], video["title"])
            or player["title"].casefold() == video["site"].casefold())  # all that Netflix's page tells


def fade(old, new, part):
    """The new picture opens from the middle through a wide soft edge."""
    edge = 110
    start = ease(part) * (181 + edge)
    mask = Image.radial_gradient("L").point([round(255 * min(1, max(0, (start - i) / edge))) for i in range(256)])
    return Image.composite(new, old, mask.resize((W, H), Image.BILINEAR))


class Director:
    def __init__(self, browser, music, settings, claude=claude_state,
                 hour=lambda: datetime.datetime.now().hour, clock=clock):
        self.browser, self.music_source = browser, music
        self.hour, self.clock = hour, clock
        self.light_level = settings["light"]
        self.use_music = settings["music"]
        self.video = VideoScreen(browser)
        self.music = MusicScreen(self._music_command)
        self.idle = IdleScreen(settings["gif_dir"], claude, hour)
        self.screen = self.idle
        self._candidate, self._since = self.idle, 0.0
        self._player = None       # name of the MPRIS player on the music screen
        self._music_seen = None   # (info, paused since)
        self.rate = 15            # pictures per second that the line can carry
        self._wipe, self._old, self._last, self._shown = 0, None, None, None  # _wipe: pictures to go

    def reset(self):
        """A new cast: no transition left over, no stale picture."""
        self._wipe, self._last, self._shown = 0, None, None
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
            if wanted is self.idle:
                self.idle.scene = None
        # Ask the browser for pictures as soon as video is on its way up.
        video = self.browser.video()
        self.browser.want = bool(video and not video["protected"]
                                 and (self.screen is self.video or wanted is self.video))
        # Twice our rate, so there is always a new picture to take.
        self.browser.fps = min(24, self.video.fps * 2)

    @property
    def fps(self):
        return self.rate if self._wipe else min(self.rate, self.screen.fps)

    @property
    def foreseen(self):
        """Whether the next picture can be drawn before its time. Video comes when it comes."""
        return self.screen is not self.video

    @property
    def light(self):
        if self.screen is self.idle and is_night(self.hour()) and self.idle.scene != "needs_you":
            return max(1, self.light_level // 4)
        return self.light_level

    def render(self, now=None):
        """The picture for the moment `now`, which may lie a little ahead."""
        now = self.clock() if now is None else now
        self.idle.step = 1.05 / self.fps
        try:
            picture = self.screen.render(now)
        except Exception as e:             # better one of Clawd's films than a dead screen
            fault(f"{self.screen.name} screen", e)
            picture = self.idle.render(now)
        shown = (self.screen, self.idle.scene if self.screen is self.idle else None)
        if shown != self._shown:           # another screen, or the next film
            self._wipe = self._steps = round(WIPE * self.rate) if self._last else 0
            self._old, self._shown = self._last, shown
        if self._wipe:
            picture = fade(self._old, picture, 1 - self._wipe / (self._steps + 1))
            self._wipe -= 1
        self._last = picture
        return picture

    def on_board(self):
        """(turn, film) while the board plays a film from its own card, or None."""
        if self.screen is not self.idle:
            return None
        film = self.idle.on_board(self.clock())
        return film and (self.idle.turns, film)

    def from_dark(self):
        """The board has shown something of its own: the next picture opens from black."""
        self._last = Image.new("RGB", (W, H))
        self._shown = None

    def on_tap(self, x, y):
        self.screen.on_tap(x, y, self.clock())

    def on_boot(self):
        self.screen.on_boot(self.clock())
