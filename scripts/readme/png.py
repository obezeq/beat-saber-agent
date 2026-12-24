#!/usr/bin/env python3
"""The two pictures of the cover without motion, drawn from the same scene as cover.svg.

    python png.py --map "Example - Four Words/NormalStandard.dat" --name "Beat Saber Agent"

  cover-still.png     1280 x 560, round corners: <source media="(prefers-reduced-motion: reduce)"> in the README
  social-preview.png  1280 x 640, larger letters: repository settings > Social preview

Needs Chrome or Chromium (draws the SVG) and ffmpeg (reduces the still to 256 colours).
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from generate import COVER, HERE, NAME, SOCIAL, load, picture

BROWSERS = ('google-chrome', 'chromium', 'chromium-browser', 'google-chrome-stable', 'chrome')


def draw(svg, layout, target, browser, work):
    """SVG text -> PNG with a transparent background"""
    source = work / 'picture.svg'
    source.write_text(svg, encoding='utf-8')
    command = [browser, '--headless=new', '--no-first-run', '--hide-scrollbars', '--default-background-color=00000000',
               f'--user-data-dir={work / "profile"}', f'--window-size={layout.width},{layout.height}', f'--screenshot={target}', source.as_uri()]
    subprocess.run(command, check=True, capture_output=True, timeout=120)


def fewer_colours(source, target):
    """256 colours with dithering: about a third of the size, no visible difference"""
    graph = 'split[a][b];[a]palettegen=max_colors=255:reserve_transparent=1[p];[b][p]paletteuse=dither=sierra2_4a'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(source), '-filter_complex', graph, str(target)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--map', required=True, help='NormalStandard.dat of the example map (format v3)')
    parser.add_argument('--name', default=NAME, help='name of the project: one to three words, or parts with hyphens')
    parser.add_argument('--out', type=Path, default=HERE, help='folder for the two pictures')
    parser.add_argument('--browser', default=next(filter(None, map(shutil.which, BROWSERS)), None))
    options = parser.parse_args()
    if not options.browser: parser.error('no Chrome or Chromium found, give one with --browser')
    notes, trails = load(options.map)
    still, social = options.out.resolve() / 'cover-still.png', options.out.resolve() / 'social-preview.png'
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        draw(picture(options.name, notes, trails, COVER, still=True), COVER, work / 'still.png', options.browser, work)
        fewer_colours(work / 'still.png', still)
        draw(picture(options.name, notes, trails, SOCIAL, still=True), SOCIAL, social, options.browser, work)
    for path in (still, social): print(f'{path}: {path.stat().st_size / 1000:.0f} kB')


if __name__ == '__main__':
    main()
