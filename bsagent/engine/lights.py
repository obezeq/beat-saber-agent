"""Music-driven light show (basic events, v3 field names).
Lights: 0 back lasers, 1 ring lights, 2/3 left/right rotating lasers, 4 centre/road. 8 ring spin, 9 ring zoom, 12/13 laser speeds.
Colours: A = blue family (1..4), B = red family (5..8). +0 on, +1 flash, +2 fade, +3 transition."""
from .rhythm import norm_layer, LAYERS
ON, FLASH, FADE, TRANS = 1, 2, 3, 4
BACK, RING, LL, RL, MID, SPIN, ZOOM, LS, RS = 0, 1, 2, 3, 4, 8, 9, 12, 13

def paint(E, ev, song, plan, k0):
    """word painting on top of the rhythmic show: (beat, beats, kind, word)"""
    cues = list(plan.get('lyrics', {}).get('lights', [])); q = plan.get('echo')
    if q:
        a, z, k = q['src'] * 4, (q['src'] + q['bars']) * 4, (q['dst'] - q['src']) * 4 + plan['sections'][-1].get('offset', 0.0)
        cues += [(b + k, n, kind, w) for b, n, kind, w in cues if a <= b < z and kind not in ('burst', 'dark', 'door')]
    def clear(b, n, lanes): E[:] = [e for e in E if not (b + k0 - 0.01 <= e['b'] < b + n + k0 - 0.01 and e['et'] in lanes)]
    sec = lambda b: next((i for i, x in enumerate(plan['sections']) if x['start_bar'] * 4 <= b < x['end_bar'] * 4), len(plan['sections']) - 1)
    for b, n, kind, word in sorted(cues):
        i = sec(b); D = i % 2; en = plan['sections'][i]['energy']; g = 0.45 + 0.65 * en; c = lambda x, k: k + (4 if x else 0); half = [b + j * 0.5 for j in range(max(1, int(round(n * 2))))]
        if kind == 'dark':
            clear(b, n, range(5))
            for et in range(5): ev(b, et, 0, 0)
        elif kind == 'sparkle':
            clear(b, n, (RING,))
            for j, t in enumerate(half): ev(t, RING, c(D ^ (j % 2), FADE), min(1.4, g + 0.35))
        elif kind == 'burst':
            for et in (BACK, RING, LL, RL, MID): ev(b, et, c(D if et in (BACK, LL, MID) else 1 - D, FADE), min(1.4, g + 0.4))
            ev(b, SPIN, 1)
        elif kind in ('glow_up', 'glow_down'):
            clear(b, n, (BACK,)); lo, hi = 0.12 * g, 1.1 * g; x, y = (lo, hi) if kind == 'glow_up' else (hi, lo)
            ev(b, BACK, c(D, ON), x); ev(b + n - 0.05, BACK, c(D, TRANS), y)
            if en < 0.45: clear(b, n, (MID,)); ev(b, MID, c(1 - D, ON), 0.5 * x); ev(b + n - 0.05, MID, c(1 - D, TRANS), 0.5 * y)
        elif kind == 'electric':
            clear(b, n, (LL, RL)); ev(b, LS, 8); ev(b, RS, 8); back = 1 + round(en * 3); ev(b + n, LS, back); ev(b + n, RS, back)
            for j, t in enumerate(half): ev(t, LL if j % 2 == 0 else RL, c(D ^ (j % 2), FADE), min(1.3, g + 0.25))
        elif kind == 'sweep': ev(b, SPIN, 1); ev(b, ZOOM, 1); ev(b + n, ZOOM, 1)
        elif kind == 'hold':
            drop = any(abs(b + n - a) < 0.01 for a in plan.get('accents', [])); clear(b, n if drop else n + 0.5, (LL, RL))
            for et in (LL, RL):
                ev(b, et, c(D, ON), g)
                if not drop: ev(b + n - min(0.25, n / 2), et, c(D, ON), g); ev(b + n, et, c(D, TRANS), 0.05)
        elif kind in ('left', 'right'):
            clear(b, n, (LL, RL)); on, off = (LL, RL) if kind == 'left' else (RL, LL); ev(b, off, 0, 0); ev(b, on, c(D, ON), g); ev(b + n - 0.25, on, c(D, ON), g); ev(b + n, on, c(D, TRANS), 0.05)
        elif kind == 'door':
            clear(b, n, (MID,)); ev(b, MID, c(1 - D, ON), g * 0.3); ev(b + n, MID, c(1 - D, TRANS), min(1.4, g + 0.3))

