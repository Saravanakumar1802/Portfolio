"""The room itself: floor, walls, window, door, ceiling coves, wall pieces."""
import math
import random

from kit import at, box, cyl, define, grid, lathe, ngon, prism, raw, rrect, tube

XL, XR, ZB, ZF, H = -3.1, 2.4, -1.6, 6.5, 2.9
WIN = dict(x0=-2.72, x1=-0.92, y0=0.8, y1=2.42)
DOOR = dict(z0=-0.5, z1=0.45, h=2.12)
HALL = dict(x0=-5.0, z0=-0.95, z1=1.0, h=2.5)
rnd = random.Random(7)


def materials():
    define('floor', '#b98f74', 0.5, tex='herringbone_parquet', size=1.9, nrm=0.35, lm='tex', plane='floor')
    define('wall', '#36447c', 0.82, tex='beige_wall_001', size=1.6, nrm=0.9, lm='tex', albedo=False, roughtex=False)
    define('hallwall', '#d9c7ae', 0.85, tex='beige_wall_001', size=1.6, nrm=0.6, lm='tex', albedo=False, roughtex=False)
    define('ceiling', '#c9cbd8', 0.92, lm='tex')
    define('trim', '#222b52', 0.45, lm='tex')
    define('alu', '#0d0f16', 0.38, 0.55)
    define('stone', '#b9b7b4', 0.35, lm='tex')
    define('wood', '#c79a78', 0.5, tex='smoked_walnut_veneer', size=1.1, nrm=0.45, lm='tex', coat=0.15)
    define('wooddark', '#6d5040', 0.55, tex='smoked_walnut_veneer', size=1.1, nrm=0.45, lm='tex')
    define('slat', '#a87a58', 0.52, tex='smoked_walnut_veneer', size=1.1, nrm=0.4)
    define('feltback', '#0c0d13', 0.98, lm='tex')
    define('curtain', '#8d90a6', 0.95, tex='rough_linen', size=0.5, nrm=0.8, sheen=0.3, albedo=False, roughtex=False, sides=2)
    for n, c in (('felt0', '#273058'), ('felt1', '#1e2647'), ('felt2', '#36417a'), ('feltred', '#a5212c')):
        define(n, c, 0.97, tex='polar_fleece', size=0.22, nrm=0.7, sheen=0.4, albedo=False, roughtex=False)
    define('hexled', '#8fd0ff', 0.4, emit=5.0, glow='decor')
    define('neon', '#ff2b48', 0.3, emit=16.0, glow='neon')
    define('neon2', '#69c8ff', 0.3, emit=12.0, glow='neon')
    define('cove', '#ff5a72', 0.4, emit=5.0, glow='decor')
    define('downlight', '#ffd9ae', 0.4, emit=14.0, glow='base')
    define('acrylic', '#dfe8ff', 0.05, spec=0.5, glass=True)
    define('steel', '#a9adb8', 0.3, 0.95)
    define('blacksteel', '#15171d', 0.42, 0.6)
    define('plastic', '#111319', 0.5)
    define('plasticwhite', '#d8d9dc', 0.42)
    define('cable', '#0a0b0e', 0.55)
    define('cablered', '#b3202f', 0.6)
    define('brass', '#c79a4e', 0.3, 0.95)
    define('paper', '#e9e4d6', 0.9)
    define('poster', '#ffffff', 0.7, lm='tex', art='poster')
    define('poster2', '#ffffff', 0.7, lm='tex', art='poster2')
    define('rug', '#ffffff', 0.98, tex='curly_teddy_natural', size=0.2, nrm=1.0, sheen=0.5, lm='tex', albedo=False, roughtex=False, art='rug')


def plane(name, a, b, c, d, mat, uvscale=None, **kw):
    """Quad a-b-c-d with metric UVs (u along a-b, v along a-d)."""
    import mathutils

    A, B, D = map(mathutils.Vector, (a, b, d))
    w, h = (B - A).length, (D - A).length
    return raw(name, [a, b, c, d], [(0, 1, 2, 3)], mat, [(0, 0), (w, 0), (w, h), (0, h)], weighted=False, **kw)


