"""analyze <slug>: decode -> stems -> beat grid -> per-slot table, plus a loudness report that exposes hidden passages."""
from ..project import read, dump
import os, subprocess
from ..project import ProjectError
STEPS = ('decode', 'separate', 'beats', 'table')

def loudness(song):
    import numpy as np, soundfile as sf
    x, sr = sf.read(song.mix, dtype='float32', always_2d=True); v, _ = sf.read(f'{song.stems}/vocals.wav', dtype='float32', always_2d=True); w = 2 * sr
    db = lambda y, i: 20 * np.log10(np.sqrt((y[i:i + w] ** 2).mean()) + 1e-6); L = [(i / sr, db(x, i), db(v, i)) for i in range(0, len(x) - sr // 2, w)]; ref = float(np.percentile([q[1] for q in L], 80))
    print(f'length {len(x) / sr:.2f}s, peak {abs(x).max():.2f}. dB per 2 s, mix/voice:', ' '.join(f'{t:.0f}:{a:.0f}/{b:.0f}' for t, a, b in L))
    quiet = [q for q in L if q[1] < ref - 18 and q[2] > -62 and q[2] > q[1] - 8]
    if quiet: print('NOTE someone sings in passages far below the song level (do not mistake them for silence; map them or ask before cutting):', ', '.join(f'{t:.0f}s' for t, _, _ in quiet))

def loud(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr; v = float(r.rsplit('I:', 1)[-1].split('LUFS')[0])
    print(f'loudness {v:.1f} LUFS; suggested gain={(lambda g: g + 1 if g > 2 else g)(max(-4.0, min(6.0, round((-9.0 - v) * 2) / 2))):+.1f} in song.py (package prints the result)')

def form(song):
    """which earlier bar does each bar repeat? sung melody and attacks, so returning choruses and odd phrase lengths show up"""
    import numpy as np
    t = read(song.analysis)['table']; i0 = t['slot'][0]; n = (t['slot'][-1] + 1) // 16; V = []
    for b in range(n):
        i = b * 16 - i0; p = np.array([np.nan if x is None else x for x in t['vocal_midi'][i:i + 16]], float); f = np.concatenate([np.minimum(1, t[k][i:i + 16]) * w for k, w in (('vocal', 1.0), ('kick', .4), ('snare', .4), ('other', .3))])
        c = np.zeros((8, 12))
        for s in range(16):
            if p[s] == p[s]: c[s // 2, int(round(p[s])) % 12] += 0.7
        V.append(np.concatenate([f, c.ravel()]) if not np.isnan(p).all() or f.any() else None)
    sim = lambda a, b: 0 if V[a] is None or V[b] is None else float(V[a] @ V[b] / (np.linalg.norm(V[a]) * np.linalg.norm(V[b]) + 1e-9)); lag = {k: np.mean([sim(b, b + k) for b in range(n - k)]) for k in range(1, min(49, n))}
    top = sorted(lag, key=lambda k: -lag[k])[:6]; print('bars after which the music repeats best:', ', '.join(f'{k} ({lag[k]:.2f})' for k in top)); out = []
    for b in range(n):
        m = max(((np.mean([sim(a + j, b + j) for j in range(2) if b + j < n]), a) for a in range(b - 1)), default=(0, 0)); out.append(f'{b}={m[1]}' if m[0] > 0.62 else f'{b}')
    print('bar = earlier bar it resembles (no = when new):', ' '.join(out))

def analyze(song, step=None, threads=None):
    todo = [step] if step else [s for s in STEPS if not (s == 'decode' and os.path.exists(song.mix) or s == 'separate' and os.path.exists(f'{song.stems}/vocals.wav') or s == 'beats' and os.path.exists(f'{song.work}/grid.json'))]
    threads = threads or max(1, (os.cpu_count() or 4) // 2)
    if 'decode' in todo: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', song.audio, '-map', '0:a', '-ar', '44100', '-ac', '2', '-c:a', 'pcm_f32le', song.mix], check=True); print('decoded', flush=True)
    if 'separate' in todo:
        print(f'separating stems: several minutes, much longer on a busy machine; done when work/{song.slug}/stems/vocals.wav appears', flush=True)
        from .separate import separate; separate(song.mix, song.stems, threads)
    if 'beats' in todo:
        from . import beats; b, d = beats.track(song.mix, threads); g = beats.fit(b, d); dump(f'{song.work}/grid.json', dict(g, beats=b.tolist(), downbeats=d.tolist())); beats.report(g)
    if 'table' in todo:
        p = song.plan
        if p.get('bpm') is None:
            if not os.path.exists(f'{song.work}/grid.json'): raise ProjectError('no beat grid yet')
            g = read(f'{song.work}/grid.json'); bpm, beat0 = g['bpm'], g['beat0']; print(f'using the proposed grid: write bpm={bpm}, beat0={beat0} in songs/{song.slug}/song.py once confirmed')
        else: bpm, beat0 = p['bpm'], p['beat0']
        from .analyze import analyze as table; table(song.stems, song.mix, bpm, beat0, song.analysis); loudness(song); loud(song.mix); form(song); print(f'songs/{song.slug}/analysis.json written. Read it with: python -m bsagent show {song.slug}')
