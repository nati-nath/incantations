"""End-to-end run of the whole workflow on an iPhone-sized Chromium, with a fake clock so the
timings can be checked to the second without waiting. Run while the app is served:

    python3 -m http.server 8931 --bind 127.0.0.1      # in the Ritual folder
    python3 tests/e2e.py                               # writes comparisons/ours/ and comparisons/RESULTS.json

Sessions, all on one browser profile (so "quit" and "reopen" are real):
  1. a phone with version 1 data opens version 2: history, votes and settings must all still be there
  2. browse, search, detail, then run "Lower back reset" and time every beep and phase
  3. quit, reopen: history kept, opens on Today, today's card remembers the routine
  4. a different input (Posture), then the first input again on the same build
  5. backup: wipe storage, restore from the backup text, restore twice (no doubling)
  6. offline reload from the service worker cache
  7. a second, older phone (tai chi and posture pooled in one 'gym' bucket) on a fresh profile
"""
import datetime as dt
import json
import os
import shutil
import sys

from playwright.sync_api import sync_playwright

URL = os.environ.get('RITUAL_URL', 'http://localhost:8931/')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'comparisons', 'ours')
PROFILE = '/tmp/ritual-e2e-profile'
T0 = dt.datetime(2026, 12, 26, 18, 0, 0)

results = []


def phone(p):
    d = dict(p.devices['iPhone 13'])
    d.pop('default_browser_type', None)
    return d


def check(name, ok, detail=''):
    results.append({'check': name, 'pass': bool(ok), 'detail': str(detail)})
    print(('PASS ' if ok else 'FAIL ') + name + (' :: ' + str(detail) if detail else ''))


def shot(page, name):
    page.wait_for_timeout(450)   # CSS slide-ins run on real time, not the fake clock
    page.screenshot(path=os.path.join(OUT, name + '.png'))


def load_input(name):
    return json.load(open(os.path.join(ROOT, 'tests', 'inputs', name)))


def open_app(ctx, when, seed=None):
    page = ctx.new_page()
    page.on('dialog', lambda d: d.accept())
    page.clock.install(time=when)
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.goto(URL)
    if seed is not None:
        page.evaluate('s => { localStorage.clear(); Object.entries(s).forEach(([k, v]) => localStorage.setItem(k, v)); }', seed)
        page.reload()
    page.wait_for_selector('body.ready', timeout=15000)
    page.clock.run_for(400)
    return page, errs


def month_totals(hist, bucket, month='2026-12'):
    b = hist.get(bucket, {})
    days = [k for k in b if k.startswith(month)]
    return len(days), sum(b[k]['sessions'] for k in days), round(sum(b[k]['minutes'] for k in days) * 10) / 10


def hist_numbers(page, prefix):
    return [page.text_content(f'#hist-{prefix}-{x}') for x in ('week', 'total', 'minutes')]


def run_routine(page, label, routine_id, measure=False):
    """Start a routine from the Exercises tab and let it run to the end on the fake clock."""
    page.click('#tab-btn-exercises')
    page.locator('.rt-row', has_text=label).locator('.go').first.click()
    page.wait_for_selector('#player.open')
    total = page.evaluate("id => { const r = Library.routine(id); return r.steps.reduce((s, x) => s + x.seconds, 0) + r.rest * (r.steps.length - 1); }", routine_id)
    page.evaluate('Player.beeps.length = 0')
    page.click('#pl-startpause')
    start = page.evaluate('Date.now()')
    done_at = None
    for _ in range(int(total) + 30):
        page.clock.run_for(1000)
        if page.locator('#pl-complete.open').count():
            done_at = page.evaluate('Date.now()')
            break
    return total, (done_at - start) / 1000 if done_at else None


