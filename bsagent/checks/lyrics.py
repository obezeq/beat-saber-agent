"""Does the map tell the lyrics? Gesture words on a note / in the right shape, held notes with a trail, complete song."""
from ..project import read
import subprocess
from ..engine import poses
from ..engine.config import DIFFS
from ..engine.rhythm import load_back, lyric_events

def report(song, where=None, only=None):
    d = where or song.map_dir; plan = song.plan; audio = song.audio; k0 = plan['pad_beats']; info = read(d + '/Info.dat'); ms = 60000 / song.bpm; must = {int(round(b * 4)) for b in plan.get('accents', [])}
    dur = lambda f: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
    a, b = dur(audio), dur(d + '/song.egg'); print(f"{info['_songName']}: original {a:.2f}s, map audio {b:.2f}s ({b - a:+.2f}s of lead-in) -> {'COMPLETE' if b >= a - 0.05 else 'ENDS EARLY (map_end in song.py)' if 'map_end' in plan else 'CUT!'}")
    off = lambda s: next((x.get('offset', 0.0) for x in plan['sections'] if x['start_bar'] * 16 <= s < x['end_bar'] * 16), 0.0)
    lv = lambda df: dict(Easy=3, Normal=2, Hard=2, Expert=1, ExpertPlus=1)[df]
    for df in only or ('Easy', 'Normal', 'Hard', 'Expert', 'ExpertPlus'):
        m = read(f'{d}/{df}Standard.dat'); cfg = DIFFS[df]; C, H = lyric_events(plan, df, cfg, ms / 4, must); by = {}
        for n in m['colorNotes']: by.setdefault(round(n['b'] - k0, 2), {}).setdefault(n['c'], n)
        at = lambda s: by.get(round(s / 4 + off(s), 2), {}); hit = shape = two = 0; miss = []; W = sum(c[2] == 'double' for c in C.values())
        group = {}
        for s, (word, pose, h, st) in C.items():
            N = at(s); hit += bool(N); tg = poses.targets(pose, set(cfg['cells']), set(cfg['dirs'])); st = poses.targets(pose, set(cfg['cells']), set(cfg['dirs']), True) if pose in poses.STACKED else None; two += h == 'double' and len(N) == 2
            q = max((poses.distance(tg[c], n['x'], n['y'], n['d']) for c, n in N.items()), default=9)
            if st: q = min(q, max((poses.distance(st[c], n['x'], n['y'], n['d']) for c, n in N.items()), default=9))
            if pose == 'doubt' and df == 'Easy': q = 0
            if pose == 'doubt' and len(N) == 2 and df != 'Easy': q = 0 if len({n['d'] in (0, 4, 5) for n in N.values()}) == 2 else 3
            lost = h == 'double' and len(N) == 1; shape += q <= 1.9 and not lost; miss += [f"{word}@{s / 4:g}:{pose}{' (one hand)' if lost else ''}"] if q > 1.9 or lost else []; group.setdefault((word.lower(), pose, h), []).append((s, N))
        arcs = {}
        for a in m['sliders']: arcs.setdefault(round(a['b'] - k0, 2), []).append(a['tb'] - a['b'])
        ok = [max(arcs.get(round(s / 4 + off(s), 2), [0])) >= (z - s) / 4 - 0.51 for s, (z, _, _) in H.items()]; last = max(n['b'] for n in m['colorNotes']) * ms / 1000
        print(f"{df:10s} gestures {len(C):3d} of {sum(c[4] >= lv(df) for c in plan.get('lyrics', {}).get('cues', [])):3d} asked: on a note {hit / max(1, len(C)):.0%}, right shape {shape / max(1, len(C)):.0%}, two-hand kept {two}/{W} | held notes {len(H):3d}: with trail {sum(ok) / max(1, len(ok)):.0%} | first {min(n['b'] for n in m['colorNotes']) * ms / 1000:.1f}s last {last:.1f}s | misses {miss[:20]}{' ...' if len(miss) > 20 else ''}")
        up = lambda N: ''.join('u' if N[c]['d'] in (0, 4, 5) else 'd' if N[c]['d'] in (1, 6, 7) else '-' for c in sorted(N)); H3 = [(w, p, v) for (w, p, h), v in group.items() if len(v) >= 2 and h == 'double']
        for w, p, v in sorted(H3, key=lambda t: -len(t[2]))[:2]:       # repeated words must feel the same every time
            kinds = [up(N) for _, N in v]; best = max(set(kinds), key=kinds.count); back = load_back(plan, df, cfg, ms / 4); loaded = f", loaded with both hands down {sum(up(at(s - back)) == 'dd' for s, _ in v)}/{len(v)}" if p == 'shrug' else ''
            print(f'             repeated "{w}" ({p}): same hands {kinds.count(best)}/{len(v)}{loaded}')
