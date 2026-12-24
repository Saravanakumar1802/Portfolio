"""Paints the textures of the site's character.

    python textures.py <Male_Adult_08 textures> <portrait.glb> <avatar.npz> <out dir>

head   the portrait model's skin, carried over to the fitted head point by point;
       ears, mouth and eyes from the base head or painted
body   the base body: arms in the portrait's skin tone, a white shirt with fine
       stripes, slate jeans, light shoes; folds and weave stay as photographed

Each "-n" map packs normal x, y and roughness; roughness is stored in the lower
half for skin (which scatters light) and in the upper half for everything else.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

from likeness import align, nearest, tree_of  # noqa: E402
from meshes import Portrait, picture_file, sample, smoothstep, unit  # noqa: E402
from teeth import ENAMEL, GUM, ROWS, TONGUE  # noqa: E402

BASE, PORTRAIT, AVATAR, OUT = (Path(p) for p in sys.argv[1:5])
ONLY = sys.argv[5:]
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
EYE = (0.2635, 0.932, 0.0555)  # as in assemble.py


def blur(a, r):
    if a.ndim == 3:
        return np.stack([blur(a[..., c], r) for c in range(a.shape[2])], -1)
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def bleed(rgb, mask):
    """Grow island colours into the padding, so mipmaps never pick up black."""
    out, filled = rgb.copy(), mask.astype(np.float32)
    for r in (2, 4, 8, 16, 32, 64):
        w = blur(filled, r)
        c = blur(out * filled[..., None], r)
        grow = (filled < 0.5) & (w > 0.02)
        out[grow] = c[grow] / w[grow][:, None]
        filled = np.maximum(filled, grow)
    return out


def save(a, name, size, quality):
    p = OUT / f'{name}.webp'
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((size, size), Image.LANCZOS).save(p, 'WEBP', quality=quality, method=6)
    print(f'{name:12s} {size}  {p.stat().st_size // 1024} kB')


def fitted(a, w, h):
    return np.stack([np.asarray(Image.fromarray(a[..., c].astype(np.float32)).resize((w, h), Image.LANCZOS)) for c in range(a.shape[2])], -1)


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def dye(rgb, mask, colour, contrast):
    """Give `mask` a new base colour, keeping folds and weave as shading."""
    lum = lin(rgb) @ LUMA
    shade = (lum / np.median(lum[mask])) ** contrast
    out = rgb.copy()
    out[mask] = srgb(lin(np.array(colour, np.float32))[None] * shade[mask][:, None])
    return out


def packed(normal, rough, skin):
    b = np.where(skin, rough * 0.46, 0.54 + rough * 0.46)
    return np.dstack([normal[..., 0], normal[..., 1], b])


def flat(h, w):
    return np.dstack([np.full((h, w), 0.5, np.float32)] * 2 + [np.ones((h, w), np.float32)])


def tone(rgb, mask, goal):
    """Shift a skin's average to another one, channel by channel."""
    a = lin(rgb)
    rgb[mask] = srgb(a[mask] * (goal / a[mask].mean(0)))
    return rgb


def clipped(a, share):
    """Values without the brightest and darkest few."""
    lo, hi = np.percentile(a @ LUMA, (share, 100 - share))
    k = (a @ LUMA >= lo) & (a @ LUMA <= hi)
    return a[k]


