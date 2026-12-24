"""Stems + constant beat grid -> songs/<slug>/analysis.json. Also prints how far real attacks are from the grid:
snare `dev med` should be within +-5 ms and `iqr` under ~12 ms, otherwise bpm / beat0 are wrong."""
from ..project import dump
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_k, "1")
import multiprocessing as mp, numpy as np, librosa, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import find_peaks
SR, HOP, NFFT = 44100, 128, 1024

def flux(y, lo, hi):
    S = np.abs(librosa.stft(y, n_fft=NFFT, hop_length=HOP))
    f = librosa.fft_frequencies(sr=SR, n_fft=NFFT)
    S = np.log1p(100 * S[(f >= lo) & (f < hi)] / NFFT * 8)
    lag = 3
    d = np.maximum(0, S[:, lag:] - np.maximum.reduce([S[:, :-lag]]))
    e = np.concatenate([np.zeros(lag), d.mean(0)])
    # centre of the rise -> shift back half of the lag
    return np.concatenate([e[1:], [0]])

def peaks(env, rel=0.10, dist_ms=55):
    n = np.percentile(env, 99.5) + 1e-9
    e = env / n
    k = int(0.35 * SR / HOP)
    loc = np.convolve(e, np.ones(k) / k, 'same')
    p, _ = find_peaks(e, height=np.maximum(rel, 1.5 * loc + 0.03), distance=max(1, int(dist_ms / 1000 * SR / HOP)))
    return p * HOP / SR, np.minimum(e[p], 1.5)

def lowhits(ypath, lo, hi, trig, min_ms):
    """onsets of `trig` (broadband) kept only when the LOW band really jumps; strength = size of the jump"""
    from scipy.signal import butter, sosfiltfilt
    y, _ = sf.read(ypath, dtype='float32', always_2d=True); y = y.mean(1)
    low = sosfiltfilt(butter(4, [lo, hi], 'bandpass', fs=SR, output='sos'), y); w = int(0.035 * SR)
    c = np.concatenate([[0], np.cumsum(low.astype(np.float64) ** 2)])
    E = lambda t: np.sqrt(np.maximum(0, (c[np.clip(((t + 0.035) * SR).astype(int), 0, len(y))] - c[np.clip((t * SR).astype(int), 0, len(y))]) / w))
    t = trig; post = np.maximum(E(t), E(t + 0.02)); pre = E(t - 0.045); lev = post / (np.percentile(post, 92) + 1e-9)
    st = np.clip(lev, 0, 1.4) * np.clip((post / (pre + 1e-6) - 1.15) / 1.0, 0, 1)
    k = st > 0.18; return t[k], st[k]

def yin(z, sr=16000, W=800, hop=160, fmin=80, fmax=900, th=0.18):
    """vectorised YIN (difference function by FFT) -> f0, voiced"""
    L = sr // fmin + 2; n = max(0, (len(z) - W - L) // hop); f0 = np.zeros(n); v = np.zeros(n, bool)
    if n == 0: return f0, v
    F = 2048; cs = np.concatenate([[0], np.cumsum(z.astype(np.float64) ** 2)])
    for a in range(0, n, 512):
        st = np.arange(a, min(n, a + 512)) * hop
        X = z[st[:, None] + np.arange(W + L)]
        ac = np.fft.irfft(np.conj(np.fft.rfft(X[:, :W], F)) * np.fft.rfft(X, F), F)[:, :L]
        en = cs[st[:, None] + np.arange(L) + W] - cs[st[:, None] + np.arange(L)]
        d = np.maximum(en[:, :1] + en - 2 * ac, 0); d[:, 0] = 0
        cm = np.ones_like(d); cm[:, 1:] = d[:, 1:] * np.arange(1, L) / (np.cumsum(d[:, 1:], 1) + 1e-9)
        lo = sr // fmax; C = cm[:, lo:]
        loc = np.zeros_like(C, bool); loc[:, 1:-1] = (C[:, 1:-1] <= C[:, :-2]) & (C[:, 1:-1] < C[:, 2:]) & (C[:, 1:-1] < th)
        has = loc.any(1); t = np.where(has, loc.argmax(1), 1) + lo
        r = np.arange(len(st)); y0, y1, y2 = cm[r, t - 1], cm[r, t], cm[r, np.minimum(t + 1, L - 1)]
        sh = np.clip((y0 - y2) / (2 * (y0 - 2 * y1 + y2) + 1e-9), -1, 1)
        f0[a:a + len(st)] = sr / (t + sh); v[a:a + len(st)] = has & (en[:, 0] / W > 1e-5)
    return f0, v

