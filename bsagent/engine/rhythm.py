"""Which moments of the song become notes. Slot = 1/4 beat. Beats here are SONG beats (0 = first downbeat).
Passes: (1) score + pick per section, (2) join sections, (3) accents / doubles, (4) stacks & chains."""
from ..project import read
import math, numpy as np

LAYERS = ('kick', 'snare', 'hat', 'bass', 'other', 'vocal')

class Song:
    def __init__(self, an_path, plan):
        a = read(an_path); t = a['table']; self.bpm = a['bpm']; self.beat0 = a['beat0']; self.ms = 60000 / self.bpm
        self.slot = np.array(t['slot']); self.t = {k: np.array([np.nan if v is None else v for v in t[k]], float) for k in t if k != 'slot'}
        self.plan = plan; self.i0 = self.slot[0]; self.duration = a['duration']
        # singers phrase loosely: a syllable far from an odd 1/16 slot belongs to the neighbouring 1/8
        v, dv = self.t['vocal'].copy(), self.t['vocal_dev_ms']
        for i in range(1, len(v) - 1):
            if self.slot[i] % 2 and v[i] > 0 and abs(dv[i]) > 25:
                j = i + (1 if dv[i] > 0 else -1); v[j] = max(v[j], 0.9 * v[i]); v[i] = 0
        self.t['vocal'] = v
        # room before the first bar line (pick-ups) and after the last one
        lead, tail = 32, 32; n = len(self.slot); self.slot = np.arange(self.i0 - lead, self.i0 + n + tail)
        self.t = {k: np.concatenate([np.full(lead, np.nan if k == 'vocal_midi' else -90.0 if k.startswith('db_') else 0.0), a, np.full(tail, np.nan if k == 'vocal_midi' else -90.0 if k.startswith('db_') else 0.0)]) for k, a in self.t.items()}
        self.i0 -= lead
        q = plan.get('echo')                                  # a distant reprise sung off the grid: reuse the analysis of the original passage
        if q:
            a, z, m = q['src'] * 16 - self.i0, q['dst'] * 16 - self.i0, q['bars'] * 16
            for k in self.t:
                if k.startswith('vocal') or k == 'db_vocals': self.t[k][z:z + m] = self.t[k][a:a + m]
                elif not k.startswith('db_'): self.t[k][z:z + m] = 0
    def g(self, k, s):
        i = s - self.i0
        return float(self.t[k][i]) if 0 <= i < len(self.slot) else 0.0

def norm_layer(song, k, s0, s1):
    v = song.t[k][max(0, s0 - song.i0):s1 - song.i0]; nz = v[v > 0]
    ref = np.percentile(nz, 80) if len(nz) > 4 else 1.0
    return np.clip(v / max(ref, 0.12), 0, 1.4)

def frame(sec):
    """(motif length in slots, phase in slots): where this section sits inside its motif"""
    return sec.get('motif_bars', 4) * 16, sec.get('phase', 0) * 16

def raw(song, sec):
    s0, s1 = sec['start_bar'] * 16, sec['end_bar'] * 16; F = sec['focus']; N = {k: norm_layer(song, k, s0, s1) for k in LAYERS}
    n = min(len(v) for v in N.values()); N = {k: v[:n] for k, v in N.items()}
    S = sum(F.get(k, 0) * N[k] for k in LAYERS); best = np.max([F.get(k, 0) * N[k] for k in LAYERS], 0); pos = (s0 + np.arange(n)) % 16
    acc = 0.8 * N['snare'] + 0.5 * N['kick'] + 0.6 * F.get('vocal', 0) * N['vocal'] + 0.3 * N['other'] + np.where(pos == 0, 0.5, np.where(pos % 4 == 0, 0.15, -0.3))
    return dict(s0=s0, n=n, N=N, S=0.55 * S + 0.45 * best, best=best, acc=acc, pos=pos)

def motif_means(plan, R):
    """average score of each motif over all its appearances: the chorus keeps its rhythm and accents when it returns"""
    M = {}
    for sec, r in zip(plan['sections'], R):
        m, ph = frame(sec)
        for i in range(r['n']): M.setdefault((sec['motif'], m, (i + ph) % m), []).append((r['S'][i], r['acc'][i]))
    return {k: np.mean(v, 0) for k, v in M.items()}

