"""Whether a Claude Code session on this computer is busy or waiting for the user.

Reads the small files DeskDash's hooks write; nothing is written here.
"""
import json
import time
from pathlib import Path

SESSIONS = Path.home() / ".claude" / "deskdash" / "sessions"


def claude_state(folder=SESSIONS):
    """"waiting", "working" or "idle"."""
    found = "idle"
    for path in Path(folder).glob("*.json"):
        try:
            session = json.loads(path.read_text(encoding="utf-8"))
            age = time.time() - session["ts"]
            state = session["state"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if age < 15 * 60:
            if state == "waiting":
                return state
            if state == "working":
                found = state
    return found
