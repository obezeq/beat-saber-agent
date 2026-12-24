# Beat Saber Agent

This repository turns a song into a Beat Saber map with five difficulties whose notes follow the instruments **and whose gestures follow the lyrics**. It holds the pipeline (`bsagent/`), the mapping knowledge gathered while making real maps, and skills that walk any coding agent through a new song.

**If `songs/NOTES.md` exists, read it**: the state of the songs on this machine and what their owner decided. Songs and maps are private, git ignores them.

No `songs/` folder yet? That is normal in a new clone. Run `python -m bsagent demo` for a complete example, or start with the skill `create-beat-saber-map`. After finishing a song, note its state and the user's decisions in `songs/NOTES.md`.

Everything needed is local. Do not research mapping rules, file formats or upload steps on the web again unless something here proves wrong.

## Skills

Before working on a song, read the matching skill. They live in `.agents/skills/<name>/SKILL.md` (Codex, OpenCode, others) and are linked in `.claude/skills/` (Claude Code). If your agent does not load skills by itself, open the file. **Start with `create-beat-saber-map`**: it gives the order and points to the rest.

| Skill | Use it for |
|---|---|
| `create-beat-saber-map` | a new song or a full redo, from audio file to zip; acceptance targets |
| `analyze-song-audio` | tempo, beat grid, stems, sections, hidden or quiet endings |
| `transcribe-song-lyrics` | word timings through OpenRouter or another connected service |
| `choreograph-lyrics` | what the song says, turned into gestures, held-note trails and lights |
| `plan-and-build-map` | `song.py`, density, accents, building, cover, packaging, tuning |
| `beat-saber-mapping-rules` | parity, vision, density, speed, walls, lights, what each level should feel like |
| `review-map-with-agents` | reading note by note, parallel reviewers, hand edits |
| `validate-and-preview-map` | sync, parity, BeatSaver acceptance, screenshots |
| `publish-to-beatsaver` | BSManager import, first upload, updating a published map |

Improving a process? Change the skill in the same piece of work, so that the next song benefits.

## Setup and commands

```bash
bash scripts/setup.sh --validators       # once: .venv, PyPy, map validators
node bsagent/preview/shot.mjs --setup    # once: screenshots
source .venv/bin/activate
python -m bsagent doctor                 # what is installed, is the key there
python -m bsagent -h                     # all commands
python -m unittest discover -s tests     # before finishing any change in bsagent/ or in a skill
```

`demo` creates `songs/demo`, an invented 48-second song with four words: the quickest way to see the whole path and a complete example of `song.py` and `lyrics.py` (`bsagent/data/demo/`).

Per song: `new`, `analyze`, `show`, `transcribe`, `words`, `choreography`, `build`, `cover`, `package`, `check`, `at` (a second in the game -> notes and words), `view`, `try`, `preview`.

## Layout

| Path | What | In git |
|---|---|---|
| `songs/<slug>/` | the decisions: `song.py` (plan), `lyrics.py` (gestures, key words only), `touchups.py` (hand edits), `analysis.json`, cover; `source.*` is the original audio | no |
| `maps/<Artist - Title>/` and `.zip` | the finished map; the zip is what users import or upload | no |
| `work/<slug>/` | stems, transcripts, built notes, screenshots | no |
| `bsagent/` | `audio/`, `lyrics/`, `engine/`, `checks/`, `preview/`, command line | yes |
| `scripts/`, `tests/`, `.github/` | setup, validators, pictures of the README (`scripts/readme/`), tests, forms for GitHub | yes |
| `docs/` | rulebook, format and upload reference, human statistics, lessons and decisions, images | yes |
| `.toolchain/` | PyPy, validators, ArcViewer | no |

`songs/` is the source and `maps/` the result: change a map by editing `songs/`, then `package`. Never edit files in `maps/` by hand. Without `work/<slug>/built`, `package` only adds the music to the finished notes in `maps/` and ignores changes: run `build` first.

How a map is made: `analysis.json` + `song.py` + `lyrics.py` -> `engine/rhythm.py` picks the moments (Expert+ first; Hard and Expert are subsets of the level above, Normal almost, Easy keeps its own steady pulse) -> `engine/search.py` places them with a beam search (hard rules, human transition statistics, motifs, gestures, held hands) -> `touchups.py` -> `engine/emit.py` and `lights.py` add trails, walls and the light show -> `package.py`.

## Project principles

They decide when two good options compete.

- **The map tells the song.** Not only its rhythm: what the singer says. Gestures, held notes kept with trails, lights with meaning.
- **The whole song.** Cut nothing without asking.
- **It must feel good to play**, not merely pass validators, and be right for its level: an absolute beginner on Easy, a real challenge on Expert+.
- Transcription goes through OpenRouter (`OPENROUTER_API_KEY` in `.env`) or another connected service, not through a local speech model. The meaning of the song is interpreted by the agent itself.
- Work in parallel with subagents when the tasks are independent. The machine may be shared: one build at a time, and only stop processes you started.
- Answer in the language the user writes in, plainly, without jargon. Code, docs and commits are in English.

## Rules

- **Secrets**: never print, commit or paste the key; never show `.env`.
- **Copyright**: songs, maps, covers, transcripts and zips never enter git (`/songs/`, `/maps/`, `/work/` are ignored). Do not name the user's songs or artists in tracked files, commits or issues. Covers are original art. Key words of one to three words at most in files and answers.
- **Honesty**: BeatSaver requires declaring these maps as AI-generated. Say what was checked, and that a headset test is missing unless the user did it.
- **Publishing** to BeatSaver or GitHub is the user's action or needs their explicit request.
- **Hand edits are work**: a finished song can hold hundreds in `touchups.py`. Never rebuild it with a changed plan in place; `package` refuses when an edit no longer fits, and that refusal is right.
- After changing the engine, run `demo` and `build demo` in a copy of the repository and compare with the reference in `docs/history.md`. Do the same with finished songs, also in a copy.
- **Git**: run the tests before a commit and, after `git add`, check that `git ls-files | grep -iE '\.(mp3|wav|ogg|egg|zip|flac|m4a|opus|aac|wma|webm|mp4)$|^\.env$|^(songs|maps|work)/'` prints nothing. A fork that also keeps songs or maps should be private. The license is MIT, except `scripts/validators/beatsaver`, written against GPL-3.0 code.
