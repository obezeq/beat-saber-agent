"""Command line. `python -m bsagent <command> -h` for details."""
import argparse, os, shutil, subprocess, sys
from . import DIFFICULTIES
from .project import ROOT, TOOLCHAIN, ProjectError, Song, env, pypy, slugs

def doctor():
    import importlib.util as u
    for n in ('ffmpeg', 'ffprobe', 'node'): print(f"{'ok ' if shutil.which(n) else 'MISSING'} {n}")
    for n in ('numpy', 'scipy', 'librosa', 'soundfile', 'torch', 'demucs', 'beat_this'): print(f"{'ok ' if u.find_spec(n) else 'missing'} python: {n}{'' if n in ('numpy', 'scipy') else ' (only to analyze new songs)'}")
    print('ok  pypy' if pypy() != sys.executable else 'missing pypy (builds still work, several times slower)'); print(f"{'ok ' if os.path.exists(f'{TOOLCHAIN}/validators') else 'missing'} external validators"); print(f"{'ok ' if os.path.exists(f'{TOOLCHAIN}/arcviewer') and os.path.exists(f'{TOOLCHAIN}/node') else 'missing'} preview (install: node bsagent/preview/shot.mjs --setup)"); from .scaffold import browser
    try: print('ok  browser', os.path.basename(browser()))
    except ProjectError as x: print('missing browser for covers and previews:', x)
    print('ok  OPENROUTER_API_KEY is set' if env('OPENROUTER_API_KEY') else 'missing OPENROUTER_API_KEY (needed only to transcribe lyrics)'); print('songs:', ', '.join(slugs()) or 'none')

def main():
    ap = argparse.ArgumentParser(prog='bsagent', description='Audio file -> lyric-aware Beat Saber map with five difficulties'); S = ap.add_subparsers(dest='cmd', required=True)
    def cmd(name, help, *a, slug=True):
        q = S.add_parser(name, help=help)
        if slug: q.add_argument('slug')
        for n, k in a: q.add_argument(n, **k)
        return q
    D = dict(choices=DIFFICULTIES)
    cmd('doctor', 'what is installed', slug=False); cmd('list', 'known songs', slug=False); cmd('demo', 'create songs/demo, an invented example', slug=False)
    cmd('new', 'create songs/<slug>/ from an audio file', ('audio', {}), ('--title', dict(required=True)), ('--artist', dict(required=True)), ('--language', dict(default='', help='ISO-639-1, e.g. es')))
    cmd('analyze', 'stems, beat grid and per-slot table (skips finished steps)', ('--step', dict(choices=('decode', 'separate', 'beats', 'table'))), ('--threads', dict(type=int)))
    cmd('show', 'the music as text, per bar', ('bar0', dict(nargs='?', type=int)), ('bar1', dict(nargs='?', type=int)))
    cmd('transcribe', 'word-timed lyrics through OpenRouter', ('--models', dict(nargs='+'))); cmd('words', 'align transcripts to bars and compare them', ('--attacks', dict(action='store_true', help='beats of the real voice attacks inside each word')))
    cmd('choreography', 'validate a choreography JSON and write lyrics.py', ('json', {})); cmd('cover', 'render cover.html to cover.jpg')
    cmd('build', 'choose and place the notes', ('--diffs', dict(nargs='+', **D)), ('--jobs', dict(type=int))); cmd('package', 'hand edits + walls + lights + audio -> maps/')
    cmd('check', 'all validators', ('--only', dict(nargs='+', choices=('sync', 'lyrics', 'quality', 'rules', 'repeat', 'compare'))), ('--no-external', dict(action='store_true')))
    cmd('view', 'notes as text (map beats)', ('diff', D), ('beat0', dict(nargs='?', type=float, default=0)), ('beat1', dict(nargs='?', type=float, default=1e9)), ('--trial', dict(nargs='?', const='', help='folder written by `try` (default work/<slug>/trial)')))
    cmd('try', 'test hand edits on a copy', ('diff', D), ('edits', {}), ('--out', {})); cmd('at', 'a second reported by the player -> map beat, song bar, words and notes', ('moment', dict(help='62 or 1:02, as shown in the game')), ('diff', dict(nargs='*', **D))); cmd('preview', 'screenshots in a local ArcViewer', ('--at', dict(required=True, help='map seconds, or song beats: b112 just before the hit, B112 on it')), ('--diff', dict(default='ExpertPlus', **D)))
    a = ap.parse_args()
    if a.cmd == 'doctor': return doctor()
    if a.cmd == 'list': return print('\n'.join(slugs()))
    if a.cmd == 'demo': from .demo import demo; return demo()
    if a.cmd == 'new': from .scaffold import new; return new(a.slug, a.audio, a.title, a.artist, a.language)
    s = Song(a.slug)
    if a.cmd == 'analyze': from .audio.run import analyze; analyze(s, a.step, a.threads)
    elif a.cmd == 'show': from .views import show; show(s, a.bar0, a.bar1)
    elif a.cmd == 'transcribe': from .lyrics.transcribe import ENGINES, transcribe; transcribe(s, a.models or ENGINES)
    elif a.cmd == 'words': from .lyrics.align import align; align(s, attacks=a.attacks)
    elif a.cmd == 'choreography': from .lyrics.choreography import write; write(s, a.json)
    elif a.cmd == 'cover': from .scaffold import cover; cover(s)
    elif a.cmd == 'build': from .build import build; build(s, a.diffs, a.jobs)
    elif a.cmd == 'package': from .package import package; package(s)
    elif a.cmd == 'check': from .checks.run import check; return check(s, a.only, external=not a.no_external and not a.only)
    elif a.cmd == 'view': from .views import view; view(s, a.diff, a.beat0, a.beat1, None if a.trial is None else a.trial or f'{s.work}/trial')
    elif a.cmd == 'try': from .views import trial; trial(s, a.diff, a.edits, a.out)
    elif a.cmd == 'at': from .views import where; where(s, a.moment, a.diff)
    elif a.cmd == 'preview':
        a.at = ','.join(f"{(float(q[1:]) + s.plan['pad_beats']) * 60 / s.bpm - (0.3 if q[0] == 'b' else 0):.2f}" if q[0] in 'bB' else q for q in a.at.split(',')) # b112: just before the hit, B112: on it
        return subprocess.run(['node', os.path.join(ROOT, 'bsagent', 'preview', 'shot.mjs'), s.map_zip, f'{s.work}/shots', '--diff', a.diff, '--at', a.at]).returncode

if __name__ == '__main__':
    try: sys.exit(main())
    except ProjectError as x: sys.exit(f'error: {x}')
    except BrokenPipeError: os._exit(0)