# -------------------------------------------------------------------- limbs
def body(portrait, size=2048):
    rgb = picture_file(BASE / 'm014_body_color.tga')
    spec = picture_file(BASE / 'm014_body_specular.tga') @ LUMA
    normal = picture_file(BASE / 'm014_body_normal.tga')
    n = rgb.shape[0]
    v, u = np.mgrid[0:n, 0:n] / n
    lum = rgb @ LUMA
    void = lum < 0.012
    edge = np.minimum(u, 1 - u)
    jeans = (edge < 0.302) & (v < 0.437) & ~((edge > 0.27) & (rgb[..., 2] > 0.45))
    skin = (edge < 0.25) & (v > 0.725) & (rgb[..., 0] > rgb[..., 2] * 1.12) & (lum > 0.16)
    skin = blur(skin.astype(np.float32), 3) > 0.5
    shoes = (v > 0.69) & (edge > 0.2) & (edge < 0.425) & (rgb[..., 2] < 0.36) & (lum < 0.4) & ~skin
    vest = (np.abs(u - 0.5) < 0.075) & (v > 0.875) & (np.abs(rgb[..., 2] - rgb[..., 0]) < 0.09)
    shirt = ~(void | jeans | skin | shoes | vest)
    buttons = blur(((spec > 0.2) & (np.abs(u - 0.5) < 0.05) & (v > 0.45) & (v < 0.85)).astype(np.float32), 2.2) > 0.22

    # the arms in the tone of the portrait's, which is also that of the face
    arm = np.concatenate([lin(portrait.picture(portrait[k]['map'])[90:300].reshape(-1, 3)) for k in ('foreL', 'foreR')])
    rgb = tone(rgb, skin, clipped(arm, 15).mean(0) * (1.22, 1.38, 1.42)).astype(np.float32)
    # the blue shirt becomes white with a fine stripe and black buttons
    rgb = dye(rgb, shirt, (0.915, 0.905, 0.885), 0.75)
    stripe = np.abs((u * n / 15) % 1 - 0.5) < 0.09
    rgb[shirt & stripe] *= np.array([0.80, 0.84, 0.92], np.float32)
    rgb = dye(rgb, vest, (0.80, 0.81, 0.83), 0.8)
    rgb = dye(rgb, jeans, (0.225, 0.255, 0.335), 0.95)
    rgb = dye(rgb, shoes, (0.70, 0.69, 0.67), 0.55)
    rgb[buttons] = np.array([0.055, 0.055, 0.065]) + (lum[buttons, None] - 0.5) * 0.12
    rgb = bleed(rgb, ~void)
    save(rgb, 'av-body', size, 80)

    rough = np.full((n, n), 0.92, np.float32)
    rough[jeans] = 0.86
    rough[shoes] = 0.62
    rough[skin] = 0.56
    rough[buttons] = 0.28
    save(packed(normal, rough, skin), 'av-body-n', size, 82)


