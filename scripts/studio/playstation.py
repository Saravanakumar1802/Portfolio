"""PlayStation 5 (the 2023 console with disc drive) on its ring stand, and a
DualSense controller on a small holder. Everything is in millimetres and was
measured from the maker's data sheet and press pictures: 358 x 96 x 216 for the
console, 160 x 106 x 66 for the controller."""
import math

import numpy as np
from desk import FONT, TOP
from kit import at, box, define, lathe, loft, part, prism, raw, rrect, sellipse, soft, text
from mathutils import Vector
from plates import area, bands, decal, fill, foot, inset, inside, plate, rounded, smooth, table
from shapes import flowing

PLACE = dict(console=((0.185, TOP, -1.385), 0.24), pad=((0.2, TOP, -1.03), -0.2))


def materials():
    define('ps5gloss', '#eceef4', 0.13)
    define('ps5matt', '#e6e8ef', 0.46)
    define('ps5black', '#07080b', 0.09)
    define('ps5inner', '#0a0b0f', 0.5)
    define('ps5mark', '#20242d', 0.2)
    define('ps5key', '#cfd3dc', 0.3, 0.6)
    define('ps5chrome', '#d9dde4', 0.1, 1.0)
    # `lit` names the light group that carries the glow it throws on the shells.
    define('ps5light', '#2348ff', 0.4, emit=9.0, glow='console', lit='decor', gain=7.0)
    define('padshell', '#e9ebf1', 0.42)
    define('padback', '#cdd0d9', 0.62)
    define('padcore', '#15171d', 0.46)
    define('padkey', '#f3f4f8', 0.12)
    define('padrim', '#8f95a2', 0.3)
    define('padsign', '#868c99', 0.45)
    define('padstick', '#191b21', 0.72)
    define('padwell', '#050608', 0.4)
    define('padtrig', '#101217', 0.5)
    define('padlight', '#2348ff', 0.4, emit=9.0, glow='console', lit='decor', gain=3.0)
    define('padplayer', '#dfe8ff', 0.4, emit=6.0, glow='console', lit='decor')


# The family mark, one unit high.
MARK = [
    [(-15.8, -43.7), (4.2, -50.0), (4.8, -49.5), (4.8, 28.8), (6.0, 32.7), (6.9, 33.5), (9.2, 33.6), (11.4, 32.3), (12.8, 29.9), (13.3, 26.7), (13.3, -5.0), (13.8, -6.0), (20.5, -8.1), (24.6, -8.1), (28.8, -6.8), (33.0, -3.1), (35.5, 1.8), (36.5, 6.5), (36.8, 12.9), (36.1, 19.9), (33.6, 27.5), (30.4, 32.1), (25.9, 36.0), (15.9, 41.0), (8.1, 43.6), (-4.7, 47.4), (-16.0, 50.0), (-16.3, -43.1)],
    [(9.0, -48.2), (10.7, -48.2), (56.4, -31.6), (61.1, -29.1), (63.5, -27.1), (64.8, -25.0), (64.6, -21.8), (63.4, -20.0), (58.6, -16.9), (50.8, -14.2), (41.3, -12.3), (33.2, -11.8), (25.4, -12.2), (17.3, -13.5), (9.4, -15.8), (8.9, -16.6), (9.2, -28.5), (34.6, -19.8), (40.0, -19.4), (43.5, -19.8), (45.4, -20.6), (46.2, -21.7), (45.1, -23.3), (42.3, -24.7), (9.2, -36.4)],
    [(-20.6, -6.9), (-24.4, -7.8), (-57.4, -19.9), (-63.5, -23.7), (-64.6, -25.4), (-64.9, -27.6), (-64.5, -29.2), (-62.7, -31.6), (-60.9, -32.9), (-56.6, -34.8), (-47.6, -37.3), (-34.4, -38.7), (-27.4, -38.5), (-20.8, -37.4), (-20.4, -36.8), (-20.8, -26.8), (-31.4, -30.5), (-36.5, -31.5), (-43.3, -31.1), (-44.9, -30.4), (-45.6, -29.2), (-45.0, -28.1), (-43.1, -26.9), (-20.8, -18.8)],
]

