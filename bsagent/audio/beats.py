"""Beats, downbeats and a constant-tempo grid (beat_this). A tracker may skip or double beats in quiet passages, so the tempo is NOT
fitted on beat numbers: the bpm that keeps every detected beat in phase wins."""
import numpy as np

def track(wav, threads=4):
    import torch; torch.set_num_threads(threads)
    from beat_this.inference import File2Beats
    b, d = File2Beats(checkpoint_path='final0', device='cpu', dbn=False)(wav); return np.asarray(b, float), np.asarray(d, float)

def fit(b, d):
    rough = 60 / np.median(np.diff(b)); coh = lambda bpm: abs(np.exp(2j * np.pi * b * bpm / 60).mean())
    grid = np.arange(rough * 0.96, rough * 1.04, 0.01); best = max(grid, key=coh); nice = min((round(best * k) / k for k in (1, 2, 4)), key=lambda q: (coh(q) < coh(best) - 0.02, abs(q - best) > 0.03, len(f'{q:g}')))
    bpm = float(nice if coh(nice) >= coh(best) - 0.02 else round(best, 2)); per = 60 / bpm; off = (np.angle(np.exp(2j * np.pi * b / per).mean()) / (2 * np.pi) * per) % per
    ph = np.bincount([int(round((x - off) / per)) % 4 for x in d], minlength=4); beat0 = off + int(ph.argmax()) * per
    while beat0 - 4 * per >= 0: beat0 -= 4 * per
    drift = []
    for a in range(0, int(b[-1]) + 1, 10):
        w = b[(b >= a) & (b < a + 10)]
        if len(w) >= 6: z = np.exp(2j * np.pi * (w - off) / per).mean(); drift.append((a, round(1000 * np.angle(z) / (2 * np.pi) * per, 1), round(float(abs(z)), 2)))
    return dict(bpm=bpm, beat0=round(float(beat0), 5), coherence=round(float(coh(bpm)), 3), downbeat_votes=ph.tolist(), drift_ms=drift)

def report(g):
    print(f"proposed grid: bpm={g['bpm']} beat0={g['beat0']}  (coherence {g['coherence']}, downbeat votes {g['downbeat_votes']})")
    bad = [q for q in g['drift_ms'] if abs(q[1]) > 20 and q[2] > 0.9]
    print('phase over time (s, ms, confidence):', ' '.join(f'{t}:{ms:+.0f}/{c}' for t, ms, c in g['drift_ms']))
    if bad: print('WARNING steady passages off the grid:', bad, '-> tempo is not constant or a section is shifted; see skill analyze-song-audio')
    if sorted(g['downbeat_votes'])[-1] < 0.8 * sum(g['downbeat_votes']): print('WARNING unclear downbeat: confirm bar 0 with `show` (chord changes, crash, first sung stress)')
