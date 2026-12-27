#!/usr/bin/env python3
"""Tests the extension in a throwaway headless Chromium against a fake agent.

    python3 run.py [shots-folder]

Uses only a copy of the extension (test manifest adds http://localhost/*) and a
temporary profile. Needs ffmpeg and a Chromium that accepts --load-extension.
"""
import base64, json, os, shutil, struct, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXT = HERE.parents[1] / "extension"
FPS = 8
failures = []


def check(ok, what, detail=""):
    print(("PASS " if ok else "FAIL ") + what + (f"  [{detail}]" if detail else ""), flush=True)
    if not ok:
        failures.append(what)


def find_chromium():
    found = sorted(Path.home().glob(".agent-browser/browsers/chrome-*/chrome"))
    found += sorted(Path.home().glob(".cache/ms-playwright/chromium-*/chrome-linux*/chrome"))
    if os.environ.get("CHROMIUM"):
        return os.environ["CHROMIUM"]
    if not found:
        sys.exit("no Chromium with --load-extension found; set CHROMIUM=path")
    return str(found[-1])


def jpeg_info(data):
    """(width, height, baseline, sampling) of a JPEG."""
    assert data[:2] == b"\xff\xd8" and data[-2:] == b"\xff\xd9", "not a JPEG"
    i = 2
    while i < len(data):
        marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h, marker == 0xC0, data[i + 11]
        i += 2 + size
    raise AssertionError("no frame header")


