"""check <slug>: every validator in parallel, printed in a fixed order."""
import io, os, subprocess
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from ..project import ROOT, Song
OWN = ('sync', 'lyrics', 'quality', 'rules', 'repeat', 'compare')

def one(a):
    import importlib
    slug, name, where = a; b = io.StringIO()
    bad = False
    with redirect_stdout(b):
        try: importlib.import_module(f'bsagent.checks.{name}').report(Song(slug), where)
        except Exception as x: bad = True; print(f'FAILED: {type(x).__name__}: {x}')
    return b.getvalue(), bad

def check(song, names=None, where=None, external=True):
    names = names or OWN; print(song.map_dir if not where else where); p = None
    if external and not where:
        sh = os.path.join(ROOT, 'scripts', 'check-map.sh')
        if os.path.exists(os.path.join(ROOT, '.toolchain', 'validators')): p = subprocess.Popen(['bash', sh, song.map_zip], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        else: print('external validators not installed (scripts/setup.sh --validators): BeatSaver acceptance NOT checked')
    failed = []
    with ProcessPoolExecutor(3) as ex:
        for n, (t, bad) in zip(names, ex.map(one, [(song.slug, n, where) for n in names])): print(f'\n===== {n}'); print(t.rstrip()); failed += [n] if bad else []
    if p: out, _ = p.communicate(timeout=300); print('\n===== external validators'); print('\n'.join(l for l in out.splitlines() if l.strip() and ': lights' not in l))
    if failed: print('\nNOT CHECKED, these blocks crashed:', ', '.join(failed))
    return 1 if failed else p.returncode if p else 0
