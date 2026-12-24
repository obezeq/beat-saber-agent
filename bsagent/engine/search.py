"""Pattern engine: rhythm events -> note placements.
Beam search with HARD rules (strict parity, wrist roll, vision blocks, handclaps, saber paths, wall
reservations) and SOFT costs (human transition model, motif repetition, pitch, variety, balance)."""
from ..project import read
import math, random
from functools import lru_cache
from .geom import *
from . import poses

BUCKETS = [(200, 'lt200'), (300, '200-300'), (450, '300-450'), (700, '450-700'), (1e9, 'gt700')]
def bucket(ms): return next(n for lim, n in BUCKETS if ms < lim)

ALLCELLS = [(x, y) for x in range(4) for y in range(3) if not (y == 1 and x in (1, 2))]  # centre = vision block

class Model:
    """log-probabilities of human same-hand transitions and double shapes, with back-off smoothing."""
    def __init__(self, path, diff, cells, dirs):
        m = read(path)[diff]
        self.cells, self.dirs = set(cells), set(dirs)
        self.tr = {}
        for b, tab in m['transitions'].items():
            t = {}
            for k, c in tab.items():
                a, z = k.split('>'); a = tuple(map(int, a.split(','))); z = tuple(map(int, z.split(',')))
                if (z[0], z[1]) in self.cells and z[2] in self.dirs: t.setdefault(a, {})[z] = c
            self.tr[b] = t
        self.dbl = {}
        for k, c in m['doubles'].items():
            l, r = k.split('|'); l = tuple(map(int, l[1:].split(','))); r = tuple(map(int, r[1:].split(',')))
            self.dbl[(l, r)] = self.dbl.get((l, r), 0) + c
        # symmetrise (left/right mirrored doubles are equally good)
        s = dict(self.dbl)
        for (l, r), c in self.dbl.items():
            k = (mir(*r), mir(*l)); s[k] = s.get(k, 0) + c
        self.dbl = s; self.dbl_n = sum(s.values()) or 1
        self._cond = lru_cache(None)(self._cond_)

    def _cond_(self, prev, b):
        """distribution over next (x,y,d) given prev (x,y,d) and gap bucket"""
        t = self.tr.get(b, {}); row = t.get(prev, {}); n = sum(row.values())
        dd, pos, uni, N = {}, {}, {}, 0
        for a, r in t.items():
            for z, c in r.items():
                uni[z] = uni.get(z, 0) + c; N += c
                pos.setdefault(z[2], {}); pos[z[2]][z[:2]] = pos[z[2]].get(z[:2], 0) + c
                if a[2] == prev[2]: dd[z[2]] = dd.get(z[2], 0) + c
        Nd = sum(dd.values()) or 1; lam = n / (n + 40.0); out = {}
        for z, c in uni.items():
            pdp = dd.get(z[2], 0) / Nd * pos[z[2]][z[:2]] / sum(pos[z[2]].values())
            out[z] = lam * row.get(z, 0) / (n or 1) + (1 - lam) * (0.85 * pdp + 0.15 * c / (N or 1))
        return out

    @lru_cache(None)
    def uni(self, b):
        u = {}
        for r in self.tr.get(b, {}).values():
            for z, c in r.items(): u[z] = u.get(z, 0) + c
        n = sum(u.values()) or 1
        return {z: c / n for z, c in u.items()}
    def cost(self, prev, nxt, b, beta=0.0):
        p = -math.log(self._cond(prev, b).get(nxt, 0) + 1e-5)
        return p + beta * math.log(self.uni(b).get(nxt, 0) + 2e-3)
    def dcost(self, l, r):
        return -math.log(self.dbl.get((l, r), 0) / self.dbl_n + 2e-5)

class Hand:
    __slots__ = ('x', 'y', 'd', 'p', 'b', 'rep', 'last', 'free')         # free = beat until which this hand is holding a note
    def __init__(s, x, y, d, p, b, rep=0, last=None, free=-99): s.x, s.y, s.d, s.p, s.b, s.rep, s.last, s.free = x, y, d, p, b, rep, last, free
    def key(s): return (s.x, s.y, s.d, s.p)

