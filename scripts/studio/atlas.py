"""Packs the CC0 prop textures and the painted guitar into one colour / normal /
ORM atlas.

  python atlas.py <assets>/model <out dir>
"""
import json
import os
import sys

import numpy as np
from PIL import Image

SIZE, PAD = 2048, 6
# material: (cell size, model folder, texture stem, hue shift, saturation, value)
CELLS = [
    ('desk_lamp_arm_01', 512, 'desk_lamp_arm_01', 'desk_lamp_arm_01', -0.045, 1.05, 0.88),
    ('Camera_01_body', 512, 'Camera_01', 'Camera_01_body', 0, 1, 1),
    ('Camera_01_lens_body', 512, 'Camera_01', 'Camera_01_lens_body', 0, 1, 1),
    ('guitar_top', 512, None, 'guitar-top', 0, 1, 1),
    ('boombox', 512, 'boombox', 'boombox', 0, 1, 1),
    ('brass_diya_lantern', 512, 'brass_diya_lantern', 'brass_diya_lantern', 0, 1, 1),
    ('modern_wooden_cabinet', 512, 'modern_wooden_cabinet', 'modern_wooden_cabinet', 0, 1, 1),
    ('potted_plant_02_leaves', 512, 'potted_plant_02', 'potted_plant_02_leaves', 0, 1, 1),
    ('potted_plant_04', 512, 'potted_plant_04', 'potted_plant_04', 0, 1, 1),
    ('guitar_neck', 512, None, 'guitar-neck', 0, 1, 1),
    ('wall_clock', 512, 'wall_clock', 'wall_clock', 0, 0.35, 0.95),
    ('pachira_aquatica_01_leaves', 512, 'pachira_aquatica_01', 'pachira_aquatica_01_leaves', 0, 1.05, 1.2),
    ('Camera_01_strap', 256, 'Camera_01', 'Camera_01_strap', 0, 1, 1),
    ('boombox_speakers', 256, 'boombox', 'boombox_speakers', 0, 1, 1),
    ('carved_wooden_elephant', 256, 'carved_wooden_elephant', 'carved_wooden_elephant', 0, 1, 1),
    ('potted_plant_02_pot', 256, 'potted_plant_02', 'potted_plant_02_pot', 0, 1, 1),
    ('rubber_duck_toy', 256, 'rubber_duck_toy', 'rubber_duck_toy', 0.035, 1.1, 1.1),
    ('pachira_aquatica_01_bark', 256, 'pachira_aquatica_01', 'pachira_aquatica_01_bark', 0, 1, 1),
]


# Areas to cover in a finished cell: x, y, width, height, and where to copy from.
RETOUCH = {'boombox': [(276, 186, 66, 68, 90, 0), (356, 248, 72, 72, -84, 10), (352, 374, 74, 74, -84, 0)]}


def main(root, out):
    os.makedirs(out, exist_ok=True)
    maps = {k: np.zeros((SIZE, SIZE, 4 if k == 'color' else 3), np.uint8) for k in ('color', 'normal', 'orm')}
    maps['normal'][:] = (128, 128, 255)
    maps['orm'][:] = (255, 200, 0)
    table, x, y, row = {}, 0, 0, 0
    for name, cell, folder, stem, dh, ks, kv in CELLS:
        if x + cell > SIZE:
            x, y, row = 0, y + row, 0
        if folder:
            d = os.path.join(root, folder, 'textures')
            find = lambda *s: next((os.path.join(d, f) for t in s for f in sorted(os.listdir(d)) if f.startswith(f'{stem}_{t}_')), None)  # noqa: E731
        else:  # drawn by art.py
            d = os.path.join(root, '..', 'art')
            find = lambda *s: {'diff': os.path.join(d, f'{stem}.png'), 'rough': os.path.join(d, f'{stem}-rough.png')}.get(s[0])  # noqa: E731
        inner = cell - 2 * PAD

        def put(key, im):
            a = np.asarray(im.resize((inner, inner), Image.LANCZOS))
            a = np.pad(a, ((PAD, PAD), (PAD, PAD), (0, 0)), mode='edge')
            maps[key][y : y + cell, x : x + cell] = a

        col = Image.open(find('diff'))
        alpha = col.getchannel('A') if col.mode in ('RGBA', 'LA') else None
        mask = find('alpha', 'mask', 'opacity')
        if mask:
            alpha = Image.open(mask).convert('L').resize(col.size)
        hsv = np.asarray(col.convert('RGB').convert('HSV'), np.float32)
        hsv = np.stack([(hsv[..., 0] + dh * 255) % 255, np.clip(hsv[..., 1] * ks, 0, 255), np.clip(hsv[..., 2] * kv, 0, 255)], -1)
        rgb = Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')
        rgb.putalpha(alpha if alpha else Image.new('L', rgb.size, 255))
        put('color', rgb)
        for px, py, w, h, dx, dy in RETOUCH.get(name, []):
            c = maps['color'][y : y + cell, x : x + cell]
            c[py : py + h, px : px + w] = c[py + dy : py + dy + h, px + dx : px + dx + w].copy()
        n = find('nor_gl')
        if n:
            put('normal', Image.open(n).convert('RGB'))
        arm, rough = find('arm'), find('rough')
        if arm:
            put('orm', Image.open(arm).convert('RGB'))
        elif rough:
            r = Image.open(rough).convert('L')
            put('orm', Image.merge('RGB', (Image.new('L', r.size, 255), r, Image.new('L', r.size, 0))))
        table[name] = dict(x=(x + PAD) / SIZE, y=(y + PAD) / SIZE, s=inner / SIZE, mask=bool(alpha))
        x, row = x + cell, max(row, cell)
    for k, a in maps.items():
        Image.fromarray(a).save(os.path.join(out, f'atlas_{k}.png'))
    json.dump(table, open(os.path.join(out, 'atlas.json'), 'w'), indent=1)
    print({k: v['mask'] for k, v in table.items() if v['mask']}, 'rows used', y + row)


main(sys.argv[1], sys.argv[2])
