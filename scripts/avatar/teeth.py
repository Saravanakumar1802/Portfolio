"""A neat set of teeth with gums. The base head only has a painted relief there,
too coarse for a close look and hidden behind the lip.

The rows follow the arch of that relief, in the sizes of real teeth. The upper
row stays with the skull; the lower one follows the jaw in every face shape.
"""
import numpy as np

from meshes import Mesh, join, smoothstep, unit

# Where the base head's texture shows the two reliefs and the tongue (u0, v0, u1, v1).
LOWER, UPPER = (0.006, 0.739, 0.0575, 0.881), (0.0876, 0.739, 0.139, 0.881)
TONGUE = (0.0697, 0.8117, 0.032, 0.046)  # middle and radii
# Unused corner of the head's texture, painted by textures.py: enamel from the
# gum (top) to the edge and from the front teeth (left) into the dark of the
# cheeks, and gum.
ENAMEL, GUM = (0.330, 0.342), (0.348, 0.357)
ROWS = (0.885, 0.990)

MIDDLE = 0.00075
# Outer line of the biting edges, one side: distance from the middle, depth.
ARCH = dict(
    upper=[(0, 122.2), (4, 122.0), (7.5, 121.1), (12, 119.0), (15.4, 115.6), (18.4, 110.8), (20.6, 106.2), (22.9, 99.0), (24.8, 90.0), (26.6, 80.0)],
    lower=[(0, 119.3), (4, 119.1), (7.5, 118.0), (11.7, 115.6), (14.7, 112.2), (17.0, 108.4), (18.8, 104.2), (21.0, 99.0), (23.0, 92.0), (25.2, 83.0)],
)
# Width, height, depth at the neck and at the edge, height of the edge (mm).
TEETH = dict(
    upper=[(8.5, 10.4, 6.6, 1.5, 1567.5), (6.6, 9.2, 6.0, 1.4, 1568.1), (7.5, 10.3, 7.4, 2.2, 1567.5), (7.0, 8.4, 8.6, 5.6, 1568.9), (6.8, 7.7, 8.8, 6.0, 1569.3), (9.8, 7.1, 10.4, 8.0, 1569.5)],
    lower=[(5.3, 8.8, 5.8, 1.4, 1569.3), (5.9, 8.9, 6.0, 1.4, 1569.2), (6.8, 10.0, 7.2, 2.0, 1569.5), (7.0, 8.4, 7.6, 5.0, 1568.6), (7.2, 8.0, 8.2, 5.8, 1568.2), (10.6, 7.2, 10.0, 7.8, 1567.8)],
)
RINGS = np.array([0, 0.16, 0.36, 0.56, 0.75, 0.90, 0.965, 1.0])
WIDE = np.array([0.76, 0.84, 0.92, 0.975, 1.0, 0.985, 0.94, 0.84])
SEGMENTS = 14


class Arch:
    """The arch by length from the middle; the left side counts positive."""

    def __init__(self, points):
        p = np.array(points) / 1000
        p = np.concatenate([p[:0:-1] * (-1, 1), p])
        k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        fine = np.linspace(0, k[-1], 400)
        p = np.stack([np.interp(fine, k, p[:, i]) for i in (0, 1)], 1)
        for _ in range(60):  # rounds the corners of the outline
            p[1:-1] = p[1:-1] / 2 + (p[:-2] + p[2:]) / 4
        self.p, k = p, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        self.s = k - k[-1] / 2
        self.t = unit(np.gradient(p, axis=0))

    def at(self, s):
        """Point, direction along the arch and direction outwards (x, z)."""
        look = lambda a: np.stack([np.interp(s, self.s, a[:, i]) for i in (0, 1)], -1)  # noqa: E731
        t = unit(look(self.t))
        return look(self.p) + (MIDDLE, 0), t, np.stack([-t[..., 1], t[..., 0]], -1)


