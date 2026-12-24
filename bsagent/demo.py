"""An example song without anybody's music: a score of 25 bars, played by a tiny synthesizer. Audio and analysis come from the same
score, so the whole path (build, package, check) can be tried without stems, transcription or a key."""
import os, shutil, wave
import numpy as np
from .project import DATA, ROOT, ProjectError, dump
BPM, BARS, SR = 125.0, 25, 44100
CHORDS = [(45, 57, 60, 64), (41, 57, 60, 65), (48, 55, 60, 64), (43, 55, 59, 62)]                      # Am F C G, one per bar: bass note, then the chord
WORDS = {0: (69, 1.0), 1: (69, .5), 1.5: (71, .5), 2: (72, 1.5), 4: (76, 1.0), 5: (76, .5), 5.5: (77, .5), 6: (79, 1.5), 8: (76, 3.0), 12: (72, 1.0), 13: (71, .5), 13.5: (69, .5), 14: (67, .75), 15: (69, .75)}
STRONG = (0, 4, 8, 12)                                                                                 # open, fly, hold on, together

def score():
    """(instrument, beat, length in beats, midi note, strength)"""
    q = []
    for bar in range(BARS):
        b = bar * 4; loud = 4 <= bar < 12 or 16 <= bar < 24; root, *chord = CHORDS[bar % 4]
        if bar == 24: q += [('kick', b, 1, 0, 1.0), ('snare', b, 1, 0, 1.0), ('bass', b, 3, 33, .9)] + [('other', b, 3, n, .9) for n in (57, 60, 64)]; break
        if loud or bar < 4: q += [('kick', b + i, 1, 0, 1.0) for i in ((0, 2, 2.5) if bar % 2 else (0, 2))] + [('hat', b + i / 2, .5, 0, .5) for i in range(8)]
        if loud or bar in (2, 3): q += [('snare', b + i, 1, 0, 1.0) for i in (1, 3)]
        if bar == 15: q += [('snare', b + 2 + i / 4, .25, 0, .4 + .07 * i) for i in range(4)]
        q += [('bass', b + i, .5, root, .7) for i in ((0, 1.5, 2, 3.5) if loud else (0,))] + [('other', b + i, 1.0 if loud else 2.0, n, .8 if n == chord[0] else 0) for i in ((0, 1.5, 3) if loud else (0, 2)) for n in chord]
    for b in (16, 32, 64, 80): q += [('vocal', b + at, n[1], n[0], 1.0 if at in STRONG else .7) for at, n in WORDS.items()]
    return q + [('vocal', b, 3, n, .9) for b, n in ((48, 69), (56, 67))] + [('vocal', b, 1, n, .7) for b, n in ((52, 72), (53, 71), (54, 69), (60, 71), (61, 72))]

def sound(kind, seconds, midi, rng):
    t = np.arange(int(SR * (seconds + .12))) / SR; f = 440 * 2 ** ((midi - 69) / 12); env = np.minimum(1, t / .004) * np.clip((seconds + .1 - t) / .1, 0, 1)
    if kind == 'kick': return .95 * np.sin(2 * np.pi * (48 * t + 5.5 * (1 - np.exp(-t * 32)))) * np.exp(-t * 9)
    if kind == 'snare': return (.34 * rng.standard_normal(len(t)) + .3 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 17)
    if kind == 'hat': n = rng.standard_normal(len(t)); return .11 * np.diff(n, prepend=n[0]) * np.exp(-t * 55)
    if kind == 'bass': return .30 * sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 2, 3)) * env
    if kind == 'other': return .055 * sum(np.sin(2 * np.pi * f * k * (1 + d) * t) / k for k in range(1, 7) for d in (-.0018, .0018)) * env * np.exp(-t * 1.6)
    vib = .012 * np.sin(2 * np.pi * 5.4 * t) * np.clip(t * 3 - .5, 0, 1); return .19 * sum(a * np.sin(2 * np.pi * f * k * t + k * vib * 8) for k, a in ((1, 1), (2, .55), (3, .4), (4, .12), (5, .08))) * env      # a voice without words

def demo(root=ROOT):
    d = os.path.join(root, 'songs', 'demo')
    if os.path.exists(f'{d}/song.py'): raise ProjectError('songs/demo already exists. Next: python -m bsagent build demo')
    os.makedirs(d); beat = 60 / BPM; Q = score(); n = int(SR * BARS * 4 * beat); mix = np.zeros(n + SR); rng = np.random.default_rng(1)
    for kind, b, length, midi, _ in Q: s = sound(kind, length * beat, midi, rng); i = round(b * beat * SR); s = s[:len(mix) - i]; mix[i:i + len(s)] += s
    mix = np.tanh(mix[:n] / np.abs(mix).max() * 3.2) * .84
    with wave.open(f'{d}/source.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())
    slots = BARS * 16; names = ('kick', 'snare', 'hat', 'bass', 'other', 'vocal'); T = {k: [0.0] * slots for k in names}; pitch = [None] * slots; voiced = [0.0] * slots
    for kind, b, length, midi, v in Q:
        i = round(b * 4); T[kind][i] = max(T[kind][i], v)
        if kind == 'vocal':
            for j in range(i, min(slots, i + round(length * 4))): pitch[j], voiced[j] = float(midi), 1.0
    T['mix'] = [max(T[k][i] for k in names) for i in range(slots)]; loud = [any(T['snare'][max(0, i - 8):i + 9]) for i in range(slots)]
    tab = dict(slot=list(range(slots)), time=[round(i * beat / 4, 4) for i in range(slots)], vocal_midi=pitch, vocal_voiced=voiced, **T, **{k + '_dev_ms': [0.0] * slots for k in T})
    tab.update(db_drums=[-14.0 if q else -40.0 for q in loud], db_bass=[-18.0] * slots, db_other=[-20.0] * slots, db_vocals=[-16.0 if v else -60.0 for v in voiced], db_mix=[-11.0 if q else -18.0 for q in loud])
    dump(f'{d}/analysis.json', dict(bpm=BPM, beat0=0.0, duration=round(n / SR, 3), table=tab, raw_onsets={k: [[round(i * beat / 4, 4), v] for i, v in enumerate(T[k]) if v] for k in T}))
    for f in ('song.py', 'lyrics.py', 'cover.html'): shutil.copy(os.path.join(DATA, 'demo', f), d)
    with open(f'{d}/touchups.py', 'w') as f: f.write('EDITS = {}\nARCS = {}\n')
    print('songs/demo/ created: 48 seconds, 125 BPM, four words. Next: python -m bsagent build demo, then cover, package and check')
