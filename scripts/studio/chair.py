"""Racing-style desk chair, modelled around its own swivel axis (x = z = 0).
Local +z is where the sitter faces."""
import math

from kit import at, box, cyl, define, grid, lathe, loft, part, prism, raw, sellipse, soft, tube
from shapes import mark

SEAT = 0.515  # top of the cushion


def materials():
    define('leather', '#1c2138', 0.5, tex='brown_leather', size=0.42, nrm=0.75, albedo=False, roughtex=False, chair=True)
    define('leatherred', '#b4222f', 0.46, tex='brown_leather', size=0.42, nrm=0.75, albedo=False, roughtex=False, chair=True)
    define('suede', '#232b4b', 0.92, tex='scuba_suede', size=0.3, nrm=0.6, sheen=0.5, albedo=False, roughtex=False, chair=True)
    define('nylon', '#0d0e12', 0.5, chair=True)
    define('piston', '#c5cad6', 0.12, 1.0, chair=True)
    define('chairmetal', '#1a1c23', 0.35, 0.7, chair=True)
    define('thread', '#d8424f', 0.8, chair=True)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def emblem(name, height, depth, mat, cursor, loc, rot):
    """The site's mark, stitched on."""
    with at(loc, rot):
        for k, p in mark(height).items():
            prism(name, p, depth, cursor if k == 'cursor' else mat, bevel=0)


def roll(s0, s1):
    """Spacing across a panel: tight where it rolls over the outer edge."""
    if abs(s0) == 1 and abs(s1) == 1:
        return lambda u: (1 - math.cos(math.pi * u)) / 2
    if abs(s1) == 1:
        return lambda u: 1 - (1 - u) ** 2.4
    return lambda u: u


def back_half(v):
    """Half-width of the backrest at height v (0..1): waist, wings, head."""
    pts = [(0, 0.2), (0.1, 0.225), (0.3, 0.232), (0.5, 0.256), (0.64, 0.268), (0.73, 0.246), (0.8, 0.19), (0.88, 0.162), (0.95, 0.152), (0.985, 0.128), (1.0, 0.075)]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if v <= b:
            t = (v - a) / (b - a)
            t = t * t * (3 - 2 * t) if b < 0.9 else t
            return x + (y - x) * t
    return pts[-1][1]


BH = 0.84


def back_point(s, v, side):
    """s in -1..1 across, side +1 = front face, -1 = shell."""
    hw = back_half(v)
    x = s * hw
    y = v * BH
    lean = -0.012 * y + 0.03 * smooth(0.0, 0.3, v) * (1 - smooth(0.3, 0.62, v))  # lumbar swell
    e = abs(s)
    edge = max(0.0, 1 - e**5) ** 0.5
    if side > 0:
        bol = smooth(0.52, 0.8, e) * (0.05 * (1 - smooth(0.76, 0.86, v)) + 0.012)
        seam = -0.011 * math.exp(-(((e - 0.56) / 0.035) ** 2)) * (1 - smooth(0.93, 1.0, v))
        tuft = 0.0065 * (abs(math.sin(math.pi * y / 0.074)) ** 0.55 - 0.6) * (1 - smooth(0.46, 0.55, e)) * smooth(0.02, 0.08, v) * (1 - smooth(0.7, 0.76, v))
        z = lean + (0.052 + bol + seam + tuft) * edge
    else:
        z = lean - (0.044 + 0.014 * (1 - e * e)) * edge * (1 - 0.3 * v)
    top = smooth(0.955, 1.0, v)
    z = lean + (z - lean) * (1 - 0.72 * top)
    return (x, y, z)


