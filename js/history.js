// ===========================================================================
// HISTORY. One entry per calendar day per activity, keyed by local date
// ('en-CA' => YYYY-MM-DD), so the record never grows heavier no matter how
// long the app gets used — a day that happens twice just bumps its counts.
//
// The storage key and shape are the same as version 1 of the app on purpose:
// the history already on the phone is read as it is, and nothing is renamed.
// Version 2 only adds a 'stretch' bucket (any routine that is not tai chi or
// posture) and a separate, capped list of sessions for the "Recent" list.
// ===========================================================================
const History = (() => {
  const KEY = 'ritual.history.v1';
  const SESSIONS_KEY = 'ritual.sessions.v1';
  const MAX_SESSIONS = 1500;
  const BUCKETS = ['tai-chi', 'posture', 'stretch', 'breathing'];
  const empty = () => ({ 'tai-chi': {}, posture: {}, stretch: {}, breathing: {} });
  let data = empty();

  function load() {
    try { data = Object.assign(empty(), JSON.parse(localStorage.getItem(KEY)) || {}); }
    catch (e) { data = empty(); }
    if (data.gym) splitGym();
  }

  // Before tai chi and posture were tracked apart, both went into one 'gym'
  // bucket. Only finished routines were ever logged, at their full length
  // (tai chi 15 min, posture 9), so each day's sessions and minutes give back
  // exactly how many of each it held. Anything that doesn't fit counts as tai chi.
  function splitGym() {
    Object.entries(data.gym).forEach(([day, v]) => {
      let posture = (15 * v.sessions - v.minutes) / 6;
      if (!Number.isInteger(posture) || posture < 0 || posture > v.sessions) posture = 0;
      const add = (bucket, sessions, minutes) => {
        if (!sessions) return;
        const cur = bucket[day] || { sessions: 0, minutes: 0 };
        bucket[day] = { sessions: cur.sessions + sessions, minutes: +(cur.minutes + minutes).toFixed(1) };
      };
      add(data.posture, posture, posture * 9);
      add(data['tai-chi'], v.sessions - posture, v.minutes - posture * 9);
    });
    delete data.gym;
    save();
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { /* private mode */ } }

  function loadSessions() {
    try { const s = JSON.parse(localStorage.getItem(SESSIONS_KEY)); return Array.isArray(s) ? s : []; }
    catch (e) { return []; }
  }
  function saveSessions(list) {
    try { localStorage.setItem(SESSIONS_KEY, JSON.stringify(list.slice(-MAX_SESSIONS))); } catch (e) { /* private mode */ }
  }

  const dayKey = d => (d || new Date()).toLocaleDateString('en-CA');

  function bump(bucket, minutes) {
    const k = dayKey();
    const cur = bucket[k] || { sessions: 0, minutes: 0 };
    bucket[k] = { sessions: cur.sessions + 1, minutes: +(cur.minutes + minutes).toFixed(1) };
  }

  function addSession(entry) {
    const list = loadSessions();
    list.push(Object.assign({ at: new Date().toISOString(), day: dayKey() }, entry));
    saveSessions(list);
  }

  // routine: the bucket ('tai-chi', 'posture' or 'stretch'). detail: {name, moves} for the Recent list.
  function logGym(routine, minutes, detail) {
    load();
    const bucket = BUCKETS.includes(routine) && routine !== 'breathing' ? routine : 'stretch';
    bump(data[bucket], minutes);
    save();
    addSession(Object.assign({ bucket, minutes }, detail || {}));
  }
  function logBreathing(seconds) {
    load();
    bump(data.breathing, seconds / 60);
    save();
    addSession({ bucket: 'breathing', name: 'Breathing', minutes: +(seconds / 60).toFixed(1) });
  }

  // Any activity on that day: what the Today tab's week dots and streak use.
  function anyOn(key) { return BUCKETS.some(b => data[b] && data[b][key]); }
  const anyBucket = () => { load(); const u = {}; BUCKETS.forEach(b => Object.assign(u, data[b] || {})); return u; };

  function streak(bucket) {
    let n = 0;
    const d = new Date();
    // today not done yet does not break the streak: count from yesterday in that case
    if (!bucket[dayKey(d)]) d.setDate(d.getDate() - 1);
    while (bucket[dayKey(d)]) { n++; d.setDate(d.getDate() - 1); }
    return n;
  }

  function weekCount(bucket) {
    let n = 0;
    for (let i = 0; i < 7; i++) {
      const d = new Date(); d.setDate(d.getDate() - i);
      if (bucket[dayKey(d)]) n++;
    }
    return n;
  }

  // The month currently shown in the calendar. Starts on today's month;
  // Prev/Next below only move within it, never past the current month.
  const viewDate = new Date();
  viewDate.setDate(1);

  // the bucket's day keys that fall in the month on screen
  const monthDays = bucket => Object.keys(bucket).filter(k => k.startsWith(dayKey(viewDate).slice(0, 8)));

  // Sessions and minutes for the month on screen only, so going back a month
  // shows that month's recap.
  function totals(bucket) {
    return monthDays(bucket).map(k => bucket[k]).reduce(
      (acc, v) => ({ sessions: acc.sessions + v.sessions, minutes: acc.minutes + v.minutes }),
      { sessions: 0, minutes: 0 }
    );
  }

  function isCurrentMonth() {
    const now = new Date();
    return viewDate.getFullYear() === now.getFullYear() && viewDate.getMonth() === now.getMonth();
  }

  function renderNav() {
    document.getElementById('hist-month-label').textContent =
      viewDate.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' });
    document.getElementById('hist-next').disabled = isCurrentMonth();
  }

  function renderCalendar(gridEl, bucket, levelClass) {
    gridEl.innerHTML = '';
    const year = viewDate.getFullYear();
    const month = viewDate.getMonth();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const leadIn = new Date(year, month, 1).getDay(); // pad so day 1 lands on its real weekday
    const today = dayKey();
    for (let i = 0; i < leadIn; i++) {
      const pad = document.createElement('div');
      pad.className = 'cal-cell empty';
      gridEl.appendChild(pad);
    }
    for (let d = 1; d <= daysInMonth; d++) {
      const key = dayKey(new Date(year, month, d));
      const entry = bucket[key];
      const cell = document.createElement('div');
      cell.className = 'cal-cell';
      if (key === today) cell.classList.add('today');
      if (entry) {
        cell.classList.add(levelClass + (entry.sessions > 1 || entry.minutes >= 10 ? '-2' : '-1'));
        cell.title = key + ' · ' + entry.sessions + (entry.sessions === 1 ? ' session' : ' sessions');
      } else {
        cell.title = key;
      }
      cell.textContent = d;
      gridEl.appendChild(cell);
    }
  }

  const fmtMinutes = m => Math.round(m * 10) / 10;

  // A past month has no "this week", so its first box counts the days practised
  // that month instead. The streak is about today, so it only shows on the current month.
  function renderStats(prefix, bucket) {
    const t = totals(bucket);
    const s = isCurrentMonth() ? streak(bucket) : 0;
    document.getElementById('hist-' + prefix + '-streak').textContent = s ? s + '-day streak' : '';
    document.getElementById('hist-' + prefix + '-week').textContent = isCurrentMonth() ? weekCount(bucket) : monthDays(bucket).length;
    document.getElementById('hist-' + prefix + '-week-label').textContent = isCurrentMonth() ? 'This week' : 'Days';
    document.getElementById('hist-' + prefix + '-total').textContent = t.sessions;
    document.getElementById('hist-' + prefix + '-minutes').textContent = fmtMinutes(t.minutes);
  }

  function renderRecent() {
    const el = document.getElementById('hist-recent');
    if (!el) return;
    const list = loadSessions().slice(-8).reverse();
    el.innerHTML = '';
    if (!list.length) { el.innerHTML = '<div class="empty">Nothing logged yet on this version.</div>'; return; }
    list.forEach(s => {
      const row = document.createElement('div');
      row.className = 'recent-row';
      const when = new Date(s.at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
      const moves = s.moves ? ' · ' + s.moves + ' moves' : '';
      row.innerHTML = '<span class="d"></span><span class="n"></span><span class="m"></span>';
      row.children[0].textContent = when;
      row.children[1].textContent = s.name || s.bucket;
      row.children[2].textContent = fmtMinutes(s.minutes) + ' min' + moves;
      el.appendChild(row);
    });
  }

  function render() {
    load();
    renderNav();
    renderStats('taichi', data['tai-chi']);
    renderStats('posture', data.posture);
    renderStats('stretch', data.stretch);
    renderStats('breath', data.breathing);
    renderCalendar(document.getElementById('hist-taichi-grid'), data['tai-chi'], 'taichi');
    renderCalendar(document.getElementById('hist-posture-grid'), data.posture, 'posture');
    renderCalendar(document.getElementById('hist-stretch-grid'), data.stretch, 'stretch');
    renderCalendar(document.getElementById('hist-breath-grid'), data.breathing, 'breath');
    renderRecent();
    if (typeof Backup !== 'undefined') Backup.renderStatus();
  }

  document.getElementById('hist-prev').addEventListener('click', () => {
    viewDate.setMonth(viewDate.getMonth() - 1);
    render();
  });
  document.getElementById('hist-next').addEventListener('click', () => {
    if (isCurrentMonth()) return;
    viewDate.setMonth(viewDate.getMonth() + 1);
    render();
  });

  // ---- for the Today tab ----
  function overallStreak() { return streak(anyBucket()); }
  function weekDots() {
    // Sunday-first week containing today, as in the calendars
    load();
    const now = new Date();
    const start = new Date(now); start.setDate(now.getDate() - now.getDay());
    return Array.from({ length: 7 }, (_, i) => {
      const d = new Date(start); d.setDate(start.getDate() + i);
      const k = dayKey(d);
      return { key: k, done: anyOn(k), today: k === dayKey(now), future: d > now && k !== dayKey(now) };
    });
  }
  function doneToday() { load(); return anyOn(dayKey()); }

  // ---- for backups: merge keeps the larger count per day, so restoring twice never doubles ----
  function mergeHistory(incoming) {
    load();
    const src = Object.assign(empty(), incoming || {});
    if (src.gym) { const keep = data; data = src; splitGym(); const split = data; data = keep; Object.assign(src, split); }
    BUCKETS.forEach(b => {
      Object.entries(src[b] || {}).forEach(([day, v]) => {
        const cur = data[b][day];
        if (!cur || v.sessions > cur.sessions || (v.sessions === cur.sessions && v.minutes > cur.minutes)) data[b][day] = v;
      });
    });
    save();
  }
  function mergeSessions(incoming) {
    if (!Array.isArray(incoming)) return;
    const list = loadSessions();
    const seen = new Set(list.map(s => s.at + '|' + s.bucket));
    incoming.forEach(s => { if (s && s.at && !seen.has(s.at + '|' + s.bucket)) list.push(s); });
    list.sort((a, b) => (a.at < b.at ? -1 : 1));
    saveSessions(list);
  }

  return { logGym, logBreathing, render, overallStreak, weekDots, doneToday, mergeHistory, mergeSessions, KEY, SESSIONS_KEY };
})();
