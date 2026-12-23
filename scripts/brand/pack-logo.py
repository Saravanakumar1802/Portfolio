"""Turns the renders of logo.py into the pictures the site uses.

  python pack-logo.py renders/ src/assets/brand public

mark.webp is the lit key cap, caret.webp the same with a dark cursor (the blink
swaps them) and apple-touch-icon.png the version for home screens.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

renders, assets, public = sys.argv[1:4]
os.makedirs(assets, exist_ok=True)


def read(name):
    im = np.asarray(Image.open(os.path.join(renders, name + '.png')).convert('RGBA'), np.float32) / 255
    return im[..., :3], im[..., 3:]


def blur(light, radius):
    return np.dstack([np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255 for c in np.moveaxis(light, 2, 0)])


idle, alpha = read('idle')
box = Image.fromarray((alpha[..., 0] * 255).astype(np.uint8)).getbbox()
side = max(box[2] - box[0], box[3] - box[1]) + 8
left, top = (box[0] + box[2] - side) // 2, (box[1] + box[3] - side) // 2


def lit(name):
    """The render plus the glow its own light leaves on the metal around it."""
    color, _ = read(name)
    light = np.maximum(0, color - idle)
    spill = 0.5 * blur(light, side * 0.018) + 0.55 * blur(light, side * 0.06)
    color = 1 - (1 - color) * (1 - np.clip(spill * (1 - light), 0, 1) * 0.8)
    out = np.dstack([color, alpha])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').crop((left, top, left + side, top + side))


on, off = lit('on'), lit('off')
for name, image in (('mark', on), ('caret', off)):
    image.resize((144, 144), Image.LANCZOS).save(os.path.join(assets, name + '.webp'), quality=90, method=6, exact=False)
icon = Image.new('RGB', (180, 180), (11, 16, 32))
small = on.resize((148, 148), Image.LANCZOS)
icon.paste(small, (16, 16), small)
icon.save(os.path.join(public, 'apple-touch-icon.png'), optimize=True)
on.save(os.path.join(renders, 'mark-large.png'))
off.save(os.path.join(renders, 'caret-large.png'))