def backrest():
    nv = 74

    def face(name, s0, s1, nu, side, mat, **kw):
        ease = roll(s0, s1)
        grid(name, lambda u, v: back_point(s0 + (s1 - s0) * ease(u), v, side), nu, nv, mat, uv=lambda u, v: ((s0 + (s1 - s0) * u) * 0.25, v * BH), toward=(0, 0, side), **kw)

    face('bc', -0.56, 0.56, 22, 1, 'suede')
    for s in (-1, 1):
        face('bw', s * 0.56, s * 0.86, 10, 1, 'leatherred')
        face('bo', s * 0.86, s * 1.0, 8, 1, 'leather')
        pipe = [back_point(s * 0.56, i / 60, 1) for i in range(2, 57)]
        tube('bp', [(x, y, z + 0.003) for x, y, z in pipe], 0.0032, 'thread', seg=6, smooth=False)
    face('bs', 1.0, -1.0, 34, -1, 'leather')
    lid = [back_point(-1 + i / 15, 1.0, 1) for i in range(31)] + [back_point(1 - i / 15, 1.0, -1) for i in range(31)]
    raw('blid', lid, [(i, i + 1, 60 - i, 61 - i) for i in range(30)], 'leather', [(p[0], p[2]) for p in lid], weighted=False)
    lid = [back_point(-1 + i / 15, 0.0, 1) for i in range(31)] + [back_point(1 - i / 15, 0.0, -1) for i in range(31)]
    raw('blid0', lid, [(i, i + 1, 60 - i, 61 - i)[::-1] for i in range(30)], 'leather', [(p[0], p[2]) for p in lid], weighted=False)
    # seams and monogram on the shell
    for s in (-0.62, 0.62):
        p = [back_point(s, i / 40, -1) for i in range(1, 39)]
        tube('bsm', [(x, y, z - 0.0006) for x, y, z in p], 0.0016, 'thread', seg=5, smooth=False)
    x, y, z = back_point(0, 0.86, -1)
    emblem('mono', 0.052, 0.0018, 'plasticwhite', 'thread', (0, y, z - 0.0012), (0.02, math.pi, 0))
    # cushions held by straps
    soft('head', (0.27, 0.125, 0.08), 'leatherred', (0, 0.735, 0.074), (-0.05, 0, 0), power=3.4, cuts=11, fn=lambda x, y, z: (x, y, z + 0.012 * math.cos(x * 9) - 0.01))
    emblem('headt', 0.034, 0.0012, 'plasticwhite', 'plasticwhite', (0, 0.735, 0.1168), (-0.05, 0, 0))
    soft('lumbar', (0.3, 0.155, 0.075), 'leather', (0, 0.2, 0.094), power=3.2, cuts=11, fn=lambda x, y, z: (x, y, z + 0.02 * (x / 0.15) ** 2))
    for y0, zz in ((0.2, 0.072), (0.735, 0.05)):
        for s in (-1, 1):
            hw = back_half(y0 / BH)
            pts = [(s * 0.12, y0, zz + 0.012), (s * (hw * 0.8), y0, 0.105 if y0 < 0.5 else 0.07), (s * (hw + 0.002), y0, 0.02), (s * hw * 0.9, y0, -0.03)]
            tube('strap', pts, 0.0022, 'nylon', seg=6, flat=5.5)


def seat_point(s, t, side):
    """s across (-1..1), t from back (0) to front (1)."""
    hw = 0.262 - 0.022 * (1 - smooth(0.0, 0.25, t)) - 0.03 * smooth(0.86, 1.0, t)
    x, z = s * hw, -0.225 + 0.5 * t
    e = abs(s)
    edge = max(0.0, 1 - e**6) ** 0.5
    front = smooth(0.78, 1.0, t)
    if side > 0:
        bol = smooth(0.6, 0.84, e) * 0.036 * (1 - 0.65 * front)
        seam = -0.01 * math.exp(-(((e - 0.62) / 0.032) ** 2))
        tuft = 0.006 * (abs(math.sin(math.pi * (z + 0.225) / 0.083)) ** 0.55 - 0.6) * (1 - smooth(0.52, 0.6, e)) * (1 - front)
        dish = -0.012 * (1 - e * e) * math.sin(math.pi * min(1, t * 1.15))
        y = 0.0 + bol + seam + tuft + dish - 0.05 * front * front
        y = y * edge - 0.05 * (1 - edge)
    else:
        y = (-0.098 - 0.006 * (1 - e * e) + 0.03 * front) * edge - 0.05 * (1 - edge)
    return (x, y, z)


