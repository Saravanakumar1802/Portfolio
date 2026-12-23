"""Packs every studio texture for the web as WebP.

  python webtex.py <assets dir> <export dir> <city.png> <out dir>
"""
import os
import sys

import numpy as np
from PIL import Image

ASSETS, EXPORT, CITY, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
total = 0


def save(im, name, q, **kw):
    global total
    p = os.path.join(OUT, name + '.webp')
    im.save(p, 'WEBP', quality=q, method=6, **kw)
    total += os.path.getsize(p)
    print(f'{name:12s} {im.size[0]:5d} {os.path.getsize(p) // 1024:5d} kB')


def load(folder, stem, size, mode='RGB'):
    d = os.path.join(ASSETS, 'tex', folder)
    f = next((os.path.join(d, stem + e) for e in ('.jpg', '.png') if os.path.exists(os.path.join(d, stem + e))), None)
    return Image.open(f).convert(mode).resize((size, size), Image.LANCZOS) if f else None


def nr(folder, size, name, q=92):
    """Normal x, y and roughness in one RGB texture."""
    n, r = load(folder, 'nor_gl', size), load(folder, 'Rough', size, 'L') or Image.new('L', (size, size), 200)
    save(Image.merge('RGB', (*n.split()[:2], r)), name, q)


jobs = sys.argv[5].split(',') if len(sys.argv) > 5 else ['all']
want = lambda k: 'all' in jobs or k in jobs  # noqa: E731
if want('tiles'):
    save(load('herringbone_parquet', 'Diffuse', 1024), 'floor', 80)
    nr('herringbone_parquet', 1024, 'floor-n')
    save(load('smoked_walnut_veneer', 'Diffuse', 1024), 'walnut', 82)
    nr('smoked_walnut_veneer', 512, 'walnut-n')
    nr('beige_wall_001', 512, 'plaster-n')
    for src, dst in (('polar_fleece', 'fleece-n'), ('rough_linen', 'linen-n'), ('brown_leather', 'leather-n'), ('scuba_suede', 'suede-n'), ('curly_teddy_natural', 'teddy-n')):
        nr(src, 512, dst, 88)
if want('art'):
    art = lambda n: Image.open(os.path.join(ASSETS, 'art', n + '.png'))  # noqa: E731
    save(art('rug').convert('RGB'), 'rug', 80)
    for n in ('poster', 'poster2'):
        save(art(n).convert('RGB').resize((512, 750), Image.LANCZOS), n, 84)
    save(art('phone').convert('RGB'), 'phone', 84)
    save(art('legends').convert('L').convert('RGB').resize((1536, int(1536 * 6.3 / 16)), Image.LANCZOS), 'legends', 80)
if want('atlas'):
    at = lambda n: Image.open(os.path.join(ASSETS, 'atlas', f'atlas_{n}.png'))  # noqa: E731
    orm = np.asarray(at('orm').convert('RGB'))
    col = np.asarray(at('color').convert('RGB'), np.float32) * (0.55 + 0.45 * orm[..., :1] / 255)  # fold occlusion into colour
    save(Image.fromarray(col.astype(np.uint8)), 'atlas', 82)
    n = np.asarray(at('normal').convert('RGB'))
    # metal parts are marked by pushing roughness into the lower half
    r = orm[..., 1] / 255
    m = orm[..., 2] / 255
    packed = np.where(m > 0.5, r * 0.46, 0.54 + r * 0.46)
    save(Image.fromarray(np.dstack([n[..., 0], n[..., 1], (packed * 255).astype(np.uint8)])), 'atlas-n', 84)
if want('city'):
    save(Image.open(CITY).convert('RGB'), 'city', 80)
if want('light'):
    for k in 'abcd':
        save(Image.open(os.path.join(EXPORT, f'light-{k}.png')), f'light-{k}', 88)
print('total', total // 1024, 'kB')
