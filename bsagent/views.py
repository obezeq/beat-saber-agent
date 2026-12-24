"""Text views for reading a song and a map without ears or headset."""
from .project import read, dump
import os, shutil
from . import touchups
AR = '↑↓←→↖↗↙↘•'

def show(song, b0=None, b1=None):
    """per bar: levels, 16 quarter-beat slots per instrument ('.' none, 1-9 strength) and sung pitch (midi)"""
    t = read(song.analysis)['table']; s0 = t['slot'][0]; last = -(-(t['slot'][-1] + 1) // 16); f = lambda v: '.' if v < 0.1 else str(min(9, int(v * 9 + .5)))
    print('(song bars; time = seconds of the ORIGINAL audio, map time is %.2f s later)' % (song.plan['pad_beats'] * 60 / song.plan['bpm'] - song.plan['beat0']) if song.plan.get('bpm') else '(song bars)')
    print('bar  time   dB(mix voc drm bas oth) | kick             | snare            | hat              | bass             | other            | vocal            | pitch(midi)')
    for b in range(b0 if b0 is not None else 0, b1 if b1 is not None else last):
        i = b * 16 - s0
        if i < 0 or i >= len(t['slot']): continue
        n = min(16, len(t['slot']) - i)                       # the song may end inside this bar
        db = [sum(t['db_' + k][i:i + n]) / n for k in ('mix', 'vocals', 'drums', 'bass', 'other')]
        rows = ['|'.join(''.join(f(v) for v in t[k][i + q:i + q + 4]) for q in (0, 4, 8, 12)) for k in ('kick', 'snare', 'hat', 'bass', 'other', 'vocal')]
        print('%3d %6.2f %s | ' % (b, t['time'][i], ' '.join('%4d' % d for d in db)) + ' | '.join(rows) + ' | ' + ' '.join('--' if p is None else '%d' % round(p) for p in t['vocal_midi'][i:i + 16:2]))

def view(song, diff, a=0, z=1e9, where=None):
    """notes as text, MAP beats: left hand | right hand, 'lane row arrow'"""
    m = song.diff(diff, where); by = {}; last = None
    for n in m['colorNotes']: by.setdefault(n['b'], []).append(n)
    for b in sorted(by):
        if not a <= b < z: continue
        if last is None or int(b // 4) != int(last // 4): print('-- map bar %d (t=%.1fs)' % (b // 4, b * 60 / song.bpm))
        c = {0: '', 1: ''}
        for n in by[b]: c[n['c']] += '%d%d%s ' % (n['x'], n['y'], AR[n['d']])
        hold = [a_ for a_ in m['sliders'] if abs(a_['b'] - b) < 1e-3]
        print('  %7.2f  %-12s| %-12s%s' % (b, c[0], c[1], ' '.join(f"~{'LR'[h['c']]}->{h['tb']:g}" for h in hold))); last = b

def trial(song, diff, edits, out=None):
    """try hand edits on a copy of the packaged map: new rule violations, gesture coverage"""
    from .checks import lyrics, rules
    out = out or f'{song.work}/trial'; shutil.copytree(song.map_dir, out, dirs_exist_ok=True); m = song.diff(diff); before = set(rules.problems(m, song.bpm, diff))
    n = touchups.apply(m, [tuple(e) for e in read(edits)]); dump(f'{out}/{diff}Standard.dat', m, separators=(',', ':')); after = set(rules.problems(m, song.bpm, diff))
    print(f'{n} edits fit; new problems: {sorted(after - before, key=lambda e: e[1]) or "none"}; solved: {len(before - after)}'); lyrics.report(song, out, only=(diff,)); print(f'see it with: python -m bsagent view {song.slug} {diff} --trial {os.path.relpath(out)}')

def where(song, moment, diffs=()):
    """a second the player reports (62, 1:02, in map time) -> map beat, song bar, section, words and notes around it"""
    t = sum(float(x) * 60 ** i for i, x in enumerate(reversed(moment.split(':')))); k0 = song.plan['pad_beats']; b = t * song.bpm / 60; q = b - k0; bar = int(q // 4)
    sec = next((s['name'] for s in song.plan['sections'] if s['start_bar'] <= bar < s['end_bar']), 'outside the sections')
    print(f'{t:.1f} s in the game = map beat {b:.1f} = song beat {q:.1f} = song bar {bar}, beat {q % 4 + 1:.1f} | section: {sec} | original audio: {t - k0 * 60 / song.bpm + song.beat0:.1f} s'); w = f'{song.work}/words.json'
    if os.path.exists(w): print('words:', ' '.join(x['w'] for x in read(w) if abs(x['bar'] * 4 + x['beat'] - q) <= 4))
    print('gestures:', [c for c in song.plan['lyrics'].get('cues', []) if abs(c[0] - q) <= 4] or 'none')
    for d in diffs: print(f'--- {d}'); view(song, d, b - 4, b + 4)
