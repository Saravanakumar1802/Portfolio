"""Full-size electric guitar on a wall hanger: 648 mm scale, 22 frets, flamed
top under a sunburst. Millimetres, seen from the front with the neck up."""
import math

import numpy as np
from kit import at, box, cyl, define, lathe, part, prism, raw, rrect, soft, tube
from plates import decal, inset, plate, smooth
from shapes import BODY, BRIDGE, GUARD, HEAD, NUT, POSTS, flowing, fret, mark

PLACE = (2.14, 1.765, -1.53)
CELL = {}  # places in the atlas, filled in by props.py
FACE = 9.5  # how far the fingerboard stands over the body's front
STRINGS = [-26.0, -15.6, -5.2, 5.2, 15.6, 26.0]


def materials():
    define('guard', '#ece7d9', 0.24)
    define('guardply', '#0b0c10', 0.4)
    define('pickup', '#f1ecdf', 0.3)
    define('gchrome', '#d6dae1', 0.12, 1.0)
    define('gsteel', '#b9bec8', 0.28, 1.0)
    define('gbone', '#ebe5d3', 0.35)
    define('gpearl', '#e6e9ea', 0.22)
    define('gink', '#14161d', 0.3)
    define('ginkred', '#c21f38', 0.3)
    define('gstring', '#c9c3b4', 0.32, 0.85)
    define('gpad', '#14151a', 0.75)


def spot(cell, u, v):
    """Texture coordinates of a place (0..1, v upwards) in one atlas cell."""
    c = CELL[cell]
    return (c['x'] + min(1, max(0, u)) * c['s'], 1 - (c['y'] + (1 - min(1, max(0, v))) * c['s']))


def top(x, y):
    return spot('guitar_top', (x + 235) / 470, (y + 3) / 470)


def maple(x, y):  # the grain runs along the neck
    return spot('guitar_neck', 0.34 + (x + 45) / 90 * 0.4, (y - 330) / 670)


def body():
    o = flowing(BODY, 11, 30)

    def front(x, y, d):
        # the edge falls away under the player's forearm
        s = -0.96 * x + 0.28 * y - 116
        cut = 15 * smooth(0, 66, s) * smooth(285, 215, y)
        return (x, y, -d - cut)

    plate('gbody', o, front, 'atlas', 45, edge=10, step=25, rows=(17,), turns=4, paint=top)
    guard = flowing(GUARD, 6, 30)
    disc = lambda name, r, x, y, z, mat: decal(name, [(r * math.cos(a), r * math.sin(a)) for a in np.arange(8) / 8 * math.tau], lambda u, v: (x + u, y + v, z), mat)  # noqa: E731
    plate('gply', inset(guard, -0.8), lambda x, y, d: (x, y, 1.5 - d), 'guardply', 1.5, edge=0.3, step=200, turns=1)
    plate('gguard', guard, lambda x, y, d: (x, y, 2.5 - d), 'guard', 0.9, edge=0.5, step=70, turns=1)
    for x, y in ((-79, 418), (-68, 340), (-51, 214), (-20, 197), (44, 184), (72, 113), (112, 98), (101, 196), (93, 276), (107, 370), (62, 377)):
        disc('gscrew', 2.3, x, y, 2.7, 'gsteel')
    # three single-coil pickups, the last one slanted
    for y, slant in ((327, 0), (265, 0), (209, -0.16)):
        with at((0, y, 0), (0, 0, slant)):
            prism('gpickup', rrect(85, 18.5, 9, 5), 6.5, 'pickup', (0, 0, 5.4), bevel=1.6, seg=1)
            for k in range(6):
                disc('gpole', 2.4, (k - 2.5) * 10.4, 0, 8.85, 'gsteel')
    for x, y in ((72, 206), (87, 167), (102, 129)):
        with at((x, y, 2.5), (math.pi / 2, 0, 0)):
            lathe('gknob', [(12.8, 0), (12.6, 2.2), (9.6, 5.2), (8.7, 12.4), (7.6, 13.6), (0, 13.6)], 'pickup', seg=22, sharp=40)
    with at((83, 248, 2.5), (0, 0, 0.42)):
        prism('gslot', rrect(3, 26, 1.2, 2), 0.4, 'guardply', bevel=0)
        with at((0, 5, 6), (-0.35, 0, 0)):
            box('gswitch', (2, 4, 13), 'pickup', bevel=0.8, seg=1)
    # bridge: plate, six saddles, the arm hanging down
    prism('gplate', rrect(74, 42, 3, 3), 3, 'gchrome', (0, BRIDGE - 2, 3.4), bevel=0.8, seg=2)
    for x in STRINGS:
        box('gsaddle', (9.8, 21, 2.4), 'gchrome', (x, BRIDGE - 4, 6.4), bevel=0.5, seg=1)
        box('gsaddle', (9.8, 4.6, 5.4), 'gchrome', (x, BRIDGE, 7.8), bevel=0.9, seg=1)
        box('gslotb', (2.2, 8, 0.4), 'guardply', (x, BRIDGE - 9, 7.6), bevel=0)
    tube('garm', [(33, BRIDGE - 4, 4), (34, BRIDGE - 5, 19), (37, BRIDGE - 14, 29), (47, BRIDGE - 48, 31), (58, BRIDGE - 92, 27)], 2.5, 'gchrome', seg=8, n=5)
    tube('gtip', [(56.4, BRIDGE - 86, 27.6), (59.6, BRIDGE - 98.5, 26.4)], 4.2, 'pickup', seg=10, smooth=False)
    with at((121, 63, -1.5), (0.0, 0.16, 0.62)):
        soft('gjack', (31, 62, 9), 'gchrome', power=3, cuts=4)
        cyl('gjackh', 5.6, 1.0, 'guardply', (0, -6, 4.6), (math.pi / 2, 0, 0), seg=14, bevel=0)
    for x, y in ((-3, 1), (-108, 463)):
        with at((x, y, -22), (0 if y > 100 else math.pi, 0, 0)):
            lathe('gpin', [(4, 0), (3.6, 7), (6.8, 9.5), (6.8, 11.5), (0, 12.5)], 'gchrome', seg=14)