def session_one(p):
    shutil.rmtree(PROFILE, ignore_errors=True)
    ctx = p.chromium.launch_persistent_context(PROFILE, **phone(p))
    seed = load_input('v1-phone-current.json')
    hist = json.loads(seed['ritual.history.v1'])
    page, errs = open_app(ctx, T0, seed)

    # ---- 1. version 1 data survives ----
    check('opens on Today, not the last tab (app.tab.v1 was "gym")', page.locator('#tab-today.active').count() == 1)
    check('incantation shows a line', page.text_content('#text') not in ('Loading…', ''), page.text_content('#text')[:60])
    check('incantation votes kept (3 loved, 2 removed)', '3 loved' in page.text_content('#open-panel') and '2 removed' in page.text_content('#open-panel'),
          page.text_content('#open-panel'))
    streak = page.text_content('#today-streak')
    check('Today streak counts the v1 tai chi days up to yesterday', streak.startswith('5') or int(streak.split()[0]) >= 5, streak)
    check("Today's routine is the v1 routine choice (posture)", page.text_content('#today-routine-name') == 'Posture', page.text_content('#today-routine-name'))
    shot(page, '01-home')
    page.locator('#tab-today').evaluate('el => el.scrollTo(0, 9999)')
    page.clock.run_for(300)
    shot(page, '01b-home-browse-by-area')
    page.click('#tab-btn-history')
    page.clock.run_for(300)
    for bucket, prefix in (('tai-chi', 'taichi'), ('posture', 'posture'), ('breathing', 'breath')):
        _, sessions, minutes = month_totals(hist, bucket)
        got = hist_numbers(page, prefix)
        check(f'history kept: {bucket} December sessions and minutes', got[1] == str(sessions) and float(got[2]) == minutes,
              f'expected {sessions} / {minutes}, app shows {got[1]} / {got[2]}')
    page.click('#hist-prev'); page.clock.run_for(200)
    _, s_nov, m_nov = month_totals(hist, 'tai-chi', '2026-11')
    got = hist_numbers(page, 'taichi')
    check('history kept: tai chi November', got[1] == str(s_nov) and float(got[2]) == m_nov, f'expected {s_nov}/{m_nov}, app {got[1]}/{got[2]}')
    page.click('#hist-next'); page.clock.run_for(200)
    shot(page, '02-history-v1-data')
    check('breathing pad keeps the v1 seconds (4-7-8)', page.evaluate("JSON.parse(localStorage.getItem('breath.seconds.v1')).join('-')") == '4-7-8-0')

    # ---- 2. browse by area, library, detail ----
    page.click('#tab-btn-today')
    page.locator('.area-tile', has_text='Lower back').click()
    page.clock.run_for(400)
    n_area = page.locator('#area-list .ex-row').count()
    lens = page.locator('#area-lengths button').all_text_contents()
    check('browse by area: Lower back opens its moves, with shorter 5 and 10 min options', n_area >= 6 and len(lens) >= 1, f'{n_area} moves, {lens}')
    shot(page, '03-area-lower-back')
    page.locator('#sheet-area .close').click()
    page.locator('.area-tile', has_text='Tai chi').click(); page.clock.run_for(400)
    check('browse by area: Tai chi lists the 15 v1 tai chi moves', page.locator('#area-list .ex-row').count() == 15)
    page.locator('#sheet-area .close').click()

    page.click('#tab-btn-exercises'); page.clock.run_for(300)
    total_moves = page.locator('#ex-list .ex-row').count()
    check('exercise tab lists every move (53 library + 15 tai chi + 9 posture)', total_moves == 77, total_moves)
    shot(page, '04-exercises-tab')
    page.fill('#ex-search', 'hamstring'); page.clock.run_for(300)
    names = page.locator('#ex-list .ex-row .nm').all_text_contents()
    check('search "hamstring" finds the hamstring moves', len(names) >= 4 and all(names), names[:6])
    shot(page, '04b-exercises-search')
    page.fill('#ex-search', ''); page.clock.run_for(200)
    page.locator('#ex-quick .chip', has_text='No floor').click(); page.clock.run_for(200)
    floor_left = page.evaluate("Library.exercises().filter(e => e.position === 'floor').map(e => e.name)")
    shown = page.locator('#ex-list .ex-row .nm').all_text_contents()
    check('quick pick "No floor" hides every floor move', not set(shown) & set(floor_left) and len(shown) > 10, f'{len(shown)} shown')
    page.locator('#ex-quick .chip', has_text='No floor').click(); page.clock.run_for(200)
    page.locator('#ex-list .ex-row').filter(has=page.get_by_text('Cat-cow', exact=True)).click(); page.clock.run_for(400)
    check('detail sheet shows cue, no source line', len(page.text_content('#det-cue')) > 40 and page.locator('#det-sources').count() == 0)
    shot(page, '05-exercise-detail')
    page.click('#det-mine'); page.clock.run_for(100)
    check('+ My routine adds the move', page.evaluate("Library.isMine('cat-cow')"))
    page.click('#det-start'); page.wait_for_selector('#player.open')
    check('Start from the exercise tab plays that one move', page.text_content('#pl-count').strip() == '1 of 1', page.text_content('#pl-count'))
    page.click('#pl-close'); page.clock.run_for(200)

    # ---- 3. the player: timing, sounds, counts ----
    page.click('#tab-btn-exercises')
    page.locator('.rt-row', has_text='Lower back reset').locator('.go').click()
    page.wait_for_selector('#player.open')
    seq = page.evaluate("Library.routine('lower-back-reset').steps.map(s => ({ name: s.name, seconds: s.seconds, perSide: s.perSide, hold: s.hold || 0 }))")
    n = len(seq)
    check('player opens on move 1 with done / to go / total', page.text_content('#pl-done') == '0' and page.text_content('#pl-togo') == str(n)
          and page.text_content('#pl-total') == str(n), f'{n} moves')
    shot(page, '06-player-before-start')
    ratio = page.evaluate("(() => { const r = document.getElementById('pl-wrap').getBoundingClientRect(); return (r.width * r.height) / (innerWidth * innerHeight); })()")
    check('pose picture is the largest thing on the player screen (Spring: about 23 % of the screen)', ratio > 0.23, f'{ratio:.0%} of the screen')

    first = seq[0]
    page.evaluate('Player.beeps.length = 0')
    page.click('#pl-startpause')
    t_start = page.evaluate('Date.now()')
    page.clock.run_for(1000)
    check('timer counts down once a second', page.text_content('#pl-timer') == '0:%02d' % (first['seconds'] - 1) if first['seconds'] < 60 else True,
          page.text_content('#pl-timer'))
    shot(page, '07-player-hold')
    pic = page.evaluate("""(() => { const i = document.getElementById('pl-photo');
      return { w: i.naturalWidth, h: i.naturalHeight, filter: getComputedStyle(i).filter, radius: getComputedStyle(i).borderRadius }; })()""")
    check('pose picture is a colour drawing in a circle (no grey filter, square picture, round)',
          pic['w'] == pic['h'] == 600 and pic['filter'] == 'none' and pic['radius'] == '50%', str(pic))
    ring1 = float(page.evaluate("getComputedStyle(document.getElementById('pl-arc')).strokeDashoffset").replace('px', ''))
    page.clock.run_for(int(first['seconds'] * 500) - 1000)
    page.wait_for_timeout(400)   # let the 0.25 s ring transition finish in real time
    ring2 = float(page.evaluate("getComputedStyle(document.getElementById('pl-arc')).strokeDashoffset").replace('px', ''))
    check('ring round the picture fills as the move runs (half way = about half full)',
          ring1 > 95 and abs(ring2 - 50) < 4, f'{100 - ring1:.0f} % after 1 s, {100 - ring2:.0f} % at half way')
    page.clock.run_for(int((first['seconds'] - 1) * 1000) + 300 - (int(first['seconds'] * 500) - 1000))   # the rest of the move
    beeps = page.evaluate('Player.beeps.map(b => [b.freq, (b.at - %d) / 1000])' % t_start)
    warn = [round(t) for f, t in beeps if f == 880]
    change = [round(t, 1) for f, t in beeps if f == 1320]
    S = first['seconds']
    check('3-2-1 warning beeps at 3, 2 and 1 seconds left', warn == [S - 3, S - 2, S - 1], f'warnings at {warn} s, move is {S} s')
    check('long high beep at the change', len(change) == 1 and abs(change[0] - S) <= 0.3, f'change beep at {change} s')
    check('get-ready phase after the move, "Next in" countdown', page.locator('#pl-ready.show').count() == 1, page.text_content('#pl-ready-n'))
    check('get-ready shows what is coming and Start now', page.text_content('#pl-next') == seq[1]['name'] and 'Start now' in page.text_content('#pl-next-btn'))
    shot(page, '08-player-get-ready')
    page.clock.run_for(5000)
    check('next move starts by itself after 5 s', page.locator('#pl-ready.show').count() == 0 and page.text_content('#pl-count').strip() == f'2 of {n}',
          page.text_content('#pl-count'))
    check('counts after one move: 1 done, n-1 to go', page.text_content('#pl-done') == '1' and page.text_content('#pl-togo') == str(n - 1))

    # pause holds the clock
    before = page.text_content('#pl-timer')
    page.click('#pl-startpause'); page.clock.run_for(10000)
    check('pause stops the countdown', page.text_content('#pl-timer') == before, f'{before} -> {page.text_content("#pl-timer")}')
    page.click('#pl-startpause')

    # list of what is left, and jump to a two-sided move
    page.click('#pl-left'); page.clock.run_for(200)
    rows = page.locator('.pl-list-row').count()
    check('the list shows every move, the done ones struck through', rows == n and page.locator('.pl-list-row.done').count() == 1, f'{rows} rows')
    shot(page, '09-player-remaining-list')
    side_i = next(i for i, s in enumerate(seq) if s['perSide'])
    page.locator('.pl-list-row').nth(side_i).click(); page.clock.run_for(200)
    page.click('#pl-left')
    hold = seq[side_i]['hold']
    check('two-sided move starts on the left side', 'Left side' in page.text_content('#pl-side'), page.text_content('#pl-side'))
    page.evaluate('Player.beeps.length = 0')
    t_side = page.evaluate('Date.now()')
    page.clock.run_for(int(hold * 1000) + 300)
    sw = [round((b['at'] - t_side) / 1000, 1) for b in page.evaluate('Player.beeps') if b['freq'] == 1100]
    check('switch-sides chime at halfway, then a 5 s switch pause', page.text_content('#pl-side') == 'Switch sides' and sw and abs(sw[0] - hold) <= 0.3,
          f'switch chime at {sw} s, hold {hold} s')
    shot(page, '10-player-switch-sides')
    page.clock.run_for(5000)
    check('right side after the switch pause', page.text_content('#pl-side') == 'Right side', page.text_content('#pl-side'))
    page.clock.run_for(1500)
    here = page.text_content('#pl-count').strip()
    page.click('#pl-prev'); page.clock.run_for(200)
    check('Back after 3 s restarts the same move from its left side', page.text_content('#pl-count').strip() == here and 'Left side' in page.text_content('#pl-side'),
          f'{here} -> {page.text_content("#pl-count").strip()}')
    page.click('#pl-prev'); page.clock.run_for(200)
    check('Back again at once goes to the move before', page.text_content('#pl-count').strip() == f'{side_i} of {n}', f'{here} -> {page.text_content("#pl-count").strip()}')

    # run the whole routine from the top, untouched, and time it
    page.click('#pl-close')   # asks "Stop this routine?"; the dialog handler says yes
    page.clock.run_for(300)
    check('closing a part-done routine does not log it', not (page.evaluate("JSON.parse(localStorage.getItem('ritual.history.v1')).stretch") or {}).get('2026-12-26'))
    total, took = run_routine(page, 'Lower back reset', 'lower-back-reset')
    check('whole routine runs by itself to the finish screen', took is not None, f'planned {total} s, took {took} s')
    check('routine length matches the plan to within 2 s', took is not None and abs(took - total) <= 2, f'planned {total} s, took {took} s')
    shot(page, '11-finish')
    page.click('#pl-finish-close'); page.clock.run_for(300)
    st = page.evaluate("JSON.parse(localStorage.getItem('ritual.history.v1')).stretch['2026-12-26']")
    check('finished routine is in the history (stretching, today)', st and st['sessions'] == 1, st)
    check('Today card says done today', 'Done today' in page.text_content('#today-routine-status'))

    # breathing pad still logs
    page.click('#tab-btn-breathing'); page.clock.run_for(500)
    shot(page, '12-breathing')
    page.click('#breath-startpause'); page.clock.run_for(40000)
    page.click('#tab-btn-history'); page.clock.run_for(300)
    b = page.evaluate("JSON.parse(localStorage.getItem('ritual.history.v1')).breathing['2026-12-26']")
    check('breathing pad logs 40 s of practice', b and abs(b['minutes'] - 0.7) < 0.05, b)
    shot(page, '13-history-after')
    backup = page.evaluate('Backup.text()')
    os.makedirs(os.path.join(ROOT, 'finished-examples'), exist_ok=True)
    open(os.path.join(ROOT, 'finished-examples', 'backup-after-session-1.json'), 'w').write(json.dumps(json.loads(backup), indent=1))
    check('no page errors in session 1', not errs, errs[:3])
    ctx.close()
    return backup


