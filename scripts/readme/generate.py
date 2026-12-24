#!/usr/bin/env python3
"""The animated cover of the README, as one self-contained SVG. Python 3.10+, standard library only.

    python generate.py --map "Example - Four Words/NormalStandard.dat" --name "Beat Saber Agent"

png.py makes the two pictures without motion from the same scene; glyphs.json holds the letters, see glyphs.py.

What it tells: a prompt asks for a map of a song. The line under the file name runs on, bends into the distance and
becomes the edge of the track. On the beat the caret turns into a small cube that rides this line to the horizon and
comes back as a note to cut. The hands do what the sung words say: "open", "fly", "hold on", "together". Everything
that belongs to the song is amber, and a small note marks what is sung: the file, the words, the word "lyrics" in the
sentence, and the lights along the track, which rise in a wave with every word.

What is real: every cube (lane, row, colour, cut direction, moment) and the trail of the held note are read from the
example map, level Normal, beats 24 to 40 at 125 BPM. The phrase ends with both hands up and starts with both cutting
down, so the loop closes by itself. The perspective is a true one: a point (x, y, z) metres lands at x/z, y/z and is
written as keyframes that stay within a few pixels. Drawn by hand: how a free hand travels between two cuts.

Two kinds of animation, on purpose. Things that repeat one movement (lines of the floor, lights along the track, small
cubes, sparks, the caret) are CSS and share their keyframes. Cubes, sabers, trails and words are SMIL, because not every
browser can animate the shape of a path in CSS and because parts that touch must run on the same clock. Both kinds sit
in the group .m, which people who ask for less motion never see: they get the group .s, one still moment.
"""
import argparse
import html
import json
import math
import re
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME, PROMPT, SONG = 'Beat Saber Agent', 'map ', 'my-song.mp3'

# ---------------------------------------------------------------- time, in beats of the map
BPM, FIRST, BEATS = 125.0, 24.0, 16
SPB = 60 / BPM
LOOP = BEATS * SPB
OPENING, STILL = 28.62, 35.94                                                  # the first frame; the moment for every picture without motion
WORDS = {'open': (24, 25.5), 'fly': (28, 29.4), 'hold on': (32, 35.6), 'together': (36, 37.2)}         # sung from, until
# ---------------------------------------------------------------- space, in metres; the eye is at (0, EYE, 0)
EYE, ZH, PX = 1.65, 1.8, 172.0                                                # eye height, distance of the cut, px per metre there
SPEED = 1.6                                                                   # metres per beat
LANE, ROW0, ROW, CUBE = 0.6, 0.75, 0.55, 0.5
AHEAD = 8.0                                                                   # beats a cube is in sight before its cut
EDGE = 2 * LANE                                                               # half the width of the track
# ---------------------------------------------------------------- colour
LEFT = dict(body='#ff5c1f', deep='#c2340c', side='#8f2408', top='#ff8a4a', dark='#5e1804', glow='#ff7a35')
RIGHT = dict(body='#14c0cc', deep='#07818f', side='#06606e', top='#5fe3e0', dark='#033c47', glow='#2bd6dc')
CREAM, MINT, PALE, INK = '#fff6df', '#8fe6df', '#cdeeea', '#0b2028'
AMBER = '#ffc561'                                                             # the song: its file, its voice, its words
# one line each, in pieces of one colour; the last two are the promise
SENTENCE = ((('Give your AI agent a song.', PALE),), (('Get a Beat Saber map', CREAM),), (('that moves to the ', CREAM), ('lyrics.', AMBER)))


@dataclass(frozen=True)
class Layout:
    """One canvas, in px. The text column (name, sentence, prompt) is centred on its height; everything else hangs on the horizon."""
    width: int
    height: int
    horizon: tuple                                                            # the vanishing point
    left: int                                                                 # the text column: its edge
    column: int                                                               # and the width that the name may fill
    name: int                                                                 # sizes of the letters; the name may end up smaller
    sentence: int
    prompt: int
    corners: int                                                              # radius of the corners of the picture


COVER = Layout(width=1280, height=560, horizon=(888, 292), left=60, column=444, name=152, sentence=42, prompt=37, corners=22)
SOCIAL = Layout(width=1280, height=640, horizon=(946, 322), left=64, column=540, name=184, sentence=51, prompt=45, corners=0)


# ================================================================ small tools
def lerp(a, b, t): return a + (b - a) * t
def clamp(t, a=0.0, b=1.0): return min(b, max(a, t))
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def lane(x): return (x - 1.5) * LANE
def row(y): return ROW0 + y * ROW


def spring(t, speed=9.0, damping=.52):
    """0 to 1 with a small overshoot; t in seconds"""
    return 0 if t <= 0 else 1 - math.exp(-damping * speed * t) * math.cos(speed * math.sqrt(1 - damping * damping) * t)


def direction(d):
    """unit vector of a cut direction of the map format"""
    x, y = ((0, 1), (0, -1), (-1, 0), (1, 0), (-1, 1), (1, 1), (-1, -1), (1, -1))[d]
    return x / math.hypot(x, y), y / math.hypot(x, y)


def project(x, y, z):
    """metres -> px from the vanishing point"""
    k = ZH / z * PX
    return x * k, (EYE - y) * k


def depth(beat, now):
    """how far away something is that reaches the player at `beat`"""
    return ZH + SPEED * (beat - now)


