"""Hand edits on finished notes. songs/<slug>/touchups.py holds
  EDITS = {'Expert': [(map beat, hit before, hit after), ...]}      ARCS = {'Easy': [(head beat, tail beat, 'L' | 'R' | 'LR'), ...]}
A hit lists ALL notes of that beat: 'L01d R30d+31d' = hand, lane + row, cut (u d l r ul ur dl dr); '+' adds a stacked cube with the same cut; '' = no note.
An edit whose "before" no longer matches stops the packaging: hand edits never apply blindly to regenerated notes."""
from .project import ProjectError
D = dict(u=0, d=1, l=2, r=3, ul=4, ur=5, dl=6, dr=7); V = {0: (0, 1), 1: (0, -1), 2: (-1, 0), 3: (1, 0), 4: (-1, 1), 5: (1, 1), 6: (-1, -1), 7: (1, -1)}
near = lambda a, b: abs(a - b) < 1e-3
class Mismatch(ProjectError): pass

def parse(t): return [(int(w[0] == 'R'), int(p[0]), int(p[1]), D[p[2:]]) for w in t.split() for p in w[1:].split('+')]
def text(notes):
    N = {v: k for k, v in D.items()}; H = {}
    for q in sorted(notes, key=lambda q: (q['c'], q['x'], q['y'])): H.setdefault('LR'[q['c']], []).append(f"{q['x']}{q['y']}{N.get(q['d'], '?')}")
    return ' '.join(h + '+'.join(v) for h, v in H.items())

def settle(m):
    """arcs follow their notes (leave from the last cube of a stack, arrive at the first); walls never touch a note"""
    out = []
    for a in m['sliders']:
        H, Z = ([q for q in m['colorNotes'] if q['c'] == a['c'] and near(q['b'], t)] for t in (a['b'], a['tb']))
        if not H or not Z: continue
        k = lambda q: q['x'] * V[q['d']][0] + q['y'] * V[q['d']][1]; h, z = max(H, key=k), min(Z, key=k)
        a.update(x=h['x'], y=h['y'], d=h['d'], tx=z['x'], ty=z['y'], tc=z['d']); out.append(a)
    m['sliders'] = out
    hit = lambda w: any(w['b'] - 0.06 <= q['b'] <= w['b'] + w['d'] + 0.06 and w['x'] <= q['x'] < w['x'] + w['w'] and (w['y'] == 0 or q['y'] >= 1) for q in m['colorNotes'])
    m['obstacles'] = [w for w in m['obstacles'] if not hit(w)]
    S = lambda L: sorted(L, key=lambda q: (q['b'], q['c'], q['x'], q['y'])); m['colorNotes'] = S(m['colorNotes']); m['sliders'] = S(m['sliders'])

def apply(m, edits, arcs=()):
    for b, was, now in edits:
        cur = [q for q in m['colorNotes'] if near(q['b'], b)]
        if sorted((q['c'], q['x'], q['y'], q['d']) for q in cur) != sorted(parse(was)): raise Mismatch(f'beat {b}: the edit expects {was!r} but the map has {text(cur)!r}')
        m['colorNotes'] = [q for q in m['colorNotes'] if not near(q['b'], b)] + [dict(b=float(b), x=x, y=y, c=c, d=d, a=0) for c, x, y, d in parse(now)]; settle(m)
    for h, t, hands in arcs:
        for c in (0, 1):
            if 'LR'[c] not in hands: continue
            H, Z = ([q for q in m['colorNotes'] if q['c'] == c and near(q['b'], b)] for b in (h, t)); mid = any(q['c'] == c and h + 1e-3 < q['b'] < t - 1e-3 for q in m['colorNotes'])
            if not H or not Z or mid: raise Mismatch(f'trail {h}-{t} {"LR"[c]}: needs a note of that hand at both ends and none between')
            if any(a['c'] == c and near(a['b'], h) for a in m['sliders']): continue
            a, z = H[-1], Z[0]; m['sliders'].append(dict(b=float(h), x=a['x'], y=a['y'], c=c, d=a['d'], mu=1.0, tb=float(t), tx=z['x'], ty=z['y'], tc=z['d'], tmu=1.0, m=0))
    m['sliders'].sort(key=lambda q: (q['b'], q['c'])); return len(edits)
