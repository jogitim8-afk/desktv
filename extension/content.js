// Finds the video being watched and answers the service worker about it.
// The worker paces everything: its timers are not slowed down in hidden tabs.
(() => {
  const MAX_W = 426, MAX_H = 240, QUALITY = 0.75;
  const MIN_W = 200, MIN_H = 110;                 // smaller ones are thumbnails
  const PREVIEWS = 'ytd-video-preview, #video-preview, #inline-preview-player';
  const EVENTS = ['play', 'playing', 'pause', 'seeked', 'ended', 'emptied', 'loadeddata', 'durationchange'];

  let video = null;
  let port = null;
  let since = 0;            // when it started playing: the newest tab wins
  let pausedAt = 0;
  let sentStill = '';       // the paused picture already sent
  let enabled = false;      // the switch in the popup
  let searched = [], searchAt = 0;
  const canvas = document.createElement('canvas');   // never added to the page
  const probe = new OffscreenCanvas(32, 18);

  const playing = v => !v.paused && !v.ended && v.readyState > 2;

  function allVideos() {
    const found = [...document.querySelectorAll('video')];
    if (found.length) return found;
    // Looking through a whole page is slow: at most every 3 s, and for 1 % of the time.
    const begun = performance.now();
    if (begun < searchAt) return searched.filter(v => v.isConnected);
    const walk = root => {                        // some players hide in a shadow root
      for (const el of root.querySelectorAll('*')) {
        if (!el.shadowRoot) continue;
        found.push(...el.shadowRoot.querySelectorAll('video'));
        walk(el.shadowRoot);
      }
    };
    walk(document);
    const now = performance.now();
    searchAt = now + Math.max(3000, (now - begun) * 100);
    searched = found;
    return found;
  }

  function findVideo() {
    let best = null, bestScore = null;
    for (const v of allVideos()) {
      const r = v.getBoundingClientRect();
      if (r.width < MIN_W || r.height < MIN_H || !v.videoWidth || v.closest(PREVIEWS)) continue;
      const style = getComputedStyle(v);
      if (style.visibility === 'hidden' || style.opacity === '0') continue;
      const seenW = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0));
      const seenH = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
      const score = [playing(v) ? 1 : 0, seenW * seenH, r.width * r.height, v === video ? 1 : 0];
      const i = bestScore ? score.findIndex((s, k) => s !== bestScore[k]) : 0;
      if (!bestScore || (i >= 0 && score[i] > bestScore[i])) { best = v; bestScore = score; }
    }
    return best;
  }

  // What Netflix plays: from netflix.js, or else from the player's controls. Those come and
  // go, so the last names seen are kept for as long as the same video is open.
  let seen = { path: '', show: '', episode: '' };
  function netflixNames() {
    if (seen.path !== location.pathname) seen = { path: location.pathname, show: '', episode: '' };
    try {
      const data = JSON.parse(document.documentElement.dataset.desktv);
      if (location.pathname.match(/\d+/)?.[0] === data.id) return Object.assign(seen, data);
    } catch { /* not there */ }
    const box = document.querySelector('[data-uia="video-title"]');
    if (box) {
      const parts = (box.children.length ? [...box.children] : [box])
        .map(el => el.textContent.trim()).filter(Boolean);
      if (parts.length) { seen.show = parts[0]; seen.episode = parts.slice(1).join(' · '); }
    }
    return seen;
  }

  function names() {
    if (site() === 'Netflix') {
      const { show, episode } = netflixNames();
      return { title: show || pageTitle(), episode };
    }
    return { title: pageTitle(), episode: '' };
  }

  function pageTitle() {
    return document.title.replace(/^\(\d+\+?\)\s*/, '').replace(/\s+-\s+YouTube$/, '');
  }

  function site() {
    const names = { youtube: 'YouTube', netflix: 'Netflix', twitch: 'Twitch', vimeo: 'Vimeo',
                    disneyplus: 'Disney+', primevideo: 'Prime Video' };
    const parts = location.hostname.split('.');
    return names[parts[parts.length - 2]] || location.hostname;
  }

  // Copy protection gives a black picture or an error. Only asked when the video has
  // media keys, so an ordinary dark scene never counts.
  function isProtected(v) {
    if (!v.mediaKeys || v.readyState < 2) return false;
    try {
      const g = probe.getContext('2d', { willReadFrequently: true });
      g.clearRect(0, 0, probe.width, probe.height);
      g.drawImage(v, 0, 0, probe.width, probe.height);
      const px = g.getImageData(0, 0, probe.width, probe.height).data;
      for (let i = 0; i < px.length; i += 4) {
        if (px[i] > 8 || px[i + 1] > 8 || px[i + 2] > 8) return false;
      }
      return true;
    } catch {
      return true;
    }
  }

  function connect() {
    if (port) return;
    port = chrome.runtime.connect({ name: 'video' });
    port.onMessage.addListener(onMessage);
    port.onDisconnect.addListener(() => {       // the worker was restarted
      port = null;
      sentStill = '';
      setTimeout(update, 200);
    });
  }

  function update() {
    if (!chrome.runtime?.id) {                  // extension reloaded or removed
      clearInterval(timer);
      return;
    }
    const next = enabled ? findVideo() : null;
    if (next !== video) { video = next; sentStill = ''; }
    if (!video) {
      if (port) { port.disconnect(); port = null; }
      since = pausedAt = 0;
      return;
    }
    const now = Date.now();
    if (playing(video)) {
      // a short stop (seek, buffering, an ad starting) is not a new start
      if (!since || (pausedAt && now - pausedAt > 2000)) since = now;
      pausedAt = 0;
    } else if (!pausedAt) {
      pausedAt = now;
    }
    connect();
    port.postMessage({
      type: 'state',
      since,
      state: {
        playing: !video.paused && !video.ended,
        ...names(),
        site: site(),
        pos: Math.round(video.currentTime * 10) / 10,
        dur: Number.isFinite(video.duration) ? Math.round(video.duration * 10) / 10 : 0,
        protected: isProtected(video),
      },
    });
  }

  // When visible and playing, take the picture as a new frame is shown.
  function nextFrame(v) {
    if (document.hidden || v.paused || !v.requestVideoFrameCallback) return Promise.resolve();
    return new Promise(done => {
      const give = setTimeout(done, 100);
      v.requestVideoFrameCallback(() => { clearTimeout(give); done(); });
    });
  }

  // A port cannot carry a Blob, so the JPEG crosses as base64 text (about 10-40 kB).
  async function grab(fresh) {
    const v = video;
    if (!v) return null;
    await nextFrame(v);
    if (v.readyState < 2 || v.seeking || isProtected(v)) return null;
    const still = v.paused || v.ended ? `${v.currentSrc} ${v.currentTime}` : '';
    if (still && still === sentStill && !fresh) return null;
    try {
      const scale = Math.min(1, MAX_W / v.videoWidth, MAX_H / v.videoHeight);
      canvas.width = Math.max(1, Math.floor(v.videoWidth * scale));
      canvas.height = Math.max(1, Math.floor(v.videoHeight * scale));
      canvas.getContext('2d').drawImage(v, 0, 0, canvas.width, canvas.height);
      // Not convertToBlob: it waits for idle time, which in a hidden tab can take a second.
      const url = canvas.toDataURL('image/jpeg', QUALITY);
      sentStill = still;
      return url.slice(url.indexOf(',') + 1);
    } catch {
      return null;                              // the browser won't give this picture
    }
  }

  function command(cmd) {
    const v = video;
    if (!v) return;
    if (cmd === 'playpause') {
      if (v.paused) v.play().catch(() => {});
      else v.pause();
    } else if ((cmd === 'back' || cmd === 'forward') && site() !== 'Netflix') {
      // setting currentTime breaks Netflix's player
      const t = v.currentTime + (cmd === 'back' ? -10 : 10);
      v.currentTime = Math.max(0, Number.isFinite(v.duration) ? Math.min(t, v.duration) : t);
    }
  }

  async function onMessage(msg) {
    if (msg.type === 'ping') update();
    else if (msg.type === 'cmd') command(msg.cmd);
    else if (msg.type === 'grab') {
      const data = await grab(msg.fresh);
      port?.postMessage({ type: 'frame', id: msg.id, data });
    }
  }

  // media events don't bubble, so listen on the way down
  for (const name of EVENTS) document.addEventListener(name, update, true);
  addEventListener('pagehide', () => { if (port) { port.disconnect(); port = null; } });
  const timer = setInterval(() => { if (enabled && !port) update(); }, 1000);
  chrome.storage.local.get({ enabled: true }).then(v => { enabled = v.enabled; update(); });
  chrome.storage.onChanged.addListener(changes => {
    if (changes.enabled) { enabled = changes.enabled.newValue; update(); }
  });
})();