def make(song, plan, k0):
    E, boost = [], []
    cur = [0.0]                                               # time offset of the section being painted
    def ev(b, et, i, f=1.0): E.append(dict(b=round(b + k0 + cur[0], 4), et=et, i=int(i), f=round(float(f), 2)))
    def col(c, kind): return kind + (4 if c else 0)
    def alloff(b):
        for et in (BACK, RING, LL, RL, MID): ev(b, et, 0, 0)
    # opening: darkness, then a soft glow just before the first section
    E += [dict(b=0.0, et=et, i=0, f=0.0) for et in (BACK, RING, LL, RL, MID)] + [dict(b=0.0, et=LS, i=1, f=1.0), dict(b=0.0, et=RS, i=1, f=1.0)]
    first = plan['sections'][0]['start_bar'] * 4                    # the stage appears slowly before the first note
    ev(max(-k0, first - 7), BACK, col(0, ON), 0.03); ev(first - 0.25, BACK, col(0, TRANS), 0.3)
    sil = plan.get('silences', []); prev_boost = False
    dark = lambda b: any(a <= b < z for a, z in sil)
    for si, sec in enumerate(plan['sections']):
        cur[0] = sec.get('offset', 0.0); s0, s1 = sec['start_bar'] * 16, sec['end_bar'] * 16; en = sec['energy']; b0 = s0 / 4; b1 = s1 / 4
        N = {k: norm_layer(song, k, s0, s1) for k in LAYERS}; n = min(len(v) for v in N.values())
        A = si % 2                                                # main colour of the section, flips every section
        bo = bool(sec.get('boost', en >= 0.8))
        if bo != prev_boost: boost.append(dict(b=round(b0 + k0, 4), o=bo)); prev_boost = bo
        if en >= 0.35: ev(b0, SPIN, 1)
        if en >= 0.6: ev(b0, ZOOM, 1)
        sp = 1 + round(en * 3); ev(b0, LS, sp); ev(b0, RS, max(1, sp - 1) if en < 0.8 else sp + 1)
        side = 0; mode = 'low' if en < 0.45 else 'mid' if en < 0.75 else 'high'
        if mode == 'low':
            alloff(b0)
            for bar in range(sec['start_bar'], sec['end_bar']):   # breathing glow, one gesture per bar
                b = bar * 4.0; c = (bar // 2) % 2 ^ A; up = 0.35 + 0.6 * en
                if dark(b): continue
                ev(b, BACK, col(c, ON), up * 0.5); ev(b + 2, BACK, col(c, TRANS), up); ev(b + 3.75, BACK, col(c, TRANS), up * 0.35)
                if (bar - sec['start_bar']) % 4 == 0: ev(b, MID, col(1 - A, ON), 0.35); ev(b + 15.5, MID, col(1 - A, TRANS), 0.15)     # windows stay softly lit
            for i in range(n):
                b = (s0 + i) / 4
                if dark(b): continue
                if N['vocal'][i] > 0.45 or (N['other'][i] > 0.75 and N['vocal'][i] < 0.1 and i % 4 == 0):
                    ev(b, LL if side == 0 else RL, col(A if side else 1 - A, FADE), 0.45 + 0.5 * en); side ^= 1
                elif N['snare'][i] > 0.7 and i % 4 == 0: ev(b, MID, col(A, FADE), 0.55)
        else:
            lastv = -9; D = A                                         # D = dominant colour of this section
            for i in range(n):
                s = s0 + i; b = s / 4; bar = s // 16; pos = s % 16
                if dark(b): continue
                k, sn, h, v, o = (N[q][i] for q in ('kick', 'snare', 'hat', 'vocal', 'other')); g = 0.35 + 0.68 * en if mode == 'mid' else 0.7 + 0.45 * en
                phrase = pos == 0 and (bar - sec['start_bar']) % 4 == 0
                if phrase:                                            # big hit: back-to-front stagger
                    ev(b, MID, col(D, FLASH), g + 0.1); ev(b + 1 / 16, BACK, col(D, FLASH), g + 0.1) if b not in plan.get('accents', []) else None; ev(b + 1 / 8, RING, col(D, FLASH), g + 0.1); ev(b, SPIN, 1)
                    ev(b + 0.625, MID, 0, 0); ev(b + 0.6875, RING, 0, 0)
                    if i: ev(b, LS, sp + (bar // 4) % 2); ev(b, RS, sp + 1 - (bar // 4) % 2)
                    if mode == 'high' and (bar - sec['start_bar']) % 8 == 0: ev(b, ZOOM, 1)
                elif k > 0.45 and pos % 2 == 0:                      # kick -> road lights
                    if mode == 'high': ev(b, MID, col(D, FLASH), g); ev(b + 0.375, MID, col(D, ON), 0.25)
                    else: ev(b, MID, col(D, FADE), g)
                if sn > 0.5 and pos % 4 == 0 and pos % 16 != 0:      # backbeat -> rings, accent colour
                    ev(b, RING, col(1 - D, FLASH if mode == 'high' else FADE), g)
                    if mode == 'high': ev(b + 0.625, RING, 0, 0)
                    if pos == 12 and (mode == 'high' or bar % 2): ev(b, SPIN, 1)
                    if pos == 12 and mode == 'high' and bar % 2: ev(b, LS, sp); ev(b, RS, sp)        # re-aim the lasers on a hit
                elif sn > 0.55 and pos % 2 == 0 and pos % 4 != 0: ev(b, RING, col(D, FADE), g * 0.65)
                if pos in (0, 8) and not phrase:                     # chords -> back lasers, sustained glow
                    hi = mode == 'high'; ev(b, BACK, col(D, ON), g * (0.8 if hi else 0.5)); ev(b + 1.75, BACK, col(D, TRANS), g * (0.4 if hi else 0.15))
                if v > 0.35 and b - lastv >= 0.49:                   # syllables -> side lasers, alternating
                    ev(b, LL if side == 0 else RL, col(D if v < 0.85 else 1 - D, FADE), g * (0.7 + 0.3 * min(1, v))); side ^= 1; lastv = b
                elif v < 0.1 and o > 0.5 and pos % 4 == 0 and b - lastv > 1.4:   # riff -> both lasers
                    ev(b, LL, col(D, FADE), g * 0.85); ev(b, RL, col(1 - D, FADE), g * 0.85)
        if si + 1 < len(plan['sections']) and plan['sections'][si + 1]['energy'] - en >= 0.2:   # tension, then blackout before the drop
            b = b1 - 4
            if not dark(b):
                E[:] = [e for e in E if not (b + k0 + 3.2 <= e['b'] < b1 + k0 and e['et'] <= 4)]
                ev(b, BACK, col(A, ON), 0.15); ev(b + 3, BACK, col(A, TRANS), 1.0)
                for q in range(3): ev(b + q, LS, min(6, sp + q)); ev(b + q, RS, min(6, sp + q))
                alloff(b1 - 0.75)
    cur[0] = 0.0; tail = plan['sections'][-1]['end_bar'] * 4.0 + plan['sections'][-1].get('offset', 0.0); trail = min([a for a, z in sil if z > tail] + [tail])
    big = {x['start_bar'] * 4 for x in plan['sections'] if x['energy'] >= 0.95}
    for q, b in enumerate(plan.get('accents', [])):                 # drops: everything at once, colours mirrored from one drop to the next
        for et in (BACK, MID, LL, RL): ev(b, et, col((0 if et in (BACK, LL) else 1) ^ (q % 2), FADE if b >= trail - 1 and et != BACK else FLASH), 1.2)
        ev(b, SPIN, 1)
        if b in big: ev(b, RING, col(q % 2, FLASH), 1.2); ev(b + 1.5, RING, 0, 0); ev(b, ZOOM, 1); ev(b + 2, ZOOM, 1)
    for a, z in sil:
        if z <= tail: alloff(a)
    E[:] = [e for e in E if e['b'] <= trail + k0 or e['et'] > 4]      # the ending rings out with the music
    if plan['sections'][-1]['energy'] < 0.45:                       # a whisper ends in window light, not in a flash
        ev(trail + 1, BACK, col(0, TRANS), 0.35); ev(trail, MID, col(0, ON), 0.3); ev(trail + 7, MID, col(0, TRANS), 0.0)
    else: ev(trail, BACK, col(0, ON), 0.7)
    ev(trail + 7, BACK, col(0, TRANS), 0.0); ev(trail, LS, 1); ev(trail, RS, 1)
    paint(E, ev, song, plan, k0)
    # one event per light & instant: the last written wins (accents > fills)
    d = {}
    for e in E: d[(e['b'], e['et'])] = e
    for et in range(5):                                             # an off right after a lit event reads as flicker: let it fade instead
        L = sorted((e for e in d.values() if e['et'] == et), key=lambda e: e['b'])
        for x, y in zip(L, L[1:]):
            if y['i'] == 0 and x['i'] != 0 and y['b'] - x['b'] < 0.2: d.pop((y['b'], et))
    last = (plan['map_end'] * 1000 / song.ms if 'map_end' in plan else (song.duration - song.beat0) * 1000 / song.ms + k0) - 0.3       # nothing may outlive the audio
    for e in d.values(): e['b'] = min(e['b'], round(last, 4))
    return dict(events=sorted((e for e in d.values() if e['b'] >= 0), key=lambda e: (e['b'], e['et'])), boost=boost)