def pick(A, s0, want, gap, allow, pen16):
    """max-score subset with a minimum gap; bisection on the threshold to reach the wanted amount of notes"""
    n = len(A)
    def solve(lam):
        E = np.full(n, -1e9); back = np.full(n, -1); up = np.zeros(n + 1); arg = np.full(n + 1, -1)
        for i in range(n):
            if A[i] > 0 and allow(s0 + i):
                j = i - gap; b, bi = (up[j + 1], arg[j + 1]) if j >= 0 else (0.0, -1)
                if gap == 1:                                  # 1/4-beat steps must be earned by real onsets
                    b, bi = (up[i - 1], arg[i - 1]) if i >= 1 else (0.0, -1)
                    if i >= 1 and E[i - 1] - pen16 > b: b, bi = E[i - 1] - pen16, i - 1
                E[i] = A[i] - lam + b; back[i] = bi
            up[i + 1], arg[i + 1] = (E[i], i) if E[i] > up[i] else (up[i], arg[i])
        out, i = [], arg[n]
        while i >= 0: out.append(int(i)); i = back[i]
        return out[::-1]
    lo, hi = -0.4, 3.5
    for _ in range(22):
        mid = (lo + hi) / 2
        if len(solve(mid)) > want: lo = mid
        else: hi = mid
    return solve(hi)

LEVEL = dict(Easy=3, Normal=2, Hard=2, Expert=1, ExpertPlus=1)
def load_back(plan, diff, cfg, slot_ms):
    """slots between the loading down-swing and its shrug: 1.5 beats (2 on Easy), more on fast songs where the same hand would not be back in time"""
    steps = (8, 12, 16) if diff == 'Easy' else (6, 8, 12)
    return steps[0] if plan.get('engine', 2) < 2 else next((k for k in steps if k * slot_ms >= cfg['min_same_ms'] - 1), steps[-1])

def lyric_events(plan, diff, cfg, slot_ms, must):
    """cues (gesture words) and holds (sustained vowels) active on this difficulty -> {slot: cue}, {slot: (end slot, shape, word)}"""
    Y = plan.get('lyrics', {}); lv = LEVEL[diff]; g = 4 if diff == 'Easy' else 2 if diff in ('Normal', 'Hard') else 1; snap = (lambda b: int(round(b * 4 / g)) * g) if plan.get('engine', 2) < 2 else (lambda b: math.floor(b * 4 / g + 0.5) * g)     # halfway: the later beat, never before the syllable
    cues, holds = list(Y.get('cues', [])), list(Y.get('holds', [])); E = plan.get('echo')
    if E:                                                     # the reprise repeats the same words, so the same gestures
        a, z, k = E['src'] * 4, (E['src'] + E['bars']) * 4, (E['dst'] - E['src']) * 4
        cues += [(b + k,) + tuple(r) for b, *r in cues if a <= b < z]; holds += [(b + k, e + k) + tuple(r) for b, e, *r in holds if a <= b < z]
    dbl, one = cfg['dbl_gap_ms'] - 8, cfg['min_gap_ms'] - 8; C = {}
    for b, word, pose, hit, st in sorted(cues, key=lambda q: (-q[4], q[0])):
        s = snap(b)
        if st < lv: continue
        close = [o for o in must if o != s and abs(s - o) * slot_ms < dbl]
        if close and hit == 'double': s = min(close, key=lambda o: abs(s - o))     # no room for both: the accent takes the gesture
        if s in C: continue
        need = lambda o, h: (dbl if 'double' in (hit, h) else one)
        if all(abs(s - o) * slot_ms >= need(o, C[o][2]) for o in C) and all(o == s or abs(s - o) * slot_ms >= dbl for o in must): C[s] = (word, pose, 'double' if s in must else hit, st)
    H = {}
    for b, e, word, shape, w in sorted(holds, key=lambda q: (-q[4], q[0])):
        s, z = snap(b), max(snap(b) + 4, int(round(e * 4)))
        if w < lv or any(s < o[0] and p < z for p, o in H.items()): continue
        stop = [o for o in list(C) + list(must) if s < o < z and (o in must or C[o][2] == 'double')]    # a two-hand gesture needs both hands back
        z = min(stop + [z])
        if z - s >= 4: H[s] = (z, shape, word)
    return C, H