def neck():
    wide = lambda y: 28.2 + (21.0 - 28.2) * (y - 342) / (NUT - 342)  # noqa: E731
    # rounded maple below, rosewood with a slight crown on top
    rings, V, F, uv = [], [], [], []
    ys = np.linspace(342, NUT + 1, 6)
    for y in ys:
        w = wide(y)
        rings.append([(w * math.cos(a), y, FACE - 5.2 + 15.5 * math.sin(a) * (1 if y > 420 else 1.6)) for a in np.linspace(0, -math.pi, 10)])
    m = len(rings[0])
    for r in rings:
        V += r
        uv += [maple(p[0] * 0.8, p[1]) for p in r]
    F = [(k * m + i, (k + 1) * m + i, (k + 1) * m + i + 1, k * m + i + 1) for k in range(len(rings) - 1) for i in range(m - 1)]
    raw('gneck', V, F, 'atlas', uv, sharp=50, weighted=False)
    V, uv, across = [], [], (-1, -1, -0.93, -0.5, 0, 0.5, 0.93, 1, 1)
    for y in ys:
        w = wide(y)
        for i, u in enumerate(across):
            low = i in (0, len(across) - 1)
            V.append((w * u, y, FACE - 5.4 if low else FACE - 1.0 * u * u - (0.8 if abs(u) == 1 else 0)))
            uv.append(spot('guitar_neck', 0.066 + u * 0.058, (y - 341) / 474))
    m = len(across)
    F = [(k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i) for k in range(len(ys) - 1) for i in range(m - 1)]
    raw('gboard', V, F, 'atlas', uv, sharp=50, weighted=False)
    e = 342
    w = wide(e)
    raw('gboardend', [(-w, e, FACE - 5.4), (w, e, FACE - 5.4), (w, e, FACE - 1.8), (0, e, FACE), (-w, e, FACE - 1.8)], [(0, 1, 2, 3, 4)], 'gink', [(0, 0)] * 5, weighted=False)
    for k in range(1, 23):
        y, w = fret(k), wide(fret(k)) - 0.4
        P = [(s * w * u, y + dy, FACE - 1.0 * u * u + dz) for dy, dz in ((-1.35, -0.1), (-0.7, 1.05), (0.7, 1.05), (1.35, -0.1)) for u, s in ((1, -1), (0, 1), (1, 1))]
        raw('gfret', P, [(3 * j + i, 3 * j + i + 1, 3 * j + i + 4, 3 * j + i + 3) for j in range(3) for i in range(2)], 'gsteel', [(0, 0)] * len(P), sharp=80, weighted=False)
    for k in (3, 5, 7, 9, 12, 15, 17, 19, 21):
        y = (fret(k) + fret(k - 1)) / 2
        for x in (-9.5, 9.5) if k == 12 else (0,):
            decal('gdot', [(3.2 * math.cos(a), 3.2 * math.sin(a)) for a in np.arange(12) / 12 * math.tau], lambda u, v: (x + u, y + v, FACE - 0.001 * x * x + 0.12), 'gpearl')
    box('gnut', (42.6, 3.6, 6.4), 'gbone', (0, NUT + 1.6, FACE - 1.6), bevel=0.8, seg=1)
    # headstock, set back behind the fingerboard
    z = FACE - 8.0
    back = lambda x, y, d: (x, y, z + 6.0 * smooth(NUT + 16, NUT - 1, y) - d)  # noqa: E731
    o = flowing(HEAD, 6, 30)
    plate('ghead', o, back, 'atlas', 14.5, edge=1.6, step=26, turns=2, paint=maple)
    M = mark(18.5, 23.5, 918)
    for name, piece in M.items():
        c, s = math.cos(math.radians(74)), math.sin(math.radians(74))
        turned = [((a - 23.5) * c - (b - 918) * s + 20.5, (a - 23.5) * s + (b - 918) * c + 893) for a, b in piece]
        decal('gmark', turned, lambda u, v: (u, v, z + 0.15), 'ginkred' if name == 'cursor' else 'gink')
    for i, (x, y) in enumerate(POSTS):
        with at((x, y, z), (math.pi / 2, 0, 0)):
            lathe('gpost', [(5.4, 0), (5.4, 1.4), (3.3, 2.2), (3.1, 12.5), (2.4, 13.2), (0, 13.2)], 'gchrome', seg=12, sharp=50)
        edge = x - 18.5
        cyl('gshaft', 2.0, 26, 'gchrome', (edge - 4, y, z - 10.5), (0, 0, math.pi / 2), seg=8, bevel=0)
        soft('gbutton', (15, 11.5, 6.0), 'gchrome', (edge - 17, y, z - 10.5), power=2.6, cuts=2)
    # strings: bridge, nut, post
    gauge = (0.72, 0.62, 0.52, 0.44, 0.40, 0.36)
    for i, (x, (px, py)) in enumerate(zip(STRINGS, POSTS)):
        nx = (i - 2.5) * 6.9
        run = [(x, BRIDGE - 1, 10.9), (x + (nx - x) * 0.5, (BRIDGE + NUT) / 2, 11.6), (nx, NUT + 1.6, FACE + 1.9), (px + 3.4 * (1 if i > 2 else 0.4), py - 1, z + 6)]
        tube('gstring', run, gauge[i], 'gstring', seg=4, smooth=False, caps=False)


def hanger():
    """Steel plate on the wall and a padded fork under the headstock."""
    cyl('ghook', 27, 7, 'blacksteel', (0, 6, -66), (math.pi / 2, 0, 0), seg=28, bevel=1.5)
    tube('ghookarm', [(0, 6, -64), (0, 4, -44), (0, 0, -33)], 5.0, 'blacksteel', seg=10, n=4)
    tube('gfork', [(-33, 5, 12), (-33.5, 2, -4), (-31, 0, -20), (-18, -1, -32), (0, -1, -34), (18, -1, -32), (31, 0, -20), (33.5, 2, -4), (33, 5, 12)], 5.2, 'gpad', seg=8, n=3)


def build():
    with at(PLACE, scale=0.001):
        hanger()
    with part('guitar', PLACE, (math.radians(2.1), 0, 0)):
        with at((0, 0, 0), scale=0.001):
            with at((0, -NUT - 10, 8)):
                body()
                neck()
