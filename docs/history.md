# Lessons and decisions

What was built, what failed and why things are the way they are, so that nobody has to rediscover it. It comes from two complete songs, called here the first and the second song. Their files are private.

## Version 1: accurate

**Research.** Mapping craft (`mapping-craft.md`), formats and upload rules (`format-and-upload.md`), and statistics from 77 well-rated human maps (71 of them curated; `corpus-notes.md`, `bsagent/data/`), used as a prior for pattern choice. Only aggregates were kept; no map was copied.

**Audio.** Demucs stems, beat_this beats, own onset detectors per instrument. In both songs the snares sit within 2 ms of the grid.

**Engine.** Beam search over swings with hard rules (alternating parity, wrist turn, vision, handclaps, saber paths) and soft costs (human transition statistics, motif repetition, pitch, variety). Easier levels are subsets of the harder ones, their flow is searched again.

**First review.** Five readers, verdict: accurate and clean, but not exciting.

| Finding | Fix |
|---|---|
| Only 3 of 15 chorus entries were two-hand hits | accents clear their surroundings and are always doubles |
| Emphasis inverted: more doubles in quiet parts | double ratio scales with energy; phrase anchors |
| Easy flipped between beats 1-3 and 2-4 | one pulse per section, claps when the band plays, no notes without a drum |
| A third chorus two bars out of phase | `phase`, and motif lengths other than 8 bars |
| Expert felt like a busier Hard | same hand allowed on half beats, stacks |
| Expert+ choruses with one tilted wrist motion 28 times in a row | only natural diagonals rewarded, cost for inward tilt |
| Cubes inside decorative frames; teal walls next to teal notes | frames avoid row 1; wall hue moved away from both hands |
| Lights as bright in the verse as in the chorus | brightness follows energy, blackout before drops |

## Version 2: the lyrics

The first version was in sync and still felt disconnected from what the singer said. So the words became part of the plan.

**Transcription.** ElevenLabs Scribe v3 and AssemblyAI Universal 3.6 through OpenRouter on the isolated voice: 97 to 98 % of the words equal in both songs, about 0.03 dollars per song and pair of engines. The meaning is read by the coding agent itself.

**In the engine.** Pose vocabulary (`poses.py`), held hands (one saber rides the trail, the other keeps the pulse), a loading down-swing before each strong shrug, passing notes that may be doubled or dropped so both hands arrive ready, a beam that keeps every up/down readiness alive, word-painting lights, doors.

**Results.** Gestures on a note 100 %, right shape 91-100 %, held notes with trail 82-100 %. Seven readers proposed 532 tested hand edits and all fitted. Lights that faded instead of holding, a dark cue one beat short of its burst and walls across 37 trails were found by looking at screenshots.

**Endings.** One original goes silent and then returns 20 dB lower. Version 1 cut that return by mistake. The rule since then: nothing is cut unless the owner of the song decides it (`map_end`).

## Failures worth remembering

| What happened | Lesson, now in the code or a skill |
|---|---|
| Tempo fitted on beat numbers came out 2 % too high | fit phase coherence (`audio/beats.py`) |
| librosa's `pyin` crashed inside numba | own YIN pitch tracker |
| Kick detector found 1200 "kicks", 43 % on false sixteenths | classify real drum attacks by the jump in low energy |
| `alimiter` delayed the song 5 ms | `latency=1` |
| Info 2.1.0 needs game 1.31 | Info 2.0.0 + beatmaps 3.2.0 |
| Always taking the likeliest pattern put 68 % of notes in one cell | sample with `temp`, discount popularity |
| Phrase ends painted the hands into a corner | look a few events ahead before committing a phrase |
| Ten builds, several reviewers and other projects at once: load 60, timeouts | one build at a time, reviewers use `try` |
| Direct convolution over a whole song hung the machine | FFT or cumulative sums |
| Above 152 BPM the hand that loads a shrug had no time to come back | the loading swing moves earlier on fast songs (`load_back`) |
| The first instructions said to upload a new version directly | BeatSaver hides the box until the current version is unpublished |

## Reference build

`python -m bsagent demo`, `build demo`, then `package` and `check`. A change in the engine should explain any difference:

| `demo` | Easy | Normal | Hard | Expert | Expert+ |
|---|---|---|---|---|---|
| notes | 60 | 74 | 131 | 165 | 198 |
| notes per second | 1.30 | 1.61 | 2.84 | 3.58 | 4.30 |
| gestures in the right shape | 100 % | 100 % | 100 % | 100 % | 100 % |

Builds are deterministic for a given plan, seed and interpreter. Behaviour that changes notes goes behind `plan['engine']`: version 2 made the loading swing and the shrug two-handed on every level and tempo, songs made before it keep `engine=1`.

Known limits: Expert allows same-hand swings at 180-200 ms, demanding for its level. On Easy and Normal a few slow repeated down cuts on accents are intended.

## The skills

They were tested by agents that knew nothing of the project: two made complete maps of excerpts with only this repository, one answered fourteen typical requests, one checked every statement against the code, one installed a simulated clone. The two excerpts, of 45 and 51 seconds, took them 21 to 28 minutes each on a busy machine. Their findings became the commands `at` and `words --attacks`, the report of repeated bars, the warnings about a different recording and about seventy corrections.

## Not done

- No detailed headset playtest. The most valuable next input is how a map feels at a given second.
- Songs with a changing tempo: the grid is constant. Beat Saber supports tempo events; the pipeline does not write them yet.
- ScoreSaber or BeatLeader ranking was never a goal.
