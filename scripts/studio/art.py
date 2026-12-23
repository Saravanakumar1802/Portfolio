"""Draws the studio's printed surfaces (rug, posters, phone, key legends) and
cuts the fonts that the modelling scripts need.

  python art.py <fonts dir (node_modules/@fontsource-variable)> <out dir> <studio.json>

The manifest from the last export says where each key is.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import BODY, flowing  # noqa: E402

FONTS, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def font(name, size, weight=700):
    f = ImageFont.truetype(os.path.join(FONTS, name, 'files', f'{name}-latin-wght-normal.woff2'), size)
    f.set_variation_by_axes([weight])
    return f


def static_font(name, weight, out):
    """One weight of a site font, for lettering in Blender and on the board."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    f = TTFont(os.path.join(FONTS, name, 'files', f'{name}-latin-wght-normal.woff2'))
    f = instantiateVariableFont(f, {'wght': weight})
    f.flavor = None
    f.save(f'{OUT}/{out}.ttf')


def rug(n=1024):
    y, x = np.mgrid[0:n, 0:n]
    r = np.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2)
    a = np.arctan2(y - n / 2, x - n / 2)
    rng = np.random.default_rng(4)
    wob = np.asarray(Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255 - 0.5
    r = r + wob * 0.007 + 0.0022 * np.sin(a * 90)
    out = np.zeros((n, n, 3), np.float32)
    bands = [(0.0, '#12172c'), (0.2, '#2b3566'), (0.34, '#1a2142'), (0.5, '#96202c'), (0.62, '#1a2142'), (0.74, '#323d75'), (0.86, '#161c36'), (0.955, '#96202c'), (0.985, '#0f1326')]
    for r0, c in bands:
        col = np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)], np.float32)
        t = np.clip((r - r0) * n / 2 / 3.0 + 0.5, 0, 1)[..., None]
        out = out * (1 - t) + col * t
    fibre = np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), np.float32)
    fibre = (fibre - fibre.mean()) / fibre.std()
    patch = np.asarray(Image.fromarray((rng.random((24, 24)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255 - 0.5
    out *= (1 + fibre * 0.11 + patch * 0.16)[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(f'{OUT}/rug.png')


def grain(im, k=5, seed=1):
    a = np.asarray(im, np.float32)
    g = np.random.default_rng(seed).normal(0, k, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a + g, 0, 255).astype(np.uint8))


def poster(n=(700, 1026)):
    w, h = n
    im = Image.new('RGB', (w * 2, h * 2), '#cf2438')
    d = ImageDraw.Draw(im)
    W, H = w * 2, h * 2
    cx, cy, r = W / 2, H * 0.41, W * 0.36
    for i in range(26):
        rr = r * (1.06 + i * 0.075)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(224, 60, 78), width=3)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill='#0c0f1c')
    f = font('syne', 300, 800)
    for t, y in (('ship', -0.2), ('it.', 0.24)):
        d.text((cx, cy + r * y), t, font=f, fill='#f4ecdf', anchor='mm')
    m = font('martian-mono', 40, 500)
    d.text((W * 0.1, H * 0.83), 'DONE BEATS PERFECT.', font=m, fill='#f4ecdf')
    d.text((W * 0.1, H * 0.865), 'THEN MAKE IT PERFECT.', font=m, fill='#0c0f1c')
    d.text((W * 0.9, H * 0.94), 'No. 01', font=m, fill='#f4ecdf', anchor='ra')
    d.line((W * 0.1, H * 0.92, W * 0.9, H * 0.92), fill='#f4ecdf', width=4)
    grain(im.resize((w, h), Image.LANCZOS)).save(f'{OUT}/poster.png')


def poster2(n=(700, 1026)):
    w, h = n
    W, H = w * 2, h * 2
    im = Image.new('RGB', (W, H), '#141b38')
    d = ImageDraw.Draw(im)
    rnd = np.random.default_rng(9)
    s = 88
    for j in range(-1, int(H * 0.68 / s)):
        for i in range(-1, W // s + 1):
            x, y = i * s, j * s
            c = ('#2b3a78', '#7cc4ff', '#e8364f', '#f4ecdf')[int(rnd.choice(4, p=(0.72, 0.12, 0.1, 0.06)))]
            if rnd.random() < 0.5:
                d.arc((x - s / 2, y - s / 2, x + s / 2, y + s / 2), 0, 90, fill=c, width=16)
                d.arc((x + s / 2, y + s / 2, x + s * 1.5, y + s * 1.5), 180, 270, fill=c, width=16)
            else:
                d.arc((x + s / 2, y - s / 2, x + s * 1.5, y + s / 2), 90, 180, fill=c, width=16)
                d.arc((x - s / 2, y + s / 2, x + s / 2, y + s * 1.5), 270, 360, fill=c, width=16)
    d.rectangle((0, H * 0.68, W, H), fill='#f4ecdf')
    f = font('syne', 168, 800)
    d.text((W * 0.08, H * 0.76), 'trust,', font=f, fill='#141b38', anchor='lm')
    d.text((W * 0.08, H * 0.86), 'but log.', font=f, fill='#cf2438', anchor='lm')
    m = font('martian-mono', 36, 500)
    d.text((W * 0.92, H * 0.955), 'No. 02', font=m, fill='#141b38', anchor='ra')
    grain(im.resize((w, h), Image.LANCZOS), seed=2).save(f'{OUT}/poster2.png')


def phone(n=(360, 760)):
    w, h = n
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    base = np.stack([24 + 180 * np.exp(-(((u - 0.2) ** 2 + (v - 0.95) ** 2) / 0.16)), 20 + 34 * v, 58 + 80 * np.exp(-(((u - 0.9) ** 2 + (v - 0.3) ** 2) / 0.12))], -1)
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, 'RGBA')
    d.text((w / 2, h * 0.17), '23:42', font=font('onest', 92, 600), fill='#ffffff', anchor='mm')
    d.text((w / 2, h * 0.255), 'one more commit', font=font('onest', 24, 500), fill=(255, 255, 255, 200), anchor='mm')
    for i, (a, b) in enumerate((('build passed', 'main - 41 s'), ('Mom', 'have you eaten?'), ('deploy', 'live in production'))):
        yy = h * (0.44 + i * 0.13)
        d.rounded_rectangle((22, yy, w - 22, yy + 82), 22, fill=(255, 255, 255, 46))
        d.rounded_rectangle((36, yy + 20, 78, yy + 62), 12, fill=('#5ee0a8', '#ffd166', '#e8364f')[i])
        d.text((94, yy + 27), a, font=font('onest', 23, 700), fill='#ffffff', anchor='lm')
        d.text((94, yy + 55), b, font=font('onest', 20, 400), fill=(255, 255, 255, 210), anchor='lm')
    im.save(f'{OUT}/phone.png')


def legends(keys, n=2048):
    """Legends for the whole board, projected from above (16 x 6.3 units)."""
    u = 0.01905
    W, D = 16 * u, 6.3 * u
    w, h = n, int(n * D / W)
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    for k in keys:
        t = k['label']
        if t == 'Space':
            continue
        x, y = (k['x'] / W + 0.5) * w, (k['z'] / D + 0.5) * h
        one = len(t) == 1
        s = 46 if one else 24
        arrow = t in '\u2190\u2191\u2192\u2193'
        if arrow:
            a = {'\u2190': math.pi, '\u2191': -math.pi / 2, '\u2192': 0, '\u2193': math.pi / 2}[t]
            p = [(x + 15 * math.cos(a + q), y - 4 + 15 * math.sin(a + q)) for q in (0, 2.4, -2.4)]
            d.polygon(p, fill=255)
            continue
        off = 0 if one else -(k['w'] * u / W * w) * 0.5 + 24
        d.text((x + off * (k['w'] > 1.1), y - 5), t, font=font('martian-mono', s, 600), fill=255, anchor='lm' if (not one and k['w'] > 1.1) else 'mm')
    im.save(f'{OUT}/legends.png')


def cloth(rng, n, rows, cols):
    """Smooth noise between -1 and 1 with the given number of hills."""
    a = Image.fromarray((rng.random((rows, cols)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
    return np.asarray(a, np.float32) / 127.5 - 1


def guitar(n=1024):
    """Flamed maple under a three-colour sunburst, rosewood, and plain maple."""
    from scipy.ndimage import distance_transform_edt

    rng = np.random.default_rng(12)
    mm = 470 / n  # the picture is 470 mm wide, its lower edge 3 mm below the body
    x = (np.arange(n) + 0.5) * mm - 235
    y = 467 - (np.arange(n) + 0.5) * mm
    X, Y = np.meshgrid(x, y)
    im = Image.new('L', (n, n), 0)
    ImageDraw.Draw(im).polygon([((a + 235) / mm, (467 - b) / mm) for a, b in flowing(BODY, 3)], fill=255)
    d = distance_transform_edt(np.asarray(im) > 0) * mm
    d = d + 2.2 * cloth(rng, n, 9, 9)  # sprayed by hand
    stops = [(0, '#0a0405'), (8, '#180607'), (17, '#450c11'), (29, '#8a1a17'), (43, '#c2441d'), (62, '#df8428'), (90, '#efae47'), (160, '#f4be5e')]
    col = [[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in stops]
    out = np.stack([np.interp(d, [s[0] for s in stops], [c[k] for c in col]) for k in range(3)], -1)
    # book-matched figure: ripples across the grain, mirrored at the centre line
    half = n // 2
    flame = cloth(rng, n, 46, 5) * 0.6 + cloth(rng, n, 78, 8) * 0.5
    flame = np.tanh(flame * 1.6)
    flame = np.concatenate([flame[:, :half][:, ::-1], flame[:, :half]], 1)
    lines = np.asarray(Image.fromarray((rng.random((8, n)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 127.5 - 1
    show = np.interp(d, [6, 30, 70], [0.03, 0.15, 0.2])
    out *= (1 + flame * show + lines * 0.035)[..., None]
    out[..., 2] *= 1 + flame * show * 0.7
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(f'{OUT}/guitar-top.png')
    Image.new('L', (n, n), 34).save(f'{OUT}/guitar-top-rough.png')
    # left eighth: fingerboard; the rest: maple for neck and headstock
    streak = np.asarray(Image.fromarray((rng.random((5, n)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 127.5 - 1
    broad = cloth(rng, n, 4, 40)
    pores = np.asarray(Image.fromarray((rng.random((70, n)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255
    rose = np.array([66, 40, 27], np.float32) * (1 + 0.26 * streak + 0.24 * broad - 0.45 * (pores > 0.9))[..., None]
    maple = np.array([220, 172, 108], np.float32) * (1 + 0.035 * streak + 0.06 * broad)[..., None]
    maple[..., 2] *= 1 - 0.05 * broad
    board = (np.arange(n) < 136)[None, :, None]
    Image.fromarray(np.clip(np.where(board, rose, maple), 0, 255).astype(np.uint8)).save(f'{OUT}/guitar-neck.png')
    Image.fromarray(np.where(board[..., 0], np.full((n, n), 122), 50).astype(np.uint8)).save(f'{OUT}/guitar-neck-rough.png')


static_font('onest', 700, 'mesh-font')
static_font('martian-mono', 500, 'mono-font')
static_font('caveat', 700, 'hand-font')
rug(), poster(), poster2(), phone(), guitar()
legends(json.load(open(sys.argv[3], encoding='utf8'))['keys'])
