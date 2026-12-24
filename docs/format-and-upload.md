# Beat Saber map format, tooling and BeatSaver upload (checked 2026-12-23)

Evidence tags used below:

- **[src]** read in source code. BeatSaver backend = `beatmaps-io/beatsaver-main` @ `23ed790` (2026-11-25) and `beatmaps-io/beatsaver-common-mp` @ `6f975c5` (2026-11-05).
- **[run]** executed locally today. The local BeatSaver validator is the real backend code; for 4 published maps it reproduced the exact BeatSaver hash, so its accept/reject answers are trustworthy for that code version.
- **[doc]** read in documentation. **[measured]** computed from real maps.
- **[unverified]** not confirmed; do not rely on it.

No Beat Saber game was available, so nothing here was tested in-game.

## 0. Decisions

| Topic | Use |
|---|---|
| Format | `Info.dat` **2.0.0** + difficulty files **3.2.0**, every field written explicitly |
| Lighting | v2-style "basic" events in a pre-Weave environment |
| Environment | `PanicEnvironment`, `DragonsEnvironment`, `TimbalandEnvironment`, `LinkinParkEnvironment`, `BigMirrorEnvironment` (section 5) |
| Audio | Ogg **Vorbis** (not Opus), stereo, 44.1 kHz, `-q:a 6`, named `song.egg` or `song.ogg` |
| Offset | `_songTimeOffset` must be exactly `0`. Fix timing by padding/trimming the audio |
| Cover | square JPG/PNG, at least 256x256 (512x512 is comfortable) |
| Zip | flat zip, under 15 MiB, only the files referenced by `Info.dat` |
| Upload form | choose **"BeatSage or another AI mapping tool was used to create this map"** (section 2.4) |
| Gate before upload | `bash scripts/check-map.sh map.zip` (section 4) |

## 1. File formats

### 1.1 Versions and when the game got them [doc]

Source: https://bsmg.wiki/mapping/map-format.html and its `info`, `beatmap`, `lightshow`, `audio` subpages.

| File | Version | Game version | Adds |
|---|---|---|---|
| Info | 2.0.0 | 1.0.0 | base |
| Info | 2.1.0 | 1.31.0 | `_environmentNames`, `_colorSchemes`, per-difficulty indexes |
| Info | 4.0.0 / 4.0.1 | 1.34.5 / 1.40.0 | flat `difficultyBeatmaps`, AudioData file, separate lightshow / separate note and light color override |
| Difficulty | 2.6.0 | 1.20.0 | arcs in v2 (no chains, no angle offset) |
| Difficulty | 3.0.0 / 3.2.0 / 3.3.0 | 1.20.0 / 1.26.0 / 1.34.0 | arcs, chains, angle offset / light translation / FX groups, strobe fields |
| Difficulty | 4.0.0 / 4.1.0 | 1.34.5 / 1.40.0 | indexed metadata / NJS events, no spawn rotations |

### 1.2 Recommendation: Info 2.0.0 + difficulty 3.2.0

Why:

1. Both versions predate 1.29.1, so every client from 1.26 up has native support by documentation. Difficulty 3.3.0 on 1.29.1 is probably fine but **[unverified]**.
2. Info 2.1.0 is a 1.31 feature. On 1.29.1 it needs the SongCoreLegacy backport, whose release notes list "Loading of v2.1.0 BeatMaps" as new (https://github.com/ModdingPink/SongCoreLegacy/releases).
3. v4 needs 1.34.5+ (4.1.0 needs 1.40+). The wiki still warns that mod and tool support may be unstable.
4. Nothing we need is lost: 3.2.0 has arcs, chains, bombs, walls, boost colors, BPM events. Only FX groups, strobe extras and NJS events are missing.
5. Under 3.3 the BeatSaver validator requires every object field to be present, so it catches omitted defaults. Omitted defaults also load wrongly on Quest with CustomJSONData, and BeatLeader tags such maps (map-format page).
6. **[run]** A curated 3.3.0 map converted to 2.0.0 + 3.2.0 was accepted by BeatSaver's validator, had no MapCheck schema issue, and got identical BeatLeader analyzer ratings.

What others ship [measured]: of 17 recently curated pop/rock maps, 10 use Info 4.0.1 + 4.1.0 and 7 use Info 2.1.0 + 3.3.0. So 2.1.0 + 3.3.0 is an equally safe choice if 1.29.1 does not matter. In the wider local corpus, 10 of 77 maps use Info 2.0.0 with v3 difficulties.

Moddable game versions today: PC SongCore 3.17.0 supports 1.46.0/1.47.0; the current PC ScoreSaber and BeatLeader mods list 1.40.x (BeatMods API). Quest core mods are published up to 1.45.3 (https://raw.githubusercontent.com/QuestPackageManager/bs-coremods/main/core_mods.json).

### 1.3 Info.dat 2.0.0: complete valid example [run: ACCEPT]

`_difficultyBeatmaps` must be in ascending order. Shown with two of five entries; the others follow the same shape.

```json
{
  "_version": "2.0.0",
  "_songName": "Song Title",
  "_songSubName": "",
  "_songAuthorName": "Artist",
  "_levelAuthorName": "MAPPER NAME",
  "_beatsPerMinute": 120,
  "_songTimeOffset": 0,
  "_shuffle": 0,
  "_shufflePeriod": 0.5,
  "_previewStartTime": 45.0,
  "_previewDuration": 15.0,
  "_songFilename": "song.egg",
  "_coverImageFilename": "cover.jpg",
  "_environmentName": "PanicEnvironment",
  "_allDirectionsEnvironmentName": "GlassDesertEnvironment",
  "_customData": { "_editors": { "_lastEditedBy": "MyEngine", "MyEngine": { "version": "1.0.0" } } },
  "_difficultyBeatmapSets": [
    {
      "_beatmapCharacteristicName": "Standard",
      "_difficultyBeatmaps": [
        {
          "_difficulty": "Easy", "_difficultyRank": 1,
          "_beatmapFilename": "EasyStandard.dat",
          "_noteJumpMovementSpeed": 10, "_noteJumpStartBeatOffset": 0,
          "_customData": {
            "_difficultyLabel": "Easy",
            "_colorLeft":  { "r": 0.90, "g": 0.20, "b": 0.30 },
            "_colorRight": { "r": 0.10, "g": 0.60, "b": 0.90 },
            "_envColorLeft":  { "r": 0.90, "g": 0.20, "b": 0.30 },
            "_envColorRight": { "r": 0.10, "g": 0.60, "b": 0.90 },
            "_envColorLeftBoost":  { "r": 1.0, "g": 0.6, "b": 0.1 },
            "_envColorRightBoost": { "r": 0.6, "g": 0.2, "b": 1.0 },
            "_obstacleColor": { "r": 1.0, "g": 0.2, "b": 0.2 }
          }
        },
        {
          "_difficulty": "ExpertPlus", "_difficultyRank": 9,
          "_beatmapFilename": "ExpertPlusStandard.dat",
          "_noteJumpMovementSpeed": 17, "_noteJumpStartBeatOffset": 0,
          "_customData": { "_difficultyLabel": "Expert+" }
        }
      ]
    }
  ]
}
```

The color keys are SongCore's documented schema (README). BeatSaver rejects them only if they sit outside the difficulty's `_customData`.

Field notes:

- Ranks: Easy 1, Normal 3, Hard 5, Expert 7, ExpertPlus 9. The names are fixed; the user-facing names go in `_difficultyLabel`.
- `_shuffle`, `_shufflePeriod`, `_songTimeOffset` are deprecated and unstable, but BeatSaver requires them to exist.
- Colors come from SongCore (PC and Quest). Of 7 recent curated maps with Info 2.1.0, 6 still used these keys and all left `_colorSchemes` empty. Range 0-1.
- Info 2.1.0 adds, at root, `_environmentNames: [..]` and `_colorSchemes: [{useOverride, colorScheme:{colorSchemeId, saberAColor, saberBColor, environmentColor0, environmentColor1, obstaclesColor, environmentColor0Boost, environmentColor1Boost}}]` (each color `{r,g,b,a}`), and per difficulty `_beatmapColorSchemeIdx`, `_environmentNameIdx`. **BeatSaver rejects these four fields if `_version` is below 2.1.0** [run].
- Optional `_customData._contributors: [{_role,_name,_iconPath}]`; the icon file must be in the zip.
- `_requirements` / `_suggestions`: leave out. A requirement the player lacks blocks the map.

### 1.4 Difficulty 3.2.0: complete valid example [run: ACCEPT]

```json
{
  "version": "3.2.0",
  "bpmEvents": [{ "b": 0.0, "m": 120.0 }],
  "rotationEvents": [],
  "colorNotes": [
    { "b": 4.0, "x": 1, "y": 0, "a": 0, "c": 0, "d": 1 },
    { "b": 4.0, "x": 2, "y": 0, "a": 0, "c": 1, "d": 1 },
    { "b": 8.0, "x": 1, "y": 2, "a": 0, "c": 0, "d": 0 },
    { "b": 9.0, "x": 2, "y": 2, "a": 0, "c": 1, "d": 0 },
    { "b": 10.0, "x": 1, "y": 0, "a": 0, "c": 0, "d": 1 }
  ],
  "bombNotes": [{ "b": 12.0, "x": 0, "y": 0 }],
  "obstacles": [{ "b": 14.0, "x": 0, "y": 0, "d": 2.0, "w": 1, "h": 5 }],
  "sliders": [{ "b": 8.0, "c": 0, "x": 1, "y": 2, "d": 0, "mu": 1.0, "tb": 10.0, "tx": 1, "ty": 0, "tc": 1, "tmu": 1.0, "m": 0 }],
  "burstSliders": [{ "b": 9.0, "c": 1, "x": 2, "y": 2, "d": 0, "tb": 9.25, "tx": 3, "ty": 2, "sc": 4, "s": 1.0 }],
  "waypoints": [],
  "basicBeatmapEvents": [{ "b": 0.0, "et": 1, "i": 1, "f": 1.0 }, { "b": 8.0, "et": 8, "i": 0, "f": 1.0 }],
  "colorBoostBeatmapEvents": [{ "b": 8.0, "o": true }],
  "lightColorEventBoxGroups": [],
  "lightRotationEventBoxGroups": [],
  "lightTranslationEventBoxGroups": [],
  "basicEventTypesWithKeywords": { "d": [] },
  "useNormalEventsAsCompatibleEvents": true
}
```

For **3.3.0** the only change needed is `"version": "3.3.0"` plus both of these. BeatSaver requires them in 3.3.0 and rejects them in 3.2.0 [src, run]:

```json
"vfxEventBoxGroups": [],
"_fxEventsCollection": { "_fl": [], "_il": [] }
```

(The wiki sample spells it `_fxEventsCollections`; the backend and game use the singular.)

Key reference:

| Collection | Keys |
|---|---|
| `colorNotes` | b beat, x column 0-3, y row 0-2, c 0 left/red 1 right/blue, d direction, a angle offset in degrees counter-clockwise |
| direction d | 0 up, 1 down, 2 left, 3 right, 4 up-left, 5 up-right, 6 down-left, 7 down-right, 8 dot |
| `obstacles` | d duration in beats, w width, h height. Full wall `y=0,h=5`; crouch wall `y=2,h=3` |
| `sliders` (arcs) | head b,x,y,d,mu; tail tb,tx,ty,tc,tmu; m mid-anchor 0-2. Head and tail should coincide with real notes |
| `burstSliders` (chains) | head b,x,y,d; tail tb,tx,ty; sc segments including head; s squish. **s = 0 crashes the game**. A matching `colorNotes` head note is needed |
| `bpmEvents` | b beat, m BPM |
| `basicBeatmapEvents` | et type, i value, f brightness (1.0 = 100%) |
| `colorBoostBeatmapEvents` | o true = boost colors |

Sort every array by beat.

### 1.5 Basic light events [doc]

| Type | Meaning (pre-Weave environments) |
|---|---|
| 0 / 1 / 2 / 3 / 4 | back lasers / ring lights / left lasers / right lasers / center lights |
| 8 / 9 | ring spin / ring zoom (triggers, value ignored) |
| 12 / 13 | left / right laser speed |
| 5 | boost, v2 only. In v3 use `colorBoostBeatmapEvents` |
| 100 | official BPM change, v2 only |

Light values: 0 off; right/secondary color 1 on, 2 flash, 3 fade, 4 transition; left/primary color 5 on, 6 flash, 7 fade, 8 transition; white 9-12. Brightness is `f`.

### 1.6 Difficulty 2.6.0: minimal valid [run: ACCEPT]

```json
{
  "_version": "2.6.0",
  "_notes": [
    { "_time": 4.0, "_lineIndex": 1, "_lineLayer": 0, "_type": 0, "_cutDirection": 1 },
    { "_time": 12.0, "_lineIndex": 0, "_lineLayer": 0, "_type": 3, "_cutDirection": 0 }
  ],
  "_sliders": [],
  "_obstacles": [{ "_time": 14.0, "_lineIndex": 0, "_type": 0, "_duration": 2.0, "_width": 1 }],
  "_events": [{ "_time": 0.0, "_type": 1, "_value": 1, "_floatValue": 1.0 }],
  "_waypoints": [],
  "_specialEventsKeywordFilters": { "_keywords": [] }
}
```

`_type` 3 is a bomb. Not recommended: no chains, no angle offset, arcs only semi-supported. BeatSaver also checks v2 note times without applying BPM events [src], so a v2 song that speeds up could have its last notes rejected.

### 1.7 v4: minimal valid [run: ACCEPT with Info 4.0.0, difficulty 4.1.0, AudioData 4.0.0, lightshow 4.0.0]

```json
// Info.dat (one difficulty shown)
{"version":"4.0.0","song":{"title":"T","subTitle":"","author":"A"},
 "audio":{"songFilename":"song.egg","songDuration":60.0,"audioDataFilename":"AudioData.dat","bpm":120.0,"lufs":0.0,"previewStartTime":10.0,"previewDuration":12.0},
 "songPreviewFilename":"song.egg","coverImageFilename":"cover.jpg","environmentNames":["PanicEnvironment"],"colorSchemes":[],
 "difficultyBeatmaps":[{"characteristic":"Standard","difficulty":"Easy","beatmapAuthors":{"mappers":["M"],"lighters":["M"]},"environmentNameIdx":0,"beatmapColorSchemeIdx":-1,"noteJumpMovementSpeed":10,"noteJumpStartBeatOffset":0.0,"beatmapDataFilename":"EasyStandard.dat","lightshowDataFilename":"Lightshow.dat"}]}
// EasyStandard.dat
{"version":"4.1.0","colorNotes":[{"b":4.0,"r":0,"i":0}],"colorNotesData":[{"x":1,"y":0,"a":0,"c":0,"d":1}],
 "bombNotes":[],"bombNotesData":[],"obstacles":[],"obstaclesData":[],"arcs":[],"arcsData":[],"chains":[],"chainsData":[],"njsEvents":[],"njsEventData":[]}
// AudioData.dat (60 s at 44100 Hz, 120 BPM)
{"version":"4.0.0","songChecksum":"","songSampleCount":2646000,"songFrequency":44100,"bpmData":[{"si":0,"ei":2646000,"sb":0.0,"eb":120.0}],"lufsData":[]}
// Lightshow.dat
{"version":"4.0.0","basicEvents":[{"b":0.0,"i":0}],"basicEventsData":[{"t":1,"i":1,"f":1.0}],"colorBoostEvents":[],"colorBoostEventsData":[],"waypoints":[],"waypointsData":[],"basicEventTypesWithKeywords":{"d":[]},"eventBoxGroups":[],"indexFilters":[],"lightColorEventBoxes":[],"lightColorEvents":[],"lightRotationEventBoxes":[],"lightRotationEvents":[],"lightTranslationEventBoxes":[],"lightTranslationEvents":[],"fxEventBoxes":[],"floatFxEvents":[],"useNormalEventsAsCompatibleEvents":true}
```

The JSON blocks in this section were extracted from this document and re-validated: BeatSaver validator ACCEPT, no MapCheck schema issue (the `//` separators are not legal JSON). In v4, BPM changes come only from AudioData. Info 4.0.1 replaces `useOverride` with `overrideNotes` / `overrideLights` in color schemes.

Working example: run `python -m bsagent demo`, then `build demo`, `cover demo` and `package demo`, and open the folder in `maps/`.

## 2. BeatSaver

### 2.1 What the server checks [src; items marked R confirmed by run]

Main files: `beatsaver-main/src/jvmMain/kotlin/io/beatmaps/controllers/upload.kt`, `.../upload/zip.kt`, `.../upload/Upload.kt`; `beatsaver-common-mp/src/jvmMain/kotlin/io/beatmaps/common/beatsaber/info/infoSchema2.kt`, `.../map/mapValidation3.kt`.

| Check | Rule |
|---|---|
| Zip size | account limit, default **15 MiB**. Unzipped files max 50 MiB each. RAR is rejected |
| Layout | the shortest path ending in `Info.dat` is used. A subfolder is accepted and flattened (R), but zip flat for other tools |
| Extra files | anything not referenced is silently deleted, including `BPMInfo.dat` with v2 Info (R) |
| `.ogg` audio | renamed to `.egg` |
| Audio (R) | must be a readable Ogg Vorbis with length > 0. **Opus in .ogg and renamed MP3 are rejected** |
| Cover (R) | jpg/jpeg/png by content, square, at least 256x256 |
| Name length (R) | `_songName` + `_levelAuthorName` together at most **100** characters; song name not blank |
| BPM | 10 to 1000 |
| `_songTimeOffset` (R) | must be 0 |
| `_previewStartTime`, `_previewDuration` | present, >= 0 |
| `_environmentName` (R) | must be in the list in section 5. `PrismEnvironment`, `RockMixtape2Environment` are not accepted yet |
| Difficulty entries (R) | file exists; names and ranks valid and unique per characteristic |
| Characteristics | Standard, OneSaber, NoArrows, 90Degree, 360Degree, Lightshow, Lawless (Legacy from 2.1.0) |
| Collections (R) | every top-level collection present, including `basicEventTypesWithKeywords` and `useNormalEventsAsCompatibleEvents` (the latter only below 3.3) |
| Object fields (R) | below 3.3 every field must be present; from 3.3 omitted fields are allowed |
| Notes, chain heads and tails (R) | beat between 0 and song end, BPM events included. Bombs, walls and arcs are not range-checked in v3 |
| Color / direction | c in {0,1}; d in 0-8 or 1000-1360 |
| Duplicate | same hash as an existing upload: "Map already uploaded" |
| Rate | the 3rd upload of a map must wait until 12 h after the upload before last. Max 10 unpublished maps on a free account |

Not checked: difficulty label length (stored cut at 255), loudness, sample rate, NJS values, column/row range, playability. ScoreSaber's limit for labels is 30 characters (https://wiki.scoresaber.com/ranking/criteria/mapping-criteria.html); keep them short so they fit the UI.

Warnings: the map page shows a red alert if parity errors exceed 10% of notes, computed by a port of GalaxyMaster's checker **for v2 difficulties only**; v3/v4 always show 0.

Accents: the wiki says characters such as `é` may cause "Internal Server Error". The current code decodes UTF-8 and accepted `é`, `Ñ`, `á` (R), and published maps have accents. Write UTF-8 without BOM and keep **file names** ASCII.

### 2.2 Page metadata

- Page title up to 1000 characters, description up to 10000 (both truncated). Convention: `Artist - Song`.
- Tags: at most 2 Style + 2 Genre; if exceeded, all tags are dropped. Useful here: style `Dance`, `Balanced`; genre `Pop`, `Rock`, `Indie`, `Alternative`.
- Do not mention donations or commissions (terms).

### 2.3 Manual upload steps

Texts read from the source and confirmed in the live site's JavaScript. I did not log in or upload.

1. Create an account / log in at https://beatsaver.com. A username must be set.
2. Click **+** (top right), then **Upload Map** (https://beatsaver.com/upload).
3. Fill **Title**, **Description**, **Tags**.
4. Choose the AI declaration button (2.4). The drop area appears only after a title and this choice.
5. Drop the zip. The upload starts at once, with a captcha. Errors are listed with the JSON path of the bad field.
6. You land on the map page as **unpublished**. Review the per-difficulty stats.
7. Press **Publish** and confirm. The dialog can also schedule the release.

To update a published map, unpublish it first: the upload box is hidden while a version is published (steps in the skill `publish-to-beatsaver`). Leaderboards reset. BeatSaver is for finished maps: its terms say not to use it for test plays, and "WIP maps will be removed".

### 2.4 AI / auto-generated maps: must be declared

Live terms, https://beatsaver.com/policy/tos (dated January 6, 2025, read today):

> You must declare truthfully whether automated note generation tools were used in the creation of the uploaded content. Misrepresenting your upload by declaring it as human-made when an external auto-generation tool such as BeatSage was used in all or part of the mapping process will result in the removal of the upload and a warning issued. Repeat infractions may lead to account restrictions and/or termination.

> Maps that contain AI or Auto-Generated Content may be subject to, at BeatSaver's discretion, a 90-day retention period after which the content is removed.

Only automated **lighting** made from human-placed notes is exempt.

**These maps are generated by a program, so the honest and required choice is "BeatSage or another AI mapping tool was used to create this map".** Upload page rules: "Identify the map as auto-generated on upload" and "Set the correct level author in your zip file".

Effects of declaring [src]:

- "Bot" badge; hidden from default search and latest lists (users must enable AI maps). Direct link and key still work.
- Not synced to BeastSaber. Its curation page excludes maps first auto-generated and then edited by hand (https://bsaber.com/curation).
- The owner cannot switch the flag back; only an admin can.
- Deletion job in the source: removes AI-flagged maps not updated for 90 days **whose BeatSage-likeness score is below -10**. Whether it is enabled in production, and what score our maps will get, is unknown. Assume the map may be removed after 90 days and keep the zip.
- An undeclared map with a negative score is flagged automatically.

Declared AI maps were being published today (for example `56a06`, `56a05`).

### 2.5 Copyright

By uploading, the user confirms having all rights, "including but not limited to: Music distribution rights", and permission for BeatSaver to distribute every file. Most songs are commercial recordings, so whoever publishes should know this first. DMCA notices can lead to removal, and repeat infringers can lose the account (https://beatsaver.com/policy/dmca).

**Playing the maps does not require uploading them**, which avoids both the AI and the copyright issue:

### 2.6 Playing or testing locally

| Platform | How |
|---|---|
| PC, normal play | unzip to `Beat Saber/Beat Saber_Data/CustomLevels/<song folder>/` |
| PC, WIP | `Beat Saber_Data/CustomWIPLevels/<song folder>/`. Practice mode only, needs SongCore. Zips also work there. Ctrl+R in the menu reloads |
| Quest (modded) | copy the unzipped folder to `/sdcard/ModData/com.beatgames.beatsaber/Mods/SongCore/CustomLevels/` (normal) or `CustomWIPLevels/` (practice), via SideQuest or adb |

Files must be directly inside the song folder. Do not keep the same map in both folders. Quest paths confirmed in Quest-SongCore source. The wiki's BMBF advice is obsolete; it now recommends ModsBeforeFriday.

## 3. Audio

### 3.1 Rules

- Ogg Vorbis. The wiki advises quality 6-9 for good sources, 3-5 for poor ones, and a file under about 14 MB. Curated sample: 44.1 kHz (11 of 17) or 48 kHz, always stereo, 160-499 kbps nominal.
- **Hot start**: wiki minimum is 2 s before the first note. MapCheck warns below 1.5 s. Curated maps: typically 1.5-2.3 s, one at 0.4 s.
- Intro: first note within about 8 s if the song allows.
- **Outro**: end the file 3-4 s after the last note (wiki). ScoreSaber requires more than 2 s and less than 15 s. The level lasts as long as the audio.
- Preview: set a chorus start and 10-20 s. MapCheck flags the 12 s / 10 s default.

### 3.2 Offset and BPM

1. Decide the padding/trim first, so that beat 0 falls at sample 0 of the final file. Leave `_songTimeOffset` at 0.
2. **Analyze the final decoded `.ogg`**, not the original MP3, so any encoder shift is included.
3. ffmpeg MP3 to Vorbis added **0 samples** of lag [run].
4. **`alimiter` without `latency=1` delays the audio by its attack time**: 219 samples, about 5 ms at attack=5 [run]. Always add `latency=1`.

### 3.3 Loudness

Wiki target is RMS between -11 and -8.5 dB. Curated sample (n=17) [measured]: integrated median **-7.6 LUFS**, 10th-90th percentile -9.5 to -6.0. BeatSaver does not check it.

| Example of a source | Integrated | True peak | Suggestion |
|---|---|---|---|
| dynamic master | -13.9 LUFS, LRA 19.8 | -0.2 dBFS | raise and limit |
| loud master | -6.7 LUFS | +2.9 dBFS | lower slightly |

Tested commands (4.5 MB and 3.8 MB output):

```sh
# quiet, dynamic song: -13.9 -> -10.3 LUFS, no timing shift
ffmpeg -i in.mp3 -map 0:a -map_metadata -1 \
  -af "volume=4.5dB,alimiter=limit=0.891:level=false:attack=5:release=60:latency=1" \
  -c:a libvorbis -q:a 6 song.ogg
# loud song: -6.7 -> -8.8 LUFS
ffmpeg -i in.mp3 -map 0:a -map_metadata -1 -af "volume=-2dB" -c:a libvorbis -q:a 6 song.ogg
```

`-map 0:a` skips any embedded artwork. To pad the start use `adelay=MS:all=1`; to trim use `atrim=start=S,asetpts=PTS-STARTPTS`.

Both sources are 192 kbps MP3, so above q6 only the size grows.

### 3.4 Variable BPM

- v3: put real tempo changes in `bpmEvents`, **identical in all five difficulties**, first one at `b: 0`. All `b` values are in beats: seconds advance by `(b2 - b1) * 60 / m1` between events. BeatSaver uses that formula [src] and accepted a two-tempo test [run]; ArcViewer and MapCheck also support them.
- `_customData._BPMChanges` only affects the editor grid, not playback.
- `BPMInfo.dat` is for the official editor. With v2 Info, BeatSaver deletes it and the game does not need it.
- If the tempo is constant, use one BPM and one event at beat 0.

## 4. Local validators

Installed by `bash scripts/setup.sh --validators` into `.toolchain/validators`. In the commands below, `V` is that folder.

```sh
bash scripts/check-map.sh map.zip                 # all three
bash scripts/check-map.sh map.zip ScoreSaber      # other MapCheck preset
```

### 4.1 BeatSaver server validator (authoritative)

```sh
.toolchain/jre/bin/java -cp "$V/beatsaver-lib/*" cli.MainKt map.zip [more.zip]
```

Real backend code in a small `main`. It works on a copy and never uploads. `ACCEPT: digest=...` is the hash BeatSaver will assign. `REJECT` lists the same messages as the site; exit code 1. Differences: an Ogg decoder was added for the preview step, and the closed-source BeatSage score is not computed.

### 4.2 MapCheck (KivalEvan, v3.0.0, commit `f515c30`)

Official use is web only: https://kivalevan.github.io/BeatSaber-MapCheck/ (local zip processed in the browser). The app's loader and all its checks were bundled into one file that needs only Node and `ffprobe`:

```sh
node $V/mapcheck-cli.mjs <zip|folder> \
  [--preset Default|Beginner|BeatLeader|ScoreSaber] [--json out.json] \
  [--fail-on error|rank|warning|never] [--max-locations N] [--no-parity]
```

Default: BeatLeader preset with the parity check switched on; exit 1 on any `ERROR` or a failed check.

| Output | Meaning |
|---|---|
| `ERROR` | must fix: stacked notes, parity break, hitbox problems, invalid object, bad schema |
| `RANK` | only blocks ranking (outro length, light density). Good to fix |
| `WARNING` | look at it; good maps have some |
| `INFO` | informational |
| header line | notes per hand, NPS, SPS (swings/s), NJS, JD, RT (reaction time), first and last object |

Locations print as `beat(seconds)`. Reference: the curated map `55694` (5 difficulties) gives 0 errors. The curated `5645e` Easy gives 113 parity errors because it uses deliberate slow resets, so an Easy with only down-swings will be flagged. Alternate directions to stay clean.

### 4.3 BeatLeader analyzer

```sh
DOTNET_ROOT=.toolchain/dotnet .toolchain/dotnet/dotnet $V/blrate/BlRate.dll <zip|folder> [--swings N]
```

`BeatLeader/beatleader-analyzer` @ `9f6e6f1` with its own ML parity model: an independent second opinion. Prints pass and tech rating, sustained EBPM, parity errors with beats. These are not final star values. Very short maps print "no rating". The exit code only signals load errors, so read the parity count.

Reference values from curated maps with a full spread:

| Map | Easy | Normal | Hard | Expert | Expert+ |
|---|---|---|---|---|---|
| `55694` Try Honesty (rock) pass/tech | 0.58/1.16 | 1.15/2.23 | 1.79/3.22 | 2.88/5.27 | 3.77/6.41 |
| `56372` Carol of the Bells pass/tech | 0.71/1.54 | 1.02/2.13 | 2.05/3.53 | 2.33/4.67 | 2.77/7.10 |
| `565f3` Love's a Gun (pop) pass/tech | 0.43/0.72 | 0.56/1.06 | 0.95/1.72 | 1.71/2.77 | 1.97/4.18 |
| `55694` NPS / NJS | 1.6 / 10 | 2.6 / 11 | 2.9 / 13 | 3.8 / 15 | 5.2 / 16 |

### 4.4 Others

- **bs-parity** (GalaxyMaster), https://galaxymaster2.github.io/bs-parity/: reads only v2 `_notes`. Not usable for v3.
- **JoshaParity**: C# library, last commit 2024-11, not built. The two parity checkers above cover it.

### 4.5 ArcViewer (visual preview)

By hand: https://allpoland.github.io/ArcViewer/ and open the zip. Automated: `python -m bsagent preview <slug> --at 38.1,72.2` renders with the local copy in `.toolchain/arcviewer`.

Environments it can draw: Default, Origins, Triangle, Nice, BigMirror, Dragons, KDA, Monstercat (also for CrabRave), Panic, Timbaland, FitBeat, LinkinPark, Kaleidoscope. Others show the default environment.

### 4.6 Rebuilding

`scripts/setup.sh --validators` builds them from pinned upstream commits plus the small files in `scripts/validators/`.

## 5. Environments

Accepted by BeatSaver today [src, run].

**Pre-Weave: basic events control everything. Use these.**
`DefaultEnvironment`, `TriangleEnvironment`, `NiceEnvironment`, `BigMirrorEnvironment`, `KDAEnvironment`, `MonstercatEnvironment`, `CrabRaveEnvironment`, `DragonsEnvironment`, `OriginsEnvironment`, `PanicEnvironment`, `RocketEnvironment`, `GreenDayEnvironment`, `GreenDayGrenadeEnvironment`, `TimbalandEnvironment`, `FitBeatEnvironment`, `LinkinParkEnvironment`, `BTSEnvironment`, `KaleidoscopeEnvironment`, `InterscopeEnvironment`, `SkrillexEnvironment`, `BillieEnvironment`, `HalloweenEnvironment`, `GagaEnvironment`, `Halloween2Environment`

**Weave and later: need group lighting; basic events move little or nothing. Avoid.**
`WeaveEnvironment`, `PyroEnvironment`, `EDMEnvironment`, `TheSecondEnvironment`, `LizzoEnvironment`, `TheWeekndEnvironment`, `RockMixtapeEnvironment`, `Dragons2Environment`, `Panic2Environment`, `QueenEnvironment`, `LinkinPark2Environment`, `TheRollingStonesEnvironment`, `LatticeEnvironment`, `DaftPunkEnvironment`, `HipHopEnvironment`, `ColliderEnvironment`, `BritneyEnvironment`, `Monstercat2Environment`, `MetallicaEnvironment`, `GridEnvironment`, `ColdplayEnvironment`, `ProdigyEnvironment`, `HipHopMixtape2Environment`, `Halloween2026Environment`

**Special:** `GlassDesertEnvironment` (360/90 only), `MultiplayerEnvironment` (do not use). In the game but not accepted by BeatSaver yet: `PrismEnvironment`, `RockMixtape2Environment`.

Unknown names fall back to Default in the game.

### Good options for pop and rock

The "fit" column is my judgement; the rest is from https://bsmg.wiki/mapping/basic-lighting.html. All have the five light lanes; all except Kaleidoscope have laser speed.

| Environment | Default colors | Movement | Fit |
|---|---|---|---|
| `PanicEnvironment` | red / blue | ring spin + zoom, very bright rings | pop-rock with a big chorus; common in curated maps |
| `DragonsEnvironment` | red / blue | ring spin + zoom | arena rock. Side lights show the **opposite** color |
| `TimbalandEnvironment` | blue lights | ring spin + zoom | clean modern pop. Side text always visible |
| `LinkinParkEnvironment` | beige / white, orange / blue boost | laser mode on type 8, no zoom | darker rock; strong boost contrast |
| `BigMirrorEnvironment` | red / blue | ring spin | simple and safe |
| `KaleidoscopeEnvironment` | red / white, magenta boost | types 8 and 9 (spin, zoom), no laser speed | dance pop |
| `BTSEnvironment`, `BillieEnvironment` | pink-purple / orange-cream | extra lanes | nice in game, but ArcViewer cannot preview them |

Good first choices: `PanicEnvironment`, `TimbalandEnvironment` or `DragonsEnvironment`, with custom colors per song. Seen in the local corpus of 77 maps: Default 13, FitBeat 8, BigMirror 7, Panic 7, Dragons 6, Billie 5.

## 6. Not verified

- Behavior in the real game on any version, including 3.3.0 on 1.29.1.
- The logged-in upload and publish screens (read from code only).
- The BeatSage-likeness score our maps will get, and whether automatic deletion is enabled.
- Rules of ScoreSaber or BeatLeader specific to AI-generated **maps**: none found. BeatLeader's criteria bar AI-generated **songs** and require following the host site's terms (https://beatleader.wiki/en/ranking/rules/criteria).
