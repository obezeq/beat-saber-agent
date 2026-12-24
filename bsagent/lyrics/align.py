"""Transcripts -> work/<slug>/words.json (seconds, bar, beat, agreement) and a per-bar listing. Full lyrics stay in work/, never in the repository."""
from ..project import read, dump
import difflib, glob, re, statistics, unicodedata
from ..project import ProjectError
norm = lambda w: re.sub(r"[^\w]", '', ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if unicodedata.category(c) != 'Mn'))

def load(f): return [(w['word'].strip(), float(w['start']), float(w['end'])) for w in read(f)['words'] if norm(w['word'])]

def align(song, quiet=False, attacks=False):
    F = sorted(glob.glob(f'{song.work}/transcripts/*.json'), key=lambda f: ('scribe' not in f, f))
    if not F: raise ProjectError(f'no transcripts: python -m bsagent transcribe {song.slug}')
    A = load(F[0]); ok = set()
    for f in F[1:]:
        B = load(f); m = {}
        for a, b, n in difflib.SequenceMatcher(None, [norm(w[0]) for w in A], [norm(w[0]) for w in B], autojunk=False).get_matching_blocks(): m.update({a + k: b + k for k in range(n)})
        ok |= set(m); d = sorted(abs(A[i][1] - B[j][1]) for i, j in m.items())
        if d: print(f'{len(m)}/{len(A)} words agree with {f.rsplit("/", 1)[1]}; start times differ {1000 * statistics.median(d):.0f} ms (median), {1000 * d[int(.9 * len(d))]:.0f} ms (p90)')
    per = 60 / song.bpm; out = []; cur = None; line = ''
    hits = [q for q in read(song.analysis)['raw_onsets']['vocal']] if attacks else []
    for i, (w, t, e) in enumerate(A):
        beat = (t - song.beat0) / per; q = dict(w=w, t=round(t, 3), e=round(e, 3), bar=int(beat // 4), beat=round(beat % 4, 2), ok=i in ok or len(F) == 1); out.append(q)
        if q['bar'] != cur:
            if line and not quiet: print(line)
            line = f"{q['bar']:4d}|"; cur = q['bar']
        line += f" {w}{'' if q['ok'] else '(?)'}@{q['beat']:.1f}" + (f'~{e - t:.1f}s' if e - t > .55 else '') + (' [' + ' '.join(f'{((h - song.beat0) / per) % 4:.2f}' for h, v in hits if t - .12 <= h <= e and v > .2) + ']' if attacks else '')
    if not quiet: print(line)
    dump(f'{song.work}/words.json', out, ensure_ascii=False); print(f'{len(out)} words -> work/{song.slug}/words.json   (word@beat, ~length when held, (?) = engines disagree)'); return out