def build(song, diff, cfg, upper=None):
    plan = song.plan; P = plan['sections']; R = [raw(song, s) for s in P]; MM = motif_means(plan, R); slot_ms = song.ms / 4
    q = lambda b: int(round(b * 4)); sil = [(q(a), q(b)) for a, b in plan.get('silences', [])]
    must = {q(b) for b in plan.get('accents', [])}; pins = {q(b) for b in plan.get('pins', [])}; bursts = {q(b) for b in plan.get('bursts', {}).get(diff, [])}
    phrase = set()                                            # softer anchors: first beat of every 4-bar phrase of loud sections
    for s in P:
        if s['energy'] >= 0.6:
            for bar in range(s['start_bar'], s['end_bar']):
                if (bar - s['start_bar'] + s.get('phase', 0)) % 4 == 0: phrase.add(bar * 16)
    phrase -= must; cl = max(0, math.ceil(cfg['dbl_gap_ms'] / slot_ms - 0.05) - 1); cleared = set()
    for a in must: cleared |= {a + k for k in range(-max(cl, 3), max(cl, 3) + 1)} - {a}
    for a in phrase: cleared |= {a + k for k in range(-cl, cl + 1)} - {a}
    CUE, HOLD = lyric_events(plan, diff, cfg, slot_ms, must); phrase = {a for a in phrase if all(a == o or abs(a - o) * slot_ms >= cfg['dbl_gap_ms'] - 8 for o in CUE)}
    one = max(1, math.ceil(cfg['min_gap_ms'] / slot_ms - 0.05)) - 1
    for a, q_ in CUE.items(): cleared |= {a + k for k in range(-(cl if q_[2] == 'double' else one), (cl if q_[2] == 'double' else one) + 1)} - {a}
    for a, (z, shape, word) in HOLD.items():                  # while one hand rides the voice, the other keeps a light pulse
        both = a in must or (a in CUE and CUE[a][2] == 'double')
        cleared |= {s for s in range(a + 1, z) if (both and cfg['dbl_gap_ms'] > 500) or diff == 'Easy' or (s - a) % 4 or z - s < 2} | {a + k for k in range(-one, one + 1)} - {a}
    cleared -= must | phrase | set(CUE) | set(HOLD)
    # the word before loads the gesture: both hands go down ahead of every strong shrug
    back = load_back(plan, diff, cfg, slot_ms); LOAD = {a - back for a, q_ in CUE.items() if q_[1] == 'shrug' and q_[3] >= 3}
    LOAD = {a for a in LOAD if a not in must and a not in CUE and not any(o < a < z[0] for o, z in HOLD.items()) and all(abs(a - o) * slot_ms >= cfg['min_gap_ms'] - 8 for o in list(CUE) + list(must) if o != a)}
    v2 = plan.get('engine', 2) >= 2                           # version 1 only keeps older songs reproducible
    before, after = (max(cl if cfg['dbl_gap_ms'] <= 500 else one, math.ceil(cfg['min_same_ms'] / slot_ms - 0.05) - 1), back - 1) if v2 else (one, one)      # room for both hands before the loading swing, nothing between it and the gesture
    cleared |= {a + k for a in LOAD for k in range(-before, after + 1)} - LOAD - must - phrase - set(CUE) - set(HOLD); cleared -= LOAD; phrase -= {a for a in phrase if any(0 < abs(a - o) <= one for o in LOAD)}
    ev = {}
    for si, (sec, r) in enumerate(zip(P, R)):
        nps = sec['nps'].get(diff, 0)
        if cfg.get('same_nps'): nps = float(np.mean([s['nps'][diff] for s in P if s['motif'] == sec['motif']]))
        if nps <= 0: continue
        s0, n, N, pos = r['s0'], r['n'], r['N'], r['pos']; m, ph = frame(sec); en = sec['energy']; w = cfg['w_rep']
        mean = np.array([MM[(sec['motif'], m, (i + ph) % m)] for i in range(n)])
        A = np.where(r['best'] > 0.10, (1 - w) * r['S'] + w * mean[:, 0], 0.0); acc = 0.3 * r['acc'] + 0.7 * mean[:, 1]
        met = np.select([pos == 0, pos == 8, pos % 4 == 0, pos % 2 == 0], [0.30, 0.22, 0.16, 0.05], -0.10) * (cfg['w_met'] if en < 0.55 else 1.0)
        if en >= 0.55:                                        # loud parts: follow the drums a listener would clap to
            met = met + cfg['backbeat'] * N['snare'] * ((pos == 4) | (pos == 12)) - cfg['no_drum'] * (np.maximum(N['kick'], N['snare']) < 0.35)
        met = met - cfg['w_off'] * (pos % 4 != 0)
        A = np.where(A > 0, np.maximum(A + met, 0.01), 0)
        if upper is not None: A = np.array([v if v <= 0 else v + 0.25 if (s0 + i) in upper else v * 0.35 for i, v in enumerate(A)])
        grid = sec.get('grid', {}).get(diff, cfg['grid']); allow = lambda s, g=grid: s % g == 0 or s in must or s in CUE or s in HOLD or s in LOAD
        if cfg.get('phase_lock') and grid >= 4:               # one steady pulse per section for beginners: 1-3 or 2-4
            f = [sum(A[i] for i in range(n) if pos[i] % 8 == k and A[i] > 0) for k in (0, 4)]; drop = 4 if f[0] * 1.15 >= f[1] else 0
            A[[i for i in range(n) if pos[i] % 8 == drop]] = 0
        for i in range(n):
            s = s0 + i
            if s in pins: A[i] = max(A[i], 0) + 1.5
            if s in bursts: A[i] = max(A[i], 0) + 3.0
            if s in cleared: A[i] = 0
            if s in phrase and r['best'][i] > 0.1: A[i] = max(A[i], 0) + 3.0
            if s in CUE: A[i] = 6.0 + CUE[s][3]
            elif s in HOLD: A[i] = max(A[i], 5.0)
            elif s in LOAD: A[i] = 6.0
            if any(a <= s < b for a, b in sil): A[i] = 0
            if s in must: A[i] = 9.0; acc[i] = max(acc[i], 2.5)
        dr = sec.get('double_ratio', {}).get(diff, cfg['double_ratio']) * min(1.0, 0.2 + en); gap = max(1, math.ceil(cfg['min_gap_ms'] / slot_ms - 0.05))
        idx = pick(A, s0, nps * n * slot_ms / 1000 / (1 + dr), gap, allow, sec.get('pen16', cfg['pen16']))
        if en >= 0.35:                                        # no holes while the band is playing
            mg = int(cfg['max_gap'] * 4); k = 0
            while k + 1 < len(idx):
                a, b = idx[k], idx[k + 1]; c = [i for i in range(a + gap, b - gap + 1) if A[i] > 0 and allow(s0 + i)]
                if b - a > mg and c: idx.insert(k + 1, max(c, key=lambda i: A[i]))
                else: k += 1
        pv = {i: song.g('vocal_midi', s0 + i) for i in idx}; okp = [p for p in pv.values() if p == p and p > 0]
        lo, hi = (np.percentile(okp, 15), np.percentile(okp, 88)) if len(okp) > 6 else (0, 0)
        for i in idx:
            s = s0 + i; bar = s // 16 - sec['start_bar'] + sec.get('phase', 0); mb = m // 16
            e = dict(b=float(s / 4), s=s, sec=si, kind='single', A=float(A[i]), acc=float(acc[i]), energy=en, motif=(sec['motif'], bar % mb, s % 16),
                     mirror=(bar // mb) % 2 == 1 and sec.get('mirror', True), chunk=(si, bar // 2), anchor=2 if s in must else 1 if s in phrase else 0)
            e['b'] += sec.get('offset', 0.0)
            if s in CUE: e['word'], e['pose'], e['want'] = CUE[s][0], CUE[s][1], CUE[s][2]; e['w'] = 0.7 + 0.4 * CUE[s][3]; e['anchor'] = max(e['anchor'], 1 if CUE[s][2] == 'double' else 0)
            if s in HOLD: e['hold_to'] = HOLD[s][0] / 4 + sec.get('offset', 0.0); e['shape'] = HOLD[s][1]; e.setdefault('word', HOLD[s][2])
            if s in LOAD:
                e['load'] = True
                if v2: e['down'] = True
            p = pv[i]
            if cfg['use_pitch'] and hi > lo + 2 and p == p and p > 0 and N['vocal'][i] * sec['focus'].get('vocal', 0) > 0.25:
                z = (p - lo) / (hi - lo); e['row'] = 0 if z < 0.4 else 1 if z < 0.75 else 2
            ev[s] = e
    # -- joins: the minimum gap also holds between sections; accents and downbeats win
    E = [ev[s] for s in sorted(ev)]; k = 0
    while k + 1 < len(E):
        a, b = E[k], E[k + 1]
        if (b['s'] - a['s']) * slot_ms < cfg['min_gap_ms'] - 8:
            E.pop(k if (b['anchor'], b['s'] % 16 == 0, b['A']) >= (a['anchor'], a['s'] % 16 == 0, a['A']) else k + 1); k = max(0, k - 1)
        else: k += 1
    if diff == 'Easy':
        for e in E:
            if e.get('pose') == 'doubt': del e['pose']          # beginners never get one hand up, one hand down
    gaps = lambda k: min((E[k]['s'] - E[k - 1]['s']) * slot_ms if k else 9999, (E[k + 1]['s'] - E[k]['s']) * slot_ms if k + 1 < len(E) else 9999)
    for si, sec in enumerate(P):                              # -- doubles: anchors always, then the strongest accents
        K = [k for k in range(len(E)) if E[k]['sec'] == si]
        if not K: continue
        dr = sec.get('double_ratio', {}).get(diff, cfg['double_ratio']) * min(1.0, 0.2 + sec['energy'])
        # a loading swing sits 1.5 beats before its shrug, closer than the usual distance between doubles on fast songs
        hook = lambda k: v2 and (E[k].get('load') or E[k].get('pose') == 'shrug' and k and E[k - 1].get('load')); room = lambda k: cfg['min_same_ms'] if hook(k) else cfg['dbl_gap_ms']
        ok = [k for k in K if gaps(k) >= room(k) - 8 and (E[k]['s'] % cfg['dbl_grid'] == 0 or E[k].get('want') == 'double') and E[k]['s'] not in bursts]
        ok.sort(key=lambda k: (-E[k]['anchor'], -E[k]['acc'])); na = sum(E[k]['anchor'] > 0 for k in ok)
        held = lambda s: any(a < s < z[0] for a, z in HOLD.items())
        for k in ok[:max(na, int(round(dr * len(K))))]:
            if E[k].get('want') != 'single' and not held(E[k]['s']) and not ('hold_to' in E[k] and E[k].get('want') != 'double' and not E[k]['anchor']): E[k]['kind'] = 'double'
        for k in K:
            if E[k]['anchor'] == 2: E[k]['kind'] = 'double'; E[k]['must'] = True
            if v2 and gaps(k) >= room(k) - 8 and (E[k].get('load') or E[k].get('pose') == 'shrug' and E[k].get('w', 0) > 1.8): E[k]['kind'] = 'double'; E[k]['must'] = True   # the hook: always both hands down, both hands up
        mr = sec.get('multi_ratio', {}).get(diff, cfg['multi_ratio'])         # -- stacks on the very best doubles
        if mr:
            D = sorted((k for k in K if E[k]['kind'] == 'double' and gaps(k) >= cfg['multi_gap_ms'] - 8 and E[k]['acc'] > 1.0), key=lambda k: (-E[k]['anchor'], -E[k]['acc']))
            from .poses import STACKED
            D = [k for k in D if E[k].get('pose') is None or E[k]['pose'] in STACKED and (E[k]['anchor'] == 2 or E[k].get('w', 0) > 1.8)]
            for k in D[:max(sum(E[k]['anchor'] == 2 for k in D), int(round(mr * len(K))))]: E[k]['multi'] = 'stack'
        for k in K:                                                           # -- chains on isolated hits of fills
            if not v2 and sec['motif'] in cfg.get('chains', ()) and E[k]['kind'] == 'single' and gaps(k) >= cfg['chain_gap_ms'] and E[k]['acc'] > 0.9 and k > 16: E[k]['multi'] = 'chain'
    for k, e in enumerate(E):                                 # notes that may be doubled or dropped to load the next two-hand gesture
        nxt = next((f for f in E[k + 1:k + 7] if (f.get('pose') or v2 and f.get('load')) and f['kind'] == 'double'), None)
        if nxt and nxt['s'] - e['s'] <= (17 if diff == 'Easy' else 11) and not e.get('pose') and not e['anchor'] and 'hold_to' not in e: e['flex'] = True
    if cfg['dbl_gap_ms'] <= 500:                              # two-hand gesture + held voice: one hand rides it, the other keeps the pulse
        for k, e in enumerate([e for e in E if 'hold_to' in e and e['kind'] == 'double']): e['hold_hand'] = (1, 0)[k % 2]
    return E