def job(a):
    kind, path, lo, hi = a
    y, _ = sf.read(path, dtype='float32', always_2d=True); y = y.mean(1)
    if kind == 'flux':
        return flux(y, lo, hi)
    if kind == 'rms':
        return librosa.feature.rms(y=y, frame_length=2048, hop_length=HOP)[0]
    if kind == 'pyin':
        s, e = lo, hi
        z = librosa.resample(y[int(s * SR):int((e + 0.12) * SR)], orig_sr=SR, target_sr=16000)
        f0, v = yin(z)
        return s, np.nan_to_num(f0), v

def analyze(stems, mix, bpm, beat0, out):
    """per-slot (1/4 beat) table of kick / snare / hat / bass / other / vocal attacks, levels and sung pitch"""
    per = 60 / bpm; b0 = beat0
    dur = sf.info(mix).duration
    P = lambda n: f'{stems}/{n}.wav'
    layers = dict(kick=(P('drums'), 30, 130), snare=(P('drums'), 180, 5000), hat=(P('drums'), 7000, 16000),
                  bass=(P('bass'), 60, 1500), other=(P('other'), 150, 8000), vocal=(P('vocals'), 150, 8000), mix=(mix, 30, 16000), drumall=(P('drums'), 30, 16000))
    jobs = [('flux',) + v for v in layers.values()] + [('rms', P(n), 0, 0) for n in ('drums', 'bass', 'other', 'vocals')] + [('rms', mix, 0, 0)]
    cuts = np.linspace(0, dur, 9)
    jobs += [('pyin', P('vocals'), float(a), float(b)) for a, b in zip(cuts[:-1], cuts[1:])]
    with ProcessPoolExecutor(5, mp_context=mp.get_context("spawn")) as ex: R = list(ex.map(job, jobs))
    env = dict(zip(layers, R)); rms = dict(zip(['drums', 'bass', 'other', 'vocals', 'mix'], R[len(layers):])); nl = len(layers)
    f0 = np.zeros(int(dur * 100) + 200)
    for s, f, v in R[nl + 5:]:
        i = int(round(s * 100)); f = np.where(v, f, 0); n = min(len(f), len(f0) - i); f0[i:i + n] = f[:n]
    midi = np.where(f0 > 0, 69 + 12 * np.log2(np.maximum(f0, 1) / 440), np.nan)
    first = int(np.ceil((0 - b0) / per)); last = int(np.floor((dur - b0) / per))
    slots = np.arange(first * 4, last * 4 + 1)
    T = b0 + slots * per / 4
    flux_all = env['drumall']; layers.pop('drumall')
    tab = {'slot': slots.tolist(), 'time': np.round(T, 4).tolist()}
    raw = {}
    for k in layers:
        if k == 'kick': t, h = lowhits(P('drums'), 35, 110, peaks(flux_all, 0.10, 70)[0], 110)
        elif k == 'bass': t, h = peaks(env[k], 0.18, 130)
        else: t, h = peaks(env[k])
        raw[k] = [[round(float(a), 4), round(float(b), 3)] for a, b in zip(t, h)]
        s = np.round((t - b0) / (per / 4)).astype(int); dev = t - (b0 + s * per / 4)
        v = np.zeros(len(slots)); dv = np.zeros(len(slots))
        for si, hi, di in zip(s, h, dev):
            j = si - slots[0]
            if 0 <= j < len(slots) and hi > v[j]: v[j] = hi; dv[j] = di
        tab[k] = np.round(v, 3).tolist(); tab[k + '_dev_ms'] = np.round(1000 * dv, 1).tolist()
        print(f'{k:6s} n={len(t):4d} dev med={1000*np.median(dev):6.1f} iqr={1000*np.subtract(*np.percentile(dev,[75,25])):5.1f} | strong med={1000*np.median(dev[h>0.5]) if (h>0.5).any() else 0:6.1f} | on beat {np.mean(s%4==0):.2f} 8th {np.mean(s%4==2):.2f} 16th {np.mean(s%2==1):.2f}')
    for k, r in rms.items():
        db = 20 * np.log10(r + 1e-5); q = []
        for t in T:
            a, b = int(max(0, t) * SR / HOP), int(max(0, t + per / 4) * SR / HOP) + 1
            q.append(float(np.mean(db[a:b])) if a < len(db) else -100)
        tab['db_' + k] = np.round(q, 1).tolist()
    pv, vf = [], []
    for t in T:
        w = midi[int(max(0, t + 0.02) * 100):int(max(0, t + per / 4 + 0.06) * 100) + 1]; ok = w[~np.isnan(w)]
        pv.append(round(float(np.median(ok)), 1) if len(ok) >= 3 else None); vf.append(round(len(ok) / max(1, len(w)), 2))
    tab['vocal_midi'] = pv; tab['vocal_voiced'] = vf
    dump(out, dict(bpm=bpm, beat0=b0, duration=dur, table=tab, raw_onsets=raw))
