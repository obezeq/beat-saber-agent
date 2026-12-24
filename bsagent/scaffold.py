"""new <slug> <audio>: a song folder ready to be filled in. cover: songs/<slug>/cover.html -> cover.jpg"""
import glob, os, re, shutil, subprocess, unicodedata
from .project import AUDIO_EXT, ROOT, ProjectError
ascii_ = lambda s: re.sub(r'[<>:"/\\|?*]', '', ''.join(c for c in unicodedata.normalize('NFD', s) if ord(c) < 128)).strip()

def new(slug, audio, title, artist, language):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', slug): raise ProjectError('slug: lowercase letters, digits and hyphens only')
    if not audio.lower().endswith(AUDIO_EXT) or not os.path.exists(audio): raise ProjectError(f'audio file not found or not one of {AUDIO_EXT}: {audio}')
    d = os.path.join(ROOT, 'songs', slug)
    if os.path.exists(f'{d}/song.py'): raise ProjectError(f'songs/{slug} already exists')
    os.makedirs(d, exist_ok=True); shutil.copy(audio, f'{d}/source{os.path.splitext(audio)[1].lower()}'); T = open(os.path.join(ROOT, 'bsagent', 'data', 'song_template.py')).read()
    for k, v in dict(TITLE=title, ARTIST=artist, FOLDER=ascii_(f'{artist} - {title}'), LANGUAGE=language or '', LABELS='{}').items(): T = T.replace(f'@{k}@', v if k == 'LABELS' else v.replace("'", "\\'"))
    open(f'{d}/song.py', 'w').write(T); H = open(os.path.join(ROOT, 'bsagent', 'data', 'cover_template.html')).read().replace('@TITLE@', title).replace('@ARTIST@', artist); open(f'{d}/cover.html', 'w').write(H)
    open(f'{d}/touchups.py', 'w').write('"""Hand edits: (map beat, hit before, hit after). Syntax and rules: bsagent/touchups.py. New edits go after the old ones."""\nEDITS = {}\nARCS = {}\n')
    print(f'songs/{slug}/ created. Next: python -m bsagent analyze {slug}')

def browser():
    c = [os.environ.get('CHROMIUM')] + sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome')), reverse=True) + [shutil.which(n) for n in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser')]
    c = [x for x in c if x and os.path.exists(x)]
    if not c: raise ProjectError('no Chromium found: install chromium or set CHROMIUM=/path/to/chrome')
    return c[0]

def cover(song):
    png = f'{song.work}/cover.png'
    subprocess.run([browser(), '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--window-size=1024,1024', f'--screenshot={png}', f'file://{song.dir}/cover.html'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', png, '-vf', 'crop=1024:1024:0:0', '-q:v', '2', f'{song.dir}/cover.jpg'], check=True); print(f'songs/{song.slug}/cover.jpg (look at it before packaging)')