def holed(name, w0, w1, h0, h1, hole, mat, put):
    """Wall split into rectangles around one opening; put(u, v) -> 3D point."""
    u0, u1, v0, v1 = hole
    us, vs = [w0, u0, u1, w1], [h0, v0, v1, h1]
    vv = [put(u, v) for v in vs for u in us]
    uv = [(u, v) for v in vs for u in us]
    f = [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(3) for i in range(3) if (i, j) != (1, 1) and us[i + 1] - us[i] > 1e-6 and vs[j + 1] - vs[j] > 1e-6]
    return raw(name, vv, f, mat, uv, weighted=False)


def shell():
    plane('floor', (HALL['x0'], 0, ZF), (XR, 0, ZF), (XR, 0, ZB), (HALL['x0'], 0, ZB), 'floor')
    plane('ceiling', (XL, H, ZB), (XR, H, ZB), (XR, H, ZF), (XL, H, ZF), 'ceiling')
    w = WIN
    holed('back', XL, XR, 0, H, (w['x0'], w['x1'], w['y0'], w['y1']), 'wall', lambda u, v: (u, v, ZB))
    d = DOOR
    holed('left', -ZF, -ZB, 0, H, (-d['z1'], -d['z0'], 0, d['h']), 'wall', lambda u, v: (XL, v, -u))
    plane('right', (XR, 0, ZB), (XR, 0, ZF), (XR, H, ZF), (XR, H, ZB), 'wall')
    plane('front', (XR, 0, ZF), (XL, 0, ZF), (XL, H, ZF), (XR, H, ZF), 'wall')
    # window reveal
    t = 0.2
    x0, x1, y0, y1 = w['x0'], w['x1'], w['y0'], w['y1']
    plane('rv_l', (x0, y0, ZB), (x0, y0, ZB - t), (x0, y1, ZB - t), (x0, y1, ZB), 'wall')
    plane('rv_r', (x1, y0, ZB - t), (x1, y0, ZB), (x1, y1, ZB), (x1, y1, ZB - t), 'wall')
    plane('rv_t', (x0, y1, ZB - t), (x1, y1, ZB - t), (x1, y1, ZB), (x0, y1, ZB), 'wall')
    box('sill', (x1 - x0 + 0.16, 0.035, 0.36), 'stone', ((x0 + x1) / 2, y0 - 0.0175, ZB - 0.02), bevel=0.006, seg=3)
    # skirting, with a quarter-round top
    sk = [(0, 0), (0.016, 0), (0.016, 0.078), (0.011, 0.088), (0, 0.092)]

    def skirt(name, l, loc, ry):
        with at(loc, (0, ry, 0)):
            prism(name, sk, l, 'trim', bevel=0)

    skirt('sk_b', XR - XL, ((XL + XR) / 2, 0, ZB), -math.pi / 2)
    skirt('sk_r', ZF - ZB, (XR, 0, (ZF + ZB) / 2), math.pi)
    skirt('sk_l1', d['z0'] - 0.07 - ZB, (XL, 0, (d['z0'] - 0.07 + ZB) / 2), 0)
    skirt('sk_l2', ZF - d['z1'] - 0.07, (XL, 0, (ZF + d['z1'] + 0.07) / 2), 0)
    # hallway behind the door
    h = HALL
    plane('h_l', (h['x0'], 0, h['z1']), (h['x0'], 0, h['z0']), (h['x0'], h['h'], h['z0']), (h['x0'], h['h'], h['z1']), 'hallwall')
    plane('h_b', (h['x0'], 0, h['z0']), (XL - 0.12, 0, h['z0']), (XL - 0.12, h['h'], h['z0']), (h['x0'], h['h'], h['z0']), 'hallwall')
    plane('h_f', (XL - 0.12, 0, h['z1']), (h['x0'], 0, h['z1']), (h['x0'], h['h'], h['z1']), (XL - 0.12, h['h'], h['z1']), 'hallwall')
    plane('h_t', (h['x0'], h['h'], h['z0']), (XL - 0.12, h['h'], h['z0']), (XL - 0.12, h['h'], h['z1']), (h['x0'], h['h'], h['z1']), 'hallwall')
    holed('h_r', h['z0'], h['z1'], 0, h['h'], (d['z0'], d['z1'], 0, d['h']), 'hallwall', lambda u, v: (XL - 0.12, v, u))
    # architrave and jambs
    for zz, s in ((d['z0'], -1), (d['z1'], 1)):
        box('jamb', (0.13, d['h'], 0.024), 'trim', (XL - 0.06, d['h'] / 2, zz - s * 0.012), bevel=0.002)
        box('arch', (0.018, d['h'] + 0.07, 0.07), 'trim', (XL + 0.009, d['h'] / 2 + 0.035, zz + s * 0.035), bevel=0.004)
    box('head', (0.13, 0.024, d['z1'] - d['z0']), 'trim', (XL - 0.06, d['h'] - 0.012, (d['z0'] + d['z1']) / 2), bevel=0.002)
    box('archt', (0.018, 0.07, d['z1'] - d['z0'] + 0.14), 'trim', (XL + 0.009, d['h'] + 0.035, (d['z0'] + d['z1']) / 2), bevel=0.004)
    # door leaf, swung open into the hall
    with at((XL - 0.125, 0, d['z0'] + 0.03), (0, math.radians(172), 0)):
        dw, dh = d['z1'] - d['z0'] - 0.055, d['h'] - 0.035
        box('leaf', (dw, dh, 0.04), 'wood', (dw / 2, dh / 2 + 0.008, 0), bevel=0.003, grain='y')
        for s in (1, -1):
            cyl('rose', 0.026, 0.008, 'steel', (dw - 0.07, 1.02, s * 0.024), (math.pi / 2, 0, 0))
            tube('lever', [(dw - 0.07, 1.02, s * 0.02), (dw - 0.07, 1.02, s * 0.06), (dw - 0.1, 1.02, s * 0.066), (dw - 0.19, 1.02, s * 0.066)], 0.0085, 'steel', seg=12)


