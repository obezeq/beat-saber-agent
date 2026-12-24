#!/usr/bin/env python3
"""One-time step behind glyphs.json: turn the letters of two open fonts into outlines. generate.py only reads the result.

    pip install fonttools uharfbuzz
    python glyphs.py Anybody.ttf MartianMono.ttf glyphs.json

Fonts (both SIL Open Font License 1.1, from https://github.com/google/fonts):
  Anybody       https://github.com/Etcetera-Type-Co/Anybody    name, sentence and sung words
  Martian Mono  https://github.com/evilmartians/mono           the prompt line

The heavy "display" letters are stored at five widths with the same points in the same order, so that generate.py can
draw any width in between and a sung word can grow wider while it is held.
"""
import json
import string
import sys

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

CHARS = string.ascii_letters + string.digits + " -_.,:;!?'\"&+/()#@"
WIDTHS = (50, 75, 100, 125, 150)
HEAVY, TEXT, MONO = dict(wght=820), dict(wdth=82, wght=570), dict(wdth=75, wght=480)
UNITS = 1000                                                            # units per em in glyphs.json
LICENSE = ('Outlines of Anybody (Copyright 2020 The Anybody Project Authors, https://github.com/Etcetera-Type-Co/Anybody) and '
           'Martian Mono (Copyright 2021 The Martian Mono Project Authors, https://github.com/evilmartians/mono), '
           'SIL Open Font License 1.1, https://openfontlicense.org')


class PathPen(BasePen):
    """Collects M, L, Q and Z with whole numbers, y upwards as in the font."""

    def __init__(self, glyphs, scale):
        super().__init__(glyphs)
        self.scale, self.parts = scale, []

    def put(self, letter, *points):
        self.parts.append(letter + ' '.join(str(round(c * self.scale)) for p in points for c in p))

    def _moveTo(self, p): self.put('M', p)
    def _lineTo(self, p): self.put('L', p)
    def _qCurveToOne(self, a, b): self.put('Q', a, b)
    def _closePath(self): self.parts.append('Z')


def outlines(font, **axes):
    """{letter: [advance, path]} of every character at one point of the variable font"""
    cmap, glyphs, scale, table = font.getBestCmap(), font.getGlyphSet(location=axes), UNITS / font['head'].unitsPerEm, {}
    for char in CHARS:
        glyph = glyphs[cmap[ord(char)]]
        pen = PathPen(glyphs, scale)
        glyph.draw(pen)
        table[char] = [round(glyph.width * scale), ''.join(pen.parts)]
    return table


def kerning(path, **axes):
    """{pair of letters: change of the advance}, asked from the shaper, because the font keeps it in classes"""
    face = hb.Face(hb.Blob.from_file_path(path))
    font = hb.Font(face)
    font.set_variations(axes)

    def first_advance(pair, on):
        buffer = hb.Buffer()
        buffer.add_str(pair)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {'kern': on, 'liga': False})
        return buffer.glyph_positions[0].x_advance

    letters, pairs = string.ascii_letters + '-', {}
    for pair in (a + b for a in letters for b in letters):
        change = round((first_advance(pair, True) - first_advance(pair, False)) * UNITS / face.upem)
        if abs(change) > 4:
            pairs[pair] = change
    return pairs


def main(anybody, martian, target):
    family = TTFont(anybody)
    data = dict(license=LICENSE, display={w: outlines(family, wdth=w, **HEAVY) for w in WIDTHS}, kerning=kerning(anybody, wdth=80, **HEAVY),
                text=outlines(family, **TEXT), mono=outlines(TTFont(martian), **MONO))
    for char in CHARS:
        kinds = {''.join(c for c in data['display'][w][char][1] if c.isalpha()) for w in WIDTHS}
        assert len(kinds) == 1, f'{char!r}: the outlines do not match between widths'
    with open(target, 'w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, separators=(',', ':'))
    print(f'{target}: {len(CHARS)} characters, {len(data["kerning"])} kerning pairs')


if __name__ == '__main__':
    main(*sys.argv[1:])
