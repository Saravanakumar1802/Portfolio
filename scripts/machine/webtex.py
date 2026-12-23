"""Packs the motherboard's textures for the web.

  python webtex.py <art dir> <export dir> <out dir>

The board's three distance fields are separate greyscale files: WebP stores
colour at half resolution, which would smear one layer into the next.
"""
import os
import sys

from PIL import Image

ART, EXPORT, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)


def save(im, name, q):
    p = os.path.join(OUT, name + '.webp')
    im.save(p, 'WEBP', quality=q, method=6)
    print(f'{name:8s} {im.size[0]:5d} {os.path.getsize(p) // 1024:5d} kB')


for name, layer in zip(('copper', 'gold', 'silk'), Image.open(os.path.join(ART, 'pcb.png')).split()):
    save(layer, name, 84)
save(Image.open(os.path.join(ART, 'print.png')).convert('L'), 'print', 86)
for k in 'abcd':
    save(Image.open(os.path.join(EXPORT, f'light-{k}.png')).resize((1024, 1024), Image.LANCZOS), f'light-{k}', 90)