def tooth(arch, s, up, kind, size, rng):
    width, height, neck, edge, y = np.array(size) / 1000
    turn, tip = rng.normal(0, 0.018), rng.normal(0, 0.00012)
    a = np.arange(SEGMENTS) / SEGMENTS * 2 * np.pi
    # rounded box: flat enough in front, round towards the neighbours
    side = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.72
    deep = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.62
    c, t, o = arch.at(s)
    P, V = [], []
    for k, (r, w) in enumerate(zip(RINGS, WIDE)):
        x = side * width * w * 0.492
        thick = neck + (edge - neck) * smoothstep(0.1, 1.0, r)
        # the face of a tooth bulges a little and rolls in at the edge
        front = -0.0011 * (1 - r) ** 1.5 - (0.0002 if kind < 3 else 0.0011) * smoothstep(0.7, 1.0, r)
        z = front - thick / 2 + deep * thick / 2
        z = z - 0.0005 * (x / width * 2) ** 2
        reach = r * height
        if kind == 2:  # the canine comes to a soft point
            reach = reach - 0.0016 * r**4 * np.abs(x / width * 2) ** 1.4
        elif kind > 2:  # cusps
            reach = reach + 0.0004 * r**6 * np.cos(x / width * 4 * np.pi) * (1 if kind == 5 else -1) - 0.0008 * r**4 * np.abs(deep) ** 3
        else:
            reach = reach - 0.0009 * r**6 * np.abs(x / width * 2) ** 3
        q = c + x[:, None] * t + (z[:, None] + (x * turn)[:, None]) * o
        h = y + tip + up * (height - reach)
        P.append(np.stack([q[:, 0], np.broadcast_to(h, len(x)), q[:, 1]], 1))
        V.append(np.full(len(x), r))
    P.append(P[-1].mean(0, keepdims=True) - (0, up * 0.00015, 0))
    V.append(np.ones(1))
    n = SEGMENTS
    tri = []
    for k in range(len(RINGS) - 1):
        for i in range(n):
            j = (i + 1) % n
            tri += [(k * n + i, k * n + j, k * n + n + j), (k * n + i, k * n + n + j, k * n + n + i)]
    last = (len(RINGS) - 1) * n
    tri += [(last + i, last + (i + 1) % n, last + n) for i in range(n)]
    P, V = np.concatenate(P), np.concatenate(V)
    tri = np.array(tri)
    if up < 0:
        tri = tri[:, ::-1]
    tone = np.clip(smoothstep(0.010, 0.030, np.hypot(P[:, 0] - MIDDLE, 0.4 * (0.1222 - P[:, 2]))) + rng.uniform(0, 0.09), 0, 1)
    uv = np.stack([ENAMEL[0] + tone * (ENAMEL[1] - ENAMEL[0]), ROWS[0] + V * (ROWS[1] - ROWS[0])], 1)
    return Mesh(tri, P=P, uv=uv, V=V, S=np.full(len(V), abs(s)))


def gum(arch, spans, up):
    """A band that swells round every neck and dips into the gaps."""
    s = np.concatenate([np.linspace(a, b, 7)[:-1] for a, b, *_ in spans] + [[spans[-1][1]]])
    neck = []
    for v in s:
        a, b, y, h = next(q for q in spans if q[0] - 1e-9 <= v <= q[1] + 1e-9)
        x = abs((v - (a + b) / 2) / (b - a) * 2)
        neck.append(y + up * (h * 0.93 - 0.0021 * x**2.4))
    neck = np.array(neck)
    c, t, o = arch.at(s)
    rows = [(0.0006, -0.0050), (0.0, -0.0013), (0.0002, -0.0006), (0.0010, -0.0002), (0.0032, -0.0001), (0.0062, -0.0012), (0.0090, -0.0040)]
    P = np.concatenate([np.stack([(c + d * o)[:, 0], neck + up * h, (c + d * o)[:, 1]], 1) for h, d in rows])
    n = len(s)
    tri = np.array([q for r in range(len(rows) - 1) for i in range(n - 1) for q in ((r * n + i, r * n + i + 1, r * n + n + i + 1), (r * n + i, r * n + n + i + 1, r * n + n + i))])
    if up > 0:
        tri = tri[:, ::-1]
    v = np.repeat(np.linspace(0, 1, len(rows)), n)
    uv = np.stack([np.full(len(P), sum(GUM) / 2), ROWS[0] + v * (ROWS[1] - ROWS[0])], 1)
    return Mesh(tri, P=P, uv=uv, V=np.full(len(P), -1.0), S=np.tile(np.abs(s), len(rows)))


