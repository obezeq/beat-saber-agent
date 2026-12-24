#!/bin/bash
# levels.webp from nothing: one second of the example map on three levels, then crop, scale and label.
#   make_levels.sh <project folder> <map.zip> <out folder> [second of the map, default 19.0]
# 19.0 s = map beat 39.6, a moment before the word "open" comes back (map beat 40, song beat 32).
# Needs: node bsagent/preview/shot.mjs --setup (once), Python with Pillow, Noto Sans Bold (OFL; --font in compose.py).
# Notes, walls and light colours are the same in every run; the laser angles are random, as in the game.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
PROJECT=$1 ZIP=$2 OUT=$3 AT=${4:-19.0}
mkdir -p "$OUT/source"
for d in Easy Hard ExpertPlus; do   # one browser after another
  nice -n 10 node "$PROJECT/bsagent/preview/shot.mjs" "$ZIP" "$OUT/source" --diff $d --at "$AT" --width 2560 --height 1440
done
nice -n 10 python3 "$HERE/compose.py" "$OUT/source" "$AT" "$OUT/levels.webp"