class Agent:
    def __init__(self):
        self.log = []                 # (time, path, headers, body, method)
        self.want, self.cmds, self.delay = True, [], 0.0
        self.busy = self.most = 0
        self.lock = threading.Lock()

    def since(self, t, path):
        return [e for e in self.log if e[0] >= t and e[1] == path]

    def state(self):
        s = [e for e in self.log if e[1] == "/state"]
        return json.loads(s[-1][3]) if s else {}

    def serve(self, port=0):
        agent = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_OPTIONS(self):
                agent.log.append((time.time(), self.path, dict(self.headers), b"", "OPTIONS"))
                self.send_error(403)

            def do_POST(self):
                with agent.lock:
                    agent.busy += 1
                    agent.most = max(agent.most, agent.busy)
                t = time.time()
                body = self.rfile.read(int(self.headers["Content-Length"]))
                agent.log.append((t, self.path, dict(self.headers), body, "POST"))
                time.sleep(agent.delay)
                cmds, agent.cmds = agent.cmds, []
                out = json.dumps({"want": agent.want, "fps": FPS, "cmds": cmds}).encode()
                with agent.lock:          # before the reply, so the next request can't overlap
                    agent.busy -= 1
                self.send_response(200)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

        self.server = ThreadingHTTPServer(("127.0.0.1", port), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self.server.server_address[1]

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


def serve_pages(folder):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = folder / self.path.split("?")[0].lstrip("/")
            if not path.is_file():
                return self.send_error(404)
            data = path.read_bytes()
            start, end = 0, len(data) - 1
            rng = self.headers.get("Range", "")
            if rng.startswith("bytes="):
                a, b = rng[6:].split("-")
                start, end = int(a or 0), min(int(b) if b else end, end)
            self.send_response(206 if rng else 200)
            self.send_header("Content-Type", "text/html" if path.suffix == ".html" else "video/webm")
            self.send_header("Accept-Ranges", "bytes")
            if rng:
                self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            try:
                self.wfile.write(data[start:end + 1])
            except OSError:
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Browser:
    """DevTools protocol over --remote-debugging-pipe."""

    def __init__(self, exe, profile, extension):
        to_r, to_w = os.pipe()
        from_r, from_w = os.pipe()

        def pipes():
            a, b = os.dup2(to_r, 100), os.dup2(from_w, 101)
            os.dup2(a, 3)
            os.dup2(b, 4)

        self.proc = subprocess.Popen(
            [exe, "--headless=new", f"--user-data-dir={profile}", "--remote-debugging-pipe",
             f"--load-extension={extension}", f"--disable-extensions-except={extension}",
             "--autoplay-policy=no-user-gesture-required", "--no-first-run",
             "--no-default-browser-check", "--mute-audio", "--password-store=basic",
             "--use-mock-keychain", "--window-size=1000,800", "about:blank"],
            preexec_fn=pipes, close_fds=False,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(to_r)
        os.close(from_w)
        self.out, self.inp = to_w, from_r
        self.n, self.replies, self.errors = 0, {}, []
        self.ext_id = None
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        buf = b""
        while True:
            chunk = os.read(self.inp, 65536)
            if not chunk:
                return
            buf += chunk
            *msgs, buf = buf.split(b"\0")
            for m in map(json.loads, msgs):
                if "id" in m:
                    self.replies[m["id"]] = m
                elif m.get("method") in ("Runtime.exceptionThrown", "Runtime.consoleAPICalled"):
                    self.errors.append(m)

    def call(self, method, session=None, **params):
        self.n += 1
        n = self.n
        msg = {"id": n, "method": method, "params": params}
        if session:
            msg["sessionId"] = session
        os.write(self.out, json.dumps(msg).encode() + b"\0")
        end = time.time() + 10
        while n not in self.replies:
            if time.time() > end:
                raise TimeoutError(method)
            time.sleep(0.005)
        reply = self.replies.pop(n)
        if "error" in reply:
            raise RuntimeError(f"{method}: {reply['error']}")
        return reply["result"]

    def attach(self, target):
        session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self.call("Runtime.enable", session)
        return session

    def tab(self, url):
        target = self.call("Target.createTarget", url=url)["targetId"]
        return target, self.attach(target)

    def js(self, session, expr):
        r = self.call("Runtime.evaluate", session, expression=expr, awaitPromise=True,
                      returnByValue=True, userGesture=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"])
        return r["result"].get("value")

    def workers(self):
        """Our service worker (Chromium ships extensions of its own too)."""
        found = []
        for t in self.call("Target.getTargets")["targetInfos"]:
            if t["type"] != "service_worker" or not t["url"].endswith("/background.js"):
                continue
            if self.ext_id is None:
                s = self.attach(t["targetId"])
                if self.js(s, "chrome.runtime.getManifest?.().name") == "Desk TV":
                    self.ext_id = t["url"].split("/")[2]
                self.call("Target.detachFromTarget", sessionId=s)
            if t["url"].split("/")[2] == self.ext_id:
                found.append(t)
        return found

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()


def until(fn, seconds=6):
    end = time.time() + seconds
    while time.time() < end:
        if fn():
            return True
        time.sleep(0.05)
    return False


PAGE = """<!doctype html><meta charset=utf-8><title>(3) %s - YouTube</title>
<body style="margin:0;height:3000px">
<video id=tiny src=clip.webm muted autoplay loop width=120></video>
<div id=video-preview><video src=clip.webm muted autoplay loop width=640></video></div>
<video id=main src=%s muted autoplay loop width=%d></video>
"""


NETFLIX = """<!doctype html><meta charset=utf-8><title>Netflix</title>
<video src=/clip.webm muted autoplay loop width=640></video>
<script>
const episodes = [{id: 101, seq: 1, title: 'Pilot'}, {id: 102, seq: 2, title: 'Second'}];
const all = {101: {_metadata: {video: {type: 'show', id: 100, title: 'Test Show', seasons: [{seq: 3, episodes}]}}},
             103: {_metadata: {video: {type: 'movie', id: 103, title: 'Test Film'}}}};
window.netflix = {appContext: {state: {playerApp: {getState: () => ({videoPlayer: {videoMetadata: all}})}}}};
</script>"""


def main():
    shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    tmp = Path(tempfile.mkdtemp(prefix="desktv-test-"))
    web = tmp / "web"
    web.mkdir()
    for name, source in (("clip", "testsrc2=size=854x480:rate=30"),
                         ("tall", "testsrc2=size=540x960:rate=30"),
                         ("black", "color=black:size=640x360:rate=30")):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-t", "20",
                        "-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8",
                        "-b:v", "600k", "-g", "30", str(web / f"{name}.webm")], check=True)
    (web / "a.html").write_text(PAGE % ("First video", "clip.webm", 640))
    (web / "b.html").write_text(PAGE % ("Second video", "tall.webm", 300))
    (web / "watch").mkdir()
    for n in (101, 102, 103, 104):
        (web / "watch" / f"{n}.html").write_text(NETFLIX)
    (web / "dark.html").write_text(PAGE % ("Dark scene", "black.webm", 640))

    agent = Agent()
    port = agent.serve()
    pages = serve_pages(web)
    base = f"http://localhost:{pages.server_address[1]}/"

    ext = tmp / "extension"
    shutil.copytree(EXT, ext)
    manifest = json.loads((ext / "manifest.json").read_text())
    shipped = json.dumps(manifest)
    check("localhost" not in shipped and "<all_urls>" not in shipped, "shipped manifest has no test site")
    for script in manifest["content_scripts"]:
        script["matches"].append("http://localhost/*")
    manifest["host_permissions"] = [f"http://127.0.0.1:{port}/*"]
    (ext / "manifest.json").write_text(json.dumps(manifest))
    bg = (ext / "background.js").read_text()
    (ext / "background.js").write_text(bg.replace("127.0.0.1:47800", f"127.0.0.1:{port}"))

    content = (ext / "content.js").read_text()   # /watch/ pages play Netflix
    host = "location.hostname.split('.')"
    assert content.count(host) == 1
    (ext / "content.js").write_text(content.replace(
        host, "(location.pathname.startsWith('/watch/') ? 'www.netflix.com' : location.hostname).split('.')"))

    browser = Browser(find_chromium(), tmp / "profile", ext)
    try:
        run(browser, agent, port, base, shots)
    finally:
        browser.close()
        agent.stop()
        pages.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)


