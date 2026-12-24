"""Fast checks: python -m unittest discover -s tests   (no audio, no network, under a minute)"""
import importlib.util
import glob, json, os, re, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import numpy as np
from bsagent import DIFFICULTIES, touchups
from bsagent.checks import rules
from bsagent.project import Song, slugs
import pathlib
read = lambda p: pathlib.Path(ROOT, p).read_text(encoding='utf-8')

class Grid(unittest.TestCase):
    def test_tempo_survives_missing_and_doubled_beats(self):
        from bsagent.audio.beats import fit
        per = 60 / 157; b = 0.21 + np.arange(540) * per; rng = np.random.default_rng(1); keep = np.ones(540, bool); keep[1:40:2] = False; keep[360:372] = False    # quiet intro tracked at half speed, a hole
        d = b[::4]; g = fit(np.sort(np.concatenate([b[keep] + rng.normal(0, 0.006, keep.sum()), b[380:384] + per / 2])), d); self.assertEqual(g['bpm'], 157.0); self.assertAlmostEqual(g['beat0'], 0.21, delta=0.004)
    def test_downbeat_phase(self):
        from bsagent.audio.beats import fit
        b = 0.1 + np.arange(400) * 0.5; g = fit(b, b[2::4]); self.assertEqual(g['bpm'], 120.0); self.assertAlmostEqual(g['beat0'], 1.1, delta=0.002)

class HandEdits(unittest.TestCase):
    def beatmap(self): return dict(colorNotes=[dict(b=4.0, x=1, y=0, c=0, d=1, a=0), dict(b=6.0, x=0, y=1, c=0, d=4, a=0)], sliders=[dict(b=4.0, x=1, y=0, c=0, d=1, mu=1, tb=6.0, tx=0, ty=1, tc=4, tmu=1, m=0)], obstacles=[dict(b=4.0, x=3, y=0, d=0.125, w=1, h=5)])
    def test_roundtrip(self): self.assertEqual(touchups.text([dict(c=c, x=x, y=y, d=d) for c, x, y, d in touchups.parse('L01d R30d+31d')]), 'L01d R30d+31d')
    def test_edit_moves_trail_and_clears_wall(self):
        m = self.beatmap(); touchups.apply(m, [(4, 'L10d', 'L00d+01d R30d')]); a = m['sliders'][0]; self.assertEqual((a['x'], a['y']), (0, 0)); self.assertEqual(m['obstacles'], [])
    def test_stale_edit_is_refused(self): self.assertRaises(touchups.Mismatch, touchups.apply, self.beatmap(), [(4, 'R20d', '')])
    def test_trail_needs_free_hand(self): self.assertRaises(touchups.Mismatch, touchups.apply, self.beatmap(), [], [(4, 8, 'L')])

class Songs(unittest.TestCase):
    def test_plans(self):
        for s in map(Song, slugs()):
            if s.plan.get('bpm') is None: continue
            with self.subTest(s.slug):
                S = s.plan['sections']; self.assertTrue(all(a['end_bar'] <= b['start_bar'] for a, b in zip(S, S[1:])), 'sections overlap or are out of order'); self.assertTrue(s.folder.isascii())
                self.assertGreaterEqual((S[0]['start_bar'] * 4 + s.plan['pad_beats']) * 60 / s.bpm, 1.5, 'first section starts too early'); self.assertTrue(all(len(c[1].split()) <= 3 for c in s.plan['lyrics'].get('cues', [])), 'key words only')
    def test_finished_maps(self):
        for s in map(Song, slugs()):
            if not os.path.exists(f'{s.map_dir}/Info.dat'): continue
            info = json.loads(read(f'{s.map_dir}/Info.dat')); self.assertEqual((info['_version'], info['_songTimeOffset'], info['_beatsPerMinute']), ('2.0.0', 0, s.bpm)); count = []
            for d in DIFFICULTIES:
                with self.subTest(song=s.slug, difficulty=d):
                    m = s.diff(d); N = m['colorNotes']; count.append(len(N)); self.assertEqual(m['version'], '3.2.0'); self.assertNotIn('vfxEventBoxGroups', m); self.assertEqual(N, sorted(N, key=lambda n: (n['b'], n['c'], n['x'], n['y'])))
                    self.assertGreaterEqual(N[0]['b'] * 60 / s.bpm, 1.9); at = {(round(n['b'], 3), n['c'], n['x'], n['y']) for n in N}
                    for a in m['sliders']: self.assertIn((round(a['b'], 3), a['c'], a['x'], a['y']), at); self.assertIn((round(a['tb'], 3), a['c'], a['tx'], a['ty']), at)
                    bad = [e for e in rules.problems(m, s.bpm, d) if not re.search('hand too fast' if d == 'Expert' else 'reset too fast' if d in ('Easy', 'Normal') else 'nothing', e[0])]; self.assertEqual(bad, [])
            self.assertEqual(count, sorted(count), 'every level must have more notes than the one below')

