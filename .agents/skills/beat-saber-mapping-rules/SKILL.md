---
name: beat-saber-mapping-rules
description: Use when deciding or judging Beat Saber note patterns, parity, flow, resets, doubles, stacks, arcs, chains, walls, bombs, vision blocks, note density, NJS, offset, reaction time, lighting or what each difficulty level should feel like.
---

# Mapping rules

The numbers that matter while planning, editing or reviewing. Full rulebook with sources, pattern lists and statistics: `docs/mapping-craft.md`. File format and server rules: `docs/format-and-upload.md`. Human statistics: `docs/corpus-notes.md`.

## Notation

Lanes 0-3 left to right, rows 0-2 bottom to top. Left hand red (`c` 0), right hand blue (`c` 1). Cuts: 0 up, 1 down, 2 left, 3 right, 4 up-left, 5 up-right, 6 down-left, 7 down-right, 8 any. Text form in this repo: `R31ur` = right hand, lane 3, row 1, cut up-right.

## Never

| Rule | Limit |
|---|---|
| Parity | each hand alternates down-type and up-type cuts. A repeat (reset) only after a long rest; on Easy and Normal also on purpose, with 0.9 s or more |
| Wrist turn between two cuts of one hand | up to 45 degrees at speed, 90 only with 0.3 s (Expert) to 0.5 s (Normal) |
| Handclap | same beat, neighbouring cells, arrows facing each other or both leaving |
| Saber path | no other-colour note within 2 cells before the cut, 1 after it |
| Vision | no notes in the two middle cells (lanes 1-2, row 1): they hide what follows |
| Walls | never on a note, never over both middle lanes, dodge side changes 0.9 s apart |
| Start and end | first note at 2 s or later; about 2 s of music after the last (1.2 s if the user fixes the ending) |
| Unheard notes | every note sits on something audible |

## Per difficulty

| | Easy | Normal | Hard | Expert | Expert+ |
|---|---|---|---|---|---|
| notes per second, target | 1.3 | 2.0 | 3.1 | 4.4 | 5.2-5.8 |
| human median (p10-p90) | 1.5 (1.1-2.2) | 2.2 (1.7-3.0) | 3.2 (2.5-3.8) | 3.9 (3.2-4.9) | 4.7 (4.0-5.9) |
| same hand, fastest | 700 ms | 590 ms | 355 ms | 180 ms, briefly | 180 ms |
| NJS / reaction ms | 10 / 1200 | 12 / 1020 | 14 / 850 | 16 / 710 | 18 / 610 |
| cuts | up, down, a few sideways | + diagonals | + 1/2 beats, dodges | + stacks on accents | + bursts, stacks in choruses |
| crossed hands | never | almost never | almost never | rarely, wide | sometimes |
| one hand up, one down | never | almost only for doubt | rarely | yes | yes |

Offset is computed from NJS, tempo and reaction time (`njs_offset` in `bsagent/package.py`); never copy it between songs.

## What makes it good

- **Emphasis**: strong beats fall downwards; two hands on chorus entries, snare accents and gesture words. If everything is a double, nothing is.
- **Contrast**: choruses gain doubles, height and light more than speed.
- **Memory**: a returning section returns with the same rhythm and gestures. Never the same bar twice in a row.
- **Hands**: right-hand down cuts live at lane 2 row 0, up cuts at lane 3 row 1 or the top row; diagonals point outwards. Mirror for the left.
- **Beginners**: one steady pulse per section (beats 1-3, or 2-4 where the claps clearly lead), no crossed arms, no hole longer than 2.5 s while the music is loud.
- **Trails** (arcs) start on the last cube of a stack, end on the next note of the same hand, and no wall crosses them.
- **Lights**: one dominant colour per section, blackout before the drop, everything at once on it, off events on purpose, nothing faster than half a beat. No strobes.
- Chains and bombs: skip them. ScoreSaber forbids chains and most curated maps have none.