def window():
    x0, x1, y0, y1 = WIN['x0'], WIN['x1'], WIN['y0'], WIN['y1']
    z, cx, cy = ZB - 0.13, (x0 + x1) / 2, (y0 + y1) / 2
    f = 0.045
    for y, hh in ((y0 + f / 2, f), (y1 - f / 2, f)):
        box('wf', (x1 - x0, hh, 0.07), 'alu', (cx, y, z), bevel=0.003)
    n = 3
    pw = (x1 - x0) / n
    for i in range(n + 1):
        box('wm', (f if i in (0, n) else 0.06, y1 - y0, 0.07), 'alu', (min(max(x0 + i * pw, x0 + f / 2), x1 - f / 2), cy, z), bevel=0.003)
    for i in range(n):  # sash rims and rubber gaskets
        px = x0 + (i + 0.5) * pw
        w, h = pw - 0.07, y1 - y0 - 0.1
        for s in (-1, 1):
            box('sash', (0.018, h, 0.04), 'alu', (px + s * (w / 2 - 0.009), cy, z + 0.008), bevel=0.002)
            box('sash', (w, 0.018, 0.04), 'alu', (px, cy + s * (h / 2 - 0.009), z + 0.008), bevel=0.002)
    box('handle0', (0.024, 0.07, 0.012), 'steel', (x0 + pw + 0.052, cy - 0.1, z + 0.036), bevel=0.003)
    tube('handle', [(x0 + pw + 0.052, cy - 0.1, z + 0.038), (x0 + pw + 0.052, cy - 0.1, z + 0.066), (x0 + pw + 0.052, cy - 0.135, z + 0.07), (x0 + pw + 0.052, cy - 0.22, z + 0.07)], 0.0075, 'steel', seg=10)
    # curtain rail
    yr = 2.56
    cyl('rail', 0.013, 2.42, 'blacksteel', (cx - 0.02, yr, ZB + 0.11), (0, 0, math.pi / 2), seg=16)
    for x in (cx - 1.24, cx + 1.2):
        lathe('finial', [(0, -0.03), (0.02, -0.026), (0.026, 0), (0.02, 0.026), (0, 0.03)], 'blacksteel', (x, yr, ZB + 0.11), (0, 0, math.pi / 2), seg=20)
    for x in (cx - 1.1, cx + 1.06):
        tube('rbr', [(x, yr, ZB + 0.11), (x, yr - 0.015, ZB + 0.05), (x, yr - 0.02, ZB)], 0.007, 'blacksteel', seg=8)
        cyl('rbp', 0.024, 0.008, 'blacksteel', (x, yr - 0.02, ZB + 0.004), (math.pi / 2, 0, 0))
    curtain('cl', cx - 1.2, cx - 0.86, 9, 1)
    curtain('cr', cx + 0.8, cx + 1.17, 10, 5)