# ----------------------------------------------------------------- console
H, ZF, ZR = 358.0, 108.0, -108.0
THICK = 3.4
# Half width of the black core, and of the shells at their front and rear edge.
CORE = table([(-6, 9.2), (20, 9.2), (60, 9.7), (116, 11.4), (170, 13.3), (232, 15.9), (290, 18.9), (333, 22.0), (352, 24.8)])
FRONT = table([(0, 13.0), (64, 14.6), (116, 16.6), (151, 18.9), (230, 24.6), (300, 30.4), (330, 34.6), (358, 39.8)])
REAR = table([(0, 39.6), (50, 36.6), (100, 33.6), (150, 31.2), (200, 29.4), (250, 27.8), (300, 26.8), (358, 26.0)])
BULGE = table([(0, 1.0), (80, 2.4), (200, 4.0), (290, 5.0), (358, 3.4)])
seam = lambda s: 233 - 34 * s**2  # height of the gap between upper and lower shells  # noqa: E731
depth = lambda z: (ZF - np.asarray(z, float)) / (ZF - ZR)  # 0 at the front, 1 at the rear  # noqa: E731


def shell_x(y, s):
    s = np.clip(s, 0, 1)
    return FRONT(y) * (1 - s) + REAR(y) * s + BULGE(y) * 4 * s * (1 - s)


def cover(name, upper, mat):
    """One of the smooth covers, seen from the left side of the console."""
    n = 14
    zs = np.linspace(ZF - 6, ZR + 6, n)
    gap = [(z, seam(depth(z)) + (3.4 if upper else -3.4)) for z in zs]
    g0, g1 = seam(0), seam(1)
    if upper:
        # up the rear edge, forward along the top, down the front edge
        o = np.vstack([gap, rounded([(ZR, g1 + 3.4, 2.5), (ZR, H, 5), (ZF, H, 7), (ZF, g0 + 3.4, 2.5)])])
    else:
        o = np.vstack([gap[::-1], rounded([(ZF, g0 - 3.4, 2.5), (ZF, 0, 4), (ZR, 0, 4), (ZR, g1 - 3.4, 2.5)])])

    def lift(z, y, d):
        return (-(shell_x(y, depth(z)) - d), y, z)

    return plate(name, o, lift, mat, THICK, edge=1.3, step=20, back=44, turns=2)


def drive_cover():
    """The lower right cover: flat at the front around the disc slot, swelling
    outwards below a soft shoulder that falls towards the rear."""
    XO, R = 54.2, 9.0
    face = np.linspace(0, 1, 7)[1:]
    turn = np.linspace(0, 1, 7)[1:]
    side = np.linspace(0, 1, 10)[1:]
    rows = [0, 0, 6, 40, 80, 100, 110, 118, 126, 134, 142, 149, 156, 163, 170, 177, 184, 191, 198, 206, 216, 1e3]
    V, cols = [], None
    for k, yy in enumerate(rows):
        row = []

        def add(drive, base_s):
            s = depth(drive[1])
            top = float(seam(np.clip(s, 0, 1))) - 3.4
            y = min(yy, top) if k else 0.0
            y = max(y, 1.2) if k else 0.0
            fall = 163 - 50 * float(np.clip(s, 0, 1)) ** 1.5  # where the shoulder ends
            wide = 50 - 16 * float(np.clip(s, 0, 1))
            w = 1 - float(smooth(fall - 12, fall - 12 + wide, y))
            b = (float(shell_x(y, base_s)), ZF - base_s * (ZF - ZR))
            x, z = b[0] + (drive[0] - b[0]) * w, b[1] + (drive[1] - b[1]) * w
            if not k:  # the lower rim turns in
                x, z = x - 1.0 * (drive[1] < ZF - 1), z - 1.0 * (drive[1] > ZF - 12)
            row.append((x, y, z))

        xi = float(FRONT(min(max(yy, 0), 230))) - THICK
        add((xi, ZF - 1.4), 0.0065)
        add((xi + 0.5, ZF - 0.3), 0.0015)
        for t in face:
            add((xi + 1.6 + (XO - R - xi - 1.6) * t, ZF), 0.0 + 0.05 * t)
        for t in turn:
            a = t * math.pi / 2
            add((XO - R + R * math.sin(a), ZF - R + R * math.cos(a)), 0.05 + 0.05 * t)
        for t in side:
            add((XO + 2.3 * t, ZF - R + (ZR - ZF + R) * t), 0.1 + 0.9 * t)
        cols = len(row)
        V += row
    # rim of the upper edge: over the thickness of the shell, then down inside it
    brim = V[-cols:]
    for down in (0.0, 9.0):
        V += [(x - THICK * (i > 1), y - down * min(1, i / 12), z - THICK * (i <= 1)) for i, (x, y, z) in enumerate(brim)]
    n = len(V) // cols
    F = [(k * cols + i, k * cols + i + 1, (k + 1) * cols + i + 1, (k + 1) * cols + i) for k in range(n - 1) for i in range(cols - 1)]
    raw('ps5drive', V, F, 'ps5matt', [(0, 0)] * len(V), sharp=62)
    prism('ps5slot', rrect(6.8, 134, 1.8, 3), 0.5, 'ps5black', (31.6, 84.2, ZF), bevel=0)
    prism('ps5slotrim', rrect(8.0, 135.4, 2.3, 3), 0.24, 'ps5key', (31.6, 84.2, ZF), bevel=0)
    prism('ps5eject', rrect(5.4, 8.4, 1.2, 3), 1.4, 'ps5key', (31.6, 22.2, ZF), bevel=0.3, seg=1)


