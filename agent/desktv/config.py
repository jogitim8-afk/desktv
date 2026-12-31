"""Settings, paths and logging."""
import json
import logging
import logging.handlers
import math
import os
import time
import traceback
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
ROOT = AGENT_DIR.parent
BAUDS = (460800, 921600, 1000000, 1500000, 2000000)  # the ones the board accepts
FALLBACK = (460800, 921600, 1500000, 2000000)        # the steps down when one fails

DEFAULTS = {
    "baud": 2000000,           # highest serial speed to try
    "light": 200,              # screen brightness, 0-255 (dimmed to a quarter at night when idle)
    "music": True,             # show the music screen
    "gif_dir": "",             # "" = ~/desktv/gifs
    "port": "",                # "" = find the board by its USB id
    "http_port": 47800,        # the browser extension expects 47800
}

log = logging.getLogger("desktv")
_faults = set()


def number(value, most=1e7):
    """A number from another program as a float between 0 and most; 0 if it is none."""
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    return float(min(max(value, 0), most)) if ok else 0.0


def fault(what, error):
    """Log an unexpected error with its place, once. Not its message: that could hold a title."""
    frames = traceback.extract_tb(error.__traceback__)[-3:]
    place = " < ".join(f"{Path(f.filename).name}:{f.lineno}" for f in reversed(frames))
    if (what, place) not in _faults:
        _faults.add((what, place))
        log.error("%s: %s at %s", what, type(error).__name__, place)


def clock():
    """Seconds for everything that moves. On Windows monotonic() only ticks every 15.6 ms,
    which makes an even beat impossible; elsewhere the two are the same clock."""
    return time.perf_counter() if os.name == "nt" else time.monotonic()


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
    settings["light"] = min(255, max(1, settings["light"]))
    if not 1 <= settings["http_port"] <= 65535:
        log.warning("settings: http_port must be 1-65535")
        settings["http_port"] = DEFAULTS["http_port"]
    settings["gif_dir"] = os.path.expanduser(settings["gif_dir"]) or str(ROOT / "gifs")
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