class Engine:
    def __init__(self, cfg, model, bpm, blocked=None, seed=1):
        self.c, self.m, self.ms = cfg, model, 60000.0 / bpm
        self.blocked = blocked or (lambda x, y, b: False)
        self.rng = random.Random(seed)
        self.cells = [c for c in ALLCELLS if c in model.cells]
        self.hold = True; self._tg = lru_cache(None)(lambda p, st=False: poses.targets(p, set(model.cells), set(cfg['dirs']), st))
        self._next = lru_cache(None)(self._next_); self._pair = lru_cache(None)(self._pair_)

    # ---- single-hand candidates (right-hand frame) -----------------------------------------------
    def _next_(self, key, gq, reset):
        """candidates after swing `key`, gap gq (ms, quantised); returns [(cost,x,y,d,p)]"""
        c = self.c; x0, y0, d0, p0 = key; out = []
        b = bucket(gq); p = FORE if reset else 1 - p0
        r0 = roll(d0, p0)
        for (x, y) in self.cells:
            if x < c['min_lane']: continue
            for d in c['dirs']:
                r = roll(d, p)
                if abs(r) > c['max_roll'] or r > c['max_roll_pos']: continue
                # up cuts start low / down cuts start high: keep swings natural for the row
                if d in (1, 6, 7) and y == 2 and not c['top_down']: continue
                if d in (0, 4, 5) and y == 0 and x in (1, 2) and c['dirs'] == [0, 1]: pass
                k = 0.0
                if reset:
                    k += c['reset_cost'] + 0.012 * abs(r) + (0 if y == 0 else 0.5)
                    k += min(9, self.m.cost((x0, y0, d0), (x, y, d), b)) * 0.3
                else:
                    dr = abs(r - r0)
                    lim = c['droll_fast'] if gq < c['fast_ms'] else c['droll_slow']
                    if dr > lim: continue
                    k += c['w_roll'] * (dr / 45.0) ** 1.5
                    k += self.m.cost((x0, y0, d0), (x, y, d), b, c['beta'])
                    ex, ey = cell_ahead(x0, y0, d0); sx, sy = cell_ahead(x, y, d, -1)   # follow-through -> wind-up
                    dist = math.hypot(sx - ex, sy - ey); speed = dist / (gq / 1000.0)
                    if speed > c['max_speed']: continue
                    k += 0.35 * max(0.0, dist - 1.5) + c['w_speed'] * max(0.0, speed - 0.6 * c['max_speed'])
                    if d0 == 6 and d == 0 and (x, y) != (x0, y0) and gq < 300: k += 5.0   # shrado angle
                    if gq < 260 and abs(x - x0) + abs(y - y0) == 0 and d in (0, 1) and y == 1: k += 0.5
                k += c['cell_cost'].get((x, y), 0.0) + (c['w_horiz'] if d in (2, 3) else 0.0)
                if r > 0: k += c['w_inward'] * (1 if r <= 45 else 2)      # inward-tilted wrist: fine as spice, tiring as a habit
                out.append((k, x, y, d, p))
        out.sort()
        return out[:c['topk']]

    def cands(self, h, b, must=False):
        gap = (b - h.b) * self.ms
        if self.hold and b < h.free - 1e-6: return []           # this saber is still following the held voice
        if h.b < -50: return self._next(h.key(), 3000, True) + [(q[0] + 0.8,) + q[1:] for q in self._next((2, 0, 1, FORE), 3000, False)]   # the first swing may go either way
        if gap < self.c['min_same_ms'] - 1: return []
        gq = min(3000, round(gap / 20) * 20)
        o = self._next(h.key(), gq, False)
        if gap >= (self.c['must_reset_ms'] if must else self.c['reset_ms']): o = o + self._next(h.key(), gq, True)
        return o

    # ---- cross-hand rules (absolute coords) ------------------------------------------------------
    @staticmethod
    def handclap(l, r):
        a, b = DIRV[l[2]][0], DIRV[r[2]][0]
        if a > 0 and b < 0 and r[0] - l[0] <= 2 and abs(l[1] - r[1]) <= 1: return True
        return a < 0 and b > 0 and r[0] - l[0] == 1 and l[1] == r[1]          # adjacent, leaving each other: handles clash

    def pair_cost(self, l, r, dt_ms, same):
        return self._pair(l, r, 0 if same else 250 if dt_ms < 260 else 320 if dt_ms < 330 else 440 if dt_ms < 450 else 690, same)

    def _pair_(self, l, r, dt_ms, same):
        """l, r = (x,y,d) of left & right note; dt between them; None = forbidden"""
        c = self.c; k = 0.0
        if r[0] < l[0]:                                    # crossed arms
            if not c['cross'] or l[0] - r[0] > 1 or l[1] == r[1] and same: return None
            k += c['cross_cost']
        if r[0] == l[0] and dt_ms < 450:
            if same and not c['cross']: return None
            if not c['cross'] and l[1] == r[1] and dt_ms < 260: k += 1.0
            k += 1.2
        if same:
            if l[:2] == r[:2] or self.handclap(l, r): return None
            for a, z in ((l, r), (r, l)):                  # saber path (wind-up up to 2 cells, follow-through 1) through the other block
                if cell_ahead(*a, 1) == z[:2]: return None
                vx, vy = z[0] - a[0], z[1] - a[1]; dx, dy = DIRV[a[2]]; L = math.hypot(vx, vy)
                if L <= 2 and (vx * dx + vy * dy) / (L * math.hypot(dx, dy)) < -0.866: return None
            k += 0.45 * self.m.dcost(l, r)
        elif dt_ms < 330:
            if self.handclap(l, r) and r[0] - l[0] <= 1: k += 2.0
            if l[:2] == r[:2]: k += 1.5
        return k

    # ---- beam ------------------------------------------------------------------------------------
    def run(self, events, templates=None):
        T = templates if templates is not None else {}
        L = Hand(2, 0, 0, BACK, -99); R = Hand(2, 0, 0, BACK, -99)
        beam = [(0.0, L, R, None, 0, 0)]                   # cost, left, right, history, balance (R-L), root
        i = 0; result = []; self.fixes = []
        while i < len(events):
            j = i
            while j < len(events) and events[j]['chunk'] == events[i]['chunk']: j += 1
            for e in events[i:j]: beam = self.safe_step(beam, e, T)
            # look a few events ahead before committing, so phrase ends never paint us into a corner
            look = [s[:5] + (n,) for n, s in enumerate(beam)]
            for e in events[j:j + 6]: look = self.safe_step(look, e, T, dry=True)
            best = beam[min(look, key=lambda s: s[0])[5]]
            h, out = best[3], []
            while h is not None: out.append(h[1]); h = h[0]
            out.reverse(); result += out
            for e, pl in zip(events[i:j], out):
                q = [(hd,) + tuple(n[:3]) for hd, n in pl.items()]
                if e.get('mirror'): q = [(1 - h_,) + mir(x, y, d) for h_, x, y, d in q]
                if q: T.setdefault(e['motif'], q)       # canonical (un-mirrored) first statement
            beam = [(0.0, best[1], best[2], None, best[4], 0)]
            i = j
        return result

    def safe_step(self, beam, e, T, dry=False):
        new = self.step(beam, e, T)
        if new: return new
        self.hold = False; new = self.step(beam, e, T); self.hold = True       # let go of a held note rather than lose a hit
        if new:
            if not dry: self.fixes.append((e['b'], 'hold cut'))
            return new
        if e['kind'] == 'double':
            new = self.step(beam, dict(e, kind='single', multi=None, must=False, hold_hand=None), T)
            if new:
                if not dry: e['kind'] = 'single'; e.pop('multi', None); e.pop('hold_hand', None); self.fixes.append((e['b'], 'double->single'))
                return new
        if not dry: self.fixes.append((e['b'], 'dropped'))
        return [s[:3] + ((s[3], {}),) + s[4:] for s in beam]

    def tcost(self, tpl, hand, x, y, d):
        """reward for repeating the motif: same cell+cut best, its left/right mirror almost as good, same cut a little"""
        if not tpl: return 0.0
        w = self.c['w_motif']; best = 0.0
        for (h, a, b, z) in tpl:
            for g, (hh, aa, bb, zz) in ((1.0, (h, a, b, z)), (0.8, (1 - h,) + mir(a, b, z))):
                if hh != hand: continue
                if (aa, bb, zz) == (x, y, d): best = min(best, -g * w)
                elif zz == d: best = min(best, -g * 0.4 * w + 0.2 * (abs(aa - x) + abs(bb - y)))
        return best

    def step(self, beam, e, T):
        c = self.c; b = e['b']; new = {}
        tpl = T.get(e['motif']); ad_free = len(c['dirs']) > 4
        if tpl and e.get('mirror'): tpl = [(1 - h,) + mir(x, y, d) for h, x, y, d in tpl]
        tg = self._tg(e['pose'], e.get('multi') == 'stack') if e.get('pose') else None; hh = e.get('hold_hand'); doubt = e.get('pose') == 'doubt'; until = e.get('hold_to', -99)
        noise = {}
        def nz(h, x, y, d):
            k = (h, x, y, d)
            if k not in noise: noise[k] = c['temp'] * -math.log(-math.log(self.rng.random() * 0.998 + 0.001))
            return -noise[k]
        def soft(h, x, y, d):
            k = nz(h, x, y, d) + self.tcost(tpl, h, x, y, d) * (0.4 if tg else 1.0)
            if e.get('down') and d in (0, 4, 5): k += 8.0           # the loading swing goes down, with both hands
            if tg: k += c['w_pose'] * e.get('w', 1.0) * min(4.0, poses.distance(tg[h], x, y, d))
            if e.get('row') is not None: k += c['w_pitch'] * abs(e['row'] - y)
            if e.get('lane') is not None: k += 0.5 * c['w_pitch'] * abs(e['lane'] - x)
            if ad_free and to_hand(h, x, y, d)[2] in (5, 6): k -= c['w_diag'] * e.get('energy', 0.5)
            if b % 4 == 0 and d not in (1, 6, 7) and not tg: k += c['w_down'] * (3.0 if e.get('anchor') else 1.0) * (0.7 if d in (2, 3) else 1.0)     # strong beats fall downwards
            if c['w_side'] and e.get('energy', 0) >= 0.6 and to_hand(h, x, y, d) == (3, 1, 3): k -= c['w_side']
            if e.get('multi'):
                hx, hy, hd = to_hand(h, x, y, d)
                tab = CHAINS if e['multi'] == 'chain' else STACKS
                heads = [q[0] for q in tab.get(hd, [])]
                if (hx, hy) not in heads: k += 3.0
            return k
        def advance(h, x, y, d, p, side=None):
            rep = h.rep + 1 if h.last == (x, y, d) else 0
            return Hand(x, y, d, p, b, rep, (h.x, h.y, h.d), until if hh is None or hh == side else -99), 0.3 * max(0, rep - c['rep_free']) ** 1.4
        memo = {}; top = 1e9                                # best score so far: hopeless branches are cut early
        for cost, L, R, hist, bal, root in beam:
            hs = (L, R); opt = [[], []]
            for h in (0, 1):
                mk = (h, hs[h].key(), hs[h].b, hs[h].free)
                if mk not in memo:
                    q = []
                    for k, x, y, d, p in self.cands(hs[h], b, bool(e.get('must'))):
                        ax, ay, ad = to_hand(h, x, y, d)
                        if self.blocked(ax, ay, b): continue
                        q.append((k * c['w_model'] + soft(h, ax, ay, ad), x, y, d, p, (ax, ay, ad)))
                    q.sort(key=lambda t: t[0]); memo[mk] = q
                opt[h] = memo[mk]
            bonus = 0.0; flex = e.get('flex')
            if flex:                                        # passing note before a gesture: may be left out so both hands arrive ready
                self.push(new, cost + (9.0 if e.get('load') else c['w_skip']), L, R, hist, {}, bal, root)
            if e['kind'] == 'double' or flex:
                bonus = (4.0 if e.get('load') else -c['w_load']) if flex and e['kind'] != 'double' else c['w_dbl'] * (0.7 + 0.3 * min(2.0, e['acc'])) * (3.0 if e.get('anchor') else 1.0)
                for a in opt[0][:c['kd']]:
                    for z in opt[1][:c['kd']]:
                        if cost + 0.5 * (a[0] + z[0]) - bonus > top + 12: break
                        pc = self.pair_cost(a[5], z[5], 0, True)
                        if pc is None: continue
                        if a[4] != z[4]:
                            if c['opp_parity'] is None: continue
                            pc += -3.0 if doubt else c['opp_parity'] * (0.6 + 0.4 * min(2.0, e['acc']))
                        elif doubt: pc += 15.0
                        nl, r1 = advance(L, *a[1:5], 0); nr, r2 = advance(R, *z[1:5], 1)
                        k = cost + 0.5 * (a[0] + z[0]) + pc + r1 + r2 - bonus
                        if k < top: top = k
                        self.push(new, k, nl, nr, hist, {0: a[5], 1: z[5]}, bal, root)
            if not (e['kind'] == 'double' and e.get('must')):   # a wanted double may stay single when flow says so, an accent may not
                for h in (0, 1):
                    o = hs[1 - h]; me = hs[h]
                    dto = (b - o.b) * self.ms; gs = (b - me.b) * self.ms
                    hk = 0.0
                    if me.b > o.b:                          # same hand twice in a row
                        hk += c['same_hand'] * max(0.0, (c['same_ok_ms'] - gs) / c['same_ok_ms']) + c['same_flat']
                    nb = bal + (1 if h else -1)
                    if abs(nb) > 2 and abs(nb) > abs(bal): hk += 0.35 * (abs(nb) - 2)
                    if e.get('hand') is not None and e['hand'] != h: hk += c['w_handpref']
                    oa = to_hand(1 - h, o.x, o.y, o.d)
                    for z in opt[h][:c['ks']]:
                        pc = 0.0
                        if cost + z[0] + hk > top + 12: break
                        if dto < 700:
                            l, r = (z[5], oa) if h == 0 else (oa, z[5])
                            pc = self.pair_cost(l, r, dto, False)
                            if pc is None: continue
                        elif dto < c['pair_ms'] and (z[5][0] > oa[0] if h == 0 else z[5][0] < oa[0]): continue   # never leave a beginner cross-armed
                        nh, r1 = advance(me, *z[1:5], h)
                        nl, nr = (nh, R) if h == 0 else (L, nh)
                        if cost + z[0] + pc + hk + r1 < top: top = cost + z[0] + pc + hk + r1
                        self.push(new, cost + z[0] + pc + hk + r1, nl, nr, hist, {h: z[5]}, nb, root)
        # keep every up/down readiness of the two hands alive, so the next gesture can always be prepared
        G = {}; q = max(8, c['beam'] // 5)
        for s in sorted(new.values(), key=lambda s: s[0]): G.setdefault((s[1].p, s[2].p), []).append(s)
        keep = [s for g in G.values() for s in g[:q]]; rest = sorted((s for g in G.values() for s in g[q:]), key=lambda s: s[0])
        return sorted(keep + rest[:max(0, c['beam'] - len(keep))], key=lambda s: s[0])

    @staticmethod
    def push(new, k, nl, nr, hist, pl, bal, root):
        key = nl.key() + nr.key() + (nl.b, nr.b, nl.last, nr.last, nl.free, nr.free)
        if key not in new or k < new[key][0]: new[key] = (k, nl, nr, (hist, pl), bal, root)
