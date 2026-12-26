const Breath = (() => {
  let PRESETS = []; // loaded from breathing/presets.json at boot
  const LABELS = ['Inhale', 'Hold', 'Exhale', 'Hold'];
  const PRE_SCALE = [0.62, 1.15, 1.15, 0.62]; // circle size the moment each phase begins
  const SECONDS_KEY = 'breath.seconds.v1';

  let seconds = [4, 4, 4, 4]; // box breathing, until presets.json loads (or a saved value is found)
  let phases = [];          // built from `seconds`, skipping any 0s
  let phaseIdx = 0;
  let cycles = 0;
  let running = false;
  let startTs = null;
  let pausedElapsed = 0;
  let tickId = null;
  let loaded = false;
  let loggedSeconds = 0;    // how much of the current session History already has, so leaving/returning to the tab never double-counts

  const els = {};
  function cacheEls() {
    ['breath-presets', 'breath-circle', 'breath-phase', 'breath-count',
     'breath-phasebar', 'breath-controls', 'breath-stats', 'breath-startpause', 'breath-reset']
      .forEach(id => { els[id] = document.getElementById(id); });
  }

  function save() {
    try { localStorage.setItem(SECONDS_KEY, JSON.stringify(seconds)); } catch (e) { /* private mode */ }
  }
  function load() {
    try {
      const raw = JSON.parse(localStorage.getItem(SECONDS_KEY));
      if (Array.isArray(raw) && raw.length === 4) {
        seconds = raw.map(n => Math.max(0, Math.min(60, Number(n) || 0)));
        return true;
      }
    } catch (e) { /* first run */ }
    return false;
  }

  function buildPhases() {
    phases = [];
    seconds.forEach((s, i) => { if (s > 0) phases.push({ labelIndex: i, seconds: s }); });
    if (!phases.length) phases.push({ labelIndex: 0, seconds: 1 }); // guard: never let every phase be 0
  }

  function totalCycleSeconds() { return phases.reduce((s, p) => s + p.seconds, 0); }

  // Same shape as updateStats' `total`, but callable any time (not just mid-tick),
  // so a tab switch or app close can log whatever practice happened so far.
  function currentTotalSeconds() {
    const prior = phases.slice(0, phaseIdx).reduce((s, p) => s + p.seconds, 0);
    const elapsed = running ? pausedElapsed + (Date.now() - startTs) / 1000 : pausedElapsed;
    return cycles * totalCycleSeconds() + prior + elapsed;
  }

  // Logs only the *new* practice time since the last log, so pausing, switching
  // tabs and coming back never counts the same seconds twice. Ignores dregs
  // under 20s so an accidental tap-through doesn't clutter the history.
  function logSession() {
    const total = currentTotalSeconds();
    const delta = total - loggedSeconds;
    if (delta >= 20) History.logBreathing(delta);
    loggedSeconds = total;
  }

  function renderPresets() {
    els['breath-presets'].innerHTML = '';
    PRESETS.forEach(p => {
      const btn = document.createElement('button');
      btn.textContent = p.name;
      btn.className = arraysEqual(seconds, p.seconds) ? 'active' : '';
      btn.addEventListener('click', () => applySeconds(p.seconds.slice()));
      els['breath-presets'].appendChild(btn);
    });
  }

  function arraysEqual(a, b) { return a.length === b.length && a.every((v, i) => v === b[i]); }

  function renderControls() {
    els['breath-controls'].innerHTML = '';
    LABELS.forEach((label, i) => {
      const wrap = document.createElement('div');
      wrap.className = 'breath-stepper';
      const lab = document.createElement('div');
      lab.className = 'label';
      lab.textContent = label;
      const row = document.createElement('div');
      row.className = 'row';
      const minus = document.createElement('button');
      minus.textContent = '–';
      minus.addEventListener('click', () => nudge(i, -1));
      const val = document.createElement('span');
      val.className = 'val' + (seconds[i] === 0 ? ' skip' : '');
      val.textContent = seconds[i] === 0 ? 'skip' : seconds[i] + 's';
      const plus = document.createElement('button');
      plus.textContent = '+';
      plus.addEventListener('click', () => nudge(i, 1));
      row.append(minus, val, plus);
      wrap.append(lab, row);
      els['breath-controls'].appendChild(wrap);
    });
  }

  function nudge(i, delta) {
    seconds[i] = Math.max(0, Math.min(60, seconds[i] + delta));
    applySeconds(seconds);
  }

  function renderPhasebar() {
    els['breath-phasebar'].innerHTML = '';
    phases.forEach(() => {
      const seg = document.createElement('div');
      seg.className = 'seg';
      seg.innerHTML = '<div class="fill"></div>';
      els['breath-phasebar'].appendChild(seg);
    });
  }

  function applySeconds(next) {
    seconds = next.map(n => Math.max(0, Math.min(60, n)));
    save();
    stop();
    buildPhases();
    phaseIdx = 0;
    cycles = 0;
    renderPresets();
    renderControls();
    renderPhasebar();
    enterPhase(true);
  }

  // CSS transitions run on wall-clock time once triggered — they don't know our
  // countdown is paused. So pausing has to read the circle's current interpolated
  // size and pin it there; resuming re-triggers a transition for the *remaining*
  // time only, from wherever it was pinned.
  function currentCircleScale() {
    const t = getComputedStyle(els['breath-circle']).transform;
    const m = t.match(/matrix\(([-0-9.eE]+),/);
    return m ? parseFloat(m[1]) : 0.62;
  }

  function freezeCircle() {
    const s = currentCircleScale();
    els['breath-circle'].style.transitionDuration = '0s';
    els['breath-circle'].style.transform = 'scale(' + s + ')';
  }

  function enterPhase(instant, durationOverride) {
    const p = phases[phaseIdx];
    els['breath-phase'].textContent = LABELS[p.labelIndex];
    els['breath-count'].textContent = Math.ceil(durationOverride != null ? durationOverride : p.seconds);
    const growsOrShrinks = p.labelIndex === 0 || p.labelIndex === 2;
    if (instant || !growsOrShrinks) {
      // Booting/resetting, or a hold phase: snap instantly, nothing to animate.
      els['breath-circle'].style.transitionDuration = '0s';
      els['breath-circle'].style.transform = 'scale(' + PRE_SCALE[p.labelIndex] + ')';
    } else {
      const dur = durationOverride != null ? durationOverride : p.seconds;
      els['breath-circle'].style.transitionDuration = Math.max(0.05, dur) + 's';
      els['breath-circle'].style.transform = 'scale(' + (p.labelIndex === 0 ? 1.15 : 0.62) + ')'; // 0=inhale grows, 2=exhale shrinks
    }
    document.querySelectorAll('#breath-phasebar .seg').forEach((seg, i) => {
      seg.classList.toggle('current', i === phaseIdx);
      seg.querySelector('.fill').style.width = i < phaseIdx ? '100%' : '0%';
    });
    updateStats(0);
  }

  function updateStats(currentElapsed) {
    const prior = phases.slice(0, phaseIdx).reduce((s, p) => s + p.seconds, 0);
    const total = cycles * totalCycleSeconds() + prior + currentElapsed;
    const mm = Math.floor(total / 60);
    const ss = Math.floor(total % 60);
    els['breath-stats'].textContent = cycles + (cycles === 1 ? ' cycle · ' : ' cycles · ') +
      mm + ':' + String(ss).padStart(2, '0');
  }

  function renderTick(remaining, elapsed) {
    const p = phases[phaseIdx];
    els['breath-count'].textContent = Math.max(0, Math.ceil(remaining));
    const seg = document.querySelectorAll('#breath-phasebar .seg')[phaseIdx];
    if (seg) seg.querySelector('.fill').style.width = (Math.min(1, elapsed / p.seconds) * 100) + '%';
    updateStats(elapsed);
  }

  function tick() {
    if (!running) return;
    const p = phases[phaseIdx];
    const elapsed = pausedElapsed + (Date.now() - startTs) / 1000;
    const remaining = p.seconds - elapsed;
    if (remaining <= 0) advancePhase(); else renderTick(remaining, elapsed);
  }

  function advancePhase() {
    phaseIdx++;
    if (phaseIdx >= phases.length) { phaseIdx = 0; cycles++; }
    pausedElapsed = 0;
    startTs = Date.now();
    enterPhase(false);
  }

  function start() {
    if (running) return;
    running = true;
    startTs = Date.now();
    const p = phases[phaseIdx];
    enterPhase(false, p.seconds - pausedElapsed);   // fresh phase, or resuming a frozen one — same call either way
    els['breath-startpause'].textContent = 'Pause';
    if (!tickId) tickId = setInterval(tick, 150);
  }

  function stop() {
    running = false;
    pausedElapsed = 0;
    startTs = null;
    els['breath-startpause'].textContent = 'Start';
  }

  function pause() {
    if (!running) return;
    const p = phases[phaseIdx];
    pausedElapsed = Math.min(p.seconds, pausedElapsed + (Date.now() - startTs) / 1000);
    running = false;
    freezeCircle();
    els['breath-startpause'].textContent = 'Resume';
  }

  function reset() {
    logSession();   // capture whatever was practiced before the counters clear
    stop();
    phaseIdx = 0;
    cycles = 0;
    loggedSeconds = 0;
    enterPhase(true);
  }

  function wireControls() {
    els['breath-startpause'].addEventListener('click', () => { running ? pause() : start(); });
    els['breath-reset'].addEventListener('click', reset);
  }

  function boot() {
    if (loaded) return;
    loaded = true;
    const hadStored = load();
    cacheEls();
    wireControls();
    fetch('breathing/presets.json')
      .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(data => {
        PRESETS = data.presets;
        if (!hadStored) seconds = PRESETS[0].seconds.slice();
        buildPhases();
        renderPresets();
        renderControls();
        renderPhasebar();
        enterPhase(true);
      })
      .catch(err => {
        els['breath-phase'].textContent = 'Could not load presets';
        console.error(err);
      });
  }

  return { boot: boot, endSession: logSession };
})();