def core():
    """Glossy black centre: up the front, over a rounded edge and back along
    the hollow top, with a line of light on either side."""
    zf, top, r = ZF - 4.0, 348.0, 17.0
    path = [(y, zf) for y in (-6, 0, 20, 50, 85, 116, 150, 190, 232, 270, 300, top - r)]
    path += [(top - r + r * math.sin(a), zf - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 7)[1:]]
    path += [(top - 1.5, zf - 60), (top - 6, ZR + 14)]
    n = 8
    V, F = [], []
    for y, z in path:
        w = float(CORE(y))
        hollow = 4.2 * float(smooth(top - r * 1.2, top, y))
        V += [(w * u, y - hollow * (1 - u * u), z) for u in np.linspace(-1, 1, n + 1)]
    q = n + 1
    F += [(j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i) for j in range(len(path) - 1) for i in range(n)]
    raw('ps5core', V, F, 'ps5black', [(0, 0)] * len(V), sharp=60, weighted=False)
    m = len(path) - 2
    for s in (-1, 1):
        V = [(s * float(CORE(y)), y, z + dz) for y, z in path[:m] for dz in (0, -(z - ZR - 30))]
        F = [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1)[:: -s] for j in range(m - 1)]
        raw('ps5side', V, F, 'ps5black', [(0, 0)] * len(V), weighted=False)
        # the light runs just inside the edge and thins out at both ends
        V, line = [], [(y, z) for y, z in path if y > 5][:-3]
        for i, (y, z) in enumerate(line):
            ny, nz = ((y - (top - r)) / r, (z - zf + r) / r) if y > top - r else (0, 1)
            w = float(CORE(y))
            V += [(s * (w - a), y + ny * 0.16, z + nz * 0.16) for a in (0.35, 1.5)]
        F = [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1)[:: -s] for j in range(len(line) - 1)]
        raw('ps5line', V, F, 'ps5light', [(0, 0)] * len(V), weighted=False)
        for y in (336.0, 312.0, 285.0, 254.0):  # clips that hold the covers
            a, b = float(CORE(y)), float(FRONT(y)) - THICK
            box('ps5clip', (b - a + 1, 7.5, 9), 'ps5inner', (s * (a + b) / 2, y, ZF - 15), bevel=0.8, seg=1)
    # sockets and the power key
    z = zf + 0.05
    for y in (113.5, 93.6):
        prism('ps5usb', rrect(4.6, 10.6, 2.3, 4), 0.3, 'ps5key', (0, y, z), bevel=0)
        prism('ps5usbi', rrect(3.5, 9.5, 1.7, 4), 0.5, 'padwell', (0, y, z), bevel=0)
    prism('ps5power', rrect(1.3, 13.5, 0.6, 2), 0.4, 'ps5mark', (0, 43.4, z), bevel=0)
    # dark body behind the covers, seen through the gaps
    rings = []
    for y in (-3, 60, 120, 180, 215, 240, 280, 320, 336):
        ss = np.linspace(0.075 if y > 230 else 0.03, 0.97, 9)
        x = shell_x(y, ss) - THICK - 2.2
        x = np.maximum(x, float(CORE(y)) - 1)
        zz = ZF - ss * (ZF - ZR)
        rings.append([(-a, y, b) for a, b in zip(x, zz)] + [(a, y, b) for a, b in zip(x[::-1], zz[::-1])])
    loft('ps5body', rings, 'ps5inner', sharp=40)


