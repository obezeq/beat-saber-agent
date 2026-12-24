"""What the words ask for (SONG beats). The story: open up, fly, hold on, together. One word per bar, the same gesture every time.
cues: beat, word, pose, hit, strength (3 = every difficulty, 2 = Normal and up, 1 = Expert and up)
holds: beat, end, word, shape, weight | lights: beat, beats, kind, word | doors: beat, beats"""
CHORUS = [bar * 4 for bar in (4, 8, 16, 20)]                    # where the four words return
LYRICS = dict(
 cues=[(b + at, word, pose, 'double', 3) for b in CHORUS for at, word, pose in ((0, 'open', 'open'), (4, 'fly', 'fly'), (12, 'together', 'together'))],
 holds=[(b + 8, b + 11, 'hold on', 'rising', 3) for b in CHORUS] + [(48, 51, 'stay', 'flat', 2), (56, 59, 'stay', 'flat', 2)],
 lights=[(63, 1, 'dark', 'breath'), (64, 1, 'burst', 'open')] + [(b + 4, 2, 'glow_up', 'fly') for b in CHORUS] + [(b + 8, 3, 'hold', 'hold on') for b in CHORUS],
 doors=[])
