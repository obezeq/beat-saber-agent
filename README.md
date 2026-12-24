<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/cover-still.png">
    <img src="docs/images/cover.svg" width="100%" alt="Beat Saber Agent. Give your AI agent a song, get a Beat Saber map that moves to the lyrics. The line under the file name becomes the track; cubes arrive on the beat and two sabers cut them as the sung words appear: open, fly, hold on, together.">
  </picture>
</p>

# Beat Saber Agent

Instructions and tools for AI coding agents such as Claude Code, Codex or OpenCode. You give the agent a song file and it makes a Beat Saber map: a zip with five difficulties, a light show and a cover, ready to import.

The notes follow the instruments. The gestures follow the lyrics: your hands rise on "fly", open on "open" and follow a trail for as long as the singer holds the note.

It runs on Linux; on Windows it should run inside WSL2, which has not been tested yet. Every map is checked with BeatSaver's own validation code, but no detailed playtest in a headset has been reported so far.

## Make a map

1. Do the [setup](#setup), once.
2. Open the folder in your agent and ask:

   ```text
   Make a Beat Saber map of
   ~/Music/my-song.mp3.
   Follow what the lyrics say.
   ```

3. Take the zip from `maps/` and drag it into [BSManager](https://github.com/Zagrios/bs-manager), or unpack it into `Beat Saber_Data/CustomLevels`. As with any custom song, the game needs the SongCore mod.
4. Play it. If a moment feels wrong, tell the agent the second and the level: "1:02 on Expert is awkward". It can find those notes and change them.

**Time:** in our tests, on a busy computer, agents needed 21 to 28 minutes for excerpts of 45 to 51 seconds. A whole song takes longer.

**Cost:** transcribing the lyrics costs about 0.03 dollars per song on OpenRouter. What your agent uses comes on top and depends on your plan.

## What comes out

<p align="center"><img src="docs/images/levels.webp" width="100%" alt="The word open in the example song on Easy, Hard and Expert+, seen from the player's position"></p>

The word "open" in the example song, on Easy, Hard and Expert+. Every level has a gesture for the word; the harder ones add notes and walls.

Git ignores `songs/`, `maps/` and `work/`, so your music and your maps stay out of your commits. To get the lyrics, the voice of the song, separated from the music, is sent to OpenRouter.

## Setup

You need Linux on a 64-bit Intel or AMD processor, [uv](https://docs.astral.sh/uv/), `ffmpeg`, [Node.js](https://nodejs.org) 22.12 or newer, Chrome or Chromium, and about 2 GB of disk (more while it installs), plus 300 to 400 MB per song. The setup script says what is missing.

Clone this repository, open a terminal in its folder and run:

```bash
# once: Python tools and map validators
bash scripts/setup.sh --validators
# once: the viewer for screenshots
node bsagent/preview/shot.mjs --setup

# in every new terminal
source .venv/bin/activate
# what is installed, what is missing
python -m bsagent doctor
```

For the lyrics, copy `.env.example` to `.env` and add an [OpenRouter](https://openrouter.ai) key. Without a key the map follows only the instruments.

Not used to a terminal? Ask your agent to clone this repository and do the setup. You may have to install some programs yourself.

## Try it without a song

After the setup you can build a 48-second example. A small synthesizer plays it; nobody sings, and its four words (open, fly, hold on, together) are written in the plan. It needs no key:

```bash
python -m bsagent demo
python -m bsagent build demo
python -m bsagent cover demo
python -m bsagent package demo
python -m bsagent check demo
```

The result is `maps/Example - Four Words.zip`. Import it like any other map, or look at it in the browser with [ArcViewer](https://allpoland.github.io/ArcViewer/).

## How it works

| Step | What the agent does |
|---|---|
| [Listen](.agents/skills/analyze-song-audio/SKILL.md) | separates the instruments and finds the tempo, the beats and the sections |
| [Read](.agents/skills/transcribe-song-lyrics/SKILL.md) | gets the lyrics and the time of each word through OpenRouter |
| [Choreograph](.agents/skills/choreograph-lyrics/SKILL.md) | decides which words become gestures, trails and light |
| [Build](.agents/skills/plan-and-build-map/SKILL.md) | writes the plan of the song and generates the five levels |
| [Review](.agents/skills/review-map-with-agents/SKILL.md) | reads the map note by note against the words and corrects single notes |
| [Validate](.agents/skills/validate-and-preview-map/SKILL.md) | measures the timing, checks the swings and runs BeatSaver's validation |
| [Deliver](.agents/skills/publish-to-beatsaver/SKILL.md) | explains how to import the map, and how to publish it if you want to |

Each step is a skill: a text file with instructions that you can read and change. Two more skills hold [the order of work and the targets for a map](.agents/skills/create-beat-saber-map/SKILL.md) and [the mapping rules](.agents/skills/beat-saber-mapping-rules/SKILL.md).

The agent makes the musical decisions and writes them down in small files, one folder per song. The engine, a program in this repository, turns them into notes; the same plan always gives the same notes. It chooses patterns with statistics from 77 maps made by people and with fixed rules: up and down cuts alternate in each hand except after a pause (mappers call this parity), notes do not hide the ones behind them, and a saber does not pass through the other hand's notes.

You can run every step yourself: `python -m bsagent -h` lists the commands, and [AGENTS.md](AGENTS.md) explains the layout.

- [Mapping craft](docs/mapping-craft.md): the rulebook behind the engine and the skills
- [Format and upload](docs/format-and-upload.md): file formats, audio, environments, BeatSaver's rules
- [Corpus notes](docs/corpus-notes.md): how 77 human maps are built, in numbers
- [Lessons and decisions](docs/history.md): what failed and why things are the way they are

## Limits

- The checks measure timing, swings and file format, not whether a map is fun. Play yours before you share it.
- The agent does not hear the song. It works from measurements of the audio and from the transcribed words.
- So far it has been used on two whole songs and a few excerpts.
- The tempo has to be constant. Songs that change tempo are not supported yet.
- macOS is not supported.

## Before you upload

You can play your map without uploading it. If you do upload it, BeatSaver's [terms](https://beatsaver.com/policy/tos) require you to declare it as AI-generated. Declared maps are hidden from the default search and may be removed after 90 days. You also need the right to distribute the music.

This is a fan project, not affiliated with Beat Games, Meta or BeatSaver.

## Contributing

The most useful help is a playtest: play a map and report the second and the level that felt wrong. [CONTRIBUTING.md](CONTRIBUTING.md) has the details, also for code.

## Credits

[Demucs](https://github.com/facebookresearch/demucs), [beat_this](https://github.com/CPJKU/beat_this), [BeatSaver](https://github.com/beatmaps-io), [BeatSaber-MapCheck](https://github.com/KivalEvan/BeatSaber-MapCheck), [BeatLeader analyzer](https://github.com/BeatLeader/beatleader-analyzer), [ArcViewer](https://github.com/AllPoland/ArcViewer), the [BSMG wiki](https://bsmg.wiki) and the mappers whose public maps informed the statistics.

## License

[MIT](LICENSE), except `scripts/validators/beatsaver/`, which is written against BeatSaver's own code and is [GPL-3.0](scripts/validators/beatsaver/LICENSE). The license covers the code and the documents, not any song or map you make with them.
