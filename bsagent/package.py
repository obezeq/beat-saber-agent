"""Built notes + hand edits + audio + cover -> maps/<folder>/ and maps/<folder>.zip (Info 2.0.0 + beatmaps 3.2.0: widest compatibility)."""
from .project import ProjectError, dump, read
import os, shutil, subprocess, zipfile
from . import DIFFICULTIES, touchups
from .engine import emit
from .engine.config import DIFFS
NJS = dict(Easy=(10, 1200), Normal=(12, 1020), Hard=(14, 850), Expert=(16, 710), ExpertPlus=(18, 610))      # note speed, reaction ms: medians of curated maps

def njs_offset(d, bpm, own=None):
    njs, rt = own or NJS[d]; per = 60 / bpm; h = 4.0
    while njs * per * h > 17.999: h /= 2
    return njs, round(rt / 1000 / per - max(h, 1.0), 2)

def audio(song, out):
    """silence in front so that beat 0 lands on a whole map beat; nothing is cut unless the plan says so"""
    p = song.plan; shift = p['pad_beats'] * 60 / song.bpm - song.beat0; f = []                                # song time + shift = map time
    if shift < 0: f += [f'atrim=start={-shift:.6f}', 'asetpts=PTS-STARTPTS', 'afade=t=in:d=0.6']
    else: f += [f'adelay={shift * 44100:.0f}S:all=1']
    length = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', song.audio], capture_output=True, text=True, check=True).stdout); end = length + shift
    if os.path.exists(song.analysis) and abs(length - read(song.analysis)['duration']) > 0.15: print(f"WARNING source audio lasts {length:.1f}s but the map was made for a recording of {read(song.analysis)['duration']:.1f}s: another edit of the song will be out of sync")
    if p.get('lift'): a, z, db = p['lift']; f += [f"volume='pow(10,{db}/20*clip((t-{a + shift:.3f})/{z - a:.3f},0,1))':eval=frame"]   # raise a passage that is too quiet to play to
    f += [f"volume={p.get('gain', 0)}dB"]
    if p.get('tail'): f += [f"apad=pad_dur={p['tail']}"]; end += p['tail']
    if p.get('map_end'): end = p['map_end']; f += [f'atrim=end={end:.3f}', f'afade=t=out:st={end - 0.12:.3f}:d=0.12']
    if p.get('gain', 0) > 0 or p.get('limit'): f += ['alimiter=limit=0.891:level=false:attack=5:release=60:latency=1']            # without latency=1 the limiter delays the song 5 ms
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', song.audio, '-map', '0:a', '-map_metadata', '-1', '-af', ','.join(f), '-ar', '44100', '-ac', '2', '-c:a', 'libvorbis', '-q:a', '6', '-f', 'ogg', out], check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr; lufs = r.rsplit('I:', 1)[-1].split('LUFS')[0].strip()
    print(f'  audio {end:.1f}s, {lufs} LUFS (curated maps: -9.5 to -6; adjust `gain`)'); return shift, end

def finish(song, d, lights=None):
    """one difficulty: hand edits, chosen end, then walls and lights derived from the FINAL notes"""
    p = song.plan; bm = read(f'{song.built}/{d}Standard.dat'); lights = lights or read(f'{song.built}/events.json')['lights']; n = touchups.apply(bm, song.edits.get(d, []), song.arcs.get(d, []))
    if p.get('map_end'):
        z = p['map_end'] * song.bpm / 60 - 0.5
        for k, f in (('colorNotes', 'b'), ('burstSliders', 'b'), ('sliders', 'tb')): bm[k] = [x for x in bm[k] if x[f] < z]
    o = emit.Out(); o.notes, o.arcs, o.chains, o.bombs = bm['colorNotes'], bm['sliders'], bm['burstSliders'], bm['bombNotes']; emit.walls(o, p, DIFFS[d], p['pad_beats'], type('S', (), dict(ms=60000 / song.bpm)), d)
    bm['obstacles'] = sorted(o.walls, key=lambda w: (w['b'], w['x'])); touchups.settle(bm); bm['basicBeatmapEvents'], bm['colorBoostBeatmapEvents'] = lights['events'], lights['boost']
    return bm, n