def curtain(name, xa, xb, pleats, seed):
    r = random.Random(seed)
    ph = [r.uniform(-0.55, 0.55) for _ in range(pleats + 3)]
    amp = [r.uniform(0.75, 1.25) for _ in range(pleats + 3)]
    top, bot = 2.535, 0.035

    def at_(arr, x):
        i = int(x)
        t = x - i
        t = t * t * (3 - 2 * t)
        return arr[i] * (1 - t) + arr[i + 1] * t

    def fn(u, v):
        y = bot + (top - bot) * v
        drop = 1 - v
        k = u * pleats
        a = k * math.tau + at_(ph, k) * (0.3 + 1.3 * drop)
        depth = 0.027 * at_(amp, k) * (0.72 + 0.5 * drop)
        fold = math.sin(a) + 0.22 * math.sin(2 * a + 1.0 + drop * 2)
        x = xa + (xb - xa) * u + 0.012 * math.sin(a * 0.5 + drop * 3) * drop + (u - 0.5) * 0.05 * drop
        return (x + 0.006 * math.cos(a), y, ZB + 0.11 + depth * fold + 0.006 * math.sin(y * 7 + k) * drop)

    W = (xb - xa) * 2.1
    grid(name, fn, pleats * 10, 26, 'curtain', uv=lambda u, v: (u * W, v * 2.5))
    n = pleats
    for i in range(n):
        x = xa + (xb - xa) * (i + 0.5) / n
        lathe('ring', [(0.019, -0.002), (0.021, 0), (0.019, 0.002), (0.017, 0), (0.019, -0.002)], 'blacksteel', (x, 2.556, ZB + 0.11), (0, 0.25, math.pi / 2), seg=16)


def coves():
    """Lit ledges below the ceiling along the back and right walls."""
    prof = [(0, 0), (0.15, 0), (0.15, 0.07), (0.138, 0.07), (0.138, 0.02), (0, 0.02)]
    y = 2.66
    with at((0, y, ZB), (0, -math.pi / 2, 0)):
        prism('cove_b', prof, (XR - XL), 'ceiling', loc=(0, 0, -(XL + XR) / 2), bevel=0)
    with at((XR, y, 0), (0, math.pi, 0)):
        prism('cove_r', prof, ZF - ZB, 'ceiling', loc=(0, 0, -(ZF + ZB) / 2), bevel=0)
    box('led_b', (XR - XL - 0.2, 0.006, 0.012), 'cove', ((XL + XR) / 2, y + 0.026, ZB + 0.1), bevel=0)
    box('led_r', (0.012, 0.006, ZF - ZB - 0.2), 'cove', (XR - 0.1, y + 0.026, (ZB + ZF) / 2), bevel=0)


HEX_R, HEX_GAP, HEX_C = 0.118, 0.014, (0.72, 1.36)
ROWS = [4, 5, 6, 5, 4]
ACCENT = {(0, 2), (1, 2), (2, 3), (3, 3), (4, 3)}
LED = {(1, 0), (2, 5), (4, 0), (3, 4)}


def hexwall():
    w, step = math.sqrt(3) * HEX_R, 1.5 * HEX_R
    k = 0
    for row, count in enumerate(ROWS):
        for i in range(count):
            off = i - (count - 1) / 2
            x, y = HEX_C[0] + off * w, HEX_C[1] + row * step
            c = math.hypot(off / 3, (row - 2) / 2.2)
            red, led = (row, i) in ACCENT, (row, i) in LED
            d = 0.024 + (1 - min(1, c)) * 0.012 + (0.016 if red else 0)
            r = HEX_R - HEX_GAP / 2
            m = 'feltred' if red else ('felt0', 'felt1', 'felt2', 'felt1', 'felt0')[k % 5]
            if led:  # diffuser rim standing off the wall behind the panel
                prism('hexled', ngon(6, r + 0.003, math.pi / 6), 0.008, 'hexled', (x, y, ZB + 0.010), bevel=0.001, seg=1)
            prism('hex', ngon(6, r, math.pi / 6), d, m, (x, y, ZB + d / 2 + (0.016 if led else 0)), bevel=0.007, seg=3)
            k += 1


