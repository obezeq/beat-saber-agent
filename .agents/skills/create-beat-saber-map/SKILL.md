---
name: create-beat-saber-map
description: Use when the user gives a song or audio file and wants a Beat Saber map, level or beatmap from it, asks to add a new song to this repository, or asks to redo or improve an existing map end to end.
---

# Create a Beat Saber map

A great map is danced, not only hit: the notes follow the instruments, the gestures follow the words, held notes are kept with trails, and the whole song is there. This skill is the order of work; each step has its own skill with the details. Everything needed is in this repository: do not research Beat Saber mapping on the web again.

Run commands from the repository root with the project environment: `source .venv/bin/activate` (missing? `bash scripts/setup.sh --validators`). `python -m bsagent doctor` shows what is installed.

No audio file? Ask the user for it; do not download songs.

## Steps

| # | Do | Command | Skill | Done when |
|---|---|---|---|---|
| 1 | Create the song folder | `python -m bsagent new <slug> <audio> --title T --artist A --language es` | | `songs/<slug>/song.py` exists |
| 2 | Analyze the audio | `python -m bsagent analyze <slug>` | analyze-song-audio | grid confirmed and `bpm`, `beat0` written in `song.py`; first version of sections, accents and dodges there too; quiet endings accounted for |
| 3 | Transcribe the lyrics | `python -m bsagent transcribe <slug>` then `words <slug>` | transcribe-song-lyrics | two engines agree on > 90 % of the words |
| 4 | Decide what the song says and turn it into gestures, held notes and light | `python -m bsagent choreography <slug> file.json` | choreograph-lyrics | `lyrics.py` written |
| 5 | Finish the musical plan and build | `python -m bsagent build <slug>` | plan-and-build-map | five difficulties, no dropped notes in `fixes` |
| 6 | Cover and package | edit `cover.html`, `cover <slug>`, `package <slug>` | plan-and-build-map | `maps/<folder>.zip` |
| 7 | Validate and look at it | `check <slug>`, `preview <slug> --at ...` | validate-and-preview-map | acceptance table below is met |
| 8 | Read it note by note against the lyrics, fix by hand edits, repeat 6-7 | `try`, `touchups.py` | review-map-with-agents | reviewers would ship every difficulty |
| 9 | Deliver and explain how to import or upload | | publish-to-beatsaver | user has the zip path |

Mapping questions at any step (what is comfortable, how dense, how fast): beat-saber-mapping-rules.

## Work in parallel

- Steps 2 and 3 for several songs at once; within a song, transcription can start as soon as the voice is separated.
- Step 4: one agent each for gestures, held notes and lights. Step 8: one reader per difficulty group plus one that looks at screenshots.
- Never let two agents build or edit the same song. A build keeps half of the cores busy for minutes: one at a time, and reviewers test edits with `try`, not with `build`.
- No subagents available? Do the same roles one after another.

## Acceptance

| Check (`python -m bsagent check <slug>`) | Target |
|---|---|
| Song | `COMPLETE`; ending early only if the user asked (`map_end`) |
| Sync | median within +-5 ms, the three thirds within about 6 ms of each other; first note at 2 s or later |
| Validators | BeatSaver `ACCEPT`; 0 parity errors on Hard, Expert, Expert+; on Easy/Normal only slow resets on purpose |
| Accents | two hands (`D` or `W`) on every accent of every difficulty |
| Emphasis | share of doubles in loud sections at least that of quiet ones (3 points of tolerance) |
| Lyrics | gesture words 100 % on a note, >= 90 % right shape, the hook the same every time (`repeated ... same hands n/n`, for words sung twice or more); >= 80 % of held notes with a trail |
| Curve | notes per second about 1.3 / 2.0 / 3.1 / 4.4 / 5.4 (block `compare`), each step clearly harder. For a normal mix of verses and choruses; an excerpt that is all chorus lands higher |

## Tell the user

- What the map does with the song, in plain words, and where the zip is.
- That nobody has played it in a headset yet, unless they did. Offer to fix anything they feel, given the second and the difficulty.
- Before any upload: these maps must be declared as AI-generated (publish-to-beatsaver).
