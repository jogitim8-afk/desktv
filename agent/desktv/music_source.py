"""What is playing on this computer. Only the module for this OS is imported.

A source has `players` (a list of dicts: name, playing, title, artist, pos, dur,
art, browser) kept up to date by itself, and `command(player_name, cmd)`.
"""
import sys


def create_source(active):
    """active() says whether anyone is looking; a source rests while it is False."""
    if sys.platform == "win32":
        from .music_windows import WindowsMusic
        return WindowsMusic(active)
    from .music_linux import LinuxMusic
    return LinuxMusic(active)
