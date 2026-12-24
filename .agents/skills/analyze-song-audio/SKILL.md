---
name: analyze-song-audio
description: Use when a song needs its tempo, beat grid, stems, sections or note onsets for mapping, when notes feel early, late or drifting, when bpm or beat0 look wrong, or when part of a song seems silent, missing or cut.
---

# Analyze a song

`python -m bsagent analyze <slug>` decodes, separates four stems (voice, drums, bass, other), tracks beats and writes `songs/<slug>/analysis.json`: attacks of each instrument on a quarter-beat grid. Stems take 2 times the song length on a free CPU and up to 10 times on a busy one: run it in the background and wait for `work/<slug>/stems/vocals.wav`. Finished steps are skipped; repeat one with `--step decode|separate|beats|table`.

You cannot hear the song. `show` is your ears; read all of it before planning.

## 1. Confirm the grid

The tool proposes `bpm` and `beat0` (second where bar 0 starts). Accept it when:

| Output | Good | Otherwise |
|---|---|---|
| `snare` and `kick` `dev med` | within +-5 ms | shift `beat0` by that amount; when they differ by more than 5 ms, put `beat0` halfway |
| `snare ... iqr` | under 12 ms | wrong bpm, swing, or a live band |
| phase over time | flat in every loud passage | steady slope: bpm slightly off. Jump at one point: the song has an edit there. Another slope from one point on: **the tempo changes, which is not supported** |
| downbeat votes | one clear winner | check in `show` which beat has the crash, the chord change and the first stressed syllable |

Bass and voice always deviate more (30-50 ms): singers phrase loosely and basses attack softly. Do not tune the grid to them. Commercial pop is nearly always a whole or half bpm; prefer 128.0 to 127.97. If the map would feel twice too fast or too slow, halve or double bpm and keep `beat0`.

A song that changes tempo: stop and tell the user. Either the map ends before the change (`map_end`, if they agree) or the pipeline has to learn tempo events first (`docs/format-and-upload.md` section 3.4). Never average two tempos.

Write `bpm` and `beat0` in `song.py`, then `python -m bsagent analyze <slug> --step table` and check again.

## 2. Read the music

`python -m bsagent show <slug> [bar0 bar1]` prints one line per bar: levels per stem, then 16 slots per instrument (`9...|..8.|....` = strong on beat 1 and on 2-and) and the sung pitch. From it, list:

- **Sections**: where the drums enter or leave, where the voice stops, where the level jumps. Bars start at 0.
- **Lead per section**: voice, riff, drums. Notes will follow it.
- **Accents**: first beat of each chorus, crashes, stops, final hit.
- **Groove**: the drum figure that repeats. It becomes the backbone of the chorus.
- **Form**: how many bars until the melody repeats. `--step table` prints it: `58=26` means bar 58 sounds like bar 26. Phrases of 12 or 14 bars exist, and a chorus may start before the drums return.
- **Stops**: bars with every stem below about -45 dB.

## 3. Account for every second

Compare the last bars with the length of the file. A passage 20 dB below the song can still be sung: the tool prints a NOTE when it finds one. Do not cut the start or the end of a song because it looks silent. Map it, or ask the user where it should end (`map_end`, in map seconds).

A quiet reprise recorded off the grid: `echo=dict(src=<original bar>, dst=<bar>, bars=n)` in the plan, a section over `dst` with `offset=<beats>`, and `lift=(start, full, dB)` in song seconds: the volume rises from `start`, is +dB from `full` on, and stays there. Find the offset by cross-correlating the voice stem with the original passage.

An ending cut off in the middle of the music (excerpts, bad downloads): `tail=1.5` adds that much silence.

The step also prints the loudness and a `gain` for `song.py`.

## Mistakes already made here

| Mistake | Result |
|---|---|
| Fitting the tempo on beat numbers | the tracker skips beats in quiet parts and the bpm came out 2 % wrong; the tool fits phase instead |
| Treating a -39 dB ending as silence | a sung reprise was cut |
| Assuming 8-bar choruses | one chorus was mapped two bars out of phase and felt random |
| Trusting 1/16 syllables | loose singing became stumbling notes; the tool folds them to the nearest 1/8 |