def row(name):
    up = 1 if name == 'upper' else -1  # towards the gum
    arch, rng = Arch(ARCH[name]), np.random.default_rng(5 if up > 0 else 8)
    out, spans, at = [], [], 0.0
    for kind, size in enumerate(TEETH[name]):
        w = size[0] / 1000
        for side in (1, -1):
            out.append(tooth(arch, side * (at + w / 2), up, kind, size, rng))
            a, b = sorted((side * at, side * (at + w)))
            spans.append((a, b, size[4] / 1000, size[1] / 1000))
        at += w
    return join(*out, gum(arch, sorted(spans), up))


def within(uv, box):
    return (uv[:, 0] > box[0]) & (uv[:, 0] < box[2]) & (uv[:, 1] > box[1]) & (uv[:, 1] < box[3])


def on_tongue(uv):
    return np.hypot((uv[:, 0] - TONGUE[0]) / TONGUE[2], (uv[:, 1] - TONGUE[1]) / TONGUE[3]) < 1


def rigid(P, D):
    """The turn and shift that move P closest to P + D."""
    a, b = P.mean(0), (P + D).mean(0)
    u, _, v = np.linalg.svd((P - a).T @ (P + D - b))
    R = (u @ np.diag([1, 1, np.sign(np.linalg.det(u @ v))]) @ v).T
    return lambda q: (q - a) @ R.T + b - q


def teeth(head, shapes):
    """Both rows as a mesh, moving like the head's old teeth in `shapes`."""
    old = within(head['uv'], LOWER)
    parts = []
    for name in ('upper', 'lower'):
        m = row(name)
        m.data['N'] = m.smooth_normals()
        for k in shapes:
            move = rigid(head['P'][old], head['shape:' + k][old]) if name == 'lower' else None
            m.data['shape:' + k] = move(m['P']) if move else np.zeros_like(m['P'])
        # Light reaches the front teeth and hardly the back ones, less near the
        # gum and on the side of the tongue.
        inward = unit(np.c_[MIDDLE - m['P'][:, 0], 0 * m['P'][:, 0], 0.092 - m['P'][:, 2]])
        behind = (m['N'] * inward).sum(1)
        ao = 1.0 - 0.72 * smoothstep(0.009, 0.034, m['S'])
        ao *= 1 - 0.6 * smoothstep(0.0, 0.7, behind)
        ao *= np.where(m['V'] < 0, 0.72, 0.84 + 0.16 * smoothstep(0.0, 0.45, m['V']))
        m.data['ao'] = ao * (1 if name == 'upper' else 0.82)
        parts.append(m)
    m = join(*parts)
    del m.data['V'], m.data['S']
    return m


def make_room(head):
    """Moves the old relief back into the mouth, out of the way."""
    P = head['P']
    for box, up in ((UPPER, 1), (LOWER, -1)):
        m = within(head['uv'], box)
        d = np.c_[MIDDLE - P[m, 0], np.zeros(m.sum()), 0.088 - P[m, 2]]
        # the edge steps back, the far rim of the relief stays where it was
        edge = smoothstep(0.012, 0.004, np.abs(P[m, 1] - 1.5697))
        P[m] += (unit(d) * 0.0055 + (0, up * 0.002, 0)) * edge[:, None]
