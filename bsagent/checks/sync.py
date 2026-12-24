"""End-to-end sync: decode the FINAL song.egg, detect attacks, compare with every note."""
from ..project import read
import subprocess, numpy as np
from scipy.signal import find_peaks, stft

def report(song, where=None):
    d = where or song.map_dir; info = read(d + '/Info.dat'); per = 60 / info['_beatsPerMinute']; sr = 44100
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', d + '/' + info['_songFilename'], '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32); dur = len(y) / sr; hop = 128
    f, t, Z = stft(y, sr, nperseg=1024, noverlap=1024 - hop, boundary='zeros'); M = np.log1p(200 * np.abs(Z)); D = np.maximum(0, M[:, 3:] - M[:, :-3]).mean(0); t = t[3:] - 1.5 * hop / sr
    k = int(.4 * sr / hop); loc = np.convolve(D, np.ones(k) / k, 'same'); pk, _ = find_peaks(D, height=1.35 * loc + 0.004, distance=int(.05 * sr / hop)); on = t[pk]
    print(f"{info['_songName']}: audio {dur:.1f}s peak {np.abs(y).max():.2f} attacks {len(on)}")
    off = []
    for m in info['_difficultyBeatmapSets'][0]['_difficultyBeatmaps']:
        N = read(d + '/' + m['_beatmapFilename']); T = np.unique([n['b'] for n in N['colorNotes']]) * per
        j = np.clip(np.searchsorted(on, T), 1, len(on) - 1); e = np.where(abs(on[j] - T) < abs(on[j - 1] - T), on[j] - T, on[j - 1] - T); w = np.abs(e) < .06
        lb = max([o['b'] for o in N['colorNotes']] + [o['b'] + o['d'] for o in N['obstacles']]) * per
        third = [np.median(1000 * e[w & (T >= a) & (T < b)]) for a, b in zip((0, dur / 3, 2 * dur / 3), (dur / 3, 2 * dur / 3, dur))]
        off += [m['_difficulty']] if w.mean() < 0.6 else []
        print(f"  {m['_difficulty']:10s} n={len(T):4d} on an attack(<60ms) {w.mean():.0%}  <25ms {np.mean(abs(e) < .025):.0%} median {1000 * np.median(e[w]):+.1f}ms drift {['%+.1f' % x for x in third]} first {T[0]:.2f}s tail {dur - lb:.2f}s NJS {m['_noteJumpMovementSpeed']} off {m['_noteJumpStartBeatOffset']}")
    if off: print('WARNING most notes fall on nothing audible (' + ', '.join(off) + '): is source.* another edit of the song than the one that was mapped?')
