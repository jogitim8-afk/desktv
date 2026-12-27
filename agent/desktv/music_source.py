"""What is playing on this computer. Only the module for this OS is imported.

A source has `players` (a list of dicts: name, playing, title, artist, album, pos, dur,
at = when pos was read, art, browser) kept up to date by itself, and
`command(player_name, cmd)`.
"""
import sys

from .config import number

LONGEST = 200           # letters of a title
ENDLESS = 1_000_000     # seconds; live streams report such lengths


def tidy(player):
    """Whatever a player reports, made fit to show."""
    for key in ("title", "artist", "album"):
        player[key] = str(player[key] or "")[:LONGEST]
    player["pos"], player["dur"] = number(player["pos"]), number(player["dur"])
    if player["dur"] >= ENDLESS:
        player["dur"] = 0.0
    return player


def create_source(active):
    """active() says whether anyone is looking; a source rests while it is False."""
    if sys.platform == "win32":
        from .music_windows import WindowsMusic
        return WindowsMusic(active)
    from .music_linux import LinuxMusic
    return LinuxMusic(active)
