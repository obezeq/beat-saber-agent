#!/usr/bin/env python3
"""Aggregate statistics over a folder of human-made Beat Saber maps.

Usage (run isolated, the corpus is untrusted data):
    python3 -I corpus_stats.py CORPUS_DIR OUT_DIR [--tables tables.md]

CORPUS_DIR/<map id>/ holds the *.dat files of one map plus _meta.json (BeatSaver API
record + "_audioDuration" measured from the ogg). Only aggregate numbers are written.

Reads Info v2 / v4 and difficulty v2 / v3 / v4, including BPM events (v2 type 100,
v3 bpmEvents, v4 AudioData bpmData regions). ChroMapper/MMA2 customData BPM changes are
editor-only (note beats stay in base-BPM beats), so they are ignored on purpose.

Conventions
  hand 0 = red/left, 1 = blue/right. Cut dirs: 0 up 1 down 2 left 3 right 4 up-left
  5 up-right 6 down-left 7 down-right 8 dot.
  "right frame": left-hand data mirrored (lane -> 3-lane, 2<->3, 4<->5, 6<->7).
  swing = same-hand notes chained with <= 70 ms between neighbours; represented by its
  head note (the note the saber meets first).
"""
import bisect
import collections
import json
import math
import os
import re
import sys

DIFFS = ["Easy", "Normal", "Hard", "Expert", "ExpertPlus"]
MIRROR_D = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4, 6: 7, 7: 6, 8: 8}
VEC = {0: (0, 1), 1: (0, -1), 2: (-1, 0), 3: (1, 0), 4: (-.7071, .7071), 5: (.7071, .7071),
       6: (-.7071, -.7071), 7: (.7071, -.7071), 8: (0, 0)}
ANG = {1: 0, 7: 45, 3: 90, 5: 135, 0: 180, 4: 225, 2: 270, 6: 315}  # clockwise-ish wheel
SWING_MS = 70.0
SIMUL_MS = 12.0
GAP_MS = [("lt200", 200), ("200-300", 300), ("300-450", 450), ("450-700", 700), ("gt700", 1e9)]
BEATS = [(1/8, "1/8"), (1/6, "1/6"), (1/4, "1/4"), (1/3, "1/3"), (3/8, "3/8"), (1/2, "1/2"), (2/3, "2/3"),
         (3/4, "3/4"), (1, "1"), (1.25, "1.25"), (1.5, "1.5"), (1.75, "1.75"), (2, "2"), (2.5, "2.5"), (3, "3"),
         (3.5, "3.5"), (4, "4")]


# ------------------------------------------------------------------ reading
def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def find(d, name):
    p = os.path.join(d, os.path.basename(name))
    if os.path.exists(p):
        return p
    for f in os.listdir(d):
        if f.lower() == os.path.basename(name).lower():
            return os.path.join(d, f)
    return None


class Clock:
    """beat -> seconds, from (beat, bpm) change points or v4 sample regions."""

    def __init__(self, bpm, changes=(), regions=None, freq=44100):
        self.pts = []  # (beat, sec, bpm)
        if regions:
            for r in regions:
                sb, eb, si, ei = r.get("sb", 0), r.get("eb", 0), r.get("si", 0), r.get("ei", 0)
                if eb > sb and ei > si:
                    self.pts.append((sb, si / freq, (eb - sb) * 60 * freq / (ei - si)))
        else:
            t, b, cur = 0.0, 0.0, bpm
            ch = sorted((x, m) for x, m in changes if m and m > 0)
            if not ch or ch[0][0] > 0:
                self.pts.append((0.0, 0.0, bpm))
            for x, m in ch:
                t += (x - b) * 60 / cur
                b, cur = x, m
                self.pts.append((x, t, m))
        if not self.pts:
            self.pts = [(0.0, 0.0, bpm)]
        self.keys = [p[0] for p in self.pts]

    def sec(self, beat):
        i = max(0, bisect.bisect_right(self.keys, beat + 1e-9) - 1)
        b, t, m = self.pts[i]
        return t + (beat - b) * 60 / m


def parse_info(d):
    info = load(find(d, "Info.dat"))
    out = []
    if "_difficultyBeatmapSets" in info:
        bpm = float(info["_beatsPerMinute"])
        for s in info["_difficultyBeatmapSets"]:
            if s.get("_beatmapCharacteristicName") != "Standard":
                continue
            for b in s["_difficultyBeatmaps"]:
                cd = b.get("_customData") or {}
                out.append(dict(diff=b["_difficulty"], file=b["_beatmapFilename"], light=None,
                                njs=float(b.get("_noteJumpMovementSpeed") or 0),
                                off=float(b.get("_noteJumpStartBeatOffset") or 0),
                                req=cd.get("_requirements") or []))
        return info.get("_version"), bpm, out, None
    bpm = float(info["audio"]["bpm"])
    for b in info["difficultyBeatmaps"]:
        if b.get("characteristic") != "Standard":
            continue
        cd = b.get("customData") or {}
        out.append(dict(diff=b["difficulty"], file=b["beatmapDataFilename"], light=b.get("lightshowDataFilename"),
                        njs=float(b.get("noteJumpMovementSpeed") or 0),
                        off=float(b.get("noteJumpStartBeatOffset") or 0), req=cd.get("requirements") or []))
    a = find(d, info["audio"].get("audioDataFilename") or "AudioData.dat")
    return info.get("version"), bpm, out, (load(a) if a else None)