def run(browser, agent, port, base, shots):
    check(until(lambda: browser.workers()), "extension loaded")
    a_id, a = browser.tab(base + "a.html")
    check(until(lambda: len(agent.since(0, "/frame")) > 3, 10), "frames arrive")
    browser.attach(browser.workers()[0]["targetId"])       # collect its console too

    t = time.time()
    time.sleep(3)
    frames = agent.since(t, "/frame")
    gaps = [(y[0] - x[0]) * 1000 for x, y in zip(frames, frames[1:])]
    mean = sum(gaps) / len(gaps)
    check(abs(mean - 1000 / FPS) < 12 and min(gaps) > 60 and max(gaps) < 200, "frame spacing",
          f"{len(frames)} frames in 3 s, gaps min {min(gaps):.0f} mean {mean:.0f} max {max(gaps):.0f} ms")
    info = jpeg_info(frames[-1][3])
    check(info[:3] == (426, 239, True) or info[:3] == (426, 240, True), "main video, scaled baseline JPEG",
          f"{info[0]}x{info[1]} baseline={info[2]} sampling={info[3]:#x} {len(frames[-1][3])} bytes")
    check(info[3] == 0x22, "JPEG is 4:2:0")
    h = frames[-1][2]
    check(h.get("X-DeskTV") == "1" and h.get("Content-Type") == "image/jpeg", "frame headers")
    s = agent.state()
    check(set(s) == {"playing", "title", "episode", "site", "pos", "dur", "protected"} and s["playing"]
          and s["title"] == "First video" and s["dur"] == 20 and not s["protected"], "state body", json.dumps(s))
    states = agent.since(t, "/state")
    check(2 <= len(states) <= 5 and states[0][2].get("X-DeskTV") == "1", "state about once a second",
          f"{len(states)} in 3 s")

    agent.delay = 0.4
    time.sleep(0.5)
    agent.most = 0
    time.sleep(2)
    check(agent.most == 1, "one request at a time with a slow agent", f"most at once {agent.most}")
    agent.delay = 0

    agent.want = False
    time.sleep(1.5)
    t = time.time()
    time.sleep(1)
    check(not agent.since(t, "/frame"), "no frames while not wanted")
    agent.want = True

    main = "document.querySelector('#main')"
    agent.cmds = ["playpause"]
    check(until(lambda: browser.js(a, main + ".paused")), "command playpause pauses")
    time.sleep(1.5)
    t = time.time()
    time.sleep(2)
    check(not agent.since(t, "/frame") and agent.state()["playing"] is False, "paused picture not repeated")
    before = browser.js(a, main + ".currentTime")
    agent.cmds = ["forward"]
    check(until(lambda: abs(browser.js(a, main + ".currentTime") - before - 10) < .5), "command forward 10 s")
    check(until(lambda: len(agent.since(t, "/frame")) == 1, 3), "one new picture after seeking paused")
    agent.cmds = ["back"]
    check(until(lambda: abs(browser.js(a, main + ".currentTime") - before) < .5), "command back 10 s")
    browser.js(a, main + ".play()")

    # several tabs
    b_id, b = browser.tab(base + "b.html")
    check(until(lambda: agent.state().get("title") == "Second video"), "newest playing tab wins")
    time.sleep(1)
    info = jpeg_info(agent.since(0, "/frame")[-1][3])
    check(info[:2] == (135, 240), "tall (Shorts-like) video keeps its shape", f"{info[0]}x{info[1]}")
    browser.js(b, main + ".pause()")
    check(until(lambda: agent.state().get("title") == "First video"), "paused tab does not override a playing one")

    # first tab is now hidden: does it still send moving pictures?
    hidden = browser.js(a, "document.visibilityState")
    time.sleep(1)
    t = time.time()
    time.sleep(2)
    frames = agent.since(t, "/frame")
    different = len({e[3] for e in frames})
    check(len(frames) >= 12 and different >= 8, "frames from a tab in the background",
          f"visibility={hidden}, {len(frames)} frames in 2 s, {different} different")
    browser.call("Target.closeTarget", targetId=b_id)
    browser.call("Target.activateTarget", targetId=a_id)

    # single-page navigation and an element swapped out, as ads do
    browser.js(a, "history.pushState({}, '', 'c.html'); document.title = 'After navigating - YouTube';"
                  f"const v = {main}, n = v.cloneNode(); n.src = 'tall.webm'; n.muted = true; v.replaceWith(n)")
    check(until(lambda: agent.state().get("title") == "After navigating"
                and jpeg_info(agent.since(0, "/frame")[-1][3])[:2] == (135, 240)),
          "navigation and replaced <video> followed")
    browser.js(a, main + ".remove()")
    check(until(lambda: agent.state() == {"gone": True}), "gone when the video is closed")

    # Netflix: names from the player's data, then from its controls
    def shows(title, episode):
        return until(lambda: (agent.state().get("title"), agent.state().get("episode")) == (title, episode))

    n_id, n = browser.tab(base + "watch/101.html")
    check(shows("Test Show", "S3 E1 · Pilot") and agent.state()["site"] == "Netflix", "Netflix show and episode")
    browser.js(n, "history.pushState({}, '', '102.html')")
    check(shows("Test Show", "S3 E2 · Second"), "Netflix next episode")
    browser.js(n, "history.pushState({}, '', '103.html')")
    check(shows("Test Film", ""), "Netflix film")
    browser.js(n, "delete window.netflix; history.pushState({}, '', '104.html')")
    check(shows("Netflix", ""), "Netflix without any names")
    browser.js(n, "document.body.insertAdjacentHTML('beforeend', '<div data-uia=video-title>"
                  "<h4>Other Show</h4><span>E4</span><span>Name</span></div>')")
    check(shows("Other Show", "E4 · Name"), "Netflix names from the controls")
    browser.js(n, "document.querySelector('[data-uia]').remove()")
    time.sleep(2.5)
    check(shows("Other Show", "E4 · Name"), "names stay when the controls hide")
    browser.call("Target.closeTarget", targetId=n_id)

    # dark scene, with and without media keys
    d_id, d = browser.tab(base + "dark.html")
    check(until(lambda: agent.state().get("title") == "Dark scene"), "dark page seen")
    t = time.time()
    time.sleep(2)
    check(agent.state()["protected"] is False and agent.since(t, "/frame"), "dark scene is not protected")
    browser.js(d, "navigator.requestMediaKeySystemAccess('org.w3.clearkey', [{initDataTypes:['webm'],"
                  "videoCapabilities:[{contentType:'video/webm; codecs=\"vp8\"'}]}])"
                  f".then(x => x.createMediaKeys()).then(k => {main}.setMediaKeys(k))")
    check(until(lambda: agent.state().get("protected") is True), "black + mediaKeys reports protected")
    time.sleep(.5)
    t = time.time()
    time.sleep(1.5)
    check(not agent.since(t, "/frame"), "no frames when protected")
    # this Chromium blanks every picture once keys are attached, so only a new element can recover
    browser.js(d, f"const v = {main}, n = v.cloneNode(); n.src = 'clip.webm'; n.muted = true; v.replaceWith(n)")
    check(until(lambda: agent.state().get("protected") is False), "a new element without keys is not protected")

    # worker put to sleep by force
    w = browser.attach(browser.workers()[0]["targetId"])
    browser.js(w, "self.marker = 1")
    browser.call("Target.closeTarget", targetId=browser.workers()[0]["targetId"])

    def restarted():
        found = browser.workers()
        try:
            return bool(found) and browser.js(browser.attach(found[0]["targetId"]), "self.marker") is None
        except RuntimeError:
            return False

    check(until(restarted), "worker really stopped and started again")
    t = time.time()
    check(until(lambda: len(agent.since(t, "/frame")) > 4, 8), "reconnects after the worker is stopped")

    # popup and switch
    p_id, p = browser.tab(f"chrome-extension://{browser.ext_id}/popup.html")
    text = "document.body?.innerText ?? ''"  # there is no body yet while it loads
    check(until(lambda: "Connected" in browser.js(p, text)), "popup says connected")
    check(until(lambda: "Sending the picture" in browser.js(p, text)), "popup says what it sends",
          browser.js(p, text).replace("\n", " | "))
    if shots:
        browser.call("Emulation.setDeviceMetricsOverride", p, width=292, height=120, deviceScaleFactor=2, mobile=False)
        for scheme in ("light", "dark"):
            browser.call("Emulation.setEmulatedMedia", p, features=[{"name": "prefers-color-scheme", "value": scheme}])
            time.sleep(.3)
            png = browser.call("Page.captureScreenshot", p)["data"]
            (shots / f"popup-{scheme}.png").write_bytes(base64.b64decode(png))
    browser.js(p, "document.querySelector('#enabled').click()")
    check(until(lambda: agent.state() == {"gone": True}), "switch off tells the agent gone")
    time.sleep(.5)
    t = time.time()
    time.sleep(2)
    sent = [e for e in agent.since(t, "/frame")] + [e for e in agent.since(t, "/state") if b"gone" not in e[3]]
    check(not sent, "nothing sent while off")
    browser.js(p, "document.querySelector('#enabled').click()")
    t = time.time()
    check(until(lambda: agent.since(t, "/frame")), "switch on resumes")

    # agent not running, then back
    agent.stop()
    check(until(lambda: "Not connected" in browser.js(p, text)), "popup says not connected")
    time.sleep(1)
    agent.serve(port)
    t = time.time()
    back = until(lambda: agent.since(t, "/frame"), 17)
    state = "" if back else browser.js(browser.attach(browser.workers()[0]["targetId"]), "JSON.stringify("
        "{connected, want, wait, retryIn: retryAt - Date.now(), framing, pendingState, tabs: tabs.size})")
    check(back, "comes back when the agent returns", state or f"after {time.time() - t:.1f} s")
    check(not [e for e in agent.log if e[4] == "OPTIONS"], "no CORS preflight")
    check(not browser.errors, "no console messages or exceptions", json.dumps(browser.errors)[:600])


if __name__ == "__main__":
    main()