def ticks(a, b, step):
    n = max(2, math.ceil((b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def fmt(v, digits=1):
    """shortest way to write a number"""
    s = f'{v:.{digits}f}'
    if digits: s = s.rstrip('0').rstrip('.')
    if s in ('-0', ''): return '0'
    return s.replace('0.', '.', 1) if s.startswith(('0.', '-0.')) else s


def numbers(digits): return lambda v: ' '.join(fmt(c, digits) for c in v)
def colour(v): return '#' + ''.join(f'{round(clamp(c, 0, 255)):02x}' for c in v)
def rgb(code): return [int(code[i:i + 2], 16) for i in (1, 3, 5)]


def polygon(v, digits=0):
    """flat list x0 y0 x1 y1 ... -> closed path, relative, rounded to whole px or finer"""
    v = [round(c, digits) for c in v]
    return f'M{joined(v[:2], digits)}l{joined([v[i] - v[i - 2] for i in range(2, len(v))], digits)}z'


def fine_polygon(v): return polygon(v, 1)


def joined(v, digits=0):
    """numbers of a path, with a space only where it is needed"""
    return ''.join(n if i == 0 or n[0] == '-' else ' ' + n for i, n in enumerate(fmt(c, digits) for c in v))


def sickle(v):
    """flat list x0 y0 x1 y1 ... of an outline that goes out along one side and comes back along the other -> closed path, both sides smooth"""
    points = [(round(v[i]), round(v[i + 1])) for i in range(0, len(v), 2)]
    half, path = len(points) // 2, ''
    for (x, y), *between, last in (points[:half], points[half:]):
        path += f'{"L" if path else "M"}{joined((x, y))}q'
        for i, (ax, ay) in enumerate(between):                                 # a curve through the middle between two points, bent by the points
            bx, by = last if i == len(between) - 1 else (round((ax + between[i + 1][0]) / 2), round((ay + between[i + 1][1]) / 2))
            steps = joined((ax - x, ay - y, bx - x, by - y))
            path += steps if i == 0 or steps[0] == '-' else ' ' + steps
            x, y = bx, by
    return path + 'z'


# ================================================================ a small SVG tree with sampled motion
def simplify(samples, tolerance):
    """Drop every sample that a straight line between its neighbours already gives within `tolerance`."""
    keep, stack = {0, len(samples) - 1}, [(0, len(samples) - 1)]
    while stack:
        a, b = stack.pop()
        (ta, va), (tb, vb) = samples[a], samples[b]
        worst, at = tolerance, None
        for i in range(a + 1, b):
            t, v = samples[i]
            u = (t - ta) / (tb - ta) if tb > ta else 0
            error = max(abs(lerp(p, q, u) - r) for p, q, r in zip(va, vb, v))
            if error > worst: worst, at = error, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [samples[i] for i in sorted(keep)]


def value_at(samples, beat):
    """value on the circle of the loop; before the first and after the last sample it holds"""
    t = samples[0][0] + (beat - samples[0][0]) % BEATS
    for (ta, va), (tb, vb) in zip(samples, samples[1:]):
        if t <= tb: return [lerp(p, q, (t - ta) / (tb - ta) if tb > ta else 1) for p, q in zip(va, vb)]
    return samples[-1][1]


def clock(birth):
    """start time, never positive, so that the cycle of something born at this beat is under way when the file opens"""
    phase = (birth - OPENING) % BEATS
    return fmt((phase - BEATS) * SPB if phase else 0, 3) + 's'


class Track:
    """A movement that many elements share, each at its own moment: one CSS @keyframes. Beats count from the birth of the element."""
    def __init__(self, name, attribute, samples, write, tolerance):
        self.name, self.attribute, self.samples, self.write = name, attribute, simplify(samples, tolerance), write

    def css(self):
        start = self.samples[0][0]
        stops = [(fmt((t - start) / BEATS * 100, 2) + '%', self.write(v, 'px')) for t, v in self.samples]
        stops[-1] = (stops[-1][0] + ',100%', stops[-1][1])
        return f'@keyframes {self.name}{{' + ''.join(f'{at}{{{self.attribute}:{value}}}' for at, value in stops) + '}'


# how a track writes its value, as CSS (unit px) and as an attribute (no unit)
def scale(v, unit): return f'scale({fmt(v[0], 4)})'
def shade(v, unit): return fmt(v[0], 2)
def ride(v, unit): return f'translate({fmt(v[0])}{unit},{fmt(v[1])}{unit})scale({fmt(v[2], 3)})'
def glide(v, unit): return f'translate({fmt(v[0])}{unit},0)scale({fmt(v[1], 2)})'


class Node:
    """An SVG element. `move` adds a SMIL animation of its own, `follow` lets it run on shared CSS tracks, `alive` limits its life."""
    def __init__(self, tag, *kids, **attrs):
        self.tag, self.kids = tag, list(kids)
        self.attrs = {k.rstrip('_').replace('_', '-'): v for k, v in attrs.items()}
        self.motions, self.tracks, self.birth, self.span = [], (), 0, None

    def add(self, *kids):
        self.kids += kids
        return kids[0]

    def move(self, attribute, samples, write, tolerance, transform=None):
        self.motions.append((attribute, transform, simplify(samples, tolerance), write))
        return self

    def follow(self, birth, *tracks):
        self.birth, self.tracks = birth, tracks
        return self

    def alive(self, start, end):
        self.span = (start, end)
        return self

    def svg(self, beat, still=False):
        """the element as text; its plain attributes are its state at `beat`, `still` leaves the animations out"""
        attrs, body, transforms = dict(self.attrs), [], []
        cycle = f'dur="{fmt(LOOP, 3)}s" begin="%s" repeatCount="indefinite"/>'
        if self.span:
            start, end = self.span
            on = (beat - start) % BEATS < end - start
            if still and not on: return ''
            if not still:
                attrs['visibility'] = 'visible' if on else 'hidden'
                body.append('<animate attributeName="visibility" calcMode="discrete" values="visible;hidden" '
                            f'keyTimes="0;{fmt((end - start) / BEATS, 4)}" {cycle % clock(start)}')
        for track in self.tracks:
            attrs[track.attribute] = track.write(value_at([(self.birth + t, v) for t, v in track.samples], beat), '')
        if self.tracks and not still:
            attrs |= {'class': self.tracks[-1].name, 'style': f'animation-delay:{clock(self.birth + self.tracks[0].samples[0][0])}'}
        for attribute, transform, samples, write in self.motions:
            now = write(value_at(samples, beat))
            if transform: transforms.append(f'{transform}({now})')
            else: attrs[attribute] = now
            if still: continue
            start = samples[0][0]
            times, values = [(t - start) / BEATS for t, _ in samples], [write(v) for _, v in samples]
            assert times == sorted(times) and times[-1] < 1 + 1e-6, f'{self.tag} {attribute}: keyframes out of order'
            if times[-1] < .99995:
                times.append(1)
                values.append(values[-1])
            kind = f'animate attributeName="{attribute}"'
            if transform: kind = f'animateTransform attributeName="transform" type="{transform}"' + ' additive="sum"' * (len(transforms) > 1)
            body.append(f'<{kind} values="{";".join(values)}" keyTimes="{";".join(fmt(clamp(t), 4) for t in times)}" {cycle % clock(start)}')
        if transforms: attrs['transform'] = ''.join(transforms)
        inner = ''.join(body) + ''.join(k.svg(beat, still) for k in self.kids)
        return f'<{self.tag}' + ''.join(f' {k}="{v}"' for k, v in attrs.items()) + (f'>{inner}</{self.tag}>' if inner else '/>')


# ================================================================ the map
def load(path):
    """cubes and trails of the loop: b beat, h hand (0 left), x lane, y row, d cut direction"""
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    def inside(items): return sorted((i for i in items if FIRST <= i['b'] < FIRST + BEATS), key=lambda i: (i['b'], i['c']))
    notes = [dict(b=n['b'], h=n['c'], x=n['x'], y=n['y'], d=n['d']) for n in inside(data['colorNotes'])]
    trails = [dict(b=s['b'], h=s['c'], x=s['x'], y=s['y'], d=s['d'], push=s['mu'],
                   end=s['tb'], end_x=s['tx'], end_y=s['ty'], end_d=s['tc'], end_push=s['tmu']) for s in inside(data['sliders'])]
    return notes, trails


def trail_point(trail, u):
    """(x, y, beat) on the trail of a held note, u from 0 to 1: the game's cubic, its middle points pushed along the cuts"""
    (ax, ay), (bx, by), reach = direction(trail['d']), direction(trail['end_d']), 2.5
    p = lane(trail['x']), row(trail['y'])
    q = lane(trail['end_x']), row(trail['end_y'])
    c = p[0] + ax * trail['push'] * reach * .82, p[1] + ay * trail['push'] * reach * .82
    d = q[0] - bx * trail['end_push'] * reach, q[1] - by * trail['end_push'] * reach
    m = 1 - u
    x, y = (m ** 3 * p[i] + 3 * m * m * u * c[i] + 3 * m * u * u * d[i] + u ** 3 * q[i] for i in (0, 1))
    return x, y, trail['b'] + (3 * u * u - 2 * u ** 3) * (trail['end'] - trail['b'])


def trail_at(trail, beat):
    """how much of the trail has passed at this beat, 0 to 1"""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if trail_point(trail, mid)[2] < beat else (lo, mid)
    return lo


# ================================================================ the two hands
# where a free hand is between its cuts: beat, metres outwards from the middle, metres up
REST = (((24.45, 1.52, .36), (25.6, 1.62, .98), (26.9, .85, .72), (28.7, 1.02, 2.50), (29.8, 1.10, 2.25), (31.5, -.72, .36), (32.3, -.30, .32),
         (33.55, .98, 1.55), (34.6, 1.45, 2.05), (35.4, .95, 2.15), (36.5, .16, .24), (37.5, .75, .42), (39.0, .95, 2.05), (39.55, .62, 2.2)),
        ((24.45, 1.52, .36), (25.6, 1.62, .98), (26.9, .85, .72), (28.7, 1.02, 2.50), (29.4, 1.05, 2.30), (30.5, .92, .34), (31.4, .45, .30),
         (36.5, .16, .24), (37.0, -.12, .28), (38.0, .02, 1.95), (38.9, .55, 2.15), (39.5, .62, 2.2)))


def hands(notes, trails):
    """for each hand a function beat -> (x, y): the tip of the saber in the plane of the cut. It goes through every cube along its cut
    and rides the trail of a held note; the rest is a smooth curve through REST."""
    tips = []
    for h, side in ((0, -1), (1, 1)):
        held = [t for t in trails if t['h'] == h]
        points = [(b, side * x, y, None) for b, x, y in REST[h]]
        points += [(n['b'], lane(n['x']), row(n['y']), tuple(3.3 * c for c in direction(n['d']))) for n in notes if n['h'] == h]
        points.sort()
        points = [(p[0] - BEATS, *p[1:]) for p in points[-3:]] + points + [(p[0] + BEATS, *p[1:]) for p in points[:3]]
        curve = []
        for i, (b, x, y, speed) in enumerate(points):
            if speed is None:                                                 # a rest point: move on towards the next one, unhurried
                before, after = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
                pace = .28 / max(.2, after[0] - before[0])
                speed = (after[1] - before[1]) * pace, (after[2] - before[2]) * pace
            curve.append((b, (x, y), speed))

        def tip(beat, curve=curve, held=held):
            beat = FIRST + (beat - FIRST) % BEATS
            for t in held:
                if t['b'] <= beat <= t['end']: return trail_point(t, trail_at(t, beat))[:2]
            (a, p, v), (b, q, w) = next(pair for pair in zip(curve, curve[1:]) if pair[0][0] <= beat <= pair[1][0])
            u = (beat - a) / (b - a)
            return tuple((2 * u ** 3 - 3 * u * u + 1) * p[i] + (u ** 3 - 2 * u * u + u) * (b - a) * v[i]
                         + (3 * u * u - 2 * u ** 3) * q[i] + (u ** 3 - u * u) * (b - a) * w[i] for i in (0, 1))
        tips.append(tip)
    return tips


def blade(h, tip, beat):
    """px of the hand and of the tip: x, y, x, y"""
    side, (x, y) = (-1, 1)[h], tip(beat)
    follow = .42 if y > 1.3 else .30                                           # the hand follows the tip, more when it goes up
    return *project(side * .30 + (x - side * .6) * .30, 1.03 + (y - 1.3) * follow, .84), *project(x, y, ZH)


def saber(h, tip):
    """a blade of light from the hand to the tip: one drawing, 100 long, that is placed, turned and stretched"""
    def pose(beat):
        ax, ay, bx, by = blade(h, tip, beat)
        return ax, ay, math.degrees(math.atan2(bx - ax, ay - by)), math.hypot(bx - ax, by - ay) / 100
    poses = [(b, pose(b)) for b in ticks(FIRST, FIRST + BEATS, .05)]
    return (Node('use', href='#blade' + 'LR'[h]).move('transform', [(b, p[:2]) for b, p in poses], numbers(0), .8, 'translate')
            .move('transform', [(b, p[2:3]) for b, p in poses], numbers(1), .25, 'rotate')
            .move('transform', [(b, (1, p[3])) for b, p in poses], numbers(2), .012, 'scale'))


def swing(note, tip):
    """The light that a cut leaves in the air: the strip that the upper part of the blade has just swept. It is as wide as that part at the
    blade and runs out to a point behind it. Three thin layers make it brighter towards the tip; only the blade itself is solid."""
    hand, cut, parts = note['h'], note['b'], 6
    start, hold, gone = (cut - .42, cut + .35, cut + 1.0) if cut in [a for a, _ in WORDS.values()] else (cut - .36, cut + .15, cut + .6)
    group = Node('g', fill=(LEFT, RIGHT)[hand]['glow']).alive(start, gone)
    for reach, alpha in ((.62, '.2'), (.34, '.25'), (.12, '.45')):
        def strip(t):
            tail, tips, inner = lerp(start, t, smooth((t - hold) / (gone - hold))), [], []
            for i in range(parts + 1):
                (ax, ay, bx, by), k = blade(hand, tip, lerp(tail, t, i / parts)), reach * i / parts
                tips += [bx, by]
                inner = [lerp(bx, ax, k), lerp(by, ay, k)] + inner
            return tips + inner
        group.add(Node('path', opacity=alpha).move('d', [(t, strip(t)) for t in ticks(start, gone, .04)], sickle, 4))
    return group


# ================================================================ cubes and the trail
HALF = CUBE / 2 * PX


def cube(note, far):
    """A cube on its way. `far` until two beats before the cut, then near: two layers keep the nearer cube in front although time is a circle."""
    hand, cut, split = 'LR'[note['h']], note['b'], note['b'] - 2.0
    x, y = project(lane(note['x']), row(note['y']), ZH)
    start, end = (cut - AHEAD, split) if far else (split, cut)
    beats = ticks(start, end, .05)
    group = Node('g').alive(start, end)
    if far: group.move('opacity', [(start, [0]), (start + 1.6, [1]), (end, [1])], numbers(2), .01)
    plane = group.add(Node('g').move('transform', [(t, [ZH / depth(cut, t)]) for t in beats], numbers(4), .0014, 'scale'))
    plane.add(Node('ellipse', cx=fmt(x), cy=fmt(EYE * PX), rx=74, ry=15, fill=f'url(#floor{hand})'))      # its light on the floor
    tilted = note['d'] >= 4                                                    # a diagonal cut comes as a cube standing on its corner
    e = HALF * math.sqrt(2) if tilted else HALF
    corners = [(x, y - e), (x + e, y), (x, y + e), (x - e, y)] if tilted else [(x - e, y - e), (x + e, y - e), (x + e, y + e), (x - e, y + e)]
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        nx, ny = by - ay, ax - bx                                              # outward normal of this side
        if nx * (ax + bx) + ny * (ay + by) >= -1: continue                     # it looks away from the eye

        def side(t):
            r = depth(cut, t) / (depth(cut, t) + CUBE * .92)
            return ax, ay, bx, by, bx * r, by * r, ax * r, ay * r
        plane.add(Node('path', fill=f'url(#{"top" if ny < -.5 * abs(nx) else "side"}{hand})').move('d', [(t, side(t)) for t in beats], polygon, 1.1))
    plane.add(face(note, f'translate({fmt(x)} {fmt(y)})'))
    return group


def face(note, transform):
    """the front of a cube with its arrow"""
    dx, dy = direction(note['d'])
    turn = fmt(math.degrees(math.atan2(dx, dy)) + 180, 0)
    return Node('g', Node('use', href='#cube' + 'LR'[note['h']], **({'transform': 'rotate(45)'} if note['d'] >= 4 else {})),
                Node('use', href='#arrow', transform=f'rotate({turn})'), transform=transform)


def halves(note):
    """a clean cut: the cube opens along the swing, both halves show the bright inside, turn and fall"""
    hand, paint, cut, life, a = 'LR'[note['h']], (LEFT, RIGHT)[note['h']], note['b'], 1.05, CUBE / 2
    dx, dy = direction(note['d'])
    px, py = -dy, dx
    group = Node('g').alive(cut, cut + life)
    near, back = [(0, -a, -a), (a, -a, -a), (a, a, -a), (0, a, -a)], [(0, -a, a), (a, -a, a), (a, a, a), (0, a, a)]
    rim, inside = [*near, *reversed(back)], [near[0], near[3], back[3], back[0]]
    arrow = [(0, -.19, -a), (.17, -.19, -a), (0, -.03, -a)]
    for s in (-1, 1):
        def place(u, v, z, t):
            """u: away from the cut, v: along the swing, z: into the scene, metres from the middle of the half; t beats after the cut"""
            sec = t * SPB
            turn, roll, shrink = -1.5 * sec, -s * .9 * sec, 1 - smooth((t / life - .5) / .5)
            u, v, z = (u - a / 2) * shrink, v * shrink, z * shrink
            u, z = u * math.cos(turn) + z * math.sin(turn), -u * math.sin(turn) + z * math.cos(turn)        # the inside turns to the player
            qx, qy = u * s * px + v * dx, u * s * py + v * dy
            qx, qy = qx * math.cos(roll) - qy * math.sin(roll), qx * math.sin(roll) + qy * math.cos(roll)
            away = s * (a / 2 + .03 + 1.1 * sec)
            x = lane(note['x']) + px * away + dx * sec + qx
            y = row(note['y']) + py * away + dy * sec - 3.2 * sec * sec + qy
            return project(x, y, ZH + a + z - .5 * sec)

        def shape(points): return lambda t: [c for p in points for c in place(*p, t)]

        def facing(t):
            """the inside, folded to a line while it looks away"""
            v = shape(inside)(t)
            area = sum(v[i] * v[(i + 3) % 8] - v[(i + 2) % 8] * v[i + 1] for i in (0, 2, 4, 6))
            return v if area * s > 0 else v[:4] + v[2:4] + v[:2]
        half = group.add(Node('g'))
        for fill, points, tolerance in ((paint['side'], shape(rim), 2.2), (f'url(#inside{hand})', facing, 2.0),
                                        (f'url(#front{hand})', shape(near), 1.8), (CREAM, shape(arrow), 1.8)):
            half.add(Node('path', fill=fill).move('d', [(cut + t, points(t)) for t in ticks(0, life, .09)], polygon, tolerance))
    return group


def ribbon(trail):
    """the held note: a ribbon of light in true perspective, eaten up as the saber rides it"""
    paint, start, end, parts = (LEFT, RIGHT)[trail['h']], trail['b'] - AHEAD + .6, trail['end'], 20

    def band(now, width):
        first, upper, lower = trail_at(trail, now) if now > trail['b'] else 0.0, [], []
        def spot(u): x, y, beat = trail_point(trail, clamp(u)); return project(x, y, depth(beat, now))
        for i in range(parts + 1):
            u = lerp(first, 1, i / parts)
            (x, y), p, q = spot(u), spot(u - .01), spot(u + .01)
            length = math.dist(p, q) or 1
            w = width / 2 * ZH / depth(trail_point(trail, u)[2], now)
            nx, ny = -(q[1] - p[1]) / length * w, (q[0] - p[0]) / length * w
            upper += [x + nx, y + ny]
            lower = [x - nx, y - ny] + lower
        return upper + lower
    beats = ticks(start, end - .02, .1)
    group = Node('g').alive(start, end).move('opacity', [(start, [0]), (start + 2, [1]), (end - .2, [1]), (end, [0])], numbers(2), .01)
    group.add(Node('path', fill=paint['body'], stroke=paint['glow'], stroke_opacity='.25', stroke_width=14, stroke_linejoin='round')
              .move('d', [(t, band(t, 20)) for t in beats], fine_polygon, .8))
    group.add(Node('path', fill=CREAM).move('d', [(t, band(t, 8)) for t in beats], fine_polygon, .8))
    return group


GLINT = Track('glint', 'transform', [(t, [90 * (1 - (1 - t / .7) ** 2), 1 - t / .7]) for t in ticks(0, .7, .07)], glide, .02)


def sparks(trail, tip):
    """what flies off the tip for as long as the note is held: short strokes, each thrown in its own direction from where the tip was"""
    group = Node('g', stroke=CREAM, stroke_width=6, stroke_linecap='round')
    for i in range(round((trail['end'] - trail['b'] - 1) / .13)):
        beat = trail['b'] + .15 + .13 * i
        x, y = project(*tip(beat), ZH)
        group.add(Node('g', Node('path', d='M10 0h13').follow(beat, GLINT), transform=f'translate({fmt(x, 0)} {fmt(y, 0)})rotate({i * 137 % 360})')
                  .alive(beat, beat + .7))
    return group


# ================================================================ letters
GLYPHS = json.loads((HERE / 'glyphs.json').read_text(encoding='utf-8'))        # 1000 units per em, see glyphs.py
WIDTHS = sorted(int(w) for w in GLYPHS['display'])


def commands(path): return [(c, [int(n) for n in v.split()]) for c, v in re.findall(r'([MLQZ])([-\d ]*)', path)]


def display(char, width):
    """[advance, commands] of a heavy letter at any width between the stored ones"""
    width = clamp(width, WIDTHS[0], WIDTHS[-1])
    lo, hi = max(w for w in WIDTHS if w <= width), min(w for w in WIDTHS if w >= width)
    (adv, a), (bdv, b), u = GLYPHS['display'][str(lo)][char], GLYPHS['display'][str(hi)][char], (width - lo) / (hi - lo) if hi > lo else 0
    return lerp(adv, bdv, u), [(c, [round(lerp(p, q, u)) for p, q in zip(v, w)]) for (c, v), (_, w) in zip(commands(a), commands(b))]


def plain(table, char):
    adv, path = GLYPHS[table][char]
    return adv, commands(path)


def outline(cmds, dx=0):
    """relative path, y downwards"""
    out, x, y, last, start = '', 0, 0, '', (0, 0)
    for c, v in cmds:
        if c == 'Z':
            out, last, (x, y) = out + 'z', '', start
            continue
        v = [n + dx if i % 2 == 0 else n for i, n in enumerate(v)]
        steps = [round(n) if c == 'M' else round(n - (x if i % 2 == 0 else y)) for i, n in enumerate(v)]
        steps = [n if i % 2 == 0 else -n for i, n in enumerate(steps)]
        out += c if c == 'M' else c.lower() if c != last else ''
        out += ''.join(str(n) if n < 0 or (i == 0 and c != last) else f' {n}' for i, n in enumerate(steps))
        last, (x, y) = c, v[-2:]
        if c == 'M': start = x, y
    return out


def advances(text, width):
    """[advance of every heavy letter, kerned], in em"""
    pairs = [GLYPHS['kerning'].get(text[i:i + 2], 0) * width / 80 for i in range(len(text))]
    return [(display(c, width)[0] + k) / 1000 for c, k in zip(text, pairs)]


def set_line(glyphs, x, y, size, fill):
    """one line of fixed text, [(advance, commands)], as a single path -> (svg, width)"""
    pen, path = 0, ''
    for adv, cmds in glyphs:
        path += outline(cmds, pen)
        pen += adv
    return f'<path fill="{fill}" transform="translate({fmt(x)} {fmt(y)})scale({fmt(size / 1000, 5)})" d="{path}"/>', pen * size / 1000


def fit_name(name, layout):
    """The name fills the column: letters as high as allowed, narrower when it is long, smaller only after that. It may break at spaces and
    after hyphens into two or three lines, as late as possible, when that makes the letters larger. -> (size, letter width, lines)"""
    def fit(lines):
        def length(width): return max(sum(advances(line, width)) for line in lines)
        narrow, wide = 58.0, 96.0
        size = min(layout.name / (1, 1.38, 2)[len(lines) - 1], layout.column / length(narrow))
        for _ in range(20):
            mid = (narrow + wide) / 2
            narrow, wide = (mid, wide) if length(mid) * size <= layout.column else (narrow, mid)
        return size, narrow, lines
    marks = [m.end() for m in re.finditer('[ -]', name)]
    ways = [fit([name[a:b].strip() for a, b in zip((0, *cuts), (*cuts, None))]) for n in range(3) for cuts in combinations(marks, n)]
    largest = max(size for size, _, _ in ways)
    return max((way for way in ways if way[0] > .92 * largest), key=lambda way: (-len(way[2]), len(way[2][0])))


def text_column(fitted, layout):
    """name, sentence and prompt -> (svg, where the line under the file name starts, where the caret stands, height of that line)"""
    size, width, lines = fitted
    small, ask = layout.sentence, layout.prompt
    ups = .675 * size + .9 * size * (len(lines) - 1)                           # from the top of the capitals to the last baseline of the name
    downs = small * (1.82 + 1.14 * (len(SENTENCE) - 1)) + ask * 2.4            # from there to the line under the file name
    y, out = layout.height * .495 + (ups - downs) / 2, ''
    for i, line in enumerate(reversed(lines)):
        glyphs = [display(c, width) for c in line]
        out += set_line([(a * 1000, g[1]) for a, g in zip(advances(line, width), glyphs)], layout.left, y - .9 * size * i, size, CREAM)[0]

    def pieces(table, runs, x, y, size):
        """text in several colours -> (svg, where it ends)"""
        out = ''
        for words, tint in runs:
            path, length = set_line([plain(table, c) for c in words], x, y, size, tint)
            out, x = out + path, x + length
        return out, x
    y += .68 * small
    for line in SENTENCE:
        y += 1.14 * small
        out += pieces('text', line, layout.left + 2, y, small)[0]
    y += 1.86 * ask
    sign, middle = ask * 1.2, y - .37 * ask                                    # the prompt sign is a cube
    out += (f'<g transform="translate({fmt(layout.left + 3 + sign / 2)} {fmt(middle)})scale({fmt(sign / (2 * HALF), 3)})">'
            f'<use href="#cubeL"/><path d="M-11-21L11 0L-11 21" fill="none" stroke="{CREAM}" stroke-width="13" '
            'stroke-linecap="round" stroke-linejoin="round"/></g>')
    typed, start = pieces('mono', [(PROMPT, PALE)], layout.left + 3 + sign + ask * .42, y, ask)
    file, end = pieces('mono', [(SONG, AMBER)], start + ask * .72, y, ask)
    caret = end + ask * .22
    out += (f'{typed}<use href="#note" fill="{AMBER}" transform="translate({fmt(start)} {fmt(y)})scale({fmt(ask * .0084, 3)})"/>{file}'
            f'<rect class="caret" x="{fmt(caret)}" y="{fmt(middle - ask * .56)}" '
            f'width="{fmt(ask * .5)}" height="{fmt(ask * 1.12)}" rx="2" fill="{CREAM}"/>')
    return out, start, caret + ask * .5, y + ask * .54


# ================================================================ sung words: each one does what it says
BASE = -139                                                                    # baseline, px from the vanishing point


def spread(text, size, width, middle=0.0, gap=0.0):
    """letters in a row around `middle` -> [(x, advance)], px"""
    row_ = [a * size for a in advances(text, width)]
    x, places = middle - (sum(row_) + gap * (len(row_) - 1)) / 2, []
    for a in row_:
        places.append((x, a))
        x += a + gap
    return places


def bend(x, advance, y, lift):
    """a letter on a line whose ends go up by `lift` at 300 px from the middle -> x, y, degrees"""
    m = x + advance / 2
    turn = -math.atan(2 * lift * m / 300 ** 2)
    return m - advance / 2 * math.cos(turn), y - lift * (m / 300) ** 2 - advance / 2 * math.sin(turn), math.degrees(turn)


def sung(text, beat, span, pose, alpha, size, tint=None):
    """letters that move one by one, after a small note that marks them as sung. pose(t) -> [(x, baseline, degrees, scale x, scale y, letter
    width)], t in beats since the word began"""
    word = Node('g', fill=AMBER).alive(beat + span[0], beat + span[1])
    beats = ticks(*span, .075)
    poses = [(t, pose(t)) for t in beats]
    word.move('opacity', [(beat + t, [alpha(t)]) for t in beats], numbers(2), .012)

    def before(p):
        """where the note stands: on the line of the first letter, a little in front of it"""
        x, y, turn = p[0][0], p[0][1], math.radians(p[0][2])
        return x - .37 * size * math.cos(turn), y - .37 * size * math.sin(turn)
    note = Node('use', href='#note', transform=f'scale({fmt(.0048 * size, 3)})')
    word.add(Node('g', note).move('transform', [(beat + t, before(p)) for t, p in poses], numbers(1), .5, 'translate'))
    for i, char in enumerate(text):
        if char == ' ': continue
        mine = [(beat + t, p[i]) for t, p in poses]
        letter = word.add(Node('path'))
        if tint: letter.move('fill', [(beat + t, tint(i, t)) for t in beats], colour, 3)
        letter.move('transform', [(b, p[:2]) for b, p in mine], numbers(1), .5, 'translate')
        if any(abs(p[2]) > .05 for _, p in mine): letter.move('transform', [(b, p[2:3]) for b, p in mine], numbers(1), .2, 'rotate')
        letter.move('transform', [(b, [s * size / 1000 for s in p[3:5]]) for b, p in mine], numbers(4), .0009, 'scale')
        letter.move('d', [(b, p[5:6]) for b, p in mine], lambda v, char=char: outline(display(char, v[0])[1]), 4)
    return word


def word_open(largest):
    """drops with both hands and opens sideways with them, letter from letter"""
    size = min(122, largest)

    def pose(t):
        k = spring((t + .04) * SPB)
        width, y = lerp(62, 104, clamp(k, 0, 1.08)), BASE - 60 * max(0, -t / .35) ** 2 + 8 * k
        return [(*bend(x, a, y, -20 * k), 1, 1, width) for x, a in spread('open', size, width, 0, lerp(-4, 38, k) + 5 * max(0, t))]
    return sung('open', WORDS['open'][0], (-.35, 3.2), pose, lambda t: smooth((t + .35) / .22) * (1 - smooth((t - 2.6) / .55)), size)


def word_fly(largest):
    """shot up between the hands, spreads its wings, leaves through the top"""
    size = min(132, largest)

    def pose(t):
        letters = []
        for i, (x, a) in enumerate(spread('fly', size, 84, -4, 10)):
            late = t - .09 * i
            k = spring((late + .1) * SPB, 8)
            y = BASE + 2 + 150 * (1 - k) - 9 * max(0, late) - 210 * smooth((late - 1.55) / 1.5) ** 1.4
            letters.append((*bend(x, a, y, 60 * clamp(k, 0, 1.1)), 1, lerp(1.3, 1, clamp(k)), 84))
        return letters
    return sung('fly', WORDS['fly'][0], (-.1, 2.9), pose, lambda t: smooth((t + .1) / .2) * (1 - smooth((t - 2.3) / .5)), size)


def word_hold_on(largest):
    """its two o's stretch for as long as the note is held and snap back when it ends; the blade goes up between the two words"""
    size, middle, room = min(118, largest), lane(2) * PX, 28

    def pose(t):
        k, held, freed = spring((t + .08) * SPB), clamp(t / 3.2) ** .75, smooth((t - 3.2) / .25)
        wide, pulled = lerp(lerp(58, 150, held), 84, freed), lerp(lerp(1, 1.4, held), 1, freed)
        shapes = [(wide, pulled) if c == 'o' else (70, 1) for c in 'hold on']
        adv = [advances(c, w)[0] * size * s for c, (w, s) in zip('hold on', shapes)]
        x, y, letters = middle - room - sum(adv[:4]), BASE + lerp(60, 0, k) + 10 * freed, []
        for i, (a, (width, stretch)) in enumerate(zip(adv, shapes)):
            letters.append((x, y, 0, stretch, 1, width))
            x = middle + room if i == 4 else x + a
        return letters
    return sung('hold on', WORDS['hold on'][0], (-.08, 3.65), pose, lambda t: smooth((t + .08) / .2) * (1 - smooth((t - 3.35) / .3)), size)


def word_together(largest):
    """one half comes with each hand, in its colour; they meet on the beat and become one, gone before a hand cuts alone again"""
    text, size = 'together', min(116, largest)

    def pose(t):
        apart = 105 * max(0, (-t - .1) / .3) ** 1.3                           # a blink before the beat they are one word
        hit = math.exp(-4 * t) * math.cos(7 * t) if t >= 0 else 0              # the shock when they meet
        width, y = 80 - 15 * hit, BASE + 4 - 6 * hit
        return [(x + (-apart if i < 4 else apart), y, 0, 1, 1 + .07 * hit, width) for i, (x, _) in enumerate(spread(text, size, width))]

    def tint(i, t):
        own = rgb((LEFT if i < 4 else RIGHT)['top'])
        return [lerp(lerp(p, q, smooth((t - .15) / .3)), r, smooth((t - .5) / .4)) for p, q, r in zip(own, rgb(CREAM), rgb(AMBER))]
    return sung(text, WORDS[text][0], (-.35, 1.55), pose, lambda t: smooth((t + .35) / .2) * (1 - smooth((t - 1.15) / .4)), size, tint)


# ================================================================ the stage
COMING = ticks(-9, .4, .05)                                                    # beats before something passes the player
COME = Track('come', 'transform', [(t, [ZH / depth(0, t)]) for t in COMING], scale, .001)
LINE = Track('line', 'opacity', [(-9, [0]), (-5, [.3]), (0, [.3]), (.05, [0]), (.4, [0])], shade, .001)
BAR = Track('bar', 'opacity', [(-9, [0]), (-5.5, [1]), (.4, [1])], shade, .001)
SHY = Track('shy', 'opacity', [(-9, [0]), (-5.5, [1]), (-1.9, [1]), (-.5, [0]), (.4, [0])], shade, .001)  # left bars leave the text alone


def wave(passing, now):
    """How far the bar that passes the player at `passing` stands up, 0 to 1. Every sung word starts a wave next to the player that runs away
    along the track and lasts as long as the word."""
    run, level = 9.0, 0.0                                                      # metres per beat
    for a, b in WORDS.values():
        for start in (a - BEATS, a, a + BEATS):
            hit = start + max(0, depth(passing, start)) / (run + SPEED)
            level = max(level, smooth((now - hit + .1) / .25) * (1 - smooth((now - hit - (b - a - 1)) / .9)))
    return level


def stage(low):
    """(what stands behind the floor, the floor). `low` is the lower edge of the picture."""
    ground, edge, song, floor = EYE * PX, EDGE * PX, Node('g', stroke_width=10, stroke_linecap='round'), Node('g')
    for i in range(BEATS * 2):                                                 # the song stands along the track, two bars a beat
        beat, x, rest, high = FIRST + i / 2, fmt(1.95 * PX, 0), 14 + 14 * (i % 2 == 0), PX * (1.0 + .45 * math.cos(i * 2.4))
        levels = [(t, wave(beat, t)) for t in (beat + c for c in COMING[::2])]
        pair = Node('g', *[Node('path', d=f'M{side}{x} {fmt(ground, 0)}v-300').follow(beat, track) for side, track in (('-', SHY), ('', BAR))])
        pair.move('stroke-dasharray', [(t, [lerp(rest, high, v), 999]) for t, v in levels], numbers(0), 4)
        pair.move('stroke', [(t, [lerp(p, q, v) for p, q in zip(rgb('#4fa8a4'), rgb(AMBER))]) for t, v in levels], colour, 8)
        song.add(pair.follow(beat, COME))
    floor.add(Node('path', d=polygon([0, 0, EDGE * low / EYE, low, -EDGE * low / EYE, low]), fill='url(#floor)'))
    for i in range(BEATS):
        across = Node('path', d=f'M{fmt(-edge)} {fmt(ground)}H{fmt(edge)}', stroke=MINT, stroke_width=5 if i % 4 == 0 else 3)
        floor.add(across.follow(FIRST + i, COME, LINE))
    for i in range(-2, 3):
        x, w, outer = i * LANE * low / EYE, 3.2 if abs(i) == 2 else 1.6, abs(i) == 2
        floor.add(Node('path', d=polygon([0, 0, x + w, low, x - w, low]), fill=MINT, opacity='.75' if outer else '.3'))
    return song, floor


TRAVEL = 4                                                                     # beats a small cube needs from the caret to the horizon


def leaving(note):
    """the beat at which the caret sends off the small cube of this note, so that it is at the horizon when the note appears there"""
    return note['b'] - AHEAD - TRAVEL + .16 * note['h']


def wire(notes, x0, x1, y):
    """The line under the file name (it starts at x0, the caret ends at x1) runs on over the ground, bends and becomes the left edge of the
    track. On the beat small cubes leave the caret along it, one for every cube of the map, with its colour and arrow: they are the notes
    that come back. -> (the line, the small cubes, the two tracks they follow)"""
    z, corner = EYE * ZH * PX / y, .9
    def ground(x): return x * z / (ZH * PX)                                     # px at this height -> metres
    bent, edge, (jx, jy) = project(-EDGE - corner * .8, 0, z)[0], project(-EDGE, 0, z)[0], project(-EDGE, 0, z + corner)
    nx, ny = (1.75 * c / math.hypot(jx, jy) for c in (-jy, jx))                 # half the width of the line, across the edge of the track
    line = Node('g', Node('path', d=f'M{fmt(x0)} {fmt(y)}H{fmt(bent)}Q{fmt(edge)} {fmt(y)} {fmt(jx)} {fmt(jy)}',
                          fill='none', stroke='url(#wire)', stroke_width=3.5, stroke_linecap='round'),
                Node('path', d=fine_polygon([0, 0, jx + nx, jy + ny, jx - nx, jy - ny]), fill=MINT))
    begin, turn, far = ground(x1 + 24), -EDGE - corner * .4, depth(AHEAD, 0)
    total = turn - begin + far - z

    def position(t):
        way = total * (t / TRAVEL) ** 1.15
        over = clamp((way - (turn - begin) + corner / 2) / corner)              # round the corner
        x = min(begin + way, turn) if way < turn - begin else turn
        x, deep = lerp(x, -EDGE, smooth(over)), z + max(0, way - (turn - begin))
        px, py = project(x, .14, deep)
        return px, py, z / deep * smooth(t / .25)
    path = Track('ride', 'transform', [(t, position(t)) for t in ticks(0, TRAVEL, .04)], ride, .25)
    seen = Track('fade', 'opacity', [(0, [1]), (TRAVEL * .8, [1]), (TRAVEL, [0])], shade, .001)
    cargo = Node('g', *[Node('g', face(n, f'scale({fmt(.28 * ZH / z * PX / (2 * HALF), 3)})'))
                        .follow(leaving(n), path, seen) for n in notes])
    return line, cargo, (path, seen)


# ================================================================ the picture
def gradient(name, *stops, kind='linear', **attrs):
    """stops: (offset, colour) or (offset, colour, opacity)"""
    def faint(alpha): return f' stop-opacity="{alpha[0]}"' if alpha else ''
    marks = ''.join(f'<stop offset="{at}" stop-color="{tint}"{faint(alpha)}/>' for at, tint, *alpha in stops)
    return f'<{kind}Gradient id="{name}"' + ''.join(f' {k}="{v}"' for k, v in attrs.items()) + f'>{marks}</{kind}Gradient>'


def defs(layout, x0):
    """drawings and paints that are used more than once; x0 is where the line under the file name starts"""
    out, e = [], fmt(2 * HALF)
    for hand, c in (('L', LEFT), ('R', RIGHT)):
        glow = c['glow']
        out += [gradient('front' + hand, (0, c['top']), (.3, c['body']), (1, c['deep']), x2='.35', y2=1),
                gradient('side' + hand, (0, c['side']), (1, c['dark'])),
                gradient('top' + hand, (0, c['top']), (1, c['deep']), x1=0, y1=1, x2=0, y2=0),
                gradient('inside' + hand, (0, CREAM), (1, c['top'])),
                gradient('floor' + hand, (0, glow, .55), (1, glow, 0), kind='radial'),
                gradient('halo' + hand, (0, glow, .55), (.3, glow, .26), (.65, glow, .07), (1, glow, 0), kind='radial'),
                f'<g id="cube{hand}"><rect x="-{fmt(HALF)}" y="-{fmt(HALF)}" width="{e}" height="{e}" rx="9" fill="url(#front{hand})"/>'
                f'<rect x="-38" y="-38" width="76" height="76" rx="6" fill="none" stroke="{c["top"]}" stroke-width="2" opacity=".7"/></g>',
                f'<g id="blade{hand}"><ellipse cy="-50" rx="46" ry="66" fill="url(#halo{hand})"/>'
                f'<path d="M-9.5 0L-4.7-98Q0-103 4.7-98L9.5 0z" fill="{c["body"]}"/><path d="M-4.5 0L-2-97Q0-100 2-97L4.5 0z" fill="{CREAM}"/>'
                f'<path d="M-11 0H11L15 40H-15z" fill="url(#grip)"/><path d="M-11 0H11L11.6 5H-11.6z" fill="{c["body"]}"/>'
                f'<path d="M-13 20H13L13.3 23H-13.3z" fill="{c["deep"]}"/></g>']
    low = fmt(layout.height - layout.horizon[1])
    out += [f'<path id="arrow" d="M-25-29H25L0-9z" fill="{CREAM}" stroke="{CREAM}" stroke-width="8" stroke-linejoin="round"/>',
            '<path id="note" d="M27-100h11c3 18 29 23 23 54c-5-14-13-19-23-20v53a19 15-18 1 1-11-14z"/>',
            gradient('grip', (.55, INK), (1, INK, 0), x2=0, y2=1),
            gradient('back', (0, '#06303c'), (.5, '#0b4e59'), (1, '#041a22'), x2=0, y2=1),
            gradient('sky', (0, '#fff0c4', .85), (.1, '#f6d99a', .5), (.3, '#4fb3a8', .36), (.6, '#2a9a9c', .2), (1, '#0c5560', 0), kind='radial'),
            gradient('floor', (0, '#0e4c56', 0), (.25, '#08333e', .85), (1, '#03161d'), gradientUnits='userSpaceOnUse', x2=0, y2=low),
            gradient('wire', (.45, AMBER), (.75, MINT), gradientUnits='userSpaceOnUse', x1=fmt(x0), x2=0),
            f'<clipPath id="frame"><rect width="{layout.width}" height="{layout.height}" rx="{layout.corners}"/></clipPath>']
    return '<defs>' + ''.join(out) + '</defs>'


def stylesheet(tracks, notes):
    """Shared movements, the caret and the switch for people who ask for less motion. `tracks`: the groups of tracks that elements follow."""
    cycle = f'{fmt(LOOP, 3)}s linear infinite'
    css = ''.join(track.css() for track in dict.fromkeys(track for group in tracks for track in group))
    css += ''.join(f'.{group[-1].name}{{animation:' + ','.join(f'{track.name} {cycle}' for track in group) + '}' for group in tracks)
    off = sorted({(n['b'] - AHEAD - TRAVEL - OPENING) % BEATS for n in notes})   # the caret is gone for half a beat: it became the cube that leaves
    blink = ''.join(f'{fmt(t / BEATS * 100, 2)}%{{opacity:0}}{fmt((t + .5) / BEATS * 100, 2)}%{{opacity:1}}' for t in off)
    css += f'@keyframes caret{{0%{{opacity:1}}{blink}}}.caret{{animation:caret {fmt(LOOP, 3)}s step-end infinite}}'
    css += '.s{display:none}@media(prefers-reduced-motion:reduce){*{animation:none!important}.m{display:none}.s{display:inline}}'
    return f'<style>{css}</style>'


TITLE = 'give your AI agent a song, get a Beat Saber map that moves to the lyrics'
ABOUT = ('A prompt asks for a map of my-song.mp3. The line under the file name runs into a track in perspective, and cubes come back along it on the '
         'beat. Two sabers of light cut them and do what the sung words say: they open on "open", go up on "fly", follow a trail of light on '
         '"hold on" and meet on "together".')


def picture(name, notes, trails, layout, still=False):
    """the whole file; `still` leaves out everything that moves"""
    (cx, cy), fitted = layout.horizon, fit_name(name, layout)
    text, start, caret, under = text_column(fitted, layout)
    song, floor = stage(layout.height - cy)
    line, cargo, along = wire(notes, start - cx, caret - cx, under - cy)
    tips = hands(notes, trails)
    def distance(item): return -((item['b'] - 28) % BEATS)                    # farther things first; the circle is cut where nothing overlaps
    order = sorted(notes, key=distance)
    coming = [ribbon(i) if 'end' in i else cube(i, True) for i in sorted(trails + notes, key=distance)]
    words = [word(.82 * fitted[0]) for word in (word_open, word_fly, word_hold_on, word_together)]       # never larger than the name
    held = [(t['b'], t['h']) for t in trails]                                  # there the trail of the note is the light, not the swing
    scene = Node('g', song, Node('ellipse', rx=470, ry=215, fill='url(#sky)'), floor, line, cargo, *coming,
                 *[sparks(t, tips[t['h']]) for t in trails], *words, *[cube(n, False) for n in order],
                 *[swing(n, tips[n['h']]) for n in notes if (n['b'], n['h']) not in held], *[saber(h, tips[h]) for h in (0, 1)],
                 *[halves(n) for n in notes], transform=f'translate({cx} {cy})')
    size = f'width="{layout.width}" height="{layout.height}"'
    styles = stylesheet(((COME,), (BAR,), (SHY,), (COME, LINE), (GLINT,), along), notes)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {layout.width} {layout.height}" {size} role="img" aria-labelledby="title about">'
            f'<title id="title">{html.escape(name)}: {TITLE}</title><desc id="about">{ABOUT}</desc>'
            + ('' if still else styles) + defs(layout, start - cx)
            + f'<g clip-path="url(#frame)"><rect {size} fill="url(#back)"/>'
            + ('' if still else f'<g class="m">{scene.svg(OPENING)}</g>') + f'<g class="s">{scene.svg(STILL, still=True)}</g>{text}</g></svg>')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--map', required=True, help='NormalStandard.dat of the example map (format v3)')
    parser.add_argument('--name', default=NAME, help='name of the project: one to three words, or parts with hyphens')
    parser.add_argument('--out', default=str(HERE / 'cover.svg'))
    options = parser.parse_args()
    if missing := set(options.name) - set(GLYPHS['text']): parser.error(f'glyphs.json has no letter for {" ".join(sorted(missing))}')
    notes, trails = load(options.map)
    svg = picture(options.name, notes, trails, COVER)
    Path(options.out).write_text(svg, encoding='utf-8')
    print(f'{options.out}: {len(svg.encode()) / 1000:.0f} kB, {len(notes)} cubes, {len(trails)} trail, loop {LOOP:.2f} s')


if __name__ == '__main__':
    main()