# --------------------------------------------------------------------- head
def raster(uv, tri, size, **data):
    """Interpolates per-point data over the texture layout."""
    out = {k: np.zeros((size, size, v.shape[1]), np.float32) for k, v in data.items()}
    hit = np.zeros((size, size), bool)
    q = uv * size - 0.5
    for t in tri:
        p = q[t]
        lo, hi = np.maximum(0, np.floor(p.min(0)).astype(int)), np.minimum(size - 1, np.ceil(p.max(0)).astype(int))
        if (hi < lo).any():
            continue
        d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(d) < 1e-9:
            continue
        y, x = np.mgrid[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1]
        s = ((x - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (y - p[0, 1])) / d
        r = ((p[1, 0] - p[0, 0]) * (y - p[0, 1]) - (x - p[0, 0]) * (p[1, 1] - p[0, 1])) / d
        e = 0.6 / max(1e-6, abs(d) ** 0.5)
        k = (s >= -e) & (r >= -e) & (s + r <= 1 + e)
        yy, xx, w = y[k], x[k], np.c_[1 - s[k] - r[k], s[k], r[k]]
        hit[yy, xx] = True
        for name, v in data.items():
            out[name][yy, xx] = w @ v[t]
    return hit, out


def corner(tree, tri, Q):
    """Nearest surface point as triangle and weights of its corners."""
    P, tri = tri
    p, _, f = nearest(tree, Q, 0.05)
    v = tri[f]
    A, B, C = P[v[:, 0]], P[v[:, 1]], P[v[:, 2]]
    m = np.cross(B - A, C - A)
    d = np.maximum((m * m).sum(1), 1e-18)
    s, r = (np.cross(p - A, C - A) * m).sum(1) / d, (np.cross(B - A, p - A) * m).sum(1) / d
    w = np.clip(np.c_[1 - s - r, s, r], 0, 1)
    return v, w / w.sum(1, keepdims=True), np.where(f >= 0, np.linalg.norm(p - Q, axis=1), 1), f


def tangents(P, N, uv, tri):
    """Direction of growing u at every point."""
    T = np.zeros(P.shape)
    a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    x, y = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
    d = x[:, 0] * y[:, 1] - y[:, 0] * x[:, 1]
    t = ((b - a) * y[:, 1:2] - (c - a) * x[:, 1:2]) * np.sign(d)[:, None]
    for i in range(3):
        np.add.at(T, tri[:, i], t)
    return unit(T - N * (T * N).sum(1, keepdims=True))


def iris(n=512):
    """A dark brown eye seen from the front, 80 degrees to each side."""
    rng = np.random.default_rng(4)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(x, y) * 80, np.arctan2(y, x)  # degrees from the middle
    R, pupil = 26.0, 9.5
    waves = sum(rng.uniform(0.4, 1) * np.sin(a * k + rng.uniform(0, 6.3) + np.sin(r * 0.35 + rng.uniform(0, 6.3)) * 0.35) for k in (23, 37, 41, 59, 73, 97, 113)) / 4
    t = np.clip((r - pupil) / (R - pupil), 0, 1)
    c = np.array([0.027, 0.0125, 0.0075]) * (0.85 + 0.42 * waves)[..., None] * (0.75 + 0.75 * np.exp(-(((t - 0.35) / 0.3) ** 2)))[..., None]
    c = c * (1 - 0.8 * smoothstep(0.72, 1.0, t))[..., None]  # dark ring at the edge
    c = c * smoothstep(pupil - 1.2, pupil + 1.0, r)[..., None] + 0.002
    red = blur(np.clip(waves * 0.5 + 0.5, 0, 1).astype(np.float32), 5)
    white = np.array([0.50, 0.435, 0.395]) * (1 - 0.55 * smoothstep(30, 62, r))[..., None] * (1 - (0.05, 0.16, 0.18) * (red * smoothstep(38, 70, r))[..., None])
    k = smoothstep(R - 1.6, R + 1.4, r)[..., None]
    return srgb(c * (1 - k) + white * k).astype(np.float32)


def head(portrait, size=2048):
    A = np.load(AVATAR)
    P, N, uv, tri = A['head_P'], A['head_N'], A['head_uv'], A['head_tri']
    import json

    s, R, t = align(json.load(open(Path(__file__).parent / 'face-points.json')))
    face, back = portrait['face'], portrait['back']
    hit, at = raster(uv, tri, size, P=P, N=N, T=tangents(P, N, uv, tri), ao=A['head_ao'][:, None])
    v_, u_ = np.mgrid[0:size, 0:size] / size
    inner = hit & (v_ > 0.6) & (u_ < 0.36) & (v_ > 0.61 + u_ * 0.42)  # teeth, gums, tongue
    skin = hit & ~inner
    Q, M, T = (at[k][skin].astype(float) for k in 'PNT')
    M, T = unit(M), unit(T)
    fP, bP = s * face['P'] @ R.T + t, s * back['P'] @ R.T + t
    both = np.concatenate([fP, bP]), np.concatenate([face['tri'], back['tri'] + len(fP)])
    v, w, far, f = corner(tree_of(*both), both, Q)
    on_face = f < len(face['tri'])
    allN, allUV = np.concatenate([face['N'], back['N']]) @ R.T, np.concatenate([face['uv'], back['uv']])
    q = np.einsum('nk,nkj->nj', w, allUV[v])
    a, b = sample(portrait.picture(face['map']), q), sample(portrait.picture(back['map']), q)
    colour = np.where(on_face[:, None], a, b)
    # the portrait's own relief, turned into this head's texture directions
    bt = tangents(fP, face['N'] @ R.T, face['uv'], face['tri'])
    n_ = unit(np.einsum('nk,nkj->nj', w, allN[v]))
    t_ = np.zeros_like(n_)
    t_[on_face] = np.einsum('nk,nkj->nj', w[on_face], bt[v[on_face]])
    t_ = unit(t_ - n_ * (t_ * n_).sum(1, keepdims=True) + 1e-9)
    x = (sample(portrait.picture(face['bump']), q) * 2 - 1) * (0.6, 0.6, 1)
    x[~on_face] = (0, 0, 1)
    world = unit(x[:, :1] * t_ - x[:, 1:2] * np.cross(n_, t_) + x[:, 2:] * n_)
    side = np.cross(M, T)
    n2 = np.c_[(world * T).sum(1), (world * side).sum(1), np.maximum(0.2, (world * M).sum(1))]
    n2 = unit(np.where((far < 0.004)[:, None], n2, (0, 0, 1)))

    rgb, bump, rough = np.zeros((size, size, 3), np.float32), flat(size, size), np.full((size, size), 0.5, np.float32)
    rgb[skin], bump[skin] = colour, n2 * 0.5 + 0.5
    base = picture_file(BASE / 'm014_head_color.tga')
    baseN = picture_file(BASE / 'm014_head_normal.tga')
    if base.shape[0] != size:
        base, baseN = fitted(base, size, size), fitted(baseN, size, size)
    # pores and fine lines of real skin, where the portrait is only smooth colour
    fine = lin(base) @ LUMA
    fine = fine / np.maximum(0.02, blur(np.clip(fine, 0, 1), 14))
    rgb = heal(rgb, skin, on_photo(on_face, skin), fine, at['ao'][..., 0])
    ear = np.zeros((size, size), np.float32)
    for x0 in (0.232, 0.768):
        ear = np.maximum(ear, np.hypot((u_ - x0) / 0.047, (v_ - 0.362) / 0.068) < 1)
    ear = blur(ear.astype(np.float32), 12) * skin
    lobes = tone(base.copy(), ear > 0.5, np.median(lin(rgb[ear > 0.5]), 0) * 1.02)
    rgb = rgb * (1 - ear[..., None]) + lobes * ear[..., None]
    bump = bump * (1 - ear[..., None]) + baseN * ear[..., None]
    nose = blur(inside([(630, 440), (778, 440), (778, 530), (630, 530)], size).astype(np.float32), 8)[..., None]
    bump = bump * (1 - nose) + (0.5, 0.5, 1) * nose
    # the photograph's black hair is navy; daylight black is nearly neutral
    l = (rgb @ LUMA)[..., None]
    rgb = rgb + (l * (1.06, 0.99, 0.95) - rgb) * smoothstep(0.30, 0.16, l) * 0.75
    A_ = dict(rgb=rgb, bump=bump, rough=rough, skin=skin, inner=inner, hit=hit, base=base, baseN=baseN, fine=fine, ear=ear, at=at)
    finish(portrait, A_, size, s, R, t)


def inside(shape, size):
    """Which pixels lie in an outline (points in 1/1400 of the sheet)."""
    from PIL import ImageDraw

    im = Image.new('L', (size, size))
    ImageDraw.Draw(im).polygon([tuple(q) for q in np.array(shape) / 1400 * size], fill=255)
    return np.asarray(im) > 127


# The parts of the sheet that show the real photograph: face, and front of the neck.
FACE = [(476, 352), (536, 326), (590, 306), (760, 306), (792, 338), (862, 350), (900, 380), (938, 450), (938, 545), (932, 640), (840, 760), (700, 800), (560, 770), (470, 650), (466, 440)]
NECK = [(352, 720), (450, 790), (600, 838), (800, 838), (950, 790), (1050, 700), (1050, 800), (900, 950), (700, 975), (520, 950), (440, 890), (350, 822)]


# Beside the nostrils it has flat filler with dark edges.
CREASES = [(646, 452), (668, 454), (676, 466), (668, 482), (672, 492), (662, 502), (646, 496), (640, 474)], [(730, 460), (746, 452), (764, 456), (768, 480), (764, 498), (744, 502), (738, 486)]


def on_photo(on_face, skin):
    """Photograph, less the flat colour that fills its holes."""
    size = skin.shape[0]
    good = np.zeros((size, size), np.float32)
    good[skin] = on_face
    good *= inside(FACE, size) | inside(NECK, size)
    return good


def heal(rgb, skin, photo, fine, ao):
    """Carries the photograph's skin tone on into everything it does not show.
    The model has plain filler there, and patches of hair on the forehead."""
    nose = inside([(620, 430), (780, 430), (780, 520), (620, 520)], len(rgb))
    holes = inside(CREASES[0], len(rgb)) | inside(CREASES[1], len(rgb))
    lum, c = rgb @ LUMA, lin(rgb)
    sure = (photo > 0.5) & ~holes & (lum > 0.36) & (lum < 0.80) & (rgb[..., 0] > rgb[..., 2] * 1.35)
    # spread the sure colours outwards, from fine to coarse
    small = 4
    n = rgb.shape[0] // small
    w = sure.reshape(n, small, n, small).mean((1, 3)).astype(np.float32)
    s = (c * sure[..., None]).reshape(n, small, n, small, 3).mean((1, 3))
    wide, have = s.copy(), w.copy()
    for r in (1, 2, 4, 8, 16, 32, 64, 128):
        a = np.stack([wrapped(wide[..., i], r) for i in range(3)], -1)
        b = wrapped(have, r)
        gap = (have < 0.35) & (b > 0.01)
        wide[gap], have[gap] = a[gap] / b[gap][:, None], 1
    tone_ = np.stack([wrapped(wide[..., i] / np.maximum(have, 1e-3), 5) for i in range(3)], -1)
    near = np.stack([wrapped(wide[..., i] / np.maximum(have, 1e-3), 1) for i in range(3)], -1)
    up = lambda a: np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize(rgb.shape[1::-1], Image.BICUBIC)) for i in range(3)], -1)  # noqa: E731
    tone_, near = up(tone_), up(near)
    pores = (1 + (np.clip(fine, 0.7, 1.3) - 1) * 0.55)[..., None]
    # stubble at the jaw: keep how much darker it is than the filler around it
    plain = np.array([0.60, 0.29, 0.185])
    dark = np.clip(c @ LUMA / (plain @ LUMA), 0, 1.0)
    row = np.arange(len(rgb))[:, None] / len(rgb)
    jaw = smoothstep(0.27, 0.33, row) * smoothstep(0.625, 0.595, row) * smoothstep(0.86, 0.72, dark)
    dark = (1 - (1 - dark) * jaw)[..., None]
    filled = tone_ * pores * (dark * 0.97 + 0.03)
    k = blur((blur((photo > 0.5).astype(np.float32), 10) > 0.75).astype(np.float32), 9)[..., None]
    out = filled * (1 - k) + c * k
    h = blur(holes.astype(np.float32), 3)[..., None]
    out = out * (1 - h) + near * 0.93 * h
    # inside the nostrils it is dark
    deep = smoothstep(0.42, 0.16, ao) * nose
    out = out * (1 - deep[..., None] * (0.80, 0.90, 0.93))
    return np.where(skin[..., None], srgb(out), rgb).astype(np.float32)


