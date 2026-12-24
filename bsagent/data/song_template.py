"""Musical direction of the song. Bars are 0-based from the first downbeat (4/4); beats = bars * 4. See skill plan-and-build-map."""
from bsagent.plan import *

PLAN = dict(
 title='@TITLE@', artist='@ARTIST@', folder='@FOLDER@',      # folder and zip name: plain ASCII
 mapper='', language='@LANGUAGE@',                              # level author shown in game; ISO-639-1 code for the transcriber
 labels=@LABELS@,                                               # own difficulty names, e.g. dict(Easy='First steps'); empty = Easy, Normal, Hard, Expert, Expert+
 bpm=None, beat0=None,                                       # from `analyze`: tempo, and the second where bar 0 starts
 pad_beats=8,                                                # map beats before bar 0; first note must fall at 2 s or later
 gain=0.0, limit=True, tail=0.0,                             # dB (`analyze` suggests it); limiter on peaks; seconds of silence added after an abrupt ending
 preview=(30.0, 14.0), seed=1,                               # menu preview (song seconds, length); seed varies the patterns
 environment='PanicEnvironment',                             # pre-Weave only: Panic, Timbaland, Dragons, BigMirror, LinkinPark...
 colors=dict(left=(0.95, 0.14, 0.32), right=(0.12, 0.60, 1.0), light_left=(1.0, 0.36, 0.16), light_right=(0.62, 0.16, 1.0), boost_left=(1.0, 0.68, 0.22), boost_right=(0.95, 0.15, 0.85), wall=(1.0, 0.62, 0.25)),
 silences=[],                                                # [(beat, beat)] where nobody plays: no notes, lights off
 accents=bars(),                                             # the hits the listener waits for: two hands on every difficulty
 pins=[], bursts=dict(ExpertPlus=[]),                        # hits that must be played; fast signature moments (beats)
 dodges=[],                                                  # sway(bar, count)
 sections=[
  # section('Verse 1', 0, 8, 'verse', 0.4, VERSE, 0.35),
  # section('Chorus 1', 8, 24, 'chorus', 0.9, CHORUS, 0.88, mb=8, walls='sides'),
 ])
