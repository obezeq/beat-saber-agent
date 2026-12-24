---
name: plan-and-build-map
description: Use when writing or changing songs/<slug>/song.py, building or packaging a map, tuning density, doubles, accents, patterns or difficulty, making a cover, or when a build drops notes, feels monotonous, flat or too hard.
---

# Plan and build

`song.py` holds the musical decisions; the engine turns them into five difficulties. Better maps come from better decisions there, not from more code. `bsagent/data/demo/` is a small complete example (`python -m bsagent demo` turns it into a playable song); finished songs in `songs/`, when there are any, are larger ones.

## Write the plan

`python -m bsagent new` creates it. Vocabulary and defaults: `bsagent/plan.py`.

```python
sections=[
 section('Verse 1', 8, 16, 'verse', 0.4, VERSE, 0.30),                      # name, first bar, end bar, motif, energy, focus, density
 section('Stop', 23, 24, 'stop', 0.2, VOX, 0.45, mb=1),
 section('Chorus 1', 24, 40, 'chorus', 0.9, CHORUS, 0.88, mb=8, walls='sides'),
 section('Chorus 3', 74, 88, 'chorus', 0.92, CHORUS, 0.88, mb=8, phase=2),  # its melody already started 2 bars earlier
]
```

| Decision | How |
|---|---|
| `motif` | every return of a section shares the name, so rhythm and patterns come back. Different melody, different name, even if both are verses |
| `mb`, `phase` | bars until the melody repeats, and how many of them are already gone when the section starts. Read them from the `form` lines of `analyze`; lengths such as 12 or 14 exist, and a chorus can start at `phase=2`; sections with the same motif share the same `mb` |
| `density` | same value for every chorus. The last one grows with `double_ratio=BIG`, not with speed |
| `energy` | drives emphasis and light. Chorus 0.85-1.0, verse 0.35-0.6, voice alone 0.15-0.3 |
| `focus` | `VOX`, `VGTR`, `VCLAP`, `VERSE`, `CHORUS`, `RIFF`, `STOMP`, or your own `dict(vocal=..., snare=...)` |
| `accents` | first beat of each chorus, big entries, final hit. They become two-hand hits on every difficulty. Leave one out when a strength-3 `shrug` falls within 3 beats: the hook is the big moment |
| `pins` | hits you want played that need no double (pick-up kicks, fills). A strong wish: ignored off the grid of the level or next to an accent or gesture |
| `bursts` | the one or two fast hooks that make Expert+ special, 4-5 quarter-beat notes |
| `silences` | real stops; notes and lights go out |
| `dodges` | `sway(bar, n)` in the most danceable part |
| `pad_beats` | first note at 2 s or later. Multiple of 4 |
| `labels` | difficulty names shown in the game; empty means Easy to Expert+ |
| `gain`, `limit`, `tail` | `analyze` suggests the gain; output near -9 LUFS, shown by `package`. Keep `limit=True` |
| `environment` | pre-Weave stages only, newer ones ignore these lights. List in `docs/format-and-upload.md` section 5 |
| `colors` | `left`, `right` (notes), `light_left`, `light_right`, `boost_left`, `boost_right`, `wall`: RGB from 0 to 1. Walls and lights far in hue from both notes: a teal wall hides teal notes. Then `package` and `preview` on a wall |

## Build and package

```bash
python -m bsagent build <slug>                 # 2-5 min for all five; --diffs Easy Normal to try one group first
python -m bsagent cover <slug>                 # renders cover.html: original art, never the official cover
python -m bsagent package <slug>               # hand edits, walls, current light show, audio, cover -> maps/
python -m bsagent check <slug> --no-external   # fast loop
```

Build Easy and Normal first: they are quick and show most planning mistakes. `package` and `check` need all five; read a first build with `python -m bsagent view <slug> Easy --trial work/<slug>/built`.

Colors, light cues, `walls='sides'`, gain, cover, `map_end` and hand edits need only `package`. Gestures, holds, sections, accents, `dodges` and doors need `build`: `package` warns when the plan is newer than the notes. Without `work/<slug>/built`, `package` only adds the music to the finished notes and ignores your changes until you build.

**A build after any musical change gives new notes**, and hand edits stop fitting: `package` refuses, without touching `maps/`, until they are redone. Finish plan and lyrics before editing by hand. With nothing changed, a build gives the same notes.

## Read the numbers

| `build` or `check` says | Change |
|---|---|
| accents with `s` or `-` | one hand could not reach it: look for the beat in `fixes`, move or remove the neighbour |
| doubles louder in quiet sections | raise `energy` of the chorus, lower the verse's |
| longest loud gap over 1.6 s (2.5 s on Easy) | raise `density`, or give the section the right `focus` |
| chorus rhythm overlap under 0.8 on Hard and up | choruses have different `density`, `mb` or `phase`. 0.55-0.75 is normal on Easy and Normal |
| `fixes=[... 'dropped']` | two musts too close for one hand; remove one |
| claps covered low on Hard and up | `focus` lacks snare |
| notes per second above the target (block `compare`) | lower `density`, or cap one level: `nps=dict(ExpertPlus=5.6)` |
| Easy with over a third of two-hand hits | lower some cues to strength 2 |
| gestures in the wrong shape | parity: move the cue half a beat, lower a neighbour's strength, or fix by hand |

`fixes` and lyrics misses are in song beats, `rules` in map beats (song beat + `pad_beats`), the loud gap in song bars.

## Harder than Expert+

A map has five levels, so a harder one replaces Expert+; to keep both, make a second song folder. Per section: `nps=dict(ExpertPlus=8)`, higher `double_ratio` and `multi_ratio`, more `bursts`, and `njs=dict(ExpertPlus=(20, 560))` in the plan (note speed, reaction ms). Then `build --diffs ExpertPlus`: the other levels keep their notes and edits, those of Expert+ have to be redone. Tell the user nobody has tested it at that level.

## Changing the engine

Per-difficulty behaviour lives in `bsagent/engine/config.py`, tuned against 77 human maps and calibrated against curated ones. Change it only when every song shows the same problem, and never rebuild finished songs in place, their hand edits would stop fitting. Compare in a copy of the repository: `demo`, `build demo`, then the numbers it prints against `docs/history.md`. Behaviour that changes notes goes behind `plan['engine']`, as version 2 did: songs made before it stay on `engine=1`.

## Mistakes already made here

- Choosing always the likeliest pattern gave 68 % of notes in one cell. `temp` keeps variety; do not lower it below 0.6.
- Asking for doubles by ratio alone left the biggest hits as single notes. Use `accents`.
- Building ten difficulties at once on a busy machine tripled the time. `--jobs 3` when something else is running.
