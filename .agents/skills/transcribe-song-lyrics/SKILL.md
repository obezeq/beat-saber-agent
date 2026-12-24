---
name: transcribe-song-lyrics
description: Use when lyrics or word timings of a song are needed, when the user mentions OpenRouter, an API key, transcription or speech to text, or when a map must follow what the song says.
---

# Transcribe the lyrics

Transcription goes through a hosted speech model, by default OpenRouter. This project does not run local speech models: hosted ones are more practical here and cost about $0.03 per song. If the user prefers one anyway, any tool that returns word times works (see Other sources). The model only writes down words and times. What the song means is your job (choreograph-lyrics), not a request to another model.

```bash
python -m bsagent transcribe <slug>     # two engines on the isolated voice, about $0.03 per song
python -m bsagent words <slug>          # words per bar: word@beat, ~length when held, (?) = engines disagree
python -m bsagent words <slug> --attacks   # plus the beats of the real voice attacks inside each word
```

## Key

`OPENROUTER_API_KEY` from the environment or from `.env` at the root (git-ignored, template in `.env.example`). Never print it, commit it or paste it in a prompt. To see if it is there: `python -m bsagent doctor`. If it is missing, ask the user to create one at https://openrouter.ai/keys and put it in `.env`; continue with the audio analysis meanwhile. With no key and no other service, offer a map that follows only the instruments (skip `lyrics.py`) and say that the gestures will be missing.

## Reading the result

- Agreement above 90 % between engines is normal for clear singing. Below 80 %: check that the voice stem is good, set `language` in `song.py`, or add a third engine with `--models`.
- Word starts are 50-200 ms early or late. Use them to know *which* word is where, and take the exact beat from `--attacks` or the voice column of `show`.
- `[singing]`, applause and similar tags are not words.
- A first word before bar 0 means the song starts with a pick-up: give the plan a section starting at bar -1.
- Words after the apparent end of the song mean it is not over (analyze-song-audio, step 3).

## Other sources

Any tool with word times works, for example another provider's API the user has connected. Save its result as `work/<slug>/transcripts/<name>.json`:

```json
{"words": [{"word": "hola", "start": 12.34, "end": 12.80}]}
```

If an engine disappears, list the current ones and pass two of them with `--models`:

```bash
curl -s "https://openrouter.ai/api/v1/models?output_modalities=transcription" | python3 -c "import json,sys; [print(m['id']) for m in json.load(sys.stdin)['data']]"
```

The engine must return word times (`verbose_json` with `words`); some reject it.

## Copyright

Full lyrics stay in `work/` (git-ignored). `lyrics.py`, reports and commit messages carry key words of one to three words, never lines.
