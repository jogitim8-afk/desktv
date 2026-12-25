const box = document.getElementById('enabled');
const connection = document.getElementById('connection');
const sending = document.getElementById('sending');

chrome.storage.local.get({ enabled: true }).then(v => { box.checked = v.enabled; });
box.addEventListener('change', () => chrome.storage.local.set({ enabled: box.checked }));

function words(s) {
  const v = s.video;
  if (!s.enabled) return 'Switched off. Nothing is being sent.';
  if (!v) return 'No video open.';
  if (!s.connected) return `Waiting to send "${v.title}".`;
  if (v.protected) return `"${v.title}" is copy-protected: sending the title and time, no picture.`;
  if (!v.playing) return `"${v.title}" is paused.`;
  if (s.want) return `Sending the picture of "${v.title}".`;
  return `Sending the title and time of "${v.title}".`;
}

async function refresh() {
  const s = await chrome.runtime.sendMessage({ type: 'status' });
  connection.className = s.connected ? 'ok' : '';
  connection.lastChild.textContent = s.connected ? 'Connected to the desk screen' : 'Not connected: is Desk TV running?';
  sending.textContent = words(s);
  setTimeout(refresh, 1000);
}
refresh();