def neon():
    """</> bent from glass tube on an acrylic carrier."""
    cx, cy, z = -0.34, 2.1, ZB + 0.05
    s = 0.155
    with at((cx, cy, z)):
        for mat, pts in (
            ('neon', [(-1.02, 0.62), (-1.68, 0.03), (-1.68, -0.03), (-1.02, -0.62)]),
            ('neon2', [(0.27, 0.86), (-0.27, -0.86)]),
            ('neon', [(1.02, 0.62), (1.68, 0.03), (1.68, -0.03), (1.02, -0.62)]),
        ):
            p = [(x * s, y * s, 0) for x, y in pts]
            a, b = p[0], p[-1]
            tube(mat, p, 0.0068, mat, seg=12, smooth=False)
            for q in (a, b):  # blacked-out electrode ends dive to the backing
                tube('neonend', [q, (q[0], q[1], -0.008), (q[0], q[1], -0.03)], 0.0072, 'plastic', seg=10, n=4)
        prism('acryl', rrect(0.62, 0.34, 0.03), 0.005, 'acrylic', (0, 0, -0.03), bevel=0.0012, lm='none')
        for x in (-0.285, 0.285):
            for y in (-0.145, 0.145):
                cyl('stand', 0.0065, 0.034, 'steel', (x, y, -0.033), (math.pi / 2, 0, 0), seg=16)
        tube('ncable', [(0.27, -0.13, -0.034), (0.28, -0.2, -0.042), (0.262, -0.42, -0.046), (0.27, -0.72, -0.046), (0.2, -1.1, -0.046), (0.24, -1.33, -0.044)], 0.0022, 'cable', seg=6)


def shelf():
    x0, x1, y, dp = 1.62, 2.36, 1.985, 0.23
    cx = (x0 + x1) / 2
    box('shelf', (x1 - x0, 0.03, dp), 'wood', (cx, y, ZB + dp / 2), bevel=0.003, seg=3)
    for x in (x0 + 0.1, x1 - 0.1):
        box('brk', (0.022, 0.13, 0.005), 'blacksteel', (x, y - 0.08, ZB + 0.0025), bevel=0.001)
        tube('brk2', [(x, y - 0.135, ZB + 0.006), (x, y - 0.017, ZB + dp - 0.03)], 0.0045, 'blacksteel', seg=8, smooth=False)
        box('brk3', (0.022, 0.004, dp - 0.02), 'blacksteel', (x, y - 0.017, ZB + dp / 2), bevel=0.001)
    box('sled', (x1 - x0 - 0.06, 0.005, 0.009), 'cove', (cx, y - 0.0175, ZB + 0.03), bevel=0)


def rightwall():
    """Acoustic oak slats with a light line, framed prints, AC unit."""
    z0, z1 = ZB + 0.02, -0.12
    box('slatback', (0.012, H - 0.33, z1 - z0), 'feltback', (XR - 0.006, (H - 0.33) / 2 + 0.09, (z0 + z1) / 2), bevel=0)
    n = 36
    for i in range(n):
        z = z0 + (i + 0.5) * (z1 - z0) / n
        box('slat', (0.016, H - 0.34, 0.027), 'slat', (XR - 0.02, (H - 0.34) / 2 + 0.095, z), bevel=0.0022, seg=2, grain='y')
    box('slatled', (0.008, H - 0.4, 0.008), 'cove', (XR - 0.01, (H - 0.4) / 2 + 0.12, z1 + 0.012), bevel=0)
    frame('poster', (XR, 1.62, 0.36), 0.6, 0.86)
    frame('poster2', (XR, 1.62, 1.15), 0.6, 0.86)
    with at((XR, 2.3, 0.72), (0, -math.pi / 2, 0)):  # split AC
        body = [(0, 0.15), (0.17, 0.15), (0.2, 0.12), (0.215, 0.0), (0.2, -0.09), (0.15, -0.145), (0, -0.15)]
        with at((0, 0, 0), (0, -math.pi / 2, 0)):
            prism('ac', body, 0.92, 'plasticwhite', bevel=0.008, seg=3)
        box('acflap', (0.8, 0.004, 0.07), 'plasticwhite', (0, -0.125, 0.165), (0.62, 0, 0), bevel=0.0015)
        box('acgap', (0.8, 0.012, 0.05), 'plastic', (0, -0.128, 0.155), (0.62, 0, 0), bevel=0)


