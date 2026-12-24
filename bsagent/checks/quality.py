"""Playing-experience metrics: accents (W two-hand stacks, D two-hand, s single, - missing), emphasis, claps, holes, crossings."""
from ..project import read
import numpy as np
from ..engine import rhythm as Rh

def report(song, where=None):
    out = where or song.map_dir; plan = song.plan; k0 = plan['pad_beats']; song = Rh.Song(song.analysis, plan); per = song.ms / 1000
    R = [Rh.raw(song, s) for s in plan['sections']]; up = (0, 4, 5)
    for d in ('Easy', 'Normal', 'Hard', 'Expert', 'ExpertPlus'):
        m = read(f'{out}/{d}Standard.dat'); by = {}
        for n in m['colorNotes']: by.setdefault(int(round((n['b'] - k0) * 4)), []).append(n)
        T = sorted(by); two = {s for s in T if len({n['c'] for n in by[s]}) == 2}; stack = {s for s in T if max(sum(n['c'] == c for n in by[s]) for c in (0, 1)) > 1}
        acc = ''.join('W' if int(b * 4) in two and int(b * 4) in stack else 'D' if int(b * 4) in two else 's' if int(b * 4) in by else '-' for b in plan.get('accents', []))
        share = {}; cov = [0, 0]; gaps = []; rows = []
        for sec, r in zip(plan['sections'], R):
            s0, n = r['s0'], r['n']; q = [s for s in T if s0 <= s < s0 + n]; k = 'loud' if sec['energy'] >= .8 else 'quiet' if sec['energy'] < .5 else 'mid'
            share.setdefault(k, [0, 0]); share[k][0] += len(two & set(q)); share[k][1] += len(q)
            if sec['energy'] >= .6: bb = [s0 + i for i in range(n) if (s0 + i) % 16 in (4, 12) and r['N']['snare'][i] > .5]; cov[0] += sum(s in by for s in bb); cov[1] += len(bb)
            if sec['energy'] >= .5: gaps += [((b - a) * per / 4, a / 16) for a, b in zip(q, q[1:])]
            rows.append(f"{sec['name'][:10]}:{sum(len(by[s]) for s in q) / (n * per / 4):.1f}")
        count = {}
        for x in plan['sections']: count[x['motif']] = count.get(x['motif'], 0) + x['end_bar'] - x['start_bar']
        many = [x['motif'] for x in plan['sections']]; motif = 'chorus' if 'chorus' in count else max(count, key=lambda q: (many.count(q) > 1, count[q]))
        ch = [x for x in plan['sections'] if x['motif'] == motif]; mb = ch[0]['motif_bars']; J = []
        sets = [{(s - x['start_bar'] * 16 + x.get('phase', 0) * 16) % (mb * 16) for s in T if x['start_bar'] * 16 <= s < x['end_bar'] * 16} for x in ch]
        for i in range(len(sets)):
            for j in range(i): lo = max(ch[i].get('phase', 0), ch[j].get('phase', 0)) * 16; hi = min((x['end_bar'] - x['start_bar'] + x.get('phase', 0)) * 16 for x in (ch[i], ch[j])); a, b = ({v for v in sets[t] if lo <= v < hi} for t in (i, j)); J.append(len(a & b) / max(1, len(a | b)))
        cross = 0; last = {}
        for s in T:
            for n in by[s]:
                o = last.get(1 - n['c'])
                if o and (s - o[0]) * per / 4 < 1.7 and ((n['x'] < o[1]) if n['c'] else (n['x'] > o[1])): cross += 1
            for n in by[s]: last[n['c']] = (s, n['x'])
        db = [s for s in T if s % 16 == 0]; run = best = 0
        for c in (0, 1):
            run = 0
            for s in T:
                for n in [n for n in by[s] if n['c'] == c][:1]:
                    inw = n['d'] in ((7, 4) if c else (6, 5)); run = run + 1 if inw else 0; best = max(best, run)
        g = max(gaps) if gaps else (0, 0); f = lambda k: '%.0f%%' % (100 * share[k][0] / max(1, share[k][1])) if k in share else '-'
        print(f"{d:10s} accents {acc} | doubles loud {f('loud')} mid {f('mid')} quiet {f('quiet')} | claps covered {cov[0] / max(1, cov[1]):.0%} | chorus rhythm overlap {np.mean(J or [1]):.2f} | longest loud gap {g[0]:.1f}s @bar {g[1]:.1f} | crossed {cross} | downbeat up-cuts {sum(any(n['d'] in up for n in by[s]) for s in db)}/{len(db)} | stacks {len(stack)} | tilted run {best}")
        print('           ' + ' '.join(rows))
