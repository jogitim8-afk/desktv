// Talks to the Desk TV agent on this computer (PROTOCOL.md section 2).
const AGENT = 'http://127.0.0.1:47800';
const MAX_WAIT = 15000;

const tabs = new Map();         // port -> {state, since, seen}
let active = null;              // the port shown on the desk screen
let enabled = true;
let connected = false;
let want = false;
let fps = 0;
let wait = 0, retryAt = 0;      // back-off while the agent is not running
let queue = Promise.resolve();  // one request at a time
let pendingState = null;
let shown = false;              // the agent has been told about a video
let beat = null, frameTimer = null, framing = false, nextAt = 0, fresh = true;
let grabId = 0, grabDone = null;

const ready = chrome.storage.local.get({ enabled: true }).then(v => { enabled = v.enabled; });

function post(path, type, body) {
  const run = queue.then(async () => {
    const payload = typeof body === 'function' ? body() : body;     // taken even when skipped
    if (Date.now() < retryAt) return null;
    try {
      const res = await fetch(AGENT + path, {
        method: 'POST',
        headers: { 'X-DeskTV': '1', 'Content-Type': type },
        body: payload,
        signal: AbortSignal.timeout(3000),
      });
      if (!res.ok) throw new Error();
      const answer = await res.json();
      connected = true;
      wait = retryAt = 0;
      return answer;
    } catch {
      connected = want = false;
      fresh = true;
      wait = Math.min(wait ? wait * 2 : 1000, MAX_WAIT);
      retryAt = Date.now() + wait;
      return null;
    }
  });
  queue = run;
  return run;
}

function obey(answer) {
  if (!answer) return;
  if (answer.want && !want) fresh = true;
  want = !!answer.want;
  fps = Math.min(30, Math.max(0, Number(answer.fps) || 0));
  for (const cmd of answer.cmds || []) active?.postMessage({ type: 'cmd', cmd });
  pump();
}

// Only the newest state matters, so one waits at most.
function sendState(state) {
  const waiting = pendingState !== null;
  pendingState = state;
  if (waiting) return;
  post('/state', 'application/json', () => {
    const body = JSON.stringify(pendingState);
    pendingState = null;
    return body;
  }).then(obey);
}

// Newest playing tab wins. With nothing playing, stay where we are.
function choose() {
  let best = null;
  for (const [port, tab] of tabs) {
    if (tab.state.playing && (!best || tab.since > tabs.get(best).since)) best = port;
  }
  if (!best && tabs.has(active)) best = active;
  if (!best) {
    for (const [port, tab] of tabs) if (!best || tab.since > tabs.get(best).since) best = port;
  }
  if (best !== active) { active = best; fresh = true; }
}

function report() {
  choose();
  if (enabled && active) {
    shown = true;
    sendState(tabs.get(active).state);
  } else if (shown) {
    shown = false;
    want = false;
    sendState({ gone: true });
  }
}

function canFrame() {
  return enabled && want && fps > 0 && active && !tabs.get(active).state.protected;
}

function grab(port) {
  return new Promise(done => {
    const id = ++grabId;
    const give = setTimeout(() => done(null), 1000);
    grabDone = (from, msg) => {
      if (from !== port || msg.id !== id) return;
      clearTimeout(give);
      done(msg.data);
    };
    port.postMessage({ type: 'grab', id, fresh });
  });
}

function pump() {
  if (framing || frameTimer || !canFrame()) return;
  frameTimer = setTimeout(async () => {
    frameTimer = null;
    if (!canFrame()) return;
    framing = true;
    // keep an even beat; after falling behind, start again from now
    nextAt = Math.max(nextAt, Date.now() - 500 / fps) + 1000 / fps;
    try {
      const port = active;
      const data = await grab(port);
      if (data && port === active && canFrame()) {
        fresh = false;
        obey(await post('/frame', 'image/jpeg', Uint8Array.from(atob(data), c => c.charCodeAt(0))));
      }
    } catch {
      // the tab closed under us
    }
    framing = false;
    pump();
  }, Math.max(0, nextAt - Date.now()));
}

// Once a second ask every video tab how it is. Their answers also keep this worker awake.
// While the agent is not there (we wait 15 s at most) nothing would come of it.
function heartbeat() {
  if (tabs.size && !beat) {
    beat = setInterval(() => {
      if (Date.now() < retryAt) return;
      for (const port of tabs.keys()) {
        try { port.postMessage({ type: 'ping' }); } catch { tabs.delete(port); }
      }
    }, 1000);
  } else if (!tabs.size && beat) {
    clearInterval(beat);
    beat = null;
  }
}

chrome.runtime.onConnect.addListener(port => {
  if (port.name !== 'video') return;
  let open = true;
  port.onMessage.addListener(async msg => {
    await ready;
    if (!open) return;                                  // closed while we were starting
    if (msg.type === 'frame') { grabDone?.(port, msg); return; }
    const old = tabs.get(port);
    tabs.set(port, { state: msg.state, since: msg.since });
    heartbeat();
    const before = active;
    choose();
    if (port === active || before !== active || !old) report();
    pump();
  });
  port.onDisconnect.addListener(() => {
    open = false;
    tabs.delete(port);
    heartbeat();
    report();
  });
});

chrome.storage.onChanged.addListener(changes => {
  if (!changes.enabled) return;
  enabled = changes.enabled.newValue;
  fresh = true;
  report();
});

function status() {
  const tab = enabled && active ? tabs.get(active) : null;
  return {
    enabled,
    connected,
    want,
    video: tab ? { ...tab.state } : null,
  };
}

chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (msg.type !== 'status') return;
  ready.then(async () => {
    // With no video nothing is being sent, so ask the agent whether it is there.
    if (!active || !enabled) await post('/state', 'application/json', '{"gone":true}');
    reply(status());
  });
  return true;
});