def frame(art, loc, w, h):
    with at(loc, (0, -math.pi / 2, 0)):
        b = 0.022
        for s in (-1, 1):
            box('fr', (b, h, 0.026), 'blacksteel', (s * (w - b) / 2, 0, 0.013), bevel=0.002)
            box('fr', (w - 2 * b, b, 0.026), 'blacksteel', (0, s * (h - b) / 2, 0.013), bevel=0.002)
        iw, ih = w - 2 * b, h - 2 * b
        raw(art, [(-iw / 2, -ih / 2, 0.012), (iw / 2, -ih / 2, 0.012), (iw / 2, ih / 2, 0.012), (-iw / 2, ih / 2, 0.012)], [(0, 1, 2, 3)], art, [(0, 0), (1, 0), (1, 1), (0, 1)], weighted=False)


def rug():
    """Round tufted rug: a slightly uneven edge and a soft crown."""
    R, seg = 1.12, 160
    cx, cz = 0.74, -0.1
    prof = [(0, 0.016), (0.25, 0.0165), (0.5, 0.016), (0.8, 0.0162), (0.96, 0.0155), (0.988, 0.0125), (1.0, 0.006), (0.998, 0.0)]
    vs, fs, uv = [(0, 0.016, 0)], [], [(0.5, 0.5)]
    for k, (r, y) in enumerate(prof[1:]):
        for i in range(seg):
            a = i / seg * math.tau
            j = 1 + (0.0022 * math.sin(a * 37) + 0.0016 * math.sin(a * 83 + 1)) * (k >= 4)
            vs.append((math.cos(a) * R * r * j, y, math.sin(a) * R * r * j))
            uv.append((0.5 + math.cos(a) * r / 2, 0.5 - math.sin(a) * r / 2))
    for i in range(seg):
        fs.append((0, 1 + (i + 1) % seg, 1 + i))
        for k in range(len(prof) - 2):
            a, b = 1 + k * seg, 1 + (k + 1) * seg
            fs.append((a + i, a + (i + 1) % seg, b + (i + 1) % seg, b + i))
    raw('rug', vs, fs, 'rug', uv, loc=(cx, 0, cz), weighted=False)


def downlights():
    """Recessed spots that graze the slats and the curtain and pick out the guitar."""
    for x, y, z in ((2.2, H, -0.95), (2.2, H, 0.36), (-2.55, H, -1.1), (1.9, H, 0.2)):
        lathe('dl', [(0.034, -0.004), (0.046, -0.006), (0.05, 0.0)], 'plasticwhite', (x, y, z), seg=36)
        lathe('dlb', [(0, 0.012), (0.03, 0.012), (0.036, -0.003)], 'steel', (x, y, z), seg=36)
        cyl('dle', 0.022, 0.003, 'downlight', (x, y - 0.0005, z), seg=28, bevel=0)


def sockets():
    for x, y, z, n in ((0.02, 0.42, ZB, 2), (1.72, 0.32, ZB, 1), (-0.72, 0.32, ZB, 1)):
        with at((x, y, z)):
            slabw = 0.146 if n == 2 else 0.086
            prism('sock', rrect(slabw, 0.086, 0.008), 0.009, 'plasticwhite', (0, 0, 0.0045), bevel=0.002)
            for i in range(n):
                ox = (i - (n - 1) / 2) * 0.07
                for dx, dy in ((0, 0.014), (-0.011, -0.008), (0.011, -0.008)):
                    cyl('pin', 0.0032, 0.002, 'plastic', (ox + dx, dy, 0.0092), (math.pi / 2, 0, 0), seg=10, bevel=0)
    with at((XL + 0.004, 1.2, DOOR['z1'] + 0.2), (0, math.pi / 2, 0)):  # light switch by the door
        prism('sw', rrect(0.086, 0.086, 0.008), 0.008, 'plasticwhite', bevel=0.002)
        prism('sw2', rrect(0.03, 0.046, 0.003), 0.008, 'plasticwhite', (0, 0, 0.004), (0.06, 0, 0), bevel=0.0015)


def build():
    shell()
    window()
    coves()
    hexwall()
    neon()
    shelf()
    rightwall()
    rug()
    downlights()
    sockets()
