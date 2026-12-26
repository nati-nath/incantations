// ===========================================================================
// APP. Tabs, the Today tab (incantation, today's routine, browse by area), the
// Exercises tab (every move and routine, search and filters) and the sheets
// that open from them. Loaded last: it calls into every module above.
// ===========================================================================
const App = (() => {
  const $ = id => document.getElementById(id);
  const fmt = s => Math.floor(s / 60) + ':' + String(Math.round(s % 60)).padStart(2, '0');
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };

  // ---- tabs ----
  // The app always opens on Today. The tab is still remembered for a reload
  // inside the same visit (sessionStorage), never across launches.
  const TABS = ['today', 'exercises', 'breathing', 'history'];
  function showTab(name) {
    const leavingBreathing = $('tab-breathing').classList.contains('active') && name !== 'breathing';
    if (leavingBreathing) Breath.endSession();
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
    document.querySelectorAll('#tabbar button').forEach(b => b.classList.toggle('active', b.id === 'tab-btn-' + name));
    try { sessionStorage.setItem('ritual.tab', name); } catch (e) { /* fine */ }
    if (name === 'breathing') Breath.boot();
    if (name === 'history') History.render();
    if (name === 'today') renderToday();
    if (name === 'exercises') renderExercises();
  }

  // ---- Today ----
  function greeting() {
    const h = new Date().getHours();
    return h < 5 ? 'Good night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  }

  function renderToday() {
    $('today-greeting').textContent = greeting();
    const s = History.overallStreak();
    $('today-streak').textContent = s ? s + (s === 1 ? ' day' : ' days') : '0 days';
    $('today-streak').classList.toggle('lit', History.doneToday());

    const dots = $('today-week');
    dots.innerHTML = '';
    History.weekDots().forEach(d => {
      const w = el('div', 'wk');
      w.appendChild(el('span', 'l', new Date(d.key + 'T12:00').toLocaleDateString('en-GB', { weekday: 'narrow' })));
      const dot = el('span', 'dot' + (d.done ? ' done' : '') + (d.today ? ' today' : '') + (d.future ? ' future' : ''), d.done ? '✓' : '');
      w.appendChild(dot);
      dots.appendChild(w);
    });

    if (!Library.exercises().length) return;
    const r = Library.todays();
    $('today-routine-name').textContent = r.name;
    $('today-routine-meta').textContent = Library.minutesOf(r) + ' min · ' + r.steps.length + ' moves';
    $('today-routine-status').textContent = History.doneToday() ? 'Done today · one more?' : 'Today';
    $('today-routine-thumb').src = r.steps[0].ex.thumb;
    $('today-start').onclick = () => play(r);
    $('today-change').onclick = () => { showTab('exercises'); setTimeout(() => $('ex-routines').scrollIntoView({ block: 'start' }), 50); };

    const grid = $('today-areas');
    if (grid.childElementCount) return;
    Library.AREAS.forEach(a => {
      const list = Library.forArea(a.id);
      if (!list.length) return;
      const b = el('button', 'area-tile');
      const img = el('img'); img.src = (list.find(e => e.area === a.id) || list[0]).thumb; img.alt = ''; img.loading = 'lazy';
      b.append(img, el('span', 'nm', a.name), el('span', 'ct', list.length + ' moves'));
      b.addEventListener('click', () => openArea(a.id));
      grid.appendChild(b);
    });
  }

  // ---- Exercises tab ----
  const filter = { q: '', area: 'all', quick: new Set() };
  const QUICK = [
    { id: 'none',   label: 'No equipment', test: e => e.equipment === 'none' },
    { id: 'nofloor', label: 'No floor',    test: e => e.position !== 'floor' },
    { id: 'gentle', label: 'Gentle',       test: e => e.level === 'easy' },
    { id: 'mine',   label: 'In my routine', test: e => Library.isMine(e.id) },
  ];

  function matches(e) {
    if (filter.area !== 'all' && !(e.area === filter.area || (e.also || []).includes(filter.area))) return false;
    for (const q of QUICK) if (filter.quick.has(q.id) && !q.test(e)) return false;
    if (filter.q) {
      const hay = (e.name + ' ' + Library.areaName(e.area) + ' ' + (e.also || []).map(Library.areaName).join(' ') + ' ' + (e.cue || '')).toLowerCase();
      if (!filter.q.toLowerCase().split(/\s+/).every(w => hay.includes(w))) return false;
    }
    return true;
  }

  function exerciseRow(e) {
    const row = el('button', 'ex-row');
    const img = el('img'); img.src = e.thumb; img.alt = ''; img.loading = 'lazy';
    const txt = el('span', 'tx');
    txt.appendChild(el('span', 'nm', e.name));
    const meta = fmt(e.seconds) + (e.per_side ? ' · each side' : '') + ' · ' + Library.areaName(e.area) + ' · ' + (e.level === 'easy' ? 'Easy' : 'Medium');
    txt.appendChild(el('span', 'mt', meta));
    row.append(img, txt, el('span', 'chev', Library.isMine(e.id) ? '★' : '›'));
    row.addEventListener('click', () => openDetail(e));
    return row;
  }

  function routineRow(r) {
    const row = el('div', 'rt-row');
    const img = el('img'); img.src = r.steps[0].ex.thumb; img.alt = ''; img.loading = 'lazy';
    const txt = el('button', 'tx');
    txt.appendChild(el('span', 'nm', r.name));
    txt.appendChild(el('span', 'mt', Library.minutesOf(r) + ' min · ' + r.steps.length + ' moves' + (r.blurb ? ' · ' + r.blurb : '')));
    txt.addEventListener('click', () => openRoutine(r));
    const go = el('button', 'go', '▶');
    go.setAttribute('aria-label', 'Start ' + r.name);
    go.addEventListener('click', () => play(r));
    row.append(img, txt, go);
    return row;
  }

  function renderChips() {
    const wrap = $('ex-areas');
    wrap.innerHTML = '';
    [{ id: 'all', name: 'All' }, ...Library.AREAS].forEach(a => {
      if (a.id !== 'all' && !Library.forArea(a.id).length) return;
      const b = el('button', 'chip' + (filter.area === a.id ? ' active' : ''), a.name);
      b.addEventListener('click', () => { filter.area = a.id; renderExercises(); });
      wrap.appendChild(b);
    });
    const qw = $('ex-quick');
    qw.innerHTML = '';
    QUICK.forEach(q => {
      const b = el('button', 'chip small' + (filter.quick.has(q.id) ? ' active' : ''), q.label);
      b.addEventListener('click', () => { filter.quick.has(q.id) ? filter.quick.delete(q.id) : filter.quick.add(q.id); renderExercises(); });
      qw.appendChild(b);
    });
  }

  function renderExercises() {
    if (!Library.exercises().length) return;
    renderChips();
    const rl = $('ex-routines');
    rl.innerHTML = '';
    Library.allRoutines().forEach(r => rl.appendChild(routineRow(r)));
    if (!Library.myRoutine()) rl.appendChild(el('p', 'hint', 'Build your own: open any move below and tap "+ My routine".'));

    const list = Library.exercises().filter(matches);
    $('ex-count').textContent = list.length + (list.length === 1 ? ' move' : ' moves');
    const box = $('ex-list');
    box.innerHTML = '';
    list.forEach(e => box.appendChild(exerciseRow(e)));
    if (!list.length) box.appendChild(el('p', 'hint', 'No move matches. Clear a filter.'));
    $('ex-start-filtered').disabled = !list.length;
    $('ex-start-filtered').textContent = '▶ Start these ' + list.length;
    $('ex-start-filtered').onclick = () => play({
      id: 'filtered', name: filter.area === 'all' ? 'Mixed moves' : Library.areaName(filter.area), bucket: 'stretch', rest: 5, remember: false,
      steps: list.filter(e => !e.id.startsWith('tai-chi-') || filter.area === 'tai-chi').map(e => Library.stepFor(e)),
    });
  }

  // ---- sheets ----
  function openSheet(id) { $(id).classList.add('open'); }
  function closeSheets() { document.querySelectorAll('.sheet.open').forEach(s => s.classList.remove('open')); }

  function openArea(area) {
    const r = Library.areaRoutine(area);
    $('area-title').textContent = Library.areaName(area);
    $('area-meta').textContent = Library.minutesOf(r) + ' min · ' + r.steps.length + ' moves';
    $('area-start').textContent = '▶ Start all · ' + Library.minutesOf(r) + ' min';
    $('area-start').onclick = () => { closeSheets(); play(r); };
    const lens = $('area-lengths');
    lens.innerHTML = '';
    if (area !== 'tai-chi') {
      [5, 10].forEach(m => {
        const rr = Library.areaRoutine(area, m);
        if (rr.steps.length < 2 || Library.minutesOf(rr) >= Library.minutesOf(r)) return;
        const b = el('button', 'ghost', m + ' min · ' + rr.steps.length + ' moves');
        b.addEventListener('click', () => { closeSheets(); play(rr); });
        lens.appendChild(b);
      });
    }
    const box = $('area-list');
    box.innerHTML = '';
    const seen = new Set();
    r.steps.forEach(s => { if (!seen.has(s.ex.id)) { seen.add(s.ex.id); box.appendChild(exerciseRow(s.ex)); } });
    const extra = Library.forArea(area).filter(e => !seen.has(e.id));
    if (extra.length) {
      box.appendChild(el('h3', 'sub', 'Also works this area'));
      extra.forEach(e => box.appendChild(exerciseRow(e)));
    }
    openSheet('sheet-area');
  }

  function openRoutine(r) {
    $('area-lengths').innerHTML = '';
    $('area-start').textContent = '▶ Start · ' + Library.minutesOf(r) + ' min';
    $('area-title').textContent = r.name;
    $('area-meta').textContent = Library.minutesOf(r) + ' min · ' + r.steps.length + ' moves' + (r.rest ? ' · ' + r.rest + ' s rest between' : '');
    $('area-start').onclick = () => { closeSheets(); play(r); };
    const box = $('area-list');
    box.innerHTML = '';
    r.steps.forEach((s, i) => {
      const row = exerciseRow(s.ex);
      row.querySelector('.nm').textContent = (i + 1) + '. ' + s.name;
      if (r.id === 'mine') {
        const ctl = el('span', 'reorder');
        const up = el('button', 'quiet', '↑'), dn = el('button', 'quiet', '↓'), rm = el('button', 'quiet', '✕');
        up.onclick = ev => { ev.stopPropagation(); Library.moveMine(s.ex.id, -1); openRoutine(Library.myRoutine()); renderExercises(); };
        dn.onclick = ev => { ev.stopPropagation(); Library.moveMine(s.ex.id, 1); openRoutine(Library.myRoutine()); renderExercises(); };
        rm.onclick = ev => { ev.stopPropagation(); Library.toggleMine(s.ex.id); const m = Library.myRoutine(); renderExercises(); m ? openRoutine(m) : closeSheets(); };
        ctl.append(up, dn, rm);
        row.replaceChild(ctl, row.querySelector('.chev'));
      }
      box.appendChild(row);
    });
    openSheet('sheet-area');
  }

  function openDetail(e) {
    $('det-photo').src = e.image;
    $('det-photo').alt = e.name;
    $('det-name').textContent = e.name;
    $('det-meta').textContent = fmt(e.seconds) + (e.per_side ? ' each side' : '') + ' · ' + Library.areaName(e.area) +
      ((e.also || []).length ? ' + ' + e.also.map(Library.areaName).join(', ') : '') + ' · ' + e.position + ' · ' + (e.equipment === 'none' ? 'no equipment' : e.equipment);
    $('det-cue').textContent = e.cue || '';
    $('det-caution').textContent = e.caution ? '⚠ ' + e.caution : '';
    const src = $('det-sources');
    src.innerHTML = '';
    (e.sources || []).slice(0, 3).forEach(u => {
      const a = el('a', null, (() => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (x) { return u; } })());
      a.href = u; a.target = '_blank'; a.rel = 'noopener';
      src.appendChild(a);
    });
    $('det-start').onclick = () => { closeSheets(); play(Library.single(e)); };
    const mine = $('det-mine');
    const paint = () => { mine.textContent = Library.isMine(e.id) ? '✓ In my routine' : '+ My routine'; mine.classList.toggle('on', Library.isMine(e.id)); };
    paint();
    mine.onclick = () => { Library.toggleMine(e.id); paint(); renderExercises(); };
    openSheet('sheet-detail');
  }

  function play(r) {
    closeSheets();
    Player.open(r, () => { renderToday(); if ($('tab-history').classList.contains('active')) History.render(); });
  }

  function boot() {
    Store.persist();
    Player.wire();
    Backup.wire();
    TABS.forEach(t => $('tab-btn-' + t).addEventListener('click', () => showTab(t)));
    document.querySelectorAll('.sheet .close, .sheet .scrim').forEach(b => b.addEventListener('click', closeSheets));
    $('ex-search').addEventListener('input', ev => { filter.q = ev.target.value.trim(); renderExercises(); });

    let start = 'today';
    try { const t = sessionStorage.getItem('ritual.tab'); if (TABS.includes(t)) start = t; } catch (e) { /* fine */ }
    showTab(start);
    Library.load().then(() => { renderToday(); renderExercises(); document.body.classList.add('ready'); })
      .catch(err => { $('today-routine-name').textContent = 'Could not load the exercises'; $('today-routine-meta').textContent = err.message; });

    // Updates arrive by themselves: the service worker always asks the network
    // first, and only falls back to its copy when offline. No need to re-add the icon.
    if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
      navigator.serviceWorker.register('sw.js').catch(() => { /* offline support is optional */ });
    }
  }

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState !== 'visible' && $('tab-breathing').classList.contains('active')) Breath.endSession();
    if (document.visibilityState === 'visible' && $('tab-today').classList.contains('active')) renderToday();
  });
  window.addEventListener('beforeunload', () => {
    if ($('tab-breathing').classList.contains('active')) Breath.endSession();
  });

  return { boot, showTab, openArea, openDetail, play };
})();

App.boot();