def wrapped(a, r):
    """Blur of a plain array; the sheet's left and right edge touch."""
    from scipy.ndimage import gaussian_filter

    return gaussian_filter(a, r, mode=('nearest', 'wrap'))


def finish(portrait, a, size, s, R, t):
    """Scalp, mouth and eyes, then roughness, then both files."""
    rgb, bump, rough, skin, inner = a['rgb'], a['bump'], a['rough'], a['skin'], a['inner']
    v_, u_ = np.mgrid[0:size, 0:size] / size
    # the hair's dark cap: where it lies just above the skin, the skin is scalp
    cap = portrait['hairbase']
    P = s * cap['P'] @ R.T + t
    tree = tree_of(P, cap['tri'])
    step = 8
    small = a['at']['P'][::step, ::step], skin[::step, ::step]
    under = np.zeros(small[1].shape, np.float32)
    p, m, f = nearest(tree, small[0][small[1]].astype(float), 0.05)
    d = np.linalg.norm(p - small[0][small[1]], axis=1)
    q = small[0][small[1]]
    # beside the cap's edge the nearest point is not straight above
    up = np.abs(((q - p) * unit(m)).sum(1)) / np.maximum(1e-6, d)
    under[small[1]] = (f >= 0) * smoothstep(0.80, 0.97, up)
    k = blur(np.asarray(Image.fromarray(under).resize((size, size), Image.BICUBIC)), 9)
    k = np.clip(k, 0, 1) * (1 - a['ear'])
    grain = 0.75 + 0.5 * np.random.default_rng(3).random((size, size, 1))
    scalp = srgb(np.array([0.010, 0.0085, 0.008])[None, None] * blur(np.repeat(grain, 3, 2) * 0.5, 1) * 2)
    rgb = rgb * (1 - k[..., None]) + scalp * k[..., None]
    lum = rgb @ LUMA
    # The real teeth are models (teeth.py): only the tongue keeps its picture,
    # the rest of the cavity is dark, moist flesh without the painted relief.
    tongue = smoothstep(1.12, 0.92, np.hypot((u_ - TONGUE[0]) / TONGUE[2], (v_ - TONGUE[1]) / TONGUE[3]))[..., None]
    flesh = np.minimum(a['base'], (0.16, 0.055, 0.055)) * (1 - tongue) + np.clip(a['base'] * (1.9, 1.55, 1.5), 0, 0.8) * tongue
    rgb = np.where(inner[..., None], flesh, rgb)
    bump = np.where(inner[..., None], a['baseN'] * tongue + (0.5, 0.5, 1) * (1 - tongue), bump)
    rgb = bleed(rgb, a['hit'])
    n = int(EYE[2] * 2 * size)
    x, y = int((EYE[0] - EYE[2]) * size), int((EYE[1] - EYE[2]) * size)
    rgb[y - 6 : y + n + 6, x - 6 : x + n + 6] = fitted(iris(), n + 12, n + 12)
    # enamel: warm at the gum, a little clearer along the edge
    y0, y1 = int((ROWS[0] - 0.004) * size), int((ROWS[1] + 0.004) * size)
    t = np.linspace(-0.04, 1.04, y1 - y0)
    knots = (0, 0.18, 0.5, 0.85, 1)
    for (u0, u1), stops in ((ENAMEL, [(0.80, 0.72, 0.62), (0.89, 0.84, 0.76), (0.93, 0.90, 0.845), (0.91, 0.895, 0.86), (0.85, 0.85, 0.84)]), (GUM, [(0.72, 0.42, 0.40), (0.70, 0.39, 0.37), (0.62, 0.31, 0.30), (0.45, 0.19, 0.18), (0.30, 0.11, 0.11)])):
        x0, x1 = int((u0 - 0.002) * size), int((u1 + 0.002) * size)
        patch = np.stack([np.interp(t, knots, [c[i] for c in stops]) for i in range(3)], -1)[:, None]
        shade = np.linspace(1.04, 0.30, x1 - x0)[None, :, None] ** (1, 1.12, 1.2)
        rgb[y0:y1, x0:x1] = patch * (shade if u0 == ENAMEL[0] else 1)
        bump[y0:y1, x0:x1] = (0.5, 0.5, 1)
        inner[y0:y1, x0:x1] = True
    # beard and brows scatter light, bare skin has a slight sheen
    dark = smoothstep(0.30, 0.12, blur(lum.astype(np.float32), 2))
    rough = 0.50 * (1 - dark) + 0.86 * dark
    rough = np.where(k > 0.5, 0.95, rough)
    rough[inner] = np.where(tongue[..., 0] > 0.5, 0.34, 0.5)[inner]
    x0, x1 = int((ENAMEL[0] - 0.002) * size), int((ENAMEL[1] + 0.002) * size)
    rough[y0:y1, x0:x1] = np.linspace(0.19, 0.48, x1 - x0)
    rough[y0:y1, x1 : int((GUM[1] + 0.002) * size)] = 0.3
    skinny = inner | (skin & (k < 0.5) & (dark < 0.6))
    save(rgb, 'av-head', size, 84)
    save(packed(bump, rough.astype(np.float32), skinny), 'av-head-n', 1024, 88)


OUT.mkdir(parents=True, exist_ok=True)
model = Portrait(PORTRAIT)
for job in (head, body):
    if not ONLY or job.__name__ in ONLY:
        job(model)
