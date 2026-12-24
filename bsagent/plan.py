"""Vocabulary for songs/<slug>/song.py. Beats and bars are SONG time: bar 0 = first downbeat, 4/4."""
# notes per second in the calmest (density 0) and the densest (density 1) section, per difficulty
LO = dict(Easy=0.90, Normal=1.45, Hard=2.0, Expert=2.6, ExpertPlus=3.1)
HI = dict(Easy=1.65, Normal=2.95, Hard=4.1, Expert=5.7, ExpertPlus=7.6)
# what the notes follow: weight of each instrument layer
VOX = dict(vocal=1.0, other=0.35, snare=0.2)                        # singer (almost) alone
VGTR = dict(vocal=1.0, other=0.7, snare=0.2)                        # singer + strummed guitar pulse
VCLAP = dict(vocal=1.0, snare=0.65, other=0.35)                     # singer + claps
VERSE = dict(vocal=1.0, snare=0.55, kick=0.45, other=0.35, hat=0.1)
CHORUS = dict(vocal=0.85, snare=0.95, kick=0.75, other=0.35, hat=0.2)
RIFF = dict(other=0.85, snare=0.9, kick=0.8, hat=0.25, bass=0.2, vocal=0.4)
STOMP = dict(kick=1.0, snare=1.0, vocal=0.45, other=0.4)
BIG = dict(Expert=0.28, ExpertPlus=0.42)                            # double ratio of the last choruses: grow by accents, not by speed
ALL = tuple(LO)

def section(name, start_bar, end_bar, motif, energy, focus, density=None, mb=4, **k):
    """motif: sections sharing it share rhythm and patterns (use it for every return of the chorus); mb: motif length in bars;
    energy 0..1 drives lights and emphasis; density 0..1 the amount of notes (default = energy).
    Options: walls='sides', phase=<bars already gone of the motif>, grid={diff: slots}, nps={diff: x}, double_ratio={}, multi_ratio={}, boost=bool"""
    q = energy if density is None else density; nps = {d: LO[d] + (HI[d] - LO[d]) * q for d in LO}; nps.update(k.pop('nps', {}))
    return dict(name=name, start_bar=start_bar, end_bar=end_bar, motif=motif, energy=energy, focus=focus, motif_bars=mb, nps=nps, **k)

def sway(bar, n, diffs=('Hard', 'Expert', 'ExpertPlus')):
    """one lateral dodge wall per bar, half a beat after beat 3: the player dances left / right"""
    return [dict(beat=(bar + i) * 4 + 2.5, dur=0.5, side='left' if i % 2 == 0 else 'right', diffs=diffs) for i in range(n)]

def bars(*b): return [x * 4 for x in b]