def parse_diff(d, meta, bpm, audio):
    """-> dict(notes[(sec,beat,x,y,hand,dir)], bombs, walls, arcs, chains, events{type:n}, bookmarks)"""
    B = load(find(d, meta["file"]))
    ver = str(B.get("version") or B.get("_version") or "2")
    notes, bombs, walls, arcs, chains = [], [], [], [], []
    ev = collections.Counter()
    et = []  # seconds of every lighting event
    cd = B.get("customData") or B.get("_customData") or {}
    if ver.startswith("2") or "_notes" in B:
        ch = [(e["_time"], e.get("_floatValue") or 0) for e in B.get("_events") or [] if e.get("_type") == 100]
        ck = Clock(bpm, ch)
        for n in B.get("_notes") or []:
            if (n.get("_customData") or {}).get("_fake"):
                continue
            row = (n["_time"], n["_lineIndex"], n["_lineLayer"], n["_type"], n["_cutDirection"])
            (bombs if row[3] == 3 else notes).append(row)
        for o in B.get("_obstacles") or []:
            crouch = o.get("_type") == 1
            y, h = (2, 3) if crouch else (0, 5)
            if o.get("_type") == 2:
                y, h = o.get("_lineLayer", 0), o.get("_height", 5)
            walls.append((o["_time"], o["_lineIndex"], y, o.get("_width", 1), h, o.get("_duration", 0)))
        arcs = [(s.get("_headTime", 0), s.get("_tailTime", 0)) for s in B.get("_sliders") or []]
        for e in B.get("_events") or []:
            if e.get("_type") not in (14, 15, 100):
                ev[f"basic_{e.get('_type')}"] += 1
                et.append(ck.sec(e.get("_time", 0)))
    elif ver.startswith("3"):
        ck = Clock(bpm, [(e.get("b", 0), e.get("m", 0)) for e in B.get("bpmEvents") or []])
        g = lambda o, *k: tuple(o.get(q, 0) for q in k)
        notes = [g(n, "b", "x", "y", "c", "d") for n in B.get("colorNotes") or []]
        bombs = [g(n, "b", "x", "y") for n in B.get("bombNotes") or []]
        walls = [g(o, "b", "x", "y", "w", "h", "d") for o in B.get("obstacles") or []]
        arcs = [g(o, "b", "tb") for o in B.get("sliders") or []]
        chains = [g(o, "b", "tb") for o in B.get("burstSliders") or []]
        for e in B.get("basicBeatmapEvents") or []:
            if e.get("et", 0) not in (14, 15, 100):
                ev[f"basic_{e.get('et', 0)}"] += 1
                et.append(ck.sec(e.get("b", 0)))
        ev["boost"] += len(B.get("colorBoostBeatmapEvents") or [])
        for k, lab in (("lightColorEventBoxGroups", "group_color"), ("lightRotationEventBoxGroups", "group_rotation"),
                       ("lightTranslationEventBoxGroups", "group_translation"), ("vfxEventBoxGroups", "group_fx")):
            ev[lab] += len(B.get(k) or [])
            et += [ck.sec(e.get("b", 0)) for e in B.get(k) or []]
    else:
        reg = (audio or {}).get("bpmData")
        ck = Clock(bpm, regions=reg, freq=(audio or {}).get("songFrequency") or 44100)
        nd, bd, od = B.get("colorNotesData") or [], B.get("bombNotesData") or [], B.get("obstaclesData") or []
        for n in B.get("colorNotes") or []:
            q = nd[n.get("i", 0)]
            notes.append((n.get("b", 0), q.get("x", 0), q.get("y", 0), q.get("c", 0), q.get("d", 0)))
        bombs = [(n.get("b", 0), 0, 0) for n in B.get("bombNotes") or []]
        for o in B.get("obstacles") or []:
            q = od[o.get("i", 0)]
            walls.append((o.get("b", 0), q.get("x", 0), q.get("y", 0), q.get("w", 0), q.get("h", 0), q.get("d", 0)))
        arcs = [(o.get("hb", 0), o.get("tb", 0)) for o in B.get("arcs") or []]
        chains = [(o.get("hb", 0), o.get("tb", 0)) for o in B.get("chains") or []]
        lp = find(d, meta["light"]) if meta.get("light") else None
        L = load(lp) if lp else {}
        td = L.get("basicEventsData") or []
        for e in L.get("basicEvents") or []:
            ev[f"basic_{td[e.get('i', 0)].get('t', 0)}"] += 1
            et.append(ck.sec(e.get("b", 0)))
        ev["boost"] += len(L.get("colorBoostEvents") or [])
        names = {1: "group_color", 2: "group_rotation", 3: "group_translation", 4: "group_fx"}
        for e in L.get("eventBoxGroups") or []:
            ev[names.get(e.get("t", 1), "group_other")] += 1
            et.append(ck.sec(e.get("b", 0)))
    good = [(ck.sec(b), b, x, y, c, k % 1000 if k >= 1000 else k) for b, x, y, c, k in notes
            if 0 <= x <= 3 and 0 <= y <= 2 and c in (0, 1) and 0 <= k <= 8]
    good.sort()
    marks = [(ck.sec(m.get("_time", m.get("b", 0)) or 0), str(m.get("_name", m.get("n", "")) or ""))
             for m in (cd.get("_bookmarks") or cd.get("bookmarks") or [])]
    return dict(ver=ver, notes=good, dropped=len(notes) - len(good), bombs=[ck.sec(b[0]) for b in bombs],
                walls=[(ck.sec(w[0]),) + tuple(w[1:]) for w in walls], arcs=[ck.sec(a[0]) for a in arcs],
                chains=[ck.sec(a[0]) for a in chains], events=ev, light_times=sorted(et), bookmarks=sorted(marks))


# ------------------------------------------------------------------ swings
class Swing:
    __slots__ = ("t", "b", "x", "y", "h", "d", "n", "span", "cells")

    def __init__(self, grp):
        self.t, self.b = grp[0][0], grp[0][1]
        self.h, self.n = grp[0][4], len(grp)
        self.span = (grp[-1][0] - grp[0][0]) * 1000
        first = [g for g in grp if (g[0] - grp[0][0]) * 1000 <= SIMUL_MS]
        arrow = [g for g in grp if g[5] != 8]
        d = arrow[0][5] if arrow else 8
        vx, vy = VEC[d]
        # arrow heads win over dots; otherwise the note furthest "behind" along the cut
        head = min(first, key=lambda g: (g[5] == 8 and any(a[5] != 8 for a in first), g[2] * vx + g[3] * vy))
        self.x, self.y, self.d = head[2], head[3], (head[5] if head[5] != 8 or self.span <= SIMUL_MS else d)
        if head[5] == 8 and arrow:
            self.d = d
        self.cells = [(g[2], g[3]) for g in grp]


def swings_of(notes, hand):
    out, cur = [], []
    for n in notes:
        if n[4] != hand:
            continue
        if cur and (n[0] - cur[-1][0]) * 1000 > SWING_MS:
            out.append(Swing(cur))
            cur = []
        cur.append(n)
    if cur:
        out.append(Swing(cur))
    return out


def rf(x, y, d, hand):
    """right-frame tuple"""
    return (x, y, d) if hand == 1 else (3 - x, y, MIRROR_D[d])


def key(p):
    return f"{p[0]},{p[1]},{p[2]}"


def gap_bucket(ms):
    for name, hi in GAP_MS:
        if ms < hi:
            return name
    return "gt700"


def beat_bucket(b):
    if b > 4.3:
        return ">4"
    v, lab = min(BEATS, key=lambda q: abs(q[0] - b))
    return lab if abs(v - b) <= max(0.03, 0.08 * v) else "other"


def turn(d1, d2):
    """angle between consecutive cuts: 180 = perfect flow reversal, 0 = double-directional"""
    a = abs(ANG[d1] - ANG[d2]) % 360
    return min(a, 360 - a)


def windows_peak(times, win):
    best = j = 0
    for i, t in enumerate(times):
        while t - times[j] >= win:
            j += 1
        best = max(best, i - j + 1)
    return best / win


GRID = ((0, "1"), (1, "1"), (.5, "1/2"), (.25, "1/4"), (.75, "1/4"), (1/3, "1/3"), (2/3, "1/3"), (1/6, "1/6"),
        (5/6, "1/6"), (.125, "1/8"), (.375, "1/8"), (.625, "1/8"), (.875, "1/8"))


def grid_label(fr):
    q = min(GRID, key=lambda z: abs(z[0] - fr))
    return q[1] if abs(q[0] - fr) < .02 else "other"


