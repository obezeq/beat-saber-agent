"""Musical direction of the example song: 25 bars, two choruses, four words. Bars are 0-based; beats = bars * 4."""
from bsagent.plan import *

PLAN = dict(
 title='Four Words', artist='Example', folder='Example - Four Words', mapper='', language='en', labels={},
 bpm=125.0, beat0=0.0, pad_beats=8, gain=2.5, limit=True, tail=1.5, preview=(7.68, 14.0), seed=6, environment='TimbalandEnvironment',
 colors=dict(left=(1.0, 0.36, 0.12), right=(0.08, 0.75, 0.80), light_left=(1.0, 0.45, 0.10), light_right=(0.05, 0.72, 0.78), boost_left=(1.0, 0.80, 0.25), boost_right=(0.20, 0.45, 1.0), wall=(0.72, 0.35, 1.0)),
 silences=[], accents=bars(4, 16, 24), pins=[], bursts=dict(ExpertPlus=[]), dodges=sway(20, 4),
 sections=[
  section('Intro', 0, 4, 'intro', 0.35, RIFF, 0.35),
  section('Chorus 1', 4, 12, 'chorus', 0.9, CHORUS, 0.80, mb=4, walls='sides'),
  section('Break', 12, 16, 'break', 0.3, VOX, 0.35),
  section('Chorus 2', 16, 24, 'chorus', 0.95, CHORUS, 0.80, mb=4, walls='sides', double_ratio=BIG),
  section('Last hit', 24, 25, 'end', 0.9, STOMP, 0.40, mb=1),
 ])
