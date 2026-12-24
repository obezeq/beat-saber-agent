"""Hard rules a map must never break (parity, handclaps, saber paths, vision blocks, walls, hand speed). Source: docs/mapping-craft.md section 8."""
import collections
import math
# note = (beat, x, y, color, dir); color 0=red/left 1=blue/right; dir 0U 1D 2L 3R 4UL 5UR 6DL 7DR 8dot
VEC = {0:(0,1),1:(0,-1),2:(-1,0),3:(1,0),4:(-1,1),5:(1,1),6:(-1,-1),7:(1,-1)}
ANG = {d: math.degrees(math.atan2(v[1], v[0])) % 360 for d, v in VEC.items()}   # 0=right, 90=up, CCW
MIRROR_DIR = {0:0,1:1,2:3,3:2,4:5,5:4,6:7,7:6,8:8}
def adiff(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)
def strain(d, color, forehand):     # degrees from the natural cut direction of that parity (0 best, 157.5 worst)
    a = ANG[MIRROR_DIR[d] if color == 0 else d]      # evaluate everything as a right hand
    return adiff(a, 247.5 if forehand else 67.5)
def rotation(d_prev, d_cur):        # wrist rotation between consecutive swings of one hand when parity alternates
    return adiff(ANG[d_prev] + 180, ANG[d_cur])
def points_at(n, m, tol):           # does n's cut vector point at the cell of m (within tol degrees)?
    a = math.degrees(math.atan2(m[2] - n[2], m[1] - n[1]))
    return adiff(ANG[n[4]], a) <= tol
def dist(n, m): return math.hypot(n[1] - m[1], n[2] - m[2])
def handclap(a, b):                 # a,b: opposite colours, same beat, both arrows
    if 8 in (a[4], b[4]): return False
    D = dist(a, b); P = lambda t: points_at(a, b, t) and points_at(b, a, t)
    A = lambda t: not points_at(a, b, t) and not points_at(b, a, t)
    return (D <= 1 and P(45)) or (D <= 1.5 and P(30)) or (D <= 2 and P(15)) or (D <= 1 and A(134.999)) or (D <= 1.5 and A(159.999))
def preswing_blocked(a, b):         # opposite-colour note (or bomb) b sits in the approach path of arrow a, same beat
    return a[4] != 8 and dist(a, b) <= 2 and not points_at(a, b, 150)
def swings(notes, spb, gap=0.07):   # same-colour notes -> list of swings (stack/slider = one swing)
    out = []
    for n in sorted(notes):
        s = out[-1] if out else None
        if s and (n[0] - s[-1][0]) * spb <= gap and not any(m[1:3] == n[1:3] for m in s): s.append(n)
        else: out.append([n])
    return out
VB_MS = {'Easy':1200,'Normal':1000,'Hard':750,'Expert':625,'ExpertPlus':500}
VB_MIN = {'Easy':25,'Normal':50,'Hard':80,'Expert':100,'ExpertPlus':100}
# [min same-hand gap ms for rotation 0/45, for rotation 90, for a reset (135/180, i.e. same parity again)]
GAP_MS = {'Easy':(480,700,900),'Normal':(430,500,800),'Hard':(225,400,600),'Expert':(210,300,500),'ExpertPlus':(155,260,430)}
def validate(notes, bpm, level, bombs=(), walls=(), njs=None):
    spb = 60 / bpm; E = []
    g0, g90, gr = GAP_MS[level]
    for c in (0, 1):
        S = swings([n for n in notes if n[3] == c], spb); fore = None; prev = None
        for i, s in enumerate(S):
            ds = [n[4] for n in s if n[4] != 8]
            for d in ds[1:]:
                if adiff(ANG[ds[0]], ANG[d]) > 45: E.append(('multi-note angle >45', s[0]))
            gap = (s[0][0] - S[i-1][-1][0]) * spb * 1000 if i else None
            if gap is not None and gap < g0 - .5: E.append(('hand too fast %d ms' % gap, s[0]))
            if not ds: fore = None if fore is None else not fore; prev = None; continue
            nat = strain(ds[0], c, True) <= strain(ds[0], c, False)
            if fore is None or prev is None: fore = nat
            else:
                r = rotation(prev, ds[0]); bomb = any(S[i-1][-1][0] < b[0] < s[0][0] for b in bombs)
                if r > 90 or strain(ds[0], c, not fore) > 113:      # same parity again, or it would be cut palm-up
                    fore = nat
                    if gap < gr - .5: E.append(('reset too fast %d ms' % gap, s[0]))
                    elif level in ('Hard','Expert','ExpertPlus') and not bomb: E.append(('unsignalled reset', s[0]))
                else:
                    fore = not fore
                    if r == 90 and gap < g90 - .5: E.append(('90deg rotation too fast %d ms' % gap, s[0]))
            prev = ds[-1]
    N = sorted(notes)
    for i, a in enumerate(N):
        for b in N[i+1:]:
            if b[0] - a[0] > 1e-3: break
            if a[1:3] == b[1:3]: E.append(('stacked in same cell', a))
            if a[3] != b[3]:
                if handclap(a, b): E.append(('handclap', a))
                if preswing_blocked(a, b) or preswing_blocked(b, a): E.append(('pre-swing blocked', a))
        for b in bombs:
            dt = (b[0] - a[0]) * spb
            if -0.125 <= dt <= 0.075 and a[4] != 8 and dist(a, b) <= 2 and (points_at(a, b, 15) or not points_at(a, b, 164.999)): E.append(('hammer hit', a))
        for (wb, wd, wx, wy, ww, wh) in walls:
            if wb - 1e-3 <= a[0] <= wb + wd + 1e-3 and wx <= a[1] < wx + ww and wy <= a[2] < wy + wh: E.append(('note inside wall', a))
    last = {0: None, 1: None}
    for n in N:                                          # vision: face note (lanes 1/2, row 1) blocks its half
        h = 0 if n[1] < 2 else 1; t = n[0] * spb * 1000
        if last[h] is not None and VB_MIN[level] <= t - last[h] <= VB_MS[level]: E.append(('vision block %d ms' % (t - last[h]), n))
        if n[2] == 1 and n[1] in (1, 2): last[h] = t
    return E

def load(m): return ([(n['b'], n['x'], n['y'], n['c'], n['d']) for n in m['colorNotes']], [(b['b'], b['x'], b['y']) for b in m['bombNotes']], [(w['b'], w['d'], w['x'], w['y'], w['w'], w['h']) for w in m['obstacles']])
def problems(m, bpm, diff):
    N, B, W = load(m); return [(e[0], round(float(e[1][0] if isinstance(e[1], tuple) else e[1]), 2)) for e in validate(N, bpm, diff, B, W)]

def report(song, where=None):
    for d in ('Easy', 'Normal', 'Hard', 'Expert', 'ExpertPlus'):
        E = problems(song.diff(d, where), song.bpm, d); k = collections.Counter(' '.join(w for w in e[0].split() if not w.isdigit()) for e in E); print(f'{d:10s} {len(E)} {dict(k)} {E[:6]}')