def pack(song, end):
    d = song.map_dir; keep = {'Info.dat', 'song.egg', 'cover.jpg'} | {f'{n}Standard.dat' for n in DIFFICULTIES}
    if os.path.exists(song.map_zip): os.remove(song.map_zip)
    with zipfile.ZipFile(song.map_zip, 'w', zipfile.ZIP_DEFLATED) as f:
        for n in sorted(keep): f.write(f'{d}/{n}', n)
    print(f'maps/{song.folder}.zip: {end:.1f}s, {os.path.getsize(song.map_zip) / 1048576:.1f} MiB (BeatSaver limit 15)'); return song.map_zip

def package(song):
    p = song.plan; d = song.map_dir
    if not os.path.exists(f'{song.built}/events.json'):            # the intermediates are gone but the finished notes are still in maps/: only refresh the music
        if not os.path.exists(f'{d}/Info.dat'): raise ProjectError(f'nothing built yet: python -m bsagent build {song.slug}')
        print(f'no build in work/: adding the music to the finished notes in maps/{song.folder}. Changes in songs/{song.slug} are IGNORED until you run: python -m bsagent build {song.slug}')
        return pack(song, audio(song, f'{d}/song.egg')[1])
    from .build import lights_now
    gone = [n for n in DIFFICULTIES if not os.path.exists(f'{song.built}/{n}Standard.dat')]
    if gone: raise ProjectError(f'not built: {", ".join(gone)}. All five are needed: python -m bsagent build {song.slug} --diffs {" ".join(gone)}')
    if not os.path.exists(f'{song.dir}/cover.jpg'): raise ProjectError(f'no cover: edit songs/{song.slug}/cover.html, then python -m bsagent cover {song.slug}')
    lights, same = lights_now(song); C = {k: dict(zip('rgb', v)) for k, v in p['colors'].items()}; maps, notes = [], {}
    if not same: print('WARNING plan, gestures or analysis changed since the build: these notes are from the old version. Run build to use the changes (hand edits must then be redone)')
    for name in DIFFICULTIES:                                      # everything is prepared before the first file is written
        try: bm, n = finish(song, name, lights)
        except touchups.Mismatch as x: raise ProjectError(f'{name}: {x}. The notes were regenerated: redo or remove the hand edits in songs/{song.slug}/touchups.py. maps/ was not touched')
        notes[name] = bm; njs, off = njs_offset(name, song.bpm, p.get('njs', {}).get(name)); c = DIFFS[name]
        maps.append(dict(_difficulty=name, _difficultyRank=c['rank'], _beatmapFilename=f'{name}Standard.dat', _noteJumpMovementSpeed=njs, _noteJumpStartBeatOffset=off, _customData=dict(_difficultyLabel=p.get('labels', {}).get(name, c['label']),
            _colorLeft=C['left'], _colorRight=C['right'], _envColorLeft=C['light_left'], _envColorRight=C['light_right'], _envColorLeftBoost=C['boost_left'], _envColorRightBoost=C['boost_right'], _obstacleColor=C['wall'])))
        print(f'  {name}: {len(bm["colorNotes"])} notes, {n} hand edits, NJS {njs} offset {off}')
    os.makedirs(d, exist_ok=True); shift, end = audio(song, f'{d}/song.egg'); shutil.copy(f'{song.dir}/cover.jpg', f'{d}/cover.jpg')
    for name, bm in notes.items(): dump(f'{d}/{name}Standard.dat', bm, separators=(',', ':'))
    info = dict(_version='2.0.0', _songName=p['title'], _songSubName='', _songAuthorName=p['artist'], _levelAuthorName=os.environ.get('MAPPER') or p.get('mapper', ''), _beatsPerMinute=song.bpm, _shuffle=0, _shufflePeriod=0.5,
        _previewStartTime=round(p['preview'][0] + shift, 2), _previewDuration=p['preview'][1], _songFilename='song.egg', _coverImageFilename='cover.jpg', _environmentName=p['environment'], _allDirectionsEnvironmentName='GlassDesertEnvironment', _songTimeOffset=0,
        _difficultyBeatmapSets=[dict(_beatmapCharacteristicName='Standard', _difficultyBeatmaps=maps)])
    dump(f'{d}/Info.dat', info, ensure_ascii=False, indent=2); return pack(song, end)
