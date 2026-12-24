"""Choreography JSON (written by you or by parallel agents, schema in skill choreograph-lyrics) -> songs/<slug>/lyrics.py"""
from ..project import read
from ..engine.poses import POSES
from ..project import ProjectError
SHAPES = ('flat', 'rising', 'falling', 'wave'); LIGHTS = ('dark', 'sparkle', 'burst', 'glow_up', 'glow_down', 'electric', 'sweep', 'hold', 'left', 'right', 'door')

def write(song, path):
    r = read(path); get = lambda k: (r.get('gestures', r) if k == 'cues' else r.get(k, r)) ; q = lambda b: round(float(b) * 4) / 4
    pick = lambda box, k: box.get(k) if isinstance(box, dict) else box
    cues, holds, lights = pick(get('cues'), 'cues'), pick(get('holds'), 'holds'), pick(get('lights'), 'lights'); bad = []; old = song.plan['lyrics']; F = dict(cues=('b', 'word', 'pose', 'hit', 'strength'), holds=('b', 'end', 'word', 'shape', 'weight'), lights=('b', 'dur', 'kind', 'word'))
    keep = [k for k, v in (('cues', cues), ('holds', holds), ('lights', lights)) if v is None]; cues, holds, lights = (v if v is not None else [dict(zip(F[k], t)) for t in old.get(k, [])] for k, v in (('cues', cues), ('holds', holds), ('lights', lights)))
    if len(keep) == 3: raise ProjectError('the file has none of the blocks gestures, holds, lights')
    if keep: print('not in the file, kept as they were:', ', '.join(keep))
    for c in cues: bad += [f"cue {c['b']}: pose {c['pose']}"] if c['pose'] not in POSES or c['hit'] not in ('single', 'double') or c['strength'] not in (1, 2, 3) else []
    for h in holds: bad += [f"hold {h['b']}: {h}"] if h['shape'] not in SHAPES or h['end'] <= h['b'] or h['weight'] not in (1, 2, 3) else []
    for l in lights: bad += [f"light {l['b']}: {l['kind']}"] if l['kind'] not in LIGHTS or l['dur'] <= 0 else []
    if bad: raise ProjectError('invalid choreography: ' + '; '.join(bad[:8]))
    word = lambda w: ' '.join(str(w).split()[:3])[:24]                    # key words only: lyrics are copyrighted
    C = sorted({q(c['b']): (q(c['b']), word(c['word']), c['pose'], c['hit'], c['strength']) for c in cues}.values()); H = sorted({q(h['b']): (q(h['b']), q(h['end']), word(h['word']), h['shape'], h['weight']) for h in holds}.values())
    L = sorted((q(l['b']), q(l['dur']), l['kind'], word(l['word'])) for l in lights); D = [(b, min(n, 1.5)) for b, n, kind, _ in L if kind == 'door']
    with open(f'{song.dir}/lyrics.py', 'w') as f:
        f.write('"""What the words ask for (SONG beats, key words only).\ncues: beat, word, pose, hit, strength (3 = every difficulty, 2 = Normal and up, 1 = Expert and up)\nholds: beat, end, word, shape, weight | lights: beat, beats, kind, word | doors: beat, beats"""\nLYRICS = dict(\n')
        for n, v in (('cues', C), ('holds', H), ('lights', L), ('doors', D)): f.write(f' {n}=[\n' + ''.join(f'  {x!r},\n' for x in v) + ' ],\n')
        f.write(')\n')
    print(f'songs/{song.slug}/lyrics.py: {len(C)} gestures, {len(H)} held notes, {len(L)} lights, {len(D)} doors')