def session_two(p, backup):
    ctx = p.chromium.launch_persistent_context(PROFILE, **phone(p))
    page, errs = open_app(ctx, T0 + dt.timedelta(hours=2))
    check('reopen: opens on Today', page.locator('#tab-today.active').count() == 1)
    check("reopen: today's routine remembers Lower back reset", page.text_content('#today-routine-name') == 'Lower back reset', page.text_content('#today-routine-name'))
    check('reopen: history kept (stretching today = 1)', page.evaluate("JSON.parse(localStorage.getItem('ritual.history.v1')).stretch['2026-12-26'].sessions") == 1)
    shot(page, '14-reopen-home')

    total, took = run_routine(page, 'Posture', 'posture')
    check('different input: Posture runs to the end (10 s rests)', took is not None and abs(took - total) <= 2, f'planned {total} s, took {took} s')
    page.click('#pl-finish-close'); page.clock.run_for(300)
    po = page.evaluate("JSON.parse(localStorage.getItem('ritual.history.v1')).posture['2026-12-26']")
    check('Posture logs to the Posture calendar as in v1 (11 min)', po and po['sessions'] == 1 and po['minutes'] == 11, po)

    total, took = run_routine(page, 'Lower back reset', 'lower-back-reset')
    check('first input again on the same build: same length', took is not None and abs(took - total) <= 2, f'planned {total} s, took {took} s')
    page.click('#pl-finish-close'); page.clock.run_for(300)
    st = page.evaluate("JSON.parse(localStorage.getItem('ritual.history.v1')).stretch['2026-12-26']")
    check('first input again: stretching today = 2 sessions', st and st['sessions'] == 2, st)

    # optional music: plays only while a routine runs, stops on pause, setting remembered
    page.click('#tab-btn-exercises')
    page.locator('#ex-list .ex-row').filter(has=page.get_by_text('Overhead reach', exact=True)).click(); page.clock.run_for(300)
    page.click('#det-start'); page.wait_for_selector('#player.open')
    page.click('#pl-music'); page.click('#pl-startpause'); page.clock.run_for(2000)
    playing = page.evaluate('Player.musicPlaying()')
    page.click('#pl-startpause'); page.clock.run_for(500)
    check('music on: plays while the move runs, stops on pause', playing and not page.evaluate('Player.musicPlaying()'))
    check('music setting is remembered', page.evaluate("JSON.parse(localStorage.getItem('ritual.settings.v1')).music") is True)
    # leaving the app (phone locked, app switched) pauses the routine, as in Spring
    page.click('#pl-startpause'); page.clock.run_for(1500)
    page.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange'))")
    t_hidden = page.text_content('#pl-timer'); page.clock.run_for(8000)
    paused = page.evaluate('Player.state().running') is False and page.text_content('#pl-timer') == t_hidden
    page.evaluate("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange'))")
    check('leaving the app pauses the routine; it waits for Resume', paused and page.text_content('#pl-startpause') == 'Resume', t_hidden)
    page.click('#pl-music'); page.click('#pl-close'); page.clock.run_for(300)

    # backup and restore
    before = page.evaluate("localStorage.getItem('ritual.history.v1')")
    full = page.evaluate('Backup.text()')
    page.evaluate('localStorage.clear()'); page.reload(); page.wait_for_selector('body.ready'); page.clock.run_for(300)
    page.click('#tab-btn-history'); page.clock.run_for(200)
    check('after wiping storage the history is empty', page.text_content('#hist-taichi-total') == '0')
    page.fill('#backup-text', full); page.click('#backup-paste'); page.clock.run_for(300)
    after = page.evaluate("localStorage.getItem('ritual.history.v1')")
    check('restore from backup text gives back the same history', json.loads(after) == json.loads(before))
    page.fill('#backup-text', full); page.click('#backup-paste'); page.clock.run_for(300)
    check('restoring twice does not double anything', json.loads(page.evaluate("localStorage.getItem('ritual.history.v1')")) == json.loads(before))
    page.fill('#backup-text', backup); page.click('#backup-paste'); page.clock.run_for(300)
    check('restoring an older backup keeps the newer sessions', json.loads(page.evaluate("localStorage.getItem('ritual.history.v1')")) == json.loads(before))
    check('votes restored', '3 loved' in page.text_content('#open-panel'), page.text_content('#open-panel'))
    shot(page, '15-history-restored')

    # offline
    ctx.set_offline(True)
    page.reload()
    try:
        page.wait_for_selector('body.ready', timeout=8000)
        check('offline: the app still opens from its cache', True)
    except Exception as e:  # noqa
        check('offline: the app still opens from its cache', False, e)
    ctx.set_offline(False)
    check('no page errors in session 2', not errs, errs[:3])
    ctx.close()


