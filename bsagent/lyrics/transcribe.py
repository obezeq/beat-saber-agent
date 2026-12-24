"""Word-timed transcription of the isolated voice through OpenRouter (speech-to-text endpoint). Two engines, so they can be cross-checked.
No OpenRouter key? Any tool that gives word times works: save {"words": [{"word": "...", "start": s, "end": s}, ...]} as work/<slug>/transcripts/<name>.json"""
import base64, json, os, pathlib, subprocess, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from ..project import ProjectError, dump, env
ENGINES = ('elevenlabs/scribe-v3', 'assemblyai/universal-3-6-pro'); URL = 'https://openrouter.ai/api/v1'

def ask(key, model, audio, language):
    body = dict(model=model, input_audio=dict(data=audio, format='mp3'), response_format='verbose_json', timestamp_granularities=['word'])
    if language: body['language'] = language
    r = urllib.request.Request(f'{URL}/audio/transcriptions', json.dumps(body).encode(), {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    try: return json.load(urllib.request.urlopen(r, timeout=180))
    except urllib.error.HTTPError as e: return dict(error=f'HTTP {e.code}: {e.read().decode(errors="replace")[:300]}')
    except OSError as e: return dict(error=str(e))

def transcribe(song, models=ENGINES):
    key = env('OPENROUTER_API_KEY')
    if not key: raise ProjectError('OPENROUTER_API_KEY not found (environment or .env). Alternative: put any word-timed transcript in work/<slug>/transcripts/, see bsagent/lyrics/transcribe.py')
    voice = f'{song.stems}/vocals.wav'; out = f'{song.work}/transcripts'; os.makedirs(out, exist_ok=True)
    if not os.path.exists(voice): raise ProjectError(f'no isolated voice yet: python -m bsagent analyze {song.slug} --step separate')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', voice, '-ac', '1', '-ar', '24000', '-b:a', '96k', f'{song.work}/voice.mp3'], check=True)
    audio = base64.b64encode(pathlib.Path(f'{song.work}/voice.mp3').read_bytes()).decode(); good = 0
    with ThreadPoolExecutor(len(models)) as ex:
        for m, r in zip(models, ex.map(lambda m: ask(key, m, audio, song.plan.get('language')), models)):
            if r.get('words'): good += 1; dump(f"{out}/{m.replace('/', '_')}.json", r, ensure_ascii=False); print(f"{m}: {len(r['words'])} words, cost ${(r.get('usage') or {}).get('cost', 0):.4f}")
            else: print(f"{m}: no words. {r.get('error') or 'the engine returned no word times'}")
    if not good: raise ProjectError(f'no transcription worked. List the current speech models with: curl "{URL}/models?output_modalities=transcription"')
