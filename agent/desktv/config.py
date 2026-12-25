"""Settings, paths and logging."""
import json
import logging
import logging.handlers
import os
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
ROOT = AGENT_DIR.parent
BAUDS = (460800, 921600, 1000000, 1500000, 2000000)  # the ones the board accepts
FALLBACK = (460800, 921600, 1500000, 2000000)        # the steps down when one fails

DEFAULTS = {
    "baud": 2000000,           # highest serial speed to try
    "light": 200,              # screen brightness, 0-255 (dimmed to a quarter at night when idle)
    "cartoon_fps": 12,         # held poses per second for video: 12, or 8 / 6 for choppier
    "video_mode": "cartoon-fill",  # or cartoon-fit, plain-fill
    "wobble": True,            # hand-drawn line wobble in cartoon video
    "music": True,             # show the music screen
    "gif_dir": "",             # "" = ~/desktv/gifs
    "port": "",                # "" = find the board by its USB id
    "http_port": 47800,        # the browser extension expects 47800
}

log = logging.getLogger("desktv")


def cache_dir():
    return Path(os.environ.get("DESKTV_CACHE") or Path.home() / ".cache")


def load_settings(path=None):
    """Defaults, overridden by whatever in settings.json makes sense."""
    path = Path(path or os.environ.get("DESKTV_SETTINGS") or AGENT_DIR / "settings.json")
    settings = dict(DEFAULTS)
    try:
        user = json.loads(path.read_text(encoding="utf-8"))
        for key, value in user.items():
            if key in DEFAULTS and type(value) is type(DEFAULTS[key]):
                settings[key] = value
            else:
                log.warning("settings: ignoring %r", key)
    except FileNotFoundError:
        pass
    except (OSError, ValueError, AttributeError):
        log.warning("settings.json is unreadable, using the defaults")
    if settings["baud"] not in BAUDS:
        settings["baud"] = DEFAULTS["baud"]
    if settings["cartoon_fps"] not in (6, 8, 12):
        settings["cartoon_fps"] = DEFAULTS["cartoon_fps"]
    if settings["video_mode"] not in ("cartoon-fill", "cartoon-fit", "plain-fill"):
        settings["video_mode"] = DEFAULTS["video_mode"]
    settings["light"] = min(255, max(1, settings["light"]))
    settings["gif_dir"] = settings["gif_dir"] or str(ROOT / "gifs")
    return settings


def setup_logging(console=False):
    log.setLevel(logging.INFO)
    cache_dir().mkdir(parents=True, exist_ok=True)
    handlers = [logging.handlers.RotatingFileHandler(
        cache_dir() / "desktv.log", maxBytes=300_000, backupCount=2, encoding="utf-8")]
    if console:
        handlers.append(logging.StreamHandler())
    for handler in handlers:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
