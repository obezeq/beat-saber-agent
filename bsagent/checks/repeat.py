"""Bar reuse. Human medians Easy..Expert+: exact 54/37/30/25/18 %, copy or mirror 73/61/53/44/38 %, rhythm reused 96/91/86/85/83 %."""
from ..project import read
import collections
MD = [0, 1, 3, 2, 5, 4, 7, 6, 8]

def report(song, where=None):
    out = where or song.map_dir
    for d in ('Easy', 'Normal', 'Hard', 'Expert', 'ExpertPlus'):
        m = read(f'{out}/{d}Standard.dat'); B = collections.defaultdict(list)
        for q in m['colorNotes']: B[int(q['b'] // 4)].append((round(q['b'] % 4, 2), q['x'], q['y'], q['c'], q['d']))
        k = {b: tuple(sorted(v)) for b, v in B.items()}; mi = {b: tuple(sorted((t, 3 - x, y, 1 - c, MD[z]) for t, x, y, c, z in v)) for b, v in B.items()}
        r = {b: tuple(sorted({n[0] for n in v})) for b, v in B.items()}; c = collections.Counter(k.values()); cr = collections.Counter(r.values()); n = len(k)
        near = 0
        for b in k:                                   # >= 70 % of the notes shared with some other bar (or its mirror)
            near += any(len(set(k[b]) & set(q[o])) >= 0.7 * max(len(k[b]), len(q[o])) for q in (k, mi) for o in k if o != b)
        print(f"{d:10s} exact {sum(c[v] > 1 for v in k.values()) / n:.2f} copy|mirror {sum(c[k[b]] > 1 or c.get(mi[b], 0) > 0 for b in k) / n:.2f} near(70%) {near / n:.2f} rhythm reused {sum(cr[v] > 1 for v in r.values()) / n:.2f} twice in a row {sum(1 for b in k if k.get(b + 1) == k[b] and len(k[b]) > 1)}")