class Engine(unittest.TestCase):
    def test_small_build_is_legal_and_deterministic(self):
        """8 bars of a synthetic song through both stages, with a shrug and a held note"""
        from bsagent import build, plan as P
        with tempfile.TemporaryDirectory() as t:
            n = 8 * 16; pos = np.arange(n) % 16; z = [0.0] * n; pulse = lambda *k: [1.0 if p in k else 0.0 for p in pos]; tab = dict(slot=list(range(n)), time=[i * 0.125 for i in range(n)], kick=pulse(0, 8), snare=pulse(4, 12), hat=pulse(0, 4, 8, 12), bass=z, other=pulse(0, 6), vocal=pulse(0, 2, 6, 8, 12, 14), mix=pulse(0, 4, 8, 12))
            tab.update({k + '_dev_ms': z for k in ('kick', 'snare', 'hat', 'bass', 'other', 'vocal', 'mix')}); tab.update({'db_' + k: [-15.0] * n for k in ('drums', 'bass', 'other', 'vocals', 'mix')}); tab.update(vocal_midi=[60.0 + p % 5 for p in pos], vocal_voiced=[1.0] * n)
            json.dump(dict(bpm=120.0, beat0=0.0, duration=16.0, table=tab, raw_onsets={}), (h := open(f'{t}/analysis.json', 'w'))); h.close()
            plan = dict(bpm=120.0, beat0=0.0, pad_beats=4, seed=1, accents=P.bars(0, 4), sections=[P.section('A', 0, 8, 'a', 0.9, P.CHORUS, 0.8)], lyrics=dict(cues=[(14.0, 'why', 'shrug', 'double', 3)], holds=[(24.0, 26.0, 'long', 'flat', 3)], lights=[(8.0, 1.0, 'dark', 'dark'), (9.0, 1.0, 'burst', 'light')]), doors=[])
            s = type('S', (), dict(slug='x', plan=plan, analysis=f'{t}/analysis.json', built=f'{t}/b', bpm=120.0, beat0=0.0))(); build.prepare(s); R = []
            for _ in (1, 2): build.place(s, 'Normal'); R.append(read(f'{t}/b/NormalStandard.dat'))
            self.assertEqual(R[0], R[1]); m = json.loads(R[0]); self.assertGreater(len(m['colorNotes']), 15); self.assertEqual([e for e in rules.problems(m, 120.0, 'Normal') if 'reset' not in e[0]], [])
            for bpm in (120.0, 170.0, 190.0):                        # the hook: both hands down, then both hands up, also on fast songs
                a = json.loads(read(f'{t}/analysis.json')); pathlib.Path(f'{t}/analysis.json').write_text(json.dumps(dict(a, bpm=bpm))); plan['bpm'] = s.bpm = bpm; plan['accents'] = P.bars(0, 5); build.prepare(s)     # an accent within two beats of a cue wins on Easy
                for d, back in (('Easy', 3.0 if bpm == 190 else 2.0), ('Normal', 1.5 if bpm == 120 else 2.0), ('Hard', 1.5)):
                    build.place(s, d); q = json.loads(read(f'{t}/b/{d}Standard.dat'))['colorNotes']; hands = lambda b: {n['c']: n['d'] in (0, 4, 5) for n in q if n['b'] == b}; self.assertEqual((hands(18.0 - back), hands(18.0)), ({0: False, 1: False}, {0: True, 1: True}), (d, bpm))
            shrug = {n['c']: n['d'] for n in m['colorNotes'] if n['b'] == 18.0}; self.assertEqual({c: d in (0, 4, 5) for c, d in shrug.items()}, {0: True, 1: True}); self.assertEqual(len(m['sliders']) > 0, True)

class Demo(unittest.TestCase):
    def test_example_song_builds_as_documented(self):
        """the Normal level of `demo`: the documented number of notes, and every word with its gesture"""
        from bsagent import build
        from bsagent.demo import demo
        with tempfile.TemporaryDirectory() as t:
            demo(t); d = f'{t}/songs/demo'; load = lambda n: (m := importlib.util.module_from_spec(q := importlib.util.spec_from_file_location(n, f'{d}/{n}.py')), q.loader.exec_module(m))[0]
            plan = load('song').PLAN; plan['lyrics'] = load('lyrics').LYRICS; plan['doors'] = []; s = type('S', (), dict(slug='demo', plan=plan, analysis=f'{d}/analysis.json', built=f'{t}/b', bpm=plan['bpm'], beat0=0.0))(); build.prepare(s); build.place(s, 'Normal')
            m = json.loads(read(f'{t}/b/NormalStandard.dat')); N = m['colorNotes']; self.assertIn(f'| notes | 60 | {len(N)} |', read('docs/history.md')); self.assertEqual(rules.problems(m, s.bpm, 'Normal'), [])
            for b in (24, 40, 72, 88):
                at = lambda k: {n['c']: n for n in N if n['b'] == b + k}; fly, meet = at(4), at(12)
                self.assertEqual(sorted(at(0)), [0, 1], 'open'); self.assertTrue(all(fly[c]['y'] == 2 and fly[c]['d'] == 0 for c in (0, 1)), 'fly'); self.assertEqual([meet[c]['x'] for c in (0, 1)], [1, 2], 'together'); self.assertTrue(any(a['b'] == b + 8 for a in m['sliders']), 'hold on')

