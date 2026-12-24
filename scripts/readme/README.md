# Pictures of the README

Everything is drawn from the example song, so the pictures can be made again after a change:

```bash
python -m bsagent demo && python -m bsagent build demo && python -m bsagent cover demo && python -m bsagent package demo
python scripts/readme/generate.py --map "maps/Example - Four Words/NormalStandard.dat" --out docs/images/cover.svg
python scripts/readme/png.py --map "maps/Example - Four Words/NormalStandard.dat" --out docs/images
bash scripts/readme/make_levels.sh . "maps/Example - Four Words.zip" work/levels     # needs Pillow and the preview tools
```

`cover.svg` is the animated cover, `cover-still.png` the version for people who ask for less motion, `social-preview.png` the picture for links: upload it in the repository settings, under Social preview. The letters come from open fonts (SIL Open Font License, notice inside `glyphs.json`).
