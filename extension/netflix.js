// Netflix's tab is only called "Netflix". The player knows what is playing, but its data is
// out of reach for content.js, so this runs in the page and leaves the names on <html>.
// Everything here is Netflix's own business and may change: then content.js reads the
// title in the player's controls instead.
(() => {
  function playingNow(id) {
    const all = window.netflix?.appContext?.state?.playerApp?.getState?.()?.videoPlayer?.videoMetadata ?? {};
    for (const entry of [all[id], ...Object.values(all)]) {
      const video = entry?._metadata?.video ?? entry?._video ?? entry?.video;
      if (!video?.title) continue;
      if (video.type !== 'show') {
        if (String(video.id) === id) return { show: video.title, episode: '' };
        continue;
      }
      for (const season of video.seasons ?? []) {
        for (const e of season.episodes ?? []) {
          if (String(e.id ?? e.episodeId) === id) {
            return { show: video.title, episode: `S${season.seq} E${e.seq} · ${e.title}` };
          }
        }
      }
    }
    return null;
  }

  function update() {
    const id = location.pathname.match(/^\/watch\/(\d+)/)?.[1];
    let found = null;
    try { found = id && playingNow(id); } catch { /* the player changed */ }
    const root = document.documentElement;
    if (found) root.dataset.desktv = JSON.stringify({ id, ...found });
    else delete root.dataset.desktv;
  }

  setInterval(update, 1000);
  update();
})();
