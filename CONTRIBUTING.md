# Contributing

The most useful contribution is a playtest: play a generated map and say which second felt wrong, on which level. There is a form for it under Issues.

## Code

The tests alone need only [uv](https://docs.astral.sh/uv/): `uv run --no-project --with "numpy>=2" --with "scipy>=1.13" python -m unittest discover -s tests`. For everything else:

```bash
bash scripts/setup.sh --validators
source .venv/bin/activate
python -m unittest discover -s tests
python -m bsagent demo && python -m bsagent build demo      # the reference numbers are in docs/history.md
```

- Read `AGENTS.md` first. It explains the layout and the rules, for people and for coding agents.
- Generated notes are deterministic. A change that alters them goes behind `plan['engine']` and says why the result plays better.
- If you improve a way of working, change its skill in the same pull request.

## What stays out

Songs, maps, covers, transcripts, keys. Git ignores `songs/`, `maps/`, `work/` and `.env`; do not force them in. Describe problems with the level, the second and the notes, and leave commercial music out of issues.
