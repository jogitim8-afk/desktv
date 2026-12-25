#!/usr/bin/env python3
"""Desk TV agent. Run it, plug the board in, done. Ctrl+C stops it."""
import signal
import sys

from desktv.app import App
from desktv.config import load_settings, log, setup_logging


def main():
    setup_logging(console=sys.stderr is not None and sys.stderr.isatty())
    settings = load_settings()
    try:
        app = App(settings)
    except OSError:
        log.error("port %d is taken: is the agent already running?", settings["http_port"])
        return 1
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: app.stop.set())
    log.info("agent started")
    app.run()
    log.info("agent stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
