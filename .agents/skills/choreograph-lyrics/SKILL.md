---
name: choreograph-lyrics
description: Use when a map must express the meaning, emotion or story of a song, when assigning gestures, held-note trails (arcs) or word-painting lights to lyrics, or when a map is in sync but feels disconnected from what the singer says.
---

# Choreograph the lyrics

The player should do with the body what the words say. Read the whole text first and write down, yourself, what the song is about and how the feeling moves from start to end. Every gesture then serves that story.

**Input**: `python -m bsagent words <slug>`, `python -m bsagent show <slug>`, sections in `song.py`.
**Output**: one JSON with gestures, holds and lights, then `python -m bsagent choreography <slug> file.json`, which checks it and writes `songs/<slug>/lyrics.py`. A block that is not in the file stays as it was; a block that is there replaces the old one. To change a few cues of a finished song, edit `lyrics.py`.

## Method

1. **Story** in 3-5 sentences: who speaks, what they want, how it changes per section.
2. **Hook**: the line people remember gets one gesture nobody else uses, the same every time. Example: a chorus that keeps asking "why?" makes the player shrug: both hands swing down before the word, both hands go up and out on it.
3. **Images**: go through the text and keep only words you could mime. Opening, hugging, flying, aiming, falling, doubting. Empty words get nothing.
4. **Echoes**: opposite ideas get mirrored gestures (*lose* apart, *find* together). Repeated lines get identical cues at the same relative beats; the last chorus may add, never change.
5. **Held notes**: every vowel the singer really sustains for 0.45 s or more becomes a trail.
6. **Light**: the same image always gets the same light, and most of the song stays with the normal show, or nothing stands out.

## Gestures (`cues`)

| pose | the player | good for |
|---|---|---|
| `shrug` | both palms up and out | questions, disbelief, who cares |
| `open` | hands swing outwards | come in, wonder, welcome |
| `together` | hands meet at the centre | kiss, you and me, stay, hug |
| `apart` | hands to the far lanes | leaving, losing, everything else |
| `slam` | both down, hard | all in, decision |
| `fly` | up to the top row | flying, floating, highest joy |
| `doubt` | one up, one down | I do not know, maybe |
| `sway_left` / `sway_right` | both lean the same way | dancing, waves, night |
| `rise` / `fall` | one hand up / down | more, wake up / yes, give in |
| `reach` | one hand far out | aim, shoot, touch, never seen |
| `weave` | one hand crosses softly | untangle, swirl (Expert and up) |

Fields: `b` song beat, `word`, `pose`, `hit` (`double` or `single`), `strength` (3 = every difficulty, 2 = Normal and up, 1 = Expert and up).

- Put `b` on the attack of the **stressed** syllable (`words --attacks`), in steps of 0.5; 0.25 only with a real attack there.
- One cue every 2 to 3 seconds of singing where the text gives an image; at least 1 beat apart, 2 beats after a strength-3 double.
- Easy plays whole beats: cues between two beats move to the later one. Keep strength 3 for the real images, so that two-hand hits stay under about a third there.
- Hands alternate down and up. `shrug`, `fly`, `rise` need the previous hit to go down. Before each strength-3 `shrug` the engine adds the loading down-swing by itself, 1.5 beats earlier (2 on Easy, and on Normal above 152 BPM; 3 on Easy above 171 BPM): leave that beat free.
- A **shape** drawn with cubes (a heart) is not a pose. Add it by hand after `package`, on Expert and up, on a two-hand down hit with room around it: `L02d+01d+10d R32d+31d+20d`. Test it with `try`, look at it with `preview`, and use `together` on the easier levels.
- On bars with dodge walls use sways to the free side, or singles.

## Held notes (`holds`)

`b` where the vowel starts, `end` where it is released (1 to 4 beats), `word`, `shape` (`flat`, `rising`, `falling`, `wave`), `weight` (same scale as strength). Check in `show` that the pitch goes on without a new voice attack. Holds never overlap. One that leads into an accent starts at least 2 beats before it, so that both hands can arrive together. One hand rides the trail while the other keeps a light pulse.

## Lights (`lights`)

`b`, `dur` in beats, `kind`, `word`. 12 to 18 per minute.

| kind | what happens | good for |
|---|---|---|
| `dark` | everything off, at most 2.5 beats | forgetting, night, closing the eyes |
| `burst` | all lights at once | kiss, shot, decision; best right after `dark` |
| `sparkle` | glitter on the rings | shine, magic, admiration |
| `glow_up` / `glow_down` | slow swell / fade | discovering / letting go |
| `hold` | side lasers stay lit | sustained words, open arms |
| `electric` | lasers alternate fast | nerves, energy, craziness |
| `sweep` | rings spin and zoom | dancing, lifting |
| `left` / `right` | one side only | losing someone, two people |
| `door` | side walls form a corridor, at most 1.5 beats | come in, enter; needs both outer lanes free |

Nothing faster than half a beat. `dark` must run right up to the burst that answers it.

## JSON

```json
{"gestures": {"cues": [{"b": 96, "word": "open", "pose": "open", "hit": "double", "strength": 3}]},
 "holds": {"holds": [{"b": 96, "end": 97.5, "word": "open", "shape": "rising", "weight": 3}]},
 "lights": {"lights": [{"b": 94.5, "dur": 1, "kind": "door", "word": "come in"}]}}
```

In parallel: one agent per block, each given your story, the hook and the rules above. Prompt templates: [prompts.md](prompts.md).

## Check

After `package`, `python -m bsagent check <slug> --only lyrics` names the gestures that did not get their shape (song beats) and tells whether repeated words feel the same every time. `71 of 74 asked` means three cues had no room next to a neighbour. Fix by hand (review-map-with-agents), hook first.