def console():
    loc, yaw = PLACE['console']
    with at(loc, (0, yaw, 0), 0.001):
        lathe('ps5ring', [(71.5, 0.6), (80.0, 0.6), (80.6, 1.6), (79.4, 5.6), (77.6, 6.8), (73.4, 6.8), (71.5, 5.0), (71.5, 0.6)], 'ps5chrome', seg=60, sharp=25)
        with at((0, 5.2, 0)):
            prism('ps5foot', rounded([(-20, -76, 9), (20, -76, 9), (21, 40, 6), (17, 76, 9), (-17, 76, 9), (-21, 40, 6)], 3), 7.4, 'ps5inner', rot=(-math.pi / 2, 0, 0), bevel=0.8, seg=1)
        with at((0, 9.0, 0)):
            cover('ps5coverA', True, 'ps5gloss')
            cover('ps5coverB', False, 'ps5matt')
            with at(scale=(-1, 1, 1)):
                cover('ps5coverC', True, 'ps5gloss')
            drive_cover()
            core()
            for piece in MARK:
                decal('ps5sign', piece, lambda u, v: (-float(shell_x(335 + v * 0.15, float(depth(-91 + u * 0.15)))) - 0.2, 335 + v * 0.15, -91 + u * 0.15), 'ps5mark')
            text('ps5name', 'SONY', 6.4, 'padsign', font=FONT[0], depth=0, res=1, bend=lambda x, y: (float(shell_x(322 + x, 0.075 - y / 216)) - THICK - 0.25, 322 + x, ZF - 16.2 + y))


# -------------------------------------------------------------- controller
# Left half of each part, traced from the straight front view; x = 0 is the
# middle and y = 0 the height of the sticks.
OUTLINE = [(0.0, 51.2), (-12.4, 50.9), (-23.4, 50.3), (-27.9, 49.8), (-37.0, 48.4), (-43.5, 48.0), (-50.2, 46.9), (-60.5, 44.8), (-62.9, 44.1), (-63.9, 42.6), (-66.6, 36.8), (-70.8, 26.6), (-73.5, 18.3), (-76.2, 7.9), (-78.1, -1.4), (-79.2, -8.3), (-79.8, -14.6), (-80.0, -20.8), (-79.9, -27.8), (-79.0, -36.2), (-78.1, -40.6), (-76.8, -44.2), (-75.3, -46.9), (-72.8, -49.8), (-70.6, -51.4), (-68.6, -52.3), (-66.3, -52.6), (-62.6, -53.2), (-60.2, -53.6), (-58.6, -53.5), (-57.2, -52.8), (-55.8, -51.0), (-53.6, -46.7), (-49.0, -35.3), (-44.7, -24.6), (-43.0, -21.7), (-41.4, -19.8), (-39.2, -18.1), (-36.4, -16.9), (-33.0, -16.5), (-25.3, -17.1), (-19.8, -17.0), (0.0, -17.0)]
SHELL = [(-68.8, -52.2), (-67.6, -52.2), (-66.4, -51.7), (-65.5, -50.9), (-64.6, -49.4), (-63.1, -45.7), (-58.8, -32.9), (-56.0, -25.4), (-51.1, -14.5), (-46.5, -5.3), (-41.1, 3.7), (-38.5, 7.3), (-32.2, 14.8), (-30.6, 17.3), (-29.9, 19.2), (-29.5, 21.6), (-29.6, 25.4), (-33.5, 44.0), (-34.1, 45.6), (-35.0, 46.8), (-36.0, 47.5), (-38.1, 48.3), (-40.8, 48.2), (-50.2, 46.9), (-60.5, 44.8), (-62.6, 44.1), (-63.9, 42.5), (-66.4, 37.2), (-68.1, 33.4), (-70.8, 26.6), (-73.3, 18.8), (-76.2, 7.7), (-78.2, -2.0), (-79.5, -11.8), (-79.9, -16.8), (-80.0, -21.0), (-79.9, -27.7), (-78.9, -36.8), (-78.1, -40.6), (-76.9, -44.1), (-75.5, -46.8), (-72.6, -49.9), (-70.7, -51.4)]
TOUCH = [(0.0, 51.1), (-15.2, 50.7), (-23.2, 50.2), (-27.7, 49.7), (-29.1, 49.2), (-30.1, 48.6), (-31.0, 47.7), (-31.6, 46.0), (-31.7, 44.8), (-31.4, 42.3), (-27.2, 22.7), (-26.7, 21.3), (-25.7, 19.6), (-24.2, 18.3), (-22.3, 17.2), (-20.1, 16.7), (-17.6, 16.6), (0.0, 16.6)]
# The dark centre runs on beneath the touch pad.
MIDDLE = [(0.0, 44.0), (-31.0, 44.0), (-32.6, 44.6), (-33.2, 43.2), (-29.8, 26.4), (-29.6, 23.9), (-29.6, 20.9), (-30.3, 18.0), (-31.4, 16.0), (-32.6, 14.2), (-38.6, 7.1), (-41.4, 3.3), (-44.5, -1.8), (-48.7, -9.5), (-52.9, -18.3), (-56.7, -27.1), (-59.9, -35.7), (-64.3, -48.7), (-65.3, -50.6), (-66.4, -51.9), (-66.0, -52.4), (-62.6, -53.1), (-60.4, -53.5), (-59.0, -53.3), (-57.8, -52.4), (-56.9, -51.0), (-54.7, -45.3), (-50.7, -35.3), (-48.2, -29.9), (-45.7, -25.0), (-43.8, -22.0), (-41.7, -19.6), (-39.5, -17.9), (-37.3, -16.8), (-35.1, -16.2), (-32.8, -16.0), (-25.7, -16.9), (-19.2, -16.8), (0.0, -16.8)]
STICK = 25.6


