---
name: validate-and-preview-map
description: Use when checking whether a Beat Saber map is valid, in sync, complete or ready to deliver, when reading MapCheck, BeatSaver or parity errors, or when screenshots of the map, its lights or walls are needed.
---

# Validate and look

```bash
python -m bsagent check <slug>                              # everything; 30-60 s
python -m bsagent check <slug> --only lyrics rules          # quick, own checks only
python -m bsagent preview <slug> --at 38.1,b112 --diff Expert   # screenshots in work/<slug>/shots/: map seconds, b112 = just before song beat 112, B112 = on it
node bsagent/preview/shot.mjs --setup                       # once per machine, before the first preview
bash scripts/check-map.sh "maps/<folder>.zip"             # external validators alone, on any zip
```

Run it after the last `package`, on the zip you will deliver. A check from before an edit proves nothing.

## What each block means

| Block | Reads | Good |
|---|---|---|
| `sync` | the final audio against every note | median within +-5 ms, thirds within about 6 ms of each other. Notes on soft vowels lower the "on an attack" share: 83 % and up is fine on Expert+ |
| `lyrics` | gestures, trails, length | acceptance values in create-beat-saber-map |
| `quality` | accents, doubles by loudness, claps, holes, crossings | `W`/`D` on all accents, loud >= quiet, crossed 0 on Easy and Normal |
| `rules` | parity, paths, vision, hand speed | nothing on Easy to Hard and Expert+. Expert lists "hand too fast" for 180-200 ms swings (often 100 to 200 of them in a full song): a known limit. Human Expert maps reach 200 ms too, but less often; do not add more |
| `repeat` | bars that come back | human medians Easy to Expert+: exact 54/37/30/25/18 %, copy or mirror 73/61/53/44/38 %, rhythm reused 96/91/86/85/83 % |
| `compare` | notes per second and distributions against 77 human maps | inside or near [p10/p50/p90] |

## External validators

1. **BeatSaver**: the server's own code. `ACCEPT` or the exact reason. This one decides.
2. **MapCheck**: community checker. `ERROR` parity on Easy or Normal is intended when a hand repeats a down cut after a rest or a held note; `rules` showing 0 for that level confirms that every repeat is slow enough. An error 1-3 beats after a reset can be its echo. On Hard and up it is a real fault, except the first hit after several seconds of silence. `outsidePlayable` means something after the audio ends. `Excessive double` on Easy is a warning.
3. **BeatLeader analyzer**: second parity opinion and a difficulty rating. Reference for a curated rock map: pass 0.6 / 1.2 / 1.8 / 2.9 / 3.8 from Easy to Expert+.

Exit code 0 only means that every block ran and BeatSaver accepts the map. MapCheck errors do not change it: read its lines. Ignore the tiny `previewMp3=` size: the local audio reader stops early, also with published human maps whose real preview on BeatSaver has its full 10 seconds.

## Looking

Take the first gesture, a stop, a chorus entry, the darkest cue, the dodge walls, the last chorus and the ending. Check: notes readable against lights and walls, blackout just before the drop, everything lit on it, no wall across a trail, the ending fades with the music. ArcViewer imitates the stages; brightness in the game may differ.

Without the preview tool, the user can open the zip at https://allpoland.github.io/ArcViewer/.

## Before saying it is done

State what was checked and what was not. A headset test is always missing unless the user did it: say so.
