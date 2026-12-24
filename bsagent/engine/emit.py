"""placements -> Beat Saber v3 difficulty JSON (+ stacks, chains, arcs, walls)."""
from .geom import *

def r5(v): return round(v + 0.0, 5)

class Out:
    def __init__(s): s.notes, s.arcs, s.chains, s.bombs, s.walls = [], [], [], [], []

SHAPE = dict(flat=(1.0, 1.0), rising=(0.7, 1.4), falling=(1.4, 0.7), wave=(1.3, 1.3))
def expand(events, pls, cfg, k0, song, plan, diff):
    """k0 = beats added in front of the song"""
    o = Out(); occ = {}                                   # (beat) -> set(cells)
    for e, pl in zip(events, pls):
        for h, (x, y, d) in pl.items(): occ.setdefault(e['b'], {})[(x, y)] = h
    beats = sorted(occ)
    def free(cells, b, h, win=0.26):
        for q in beats:
            if abs(q - b) <= win:
                for c, hh in occ[q].items():
                    if c in cells and not (q == b and hh == h and c == cells[0]): return False
                    if q == b and hh != h and any(abs(c[0] - z[0]) <= 1 and abs(c[1] - z[1]) <= 1 for z in cells[1:]): return False
        return True
    seq = {0: [], 1: []}
    for i, (e, pl) in enumerate(zip(events, pls)):
        for h, (x, y, d) in pl.items():
            b = e['b']; n = dict(b=r5(b + k0), x=x, y=y, c=h, d=d, a=0); o.notes.append(n)
            if e.get('multi'):
                hx, hy, hd = to_hand(h, x, y, d)
                if e['multi'] == 'stack':
                    for cells in STACKS.get(hd, []):
                        ab = [to_hand(h, cx, cy, 8)[:2] for cx, cy in cells]
                        if ab[0] == (x, y) and free(ab, b, h):
                            for cx, cy in ab[1:]:
                                o.notes.append(dict(b=r5(b + k0), x=cx, y=cy, c=h, d=d, a=0)); occ[b][(cx, cy)] = h
                            break
                elif e['multi'] == 'chain':
                    for head, tl in CHAINS.get(hd, []):
                        ab = [to_hand(h, *head, 8)[:2], to_hand(h, *tl, 8)[:2]]
                        if ab[0] == (x, y) and free(ab, b, h, 0.5):
                            dur = 0.125 if song.ms > 380 else 0.1875
                            o.chains.append(dict(b=r5(b + k0), x=x, y=y, c=h, d=d, tb=r5(b + k0 + dur), tx=ab[1][0], ty=ab[1][1], sc=3 if abs(head[1] - tl[1]) < 2 else 4, s=1)); break
            seq[h].append((e, x, y, d))
    # arcs: the saber rides the held voice until that hand moves again
    if cfg['arcs']:
        for h in (0, 1):
            for (e, x, y, d), (f, x2, y2, d2) in zip(seq[h], seq[h][1:]):
                g = f['b'] - e['b']
                if 'hold_to' in e and e.get('hold_hand', h) in (h, None) and 0.99 <= g <= e['hold_to'] - e['b'] + (5.01 if diff == 'Easy' else 3.01):
                    mu, tmu = SHAPE[e['shape']]; H = [q for q in o.notes if q['c'] == h and abs(q['b'] - e['b'] - k0) < 1e-3]; v = DIRV[d]; q = max(H, key=lambda q: q['x'] * v[0] + q['y'] * v[1])
                    o.arcs.append(dict(b=r5(e['b'] + k0), x=q['x'], y=q['y'], c=h, d=d, mu=mu, tb=r5(f['b'] + k0), tx=x2, ty=y2, tc=d2, tmu=tmu, m=0 if e['shape'] != 'wave' else 1 + h))
    return o

def trail_cells(o):
    """lanes an arc occupies, sampled along its way"""
    T = []
    for a in o.arcs:
        n = max(1, int((a['tb'] - a['b']) / 0.25))
        T += [(a['b'] + (a['tb'] - a['b']) * i / n, a['x'] if i < n / 2 else a['tx'], 1) for i in range(1, n)]
    return T

def reservations(plan, diff):
    """dodge walls are decided BEFORE the notes: their lanes are off limits while they pass"""
    R = [(q['beat'], q['beat'] + q['dur'], (0, 1) if q['side'] == 'left' else (2, 3)) for q in plan.get('dodges', []) if diff in q['diffs']]
    if diff != 'Easy': R += [(b + 0.35, b + n - 0.35, (0, 3)) for b, n in plan.get('doors', [])]   # clear only while the frame passes
    return (lambda x, y, b: any(a - 0.6 <= b <= z + 0.6 and x in L for a, z, L in R)) if R else None

