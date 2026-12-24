"""Our map next to 77 curated human maps: value [p10/p50/p90] or value [human share]."""
from ..project import read
import os
from ..project import DATA

def report(song, where=None):
    out = where or song.map_dir; per = 60000 / song.bpm; D = read(os.path.join(DATA, 'corpus_stats.json'))['difficulties']
    for d in ('Easy', 'Normal', 'Hard', 'Expert', 'ExpertPlus'):
        m = read(f'{out}/{d}Standard.dat'); N = m['colorNotes']; n = len(N); H = D[d]['histograms']; M = D[d]['metrics']
        by = {}
        for q in N: by.setdefault(q['b'], {}).setdefault(q['c'], []).append(q)
        T = sorted(by); span = (T[-1] - T[0]) * per / 1000; dbl = [b for b in T if len(by[b]) == 2]
        up, dn = (0, 4, 5), (1, 6, 7); sc = sum((by[b][0][0]['d'] in up and by[b][1][0]['d'] in dn) or (by[b][0][0]['d'] in dn and by[b][1][0]['d'] in up) for b in dbl)
        gp = []; last = {}
        for b in T:
            for c in by[b]:
                if c in last: gp.append((b - last[c]) * per)
                last[c] = b
        gp.sort(); mir = lambda q: (3 - q['x'], q['y']) if q['c'] == 0 else (q['x'], q['y'])
        g = {}; dr = {}; MD = {2: 3, 3: 2, 4: 5, 5: 4, 6: 7, 7: 6}
        for q in N:
            g[mir(q)] = g.get(mir(q), 0) + 1; k = q['d'] if q['c'] else MD.get(q['d'], q['d']); dr[k] = dr.get(k, 0) + 1
        w = lambda T0, L: max(sum(1 for q in N if t <= q['b'] * per / 1000 < t + L) for t in [x * .5 for x in range(int(T0))]) / L
        pct = lambda k: '%s/%s/%s' % tuple(round(M[k][q], 2) for q in ('p10', 'p50', 'p90'))
        print(f"== {d}: nps {n / span:.2f} [{pct('nps_overall')}] peak4s {w(480, 4):.1f} [{pct('peak_nps_4s')}] doubles {len(dbl) / len(T):.2f} [{pct('double_event_share')}] scissor {sc / max(1, len(dbl)):.2f} [{H['double_type'].get('opposed_vertical(scissor)', 0):.2f}] hand-gap p5 {gp[len(gp) // 20]:.0f} min {gp[0]:.0f} [{pct('same_hand_gap_ms_p5')}] walls/min {len(m['obstacles']) / span * 60:.0f} R share {sum(q['c'] for q in N) / n:.2f}")
        print('   grid(rf) ', ' '.join(f"{x},{y}:{g.get((x, y), 0) / n:.2f}[{H['note_grid_R'].get(f'{x},{y}', 0):.2f}]" for y in range(3) for x in range(4)))
        print('   dir(rf)  ', ' '.join(f"{('U', 'D', 'L', 'R', 'UL', 'UR', 'DL', 'DR', 'dot')[k]}:{dr.get(k, 0) / n:.2f}[{H['note_dir_R'].get(str(k), 0):.2f}]" for k in range(9)))
