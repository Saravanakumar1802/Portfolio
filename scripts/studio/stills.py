"""Turns the opening shots into what the loader shows (see index.html).

  python stills.py <shots dir> <out dir>

The shots come from `await __photograph.stills()` in the dev server's console:
<frame>-<name>.png with the lights out (dark), each switched on by itself
(screens, neon, lamp), all on without him (full) and with him (lit). The desk
pictures, taken with `await __photograph.desk()`, are for browsers without WebGL.

Every light becomes a small mask that says how far it takes each spot from
dark to lit. The loader lays the lit picture over the dark one through these.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

SHOTS, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
SCALE = 5  # masks are this much smaller than the pictures


def shot(frame, name):
    return Image.open(os.path.join(SHOTS, f'{frame}-{name}.png')).convert('RGB')


def pixels(image):
    return np.asarray(image).astype(np.float32)


def soften(values, radius):
    image = Image.fromarray(np.clip(values * 255, 0, 255).astype(np.uint8))
    return image.filter(ImageFilter.GaussianBlur(radius))


def save(image, name, **options):
    path = os.path.join(OUT, name + '.webp')
    image.save(path, 'WEBP', method=6, **options)
    print(f'{name:14s} {image.size[0]:5d} x {image.size[1]:4d} {os.path.getsize(path) / 1024:6.1f} kB')


for frame in ('wide', 'tall'):
    dark, full, lit = (pixels(shot(frame, name)) for name in ('dark', 'full', 'lit'))
    save(shot(frame, 'dark'), f'{frame}-dark', quality=84)
    save(shot(frame, 'lit'), f'{frame}-lit', quality=86)
    save(shot(frame, 'desk'), f'{frame}-desk', quality=82)
    gain = full - dark
    # Where he stands, no single light may show the picture he is in.
    person = np.asarray(soften((np.abs(lit - full).max(axis=2) > 14).astype(np.float32), 14)) / 255
    free = 1 - np.clip(person * 6, 0, 1)
    for name in ('screens', 'neon', 'lamp'):
        step = pixels(shot(frame, name)) - dark
        share = (step * gain).sum(axis=2) / ((gain * gain).sum(axis=2) + 260)
        mask = soften(np.clip(share, 0, 1) * free, 3)
        small = mask.resize((mask.width // SCALE, mask.height // SCALE), Image.LANCZOS)
        rgba = Image.merge('RGBA', [Image.new('L', small.size, 0)] * 3 + [small])
        save(rgba, f'{frame}-{name}', quality=40, alpha_quality=70)