def walls(o, plan, cfg, k0, song, diff):
    for q in plan.get('dodges', []):
        if diff in q['diffs']: o.walls.append(dict(b=r5(q['beat'] + k0), x=0 if q['side'] == 'left' else 2, y=0, d=q['dur'], w=2, h=5))
    if diff != 'Easy':                                        # a door to walk through: "come in"
        for b, n in plan.get('doors', []):
            for x in (0, 3): o.walls.append(dict(b=r5(b + k0), x=x, y=0, d=n, w=1, h=5))
    side_walls(o, plan, cfg, k0, song, diff)
    if cfg['walls']: accent_walls(o, plan, k0, song, diff)
    last = max((n['b'] for n in o.notes), default=0); sil = [(a + k0, z + k0) for a, z in plan.get('silences', [])]     # nothing stands in a silence or outlives the last note
    o.walls = [w for w in o.walls if w['b'] + w['d'] <= last + 1.0 and not any(a < w['b'] + w['d'] and w['b'] < z for a, z in sil)]

def accent_walls(o, plan, k0, song, diff):
    """thin frames in the outer lanes on bar accents: pure decoration, never touching a note (row 1 counts for upper frames)"""
    ns = [(n['b'], n['x'], n['y']) for n in o.notes] + [(c['b'], x, y) for c in o.chains for x in (c['x'], c['tx']) for y in range(3)] + trail_cells(o)
    every = dict(Normal=4, Hard=2).get(diff, 1)
    for sec in plan['sections']:
        if sec['energy'] < 0.6 or not sec['nps'].get(diff): continue
        for bar in range(sec['start_bar'], sec['end_bar']):
            if (bar - sec['start_bar'] + sec.get('phase', 0)) % every: continue
            for q in ((0, 2) if sec['energy'] >= 0.95 and every == 1 else (0,)):
                b = bar * 4 + q + k0; near = [n for n in ns if b - 0.3 <= n[0] <= b + 0.55]
                if any(w['b'] - 0.6 < b + 0.125 and b < w['b'] + w['d'] + 0.6 for w in o.walls if w['d'] > 0.2): continue
                for x in (0, 3):
                    mine = [n for n in near if n[1] == x]
                    if not mine: o.walls.append(dict(b=r5(b), x=x, y=0, d=0.125, w=1, h=5))
                    elif not any(n[2] >= 1 for n in mine): o.walls.append(dict(b=r5(b), x=x, y=2, d=0.125, w=1, h=3))

def side_walls(o, plan, cfg, k0, song, diff):
    """thin walls in the OUTER lanes, on phrase starts, only where that lane is empty"""
    if not cfg['walls']: return
    ns = sorted((n['b'], n['x']) for n in o.notes); side = 0
    for c in o.chains: ns += [(c['b'], c['tx'])]
    ns += [t[:2] for t in trail_cells(o)]
    for sec in plan['sections']:
        if sec.get('walls', 'none') == 'none' or not sec['nps'].get(diff): continue
        step = sec.get('wall_every', 2) * 4; b = sec['start_bar'] * 4
        while b < sec['end_bar'] * 4 - 1:
            done = False
            for dur in (3.0, 2.0, 1.5, 1.0):
                for s in (side, 1 - side):
                    x = 0 if s == 0 else 3
                    if not any(n[1] == x and b + k0 - 0.45 <= n[0] <= b + k0 + dur + 0.45 for n in ns) and \
                       not any(w['x'] <= x < w['x'] + w['w'] and w['b'] - 1 < b + k0 + dur and b + k0 < w['b'] + w['d'] + 1 for w in o.walls):
                        o.walls.append(dict(b=r5(b + k0), x=x, y=0, d=dur, w=1, h=5)); side = 1 - s; done = True; break
                if done: break
            b += step

def beatmap(o, lights, bpm):
    S = lambda L: sorted(L, key=lambda n: (n['b'], n.get('c', 0), n['x'], n['y']))
    return {"version": "3.2.0", "bpmEvents": [{"b": 0.0, "m": float(bpm)}], "rotationEvents": [], "colorNotes": S(o.notes), "bombNotes": S(o.bombs), "obstacles": S(o.walls),
            "sliders": S(o.arcs), "burstSliders": S(o.chains), "waypoints": [], "basicBeatmapEvents": lights.get('events', []),
            "colorBoostBeatmapEvents": lights.get('boost', []), "lightColorEventBoxGroups": [], "lightRotationEventBoxGroups": [],
            "lightTranslationEventBoxGroups": [], "basicEventTypesWithKeywords": {"d": []}, "useNormalEventsAsCompatibleEvents": True}
