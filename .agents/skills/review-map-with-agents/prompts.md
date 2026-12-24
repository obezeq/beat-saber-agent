# Prompt for a reader

```
You review a Beat Saber map that must tell THE LYRICS with gestures, keep sustained voice notes with trails, stay in sync and be fun.
Song <slug>: <story and hook in 3 sentences>. You are <role> and read <difficulties> completely, first note to last, as if playing it.
Read .agents/skills/review-map-with-agents/SKILL.md and .agents/skills/beat-saber-mapping-rules/SKILL.md first.
Gesture plan in song beats: songs/<slug>/lyrics.py. Map beat = song beat + <pad_beats> (`python -m bsagent at` converts seconds). Validator output: <file>.
Do not build, package or change project files; the machine is shared. Test edits with
`python -m bsagent try <slug> <Difficulty> <your file.json> --out work/<slug>/review-<role>-<Difficulty>`: the final list must say "new problems: none" and must not lower gesture coverage.
At most 40 edits per difficulty, only what a player would feel; hook first. Nobody has played it in a headset: say what you could not judge.
```

Answer format:

```json
{"ship": true, "verdict": "3-5 honest sentences", "best_moments": ["..."],
 "edits": [{"difficulty": "Expert", "beat": 116, "was": "L10d R20ur", "now": "L01ul R31ur", "why": "both hands open on the word"}],
 "unresolved": ["what hand edits cannot fix, with place and suggestion"]}
```

For the reader who looks at pictures: replace the reading by `python -m bsagent preview <slug> --at <seconds>` on about eight moments (intro, first gesture, stop, chorus entry, darkest cue, dodge walls, last chorus, ending), and ask for findings with file and value to change.
