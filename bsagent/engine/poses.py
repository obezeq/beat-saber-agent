"""Body gestures for lyric cues. Each pose = acceptable (x, y, cut) per hand, best first, absolute coordinates.
The engine treats them as strong wishes: parity, vision and saber paths always win."""
import math
from .geom import DIRV, mir
M = lambda R: dict(R=R, L=[mir(*q) for q in R])                 # symmetric pose, written for the right hand
POSES = {
    'shrug': M([(3, 1, 5), (3, 2, 5), (3, 1, 0)]),              # "why?": palms up, outwards
    'open': M([(3, 1, 3), (3, 1, 5), (3, 1, 7), (3, 0, 7), (3, 0, 3)]),               # come in / wide / wonder
    'together': M([(2, 0, 1), (2, 0, 0), (2, 2, 0)]),           # kiss, with you, stay
    'slam': M([(2, 0, 1), (3, 0, 1)]),                          # all in
    'fly': M([(2, 2, 0), (3, 2, 0), (3, 2, 5), (3, 1, 0)]),     # levitate, through the air
    'apart': M([(3, 0, 1), (3, 0, 7), (3, 1, 7), (3, 1, 5)]),   # lose each other
    'sway_left': dict(L=[(0, 1, 6), (0, 0, 6), (0, 1, 4), (0, 2, 4)], R=[(1, 0, 6), (1, 0, 1), (1, 2, 4), (1, 2, 0)]),
    'sway_right': dict(L=[(2, 0, 7), (2, 0, 1), (2, 2, 5), (2, 2, 0)], R=[(3, 1, 7), (3, 0, 7), (3, 1, 5), (3, 2, 5)]),
    'doubt': M([(3, 1, 0), (3, 1, 5), (2, 0, 1), (3, 0, 1)]),   # one hand says yes, the other no
    'rise': M([(2, 2, 0), (3, 2, 5), (3, 2, 0), (3, 1, 5)]),
    'fall': M([(2, 0, 1), (1, 0, 6), (3, 0, 1)]),
    'weave': M([(1, 0, 6), (1, 2, 4), (1, 0, 1), (1, 2, 0)]),   # untangle, swirl
    'reach': M([(3, 1, 3), (3, 1, 5), (3, 0, 7), (3, 1, 0)]),
}
# the same gestures made of two cubes per hand (first cube hit), for the big moments of Expert and Expert+
STACKED = {
    'shrug': M([(2, 0, 5)]), 'open': M([(2, 0, 5)]), 'fly': M([(3, 1, 0), (2, 0, 0)]), 'apart': M([(3, 1, 1)]), 'together': M([(2, 2, 1), (3, 1, 1)]), 'slam': M([(3, 1, 1), (2, 2, 1)]),
}
ANG = {d: math.degrees(math.atan2(v[1], v[0])) for d, v in DIRV.items() if d != 8}
def fit(q, cells, dirs, hand):
    """simplify a target to what the difficulty allows (beginners: straight cuts, no top row)"""
    x, y, d = q; right = q if hand else mir(*q)
    if right[2] not in dirs: d = 0 if DIRV[d][1] > 0 else 1 if DIRV[d][1] < 0 else d
    if (x, y) not in cells: y = 1 if x in (0, 3) and y == 2 else 0
    return x, y, d
def targets(pose, cells, dirs, stacked=False):
    P = STACKED[pose] if stacked else POSES[pose]; return {h: list(dict.fromkeys(fit(q, cells, dirs, h) for q in P['LR'[h]])) for h in (0, 1)}
def distance(tg, x, y, d):
    """0 = exactly the best shape; grows with cells and degrees away"""
    best = 9.0
    for i, (a, b, z) in enumerate(tg):
        g = abs(ANG[z] - ANG[d]) % 360; g = min(g, 360 - g)
        best = min(best, 0.15 * i + 0.6 * (abs(a - x) + abs(b - y)) + 1.2 * g / 45)
    return best
