// ===========================================================================
// LIBRARY. Every exercise and every routine the app knows about, from three files:
//   gym/tai-chi.json        the tai chi routine (version 1, unchanged)
//   gym/posture.json        the posture routine (version 1, plus an 'area' per move)
//   exercises/library.json  the stretching and mobility library and its routines
// A routine is { id, name, bucket, rest, steps: [{ ex, name, seconds, perSide }] }.
// 'bucket' is the History calendar it counts towards.
// ===========================================================================
const Library = (() => {
  const AREAS = [
    { id: 'tai-chi',    name: 'Tai chi' },
    { id: 'neck',       name: 'Neck' },
    { id: 'shoulders',  name: 'Shoulders' },
    { id: 'upper-back', name: 'Upper back' },
    { id: 'chest',      name: 'Chest' },
    { id: 'lower-back', name: 'Lower back' },
    { id: 'hips',       name: 'Hips' },
    { id: 'hamstrings', name: 'Hamstrings' },
    { id: 'quads',      name: 'Quads & hip flexors' },
    { id: 'calves',     name: 'Calves & ankles' },
    { id: 'wrists',     name: 'Wrists' },
    { id: 'full-body',  name: 'Full body' },
  ];
  const MY_KEY = 'ritual.myroutine.v1';
  const DEFAULT_REST = 5;

  let exercises = [];       // all of them, tai chi and posture moves included
  let byId = {};
  let routines = [];        // the fixed ones: tai chi, posture, then the library's
  let ready = null;

  const fetchJSON = url => fetch(url).then(r => { if (!r.ok) throw new Error(url + ': HTTP ' + r.status); return r.json(); });
  const thumbOf = image => image.replace(/\/photos\/([^/]+)\/([^/]+)\.webp$/, '/photos/$1/thumbs/$2.webp');
  const areaName = id => (AREAS.find(a => a.id === id) || { name: id }).name;

  function addExercise(e) {
    if (byId[e.id]) return byId[e.id];
    e.thumb = e.thumb || thumbOf(e.image);
    e.also = e.also || [];
    exercises.push(e);
    byId[e.id] = e;
    return e;
  }

  function fromTaiChi(data) {
    const steps = data.movements.map(m => {
      const ex = addExercise({
        id: 'tai-chi-' + String(m.id).padStart(2, '0'), name: m.name, area: 'tai-chi', position: 'standing',
        equipment: 'none', level: 'easy', seconds: m.seconds, per_side: false, cue: m.cue, caution: '',
        image: m.image, sources: ['https://youtu.be/vYrys9ddtA0'],
      });
      return { ex, name: m.name, seconds: m.seconds };
    });
    return { id: 'tai-chi', name: 'Tai chi', bucket: 'tai-chi', remember: true, rest: data.rest_seconds || 0,
             blurb: 'Tai chi, qi gong and bodyweight, a minute each', steps };
  }

  // Posture splits two-sided moves into a left and a right step. In the library
  // they are one exercise each (done per side); the routine keeps its own steps.
  function fromPosture(data) {
    const steps = data.movements.map(m => {
      const base = m.name.replace(/ · (left|right)$/, '');
      const slug = m.image.split('/').pop().replace('.webp', '');
      const ex = addExercise({
        id: 'posture-' + slug, name: base, area: m.area || 'full-body', also: m.also || [], position: m.position || 'floor',
        equipment: m.equipment || 'none', level: 'medium', seconds: m.seconds, per_side: base !== m.name,
        cue: m.cue, caution: '', image: m.image,
        sources: ['https://www.youtube.com/watch?v=RqcOCBb4arc', 'https://www.youtube.com/watch?v=XWQvmh_INTQ'],
      });
      return { ex, name: m.name, seconds: m.seconds };
    });
    return { id: 'posture', name: 'Posture', bucket: 'posture', remember: true, rest: data.rest_seconds || 0,
             blurb: 'Mobility first, strength after, glute bridge last', steps };
  }

  // A two-sided move is one step: left hold, a short switch pause, right hold.
  const SWITCH = 5;
  function stepFor(ex, seconds) {
    const s = seconds || ex.seconds;
    return ex.per_side ? { ex, name: ex.name, seconds: s * 2 + SWITCH, perSide: true, hold: s, pause: SWITCH }
                       : { ex, name: ex.name, seconds: s, perSide: false };
  }

  function fromLibrary(data) {
    (data.exercises || []).forEach(e => addExercise(Object.assign({ image: 'gym/photos/library/' + e.id + '.webp' }, e)));
    return (data.routines || []).map(r => ({
      id: r.id, name: r.name, blurb: r.blurb || '', bucket: 'stretch', remember: true,
      rest: r.rest_seconds != null ? r.rest_seconds : DEFAULT_REST,
      steps: r.exercise_ids.filter(id => byId[id]).map(id => stepFor(byId[id])),
    })).filter(r => r.steps.length);
  }

  function load() {
    if (ready) return ready;
    ready = Promise.all([
      fetchJSON('gym/tai-chi.json'),
      fetchJSON('gym/posture.json'),
      fetchJSON('exercises/library.json').catch(err => { console.warn(err); return { exercises: [], routines: [] }; }),
    ]).then(([tc, po, lib]) => {
      const t = fromTaiChi(tc);
      const p = fromPosture(po);
      routines = [t, p, ...fromLibrary(lib)];
      return api;
    });
    return ready;
  }

  const inArea = (ex, area) => ex.area === area || (ex.also || []).includes(area);
  const forArea = area => exercises.filter(e => inArea(e, area));

  // An area's routine: its own moves first, then moves that also work it. With
  // `minutes`, moves are added in that order until the routine reaches that length.
  function areaRoutine(area, minutes) {
    if (area === 'tai-chi') return routines.find(r => r.id === 'tai-chi');
    const own = exercises.filter(e => e.area === area && !e.id.startsWith('tai-chi-'));
    const also = exercises.filter(e => e.area !== area && (e.also || []).includes(area) && !e.id.startsWith('tai-chi-'));
    let list = own;
    if (minutes) {
      list = [];
      let secs = 0;
      for (const e of [...own, ...also]) {
        if (secs >= minutes * 60 - 20) break;
        const st = stepFor(e);
        list.push(e);
        secs += st.seconds + (list.length > 1 ? DEFAULT_REST : 0);
      }
    }
    const r = { id: 'area-' + area + (minutes ? '-' + minutes : ''), name: areaName(area) + (minutes ? ' · ' + minutes + ' min' : ''),
                bucket: 'stretch', rest: DEFAULT_REST, remember: false, blurb: '', steps: list.map(e => stepFor(e)) };
    return r;
  }

  function single(ex) {
    return { id: 'single-' + ex.id, name: ex.name, bucket: ex.area === 'tai-chi' ? 'tai-chi' : 'stretch', rest: 0, remember: false,
             blurb: '', steps: [stepFor(ex)] };
  }

  // ---- My routine: your own list of exercise ids, kept on this device ----
  const myIds = () => Store.get(MY_KEY, []).filter(id => byId[id]);
  function myRoutine() {
    const ids = myIds();
    if (!ids.length) return null;
    return { id: 'mine', name: 'My routine', bucket: 'stretch', rest: DEFAULT_REST, remember: true,
             blurb: 'The moves you added', steps: ids.map(id => stepFor(byId[id])) };
  }
  function toggleMine(id) {
    const ids = Store.get(MY_KEY, []);
    const at = ids.indexOf(id);
    if (at === -1) ids.push(id); else ids.splice(at, 1);
    Store.set(MY_KEY, ids);
    return at === -1;
  }
  function moveMine(id, delta) {
    const ids = Store.get(MY_KEY, []);
    const at = ids.indexOf(id);
    const to = at + delta;
    if (at === -1 || to < 0 || to >= ids.length) return;
    ids.splice(to, 0, ids.splice(at, 1)[0]);
    Store.set(MY_KEY, ids);
  }
  const isMine = id => Store.get(MY_KEY, []).includes(id);

  function allRoutines() { const m = myRoutine(); return m ? [...routines, m] : routines.slice(); }
  function routine(id) { return allRoutines().find(r => r.id === id) || (id && id.startsWith('area-') ? areaRoutine(id.slice(5)) : null); }
  const minutesOf = r => Math.round((r.steps.reduce((s, x) => s + x.seconds, 0) + r.rest * Math.max(0, r.steps.length - 1)) / 6) / 10;

  // The routine on the Today card: the last one you finished, else tai chi.
  function todays() {
    const saved = Store.get('app.gym.routine.v1', null) || localStorage.getItem('app.gym.routine.v1');
    return routine(saved) || routines[0];
  }

  const api = {
    stepFor,
    AREAS, load, areaName, forArea, areaRoutine, single, routine, allRoutines, todays, minutesOf,
    myIds, toggleMine, moveMine, isMine, myRoutine,
    exercises: () => exercises, byId: id => byId[id],
  };
  return api;
})();
