// ===========================================================================
// STORE + BACKUP.
// Everything the app remembers is in localStorage on this device. That storage
// survives app updates (same address, same keys), but an iPhone deletes it when
// the home screen icon is removed, and Safari and the home screen icon each
// have their own separate copy. So the history tab has a backup: one small JSON
// file (or text) that holds every key below, and a restore that merges it back.
// ===========================================================================
const Store = (() => {
  function get(key, fallback) {
    try { const v = JSON.parse(localStorage.getItem(key)); return v == null ? fallback : v; }
    catch (e) { return fallback; }
  }
  function set(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
  }
  // Ask the browser not to clear this site's storage under pressure. Harmless where unsupported.
  function persist() {
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (e) { /* fine */ }
  }
  return { get, set, persist };
})();

const Backup = (() => {
  // Keys written by any version of the app. Raw strings are kept as they are.
  const KEYS = [
    'ritual.history.v1', 'ritual.sessions.v1', 'incantation.state.v1', 'breath.seconds.v1',
    'app.gym.routine.v1', 'ritual.myroutine.v1', 'ritual.settings.v1', 'ritual.lastbackup.v1',
  ];
  const STAMP = 'ritual.lastbackup.v1';

  function snapshot() {
    const keys = {};
    KEYS.forEach(k => { const v = localStorage.getItem(k); if (v != null) keys[k] = v; });
    return { app: 'ritual', format: 2, exported: new Date().toISOString(), keys };
  }

  function text() { return JSON.stringify(snapshot()); }

  function markDone() { Store.set(STAMP, new Date().toISOString()); renderStatus(); }

  // History and sessions merge (nothing on the device is lost). Votes merge as a union.
  // The other settings are only filled in when this device has none.
  function restore(raw) {
    let parsed;
    try { parsed = typeof raw === 'string' ? JSON.parse(raw.trim()) : raw; } catch (e) { throw new Error('That is not a Ritual backup (not JSON).'); }
    if (!parsed || parsed.app !== 'ritual' || !parsed.keys) throw new Error('That is not a Ritual backup.');
    const k = parsed.keys;
    const json = s => { try { return JSON.parse(s); } catch (e) { return null; } };
    if (k['ritual.history.v1']) History.mergeHistory(json(k['ritual.history.v1']));
    if (k['ritual.sessions.v1']) History.mergeSessions(json(k['ritual.sessions.v1']));
    if (k['incantation.state.v1']) {
      const mine = Store.get('incantation.state.v1', null);
      const theirs = json(k['incantation.state.v1']);
      if (!mine) localStorage.setItem('incantation.state.v1', k['incantation.state.v1']);
      else if (theirs) {
        mine.loved = Array.from(new Set([...(mine.loved || []), ...(theirs.loved || [])]));
        mine.removed = Array.from(new Set([...(mine.removed || []), ...(theirs.removed || [])]));
        Store.set('incantation.state.v1', mine);
      }
    }
    ['breath.seconds.v1', 'app.gym.routine.v1', 'ritual.myroutine.v1', 'ritual.settings.v1'].forEach(key => {
      if (k[key] != null && localStorage.getItem(key) == null) localStorage.setItem(key, k[key]);
    });
    // the Today tab holds the votes in memory: reload them so the counts update at once
    if (typeof state !== 'undefined' && typeof load === 'function') { state = load(); if (all.length) render(state.pos, false); }
    return parsed.exported;
  }

  function fileName() { return 'ritual-backup-' + new Date().toLocaleDateString('en-CA') + '.json'; }

  // On the iPhone the share sheet offers "Save to Files", which keeps the file
  // outside the app, so it survives deleting the icon. Elsewhere it downloads.
  async function saveFile() {
    const body = text();
    const file = new File([body], fileName(), { type: 'application/json' });
    try {
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: 'Ritual backup' });
        markDone();
        return 'shared';
      }
    } catch (e) {
      if (e && e.name === 'AbortError') return 'cancelled';
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(file);
    a.download = fileName();
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    markDone();
    return 'downloaded';
  }

  async function copyText() {
    const body = text();
    try { await navigator.clipboard.writeText(body); markDone(); return true; }
    catch (e) {
      const ta = document.getElementById('backup-text');
      ta.value = body; ta.focus(); ta.setSelectionRange(0, body.length);
      return false;
    }
  }

  function renderStatus() {
    const el = document.getElementById('backup-status');
    if (!el) return;
    const last = Store.get(STAMP, null);
    if (!last) { el.textContent = 'No backup yet'; el.className = 'backup-status old'; return; }
    const days = Math.floor((Date.now() - new Date(last)) / 86400000);
    el.textContent = 'Last backup ' + new Date(last).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) +
      (days > 0 ? ' · ' + days + (days === 1 ? ' day ago' : ' days ago') : ' · today');
    el.className = 'backup-status' + (days > 14 ? ' old' : '');
  }

  function say(msg) {
    const el = document.getElementById('backup-msg');
    el.textContent = msg;
    setTimeout(() => { if (el.textContent === msg) el.textContent = ''; }, 4000);
  }

  function wire() {
    document.getElementById('backup-save').addEventListener('click', async () => {
      const r = await saveFile();
      if (r !== 'cancelled') say(r === 'shared' ? 'Backup saved' : 'Backup downloaded');
    });
    document.getElementById('backup-copy').addEventListener('click', async () => {
      say(await copyText() ? 'Backup copied as text' : 'Selected, tap Copy');
    });
    document.getElementById('backup-file').addEventListener('change', async ev => {
      const f = ev.target.files && ev.target.files[0];
      if (!f) return;
      try { const when = restore(await f.text()); say('Restored backup from ' + new Date(when).toLocaleDateString('en-GB')); History.render(); }
      catch (e) { say(e.message); }
      ev.target.value = '';
    });
    document.getElementById('backup-paste').addEventListener('click', () => {
      const ta = document.getElementById('backup-text');
      if (!ta.value.trim()) { say('Paste a backup into the box first'); ta.focus(); return; }
      try { const when = restore(ta.value); ta.value = ''; say('Restored backup from ' + new Date(when).toLocaleDateString('en-GB')); History.render(); }
      catch (e) { say(e.message); }
    });
  }

  return { snapshot, text, restore, renderStatus, wire };
})();