class Skills(unittest.TestCase):
    def test_skills_are_loadable_and_point_to_real_things(self):
        F = glob.glob(f'{ROOT}/.agents/skills/*/SKILL.md'); self.assertEqual(len(F), 9); commands = set(re.findall(r"^\s+(\w+)\s{2,}", subprocess.run([sys.executable, '-m', 'bsagent', '-h'], cwd=ROOT, capture_output=True, text=True).stdout, re.M)); agents = read('AGENTS.md')
        for f in F:
            name = os.path.basename(os.path.dirname(f)); t = read(f)
            with self.subTest(name):
                h = re.match(r'---\nname: ([a-z0-9-]+)\ndescription: (.+)\n---\n', t); self.assertTrue(h, 'frontmatter'); self.assertEqual(h[1], name); self.assertTrue(h[2].startswith('Use when') and len(h[2]) <= 1024); self.assertIn(f'`{name}`', agents)
                link = f'{ROOT}/.claude/skills/{name}/SKILL.md'; self.assertTrue(os.path.exists(link)); self.assertEqual(os.path.realpath(link), os.path.realpath(f))
                for c in re.findall(r'python -m bsagent (\w+)', t): self.assertIn(c, commands)
                for q in re.findall(r'\]\((?!http)([^)#]+)', t): self.assertTrue(os.path.exists(os.path.join(os.path.dirname(f), q)), q)
                for q in re.findall(r'`((?:docs|scripts|bsagent)/[\w./-]+\.\w+)`', t): self.assertTrue(os.path.exists(os.path.join(ROOT, q)), q)
    def test_documents_only_name_files_and_commands_that_exist(self):
        h = subprocess.run([sys.executable, '-m', 'bsagent', '-h'], cwd=ROOT, capture_output=True, text=True).stdout; commands = set(re.findall(r"^\s+(\w+)\s{2,}", h, re.M))
        for f in ['AGENTS.md', 'README.md', *(os.path.relpath(x, ROOT) for x in glob.glob(f'{ROOT}/docs/*.md') + glob.glob(f'{ROOT}/.agents/skills/*/*.md'))]:
            t = read(f)
            with self.subTest(f):
                for q in re.findall(r'(?:bash|node) ((?:scripts|bsagent)/[\w./-]+)', t): self.assertTrue(os.path.exists(os.path.join(ROOT, q)), q)
                for c in re.findall(r'python -m bsagent (\w+)', t): self.assertIn(c, commands)
    def test_readme_images_and_links_exist(self):
        for q in re.findall(r'(?:src|srcset)="([^":]+)"', read('README.md')) + re.findall(r'\]\((?!http|#)([^)#]+)', read('README.md') + read('CONTRIBUTING.md')): self.assertTrue(os.path.exists(os.path.join(ROOT, q)), q)
    def test_agents_file_fits_every_agent(self): self.assertLess(os.path.getsize(f'{ROOT}/AGENTS.md'), 32 * 1024); self.assertEqual(read('CLAUDE.md').strip(), '@AGENTS.md')

class Hygiene(unittest.TestCase):
    def test_no_secrets_or_personal_paths(self):
        skip = {'.git', '.venv', '.toolchain', 'work', 'node_modules', '__pycache__'}
        for d, D, F in os.walk(ROOT):
            D[:] = [x for x in D if x not in skip]
            for f in F:
                if f == '.env' or not f.endswith(('.py', '.md', '.json', '.toml', '.sh', '.mjs', '.ts', '.html', '.dat', '.kt', '.cs', '.example', '.txt')): continue
                t = pathlib.Path(d, f).read_text(encoding='utf-8', errors='replace')
                with self.subTest(os.path.relpath(os.path.join(d, f), ROOT)): self.assertIsNone(re.search(r'sk-or-v1-[0-9a-f]{8}|/ho' r'me/[a-z]+/|/tmp/cl' r'aude|[\w.]+@gm' r'ail\.com', t))
    def test_ignore_rules(self):
        t = read('.gitignore').split()
        for q in ('.env', '/songs/', '/maps/', '*.mp3', '*.egg', '*.zip', '/work/', '/.toolchain/', '.venv/'): self.assertIn(q, t)
    def test_private_songs_are_not_named_in_public_files(self):
        names = [str(s.plan[k]).lower() for s in map(Song, slugs()) if s.slug != 'demo' for k in ('title', 'artist') if len(str(s.plan[k])) > 3]
        for d, D, F in os.walk(ROOT):
            D[:] = [x for x in D if x not in {'.git', '.venv', '.toolchain', 'work', 'songs', 'maps', 'node_modules', '__pycache__'}]
            for f in F:
                if not f.endswith(('.py', '.md', '.json', '.toml', '.yml', '.html', '.svg')): continue
                t = pathlib.Path(d, f).read_text(encoding='utf-8', errors='replace').lower()
                with self.subTest(os.path.relpath(os.path.join(d, f), ROOT)): self.assertEqual([n for n in names if n in t], [])

if __name__ == '__main__': unittest.main()