def seat():
    nv = 44

    def face(name, s0, s1, nu, side, mat):
        ease = roll(s0, s1)
        grid(name, lambda u, v: seat_point(s0 + (s1 - s0) * ease(u), v, side), nu, nv, mat, uv=lambda u, v: ((s0 + (s1 - s0) * u) * 0.25, v * 0.5), toward=(0, side, 0))

    with at((0, SEAT, 0)):
        face('sc', -0.62, 0.62, 22, 1, 'suede')
        for s in (-1, 1):
            face('sw', s * 0.62, s * 0.88, 9, 1, 'leatherred')
            face('so', s * 0.88, s * 1.0, 8, 1, 'leather')
            tube('sp', [(x, y + 0.003, z) for x, y, z in [seat_point(s * 0.62, i / 40, 1) for i in range(1, 40)]], 0.003, 'thread', seg=6, smooth=False)
        face('su', 1.0, -1.0, 30, -1, 'leather')
        for t in (0.0, 1.0):
            lid = [seat_point(-1 + i / 15, t, 1) for i in range(31)] + [seat_point(1 - i / 15, t, -1) for i in range(31)]

            def fn(u, v, lid=lid, t=t):
                i = u * 30
                k = min(29, int(i))
                f = i - k
                a = [lid[k][j] * (1 - f) + lid[k + 1][j] * f for j in range(3)]
                b = [lid[61 - k][j] * (1 - f) + lid[60 - k][j] * f for j in range(3)]
                out = math.sin(math.pi * v) * 0.02 * (1 if t else -1) * math.sin(math.pi * u) ** 0.35
                return (a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v, a[2] + out)

            grid('slid', fn, 30, 8, 'leather', toward=(0, 0, 1 if t else -1))
        # side wings of the frame with recline hubs
        for s in (-1, 1):
            loft('hinge', [[(s * (0.252 + dx), y * k - 0.045, z * k - 0.2) for z, y in sellipse(0.062, 0.062, 2.2, 28)] for dx, k in ((0.0, 0.94), (0.006, 1.0), (0.026, 1.0), (0.032, 0.93))], 'nylon', sharp=40)
            lathe('hubr', [(0.036, 0.0), (0.041, 0.0022), (0.046, 0.0)], 'leatherred', (s * 0.2845, -0.045, -0.2), (0, 0, -s * math.pi / 2), seg=36)
            cyl('hubb', 0.012, 0.006, 'steel', (s * 0.286, -0.045, -0.2), (0, 0, math.pi / 2), seg=20)
        tube('lev', [(0.27, -0.09, -0.12), (0.3, -0.1, -0.1), (0.318, -0.09, -0.02), (0.318, -0.088, 0.02)], 0.0065, 'nylon', seg=10)


def armrests():
    for s in (-1, 1):
        with at((s * 0.315, 0, 0.0)):
            box('abr', (0.085, 0.012, 0.075), 'chairmetal', (-s * 0.05, SEAT - 0.108, 0), bevel=0.003)
            box('ast', (0.026, 0.16, 0.07), 'nylon', (0, SEAT - 0.04, 0), bevel=0.007, seg=3)
            box('ast2', (0.018, 0.12, 0.05), 'chairmetal', (0, SEAT + 0.08, 0), bevel=0.004)
            cyl('abt', 0.007, 0.004, 'leatherred', (s * 0.0145, SEAT + 0.02, 0), (0, 0, math.pi / 2), seg=16)
            box('aca', (0.07, 0.016, 0.13), 'nylon', (0, SEAT + 0.142, 0.01), bevel=0.005, seg=3)
            soft('apad', (0.092, 0.03, 0.262), 'nylon', (0, SEAT + 0.162, 0.018), power=4.2, cuts=9)