def whole(half):
    h = np.array(half)
    return np.vstack([h, (h * (-1, 1))[::-1][1:-1]])


class Hull:
    """The controller's thickness: a soft swelling of its outline, solved once
    on a half-millimetre grid (a taut membrane over the outline)."""

    def __init__(self, outline, reach=12.0, cell=0.5):
        self.outline = outline if area(outline) > 0 else outline[::-1]
        lo, hi = outline.min(0) - 3, outline.max(0) + 3
        nx, ny = (np.ceil((hi - lo) / cell)).astype(int) + 1
        xs, ys = lo[0] + np.arange(nx) * cell, lo[1] + np.arange(ny) * cell
        q = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
        inn = np.concatenate([inside(outline, c)[0] for c in np.array_split(q, 60)]).reshape(ny, nx)
        k = (cell / reach) ** 2
        h = np.zeros((ny, nx))
        odd = np.add.outer(np.arange(ny), np.arange(nx)) % 2 == 1
        for _ in range(420):  # red-black relaxation
            for m in (inn & odd, inn & ~odd):
                s = np.zeros_like(h)
                s[1:-1, 1:-1] = h[:-2, 1:-1] + h[2:, 1:-1] + h[1:-1, :-2] + h[1:-1, 2:]
                h[m] += 1.7 * ((s[m] + k) / (4 + k) - h[m])
        self.h, self.lo, self.cell = np.clip(h, 0, 1), lo, cell

    def look(self, x, y):
        fx, fy = (np.asarray(x) - self.lo[0]) / self.cell, (np.asarray(y) - self.lo[1]) / self.cell
        ny, nx = self.h.shape
        i, j = np.clip(fx.astype(int), 0, nx - 2), np.clip(fy.astype(int), 0, ny - 2)
        a, b = np.clip(fx - i, 0, 1), np.clip(fy - j, 0, 1)
        h = self.h
        return (h[j, i] * (1 - a) + h[j, i + 1] * a) * (1 - b) + (h[j + 1, i] * (1 - a) + h[j + 1, i + 1] * a) * b

    def __call__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        v = self.look(x, y)
        # The grid is too coarse for the last millimetres, where the swelling
        # falls to nothing in proportion to the distance from the edge.
        d, at_, inw = foot(self.outline, np.stack([x.ravel(), y.ravel()], 1))
        q = at_ + inw * 3.0
        d = d.reshape(x.shape)
        rim = self.look(q[:, 0], q[:, 1]).reshape(x.shape) * np.clip(d - 0.35, 0, None) / 2.65
        w = smooth(2.0, 4.0, d)
        v = rim * (1 - w) + v * w
        return 1 - (1 - np.sqrt(np.clip(v, 0, 1)) * 1.04).clip(0, 1) ** 1.9


