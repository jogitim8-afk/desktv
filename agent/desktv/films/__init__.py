"""Clawd's films. Each module has LENGTH in seconds and draw(t, length) -> picture."""
import importlib

DAY = ("typing", "coffee", "thinking", "bug_chase", "fishing", "balloon", "dance", "juggling",
       "friday_deploy", "space", "rubber_duck")
SPECIAL = ("sleeping", "needs_you", "clock")  # shown at their own moments
ALL = DAY + SPECIAL


def load(name):
    return importlib.import_module(f".{name}", __package__)
