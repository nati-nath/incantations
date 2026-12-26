const KEY = 'incantation.state.v1';

const blank = { day: null, pos: 0, loved: [], removed: [] };

function load() {
  try {
    return Object.assign({}, blank, JSON.parse(localStorage.getItem(KEY)) || {});
  } catch (e) {
    return Object.assign({}, blank);
  }
}

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* private mode */ }
}

let state = load();
let all = [];
let view = 0;   // which index is on screen right now

// 'en-CA' formats as YYYY-MM-DD. Local time, so it rolls over at your midnight.
const todayKey = () => new Date().toLocaleDateString('en-CA');

const isRemoved = i => state.removed.includes(all[i].id);
const liveCount = () => all.filter((_, i) => !isRemoved(i)).length;

// Walk forward from `from` to the next line you have not rejected.
function nextLive(from) {
  for (let step = 1; step <= all.length; step++) {
    const i = (from + step) % all.length;
    if (!isRemoved(i)) return i;
  }
  return from;
}

const CATEGORY_LABEL = {
  'incantation':        'Tony Robbins, incantation',
  'primary-question':   'Tony Robbins, his Primary Question',
  'winners-creed':      "The Winner's Creed, Robbins manual, after Napoleon Hill",
  'quote':              'Tony Robbins',
  'event-manual':       null,   // shows the real author instead
  'circulating-online': 'Widely shared, but not traceable to Robbins'
};

function render(i, animate = true) {
  const item = all[i];
  const textEl = document.getElementById('text');
  const attrEl = document.getElementById('attribution');

  const paint = () => {
    view = i;
    textEl.textContent = item.text;
    textEl.classList.toggle('long', item.text.length > 180 || item.text.split('\n').length > 6);
    textEl.classList.remove('fading');

    attrEl.textContent = CATEGORY_LABEL[item.category] || item.attribution;
    attrEl.classList.toggle('unverified', item.category === 'circulating-online');

    document.getElementById('love').classList.toggle('on', state.loved.includes(item.id));
    document.getElementById('back').classList.toggle('show', i !== state.pos);
    refreshCounts();
  };

  if (animate) {
    textEl.classList.add('fading');
    setTimeout(paint, 300);
  } else {
    paint();
  }
}

function refreshCounts() {
  const bits = [];
  if (state.loved.length)   bits.push(state.loved.length + ' loved');
  if (state.removed.length) bits.push(state.removed.length + ' removed');
  bits.push(liveCount() + ' in rotation');
  document.getElementById('open-panel').textContent = bits.join('  ·  ');
}

// ---------------------------------------------------------------------------
// Buttons
// ---------------------------------------------------------------------------
document.getElementById('love').addEventListener('click', () => {
  const id = all[view].id;
  const at = state.loved.indexOf(id);
  if (at === -1) state.loved.push(id); else state.loved.splice(at, 1);
  save();
  document.getElementById('love').classList.toggle('on', state.loved.includes(id));
  refreshCounts();
});

document.getElementById('drop').addEventListener('click', () => {
  if (liveCount() <= 1) return;                      // never empty the rotation
  const id = all[view].id;
  const lovedAt = state.loved.indexOf(id);          // rejecting it also un-loves it
  if (lovedAt !== -1) state.loved.splice(lovedAt, 1);
  if (!state.removed.includes(id)) state.removed.push(id);
  if (view === state.pos) state.pos = nextLive(state.pos);
  if (isRemoved(state.pos)) state.pos = nextLive(state.pos);
  save();
  render(state.pos);
});

document.getElementById('another').addEventListener('click', () => {
  const live = all.map((_, i) => i).filter(i => !isRemoved(i) && i !== view);
  if (!live.length) return;
  render(live[Math.floor(Math.random() * live.length)]);
});

document.getElementById('back').addEventListener('click', () => render(state.pos));

// ---------------------------------------------------------------------------
// Manage panel
// ---------------------------------------------------------------------------
function short(t) { const s = t.replace(/\n/g, ' / '); return s.length > 90 ? s.slice(0, 90) + '…' : s; }

