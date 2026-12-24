"""Musical decisions (numpy) -> events.json, then the pattern engine (pure Python, meant for PyPy), one process per difficulty."""
from .project import read, dump
import json, os, subprocess, sys, time
from . import DIFFICULTIES
from .project import DATA, ROOT, Song, pypy
MODEL = os.path.join(DATA, 'pattern_model.json')

def decide(song):
    """which moments become notes (top-down: easier maps are subsets of harder ones) + the light show"""
    from .engine import lights, rhythm
    from .engine.config import DIFFS
    music = rhythm.Song(song.analysis, song.plan); upper = None; E = {}; plain = lambda o: json.loads(json.dumps(o, default=lambda q: q.item()))
    if abs(music.bpm - song.bpm) > 1e-9 or abs(music.beat0 - song.beat0) > 1e-9: raise SystemExit('bpm/beat0 in song.py differ from analysis.json: run `python -m bsagent analyze <slug> --step table` again')
    for d in reversed(DIFFICULTIES): evs = rhythm.build(music, d, DIFFS[d], upper); upper = {e['s'] for e in evs}; E[d] = plain(evs)
    return dict(bpm=music.bpm, events=E, lights=plain(lights.make(music, song.plan, song.plan['pad_beats'])))

def prepare(song): os.makedirs(song.built, exist_ok=True); dump(f'{song.built}/events.json', decide(song))

def place(song, d):
    from .engine import emit, search
    from .engine.config import DIFFS
    plan = song.plan; q = read(f'{song.built}/events.json'); evs = q['events'][d]; k0 = plan['pad_beats']; cfg = DIFFS[d]; t0 = time.time()
    for e in evs: e['motif'] = tuple(e['motif']); e['chunk'] = tuple(e['chunk'])
    music = type('S', (), dict(ms=60000 / q['bpm'], bpm=q['bpm'])); model = search.Model(MODEL, d, cfg['cells'], cfg['dirs'])
    en = search.Engine(cfg, model, music.bpm, blocked=emit.reservations(plan, d), seed=plan['seed'] * 100 + cfg['rank']); pls = en.run(evs)
    kp = [i for i, p in enumerate(pls) if p]; evs = [evs[i] for i in kp]; pls = [pls[i] for i in kp]
    o = emit.expand(evs, pls, cfg, k0, music, plan, d); emit.walls(o, plan, cfg, k0, music, d)
    dump(f'{song.built}/{d}Standard.dat', emit.beatmap(o, q['lights'], music.bpm), separators=(',', ':'))
    n = len(o.notes); t = (o.notes[-1]['b'] - o.notes[0]['b']) * music.ms / 1000
    print(f"{d:10s} notes={n:4d} nps={n / t:.2f} doubles={sum(len(p) == 2 for p in pls) / len(evs):.2f} trails={len(o.arcs)} walls={len(o.walls)} fixes={en.fixes} {time.time() - t0:.0f}s", flush=True)

def lights_now(song):
    """the light show of the current plan, and whether the built notes still belong to that plan"""
    old = read(f'{song.built}/events.json'); new = decide(song); return new['lights'], old['events'] == new['events']

def build(song, diffs=None, jobs=None):
    prepare(song); jobs = jobs or max(1, (os.cpu_count() or 4) // 2); todo = [d for d in reversed(DIFFICULTIES) if not diffs or d in diffs]; run = []; bad = []
    while todo or run:
        while todo and len(run) < jobs: d = todo.pop(0); run.append((d, subprocess.Popen([pypy(), '-m', 'bsagent.build', song.slug, d], cwd=ROOT)))
        for q in list(run):
            if q[1].poll() is not None: run.remove(q); bad += [q[0]] if q[1].returncode else []
        time.sleep(0.2)
    if bad: raise SystemExit(f'pattern engine failed on: {", ".join(bad)}')

if __name__ == '__main__': place(Song(sys.argv[1]), sys.argv[2])
