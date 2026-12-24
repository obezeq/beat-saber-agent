#!/usr/bin/env python3
"""Put three screenshots of the same second side by side: crop, scale, add the level names. Nothing else is changed.

  python3 compose.py <folder with Easy_T.png Hard_T.png ExpertPlus_T.png> <T> <out.webp|.png|.jpg> [--crop x0,y0,x1,y1] [--quality 92]

--crop is a fraction of the screenshot; the same crop is used for the three levels.
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('folder'); ap.add_argument('time'); ap.add_argument('out')
ap.add_argument('--crop', default='0.385,0.285,0.615,0.695')
ap.add_argument('--width', type=int, default=1600); ap.add_argument('--gap', type=int, default=8)
ap.add_argument('--quality', type=int, default=92)
ap.add_argument('--font', default='/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf')  # SIL Open Font License
a = ap.parse_args()

LEVELS = [('Easy', 'Easy'), ('Hard', 'Hard'), ('ExpertPlus', 'Expert+')]
x0, y0, x1, y1 = (float(v) for v in a.crop.split(','))
w = (a.width - 2 * a.gap) // 3
panels = []
for name, _ in LEVELS:
    im = Image.open(os.path.join(a.folder, f'{name}_{a.time}.png')).convert('RGB')
    box = (round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height))
    im = im.crop(box)
    panels.append(im.resize((w, round(w * im.height / im.width)), Image.LANCZOS))
h, bar = panels[0].height, 62
# Transparent gaps in WebP and PNG, so the picture works on GitHub's light and dark pages.
sheet = Image.new('RGBA', (3 * w + 2 * a.gap, h + bar), (0, 0, 0, 0))
draw, font = ImageDraw.Draw(sheet), ImageFont.truetype(a.font, 32)
for i, (im, (_, label)) in enumerate(zip(panels, LEVELS)):
    x = i * (w + a.gap)
    sheet.paste(im, (x, 0))
    draw.rectangle((x, h, x + w - 1, h + bar - 1), fill=(16, 16, 18, 255))
    draw.text((x + w / 2, h + bar / 2), label, font=font, fill=(255, 255, 255, 255), anchor='mm')
ext = os.path.splitext(a.out)[1].lower()
if ext in ('.jpg', '.jpeg'):
    flat = Image.new('RGB', sheet.size, (16, 16, 18)); flat.paste(sheet, mask=sheet.split()[3]); flat.save(a.out, quality=a.quality, optimize=True)
elif ext == '.webp': sheet.save(a.out, quality=a.quality, method=6)
else: sheet.save(a.out, optimize=True)
print(a.out, sheet.size, os.path.getsize(a.out), 'bytes')
