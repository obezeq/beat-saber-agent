# Corpus notes: how good human mappers build pop / rock Beat Saber maps

Generated 2026-12-23 from 77 maps on BeatSaver (API: https://api.beatsaver.com, docs https://api.beatsaver.com/docs).
Machine-readable versions: `bsagent/data/corpus_stats.json` (all distributions), `bsagent/data/pattern_model.json` (transition / double / context / sequence counts).
Rebuild: `python3 -I scripts/corpus_stats.py CORPUS_DIR OUT_DIR --tables tables.md`. The downloader is not included: fill CORPUS_DIR by hand as the script describes. Only aggregate statistics are stored; no map is reproduced.

## Selection

- BeatSaver `/search/text`, curated or verified mappers, tags pop / rock / dance / alternative / indie / punk / funk-disco, BPM 90-180, no Noodle / Mapping Extensions, `automapper=false` and `declaredAi=None`, uploaded 2021+, 2-5 min, all five Standard difficulties, score >= 0.92 with >= 100 votes (>= 60 for 2025+). In practice the lowest score used is 0.955 and the fewest votes 131.
- Max 4 maps per mapper (one mapper has 6 because of the Latin-pop set). 48 mappers, 71 of 77 maps curated. Families: 32 rock/alternative, 29 pop, 11 dance, 5 Latin.
- Off-genre tags (metal, techno, J-pop, nightcore, speedcore, ...) excluded, plus 4 happy-hardcore / nightcore maps removed by hand (2ae82, 1d082, 2df72, 478a6).
- Easy has 74 maps: 3 maps ship an empty placeholder Easy (327bc, 35a0b, 37c24).

## Checks done

- Notes, bombs, walls, NJS and offset match the BeatSaver API record exactly on all 385 difficulties.
- Note times: the API's `seconds` equals (last note - first note) on most maps (median difference 0.0002 s). Where it differs on maps with tempo changes, the API ignores BPM events: for 3c853 and 489c8 its implied last note falls after the end of the audio, ours does not. **Consequence: BeatSaver's displayed length / NPS is slightly wrong for maps that contain BPM events.**
- Left and right hands are near-perfect mirrors of each other in every histogram, although they are parsed independently.
- Older maps carry a constant beat offset or editor-only BPM changes. Beat-position numbers use a per-map phase alignment and skip maps with no single phase; gap-based numbers do not need it.

## What to copy: headline findings

1. **Direction vocabulary is small and hand-specific.** Right hand forehand cuts are 1 (down) and **6 (down-left)**, not 7: on ExpertPlus 23.3% / 18.1% / only 5.3% for dir 7, and 90% of the dir-7 cuts sit in lane 3. Backhand cuts are 0 (up) and 5 (up-right): 24.3% / 18.8%. Dir 4 is 1.8%. The left hand is the exact mirror (1 + 7 down, 0 + 4 up). Diagonals go from about 10% of swings on Easy to about 44% on ExpertPlus.
2. **Position is tied to direction.** Right hand: down = lane 2 (lane 3 second), bottom row 87-99%. Down-left = lane 1 bottom (68-77%). Up-right = lane 3, middle row. Up = lanes 2-3, any row, and moving to the top row as difficulty rises (28% on Easy, 58% on ExpertPlus). The middle row centre (lanes 1-2, row 1) is almost empty: about 2% of notes (it is the vision-block area).
3. **Backbone transitions (right frame):** `2,0,1 <-> 3,1,0`, `2,0,1 <-> 3,1,5`, `2,0,1 <-> 2,2,0`, and from Hard up `1,0,6 <-> 3,1,5`. But no single transition exceeds about 9% of the total from Normal up, and about 5% on ExpertPlus. Variety is normal; a generator that repeats its top transition more than that will feel robotic.
4. **Flow holds.** Forehand/backhand alternation has a per-map median of 100% on Easy to Expert and 99.4% on ExpertPlus. Under 300 ms, true resets (0-45 degree turn) are 0.0-0.1%. Never repeat a direction on one hand below about 450 ms. 90 degree turns are 0.4-1.5% at 200-300 ms and 3-8% at 450-700 ms.
5. **Easy is bimodal.** Its median alternation is 100%, but p10 is 61%: a minority of mappers deliberately use down-down "neutral" patterns, as the BSMG downmapping guide recommends for official-style Easy (https://raw.githubusercontent.com/bsmg/wiki/master/wiki/mapping/downmapping.md). Above 700 ms on Easy, 11% of transitions are resets. BeatSaver's own parity checker reports errors on 21 of 74 Easy maps, against 1 of 77 Expert maps. Both styles are accepted; full flow is the safer choice because it also passes the checker.
6. **Two-handed structure.** Consecutive hits alternate hands about 65% of the time on Easy (49% on ExpertPlus); same-hand repeats are about 17%, and the rest involve doubles.
7. **Doubles:** 11-12% of hit events on Easy / Normal, 13% on Hard, 15% on Expert, 22% on ExpertPlus. On Easy half are exact mirror images, mostly `L1,0,1|R2,0,1`. On ExpertPlus only 15% are; 41% are scissors (one hand up, one down). Hands are one lane apart in 54-74% of doubles. Hands in the same column or crossed: under 2% up to Normal, 2.3% on Hard, 5.4% on Expert, 11.7% on ExpertPlus.
8. **Extras are rare.** Multi-note swings: 0% on Easy and Normal, 1% on Hard, 2% on Expert, 4% on ExpertPlus (medians). Dot notes 0-1.4%. The median map uses no arcs, no chains and about 1 bomb per minute on ExpertPlus only. The median map has 20 walls per minute, nearly all of them edge decoration; dodge and crouch walls have a median of 0.

## Same song, five difficulties

- Notes relative to ExpertPlus: Easy 33%, Normal 46%, Hard 65%, Expert 84% (medians).
- **Lower difficulties are rhythmic subsets.** 97% / 96% / 98% / 99% of a difficulty's hit times also exist in the next one up. Do not invent rhythms downstairs.
- **What gets dropped is off-beat material.** Of ExpertPlus hits on the beat, Easy keeps 61%, Normal 79%, Hard 87%, Expert 93%. Of 1/2-beat hits: 17 / 29 / 65 / 86%. Of 1/4-beat hits: 11 / 17 / 38 / 69%.
- **Accents survive.** ExpertPlus doubles keep a hit 68 / 84 / 94 / 97% of the time, against 28 / 41 / 64 / 83% for singles. They often thin to a single note, though: when kept, only 18 / 25 / 32 / 54% stay doubles.
- **Poses are re-authored, not copied.** When a single ExpertPlus hit survives, the same hand plays it only 50-64% of the time (50% is chance), with the same direction 22-50% of those. Rebuild flow per difficulty from the kept rhythm.
- 16-beat density curves of the lower difficulties correlate 0.61-0.84 with ExpertPlus: same energy shape, but flattened.
- Main rhythmic unit between hits: Easy 1 and 2 beats, Normal 1 beat, Hard 1/2 then 1, Expert and ExpertPlus 1/2, with 1/4 at 12% and 19%. **It depends on BPM:** at 90-109 BPM ExpertPlus uses 36% 1/4 gaps, at 150-180 only 7%. NPS is nearly constant across BPM, so pick subdivisions to hit the NPS target, not the other way round.

## Chorus versus verse (22 maps whose own mapper bookmarks label both)

- **Choruses are not much denser.** Per-map chorus / verse NPS ratio has a median of 1.07 on Easy, 1.04 on Normal, and 1.01-1.02 from Hard up (ExpertPlus middle half: 0.93-1.07). First and last choruses have the same density (ratio 1.00 to 1.02).
- What changes is **emphasis**: more doubles (paired median +1.4 to +5.5 points; group medians on Hard 25% against 11%), somewhat more top-row and wider movement on Expert (+5.9 points, +0.09 cells), more diagonals on ExpertPlus (+4.5 points), and about **1.3x the lighting events** (wide spread, middle half 0.8-2.7). 1/4-beat runs do not increase; on ExpertPlus group medians they are even a bit more common in verses (14% against 20% of gaps).
- The real contrast is with **intros (0.74-0.87x the map's mean NPS)** and breaks. Across 16-beat blocks the quiet p10 is about 0.76x the mean and the loud p90 about 1.2x. The densest 8 s sits anywhere between 10% and 87% of the song, median 42-48%.
- With only 22 labelled maps, treat differences of a few points as directional.

## Suggested generator targets

These are my reading of the p25-p75 bands (Easy pulled toward p10-p50 because it must suit absolute beginners). They are recommendations, not measurements.

| | Easy (noob) | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| NPS overall | 1.1-1.5 | 1.9-2.4 | 2.8-3.4 | 3.6-4.4 | 4.4-5.3 |
| Peak NPS, 4 s | <= 2.5 | <= 4 | <= 5.25 | <= 7 | <= 8.5 |
| Fastest same-hand gap | >= 500 ms | >= 400 ms | >= 280 ms | >= 230 ms | >= 200 ms (rare 170) |
| NJS | 10 | 12 | 14 | 16 | 18 |
| Reaction time (set the offset from this) | 1000-1200 ms | 900-1050 ms | 750-850 ms | 650-720 ms | 580-640 ms |
| Double events | 6-12% | 7-15% | 8-18% | 10-20% | 15-28% |
| Diagonal swings | <= 5-10% | 10-20% | 25-30% | 33-38% | 42-48% |
| Stacks / sliders | 0% | 0-1% | 0-3% | 1-4% | 2-7% |
| First note / tail silence | >= 1.7 s / >= 2 s | same | same | same | same |

## Limits

- "Human" relies on BeatSaver's `automapper` / `declaredAi` flags; not independently verified.
- Pooled histograms weight long, dense maps more. Percentile tables weight every map equally.
- Swings are grouped at 70 ms; head-note choice in stacks follows the cut direction. Angle offsets on v3 / v4 notes are ignored.
- Dodge / crouch wall detection is a geometric heuristic. BeatLeader stars were available for only 3 of the maps, so they are not reported.
- Half-jump formula follows https://raw.githubusercontent.com/KivalEvan/BeatSaber-Deno/main/src/beatmap/helpers/njs.ts.

# Tables

### Density: median (p10-p90)

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| NPS overall | **1.54** (1.10-2.21) | **2.20** (1.67-3.02) | **3.15** (2.50-3.79) | **3.89** (3.16-4.91) | **4.68** (3.97-5.91) |
| Peak NPS 4 s | **2.50** (2.00-3.50) | **3.50** (2.75-4.50) | **4.75** (4.00-6.25) | **6.25** (5.00-7.75) | **7.50** (6.00-9.60) |
| Peak NPS 8 s | **2.25** (1.62-3.25) | **3.25** (2.50-4.00) | **4.38** (3.62-5.55) | **5.50** (4.62-7.15) | **6.75** (5.45-8.68) |
| Swings/s per hand | **0.77** (0.55-1.10) | **1.09** (0.84-1.50) | **1.53** (1.24-1.88) | **1.92** (1.58-2.33) | **2.27** (1.88-2.78) |
| Peak swings/s one hand, 4 s | **1.50** (1.00-2.00) | **2.00** (1.50-2.50) | **2.50** (2.25-3.25) | **3.25** (2.75-4.00) | **3.75** (3.00-4.75) |
| Hit events/s | **1.35** (0.95-2.04) | **1.89** (1.47-2.66) | **2.71** (2.10-3.41) | **3.35** (2.69-4.02) | **3.75** (3.06-4.53) |

### Jump settings

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| NJS | **10.00** (9.30-14.00) | **12.00** (10.00-14.00) | **14.00** (12.00-16.00) | **16.00** (15.00-17.00) | **18.00** (16.00-19.00) |
| Offset (beats) | **0.00** (-0.94-0.75) | **0.00** (-0.95-0.50) | **-0.20** (-0.67-0.26) | **-0.38** (-0.66-0.12) | **-0.50** (-0.80-0.09) |
| Half-jump (beats) | **2.60** (1.70-3.30) | **2.20** (1.58-2.75) | **1.80** (1.33-2.25) | **1.50** (1.19-1.94) | **1.30** (1.08-1.71) |
| Jump distance | **24.83** (20.42-31.17) | **24.00** (20.88-29.10) | **22.71** (21.00-26.77) | **22.40** (19.99-25.67) | **21.35** (19.68-24.45) |

### Timing (ms / s)

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| Reaction time ms | **1169** (808-1615) | **980** (765-1297) | **800** (685-992) | **686** (615-848) | **600** (554-700) |
| Same-hand gap p5 ms | **522** (371-937) | **416** (255-552) | **283** (214-411) | **240** (192-349) | **217** (170-262) |
| Same-hand gap min ms | **453** (243-736) | **306** (214-478) | **234** (165-327) | **200** (128-250) | **156** (113-231) |
| Same-hand gap median ms | **1094** (750-1832) | **818** (532-1115) | **517** (429-718) | **433** (352-534) | **366** (234-472) |

### Edges and rests

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| First note s | **2.29** (1.72-6.92) | **2.29** (1.73-5.58) | **2.24** (1.73-5.06) | **2.24** (1.73-4.71) | **2.24** (1.73-5.06) |
| Tail silence s | **3.89** (1.72-8.38) | **3.60** (1.63-7.86) | **3.58** (1.65-7.86) | **3.74** (1.65-7.86) | **3.56** (1.55-7.86) |
| Longest gap s | **2.40** (1.81-7.83) | **2.34** (1.54-7.78) | **2.28** (1.32-6.93) | **1.94** (0.93-4.50) | **1.94** (0.91-3.91) |
| Rest share (gaps > 1.5 s) | **0.08** (0.01-0.27) | **0.04** (0.01-0.16) | **0.03** (0.00-0.10) | **0.02** (0.00-0.08) | **0.02** (0.00-0.06) |

### Pattern shares

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| Double events | **0.115** (0.016-0.247) | **0.112** (0.031-0.256) | **0.128** (0.044-0.233) | **0.153** (0.069-0.290) | **0.218** (0.098-0.356) |
| Dot notes | **0.000** (0.000-0.061) | **0.004** (0.000-0.057) | **0.005** (0.000-0.054) | **0.006** (0.000-0.042) | **0.014** (0.000-0.078) |
| Multi-note swings | **0.000** (0.000-0.008) | **0.000** (0.000-0.026) | **0.010** (0.000-0.055) | **0.021** (0.001-0.065) | **0.038** (0.008-0.117) |
|   stacks/towers/windows | **0.000** (0.000-0.008) | **0.000** (0.000-0.026) | **0.007** (0.000-0.051) | **0.018** (0.000-0.060) | **0.035** (0.002-0.098) |
|   sliders | **0.000** (0.000-0.000) | **0.000** (0.000-0.000) | **0.000** (0.000-0.000) | **0.000** (0.000-0.012) | **0.000** (0.000-0.018) |
| Past-centre crossover | **0.070** (0.000-0.196) | **0.116** (0.015-0.209) | **0.167** (0.077-0.274) | **0.222** (0.141-0.314) | **0.273** (0.196-0.377) |
| Far-lane crossover | **0.000** (0.000-0.000) | **0.000** (0.000-0.004) | **0.000** (0.000-0.012) | **0.003** (0.000-0.017) | **0.020** (0.003-0.057) |
| Travel per swing (cells) | **1.321** (0.753-1.703) | **1.436** (0.906-1.730) | **1.557** (1.199-1.768) | **1.672** (1.365-1.860) | **1.735** (1.551-1.892) |
| Arrow transitions reversing >= 135 deg | **0.882** (0.257-1.000) | **0.967** (0.756-1.000) | **0.991** (0.915-1.000) | **0.989** (0.932-1.000) | **0.965** (0.896-0.997) |
| ... >= 90 deg | **1.000** (0.633-1.000) | **1.000** (0.979-1.000) | **1.000** (0.992-1.000) | **1.000** (0.994-1.000) | **0.998** (0.985-1.000) |
| Forehand/backhand alternation | **1.000** (0.607-1.000) | **1.000** (0.972-1.000) | **1.000** (0.991-1.000) | **1.000** (0.983-1.000) | **0.994** (0.939-1.000) |
| Quiet block / mean NPS (p10 of 16-beat blocks) | **0.759** (0.583-0.877) | **0.782** (0.572-0.890) | **0.792** (0.603-0.867) | **0.766** (0.601-0.877) | **0.751** (0.568-0.860) |
| Loud block / mean NPS (p90) | **1.236** (1.134-1.491) | **1.220** (1.119-1.386) | **1.203** (1.118-1.385) | **1.205** (1.126-1.316) | **1.228** (1.122-1.388) |
| Densest 8 s: position in song | **0.430** (0.170-0.872) | **0.478** (0.119-0.888) | **0.424** (0.103-0.831) | **0.474** (0.087-0.857) | **0.424** (0.126-0.819) |

### Extras per minute

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| Arcs | **0.0** (0.0-16.7) | **0.0** (0.0-26.3) | **0.0** (0.0-29.6) | **0.0** (0.0-36.7) | **0.0** (0.0-38.0) |
| Chains | **0.0** (0.0-0.0) | **0.0** (0.0-1.3) | **0.0** (0.0-0.9) | **0.0** (0.0-1.3) | **0.0** (0.0-3.0) |
| Bombs | **0.0** (0.0-4.6) | **0.0** (0.0-5.0) | **0.0** (0.0-9.3) | **0.0** (0.0-20.7) | **1.1** (0.0-35.1) |
| Walls (all, decorative incl.) | **19.7** (1.2-82.0) | **20.3** (0.0-76.4) | **20.0** (1.0-84.2) | **20.2** (0.0-77.5) | **19.8** (0.6-79.7) |
|   dodge walls | **0.0** (0.0-3.3) | **0.0** (0.0-3.7) | **0.0** (0.0-6.0) | **0.0** (0.0-5.8) | **0.0** (0.0-8.0) |
|   crouch walls | **0.0** (0.0-0.0) | **0.0** (0.0-0.0) | **0.0** (0.0-0.1) | **0.0** (0.0-0.3) | **0.0** (0.0-0.6) |
| Lighting events | **989.1** (454.9-4738.2) | **1007.0** (460.5-4518.9) | **1007.0** (460.5-4518.9) | **1007.0** (460.5-4518.9) | **1007.0** (460.5-4518.9) |

### Swing cut direction, right hand

| dir | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 0 up | 29.8% | 33.3% | 31.9% | 29.3% | 24.3% |
| 1 down | 49.4% | 42.0% | 36.9% | 31.1% | 23.3% |
| 2 left | 1.0% | 0.8% | 0.9% | 1.2% | 2.5% |
| 3 right | 7.5% | 4.4% | 2.1% | 1.9% | 3.1% |
| 4 up-left | 0.0% | 0.0% | 0.3% | 0.8% | 1.8% |
| 5 up-right | 6.2% | 10.4% | 14.4% | 16.7% | 18.8% |
| 6 down-left | 2.8% | 6.0% | 10.2% | 14.3% | 18.1% |
| 7 down-right | 0.6% | 0.7% | 1.6% | 3.1% | 5.3% |
| 8 dot | 2.8% | 2.3% | 1.7% | 1.7% | 2.7% |

### Swing cut direction, left hand

| dir | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 0 up | 30.1% | 33.6% | 32.3% | 29.8% | 25.0% |
| 1 down | 49.6% | 42.3% | 37.0% | 31.5% | 24.0% |
| 2 left | 7.3% | 4.3% | 2.1% | 1.7% | 2.9% |
| 3 right | 0.9% | 0.8% | 0.8% | 1.1% | 2.5% |
| 4 up-left | 6.0% | 10.2% | 13.9% | 16.4% | 18.6% |
| 5 up-right | 0.0% | 0.0% | 0.3% | 0.8% | 1.6% |
| 6 down-left | 0.6% | 0.7% | 1.6% | 3.0% | 5.2% |
| 7 down-right | 2.7% | 5.8% | 10.1% | 14.1% | 17.6% |
| 8 dot | 2.8% | 2.3% | 1.9% | 1.6% | 2.5% |

### Note grid (lane,row), right hand

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 0,2 | 0.0% | 0.0% | 0.0% | 0.1% | 0.2% |
| 1,2 | 1.0% | 1.3% | 2.2% | 3.0% | 4.7% |
| 2,2 | 6.3% | 6.7% | 8.0% | 9.3% | 9.9% |
| 3,2 | 2.4% | 2.7% | 4.1% | 6.0% | 7.7% |
| 0,1 | 0.0% | 0.1% | 0.1% | 0.3% | 1.5% |
| 1,1 | 0.3% | 0.4% | 0.4% | 0.7% | 1.0% |
| 2,1 | 1.9% | 1.5% | 1.5% | 1.3% | 1.5% |
| 3,1 | 22.6% | 26.1% | 26.4% | 26.3% | 25.3% |
| 0,0 | 0.3% | 0.2% | 0.3% | 0.6% | 1.6% |
| 1,0 | 7.6% | 9.7% | 14.2% | 17.4% | 19.1% |
| 2,0 | 44.2% | 38.7% | 29.8% | 23.0% | 17.3% |
| 3,0 | 13.4% | 12.7% | 13.0% | 12.1% | 10.2% |

### Note grid (lane,row), left hand

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 0,2 | 2.3% | 2.7% | 4.3% | 6.1% | 8.0% |
| 1,2 | 6.7% | 7.0% | 8.2% | 9.3% | 10.1% |
| 2,2 | 1.3% | 1.3% | 2.3% | 3.0% | 4.7% |
| 3,2 | 0.0% | 0.0% | 0.0% | 0.0% | 0.1% |
| 0,1 | 22.8% | 25.5% | 25.8% | 26.0% | 24.9% |
| 1,1 | 2.0% | 1.6% | 1.5% | 1.4% | 1.5% |
| 2,1 | 0.3% | 0.4% | 0.4% | 0.7% | 0.9% |
| 3,1 | 0.0% | 0.0% | 0.1% | 0.3% | 1.3% |
| 0,0 | 13.0% | 12.3% | 12.7% | 12.1% | 10.3% |
| 1,0 | 44.0% | 39.0% | 30.0% | 23.1% | 17.3% |
| 2,0 | 7.5% | 9.9% | 14.4% | 17.5% | 19.4% |
| 3,0 | 0.3% | 0.2% | 0.3% | 0.6% | 1.5% |

### Gap between consecutive hit events (either hand), beats

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 1/8 | 0.0% | 0.0% | 0.0% | 0.0% | 0.2% |
| 1/6 | 0.0% | 0.0% | 0.2% | 0.7% | 1.4% |
| 1/4 | 0.4% | 0.9% | 4.2% | 12.2% | 18.6% |
| 1/3 | 0.2% | 0.4% | 0.9% | 2.4% | 3.5% |
| 3/8 | 0.0% | 0.2% | 0.4% | 1.0% | 0.9% |
| 1/2 | 8.9% | 20.0% | 45.8% | 49.8% | 48.9% |
| 2/3 | 0.4% | 0.6% | 1.1% | 1.6% | 1.7% |
| 3/4 | 4.4% | 4.9% | 6.5% | 4.8% | 3.6% |
| 1 | 37.1% | 51.5% | 29.7% | 20.8% | 16.3% |
| 1.25 | 1.6% | 1.0% | 0.7% | 0.5% | 0.3% |
| 1.5 | 8.6% | 5.7% | 3.5% | 2.3% | 1.4% |
| 1.75 | 0.5% | 0.2% | 0.1% | 0.1% | 0.1% |
| 2 | 25.9% | 8.8% | 3.5% | 1.3% | 0.8% |
| 2.5 | 1.9% | 0.9% | 0.6% | 0.3% | 0.2% |
| 3 | 3.6% | 1.8% | 0.6% | 0.3% | 0.1% |
| 3.5 | 0.6% | 0.3% | 0.1% | 0.1% | 0.1% |
| 4 | 3.0% | 0.9% | 0.3% | 0.2% | 0.1% |
| other | 1.5% | 1.2% | 1.5% | 1.5% | 1.5% |
| >4 | 1.3% | 0.7% | 0.3% | 0.2% | 0.1% |

### Same-hand gap, beats

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 1/8 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 1/6 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| 1/4 | 0.0% | 0.0% | 0.0% | 0.3% | 1.1% |
| 1/3 | 0.0% | 0.0% | 0.0% | 0.2% | 0.8% |
| 3/8 | 0.0% | 0.0% | 0.0% | 0.0% | 0.2% |
| 1/2 | 0.7% | 3.0% | 10.8% | 25.2% | 36.3% |
| 2/3 | 0.0% | 0.2% | 0.8% | 1.8% | 2.3% |
| 3/4 | 1.3% | 1.7% | 5.4% | 7.6% | 8.3% |
| 1 | 15.4% | 29.2% | 40.1% | 34.4% | 30.0% |
| 1.25 | 1.3% | 2.0% | 3.2% | 3.5% | 2.8% |
| 1.5 | 7.1% | 12.1% | 13.2% | 10.5% | 7.2% |
| 1.75 | 1.3% | 1.1% | 1.3% | 1.3% | 0.9% |
| 2 | 26.8% | 25.9% | 11.9% | 7.2% | 4.4% |
| 2.5 | 5.5% | 4.1% | 3.6% | 2.4% | 1.4% |
| 3 | 12.2% | 8.5% | 3.5% | 1.5% | 0.9% |
| 3.5 | 2.8% | 1.7% | 1.1% | 0.6% | 0.3% |
| 4 | 13.0% | 3.9% | 1.5% | 0.5% | 0.4% |
| other | 1.8% | 1.9% | 1.6% | 2.0% | 2.2% |
| >4 | 10.9% | 4.7% | 1.8% | 1.0% | 0.6% |

### Where notes fall in the beat

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 1 | 80.2% | 76.9% | 63.1% | 56.8% | 54.8% |
| 1/2 | 14.1% | 16.9% | 27.1% | 29.0% | 28.7% |
| 1/4 | 3.8% | 4.1% | 6.6% | 9.4% | 11.1% |
| 1/3 | 0.6% | 0.6% | 1.3% | 2.2% | 2.6% |
| 1/6 | 0.2% | 0.3% | 0.3% | 0.5% | 0.7% |
| 1/8 | 0.7% | 0.8% | 0.8% | 1.1% | 1.1% |
| other | 0.4% | 0.4% | 0.7% | 1.0% | 1.1% |

### Same-hand gap bucket

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| lt200 | 0.0% | 0.1% | 1.1% | 3.5% | 6.7% |
| 200-300 | 0.9% | 3.0% | 9.8% | 21.6% | 31.8% |
| 300-450 | 5.2% | 13.9% | 23.8% | 28.3% | 28.3% |
| 450-700 | 17.1% | 26.8% | 34.5% | 27.8% | 21.7% |
| gt700 | 76.7% | 56.3% | 30.9% | 18.8% | 11.5% |

### Turn between same-hand cuts, gap all

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| flow_135_180 | 73.0% | 88.7% | 94.1% | 95.1% | 91.6% |
| turn_90 | 13.2% | 7.1% | 2.8% | 2.2% | 3.9% |
| reset_0_45 | 8.8% | 0.8% | 0.3% | 0.3% | 0.6% |
| involves_dot | 4.9% | 3.5% | 2.8% | 2.4% | 3.9% |

### Turn between same-hand cuts, gap lt200

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| flow_135_180 | 100.0% | 100.0% | 96.6% | 95.4% | 94.1% |
| turn_90 | 0.0% | 0.0% | 0.0% | 0.1% | 0.6% |
| reset_0_45 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| involves_dot | 0.0% | 0.0% | 3.4% | 4.4% | 5.3% |

### Turn between same-hand cuts, gap 200-300

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| flow_135_180 | 95.2% | 97.4% | 97.6% | 98.2% | 96.0% |
| turn_90 | 1.4% | 0.6% | 0.4% | 0.7% | 1.5% |
| reset_0_45 | 0.0% | 0.0% | 0.0% | 0.0% | 0.1% |
| involves_dot | 3.3% | 2.0% | 2.0% | 1.2% | 2.4% |

### Turn between same-hand cuts, gap 300-450

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| flow_135_180 | 94.6% | 96.5% | 96.1% | 95.7% | 91.4% |
| turn_90 | 2.8% | 1.4% | 1.4% | 1.6% | 3.8% |
| reset_0_45 | 0.0% | 0.0% | 0.0% | 0.1% | 0.3% |
| involves_dot | 2.7% | 2.2% | 2.5% | 2.5% | 4.4% |

### Turn between same-hand cuts, gap 450-700

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| flow_135_180 | 87.1% | 91.0% | 95.0% | 94.6% | 88.6% |
| turn_90 | 8.5% | 5.8% | 2.8% | 2.6% | 6.2% |
| reset_0_45 | 1.0% | 0.3% | 0.1% | 0.4% | 1.0% |
| involves_dot | 3.4% | 2.8% | 2.1% | 2.4% | 4.2% |

### Turn between same-hand cuts, gap gt700

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| flow_135_180 | 68.2% | 85.1% | 90.5% | 91.1% | 84.5% |
| turn_90 | 15.1% | 9.5% | 4.7% | 4.6% | 7.9% |
| reset_0_45 | 11.3% | 1.2% | 0.9% | 1.1% | 2.5% |
| involves_dot | 5.5% | 4.2% | 3.9% | 3.2% | 5.1% |

### Double types

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| same_vertical | 77.6% | 69.3% | 63.7% | 58.4% | 50.3% |
| opposed_vertical(scissor) | 14.9% | 26.6% | 32.9% | 37.2% | 41.0% |
| sideways_involved | 4.3% | 2.8% | 2.7% | 3.8% | 7.3% |
| dot_involved | 3.2% | 1.3% | 0.8% | 0.7% | 1.3% |

### Doubles that are exact mirror images

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| mirror_image | 52.2% | 42.9% | 30.3% | 21.2% | 14.8% |
| asymmetric | 47.8% | 57.1% | 69.7% | 78.8% | 85.2% |

### Double lane gap (right lane - left lane)

| value | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| -3 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| -2 | 0.0% | 0.0% | 0.0% | 0.2% | 0.6% |
| -1 | 0.0% | 0.4% | 1.2% | 2.0% | 5.1% |
| 0 | 1.6% | 1.2% | 1.1% | 3.2% | 6.1% |
| 1 | 73.6% | 66.1% | 62.4% | 60.9% | 53.8% |
| 2 | 13.9% | 21.1% | 25.5% | 22.5% | 22.8% |
| 3 | 10.8% | 11.1% | 9.8% | 11.2% | 11.7% |

### Chorus vs verse (maps with mapper-labelled sections), medians chorus / verse

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| nps | 1.60 / 1.53 | 2.37 / 2.21 | 3.18 / 3.09 | 3.95 / 3.72 | 4.52 / 4.73 |
| double_events | 0.12 / 0.06 | 0.17 / 0.11 | 0.25 / 0.11 | 0.17 / 0.11 | 0.22 / 0.16 |
| multi | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.01 / 0.01 | 0.03 / 0.02 |
| quarter_runs | 0.00 / 0.00 | 0.00 / 0.00 | 0.01 / 0.00 | 0.05 / 0.07 | 0.14 / 0.20 |
| gap_p10 | 571.43 / 727.27 | 454.65 / 517.86 | 314.69 / 352.27 | 283.04 / 280.37 | 250.00 / 258.93 |
| travel | 1.43 / 1.41 | 1.46 / 1.34 | 1.68 / 1.62 | 1.75 / 1.66 | 1.73 / 1.74 |
| top | 0.13 / 0.14 | 0.12 / 0.11 | 0.18 / 0.16 | 0.21 / 0.14 | 0.22 / 0.19 |
| outer | 0.35 / 0.36 | 0.39 / 0.39 | 0.41 / 0.41 | 0.45 / 0.46 | 0.45 / 0.45 |
| cross | 0.06 / 0.07 | 0.10 / 0.08 | 0.18 / 0.18 | 0.25 / 0.24 | 0.27 / 0.29 |
| diag | 0.03 / 0.04 | 0.16 / 0.13 | 0.27 / 0.30 | 0.35 / 0.38 | 0.50 / 0.43 |
| walls | 37.38 / 20.16 | 18.00 / 19.46 | 19.62 / 18.41 | 19.45 / 18.41 | 19.95 / 17.92 |
| bombs | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| arcs | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| lights | 1200.12 / 917.11 | 1220.18 / 923.76 | 1220.18 / 923.76 | 1220.18 / 923.76 | 1220.18 / 1001.88 |

### Same maps, paired: chorus minus verse, median (p25 to p75)

| metric | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| nps | +0.085 (-0.014 to +0.391) | +0.097 (-0.121 to +0.348) | +0.027 (-0.081 to +0.351) | +0.073 (-0.329 to +0.458) | +0.103 (-0.338 to +0.314) |
| double_events | +0.055 (-0.014 to +0.111) | +0.030 (-0.020 to +0.118) | +0.048 (+0.004 to +0.141) | +0.052 (-0.021 to +0.204) | +0.014 (-0.025 to +0.121) |
| multi | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (-0.004 to +0.006) | +0.000 (-0.004 to +0.020) | +0.006 (-0.005 to +0.034) |
| quarter_runs | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.004) | +0.000 (+0.000 to +0.037) | +0.000 (-0.027 to +0.038) |
| travel | -0.003 (-0.084 to +0.097) | +0.110 (-0.028 to +0.190) | +0.030 (-0.045 to +0.204) | +0.092 (-0.007 to +0.178) | +0.033 (-0.084 to +0.088) |
| top | +0.021 (-0.015 to +0.077) | +0.007 (-0.035 to +0.042) | +0.032 (-0.006 to +0.060) | +0.059 (+0.026 to +0.085) | +0.002 (-0.008 to +0.028) |
| cross | +0.000 (-0.013 to +0.046) | +0.011 (-0.017 to +0.059) | +0.003 (-0.045 to +0.054) | +0.003 (-0.030 to +0.068) | +0.009 (-0.026 to +0.028) |
| diag | +0.000 (+0.000 to +0.021) | +0.000 (-0.017 to +0.036) | -0.018 (-0.072 to +0.033) | -0.024 (-0.101 to +0.037) | +0.045 (-0.020 to +0.109) |

### Per-map ratios chorus / verse, and section NPS relative to the whole map, median (p25-p75)

| ratio | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| ratio_nps | 1.07 (0.99-1.21) n=21 | 1.04 (0.94-1.21) n=22 | 1.01 (0.98-1.12) n=22 | 1.02 (0.91-1.13) n=22 | 1.02 (0.93-1.07) n=22 |
| ratio_travel | 1.00 (0.91-1.11) n=21 | 1.07 (0.97-1.14) n=22 | 1.02 (0.98-1.13) n=22 | 1.05 (1.00-1.11) n=22 | 1.02 (0.95-1.05) n=22 |
| ratio_gap_med | 1.00 (0.83-1.00) n=21 | 0.90 (0.69-1.00) n=22 | 1.00 (1.00-1.00) n=22 | 1.00 (0.92-1.00) n=22 | 1.00 (1.00-1.00) n=22 |
| ratio_lights | 1.36 (0.80-2.81) n=21 | 1.33 (0.86-2.71) n=22 | 1.33 (0.86-2.71) n=22 | 1.33 (0.86-2.71) n=22 | 1.27 (0.77-2.22) n=22 |
| last_over_first_chorus_nps | 1.00 (0.97-1.06) n=17 | 1.00 (0.91-1.05) n=18 | 1.02 (0.98-1.07) n=18 | 1.00 (0.94-1.04) n=18 | 1.00 (0.94-1.02) n=18 |
| section_vs_map_nps_intro | 0.78 (0.70-0.80) n=13 | 0.85 (0.65-0.94) n=14 | 0.87 (0.83-0.93) n=14 | 0.81 (0.76-0.90) n=14 | 0.74 (0.66-0.83) n=14 |
| section_vs_map_nps_verse | 0.97 (0.89-1.02) n=21 | 0.99 (0.90-1.04) n=22 | 0.98 (0.94-1.03) n=22 | 1.00 (0.93-1.11) n=22 | 0.98 (0.95-1.09) n=22 |
| section_vs_map_nps_pre | 0.90 (0.75-0.96) n=8 | 0.94 (0.83-1.03) n=8 | 0.92 (0.85-1.11) n=8 | 0.99 (0.80-1.10) n=8 | 0.94 (0.83-1.12) n=8 |
| section_vs_map_nps_chorus | 1.04 (1.00-1.12) n=21 | 1.03 (0.99-1.15) n=22 | 1.01 (0.99-1.09) n=22 | 1.04 (0.97-1.09) n=22 | 1.03 (0.98-1.07) n=22 |
| section_vs_map_nps_bridge | 0.96 (0.93-1.07) n=11 | 1.02 (0.94-1.08) n=12 | 0.96 (0.92-1.03) n=12 | 0.94 (0.87-1.01) n=12 | 0.97 (0.93-1.09) n=12 |
| section_vs_map_nps_outro | 1.15 (0.99-1.21) n=8 | 1.03 (0.90-1.16) n=8 | 1.00 (0.84-1.09) n=8 | 0.93 (0.82-0.99) n=8 | 1.02 (0.82-1.15) n=8 |

### NPS overall / peak 4 s by song BPM band (median)

| BPM | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 90-109 | 1.41 / 2.25 (n=13) | 1.96 / 3.25 (n=13) | 3.03 / 4.75 (n=13) | 3.97 / 6.50 (n=13) | 4.83 / 7.25 (n=13) |
| 110-129 | 1.54 / 2.50 (n=26) | 2.21 / 3.50 (n=26) | 3.16 / 4.75 (n=26) | 3.83 / 6.25 (n=26) | 4.65 / 7.62 (n=26) |
| 130-149 | 1.47 / 2.25 (n=19) | 2.25 / 3.75 (n=20) | 3.13 / 4.88 (n=20) | 3.87 / 6.00 (n=20) | 4.92 / 7.75 (n=20) |
| 150-180 | 1.86 / 3.12 (n=16) | 2.28 / 3.88 (n=18) | 3.00 / 5.00 (n=18) | 3.95 / 5.75 (n=18) | 4.51 / 7.38 (n=18) |

### Hit-event gaps by BPM band (share of 1/4, 1/3, 1/2, 3/4, 1, 1.5, 2 beats)

| BPM | Easy | Normal | Hard | Expert | ExpertPlus |
|---|---|---|---|---|---|
| 90-109 | 1/0/14/8/41/6/17 | 2/1/29/7/46/4/3 | 8/2/59/6/17/2/1 | 27/4/51/3/7/1/0 | 36/6/42/2/4/0/0 |
| 110-129 | 0/0/12/3/41/8/25 | 1/0/25/5/53/4/6 | 6/1/49/9/26/3/1 | 14/3/52/7/16/2/1 | 21/4/50/5/13/1/0 |
| 130-149 | 0/0/6/1/38/7/34 | 0/0/16/1/59/6/11 | 3/0/47/4/33/3/5 | 8/1/54/4/24/2/2 | 15/2/56/3/17/1/1 |
| 150-180 | 0/0/3/8/29/13/26 | 0/0/12/7/46/8/13 | 0/0/30/6/41/6/6 | 4/2/41/4/34/4/2 | 7/3/45/4/29/3/1 |

### Relations between difficulties of the same song

| relation | p10 | p25 | p50 | p75 | p90 |
|---|---|---|---|---|---|
| Easy notes_ratio_to_ExpertPlus | 0.22 | 0.28 | 0.33 | 0.39 | 0.47 |
| Easy swings_ratio_to_ExpertPlus | 0.23 | 0.29 | 0.35 | 0.41 | 0.49 |
| Normal notes_ratio_to_ExpertPlus | 0.36 | 0.40 | 0.46 | 0.52 | 0.63 |
| Normal swings_ratio_to_ExpertPlus | 0.38 | 0.42 | 0.48 | 0.55 | 0.65 |
| Hard notes_ratio_to_ExpertPlus | 0.55 | 0.60 | 0.65 | 0.71 | 0.77 |
| Hard swings_ratio_to_ExpertPlus | 0.57 | 0.61 | 0.67 | 0.73 | 0.77 |
| Expert notes_ratio_to_ExpertPlus | 0.73 | 0.79 | 0.84 | 0.89 | 0.92 |
| Expert swings_ratio_to_ExpertPlus | 0.75 | 0.80 | 0.85 | 0.89 | 0.92 |
| ExpertPlus notes_ratio_to_ExpertPlus | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| ExpertPlus swings_ratio_to_ExpertPlus | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| share_of_Easy_hit_times_present_in_Normal | 0.83 | 0.91 | 0.97 | 0.99 | 1.00 |
| events_ratio_Easy_over_Normal | 0.58 | 0.63 | 0.71 | 0.79 | 0.87 |
| share_of_Normal_hit_times_present_in_Hard | 0.89 | 0.92 | 0.96 | 0.99 | 1.00 |
| events_ratio_Normal_over_Hard | 0.61 | 0.67 | 0.72 | 0.81 | 0.86 |
| share_of_Hard_hit_times_present_in_Expert | 0.94 | 0.96 | 0.98 | 0.99 | 1.00 |
| events_ratio_Hard_over_Expert | 0.72 | 0.76 | 0.82 | 0.88 | 0.92 |
| share_of_Expert_hit_times_present_in_ExpertPlus | 0.95 | 0.97 | 0.99 | 1.00 | 1.00 |
| events_ratio_Expert_over_ExpertPlus | 0.79 | 0.84 | 0.89 | 0.94 | 0.99 |
| share_of_Easy_hit_times_present_in_ExpertPlus | 0.90 | 0.95 | 0.98 | 1.00 | 1.00 |
| events_ratio_Easy_over_ExpertPlus | 0.25 | 0.31 | 0.36 | 0.45 | 0.54 |
| share_of_Normal_hit_times_present_in_ExpertPlus | 0.91 | 0.96 | 0.98 | 1.00 | 1.00 |
| events_ratio_Normal_over_ExpertPlus | 0.41 | 0.45 | 0.52 | 0.59 | 0.66 |
| share_of_Hard_hit_times_present_in_ExpertPlus | 0.95 | 0.96 | 0.99 | 1.00 | 1.00 |
| events_ratio_Hard_over_ExpertPlus | 0.60 | 0.65 | 0.73 | 0.80 | 0.84 |
| corr_of_16beat_density_Easy_vs_ExpertPlus | 0.34 | 0.45 | 0.63 | 0.74 | 0.83 |
| corr_of_16beat_density_Normal_vs_ExpertPlus | 0.22 | 0.43 | 0.61 | 0.77 | 0.86 |
| corr_of_16beat_density_Hard_vs_ExpertPlus | 0.44 | 0.59 | 0.74 | 0.83 | 0.90 |
| corr_of_16beat_density_Expert_vs_ExpertPlus | 0.61 | 0.76 | 0.84 | 0.91 | 0.95 |

### Downmapping: share of ExpertPlus hits that survive in the lower difficulty (pooled)

| ExpertPlus hit | Easy | Normal | Hard | Expert |
|---|---|---|---|---|
| beat_position:1 | 61% | 79% | 87% | 93% |
| beat_position:1/2 | 17% | 29% | 65% | 86% |
| beat_position:1/4 | 11% | 17% | 38% | 69% |
| beat_position:1/3 | 5% | 11% | 30% | 68% |
| beat_position:1/6 | 14% | 23% | 38% | 60% |
| beat_position:1/8 | 25% | 33% | 49% | 86% |
| kind:single | 28% | 41% | 64% | 83% |
| kind:double | 68% | 84% | 94% | 97% |
| kind:stack_or_slider | 70% | 82% | 89% | 93% |
| kept single_hits: became_double | 8% | 6% | 6% | 4% |
| kept single_hits: same_hand | 50% | 52% | 55% | 64% |
| kept single_hits: same_direction_given_same_hand | 22% | 25% | 32% | 50% |
| kept single_hits: same_cell_given_same_hand | 20% | 21% | 28% | 44% |
| kept double_hits: stays_double | 18% | 25% | 32% | 54% |

### Lighting events per minute by type (median, p90, maps using), ExpertPlus

| type | p50 | p90 | maps |
|---|---|---|---|
| basic_0 | 124.3 | 562.9 | 68 |
| basic_1 | 133.9 | 1092.8 | 69 |
| basic_10 | 0.0 | 0.0 | 6 |
| basic_11 | 0.0 | 0.0 | 6 |
| basic_12 | 21.9 | 127.9 | 64 |
| basic_13 | 20.0 | 130.7 | 63 |
| basic_16 | 0.0 | 0.0 | 3 |
| basic_17 | 0.0 | 0.0 | 2 |
| basic_18 | 0.0 | 0.0 | 1 |
| basic_19 | 0.0 | 0.0 | 1 |
| basic_2 | 133.2 | 534.8 | 69 |
| basic_3 | 126.1 | 414.7 | 69 |
| basic_4 | 114.2 | 344.5 | 69 |
| basic_40 | 0.0 | 0.0 | 2 |
| basic_41 | 0.0 | 0.0 | 1 |
| basic_42 | 0.0 | 0.0 | 1 |
| basic_43 | 0.0 | 0.0 | 1 |
| basic_5 | 0.0 | 1.0 | 10 |
| basic_6 | 0.0 | 16.2 | 15 |
| basic_7 | 0.0 | 0.0 | 7 |
| basic_8 | 34.0 | 85.4 | 62 |
| basic_9 | 4.2 | 35.2 | 50 |
| boost | 0.0 | 2.8 | 23 |
| group_color | 0.0 | 309.1 | 14 |
| group_fx | 0.0 | 0.0 | 4 |
| group_rotation | 0.0 | 129.6 | 14 |
| group_translation | 0.0 | 42.9 | 11 |

### Most common same-hand transitions (right frame), top 8 per gap bucket

**Easy**

- lt200 (n=5): `2,1,0>1,0,6` 60.0%, `3,1,0>1,0,1` 40.0%
- 200-300 (n=210): `3,1,0>2,0,1` 25.2%, `2,0,1>3,1,0` 15.7%, `1,0,6>3,1,5` 10.0%, `3,1,5>1,0,6` 8.6%, `2,1,0>1,0,1` 3.3%, `2,0,1>2,2,0` 2.9%, `3,0,1>3,2,0` 2.9%, `3,1,5>2,0,6` 2.4%
- 300-450 (n=1199): `2,0,1>3,1,0` 16.5%, `3,1,0>2,0,1` 11.7%, `2,0,1>2,2,0` 7.0%, `3,0,1>3,1,0` 4.7%, `2,2,0>2,0,1` 4.3%, `2,0,1>2,0,0` 3.6%, `2,0,1>3,1,5` 3.3%, `1,0,6>3,1,5` 3.3%
- 450-700 (n=3953): `2,0,1>3,1,0` 7.0%, `3,1,0>2,0,1` 6.7%, `2,0,1>2,0,0` 4.9%, `2,0,1>2,2,0` 3.8%, `3,0,1>3,1,0` 3.8%, `2,0,0>2,0,1` 3.5%, `3,1,5>2,0,1` 3.2%, `2,0,1>3,1,5` 3.1%
- gt700 (n=17695): `3,1,0>2,0,1` 7.3%, `2,0,1>3,1,0` 7.0%, `2,0,1>2,0,1` 5.3%, `2,0,1>3,1,3` 4.6%, `3,1,3>2,0,1` 4.4%, `2,0,1>2,0,0` 4.0%, `2,0,0>2,0,1` 3.9%, `3,1,5>2,0,1` 3.6%
- doubles (n=2425): `L1,0,1|R2,0,1` 29.1%, `L1,2,0|R2,2,0` 6.6%, `L0,0,1|R1,0,1` 6.2%, `L2,0,1|R3,0,1` 6.1%, `L1,0,0|R2,0,0` 4.5%, `L2,2,0|R3,2,0` 3.0%, `L0,1,4|R3,1,5` 2.8%, `L0,2,0|R1,2,0` 2.2%

**Normal**

- lt200 (n=21): `2,0,1>3,0,0` 14.3%, `1,0,1>2,0,0` 14.3%, `2,0,0>3,0,1` 14.3%, `2,2,0>1,0,1` 14.3%, `2,0,1>3,2,0` 9.5%, `3,1,5>2,0,1` 9.5%, `2,0,1>3,1,0` 4.8%, `1,0,6>3,1,5` 4.8%
- 200-300 (n=1003): `2,0,1>3,1,0` 10.3%, `3,1,0>2,0,1` 8.6%, `3,0,1>3,1,0` 7.4%, `1,0,6>3,1,5` 5.6%, `2,0,1>2,0,0` 4.1%, `2,0,0>2,0,1` 3.6%, `3,1,5>2,0,6` 3.6%, `2,0,6>3,1,5` 3.5%
- 300-450 (n=4688): `3,1,0>2,0,1` 8.8%, `2,0,1>3,1,0` 8.7%, `2,0,1>2,2,0` 5.7%, `3,1,5>2,0,1` 5.5%, `2,0,1>3,1,5` 5.4%, `3,0,1>3,1,0` 4.1%, `1,0,6>3,1,5` 3.8%, `2,2,0>2,0,1` 3.6%
- 450-700 (n=9006): `2,0,1>3,1,0` 8.4%, `3,1,0>2,0,1` 8.0%, `2,0,1>2,0,0` 4.5%, `2,0,1>3,1,5` 4.4%, `2,0,0>2,0,1` 4.0%, `2,0,1>2,2,0` 3.9%, `3,0,1>3,1,0` 3.9%, `3,1,5>2,0,1` 3.3%
- gt700 (n=18947): `3,1,0>2,0,1` 8.7%, `2,0,1>3,1,0` 7.5%, `3,1,5>2,0,1` 4.8%, `2,0,1>3,1,5` 4.8%, `2,0,1>2,2,0` 3.8%, `2,0,1>2,0,0` 3.8%, `2,0,0>2,0,1` 3.7%, `2,2,0>2,0,1` 3.6%
- doubles (n=3934): `L1,0,1|R2,0,1` 21.9%, `L1,2,0|R2,2,0` 5.1%, `L2,0,1|R3,0,1` 4.9%, `L0,0,1|R1,0,1` 4.6%, `L1,0,0|R2,0,0` 4.2%, `L0,1,4|R3,1,5` 3.6%, `L1,0,1|R3,1,0` 2.8%, `L0,1,0|R3,1,0` 2.8%

**Hard**

- lt200 (n=493): `2,0,1>3,1,5` 16.4%, `3,1,5>2,0,1` 11.2%, `2,0,1>3,1,0` 9.3%, `3,1,5>2,0,6` 8.1%, `3,1,0>2,0,1` 7.7%, `2,0,1>2,2,0` 4.9%, `2,0,6>3,1,5` 4.3%, `3,0,1>3,1,0` 3.0%
- 200-300 (n=4539): `2,0,1>3,1,0` 8.0%, `1,0,6>3,1,5` 7.2%, `3,1,0>2,0,1` 5.7%, `3,0,1>3,1,0` 4.5%, `2,0,6>3,1,5` 4.2%, `3,1,5>2,0,6` 4.1%, `2,0,1>3,1,5` 3.5%, `2,0,1>2,2,0` 3.4%
- 300-450 (n=11028): `2,0,1>3,1,5` 5.5%, `3,1,5>2,0,1` 5.1%, `3,1,0>2,0,1` 5.1%, `2,0,1>3,1,0` 4.9%, `1,0,6>3,1,5` 4.5%, `3,0,1>3,1,0` 4.4%, `2,0,1>2,2,0` 4.1%, `2,2,0>2,0,1` 2.9%
- 450-700 (n=16023): `2,0,1>3,1,0` 5.7%, `3,1,0>2,0,1` 5.7%, `2,0,1>3,1,5` 5.0%, `3,1,5>2,0,1` 5.0%, `2,0,1>2,2,0` 4.2%, `2,2,0>2,0,1` 3.2%, `3,0,1>3,1,0` 3.0%, `1,0,6>3,1,5` 2.6%
- gt700 (n=14333): `3,1,0>2,0,1` 5.3%, `3,1,5>2,0,1` 5.3%, `2,0,1>3,1,0` 5.1%, `2,0,1>3,1,5` 3.8%, `2,0,1>2,2,0` 3.5%, `2,2,0>2,0,1` 3.3%, `3,0,1>3,1,0` 2.6%, `1,0,6>3,1,5` 2.3%
- doubles (n=5470): `L1,0,1|R2,0,1` 13.5%, `L1,2,0|R2,2,0` 5.3%, `L2,0,1|R3,0,1` 4.5%, `L0,0,1|R1,0,1` 4.4%, `L0,1,4|R3,1,5` 3.0%, `L2,0,7|R3,1,7` 2.7%, `L1,0,1|R3,1,0` 2.7%, `L1,0,0|R2,0,0` 2.5%

**Expert**

- lt200 (n=2030): `2,0,1>2,2,0` 6.5%, `2,0,1>3,1,5` 5.5%, `2,0,6>3,1,5` 4.3%, `1,0,6>3,1,5` 4.3%, `3,0,1>3,1,0` 4.1%, `3,1,5>2,0,1` 4.0%, `2,2,0>2,0,1` 3.4%, `3,1,5>2,0,6` 2.8%
- 200-300 (n=12620): `1,0,6>3,1,5` 7.1%, `3,0,1>3,1,0` 4.5%, `2,0,1>3,1,5` 4.1%, `2,0,1>3,1,0` 4.0%, `3,1,5>2,0,1` 4.0%, `2,0,1>2,2,0` 3.5%, `3,1,0>2,0,1` 3.2%, `1,0,6>2,0,5` 2.7%
- 300-450 (n=16542): `1,0,6>3,1,5` 4.9%, `2,0,1>2,2,0` 3.6%, `3,1,5>2,0,1` 3.5%, `2,0,1>3,1,5` 3.5%, `3,1,0>2,0,1` 3.5%, `2,0,1>3,1,0` 3.3%, `3,0,1>3,1,0` 3.0%, `2,2,0>2,0,1` 2.9%
- 450-700 (n=16215): `3,1,5>2,0,1` 4.0%, `2,0,1>3,1,5` 3.6%, `3,1,0>2,0,1` 3.4%, `2,0,1>3,1,0` 3.4%, `1,0,6>3,1,5` 3.3%, `2,0,1>2,2,0` 2.9%, `3,0,1>3,1,0` 2.7%, `2,2,0>2,0,1` 2.6%
- gt700 (n=10960): `3,1,5>2,0,1` 4.1%, `3,1,5>1,0,6` 2.9%, `3,1,0>2,0,1` 2.9%, `2,2,0>2,0,1` 2.9%, `2,0,1>3,1,5` 2.8%, `1,0,6>3,1,5` 2.8%, `2,0,1>2,2,0` 2.7%, `2,2,0>1,0,6` 2.5%
- doubles (n=8278): `L1,0,1|R2,0,1` 7.9%, `L1,2,0|R2,2,0` 4.5%, `L2,0,7|R3,1,7` 4.4%, `L0,1,6|R1,0,6` 4.1%, `L0,0,1|R1,0,1` 3.1%, `L2,0,1|R3,0,1` 2.9%, `L0,1,4|R3,1,5` 2.5%, `L1,2,0|R2,0,1` 2.4%

**ExpertPlus**

- lt200 (n=4633): `1,0,6>3,1,5` 5.4%, `3,1,5>2,0,6` 3.5%, `2,0,6>3,1,5` 3.4%, `2,0,1>2,2,0` 3.3%, `2,0,1>3,1,5` 2.7%, `3,1,5>2,0,1` 2.6%, `2,0,1>3,1,0` 2.5%, `3,0,1>3,1,0` 2.5%
- 200-300 (n=22084): `1,0,6>3,1,5` 5.4%, `3,1,5>1,0,6` 2.9%, `2,0,1>2,2,0` 2.8%, `3,0,1>3,1,0` 2.5%, `2,0,1>3,1,5` 2.3%, `3,1,5>2,0,1` 2.2%, `1,0,6>2,0,5` 1.8%, `2,2,0>1,0,6` 1.8%
- 300-450 (n=19621): `1,0,6>3,1,5` 4.2%, `3,1,5>1,0,6` 2.7%, `2,0,1>3,1,5` 2.4%, `3,1,5>2,0,1` 2.2%, `2,2,0>1,0,6` 2.0%, `2,0,1>2,2,0` 2.0%, `3,0,1>3,1,0` 2.0%, `2,2,0>2,0,1` 1.9%
- 450-700 (n=15080): `1,0,6>3,1,5` 3.2%, `3,1,5>1,0,6` 2.2%, `3,1,5>2,0,1` 2.1%, `2,2,0>1,0,6` 2.0%, `2,0,1>3,1,5` 1.9%, `3,1,0>1,0,6` 1.8%, `3,0,1>3,1,0` 1.6%, `2,0,1>3,1,0` 1.6%
- gt700 (n=7980): `3,1,5>1,0,6` 3.1%, `3,1,5>2,0,1` 2.7%, `2,2,0>1,0,6` 2.2%, `3,1,0>1,0,6` 2.2%, `1,0,6>3,1,5` 2.0%, `2,0,1>2,2,0` 1.8%, `2,2,0>2,0,1` 1.6%, `2,0,1>3,1,5` 1.6%
- doubles (n=12596): `L0,1,6|R1,0,6` 4.2%, `L2,0,7|R3,1,7` 4.1%, `L1,0,1|R2,0,1` 4.0%, `L1,2,0|R2,2,0` 3.1%, `L2,0,1|R1,0,1` 2.0%, `L2,0,1|R3,0,1` 1.9%, `L0,0,1|R1,0,1` 1.8%, `L0,1,4|R3,1,5` 1.8%

### Maps used

| id | title | mapper | BPM | uploaded | score | votes |
|---|---|---|---|---|---|---|
| [16722](https://beatsaver.com/maps/16722) | [NoodleJams Vol.1] Calvin Harris - Blame (ft. John Newman) | Timeweaver | 128 | 2021-04-08 | 0.975 | 1861 |
| [16726](https://beatsaver.com/maps/16726) | [NoodleJams Vol.1] Bruno Mars - 24K Magic | ETAN | 107 | 2021-04-08 | 0.977 | 4646 |
| [16727](https://beatsaver.com/maps/16727) | [NoodleJams Vol.1] Bruno Mars - That's What I Like | ETAN | 134 | 2021-04-08 | 0.969 | 1681 |
| [16728](https://beatsaver.com/maps/16728) | [NoodleJams Vol.1] Vengaboys - Boom, Boom, Boom, Boom!! | Teuflum | 138.48 | 2021-04-08 | 0.967 | 2472 |
| [16729](https://beatsaver.com/maps/16729) | [NoodleJams Vol.1] Bruno Mars - Finesse (Remix) (feat. Cardi B) | ETAN | 105 | 2021-04-08 | 0.975 | 2319 |
| [1672d](https://beatsaver.com/maps/1672d) | [NoodleJams Vol.1] Green Day - American Idiot | CyanSnow | 93 | 2021-04-08 | 0.975 | 5639 |
| [1677a](https://beatsaver.com/maps/1677a) | AJR - Bang! | brightknight | 140 | 2021-04-09 | 0.961 | 4558 |
| [16e52](https://beatsaver.com/maps/16e52) | I Burn | psychicpineapple | 146 | 2021-04-19 | 0.960 | 420 |
| [18a11](https://beatsaver.com/maps/18a11) | [NoodlePride] RuPaul - Sissy That Walk | fruhead | 126 | 2021-06-01 | 0.962 | 598 |
| [18f78](https://beatsaver.com/maps/18f78) | [Chroma 2.4] Mystery Skulls - Magic (Chroma) | Alice | 174 | 2021-06-09 | 0.966 | 1289 |
| [19837](https://beatsaver.com/maps/19837) | Lil Nas X - SUN GOES DOWN | shappy | 173.987 | 2021-06-24 | 0.957 | 1090 |
| [19dc5](https://beatsaver.com/maps/19dc5) | Marshmello & Bastille - Happier | rayman9515 | 100 | 2021-07-04 | 0.975 | 3471 |
| [1c89c](https://beatsaver.com/maps/1c89c) | Bear Ghost - Necromancin Dancin | brightknight | 154 | 2021-09-26 | 0.964 | 1447 |
| [1cec9](https://beatsaver.com/maps/1cec9) | AJR - Break My Face | Phoenix | 180 | 2021-10-09 | 0.968 | 1389 |
| [1e6e1](https://beatsaver.com/maps/1e6e1) | I Prevail - Hurricane | Nolanimations | 165 | 2021-11-29 | 0.963 | 2142 |
| [1e718](https://beatsaver.com/maps/1e718) | House of Wolves - My Chemical Romance | emotionalflight | 105 | 2021-11-30 | 0.961 | 791 |
| [1ed68](https://beatsaver.com/maps/1ed68) | twenty one pilots - Pet Cheetah | Kansas | 110 | 2021-12-12 | 0.958 | 946 |
| [1f132](https://beatsaver.com/maps/1f132) | 7 Rings | Fireluke_Gaming | 140 | 2021-12-21 | 0.959 | 761 |
| [1fd13](https://beatsaver.com/maps/1fd13) | Run - Joji | johnnysilverhams | 158 | 2022-01-08 | 0.967 | 532 |
| [1ffbe](https://beatsaver.com/maps/1ffbe) | [Fitbeat] Rêve - CTRL + ALT + DEL | Scarladore | 120 | 2022-01-13 | 0.962 | 1931 |
| [206c5](https://beatsaver.com/maps/206c5) | [Fitbeat] Timmy Trumpet - Freaks | Scarladore | 128 | 2022-01-20 | 0.962 | 3667 |
| [20ac4](https://beatsaver.com/maps/20ac4) | About You- Caravan Palace | Dee-Dee | 105 | 2022-01-25 | 0.969 | 1473 |
| [20ac8](https://beatsaver.com/maps/20ac8) | (Urban Latino) Pepas-Farruko | Dee-Dee | 130 | 2022-01-25 | 0.964 | 796 |
| [21540](https://beatsaver.com/maps/21540) | Britney spears - Toxic | Emiru | 143 | 2022-02-07 | 0.970 | 3796 |
| [217f1](https://beatsaver.com/maps/217f1) | Teenagers - My Chemical Romance | emotionalflight | 110 | 2022-02-11 | 0.975 | 1923 |
| [23372](https://beatsaver.com/maps/23372) | IDGAF - BoyWithUke ft. blackbear | faded99 | 98 | 2022-03-19 | 0.959 | 1359 |
| [23571](https://beatsaver.com/maps/23571) | A Thousand Miles - Vanessa Carlton | emotionalflight | 92.577 | 2022-03-22 | 0.979 | 2606 |
| [23866](https://beatsaver.com/maps/23866) | A New Start - Nanashi Mumei | mux | 120 | 2022-03-26 | 0.971 | 631 |
| [23e7f](https://beatsaver.com/maps/23e7f) | [Fitbeat] Jess Glynne - Don't Be so Hard on Yourself | Scarladore | 120 | 2022-04-05 | 0.966 | 1251 |
| [23f2e](https://beatsaver.com/maps/23f2e) | Papa Roach - Cut The Line | Bytrius | 140 | 2022-04-07 | 0.980 | 1860 |
| [240f4](https://beatsaver.com/maps/240f4) | (Urban Latino) Loco- Justin Quiles | Dee-Dee | 128 | 2022-04-07 | 0.964 | 167 |
| [243f4](https://beatsaver.com/maps/243f4) | A Perfect Circle - Imagine  [Chroma+] | fatalution | 146.01 | 2022-04-11 | 0.962 | 659 |
| [24505](https://beatsaver.com/maps/24505) | Dandy Warhols - Bohemian Like You | tetsubeats | 131.243 | 2022-04-14 | 0.956 | 370 |
| [24d80](https://beatsaver.com/maps/24d80) | Halo - LUM!X feat. PIA MARIA (Eurovision 2022- Austria 🇦🇹) | JaVRier | 150 | 2022-04-24 | 0.958 | 195 |
| [24dbc](https://beatsaver.com/maps/24dbc) | Bad Omens - Just Pretend | Bytrius | 140 | 2022-05-08 | 0.977 | 1659 |
| [251f0](https://beatsaver.com/maps/251f0) | [Alphabeat Remaster - OST 3] Morgan Page - Reason For Living | FireStrike_ | 128 | 2022-05-01 | 0.968 | 474 |
| [26085](https://beatsaver.com/maps/26085) | (Urban Latino) Fulanito by Becky G & El Alfa | Dee-Dee | 112 | 2022-05-26 | 0.963 | 300 |
| [2781d](https://beatsaver.com/maps/2781d) | Bring Me The Horizon - Can You Feel My Heart [Chroma] | PogU | 128 | 2022-07-07 | 0.960 | 1139 |
| [27a13](https://beatsaver.com/maps/27a13) | Jimmy Eat World - The Middle [Arcs][V3 Lights] | tetsubeats | 162.2 | 2022-07-10 | 0.984 | 3626 |
| [29d2e](https://beatsaver.com/maps/29d2e) | Deep End - I Prevail | Syndicate | 120 | 2022-09-12 | 0.959 | 716 |
| [2a08b](https://beatsaver.com/maps/2a08b) | benny blanco, BTS & Snoop Dogg - Bad Decisions | eurnkung | 120 | 2022-09-18 | 0.964 | 418 |
| [2ab5b](https://beatsaver.com/maps/2ab5b) | Handclap - fitz and the tantrums | Emiru | 139.867 | 2022-10-08 | 0.984 | 6087 |
| [2d5fc](https://beatsaver.com/maps/2d5fc) | (Urban Latino) Limbo by Daddy Yankee | Dee-Dee | 125 | 2022-12-26 | 0.963 | 621 |
| [2dfd4](https://beatsaver.com/maps/2dfd4) | [P90KILLR's FUTURE FUNK MUSIC PACK] Macross 82-99 - 『82.99 F.M』 | P90KILLR | 115 | 2023-03-31 | 0.955 | 560 |
| [2e0bd](https://beatsaver.com/maps/2e0bd) | Avicii - Waiting For Love | Nolanimations | 128 | 2023-01-11 | 0.962 | 2168 |
| [2ee98](https://beatsaver.com/maps/2ee98) | [P90KILLR's FUTURE FUNK MUSIC PACK] Mikazuki BIGWAVE - Emotional Prism | P90KILLR | 130 | 2023-03-31 | 0.963 | 425 |
| [2f0ab](https://beatsaver.com/maps/2f0ab) | [Ska! Pack] She's Kerosene - The Interrupters | Andynak | 169 | 2023-02-05 | 0.961 | 516 |
| [2f0cc](https://beatsaver.com/maps/2f0cc) | [P90KILLR's FUTURE FUNK MUSIC PACK] TANUKI - Ganbare | P90KILLR | 135 | 2023-03-31 | 0.960 | 206 |
| [3020b](https://beatsaver.com/maps/3020b) | Battle Tapes - In Too Deep | monstor | 107 | 2023-03-06 | 0.972 | 775 |
| [31c9b](https://beatsaver.com/maps/31c9b) | [V3] Galantis - Runaway (U & I) (Remap) | Tpenny68 | 126 | 2023-04-23 | 0.963 | 1051 |
| [32693](https://beatsaver.com/maps/32693) | Fall Out Boy - The Phoenix | Bytrius | 138 | 2023-05-31 | 0.986 | 5611 |
| [327bc](https://beatsaver.com/maps/327bc) | [Punk Goes Pop Vol.2] Beat It (2023 Remaster) Fall Out Boy ft. John Mayer | Joetastic | 150 | 2023-05-19 | 0.970 | 853 |
| [33084](https://beatsaver.com/maps/33084) | [V3] Panic! At The Disco - Hallelujah | dereknalox123 | 160 | 2023-06-16 | 0.959 | 385 |
| [34a31](https://beatsaver.com/maps/34a31) | [Latin Electronic Dance] Pica by Deorro feat. Elvis Crespo and Henry Fong | Dee-Dee | 149.983 | 2023-08-03 | 0.964 | 380 |
| [35a0b](https://beatsaver.com/maps/35a0b) | {Chroma+} Spells - acloudyskye | Joetastic | 150 | 2023-09-13 | 0.978 | 629 |
| [36aea](https://beatsaver.com/maps/36aea) | Rema & Selena Gomez - Calm Down | Bellus | 107 | 2023-10-26 | 0.966 | 545 |
| [37007](https://beatsaver.com/maps/37007) | [Arrested Youth Pack] Arrested Youth - 98 Degrees | origintt | 162 | 2023-11-08 | 0.960 | 175 |
| [3720b](https://beatsaver.com/maps/3720b) | [TMM Pack] AJR - Inertia [V3] | Lekrkoekj | 176 | 2023-12-06 | 0.972 | 741 |
| [37c24](https://beatsaver.com/maps/37c24) | {Chroma+} Flares - acloudyskye | Joetastic | 140 | 2023-12-05 | 0.959 | 413 |
| [38b94](https://beatsaver.com/maps/38b94) | Panic! At The Disco - Miss Jackson (feat. LOLO) | lemin | 164 | 2024-01-09 | 0.971 | 364 |
| [39624](https://beatsaver.com/maps/39624) | [Chroma] DNCE - Cake By  The Ocean | Koreami | 119 | 2024-01-27 | 0.985 | 3145 |
| [3b4ab](https://beatsaver.com/maps/3b4ab) | [SMILE! :D Pack] Porter Robinson - Cheerleader [Chroma+]  | Scorefam | 148 | 2024-03-28 | 0.980 | 1249 |
| [3bcb2](https://beatsaver.com/maps/3bcb2) | [V3] Sabrina Carpenter - Espresso | Lekrkoekj | 104 | 2024-04-16 | 0.976 | 2778 |
| [3be8b](https://beatsaver.com/maps/3be8b) | Walras & IgikoPop - INFINITY RAVE | Alice | 165 | 2024-04-26 | 0.960 | 237 |
| [3c853](https://beatsaver.com/maps/3c853) | World's Smallest Violin - AJR | Noveliniel | 116 | 2024-05-08 | 0.979 | 1026 |
| [3cc3d](https://beatsaver.com/maps/3cc3d) | Billie Eilish - LUNCH | Bellus | 125 | 2024-05-18 | 0.967 | 1009 |
| [3f8de](https://beatsaver.com/maps/3f8de) | [Sensual Rhythms Pack] Austin Giorgio - Moon | origintt | 116 | 2024-08-17 | 0.959 | 137 |
| [3fa87](https://beatsaver.com/maps/3fa87) | [Chroma] Charli xcx - 360 | Lekrkoekj | 120 | 2024-08-29 | 0.973 | 795 |
| [42a0a](https://beatsaver.com/maps/42a0a) | [V3] Imagine Dragons - Take Me to the Beach (feat. Ado) | Lekrkoekj | 105 | 2024-12-28 | 0.976 | 782 |
| [4687d](https://beatsaver.com/maps/4687d) | [V4] Gawr Gura - Ash Again | ashad | 115 | 2025-04-30 | 0.967 | 540 |
| [489c8](https://beatsaver.com/maps/489c8) | [V4] Dexy Midnight Runners - Come On Eileen (Single Edit) | steeak | 107 | 2025-07-19 | 0.958 | 131 |
| [4adc8](https://beatsaver.com/maps/4adc8) | [Genres of Halloween (Vol. 2)] Bella Poarch - Don't Fear The Reaper | TaylorGaming | 138 | 2025-10-03 | 0.960 | 333 |
| [4b5c9](https://beatsaver.com/maps/4b5c9) | Will Stetson x HoYoFair - Imitation | Vassa | 130 | 2025-10-19 | 0.972 | 240 |
| [4b95e](https://beatsaver.com/maps/4b95e) | [90s Rock Pack] Iris - Goo Goo Dolls | Noveliniel | 154.205 | 2025-10-30 | 0.965 | 392 |
| [4cd52](https://beatsaver.com/maps/4cd52) | Klaas - Wishing Well | spartplat | 120 | 2025-12-09 | 0.961 | 147 |
| [4eaeb](https://beatsaver.com/maps/4eaeb) | Ironmouse, Shirobeats, Swoodeasu, Kiwwi & Noguchii - LEFT RIGHT | Vassa | 160 | 2026-02-15 | 0.966 | 482 |
| [53019](https://beatsaver.com/maps/53019) | [Beat The Heat 2026] Tame Impala, JENNIE - Dracula (JENNIE Remix)  | ImChloe | 115 | 2026-07-27 | 0.960 | 243 |
