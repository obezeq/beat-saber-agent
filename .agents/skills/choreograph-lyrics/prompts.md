# Prompts for parallel choreographers

Shared start. Fill the `<...>`; the story and hook must be decided before launching anyone.

```
You are one of three choreographers making a Beat Saber map follow THE LYRICS of a song, not only its rhythm.
Song <slug>, <bpm> BPM, 4/4. STORY (decided by the lead, follow it): <3-5 sentences>. HOOK: <line> = <gesture>, identical every time.
Read .agents/skills/choreograph-lyrics/SKILL.md first. Data, read-only: work/<slug>/words.json (word, seconds, bar, beat),
`python -m bsagent show <slug> bar0 bar1`, songs/<slug>/song.py (sections, accents, dodge walls). Song beat = bar*4 + beat.
Transcribed word starts can be 50-200 ms off: take the exact beat from the voice column of `show`, on the stressed syllable.
Repeated lines get IDENTICAL cues at the same relative beats. Key words of 1-3 words only, never whole lines.
The machine is shared: light scripts only, no builds, no audio AI. Return only the JSON of your block.
```

| Agent | Add |
|---|---|
| Gestures | `YOUR BLOCK: gestures. Which words should the player DO with the body? Alternate up-type and down-type poses. Accents of the plan are two-hand hits: give them a pose that fits.` |
| Held notes | `YOUR BLOCK: holds. List every vowel really sustained for 0.45 s or more: exact start, release, melodic shape.` |
| Lights | `YOUR BLOCK: lights. Word painting on top of the rhythmic show. Give every image one kind and reuse it.` |

Merge the three answers into one file with the keys `gestures`, `holds`, `lights` and import it.
