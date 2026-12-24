"""Where things live, and how a song is loaded. Pure standard library: also runs under PyPy."""
import importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'bsagent', 'data'); MAPS = os.path.join(ROOT, 'maps'); TOOLCHAIN = os.path.join(ROOT, '.toolchain')
AUDIO_EXT = ('.mp3', '.flac', '.wav', '.ogg', '.m4a', '.opus')

class ProjectError(Exception): """a problem the user can fix; shown without a traceback"""

def read(path):
    if not os.path.exists(path): raise ProjectError(f'{os.path.relpath(path, ROOT)} does not exist yet. Order of work: analyze, build, package (python -m bsagent -h)')
    with open(path, encoding='utf-8') as f: return json.load(f)
def dump(path, data, **k):
    with open(path, 'w', encoding='utf-8') as f: json.dump(data, f, **k)


def slugs():
    d = os.path.join(ROOT, 'songs'); return sorted(n for n in os.listdir(d) if os.path.exists(f'{d}/{n}/song.py')) if os.path.isdir(d) else []

class Song:
    """songs/<slug>/ holds the decisions, work/<slug>/ the heavy intermediates; git ignores both"""
    def __init__(self, slug):
        self.dir = os.path.join(ROOT, 'songs', slug)
        if not os.path.exists(f'{self.dir}/song.py'): raise ProjectError(f'unknown song {slug!r}. Known: {", ".join(slugs()) or "none"}. Create one with: python -m bsagent new <slug> <audio>')
        self.slug = slug; self.work = os.path.join(ROOT, 'work', slug); os.makedirs(self.work, exist_ok=True)
        self.analysis = f'{self.dir}/analysis.json'; self.built = f'{self.work}/built'; self.stems = f'{self.work}/stems'; self.mix = f'{self.work}/mix.wav'
        self.plan = self._module('song').PLAN; ly = self._module('lyrics')
        self.plan['lyrics'] = ly.LYRICS if ly else {}; self.plan['doors'] = self.plan['lyrics'].get('doors', [])
        t = self._module('touchups'); self.edits, self.arcs = getattr(t, 'EDITS', {}), getattr(t, 'ARCS', {})
    def _module(self, name):
        p = f'{self.dir}/{name}.py'
        if not os.path.exists(p): return None
        s = importlib.util.spec_from_file_location(f'song_{re.sub("[^a-z0-9]", "_", self.slug)}_{name}', p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
    @property
    def audio(self):
        f = [n for n in sorted(os.listdir(self.dir)) if n.lower().startswith('source.') and n.lower().endswith(AUDIO_EXT)]
        if not f: raise ProjectError(f'no audio: put the original file at songs/{self.slug}/source.mp3 (audio is git-ignored)')
        return f'{self.dir}/{f[0]}'
    @property
    def bpm(self): return self._need('bpm')
    @property
    def beat0(self): return self._need('beat0')
    def _need(self, k):
        if self.plan.get(k) is None: raise ProjectError(f'{k} is not set in songs/{self.slug}/song.py (python -m bsagent analyze {self.slug} proposes it)')
        return self.plan[k]
    @property
    def folder(self): return self.plan['folder']
    @property
    def map_dir(self): return os.path.join(MAPS, self.folder)
    @property
    def map_zip(self): return self.map_dir + '.zip'
    def diff(self, name, where=None): return read(f'{where or self.map_dir}/{name}Standard.dat')

def env(key):
    """environment variable, else the git-ignored .env file; never print the value"""
    if os.environ.get(key): return os.environ[key]
    p = os.path.join(ROOT, '.env')
    if os.path.exists(p):
        with open(p) as f: lines = f.readlines()
        for line in lines:
            k, _, v = line.strip().partition('=')
            if k.replace('export ', '').strip() == key: return v.strip().strip('\'"')
    return None

def pypy():
    p = os.environ.get('PYPY') or os.path.join(TOOLCHAIN, 'pypy', 'bin', 'pypy3'); return p if os.path.exists(p) else sys.executable
