// ===========================================================================
// PLAYER. Runs any routine: a list of timed movements, back to back, with an
// optional rest between them. Opens full screen over the tabs. Most of the
// screen is the pose picture; under it the countdown, what is next, how many
// moves are done, how many are left, and the list of the moves still to come.
//
// Timing is driven off a start timestamp rather than a tick counter, so it stays
// accurate even if the page was backgrounded for a moment.
//
// Sound: three short beeps at 3, 2 and 1 seconds left of a movement, then a long
// higher beep at each change, as in version 1. A two-sided movement gets a
// double beep at halfway, when you switch sides. Optional quiet built-in music.
// All of it mixes with Spotify (see unlockAudio).
// ===========================================================================
const Player = (() => {
  const SETTINGS_KEY = 'ritual.settings.v1';
  const settings = Object.assign({ sound: true, music: false }, Store.get(SETTINGS_KEY, {}));
  const saveSettings = () => Store.set(SETTINGS_KEY, settings);

  let routine = null;
  let seq = [];            // run order: movements, with rest steps between them when the routine has a rest
  let moveTotal = 0;
  let index = 0;
  let running = false;
  let startTs = null;
  let pausedElapsed = 0;
  let tickId = null;
  let wakeLock = null;
  let warnedSecond = null;
  let lastPhase = 0;       // two-sided move: which phase the last tick was in
  let listOpen = false;
  let onClose = null;

  const $ = id => document.getElementById(id);

  // ---- audio ----
  // One shared audio context, created and resumed inside the Start tap. iOS only
  // lets a page make sound from a context unlocked by a tap. 'ambient' (iOS 17+)
  // mixes with other apps, so Spotify keeps playing under the beeps. The cost:
  // the ring/silent switch mutes them.
  let audioCtx = null;
  function unlockAudio() {
    try {
      if (navigator.audioSession) navigator.audioSession.type = 'ambient';
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state !== 'running') audioCtx.resume();
    } catch (e) { /* no audio available */ }
  }

  function tone(freq, peak, length, delay) {
    if (!settings.sound) return;
    try {
      if (!audioCtx) return;
      if (audioCtx.state !== 'running') audioCtx.resume();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.frequency.value = freq;
      gain.gain.value = 0.0001;
      osc.connect(gain); gain.connect(audioCtx.destination);
      const t = audioCtx.currentTime + (delay || 0);
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.exponentialRampToValueAtTime(peak, t + 0.01);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + length);
      osc.start(t); osc.stop(t + length + 0.05);
      Player.beeps.push({ freq, at: Date.now() });
    } catch (e) { /* no audio available */ }
  }
  const vib = ms => { if (settings.sound && navigator.vibrate) navigator.vibrate(ms); };
  function beep() { tone(1320, 0.5, 0.5); vib(150); }                          // change now
  function warnTick() { tone(880, 0.35, 0.15); vib(40); }                       // 3, 2, 1
  function switchBeep() { tone(1100, 0.4, 0.14); tone(1100, 0.4, 0.14, 0.2); vib([60, 60, 60]); } // switch sides now

  // Quiet generated pad music: four slow chords on soft sine/triangle voices
  // through a low-pass filter, about 8 seconds a chord. Nothing is downloaded.
  const Music = (() => {
    const CHORDS = [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0],
                    [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]];
    const LEN = 8;
    let master = null, timer = null, step = 0, nextAt = 0;
    function chord(at) {
      const notes = CHORDS[step++ % CHORDS.length];
      notes.forEach((f, i) => {
        [0, 1].forEach(oct => {
          const o = audioCtx.createOscillator();
          const g = audioCtx.createGain();
          o.type = i % 2 ? 'triangle' : 'sine';
          o.frequency.value = f / (oct ? 2 : 1);
          o.detune.value = (i - 1.5) * 4;
          g.gain.setValueAtTime(0.0001, at);
          g.gain.linearRampToValueAtTime(oct ? 0.05 : 0.035, at + 2.5);
          g.gain.linearRampToValueAtTime(0.0001, at + LEN + 2.5);
          o.connect(g); g.connect(master);
          o.start(at); o.stop(at + LEN + 2.6);
        });
      });
    }
    function schedule() {
      while (nextAt < audioCtx.currentTime + 2) { chord(nextAt); nextAt += LEN; }
    }
    function start() {
      if (timer || !audioCtx) return;
      try {
        const filter = audioCtx.createBiquadFilter();
        filter.type = 'lowpass'; filter.frequency.value = 900;
        master = audioCtx.createGain();
        master.gain.value = 0.0001;
        master.connect(filter); filter.connect(audioCtx.destination);
        master.gain.linearRampToValueAtTime(0.9, audioCtx.currentTime + 1.5);
        nextAt = audioCtx.currentTime + 0.05;
        schedule();
        timer = setInterval(schedule, 1000);
        Player.musicStarts++;
      } catch (e) { /* no audio */ }
    }
    function stop() {
      if (!timer) return;
      clearInterval(timer); timer = null;
      try {
        const m = master;
        m.gain.cancelScheduledValues(audioCtx.currentTime);
        m.gain.setValueAtTime(m.gain.value, audioCtx.currentTime);
        m.gain.linearRampToValueAtTime(0.0001, audioCtx.currentTime + 0.8);
        setTimeout(() => { try { m.disconnect(); } catch (e) { /* gone */ } }, 1200);
      } catch (e) { /* gone */ }
      master = null;
    }
    const playing = () => !!timer;
    return { start, stop, playing };
  })();

  async function acquireWakeLock() {
    try { wakeLock = await navigator.wakeLock.request('screen'); } catch (e) { /* not supported */ }
  }
  function releaseWakeLock() {
    if (wakeLock) { wakeLock.release().catch(() => {}); wakeLock = null; }
  }

  // ---- sequence ----
  // A rest shows the next movement's picture and cue, so you can get into position.
  function buildSequence(r) {
    const out = [];
    r.steps.forEach((s, i) => {
      const ex = s.ex;
      if (r.rest && i > 0) {
        out.push({ rest: true, name: s.name, seconds: r.rest, image: ex.image, cue: 'Next: ' + s.name + '. ' + (ex.cue || ''), moveNo: i + 1 });
      }
      out.push({ name: s.name, seconds: s.seconds, image: ex.image, cue: ex.cue, caution: ex.caution, area: ex.area,
                 perSide: !!s.perSide, hold: s.hold, pause: s.pause || 0, moveNo: i + 1, ex });
    });
    out.moveTotal = r.steps.length;
    return out;
  }

  const fmt = s => { s = Math.max(0, Math.ceil(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  const totalSeconds = () => seq.reduce((a, m) => a + m.seconds, 0);

  function buildSegments() {
    const wrap = $('pl-segments');
    wrap.innerHTML = '';
    seq.forEach(m => {
      const seg = document.createElement('div');
      seg.className = m.rest ? 'seg rest' : 'seg';
      seg.innerHTML = '<div class="fill"></div>';
      wrap.appendChild(seg);
    });
  }

  // done = movements finished before the current one; the current one counts as still to go.
  function counts() {
    const m = seq[index];
    const done = m ? m.moveNo - 1 : moveTotal;
    return { done, left: moveTotal - done, total: moveTotal };
  }

  function renderList() {
    const el = $('pl-list');
    el.innerHTML = '';
    const cur = seq[index];
    seq.forEach((m, i) => {
      if (m.rest) return;
      const row = document.createElement('button');
      const state = m.moveNo < cur.moveNo ? 'done' : m.moveNo === cur.moveNo ? 'now' : 'todo';
      row.className = 'pl-list-row ' + state;
      row.innerHTML = '<span class="no"></span><span class="nm"></span><span class="t"></span>';
      row.children[0].textContent = state === 'done' ? '✓' : m.moveNo;
      row.children[1].textContent = m.name + (m.perSide ? ' · each side' : '');
      row.children[2].textContent = fmt(m.seconds);
      row.addEventListener('click', () => { goTo(i, running); });
      el.appendChild(row);
    });
    $('pl-list').classList.toggle('open', listOpen);
    $('pl-left').setAttribute('aria-expanded', listOpen);
  }

  // Where we are inside one step. A two-sided move is three phases: left hold,
  // a short switch pause, right hold. Everything else is a single phase.
  function phase(m, elapsed) {
    if (!m.perSide) return { i: 0, kind: m.rest ? 'rest' : 'hold', remaining: m.seconds - elapsed, label: m.rest ? 'Get ready' : '' };
    const hold = m.hold || (m.seconds - m.pause) / 2;
    if (elapsed < hold) return { i: 0, kind: 'hold', remaining: hold - elapsed, label: 'Left side · switch at halfway' };
    if (elapsed < hold + m.pause) return { i: 1, kind: 'switch', remaining: hold + m.pause - elapsed, label: 'Switch sides' };
    return { i: 2, kind: 'hold', remaining: m.seconds - elapsed, label: 'Right side' };
  }

  // The ring round the picture fills as the step runs, like the bar at the top.
  function ring(frac, rest) {
    const arc = $('pl-arc');
    arc.style.strokeDashoffset = String(100 - Math.min(1, Math.max(0, frac)) * 100);
    arc.classList.toggle('rest', !!rest);
  }

  function renderStep() {
    const m = seq[index];
    const c = counts();
    $('pl-count').textContent = (m.rest ? 'Get ready · ' : '') + m.moveNo + ' of ' + moveTotal;
    $('pl-photo').src = m.image;
    $('pl-photo').alt = m.name;
    $('pl-name').textContent = m.name;
    const ph = phase(m, pausedElapsed);
    lastPhase = ph.i;
    $('pl-side').textContent = ph.label;
    $('pl-ready').classList.toggle('show', !!m.rest);
    $('pl-ready-n').textContent = Math.ceil(ph.remaining);
    $('pl-next-btn').textContent = m.rest ? 'Start now ›' : 'Next ›';
    $('pl-side').classList.toggle('show', !!$('pl-side').textContent);
    $('pl-cue').textContent = m.cue || '';
    $('pl-caution').textContent = m.caution ? '⚠ ' + m.caution : '';
    const next = seq.slice(index + 1).find(x => !x.rest);
    $('pl-next').textContent = next ? next.name : 'Last one';
    $('pl-next-label').textContent = m.rest ? 'Coming up' : next ? 'Next up' : 'Then';
    $('pl-done').textContent = c.done;
    $('pl-togo').textContent = c.left;
    $('pl-total').textContent = c.total;
    $('pl-routine').textContent = routine.name;

    document.querySelectorAll('#pl-segments .seg').forEach((seg, i) => {
      seg.classList.toggle('done', i < index);
      seg.querySelector('.fill').style.width = i < index ? '100%' : '0%';
    });
    $('pl-timer').textContent = fmt(ph.remaining);
    ring(pausedElapsed / m.seconds, m.rest);
    $('pl-timer').classList.remove('urgent');
    $('pl-timer').classList.toggle('rest', ph.kind !== 'hold');
    $('pl-startpause').textContent = running ? 'Pause' : pausedElapsed > 0 ? 'Resume' : 'Start';
    $('pl-prev').disabled = index === 0;
    renderList();
    renderToggles();
  }

  function renderTick(remaining, elapsed) {
    const m = seq[index];
    const ph = phase(m, elapsed);
    const secLeft = Math.max(0, Math.ceil(ph.remaining));
    $('pl-timer').textContent = fmt(ph.remaining);
    $('pl-timer').classList.toggle('urgent', ph.kind === 'hold' && ph.remaining <= 5);
    $('pl-timer').classList.toggle('rest', ph.kind !== 'hold');
    if (m.rest) $('pl-ready-n').textContent = secLeft;
    const frac = Math.min(1, Math.max(0, elapsed / m.seconds));
    const seg = document.querySelectorAll('#pl-segments .seg')[index];
    if (seg) seg.querySelector('.fill').style.width = (frac * 100) + '%';
    ring(frac, m.rest);

    if (ph.i !== lastPhase) {
      lastPhase = ph.i;
      $('pl-side').textContent = ph.label;
      if (ph.kind === 'switch') switchBeep(); else beep();   // switch sides now / hold the right side now
      $('pl-wrap').classList.add('flash');
      setTimeout(() => $('pl-wrap').classList.remove('flash'), 700);
    }
    const warnKey = ph.i + ':' + secLeft;
    if (ph.kind === 'hold' && secLeft >= 1 && secLeft <= 3 && warnKey !== warnedSecond) {
      warnedSecond = warnKey;
      warnTick();
    }
  }

  function tick() {
    if (!running) return;
    const m = seq[index];
    const elapsed = pausedElapsed + (Date.now() - startTs) / 1000;
    const remaining = m.seconds - elapsed;
    if (remaining <= 0) advance(); else renderTick(remaining, elapsed);
  }

  function start() {
    if (running) return;
    unlockAudio();
    running = true;
    startTs = Date.now();
    $('pl-startpause').textContent = 'Pause';
    $('player').classList.add('running');
    acquireWakeLock();
    if (settings.music) Music.start();
    if (!tickId) tickId = setInterval(tick, 200);
  }

  function pause() {
    if (!running) return;
    const m = seq[index];
    pausedElapsed = Math.min(m.seconds, pausedElapsed + (Date.now() - startTs) / 1000);
    running = false;
    $('pl-startpause').textContent = 'Resume';
    $('player').classList.remove('running');
    Music.stop();
    releaseWakeLock();
  }

  function goTo(i, autorun) {
    const wasRunning = running;
    if (running) pause();
    index = Math.max(0, Math.min(seq.length - 1, i));
    pausedElapsed = 0;
    warnedSecond = null;
    lastPhase = 0;
    $('pl-complete').classList.remove('open');
    renderStep();
    if (autorun || (autorun === undefined && wasRunning)) start();
  }

  function advance() {
    beep();
    if (index >= seq.length - 1) { finish(); return; }
    // keep the music going straight through the change
    running = false;
    index++;
    pausedElapsed = 0; warnedSecond = null; lastPhase = 0;
    renderStep();
    running = true; startTs = Date.now();
    $('pl-startpause').textContent = 'Pause';
  }

  function finish() {
    running = false;
    $('player').classList.remove('running');
    Music.stop();
    releaseWakeLock();
    const totalMin = Math.round(totalSeconds() / 6) / 10;
    History.logGym(routine.bucket, totalMin, { name: routine.name, moves: moveTotal, routine: routine.id });
    if (routine.remember) { try { localStorage.setItem('app.gym.routine.v1', routine.id); } catch (e) { /* private mode */ } }
    Player.lastFinished = { id: routine.id, minutes: totalMin, moves: moveTotal };
    $('pl-complete-summary').textContent = moveTotal + (moveTotal === 1 ? ' movement · ' : ' movements · ') + totalMin + ' minutes';
    $('pl-complete-streak').textContent = (() => { const s = History.overallStreak(); return s ? s + '-day streak' : ''; })();
    const wk = $('pl-complete-week');
    wk.innerHTML = '';
    History.weekDots().forEach(d => {
      const w = document.createElement('div'); w.className = 'wk';
      w.innerHTML = '<span class="l"></span><span class="dot"></span>';
      w.children[0].textContent = new Date(d.key + 'T12:00').toLocaleDateString('en-GB', { weekday: 'narrow' });
      w.children[1].className = 'dot' + (d.done ? ' done' : '') + (d.today ? ' today' : '') + (d.future ? ' future' : '');
      w.children[1].textContent = d.done ? '✓' : '';
      wk.appendChild(w);
    });
    $('pl-complete').classList.add('open');
    document.querySelectorAll('#pl-segments .seg').forEach(seg => {
      seg.classList.add('done');
      seg.querySelector('.fill').style.width = '100%';
    });
    $('pl-done').textContent = moveTotal; $('pl-togo').textContent = 0;
  }

  function renderToggles() {
    $('pl-sound').textContent = settings.sound ? 'Beep on' : 'Beep off';
    $('pl-sound').classList.toggle('on', settings.sound);
    $('pl-music').textContent = settings.music ? 'Music on' : 'Music off';
    $('pl-music').classList.toggle('on', settings.music);
  }

  function open(r, close) {
    routine = r;
    onClose = close;
    seq = buildSequence(r);
    moveTotal = seq.moveTotal;
    listOpen = false;
    buildSegments();
    $('player').classList.add('open');
    document.body.classList.add('playing');
    $('pl-summary').textContent = moveTotal + (moveTotal === 1 ? ' move · ' : ' moves · ') + fmt(totalSeconds());
    goTo(0, false);
  }

  function close() {
    if (running) pause();
    Music.stop();
    releaseWakeLock();
    $('player').classList.remove('open', 'running');
    document.body.classList.remove('playing');
    $('pl-complete').classList.remove('open');
    if (onClose) onClose();
  }

  function wire() {
    $('pl-startpause').addEventListener('click', () => {
      if (running) { pause(); return; }
      start();
      tone(660, 0.3, 0.12);  // short tone on each Start/Resume, so you hear straight away that sound works
    });
    $('pl-next-btn').addEventListener('click', () => {
      if (index >= seq.length - 1) { finish(); return; }
      goTo(index + 1);
    });
    $('pl-prev').addEventListener('click', () => {
      // like a music player: back to the start of this move first, then the move before
      const elapsed = running ? pausedElapsed + (Date.now() - startTs) / 1000 : pausedElapsed;
      // a get-ready step is skipped going back, so Back always lands on a move
      if (elapsed > 3 && !seq[index].rest) { goTo(index); return; }
      let i = index - 1;
      while (i > 0 && seq[i].rest) i--;
      goTo(i);
    });
    $('pl-close').addEventListener('click', () => {
      const c = counts();
      if (c.done > 0 && !$('pl-complete').classList.contains('open') && !confirm('Stop this routine? It only counts in your history once it is finished.')) return;
      close();
    });
    $('pl-left').addEventListener('click', () => { listOpen = !listOpen; renderList(); });
    $('pl-again').addEventListener('click', () => goTo(0, true));
    $('pl-finish-close').addEventListener('click', close);
    $('pl-sound').addEventListener('click', () => { settings.sound = !settings.sound; saveSettings(); renderToggles(); });
    $('pl-music').addEventListener('click', () => {
      settings.music = !settings.music; saveSettings(); renderToggles();
      unlockAudio();
      if (settings.music && running) Music.start(); else Music.stop();
    });
    // Leaving the app or locking the phone pauses, as in Spring. Tap Resume to go on.
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'visible' && running) { pause(); renderStep(); }
    });
  }

  return { open, close, wire, beeps: [], musicStarts: 0, lastFinished: null, musicPlaying: () => Music.playing(),
           isOpen: () => $('player').classList.contains('open'), state: () => ({ index, running, seq: seq.length, counts: counts() }) };
})();