function listInto(el, ids, undoLabel, onUndo) {
  el.innerHTML = '';
  if (!ids.length) {
    const p = document.createElement('div');
    p.className = 'empty';
    p.textContent = 'Nothing yet.';
    el.appendChild(p);
    return;
  }
  ids.forEach(id => {
    const item = all.find(x => x.id === id);
    if (!item) return;
    const row = document.createElement('div');
    row.className = 'item';
    const idEl = document.createElement('b');
    idEl.className = 'id';
    idEl.textContent = id;
    const txt = document.createElement('span');
    txt.textContent = short(item.text);
    const btn = document.createElement('button');
    btn.textContent = undoLabel;
    btn.addEventListener('click', () => { onUndo(id); openPanel(); refreshCounts(); });
    row.append(idEl, txt, btn);
    el.appendChild(row);
  });
}

function exportText() {
  const lines = ['Prune my incantations.json:'];
  lines.push('remove ids: ' + (state.removed.length ? state.removed.join(', ') : '(none)'));
  lines.push('loved ids: '  + (state.loved.length   ? state.loved.join(', ')   : '(none)'));
  return lines.join('\n');
}

function openPanel() {
  document.getElementById('export').value = exportText();
  document.getElementById('removed-head').textContent = 'Removed (' + state.removed.length + ')';
  document.getElementById('loved-head').textContent   = 'Loved (' + state.loved.length + ')';
  listInto(document.getElementById('removed-list'), state.removed, 'Put back', id => {
    state.removed.splice(state.removed.indexOf(id), 1); save();
  });
  listInto(document.getElementById('loved-list'), state.loved, 'Unlove', id => {
    state.loved.splice(state.loved.indexOf(id), 1); save();
  });
  document.getElementById('panel').classList.add('open');
}

document.getElementById('open-panel').addEventListener('click', openPanel);
document.getElementById('close-panel').addEventListener('click', () => {
  document.getElementById('panel').classList.remove('open');
  render(view, false);
});

document.getElementById('copy').addEventListener('click', async () => {
  const ta = document.getElementById('export');
  try {
    await navigator.clipboard.writeText(ta.value);
    document.getElementById('copied').textContent = 'Copied';
  } catch (e) {
    // Older iOS: select the text so you can tap Copy yourself.
    ta.focus(); ta.setSelectionRange(0, ta.value.length);
    document.getElementById('copied').textContent = 'Selected, tap Copy';
  }
  setTimeout(() => { document.getElementById('copied').textContent = ''; }, 2500);
});

document.getElementById('reset').addEventListener('click', () => {
  if (!confirm('Clear every loved and removed vote on this device?')) return;
  state.loved = []; state.removed = []; save();
  openPanel(); render(state.pos, false);
});

// ---------------------------------------------------------------------------
// Boot: load the collection, advance the rotation if it is a new day.
// ---------------------------------------------------------------------------
function stampDate() {
  document.getElementById('date').textContent =
    new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
}

function advanceIfNewDay() {
  const today = todayKey();
  if (state.day === null) {
    state.day = today;                    // very first run: start at the top of the file
  } else if (state.day !== today) {
    state.pos = nextLive(state.pos);      // one step per new day, so nothing gets skipped
    state.day = today;
  }
  if (isRemoved(state.pos)) state.pos = nextLive(state.pos);
  save();
}

fetch('incantations/incantations.json')
  .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
  .then(data => {
    all = data.incantations;
    if (!all.length) throw new Error('the collection is empty');
    if (state.pos >= all.length) state.pos = 0;   // list got shorter since last time
    advanceIfNewDay();
    stampDate();
    render(state.pos, false);
  })
  .catch(err => {
    document.getElementById('text').textContent = 'Could not load the collection.';
    document.getElementById('attribution').textContent = err.message +
      '. If that mentions CORS or "Failed to fetch", the page was opened as a file instead of being served.';
  });

// If the app was left open overnight, move on when you come back to it.
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState !== 'visible' || !all.length) return;
  if (state.day === todayKey()) return;
  advanceIfNewDay();
  stampDate();
  render(state.pos);
});