def controller():
    out = flowing(whole(OUTLINE), 3.0)
    hull = Hull(out)
    mid, pad = flowing(whole(MIDDLE), 3.0), flowing(whole(TOUCH), 3.0)

    def crown(y):  # the grips drop away from the face
        return -23.0 * np.clip((6 - y) / 59, 0, None) ** 2.0 - 2.0 * np.clip((y - 28) / 23, 0, None) ** 2

    def side(x, y):  # how far the face stands over the seam between the shells
        return 17.0 - 6.5 * smooth(40, 20, np.abs(x)) * smooth(20, 40, y)

    def face(x, y, d=0.0):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return (x, y, crown(y) - side(x, y) * (1 - hull(x, y)) - d)

    def middle(x, y, d=0.0):
        x, y = np.asarray(x, float), np.asarray(y, float)
        z = face(x, y)[2] - 0.7 - 1.4 * smooth(30, 10, np.abs(x)) * smooth(20, 8, y) * smooth(-17, -6, y)
        r = np.hypot(np.abs(x) - STICK, y)
        q = np.stack([x.ravel(), y.ravel()], 1)
        edge = inside(mid, q)[1].reshape(x.shape)
        over, near = (a.reshape(x.shape) for a in inside(pad, q))
        z = z + 7.2 * smooth(23, 13.6, r) * smooth(0, 1.1, edge) * smooth(0.8, 4.2, np.where(over, 0, near))
        z = np.where(r < 12.0, z - 5.0, z)
        return (x, y, z - d)

    def rear(x, y, d=0.0):
        x, y = np.asarray(x, float), np.asarray(y, float)
        q = hull(x, y)
        low = crown(y) - side(x, y)
        deep = 15.0 + 9.0 * smooth(34, 56, np.abs(x)) - 5.0 * smooth(-30, -52, y)
        return (x, y, low - deep * q - d)

    circle = lambda cx, cy, r, n: np.array([(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.arange(n) / n * math.tau])  # noqa: E731
    wells = [circle(s * STICK, 0, r, n) for s in (-1, 1) for r, n in ((19.4, 26), (16.2, 30), (13.5, 32), (12.15, 32), (11.85, 32))]
    room = inside(mid, np.vstack(wells))
    keep = np.split(room[0] & (room[1] > 0.95), np.cumsum([len(w) for w in wells])[:-1])
    plate('padmiddle', mid, middle, 'padcore', 6, edge=0.5, step=4.0, extra=[w[k] for w, k in zip(wells, keep)], rows=(1.2,), turns=2)
    for s in (1, -1):
        with at(scale=(s, 1, 1)):
            plate('padshell', flowing(SHELL), face, 'padshell', 3.0, edge=0.55, step=8.0, rows=(1.6, 3.4, 6.2))
    plate('padtouch', pad, lambda x, y, d: face(x, y, d - 0.25), 'padshell', 3.0, edge=0.7, step=8.5)
    # rear half: the same outline, bulging away from the viewer
    ccw = out if area(out) > 0 else out[::-1]
    p, tris = fill(ccw, 10.0, bands(ccw, (1.4, 4.5)))
    P = np.array(rear(p[:, 0], p[:, 1])).T
    raw('padback', P.tolist(), [t[::-1] if area(p[list(t)]) > 0 else t for t in tris], 'padback', [(0, 0)] * len(P), sharp=180, weighted=False)

    def on(x, y, up=0.0, fn=face):
        """Point on the face and the rotation that stands a part on it."""
        e = 0.6
        z = lambda a, b: float(fn(np.array([a]), np.array([b]))[2][0])  # noqa: E731
        dx, dy = (z(x + e, y) - z(x - e, y)) / (2 * e), (z(x, y + e) - z(x, y - e)) / (2 * e)
        n = Vector((-dx, -dy, 1)).normalized()
        return (x + n.x * up, y + n.y * up, z(x, y) + n.z * up), (-math.asin(n.y), math.atan2(n.x, n.z), 0)

    # light bar between touch pad and shells, wider towards the top
    for s in (-1, 1):
        a = [(-33.4, 45.2), (-32.0, 37.5), (-30.7, 31.0), (-29.7, 25.6), (-29.4, 21.5), (-28.4, 19.2), (-26.0, 17.2)]
        b = [(-31.9, 45.6), (-30.3, 37.0), (-29.0, 31.0), (-27.8, 25.6), (-26.8, 21.6), (-25.7, 19.7), (-24.2, 18.2)]
        V = [face(s * x, y, 0.35) for p, q in zip(a, b) for x, y in (p, q)]
        F = [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1)[:: -s] for j in range(len(a) - 1)]
        raw('padlight', [tuple(float(c) for c in v) for v in V], F, 'padlight', [(0, 0)] * len(V), weighted=False)
    prism('padplayer', rrect(10.5, 0.8, 0.35, 2), 0.3, 'padplayer', on(0, 15.6, 0.5, middle)[0], bevel=0)

    # sticks: rubber cap with a raised rim on a polished stem
    for s in (-1, 1):
        base = float(middle(np.array([s * STICK]), np.array([0.0]))[2][0])
        with at((s * STICK, 0, base), (math.pi / 2, 0, 0)):
            lathe('padball', [(11.6, 0.0), (10.6, 2.6), (8.6, 4.8), (6.2, 6.2), (5.7, 7.0), (5.6, 11.6)], 'padwell', seg=26, sharp=70)
            lathe('padcap', [(5.4, 11.2), (8.3, 12.2), (9.3, 13.4), (9.35, 14.6), (8.7, 15.7), (7.4, 16.1), (6.2, 15.5), (3.4, 14.9), (0, 14.8)], 'padstick', seg=30, sharp=80)

    # d-pad: four clear keys, each with its arrow
    key = [(-4.4, 12.9), (-3.1, 13.9), (3.1, 13.9), (4.4, 12.9), (4.75, 11.4), (4.6, 7.4), (4.1, 6.2), (0.9, 2.5), (0, 2.2), (-0.9, 2.5), (-4.1, 6.2), (-4.6, 7.4), (-4.75, 11.4)]
    for i in range(4):
        c, sn = [(1, 0), (0, 1), (-1, 0), (0, -1)][i]
        turn = [(x * c - y * sn - 49.9, x * sn + y * c + 21.8) for x, y in key]
        plate('padkeyrim', inset(np.array(turn[::-1]) if area(np.array(turn)) < 0 else np.array(turn), -0.45), lambda x, y, d: face(x, y, d - 0.12), 'padrim', 0.4, edge=0.12, step=30, turns=1)
        plate('padkey', turn, lambda x, y, d: face(x, y, d - 1.5), 'padkey', 1.6, edge=0.8, step=30, turns=2)
        arrow = [(x * c - y * sn - 49.9, x * sn + y * c + 21.8) for x, y in ((-1.3, 9.2), (1.3, 9.2), (0, 10.9))]
        decal('padarrow', arrow, lambda u, v: tuple(float(k) for k in face(u, v, -1.56)), 'padsign')
    # the four action keys: triangle, circle, cross, square
    ring = lambda pts, w: (np.array(pts), inset(np.array(pts), w))  # noqa: E731
    signs = {
        (0, 11.7): [ring([(-3.0, -1.9), (3.0, -1.9), (0, 3.1)], 0.5)],
        (11.7, 0): [ring([(3.1 * math.cos(a), 3.1 * math.sin(a)) for a in np.arange(18) / 18 * math.tau], 0.5)],
        (-11.7, 0): [ring([(-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6)], 0.5)],
        (0, -11.7): [None],
    }
    for (dx, dy), shapes in signs.items():
        x, y = 49.7 + dx, 21.8 + dy
        loc, rot = on(x, y)
        with at(loc, rot):
            with at(rot=(math.pi / 2, 0, 0)):
                lathe('padbuttonrim', [(5.7, 0.14), (5.1, 0.14)], 'padrim', seg=24)
                lathe('padbutton', [(5.15, 0), (5.1, 1.3), (4.6, 1.85), (3.2, 2.1), (0, 2.2)], 'padkey', seg=24, sharp=70)
            for shape in shapes:
                if shape is None:
                    for a in (math.pi / 4, -math.pi / 4):
                        prism('padsign', [(-3.5, -0.27), (3.5, -0.27), (3.5, 0.27), (-3.5, 0.27)], 0.06, 'padsign', (0, 0, 2.24), (0, 0, a), bevel=0)
                    continue
                o, i = shape
                n = len(o)
                V = [(*p, 2.26) for p in np.vstack([o, i])]
                raw('padsign', V, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], 'padsign', [(0, 0)] * len(V), weighted=False)
    # create and options keys
    for s in (-1, 1):
        loc, rot = on(s * 37.5, 39.2, 0.3)
        with at(loc, (rot[0], rot[1], s * -0.14)):
            prism('padpillrim', rrect(4.2, 8.0, 2.05, 4), 0.2, 'padwell', bevel=0)
            prism('padpill', rrect(3.6, 7.4, 1.75, 4), 1.3, 'padshell', bevel=0.35, seg=1)
        for k in (-1, 0, 1):
            loc, rot = on(s * 37.9 + (k * 1.5 if s < 0 else 0), 45.0 + (0 if s < 0 else k * 1.05), 0.06)
            with at(loc, (rot[0], rot[1], k * -0.45 if s < 0 else math.pi / 2)):
                prism('padicon', [(-0.16, -0.75), (0.16, -0.75), (0.16, 0.75), (-0.16, 0.75)], 0.05, 'padsign', bevel=0)
    # speaker, family mark, mute key, microphone
    for row, n in ((11.6, 5), (9.0, 4)):
        for i in range(n):
            loc, rot = on((i - (n - 1) / 2) * 2.93, row, 0.2, middle)
            with at(loc, rot):
                raw('padhole', [(0.78 * math.cos(a), 0.78 * math.sin(a), 0) for a in np.arange(9) / 9 * math.tau], [tuple(range(9))], 'padwell', [(0, 0)] * 9, weighted=False)
    loc, rot = on(0, 1.0, 0.2, middle)
    with at(loc, rot):
        for piece in MARK:
            o = np.array(piece) * 0.086
            prism('padmark', o[::-1] if area(o) < 0 else o, 1.3, 'ps5black', bevel=0)
    loc, rot = on(0, -8.6, 0.1, middle)
    with at(loc, rot):
        prism('padmute', rrect(8.2, 2.2, 1.0, 4), 0.9, 'padwell', bevel=0.25, seg=1)

    # shoulder keys and triggers
    for s in (-1, 1):
        with at(scale=(s, 1, 1)):
            with at((-49.6, 46.6, -9.6), (0.12, 0, 0.17)):
                soft('padL1', (22.5, 11.5, 14.5), 'padtrig', power=5, cuts=3)
            rings = []
            for y, z, w, h in ((40.0, -17.0, 21.5, 14.0), (43.0, -19.5, 22.0, 15.0), (45.0, -26.0, 21.0, 12.5), (47.6, -33.0, 18.5, 9.5), (50.8, -39.5, 15.0, 7.2), (53.0, -43.4, 11.0, 5.0), (53.6, -45.2, 6.0, 2.6)):
                rings.append([(-48.6 + x, y - 4 + b * 0.8, z + b * 0.35) for x, b in sellipse(w / 2, h / 2, 3.2, 18)])
            loft('padL2', rings, 'padtrig', sharp=60)
    # usb socket on the front edge
    box('padusb', (9.6, 1.2, 3.6), 'padwell', (0, 50.3, -13.5), bevel=0.5, seg=1)


def build():
    console()
    loc, yaw = PLACE['pad']
    lean = math.radians(50)
    with at(loc, (0, yaw, 0), 0.001):
        with part('pad', (0, 61.5, 0), (-lean, 0, 0)):
            controller()
        # holder: one bent strip of dark steel, a lip in front of the body
        strip = [(1.6, 10.0), (1.6, -34.0), (4.0, -39.0), (9.0, -40.0), (26.0, -31.0), (36.0, -26.0)]
        for x0, x1 in ((-19, 19),):
            rings = [[(x0, y + a * ny, z + a * nz) for a in (0.8, -0.8)] + [(x1, y + a * ny, z + a * nz) for a in (-0.8, 0.8)] for (y, z), (ny, nz) in zip(strip, ((1, 0), (0.95, 0.3), (0.5, 0.86), (0.3, 0.95), (-0.4, 0.92), (-0.4, 0.92)))]
            loft('padholder', rings, 'blacksteel', sharp=30)
