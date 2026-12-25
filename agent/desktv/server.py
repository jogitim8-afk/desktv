"""The HTTP side for the browser extension, on 127.0.0.1 only."""
import io
import json
import math
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image

from .config import log

LIMITS = {"/frame": 200 * 1024, "/state": 8 * 1024}
STALE = 5.0         # a video that stops reporting is gone
FRAME_STALE = 3.0
MAX_FRAME = (426, 240)


def _number(value):
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    return float(min(max(value, 0), 1e7)) if ok else 0.0


class Browser:
    """What the extension last told us, and what we want from it. Thread safe."""

    def __init__(self):
        self.lock = threading.Lock()
        self.want, self.fps = False, 16
        self._state, self._state_at, self._paused_at = None, 0.0, None
        self._frame, self._frame_at, self._frame_id = None, 0.0, 0
        self._cmds = []

    def set_state(self, data):
        now = time.monotonic()
        with self.lock:
            if data.get("gone"):
                self._state = self._frame = self._paused_at = None
                return
            state = {"playing": data.get("playing") is True,
                     "protected": data.get("protected") is True,
                     "title": str(data.get("title") or "")[:300],
                     "site": str(data.get("site") or "")[:80],
                     "pos": _number(data.get("pos")), "dur": _number(data.get("dur"))}
            old = self._state if now - self._state_at < STALE else None
            if state["playing"]:
                self._paused_at = None
            elif not old or old["playing"]:
                self._paused_at = now
            if old and old["title"] != state["title"]:
                self._frame = None
            self._state, self._state_at = state, now

    def set_frame(self, jpeg):
        with self.lock:
            self._frame, self._frame_at = jpeg, time.monotonic()
            self._frame_id += 1

    def video(self):
        """The current video's state with `paused_for` and a moving `pos`, or None."""
        now = time.monotonic()
        with self.lock:
            if not self._state or now - self._state_at > STALE:
                return None
            state = dict(self._state)
            state["paused_for"] = 0.0 if state["playing"] else now - (self._paused_at or now)
            if state["playing"]:
                state["pos"] += now - self._state_at
                if state["dur"]:
                    state["pos"] = min(state["pos"], state["dur"])
            return state

    def frame(self):
        """(number, jpeg) of the latest picture, or (0, None). A pause keeps the last one."""
        with self.lock:
            playing = self._state and self._state["playing"]
            if not self._frame or (playing and time.monotonic() - self._frame_at > FRAME_STALE):
                return 0, None
            return self._frame_id, self._frame

    def command(self, name):
        with self.lock:
            self._cmds = self._cmds[-7:] + [(time.monotonic(), name)]

    def reply(self):
        with self.lock:
            now = time.monotonic()
            cmds = [c for at, c in self._cmds if now - at < 5]
            self._cmds = []
            return {"want": self.want, "fps": self.fps, "cmds": cmds}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 5
    server_version, sys_version = "desktv", ""

    def log_message(self, *args):  # request lines are of no use and could be private
        pass

    def _send(self, code, body=None):
        data = json.dumps(body if body is not None else {}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        if code != 200:
            self.close_connection = True  # an unread body would be taken for a request
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send(403)

    def do_GET(self):
        self._send(405)

    def do_POST(self):
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}",
                                            "127.0.0.1", "localhost"):
            return self._send(403)
        if self.headers.get("X-DeskTV") != "1":
            return self._send(403)
        limit = LIMITS.get(self.path)
        if limit is None:
            return self._send(404)
        length = self.headers.get("Content-Length", "")
        if not (length.isascii() and length.isdigit()) or self.headers.get("Transfer-Encoding"):
            return self._send(411)
        if int(length) > limit:
            return self._send(413)
        body = self.rfile.read(int(length))
        if len(body) != int(length):
            return self._send(400)
        browser = self.server.browser
        try:
            if self.path == "/state":
                data = json.loads(body.decode("utf-8"))
                if not isinstance(data, dict):
                    raise ValueError
                browser.set_state(data)
            else:
                with Image.open(io.BytesIO(body), formats=["JPEG"]) as image:
                    if image.width > MAX_FRAME[0] or image.height > MAX_FRAME[1]:
                        raise ValueError
                browser.set_frame(body)
        except Exception:  # anything at all can arrive here
            return self._send(400)
        self._send(200, browser.reply())


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows "reuse" would let a second agent take the same port unnoticed.
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        log.info("http: a request failed")


def serve(browser, port):
    server = Server(("127.0.0.1", port), Handler)
    server.browser = browser
    threading.Thread(target=server.serve_forever, args=(1.0,), daemon=True).start()
    return server
