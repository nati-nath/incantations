# Ritual

Daily practice in one page: **Today** (incantation, today's routine, browse by area), **Exercises**, **Breathing**, **History**. Built to be
added to an iPhone home screen, where it opens full screen with no browser chrome and works
offline once loaded. More tabs may get added later — the structure below is built for that.

Live at **https://nati-nath.github.io/incantations/** — the GitHub repo is still named
`incantations` (renaming it would change this URL and break the home screen shortcut until
re-added), even though the app and the local folder are now called Ritual.

## Incantation tab

Shows one incantation a day. Not at random, and not from the date — it's a **rotation**: the
app walks `incantations/incantations.json` in file order, one line per day, wrapping back to
the top at the end. So every line is seen exactly once per cycle, currently 103 days.

The position is stored on the device rather than derived from the date, so editing the
collection never changes the line already showing for today.

**♡ Love it** marks a line. **✕ Not for me** drops it out of the rotation immediately. Both are
stored on the device only, never in this repo. The counter at the bottom opens a panel with a
Copy button that exports the rejected ids, so they can be deleted from the JSON for good — the
only way votes make it off the phone, deliberately, so nothing about what you rejected is ever
published.

103 lines, each tagged with a `category` recording how well-sourced it is:

| category | count | what it is |
|---|---|---|
| `incantation` | 6 | Robbins' own incantations, from his event manuals |
| `primary-question` | 1 | His stated Primary Question |
| `winners-creed` | 10 | The Winner's Creed from a Life Mastery manual, adapted from Napoleon Hill |
| `quote` | 31 | Robbins speaking or writing, usable in the first person |
| `event-manual` | 33 | Quotes by **other** people, collected in his manuals |
| `circulating-online` | 22 | Widely shared in Robbins-adjacent lists but **not traceable to him** |

The last group is shown in gold in the app labelled "Widely shared, but not traceable to
Robbins", rather than being passed off as his. Sourced chiefly from
unleashyourinnerstrength.com, which reproduces material from Unleash the Power Within, Date
With Destiny, Wealth Mastery, Life Mastery and Leadership Academy manuals.

## Version 2 (branch `v2-spring`): Today, Exercises, player

The layout follows the Spring stretching app. The look is a light, iOS-style theme: the system
font (rounded for headings and numbers), white rounded cards on a soft grey ground with a pale
wash of colour at the top, pill buttons in system blue, and a floating tab bar.

- **Today** is always the first screen when the app opens. From the top: greeting and date, a
  streak chip (days in a row with any practice), the daily incantation (same rotation and
  votes as before), today's routine card (the last routine you finished, else tai chi) with
  Start and the week's ticks, then **Browse by area**: Tai chi, Neck, Shoulders, Upper back,
  Chest, Lower back, Hips, Hamstrings, Quads and hip flexors, Calves and ankles, Wrists, Full body.
  An area opens its moves with Start all, plus shorter 5 and 10 minute versions.
- **Exercises** lists every routine and every move (77: 53 stretching moves, the 15 tai chi
  moves and the 9 posture moves). Search, area chips, and quick picks: No equipment, No floor,
  Gentle, In my routine. A move opens a detail sheet: animation, cue, caution, source, Start
  (that move alone) and + My routine (your own routine, kept on the device).
- **The player** opens full screen. Most of it is the pose picture. Under it: the cue, the
  countdown, Next up, then done / to go / total. Tap that bar for the list of every move, with
  the done ones struck through; tap a move to jump to it. Back, Pause, Next. Between moves
  there is a 5 s get-ready ("Next in 5... 1", Start now). A move done on each side runs left,
  a 5 s switch pause, then right. Leaving the app pauses it. ✕ stops it; a routine only counts
  once it is finished.
- **Sound**: 3, 2, 1 short beeps before each change and a long high beep at the change, as
  in version 1; a double chime when you switch sides. "Music on" adds a quiet built-in pad
  (generated, nothing downloaded) that plays only while the routine runs. Both mix with
  Spotify (iOS 17+); the ring/silent switch mutes them.
- **Breathing** is unchanged.
- **History** keeps every version 1 record (same storage keys, read as they are). It adds a
  Stretching calendar, a Recent list and **Keep your history**: Save backup (on the iPhone,
  the share sheet offers Save to Files), Copy as text, and Restore. Restore merges: it never
  doubles a day and never removes newer sessions.

### Why history got lost, and what stops it now

An iPhone keeps a home screen app's storage only while its icon exists. Deleting the icon
(often done to get a fresh copy after a change) deletes the history with it. Version 2 fixes
this two ways: a service worker (`sw.js`, network first) brings each update in on the next
open, so the icon never needs to be re-added; and the backup above survives even a deleted icon.

### Exercise library

`exercises/library.json`, built from `research/exercise-library.json` (sources and dosage
guidance in `research/exercise-sources.md`: NHS, CSP, Harvard Health, Cleveland Clinic, ACE,
ACSM). Holds are 30 s a side by default and 40 to 60 s for flows, in line with ACSM's 10 to
30 s holds and about 60 s per muscle group. Eight routines: Morning wake-up, Desk break, Lower
back reset, Hips and hamstrings, Neck and shoulders, Bedtime wind-down, Full body 10, Typing reset.
### Pictures

Every move (tai chi, posture and library, 77 in all) is a flat, coloured drawing of a person on a
pastel circle, one colour per body area, drawn by `gym/make-people.py`. Every move shows the same
person: a woman with light brown hair in a ponytail; only her clothes change from move to move.
Each pose goes through an `adult()` step that sets adult proportions (body, head, arm and leg
lengths) and keeps a hand on whatever it touches (head, leg, floor, wall, chair or table). The poses come from the joint positions in
`gym/make-illustrations.py` (tai chi, posture) and `gym/make-library-illustrations.py` (library);
those two files no longer draw anything themselves. In the player, a ring round the picture fills
as the move runs (blue for a move, violet for get ready). To change a picture, edit the pose and run
`python3 make-people.py <name>` in `gym/`.

## Tai chi and posture routines

Unchanged from version 1. **Tai chi**: 15 movements, a minute each, back to back, from
`gym/tai-chi.json`, after the Wildcard Wellness [20 Minute Tai Chi, Qi Gong & Bodyweight](https://youtu.be/vYrys9ddtA0)
workout. **Posture**: 13 steps with a 10 s rest between them, from `gym/posture.json`, built from two
Jeremy Ethier videos, [FIX YOUR SIT](https://www.youtube.com/watch?v=RqcOCBb4arc) and
[Unlock Your Sh*t](https://www.youtube.com/watch?v=XWQvmh_INTQ). They log to their own History
calendars, as before.

## Breathing tab

A repeating inhale / hold / exhale / hold cycle, driven by `breathing/presets.json`. Any phase
set to 0 seconds is skipped — that's how 4-7-8 (no second hold) and coherent breathing (no
holds at all) reuse the same four-number shape. Presets are just quick-fill buttons; the
steppers are the actual source of truth, and your last-used seconds are remembered on the
device.

## Files

```
index.html                markup for every tab, the player and the sheets
css/app.css               all styles
js/                       store.js (storage, backup), incantation.js, history.js, breath.js,
                          library.js (exercises and routines), player.js, app.js (tabs, Today, Exercises)
sw.js                     offline copy, network first
manifest.webmanifest      app name and colours for the home screen
icon-180.png, icon-512.png, make-icon.py   home screen icons
incantations/incantations.json   the collection. File order is rotation order. `id` is permanent
gym/tai-chi.json, gym/posture.json   the two version 1 routines (posture now also names an area per move)
gym/photos/               animated pictures (600x600, round): tai-chi/, posture/, library/, each with thumbs/
gym/make-people.py        draws the pictures; poses are in make-illustrations.py and make-library-illustrations.py
exercises/library.json    the stretching library and its routines
breathing/presets.json    named breathing techniques
research/                 the research behind the library, with sources
tests/                    e2e.py (whole workflow on a phone-sized browser), smoke.py, inputs/
comparisons/              screenshots of this build and RESULTS.json from the last e2e run
```

## Running it locally

It must be **served**, not opened as a file, because a browser will not let a local file read
another local file:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000

## Changing the incantation collection

```bash
# 1. edit incantations/incantations.json: add a line, or delete ones you rejected on the phone

# 2. check the JSON still parses
python3 -m json.tool incantations/incantations.json > /dev/null && echo valid

# 3. publish
git add -A && git commit -m "prune the collection" && git push
```

The live site updates about a minute later. Close and reopen the phone app to get past the cached copy.

Rules:

- **Never renumber `id`.** The device's keep/remove votes refer to ids, so renumbering silently
  reassigns your votes to the wrong lines.
- File order is rotation order. Reorder freely, it will not move the line already showing today.
- Adding at the end is safe; it gets reached at the end of the current cycle.
- To act on the votes stored on a device, open the counter at the bottom of the app, tap Copy, and
  use the exported `remove ids: ...` list to delete those entries here.