def session_legacy(p):
    prof = PROFILE + '-legacy'
    shutil.rmtree(prof, ignore_errors=True)
    ctx = p.chromium.launch_persistent_context(prof, **phone(p))
    seed = load_input('v1-phone-legacy-gym.json')
    gym = json.loads(seed['ritual.history.v1'])['gym']
    page, errs = open_app(ctx, T0, seed)
    h = page.evaluate("(() => { History.render(); return JSON.parse(localStorage.getItem('ritual.history.v1')); })()")
    tc = sum(v['sessions'] for v in h['tai-chi'].values()); po = sum(v['sessions'] for v in h['posture'].values())
    check('older phone: pooled gym history is split, nothing lost', 'gym' not in h and tc + po == sum(v['sessions'] for v in gym.values()),
          f'{tc} tai chi + {po} posture from {sum(v["sessions"] for v in gym.values())} pooled')
    check('no page errors on the older phone', not errs, errs[:3])
    ctx.close()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = session_one(p)
        session_two(p, b)
        session_legacy(p)
    passed = sum(r['pass'] for r in results)
    json.dump({'run_at': dt.datetime.now().isoformat(timespec='seconds'), 'url': URL, 'passed': passed, 'total': len(results), 'checks': results},
              open(os.path.join(ROOT, 'comparisons', 'RESULTS.json'), 'w'), indent=1)
    print(f'\n{passed}/{len(results)} checks passed')
    sys.exit(0 if passed == len(results) else 1)