def grid_phase(beats):
    """constant beat offset that best aligns a map to its grid; None if it has no single phase
    (older maps carry a constant offset or editor-only BPM changes)."""
    score = {"1": 1, "1/2": .5, "1/4": .25, "1/3": .1, "1/6": 0, "1/8": 0, "other": -1}
    step = max(1, len(beats) // 1200)
    b = beats[::step]
    if not b:
        return None
    ph = max((i / 200 for i in range(200)), key=lambda p: sum(score[grid_label((x - p) % 1)] for x in b) - (0.001 * len(b) if p else 0))
    return ph if sum(grid_label((x - ph) % 1) == "other" for x in b) / len(b) < .1 else None


def pct(v, p):
    if not v:
        return None
    s = sorted(v)
    k = (len(s) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def summ(v):
    v = [x for x in v if x is not None and not math.isnan(x)]
    if not v:
        return None
    r = {f"p{p}": round(pct(v, p), 4) for p in (10, 25, 50, 75, 90)}
    r["mean"], r["n"] = round(sum(v) / len(v), 4), len(v)
    return r


def share(c):
    t = sum(c.values()) or 1
    return {str(k): round(v / t, 5) for k, v in sorted(c.items(), key=lambda q: -q[1])}


def hjd_of(bpm, njs, off):
    h = 4.0
    while njs * 60 / bpm * h > 17.999:
        h /= 2
    return max(max(h, 1.0) + off, 0.25)


def label(name):
    n = name.strip().lower()
    if n in ("", ".", ".5", "repeat", "loop"):
        return "same"  # sub-marker: continues the previous section
    if re.search(r"pre.?(chorus|coro)|build|^pre[- ]?\d|^pc\d", n):
        return "pre"
    if re.search(r"pre.?verse", n):
        return "other"
    if re.search(r"chorus|chrs|coro|drop|hook|refrain|^c[- ]?\d", n):
        return "chorus"
    if re.search(r"verse|vrs|^v[- ]?\d", n):
        return "verse"
    if re.search(r"bridge|^b[ru][iu]?[dg]g?\d?$|^b[- ]?\d|^br$|^brid", n):
        return "bridge"
    if n.startswith("intro") or n == "start" or "lead in" in n:
        return "intro"
    if "outro" in n or n == "end":
        return "outro"
    return "other"


def alternates(d1, d2, hand):
    """forehand/backhand alternation. Right hand forehand = down, down-left, left, down-right."""
    if hand == 0:
        d1, d2 = MIRROR_D[d1], MIRROR_D[d2]
    return (d1 in (1, 6, 2, 7)) != (d2 in (1, 6, 2, 7))


def sect_stats(notes, sw, B, spans):
    """pooled numbers for a set of [a,b) time spans (one map, one difficulty)"""
    dur = sum(b - a for a, b in spans)
    inside = lambda t: any(a <= t < b for a, b in spans)
    ns = [n for n in notes if inside(n[0])]
    if dur < 8 or not ns:
        return None
    S = [[s for s in sw[h] if inside(s.t)] for h in (0, 1)]
    al = S[0] + S[1]
    lt = [s.t for s in S[0]]
    dbl = 0
    for s in S[1]:
        i = bisect.bisect_left(lt, s.t - SIMUL_MS / 1000)
        if i < len(lt) and lt[i] <= s.t + SIMUL_MS / 1000:
            dbl += 1
    trav, gaps = [], []
    for h in (0, 1):
        for a, b in zip(S[h], S[h][1:]):
            if b.t - a.t < 2.5:
                trav.append(math.hypot(a.x - b.x, a.y - b.y))
                gaps.append((b.t - a.t) * 1000)
    m = max(1, len(al))
    ev = max(1, len(al) - dbl)
    bombs, walls = B["bombs"], B["walls"]
    es = sorted(al, key=lambda s: s.t)
    qb = [b.b - a.b for a, b in zip(es, es[1:]) if (b.t - a.t) * 1000 > SIMUL_MS]
    lights = B["light_times"]
    nl = sum(bisect.bisect_left(lights, b) - bisect.bisect_left(lights, a) for a, b in spans)
    return dict(nps=len(ns) / dur, sps=len(al) / dur, double_events=dbl / ev, multi=sum(s.n > 1 for s in al) / m,
                travel=(sum(trav) / len(trav)) if trav else None, gap_med=pct(gaps, 50), gap_p10=pct(gaps, 10),
                top=sum(s.y == 2 for s in al) / m, outer=sum((s.x in (0, 3)) for s in al) / m,
                cross=sum((s.x <= 1 if s.h else s.x >= 2) for s in al) / m,
                diag=sum(s.d in (4, 5, 6, 7) for s in al) / m, walls=sum(inside(w[0]) for w in walls) * 60 / dur,
                bombs=sum(inside(b) for b in bombs) * 60 / dur,
                arcs=sum(inside(b) for b in B["arcs"]) * 60 / dur, chains=sum(inside(b) for b in B["chains"]) * 60 / dur,
                quarter_runs=sum(g <= .27 for g in qb) / max(1, len(qb)), lights=nl * 60 / dur)


# ------------------------------------------------------------------ main
def main():
    root, outdir = sys.argv[1], sys.argv[2]
    tables = sys.argv[sys.argv.index("--tables") + 1] if "--tables" in sys.argv else None
    M = {d: collections.defaultdict(list) for d in DIFFS}      # per-map scalar metrics
    H = {d: collections.defaultdict(collections.Counter) for d in DIFFS}  # pooled histograms
    P = {d: dict(trans={g[0]: collections.Counter() for g in GAP_MS}, dbl=collections.Counter(),
                 ctx=collections.Counter(), s4=collections.Counter(), s4m=collections.defaultdict(set),
                 e4=collections.Counter(), e4m=collections.defaultdict(set), hand=collections.Counter(),
                 n=collections.Counter()) for d in DIFFS}
    songs, maplist, secrows = [], [], {d: collections.defaultdict(list) for d in DIFFS}
    versions, dropped = collections.Counter(), 0
    for mid in sorted(os.listdir(root)):
        d = os.path.join(root, mid)
        if not os.path.isfile(os.path.join(d, "_meta.json")):
            continue
        meta = load(os.path.join(d, "_meta.json"))
        iv, bpm, diffs, audio = parse_info(d)
        parsed = {}
        for q in diffs:
            if any("noodle" in r.lower() or "mapping ext" in r.lower() for r in q["req"]):
                print("skip (requirements)", mid, q["diff"])
                continue
            if q["diff"] in DIFFS:
                parsed[q["diff"]] = (q, parse_diff(d, q, bpm, audio))
        adur = meta.get("_audioDuration") or meta["metadata"]["duration"]
        s = meta["stats"]
        maplist.append(dict(id=mid, title=meta["name"], song=meta["metadata"]["songName"], artist=meta["metadata"]["songAuthorName"],
                            mapper=meta["uploader"]["name"], bpm=bpm, duration=round(adur, 1), score=s["score"],
                            votes=s["upvotes"] + s["downvotes"], uploaded=meta["uploaded"][:10], tags=meta.get("tags", []),
                            family=meta.get("_family"), curated="curator" in meta, info_version=iv, difficulties=sorted(parsed, key=DIFFS.index)))
        # section labels from whichever difficulty has the richest bookmarks
        marks = max((p[1]["bookmarks"] for p in parsed.values()), key=lambda b: len({label(x[1]) for x in b} & {"chorus", "verse"}) * 1000 + len(b), default=[])
        spans = collections.defaultdict(list)
        cur = "other"
        for i, (t, nm) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else adur
            lb = label(nm)
            cur = cur if lb == "same" else lb
            if spans[cur] and abs(spans[cur][-1][1] - t) < 1e-6:
                spans[cur][-1] = (spans[cur][-1][0], end)
            elif end - t > 1:
                spans[cur].append((t, end))
        labelled = bool(spans["chorus"] and spans["verse"])
        phase = grid_phase([n[1] for _, b in parsed.values() for n in b["notes"]])
        row = dict(id=mid, bpm=bpm, times={})
        for df, (q, B) in parsed.items():
            N = B["notes"]
            versions[f"{df}:{B['ver'][0]}"] += 1
            dropped += B["dropped"]
            if len(N) < 20:
                print("too few notes", mid, df, len(N))
                continue
            m, h, p = M[df], H[df], P[df]
            t0, t1 = N[0][0], N[-1][0]
            span = t1 - t0
            mins = span / 60
            times = [n[0] for n in N]
            sw = [swings_of(N, 0), swings_of(N, 1)]
            allsw = sorted(sw[0] + sw[1], key=lambda z: z.t)
            m["nps_overall"].append(len(N) / span)
            m["nps_audio_length"].append(len(N) / adur)
            m["notes_total"].append(len(N))
            m["peak_nps_4s"].append(windows_peak(times, 4))
            m["peak_nps_8s"].append(windows_peak(times, 8))
            m["swings_per_sec_total"].append(len(allsw) / span)
            m["swings_per_sec_left"].append(len(sw[0]) / span)
            m["swings_per_sec_right"].append(len(sw[1]) / span)
            m["swings_per_sec_per_hand"].append(len(allsw) / span / 2)
            m["peak_sps_per_hand_4s"].append(max(windows_peak([z.t for z in sw[k]], 4) for k in (0, 1) if sw[k]))
            m["right_hand_share"].append(len(sw[1]) / len(allsw))
            hjd = hjd_of(bpm, q["njs"], q["off"])
            m["njs"].append(q["njs"])
            m["offset"].append(q["off"])
            m["half_jump_duration_beats"].append(hjd)
            m["jump_distance"].append(q["njs"] * 60 / bpm * hjd * 2)
            m["reaction_time_ms"].append(hjd * 60000 / bpm)
            m["first_note_sec"].append(t0)
            m["tail_silence_sec"].append(adur - t1)
            for n in N:
                H_ = "R" if n[4] else "L"
                h["note_grid_" + H_][f"{n[2]},{n[3]}"] += 1
                h["note_dir_" + H_][n[5]] += 1
                if phase is not None:
                    h["beat_position"][grid_label((n[1] - phase) % 1)] += 1
            m["dot_note_share"].append(sum(n[5] == 8 for n in N) / len(N))
            m["dot_swing_share"].append(sum(z.d == 8 for z in allsw) / len(allsw))
            far = sum((z.x == 0 if z.h else z.x == 3) for z in allsw)
            inner = sum((z.x <= 1 if z.h else z.x >= 2) for z in allsw)
            m["crossover_far_lane_share"].append(far / len(allsw))
            m["crossover_past_center_share"].append(inner / len(allsw))
            multi = [z for z in allsw if z.n > 1]
            m["multi_note_swing_share"].append(len(multi) / len(allsw))
            m["stack_tower_window_share"].append(sum(z.span <= SIMUL_MS for z in multi) / len(allsw))
            m["slider_share"].append(sum(z.span > SIMUL_MS for z in multi) / len(allsw))
            m["three_plus_note_swing_share"].append(sum(z.n > 2 for z in multi) / len(allsw))
            for a, key_ in (("arcs", "arcs_per_min"), ("chains", "chains_per_min"), ("bombs", "bombs_per_min"), ("walls", "walls_per_min")):
                m[key_].append(len(B[a]) / mins)
            real = [w for w in B["walls"] if w[3] > 0 and w[5] > 0]
            cro = sum(w[2] >= 2 and w[1] <= 1 and w[1] + w[3] >= 3 for w in real)
            dod = sum(w[2] < 2 and w[2] + w[4] > 2 and w[1] <= 2 and w[1] + w[3] >= 2 and not (w[1] <= 1 and w[1] + w[3] >= 3) for w in real)
            m["crouch_walls_per_min"].append(cro / mins)
            m["dodge_walls_per_min"].append(dod / mins)
            m["lighting_events_per_min_total"].append(sum(B["events"].values()) * 60 / adur)
            for k in list(B["events"]) or []:
                if B["events"][k]:
                    h["light_types_present"][k] += 1
            m["_light"].append({k: v * 60 / adur for k, v in B["events"].items()})
            # --- same-hand gaps, turns, transitions
            gaps, travel = [], []
            for k in (0, 1):
                S = sw[k]
                for z in S:
                    h["swing_grid_" + "LR"[k]][f"{z.x},{z.y}"] += 1
                    h["swing_dir_" + "LR"[k]][z.d] += 1
                    h["swing_dir_rightframe"][z.d if k else MIRROR_D[z.d]] += 1
                    r_ = rf(z.x, z.y, z.d, k)
                    h[f"lane_given_dir_rf_{r_[2]}"][r_[0]] += 1
                    h[f"row_given_dir_rf_{r_[2]}"][r_[1]] += 1
                    p["n"]["swings"] += 1
                run = [S[0]] if S else []
                for a, b in zip(S, S[1:]):
                    g = (b.t - a.t) * 1000
                    gaps.append(g)
                    bb = b.b - a.b
                    h["same_hand_gap_beats"][beat_bucket(bb)] += 1
                    gb = gap_bucket(g)
                    ka, kb = rf(a.x, a.y, a.d, k), rf(b.x, b.y, b.d, k)
                    p["trans"][gb][key(ka) + ">" + key(kb)] += 1
                    h["gap_ms_bucket"][gb] += 1
                    travel.append(math.hypot(a.x - b.x, a.y - b.y))
                    if a.d != 8 and b.d != 8:
                        t_ = turn(a.d, b.d)
                        cls = "flow_135_180" if t_ >= 135 else ("turn_90" if t_ == 90 else "reset_0_45")
                        h["turn_all"][cls] += 1
                        h["turn_" + gb][cls] += 1
                    else:
                        h["turn_all"]["involves_dot"] += 1
                        h["turn_" + gb]["involves_dot"] += 1
                    if g > 1500:
                        run = []
                    run.append(b)
                    if len(run) >= 4:
                        sk = ">".join(key(rf(z.x, z.y, z.d, k)) for z in run[-4:])
                        p["s4"][sk] += 1
                        p["s4m"][sk].add(mid)
            m["same_hand_gap_ms_p5"].append(pct(gaps, 5))
            m["same_hand_gap_ms_min"].append(min(gaps))
            m["same_hand_gap_ms_median"].append(pct(gaps, 50))
            m["mean_same_hand_travel_cells"].append(sum(travel) / len(travel))
            arr = [(a, b) for k in (0, 1) for a, b in zip(sw[k], sw[k][1:]) if a.d != 8 and b.d != 8]
            if len(arr) > 10:
                m["parity_flow_share"].append(sum(turn(a.d, b.d) >= 135 for a, b in arr) / len(arr))
                m["parity_flow_or_90_share"].append(sum(turn(a.d, b.d) >= 90 for a, b in arr) / len(arr))
                fb = [alternates(a.d, b.d, a.h) for a, b in arr]
                m["parity_forehand_backhand_alternation"].append(sum(fb) / len(fb))
            # --- density contrast across the song: 16-beat blocks
            bl = 16 * 60 / bpm
            nb_ = int(span // bl)
            if nb_ >= 6:
                den = [sum(t0 + k * bl <= t < t0 + (k + 1) * bl for t in times) / bl for k in range(nb_)]
                mu = sum(den) / nb_
                for q_ in (10, 50, 90):
                    m[f"block16_nps_p{q_}_over_mean"].append(pct(den, q_) / mu)
                row.setdefault("den", {})[df] = [sum(k * bl <= t < (k + 1) * bl for t in times) for k in range(int(adur // bl))]
            pk = max(range(len(times)), key=lambda k: bisect.bisect_left(times, times[k] + 8) - k)
            m["peak_8s_position_in_song"].append(times[pk] / adur)
            # --- two-hand events
            ev, i = [], 0
            while i < len(allsw):
                z = allsw[i]
                if i + 1 < len(allsw) and allsw[i + 1].h != z.h and (allsw[i + 1].t - z.t) * 1000 <= SIMUL_MS:
                    y = allsw[i + 1]
                    l, r = (z, y) if z.h == 0 else (y, z)
                    ev.append(("B", z.t, z.b, l, r))
                    p["dbl"][f"L{l.x},{l.y},{l.d}|R{r.x},{r.y},{r.d}"] += 1
                    if l.d != 8 and r.d != 8:
                        dy = VEC[l.d][1] * VEC[r.d][1]
                        lab = "same_vertical" if dy > 0 else ("opposed_vertical(scissor)" if dy < 0 else "sideways_involved")
                    else:
                        lab = "dot_involved"
                    h["double_type"][lab] += 1
                    h["double_pose"]["mirror_image" if (3 - l.x, l.y, MIRROR_D[l.d]) == (r.x, r.y, r.d) else "asymmetric"] += 1
                    h["double_lane_gap(R-L)"][r.x - l.x] += 1
                    i += 2
                else:
                    ev.append(("R" if z.h else "L", z.t, z.b, z if z.h == 0 else None, z if z.h else None))
                    i += 1
            nb = sum(e[0] == "B" for e in ev)
            m["double_event_share"].append(nb / len(ev))
            m["swings_in_doubles_share"].append(2 * nb / len(allsw))
            m["events_per_sec"].append(len(ev) / span)
            big = 0.0
            band = "90-109" if bpm < 110 else "110-129" if bpm < 130 else "130-149" if bpm < 150 else "150-180"
            m["_band"].append((band, len(N) / span, windows_peak(times, 4)))
            for a, b in zip(ev, ev[1:]):
                bb = b[2] - a[2]
                h["event_gap_beats_bpm_" + band][beat_bucket(bb)] += 1
                h["event_gap_beats"][beat_bucket(bb)] += 1
                if b[1] - a[1] > 1.5:
                    big += b[1] - a[1]
                if bb <= 4.3:
                    p["hand"][f"{a[0]}>{b[0]}@{beat_bucket(bb)}"] += 1
            m["rest_share_gaps_over_1500ms"].append(big / span)
            m["longest_gap_sec"].append(max(b[1] - a[1] for a, b in zip(ev, ev[1:])))
            run = []
            for e in ev:
                if run and e[1] - run[-1][1] > 1.5:
                    run = []
                run.append(e)
                if len(run) >= 4:
                    q4 = run[-4:]
                    flip = next((x[0] == "L" for x in q4 if x[0] != "B"), False)
                    parts = []
                    for x in q4:
                        if x[0] == "B":
                            l, r = (x[3].x, x[3].y, x[3].d), (x[4].x, x[4].y, x[4].d)
                            if flip:
                                l, r = rf(*r, 0), rf(*l, 0)
                            parts.append("L" + key(l) + "|R" + key(r))
                        else:
                            z = x[3] or x[4]
                            c = (z.x, z.y, z.d)
                            hd = z.h
                            if flip:
                                c, hd = rf(*c, 0), 1 - hd
                            parts.append("LR"[hd] + key(c))
                    sk = ">".join(parts)
                    p["e4"][sk] += 1
                    p["e4m"][sk].add(mid)
            # --- opposite-hand context (strictly earlier note within 1 beat)
            for k in (0, 1):
                oth = sw[1 - k]
                ot = [z.t for z in oth]
                for z in sw[k]:
                    j = bisect.bisect_left(ot, z.t - SIMUL_MS / 1000) - 1
                    if j >= 0 and z.b - oth[j].b <= 1.0 + 1e-3:
                        o = oth[j]
                        a_, b_ = ((o.x, o.y, o.d), (z.x, z.y, z.d)) if k == 1 else (rf(o.x, o.y, o.d, 0), rf(z.x, z.y, z.d, 0))
                        p["ctx"][key(a_) + ">" + key(b_)] += 1
            # --- song rows and labelled sections
            row["times"][df] = sorted({round(e[1], 3) for e in ev})
            row.setdefault("ev", {})[df] = [(e[1], grid_label((e[2] - phase) % 1) if phase is not None else None, e[0],
                                             [(z.x, z.y, z.d) for z in e[3:] if z], any(z.n > 1 for z in e[3:] if z)) for e in ev]
            row.setdefault("notes", {})[df] = len(N)
            row.setdefault("swings", {})[df] = len(allsw)
            if labelled:
                if t1 > 0:
                    for lb in ("intro", "verse", "pre", "chorus", "bridge", "outro"):
                        dd = sum(min(e, t1) - max(a, t0) for a, e in spans[lb] if min(e, t1) > max(a, t0))
                        if dd > 6:
                            secrows[df]["section_vs_map_nps_" + lb].append(sum(any(a <= t < e for a, e in spans[lb]) for t in times) / dd / (len(N) / span))
                    ch = [(a, e) for a, e in spans["chorus"] if e - a > 6]
                    if len(ch) > 1:
                        f = [sum(a <= t < e for t in times) / (e - a) for a, e in (ch[0], ch[-1])]
                        if f[0]:
                            secrows[df]["last_over_first_chorus_nps"].append(f[1] / f[0])
                c = sect_stats(N, sw, B, spans["chorus"])
                v = sect_stats(N, sw, B, spans["verse"])
                if c and v:
                    for k in c:
                        if c[k] is not None and v[k] is not None:
                            secrows[df]["chorus_" + k].append(c[k])
                            secrows[df]["verse_" + k].append(v[k])
                            secrows[df]["delta_" + k].append(c[k] - v[k])
                            if k in ("nps", "sps", "travel", "gap_med", "lights", "walls") and v[k]:
                                secrows[df]["ratio_" + k].append(c[k] / v[k])
        songs.append(row)

    # ---------------- cross-difficulty relations
    rel = {}
    for df in DIFFS:
        r = [s["notes"][df] / s["notes"]["ExpertPlus"] for s in songs if df in s.get("notes", {}) and "ExpertPlus" in s["notes"]]
        r2 = [s["swings"][df] / s["swings"]["ExpertPlus"] for s in songs if df in s.get("swings", {}) and "ExpertPlus" in s["swings"]]
        rel[df] = {"notes_ratio_to_ExpertPlus": summ(r), "swings_ratio_to_ExpertPlus": summ(r2)}

    def contained(a, b, tol=.03):
        n = 0
        for t in a:
            i = bisect.bisect_left(b, t - tol)
            n += i < len(b) and b[i] <= t + tol
        return n / len(a)

    for lo, hi in list(zip(DIFFS, DIFFS[1:])) + [(x, "ExpertPlus") for x in DIFFS[:3]]:
        rel[f"share_of_{lo}_hit_times_present_in_{hi}"] = summ(
            [contained(s["times"][lo], s["times"][hi]) for s in songs if lo in s["times"] and hi in s["times"]])
        rel[f"events_ratio_{lo}_over_{hi}"] = summ(
            [len(s["times"][lo]) / len(s["times"][hi]) for s in songs if lo in s["times"] and hi in s["times"]])

    # which ExpertPlus hits survive in each lower difficulty, and how much of the pose is kept
    surv = {}
    for lo in DIFFS[:4]:
        kept, tot, same = collections.Counter(), collections.Counter(), collections.Counter()
        for s in songs:
            if lo not in s.get("ev", {}) or "ExpertPlus" not in s["ev"]:
                continue
            low = s["ev"][lo]
            lt_ = [e[0] for e in low]
            for e in s["ev"]["ExpertPlus"]:
                i = bisect.bisect_left(lt_, e[0] - .03)
                hit = low[i] if i < len(lt_) and lt_[i] <= e[0] + .03 else None
                cls = ["kind:" + ("double" if e[2] == "B" else "single")]
                if e[1]:
                    cls.append("beat_position:" + e[1])
                if e[4]:
                    cls.append("kind:stack_or_slider")
                for c in cls:
                    tot[c] += 1
                    kept[c] += hit is not None
                if hit and e[2] != "B":
                    if hit[2] == "B":
                        same["single_became_double"] += 1
                    else:
                        same["single_stays_single"] += 1
                        if hit[2] == e[2]:
                            same["_same_hand"] += 1
                            same["_same_hand_same_dir"] += hit[3][0][2] == e[3][0][2]
                            same["_same_hand_same_cell"] += hit[3][0][:2] == e[3][0][:2]
                elif hit:
                    same["double_stays_double" if hit[2] == "B" else "double_became_single"] += 1
        sh = max(1, same["_same_hand"])
        surv[lo] = {"share_of_ExpertPlus_hits_kept": {k: {"kept": round(kept[k] / tot[k], 4), "n": tot[k]} for k in sorted(tot)},
                    "single_hits": {"became_double": round(same["single_became_double"] / max(1, same["single_became_double"] + same["single_stays_single"]), 4),
                                    "same_hand": round(same["_same_hand"] / max(1, same["single_stays_single"]), 4),
                                    "same_direction_given_same_hand": round(same["_same_hand_same_dir"] / sh, 4),
                                    "same_cell_given_same_hand": round(same["_same_hand_same_cell"] / sh, 4)},
                    "double_hits": {"stays_double": round(same["double_stays_double"] / max(1, same["double_stays_double"] + same["double_became_single"]), 4)}}

    def corr(a, b):
        n = min(len(a), len(b))
        a, b = a[:n], b[:n]
        ma, mb = sum(a) / n, sum(b) / n
        va, vb = sum((x - ma) ** 2 for x in a), sum((x - mb) ** 2 for x in b)
        return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb) if va and vb else None

    for lo in DIFFS[:4]:
        rel[f"corr_of_16beat_density_{lo}_vs_ExpertPlus"] = summ(
            [corr(s["den"][lo], s["den"]["ExpertPlus"]) for s in songs if lo in s.get("den", {}) and "ExpertPlus" in s["den"]])

    # ---------------- write
    S = {"_about": {
        "maps": len(maplist), "definitions": __doc__,
        "metric_notes": {
            "nps_overall": "notes / (last note - first note)", "peak_nps_*": "max notes in any sliding window / window length",
            "swing": f"same-hand notes <= {SWING_MS} ms apart form one swing; simultaneous = within {SIMUL_MS} ms",
            "jump": "base HJD starts at 4, halved while njs*60/bpm*hjd > 17.999, min 1; + offset, min 0.25",
            "crossover_past_center_share": "R swing head in lanes 0-1 or L in lanes 2-3", "crossover_far_lane_share": "R in lane 0 or L in lane 3",
            "double_event_share": "simultaneous L+R hits / all hit events", "turn_*": "arrow->arrow same-hand angle: 180 is a perfect reversal",
            "lighting": "counts of basic events / group boxes per minute of audio, by event type; v3/v4 group_* counts are event box groups",
            "sections": "only maps whose own mapper bookmarks label both verse and chorus"},
        "beatmap_versions": dict(versions), "notes_dropped_out_of_grid": dropped},
        "difficulties": {}, "cross_difficulty": rel, "downmapping_from_ExpertPlus": surv, "maps": maplist}
    for df in DIFFS:
        lt = M[df].pop("_light", [])
        bands = M[df].pop("_band", [])
        kinds = sorted({k for r in lt for k in r})
        S["difficulties"][df] = {
            "n_maps": len(M[df]["njs"]), "metrics": {k: summ(v) for k, v in M[df].items()},
            "histograms": {k: share(v) for k, v in sorted(H[df].items()) if k != "light_types_present"},
            "lighting_events_per_min_by_type": {k: dict(summ([r.get(k, 0) for r in lt]), maps_using=sum(1 for r in lt if r.get(k))) for k in kinds},
            "by_bpm_band": {b: {"nps_overall": summ([x[1] for x in bands if x[0] == b]), "peak_nps_4s": summ([x[2] for x in bands if x[0] == b])}
                            for b in ("90-109", "110-129", "130-149", "150-180")},
            "chorus_vs_verse": {k: summ(v) for k, v in sorted(secrows[df].items())}}
    with open(os.path.join(outdir, "corpus_stats.json"), "w") as f:
        json.dump(S, f, indent=1, ensure_ascii=False)

    MODEL = {"_about": {
        "frame": "transitions, opposite_hand_context and same_hand_4 are in the RIGHT-hand frame (left-hand data mirrored: lane->3-lane, 2<->3, 4<->5, 6<->7); doubles are raw L|R",
        "two_hand_4": "events joined by '>': 'R x,y,d' / 'L x,y,d' single, 'Lx,y,d|Rx,y,d' double. Windows whose first single is L are mirrored so it becomes R.",
        "sequence_filter": "4-step sequences are listed only when seen in >= 3 different maps, and break at gaps > 1500 ms",
        "opposite_hand_context": "'ox,oy,od>x,y,d' where o = other hand's most recent earlier swing within 1 beat; positions as seen by a right-hand note (o is the left hand, true lanes)",
        "hand_transitions": "'A>B@gap' event hand order (L, R, B=both) with beat gap between events",
        "directions": "0 up 1 down 2 left 3 right 4 up-left 5 up-right 6 down-left 7 down-right 8 dot", "maps": len(maplist)}}
    for df in DIFFS:
        p = P[df]
        top = lambda c, ms, n: {k: v for k, v in c.most_common() if len(ms[k]) >= 3} if n is None else dict([(k, v) for k, v in c.most_common() if len(ms[k]) >= 3][:n])
        MODEL[df] = {"swings_observed": p["n"]["swings"],
                     "transitions": {g: dict(c.most_common()) for g, c in p["trans"].items()},
                     "doubles": dict(p["dbl"].most_common()), "opposite_hand_context": dict(p["ctx"].most_common()),
                     "same_hand_4": top(p["s4"], p["s4m"], 300), "two_hand_4": top(p["e4"], p["e4m"], 200),
                     "hand_transitions": dict(p["hand"].most_common())}
    with open(os.path.join(outdir, "pattern_model.json"), "w") as f:
        json.dump(MODEL, f, separators=(",", ":"))
    if tables:
        write_tables(S, MODEL, tables)
    print("maps", len(maplist), "dropped notes", dropped, dict(versions))


def write_tables(S, MODEL, path):
    D = S["difficulties"]
    o = []

    def tab(title, rows, fmt="{:.2f}"):
        o.append(f"\n### {title}\n\n| metric | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
        for lab, k in rows:
            cells = []
            for d in DIFFS:
                s = D[d]["metrics"].get(k)
                cells.append("-" if not s else f"**{fmt.format(s['p50'])}** ({fmt.format(s['p10'])}-{fmt.format(s['p90'])})")
            o.append(f"| {lab} | " + " | ".join(cells) + " |")

    tab("Density: median (p10-p90)", [("NPS overall", "nps_overall"), ("Peak NPS 4 s", "peak_nps_4s"), ("Peak NPS 8 s", "peak_nps_8s"),
        ("Swings/s per hand", "swings_per_sec_per_hand"), ("Peak swings/s one hand, 4 s", "peak_sps_per_hand_4s"),
        ("Hit events/s", "events_per_sec")])
    tab("Jump settings", [("NJS", "njs"), ("Offset (beats)", "offset"), ("Half-jump (beats)", "half_jump_duration_beats"),
        ("Jump distance", "jump_distance")])
    tab("Timing (ms / s)", [("Reaction time ms", "reaction_time_ms"), ("Same-hand gap p5 ms", "same_hand_gap_ms_p5"),
        ("Same-hand gap min ms", "same_hand_gap_ms_min"), ("Same-hand gap median ms", "same_hand_gap_ms_median")], "{:.0f}")
    tab("Edges and rests", [("First note s", "first_note_sec"), ("Tail silence s", "tail_silence_sec"),
        ("Longest gap s", "longest_gap_sec"), ("Rest share (gaps > 1.5 s)", "rest_share_gaps_over_1500ms")])
    tab("Pattern shares", [("Double events", "double_event_share"), ("Dot notes", "dot_note_share"), ("Multi-note swings", "multi_note_swing_share"),
        ("  stacks/towers/windows", "stack_tower_window_share"), ("  sliders", "slider_share"), ("Past-centre crossover", "crossover_past_center_share"),
        ("Far-lane crossover", "crossover_far_lane_share"), ("Travel per swing (cells)", "mean_same_hand_travel_cells"),
        ("Arrow transitions reversing >= 135 deg", "parity_flow_share"), ("... >= 90 deg", "parity_flow_or_90_share"), ("Forehand/backhand alternation", "parity_forehand_backhand_alternation"),
        ("Quiet block / mean NPS (p10 of 16-beat blocks)", "block16_nps_p10_over_mean"), ("Loud block / mean NPS (p90)", "block16_nps_p90_over_mean"),
        ("Densest 8 s: position in song", "peak_8s_position_in_song")], "{:.3f}")
    tab("Extras per minute", [("Arcs", "arcs_per_min"), ("Chains", "chains_per_min"), ("Bombs", "bombs_per_min"), ("Walls (all, decorative incl.)", "walls_per_min"),
        ("  dodge walls", "dodge_walls_per_min"), ("  crouch walls", "crouch_walls_per_min"), ("Lighting events", "lighting_events_per_min_total")], "{:.1f}")

    def hist(title, keys, get, order):
        o.append(f"\n### {title}\n\n| value | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
        for k in order:
            o.append(f"| {k} | " + " | ".join(f"{100 * get(d).get(k, 0):.1f}%" for d in DIFFS) + " |")

    names = "up down left right up-left up-right down-left down-right dot".split()
    for hd in "RL":
        o.append(f"\n### Swing cut direction, {'right' if hd == 'R' else 'left'} hand\n\n| dir | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
        for k in range(9):
            o.append(f"| {k} {names[k]} | " + " | ".join(f"{100 * D[d]['histograms']['swing_dir_' + hd].get(str(k), 0):.1f}%" for d in DIFFS) + " |")
    for hd in "RL":
        hist(f"Note grid (lane,row), {'right' if hd == 'R' else 'left'} hand", None, lambda d: D[d]["histograms"]["note_grid_" + hd],
             [f"{x},{y}" for y in (2, 1, 0) for x in range(4)])
    labs = [b[1] for b in BEATS] + ["other", ">4"]
    hist("Gap between consecutive hit events (either hand), beats", None, lambda d: D[d]["histograms"]["event_gap_beats"], labs)
    hist("Same-hand gap, beats", None, lambda d: D[d]["histograms"]["same_hand_gap_beats"], labs)
    hist("Where notes fall in the beat", None, lambda d: D[d]["histograms"]["beat_position"], ["1", "1/2", "1/4", "1/3", "1/6", "1/8", "other"])
    hist("Same-hand gap bucket", None, lambda d: D[d]["histograms"]["gap_ms_bucket"], [g[0] for g in GAP_MS])
    for g in ["all"] + [x[0] for x in GAP_MS]:
        hist(f"Turn between same-hand cuts, gap {g}", None, lambda d: D[d]["histograms"].get("turn_" + g, {}), ["flow_135_180", "turn_90", "reset_0_45", "involves_dot"])
    hist("Double types", None, lambda d: D[d]["histograms"]["double_type"], ["same_vertical", "opposed_vertical(scissor)", "sideways_involved", "dot_involved"])
    hist("Doubles that are exact mirror images", None, lambda d: D[d]["histograms"]["double_pose"], ["mirror_image", "asymmetric"])
    hist("Double lane gap (right lane - left lane)", None, lambda d: D[d]["histograms"]["double_lane_gap(R-L)"], [str(x) for x in range(-3, 4)])
    o.append("\n### Chorus vs verse (maps with mapper-labelled sections), medians chorus / verse\n\n| metric | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
    for k in ["nps", "double_events", "multi", "quarter_runs", "gap_p10", "travel", "top", "outer", "cross", "diag", "walls", "bombs", "arcs", "lights"]:
        o.append(f"| {k} | " + " | ".join((lambda c: "-" if not c.get("chorus_" + k) else f"{c['chorus_' + k]['p50']:.2f} / {c['verse_' + k]['p50']:.2f}")(D[d]["chorus_vs_verse"]) for d in DIFFS) + " |")
    o.append("\n### Same maps, paired: chorus minus verse, median (p25 to p75)\n\n| metric | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
    for k in ["nps", "double_events", "multi", "quarter_runs", "travel", "top", "cross", "diag"]:
        o.append(f"| {k} | " + " | ".join((lambda r: "-" if not r else f"{r['p50']:+.3f} ({r['p25']:+.3f} to {r['p75']:+.3f})")(D[d]["chorus_vs_verse"].get("delta_" + k)) for d in DIFFS) + " |")
    o.append("\n### Per-map ratios chorus / verse, and section NPS relative to the whole map, median (p25-p75)\n\n| ratio | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
    for k in ["ratio_nps", "ratio_travel", "ratio_gap_med", "ratio_lights", "last_over_first_chorus_nps"] + ["section_vs_map_nps_" + q for q in ("intro", "verse", "pre", "chorus", "bridge", "outro")]:
        o.append(f"| {k} | " + " | ".join((lambda r: "-" if not r else f"{r['p50']:.2f} ({r['p25']:.2f}-{r['p75']:.2f}) n={r['n']}")(D[d]["chorus_vs_verse"].get(k)) for d in DIFFS) + " |")
    o.append("\n### NPS overall / peak 4 s by song BPM band (median)\n\n| BPM | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
    for b in ("90-109", "110-129", "130-149", "150-180"):
        o.append(f"| {b} | " + " | ".join((lambda r: "-" if not r["nps_overall"] else f"{r['nps_overall']['p50']:.2f} / {r['peak_nps_4s']['p50']:.2f} (n={r['nps_overall']['n']})")(D[d]["by_bpm_band"][b]) for d in DIFFS) + " |")
    o.append("\n### Hit-event gaps by BPM band (share of 1/4, 1/3, 1/2, 3/4, 1, 1.5, 2 beats)\n\n| BPM | " + " | ".join(DIFFS) + " |\n|---|" + "---|" * 5)
    for b in ("90-109", "110-129", "130-149", "150-180"):
        o.append(f"| {b} | " + " | ".join("/".join(f"{100 * D[d]['histograms'].get('event_gap_beats_bpm_' + b, {}).get(g, 0):.0f}" for g in ("1/4", "1/3", "1/2", "3/4", "1", "1.5", "2")) for d in DIFFS) + " |")
    o.append("\n### Relations between difficulties of the same song\n\n| relation | p10 | p25 | p50 | p75 | p90 |\n|---|---|---|---|---|---|")
    for k, v in S["cross_difficulty"].items():
        for n, s in ([(k, v)] if v and "p50" in v else [(f"{k} {kk}", vv) for kk, vv in v.items()]):
            o.append(f"| {n} | " + " | ".join(f"{s[f'p{q}']:.2f}" for q in (10, 25, 50, 75, 90)) + " |")
    o.append("\n### Downmapping: share of ExpertPlus hits that survive in the lower difficulty (pooled)\n\n| ExpertPlus hit | " + " | ".join(DIFFS[:4]) + " |\n|---|---|---|---|---|")
    sv = S["downmapping_from_ExpertPlus"]
    for k in ["beat_position:" + x for x in ("1", "1/2", "1/4", "1/3", "1/6", "1/8")] + ["kind:single", "kind:double", "kind:stack_or_slider"]:
        o.append(f"| {k} | " + " | ".join(f"{100 * sv[d]['share_of_ExpertPlus_hits_kept'][k]['kept']:.0f}%" for d in DIFFS[:4]) + " |")
    for a, b in (("single_hits", "became_double"), ("single_hits", "same_hand"), ("single_hits", "same_direction_given_same_hand"), ("single_hits", "same_cell_given_same_hand"), ("double_hits", "stays_double")):
        o.append(f"| kept {a}: {b} | " + " | ".join(f"{100 * sv[d][a][b]:.0f}%" for d in DIFFS[:4]) + " |")
    o.append("\n### Lighting events per minute by type (median, p90, maps using), ExpertPlus\n\n| type | p50 | p90 | maps |\n|---|---|---|---|")
    for k, s in D["ExpertPlus"]["lighting_events_per_min_by_type"].items():
        o.append(f"| {k} | {s['p50']:.1f} | {s['p90']:.1f} | {s['maps_using']} |")
    o.append("\n### Most common same-hand transitions (right frame), top 8 per gap bucket")
    for d in DIFFS:
        o.append(f"\n**{d}**\n")
        for g, c in MODEL[d]["transitions"].items():
            t = sum(c.values()) or 1
            o.append(f"- {g} (n={t}): " + ", ".join(f"`{k}` {100 * v / t:.1f}%" for k, v in list(c.items())[:8]))
        t = sum(MODEL[d]["doubles"].values()) or 1
        o.append(f"- doubles (n={t}): " + ", ".join(f"`{k}` {100 * v / t:.1f}%" for k, v in list(MODEL[d]["doubles"].items())[:8]))
    o.append("\n### Maps used\n\n| id | title | mapper | BPM | uploaded | score | votes |\n|---|---|---|---|---|---|---|")
    for m in S["maps"]:
        o.append(f"| [{m['id']}](https://beatsaver.com/maps/{m['id']}) | {m['title'].replace('|', '/')} | {m['mapper']} | {m['bpm']:g} | {m['uploaded']} | {m['score']:.3f} | {m['votes']} |")
    with open(path, "w") as f:
        f.write("\n".join(o) + "\n")


if __name__ == "__main__":
    main()
