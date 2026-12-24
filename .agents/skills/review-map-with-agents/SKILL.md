---
name: review-map-with-agents
description: Use when a built map needs a quality pass, playtest reading, reviewers or critique, when fixing specific notes by hand, editing touchups.py, or when the user says a moment feels wrong, boring, awkward or off.
---

# Review and hand-edit

Validators prove a map is legal. Only reading it note by note against the music and the words shows whether it is good. Every serious improvement in this project came from this step.

## Read

```bash
python -m bsagent at <slug> 1:02 Expert         # a second the player reports -> map beat, song bar, section, words, notes
python -m bsagent view <slug> Expert 104 140    # map beats: left | right, lane row arrow, ~R->116 = trail
python -m bsagent show <slug> 25 34             # the same passage of the song, in song bars
```

Map beat = seconds in the game x bpm / 60 = song beat + `pad_beats`. Song bar = song beat / 4, counted from 0. The game, `view` and `preview` use map time; `show` prints seconds of the original audio, which run a little earlier (it says how much).

Ask of each passage: would I know which word or drum this is? Do my hands arrive ready? Is the big moment bigger than what surrounds it? Did this chorus come back the way I learned it?

## Edit

A hit lists **all** notes of that beat: `L01d R30d+31d` (hand, lane and row, cut `u d l r ul ur dl dr`, `+` stacks a cube with the same cut). Empty means no note, so the same form adds and removes.

```bash
echo '[[116, "L10d R20ur", "L01ul R31ur"], [115, "L01u", ""]]' > work/edits.json
python -m bsagent try <slug> Expert work/edits.json     # on a copy: "new problems: none" and gesture coverage
python -m bsagent view <slug> Expert 108 120 --trial    # the copy; with try --out DIR use --trial DIR
```

Then append the tuples to `EDITS['Expert']` in `songs/<slug>/touchups.py` (they apply in order) and run `package` and `check`.

- Parity: changing one cut from down to up flips the rest of that hand. Fix it nearby, usually 1-3 hits: remove or add a passing note.
- Trails follow their notes by themselves; they vanish if an end loses that hand. Add one with `ARCS = {'Easy': [(312, 314, 'LR')]}` (no note of that hand in between).
- Repeat the edit in every chorus.

## In parallel

One reader per group, each with a role, on a map nobody is rebuilding:

| Reader | Files | Looks for |
|---|---|---|
| strong player | Expert+, Expert | hook gestures exact, wrists, tangles, same-hand marathons, wow moments, growth |
| teacher | Hard, Normal | understandable pulse, true two-hand gestures, no surprise jumps |
| first-timer's coach | Easy | steady pulse, comfort, resets, holes, same chorus every time |
| eye | screenshots | contrast, readability, walls against trails, story of the light |

Prompt template and answer format: [prompts.md](prompts.md). Ask for tested edits, not opinions: each reader runs `try` and returns only lists that pass.

Merging: apply lists one difficulty at a time, stop on any mismatch, and trust the data when two readers disagree. Prefer the change that serves the song's story. Then validate again: reviewers do not run the full validators.

## When to edit and when to rebuild

- **A finished song with many edits: always edit.** A rebuild with a changed plan loses them all.
- A new song: up to about 80 edits per difficulty, edit. A wrong section, motif or accent: fix `song.py`, rebuild, redo the edits.
- The same fault in every song: the engine (plan-and-build-map).

"Boring chorus", "more punch": 5-10 edits per level there. Single notes on snares and crashes become two-hand hits, two-hand hits become stacks (Expert and up), up cuts reach the top row, and a `burst` light falls on the entry. Do not add speed. Ask which song and level if they did not say.