def base():
    with at((0, 0, 0)):
        lathe('hub', [(0, 0.125), (0.03, 0.125), (0.036, 0.12), (0.04, 0.095), (0.048, 0.08), (0.05, 0.062), (0, 0.062)], 'nylon', seg=40, sharp=35)
        for i in range(5):
            a = i / 5 * math.tau + math.pi / 2
            with at((0, 0, 0), (0, a, 0)):
                rings = []
                for t in (0, 0.12, 0.35, 0.6, 0.85, 0.96, 1.0):
                    x = 0.035 + 0.275 * t
                    w = 0.031 - 0.011 * t
                    h = (0.021 - 0.009 * t) * (0.7 if t == 1 else 1)
                    y = 0.093 - 0.02 * t - 0.012 * math.sin(math.pi * t) * 0.0
                    rings.append([(x, y + py, pz) for pz, py in sellipse(w * (0.75 if t == 1 else 1), h, 3.4, 20)])
                loft('spoke', rings, 'nylon', sharp=45)
                box('inlay', (0.17, 0.0016, 0.008), 'leatherred', (0.17, 0.1005 + 0.0006, 0), (0, 0, -0.105), bevel=0.0005)
        for i in range(5):
            a = i / 5 * math.tau + math.pi / 2
            with part(f'caster{i}', (0.298 * math.cos(a), 0, -0.298 * math.sin(a)), (0, a + 1.1 * (i + 1), 0)):
                cyl('cst', 0.0055, 0.03, 'steel', (0, 0.064, 0), seg=14)
                with at((0.013, 0, 0)):
                    box('fork', (0.02, 0.03, 0.013), 'nylon', (-0.006, 0.045, 0), bevel=0.004)
                    for z in (-0.0165, 0.0165):
                        lathe('wheel', [(0, 0.0095), (0.012, 0.0095), (0.0145, 0.007), (0.022, 0.0075), (0.0262, 0.0062), (0.0275, 0.002), (0.0275, -0.004), (0.026, -0.0075), (0, -0.0075)], 'nylon', (0, 0.0275, z), (math.pi / 2 * (1 if z > 0 else -1), 0, 0), seg=28, sharp=35)
                        lathe('wring', [(0.0165, 0.0078), (0.0195, 0.0082), (0.0215, 0.0077)], 'leatherred', (0, 0.0275, z), (math.pi / 2 * (1 if z > 0 else -1), 0, 0), seg=28)


def column():
    lathe('cup', [(0.036, 0.12), (0.0365, 0.2), (0.034, 0.204), (0.0305, 0.205)], 'nylon', seg=32, sharp=40)
    lathe('cup2', [(0.0305, 0.2), (0.0305, 0.275), (0.028, 0.279), (0.0255, 0.28)], 'nylon', seg=32, sharp=40)


def mechanism():
    cyl('pist', 0.0142, 0.16, 'piston', (0, 0.33, 0), seg=28)
    box('plate', (0.2, 0.016, 0.24), 'chairmetal', (0, SEAT - 0.112, 0.01), bevel=0.003)
    box('mech', (0.1, 0.055, 0.2), 'chairmetal', (0, SEAT - 0.142, 0.01), bevel=0.012, seg=3)
    cyl('knob', 0.024, 0.045, 'nylon', (0, SEAT - 0.15, 0.13), (math.pi / 2, 0, 0), seg=24, bevel=0.004)
    tube('gas', [(0.05, SEAT - 0.13, 0.04), (0.13, SEAT - 0.135, 0.045), (0.24, SEAT - 0.128, 0.05), (0.285, SEAT - 0.122, 0.052)], 0.0052, 'chairmetal', seg=10)
    tube('gasg', [(0.24, SEAT - 0.128, 0.05), (0.292, SEAT - 0.121, 0.052)], 0.0088, 'nylon', seg=12, smooth=False)


def build():
    with part('chairBase'):
        base()
        column()
    with part('chairSeat'):
        mechanism()
        seat()
        armrests()
        with part('chairBack', (0, SEAT - 0.045, -0.2), (-0.13, 0, 0)):
            with at((0, 0.03, 0.0)):
                backrest()
