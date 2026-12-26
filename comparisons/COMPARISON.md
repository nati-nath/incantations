# Spring 1.0 against Ritual 2

Spring evidence is in `reference/` (sources and dates in `reference/SOURCES.md`, the feature list in
`reference/FEATURES.md`). Ritual evidence is in `comparisons/ours/` and in `comparisons/RESULTS.json`
(62 checks from `tests/e2e.py`, all pass). The side-by-side pictures are in `comparisons/side-by-side/`.

"Verified" means there is evidence from both apps. "Ours only" means Ritual is tested but Spring's side
is only described in text, not seen or heard.

## Your workflow, one action per row

| # | Action | Visible result in Ritual 2 | Spring evidence | Ritual evidence | Status |
|---|---|---|---|---|---|
| 1 | Open the app | Today tab, every time (even if you left it on another tab) | video 0001 | `ours/01-home.png`; check "opens on Today" | Verified |
| 2 | Read the motivational line | Today's incantation, votes kept (3 loved, 2 removed in the test input) | n/a (Ritual only) | `ours/01-home.png` | Verified |
| 3 | See the streak and the week | Streak chip, week ticks on today's card | video 0001 | `ours/01-home.png`, `ours/14-reopen-home.png` | Verified |
| 4 | Browse by area | 12 tiles incl. Tai chi, Neck, Upper back, Hips, Hamstrings, Lower back | video 0003 | `ours/01b-home-browse-by-area.png` | Verified (square tiles, Ritual style) |
| 5 | Open an area | Its moves, Start all, plus 5 and 10 min versions | video 0004 (5 / 10 / 15 min) | `ours/03-area-lower-back.png` | Verified; Ritual offers 5, 10 and "all" instead of 15 |
| 6 | See every exercise | Exercises tab: 8 routines + tai chi + posture, then all 77 moves | appstore/03 (412 moves) | `ours/04-exercises-tab.png` | Verified |
| 7 | Search and filter | Search box, area chips, No equipment / No floor / Gentle / In my routine | appstore/03 | `ours/04b-exercises-search.png`; "No floor" check | Verified; no Type / Position / Equipment drop-downs |
| 8 | Look at one move | Animation, cue, caution, source, Start, + My routine | website/05 | `ours/05-exercise-detail.png` | Verified |
| 9 | Start a move from the Exercises tab | Player with that move alone, "1 of 1" | website/05 ("Try it") | check "plays that one move" | Verified |
| 10 | Follow the pose | Pose picture is the largest element: 39 % of the screen (Spring about 23 %) | website/04 | `ours/07-player-hold.png`; size check | Verified |
| 10b | See a person, not a stick figure | Coloured drawing of a person on a pastel circle, ring round it fills as the move runs (half way = 51 %) | user-screenshots/04, video-frames/0014 | `ours/07-player-hold.png`; picture and ring checks | Verified |
| 11 | See moves done, total, and what is left | "0 done · 9 to go · 9 total"; tap for the list, done moves struck through | website/04 ("x of N", list button) | `ours/09-player-remaining-list.png` | Verified |
| 12 | Pause, back, forward | Pause holds the timer; Back restarts after 3 s, else goes to the move before; Next | help 5.14, 5.15 (described) | pause and Back checks | Ours only for Back rules |
| 13 | Countdown | m:ss, one step a second | video t=7.27 to 9.80 s, one step a second | check "0:44" after 1 s | Verified |
| 14 | Countdown sound | Beeps at 3, 2, 1 s left (measured 42, 43, 44 s of a 45 s move), long high beep at 45.0 s | help: soft 3-2-1 tick, chime at each change (described, demo has no sound) | `RESULTS.json` | Ours only (Spring's sound not heard) |
| 15 | Music | "Music on": quiet built-in pad while the routine runs, stops on pause, remembered | help: background sounds, off by default (described) | music checks | Ours only |
| 16 | Get ready between moves | "Next in 5..1" over the next pose, Start now, auto start at 5 s | video 0010, 0012; help: 5 s | `ours/08-player-get-ready.png`; check | Verified |
| 17 | Two-sided move | "Left side · switch at halfway", double chime at halfway (measured 29.8 s into a 30 s hold), 5 s "Switch sides", "Right side" | appstore/02; help: 5 s switch pause | `ours/10-player-switch-sides.png`; checks | Verified |
| 18 | Leave the app mid-routine | Pauses and waits for Resume | help 5.17 (described) | check | Ours only |
| 19 | Finish | "Routine complete", minutes, streak, week ticks | video 0019 | `ours/11-finish.png` | Verified |
| 20 | Stop early | Not logged | help 5.16 (described) | check | Ours only |
| 21 | Whole routine timing | Lower back reset: plan 520 s, ran 521 s (the test steps 1 s at a time); Posture: plan 660 s, ran 660 s | help: 5 to 15 min routines | `RESULTS.json` | Verified (lengths in range) |
| 22 | Breathing pad | Unchanged; logs to History | Spring has none (FEATURES 10.2) | `ours/12-breathing.png`; check | Kept, no Spring match |
| 23 | Keep history | v1 data read as it is; kept after quit and reopen; backup and restore without doubling | help: history kept on device and iCloud | `ours/02-history-v1-data.png`, `ours/15-history-restored.png`; checks | Verified in the browser; not yet on your iPhone |

## Spring features not built

AI routine builder, badges, streak freezes, seven chime styles, eight background sounds (one built-in
pad instead), the per-move hold stepper and swap, Type / Position / Equipment drop-downs, iCloud sync,
widgets and Apple Health. None of them is in your workflow; ask if you want one.

## Not verified here

- Sound on the iPhone itself, and that it plays over Spotify. The test counts each beep the app makes,
  but a headless browser has no speaker. iOS 17+ is needed for the beeps to mix with other audio.
- The real home screen app on your iPhone (storage, Save to Files from the share sheet).
- Spring's own sounds: the demo video has no audio track.
