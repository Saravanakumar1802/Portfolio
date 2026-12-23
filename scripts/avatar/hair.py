"""Hair and beard of the portrait, light enough for the web.

The portrait has 43,000 single strands and 9,000 bristles. From these come the
outline of the hair, the way it is combed and its shades. It is then built up
again from a dark core, layered locks that carry a strand texture, and some of
the original strands along the hairline and the outline.
"""
import numpy as np
from mathutils import Vector
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from likeness import tree_of
from meshes import Mesh, smoothstep, unit

LUMA = np.array([0.2126, 0.7152, 0.0722])
LENGTHS = 2.5
RINGS, STEPS = 64, 128  # of the outline, by direction from the middle of the head


def ribbons(part, rows, place):
    """Centre lines (n, rows, 3), widths and brightness of thin strips."""
    P = place(part['P']).reshape(-1, rows, 2, 3)
    return P.mean(2), np.linalg.norm(P[:, :, 0] - P[:, :, 1], axis=2), (part['colour'] @ LUMA).reshape(len(P), -1).mean(1)


class Outline:
    """The hair's surface as a distance from the middle of the head."""

    def __init__(self, points, middle, head):
        self.middle = middle
        a, b = np.meshgrid((np.arange(RINGS) + 0.5) / RINGS * np.pi, np.arange(STEPS) / STEPS * 2 * np.pi, indexing='ij')
        self.dirs = np.stack([np.sin(a) * np.sin(b), np.cos(a), np.sin(a) * np.cos(b)], -1)
        d = points - middle
        r = np.linalg.norm(d, axis=1)
        tree = cKDTree(d / r[:, None])
        near = tree.query_ball_point(self.dirs.reshape(-1, 3), 0.075)
        skin = tree_of(head['P'], head.tri)
        self.skin = np.array([self._skin(skin, v) for v in self.dirs.reshape(-1, 3)]).reshape(RINGS, STEPS)
        top = np.array([np.percentile(r[k], 82) if len(k) > 12 else 0 for k in near]).reshape(RINGS, STEPS)
        some = np.array([len(k) for k in near], float).reshape(RINGS, STEPS)
        self.cover = self._soft(smoothstep(12, 60, some * np.sin(a).clip(0.2)), 0.8)
        # Where there is no hair the surface sinks into the head.
        self.top = self._soft(np.where(top > 0, np.maximum(top, self.skin + 0.001), self.skin), 0.7)
        core = np.where(self.cover > 0.55, np.maximum(self.top - 0.0085, self.skin - 0.004), self.skin - 0.004)
        self.core = np.minimum(self._soft(core, 1.0), np.maximum(self.top - 0.006, self.skin - 0.002))
        P = self.dirs * self.top[..., None]
        n = np.cross(np.gradient(P, axis=0), np.roll(P, -1, 1) - np.roll(P, 1, 1))
        n = unit(n * np.sign((n * self.dirs).sum(-1, keepdims=True)))
        self.normal = unit(np.stack([self._soft(n[..., i], 1.0) for i in range(3)], -1) + self.dirs * 0.3)

    def _skin(self, tree, v):
        """The outermost skin in a direction."""
        hit = tree.ray_cast(Vector(self.middle + v * 0.4), Vector(-v), 0.4)[3]
        return 0.4 - hit if hit is not None else 0.05

    @staticmethod
    def _soft(a, s):
        k = 12
        return gaussian_filter(np.concatenate([a[:, -k:], a, a[:, :k]], 1), s, mode='nearest')[:, k:-k]

    def at(self, field, P):
        """Interpolated value of a field in the direction of points."""
        d = unit(P - self.middle)
        y = np.clip(np.arccos(np.clip(d[:, 1], -1, 1)) / np.pi * RINGS - 0.5, 0, RINGS - 1.001)
        x = (np.arctan2(d[:, 0], d[:, 2]) / (2 * np.pi) % 1) * STEPS
        i, j = y.astype(int), x.astype(int) % STEPS
        k, u, v = (j + 1) % STEPS, x - np.floor(x), y - i
        if field.ndim == 3:
            u, v = u[:, None], v[:, None]
        return (field[i, j] * (1 - u) + field[i, k] * u) * (1 - v) + (field[i + 1, j] * (1 - u) + field[i + 1, k] * u) * v

    def lift(self, P, above):
        """Moves points along their direction to a height over the surface."""
        r = np.maximum(self.at(self.top, P) + above, self.at(self.skin, P) + 0.0012)
        return self.middle + unit(P - self.middle) * r[:, None]


def spread(P, order, gap):
    """Picks points at least `gap` (one value each) from one another."""
    tree, free, out = cKDTree(P), np.ones(len(P), bool), []
    for i in order:
        if free[i]:
            out.append(i)
            free[tree.query_ball_point(P[i], gap[i])] = False
    return np.array(out)


def cards(lines, normals, width, cells, bend=0.5, drop=0.12):
    """Strips along lines (n, rows, 3). The normals fan out across a strip, so
    a flat lock is lit like a round one."""
    n, rows = lines.shape[:2]
    T = unit(np.gradient(lines, axis=1))
    N = unit(normals - T * (normals * T).sum(-1, keepdims=True))
    B = np.cross(T, N)
    P = np.stack([lines - B * width[..., None] / 2, lines + B * width[..., None] / 2], 2) - N[:, :, None] * width[..., None, None] * drop
    M = np.stack([unit(N - B * bend), unit(N + B * bend)], 2)
    a = np.arange(n * rows * 2).reshape(n, rows, 2)
    q = np.stack([a[:, :-1, 0], a[:, :-1, 1], a[:, 1:, 1], a[:, 1:, 0]], -1).reshape(-1, 4)
    t = np.broadcast_to(np.linspace(0, 1, rows)[None, :, None], (n, rows, 2))
    span = np.stack([cells[0], cells[1]], -1)[:, None]
    u = np.broadcast_to(span, (n, rows, 2))
    long = np.linalg.norm(np.diff(lines, axis=1), axis=2).sum(1)[:, None, None]
    return dict(
        P=P.reshape(-1, 3),
        N=M.reshape(-1, 3),
        T=np.repeat(T.reshape(-1, 3), 2, 0),
        # along the strands the texture repeats; the site scales v by LENGTHS
        uv=np.stack([u, (t * np.clip(long / 0.06, 0.35, 1.4) + cells[2][:, None, None]) / LENGTHS], -1).reshape(-1, 2),
        t=t.reshape(-1).copy(),
        tri=np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]),
    )


def strands(lines, normals, width, cells):
    """Like cards, but flat and ending in a point: single hairs."""
    c = cards(lines, normals, width, cells, drop=0)
    n, rows = lines.shape[:2]
    keep = np.tile(np.arange(rows * 2) < rows * 2 - 1, n)
    tip = np.arange(n) * rows * 2 + rows * 2 - 2
    c['P'][tip] = (c['P'][tip] + c['P'][tip + 1]) / 2
    number = np.cumsum(keep) - 1
    tri = c['tri'][keep[c['tri']].all(1)]
    return {**{k: v[keep] for k, v in c.items() if k != 'tri'}, 'tri': number[tri]}


def stack(*sets):
    at = np.cumsum([0] + [len(s['P']) for s in sets])
    out = {k: np.concatenate([s[k] for s in sets]) for k in sets[0] if k != 'tri'}
    out['tri'] = np.concatenate([s['tri'] + o for s, o in zip(sets, at)])
    return out


def cell(rng, n, share=1.0):
    """A stretch of the strand texture (four locks side by side) for each card."""
    c, at = rng.integers(0, 4, n), rng.random(n) * (1 - share)
    a, b = (c + 0.02 + at * 0.96) / 4, (c + 0.02 + (at + share) * 0.96) / 4
    flip = rng.random(n) < 0.5
    return np.where(flip, b, a), np.where(flip, a, b), rng.random(n)


def hair(portrait, place, head, log=print):
    rng = np.random.default_rng(11)
    line, width, light = ribbons(portrait['Hair'], 5, place)
    cap = place(portrait['hairbase']['P'])
    middle = cap.mean(0)
    middle[1] = cap[:, 1].min() + 0.045
    # a few scribbles lie on the bare temple: no hair around them
    tree = cKDTree(line[:, 2])
    crowd = np.array([len(k) for k in tree.query_ball_point(line[:, 2], 0.007)])
    ok = crowd > 14
    line, width, light = line[ok], width[ok], light[ok]
    form = Outline(line.reshape(-1, 3), middle, head)

    # how it is combed: the common direction of the strands around a point
    step = np.diff(line, axis=1)
    seg, way = ((line[:, 1:] + line[:, :-1]) / 2).reshape(-1, 3), unit(step.reshape(-1, 3))
    long = np.repeat(np.linalg.norm(step, axis=2).sum(1), 4)
    field = cKDTree(seg)
    crown = middle + (0, 0.12, -0.05)

    def flow(P):
        d, k = field.query(P, 28)
        w = np.exp(-((d / 0.007) ** 2)) * long[k]
        Q = np.einsum('nk,nka,nkb->nab', w, way[k], way[k])
        t = np.linalg.eigh(Q)[1][:, :, 2]
        n = form.at(form.normal, P)
        t = unit(t - n * (t * n).sum(1, keepdims=True))
        away = P - crown
        away -= n * (away * n).sum(1, keepdims=True)
        return t * np.where((t * away).sum(1) < 0, -1, 1)[:, None], d[:, 0]

    size = np.array([long[k].mean() for k in field.query(line[:, 2], 24)[1]])
    shade = np.array([light[k].mean() for k in tree_near(line[:, 2], 9)])
    shade = np.clip(shade / np.median(shade), 0.5, 5.0) ** 0.9
    tones = cKDTree(line[:, 2])

    def lock(start, length, wide, low, high, rows, cells):
        """Locks that follow the comb from `low` to `high` over the surface."""
        n = len(start)
        half = rows // 2
        path = np.zeros((n, rows, 3))
        path[:, half] = form.lift(start, (low + high) / 2)
        for sign, order in ((1, range(half + 1, rows)), (-1, range(half - 1, -1, -1))):
            p, live, last = path[:, half], np.ones(n), None
            for i in order:
                t, gap = flow(p)
                if last is not None:  # no sharp turns from one row to the next
                    t = unit(t * np.sign((t * last).sum(1, keepdims=True)) + last * 0.6)
                live = live * (gap < 0.006) * (form.at(form.cover, p) > 0.4)
                p = p + t * (sign * length / (rows - 1) * np.maximum(live, 0.15))[:, None]
                p = form.lift(p, low + (high - low) * smoothstep(0, 0.55, i / (rows - 1)))
                path[:, i], last = p, t
        profile = np.interp(np.linspace(0, 1, rows), (0, 0.25, 0.65, 1), (0.6, 1, 0.95, 0.45))
        flat = path.reshape(-1, 3)
        N = form.at(form.normal, flat).reshape(n, rows, 3)
        c = cards(path, N, wide[:, None] * profile, cells)
        tone = shade[tones.query(start)[1]] * rng.uniform(0.85, 1.15, n)
        c['tone'] = np.repeat(tone, rows * 2)
        return c

    seeds = line[:, 2]
    full = smoothstep(0.004, 0.014, form.at(form.top, seeds) - form.at(form.skin, seeds))
    sets = []
    for low, high, gap in ((-0.0085, -0.003, 0.0118), (-0.0055, -0.0002, 0.0088)):
        room = gap * (0.7 + 0.3 * full)
        k = spread(seeds, rng.permutation(len(seeds)), room)
        length = np.clip(size[k] * 1.6, 0.013, 0.06) * rng.uniform(0.85, 1.2, len(k))
        wide = (0.0062 + 0.0058 * full[k]) * rng.uniform(0.75, 1.25, len(k))
        near = 0.25 + 0.75 * full[k]  # short hair lies flat on the skin
        for few, rows in ((full[k] > 0.35, 6), (full[k] <= 0.35, 3)):
            j = k[few]
            sets.append(lock(seeds[j], length[few], wide[few], low * near[few], high * near[few], rows, cell(rng, len(j))))
    # on top his own strands, which also make the outline and the hairline
    r = np.linalg.norm(line[:, 2] - middle, axis=1) - form.at(form.top, line[:, 2])
    edge = form.at(form.cover, line[:, 4])
    wild = np.flatnonzero((r > 0.0015) & (r < 0.011) & (size > 0.012))
    brim = np.flatnonzero((edge < 0.8) & (r > -0.004) & (np.linalg.norm(np.diff(line, axis=1), axis=2).sum(1) > 0.008))
    outer = np.flatnonzero((r > -0.0035) & (r < 0.004) & (np.linalg.norm(np.diff(line, axis=1), axis=2).sum(1) > 0.014))
    outer = outer[spread(line[outer, 2], rng.permutation(len(outer)), np.full(len(outer), 0.0027))]
    k = np.unique(np.concatenate([outer, rng.permutation(wild)[:600], rng.permutation(brim)[:700]]))
    own = line[k][:, [0, 1, 3, 4]]
    N = form.at(form.normal, own.reshape(-1, 3)).reshape(own.shape)
    s = strands(own, N, np.clip(width[k][:, [0, 1, 3, 4]] * 1.9, 0.0007, 0.0024), cell(rng, len(k), 0.22))
    s['tone'] = np.repeat(shade[k], 7)
    sets.append(s)
    out = stack(*sets)
    depth = np.linalg.norm(out['P'] - middle, axis=1) - form.at(form.top, out['P'])
    thin = form.at(form.top, out['P']) - form.at(form.skin, out['P']) < 0.006
    under = smoothstep(-0.55, 0.35, out['N'][:, 1])
    out['ao'] = np.where(thin, 0.75, 0.28 + 0.72 * smoothstep(-0.0085, 0.0005, depth)) * (0.55 + 0.45 * under)

    # the core: closes the gaps between the locks, belongs to the head's mesh
    P = middle + form.dirs[::2, ::2] * form.core[::2, ::2, None]
    a, b = P.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    q = np.stack([i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]], -1).reshape(-1, 4)
    tri = np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]])
    seen = (form.cover * ((form.core - form.skin) > -0.0025))[::2, ::2].reshape(-1) > 0.5
    core = Mesh(tri, P=P.reshape(-1, 3), N=form.normal[::2, ::2].reshape(-1, 3)).pick(seen[tri].any(1))
    f = np.cross(core['P'][core.tri[:, 1]] - core['P'][core.tri[:, 0]], core['P'][core.tri[:, 2]] - core['P'][core.tri[:, 0]])
    wrong = (f * core['N'][core.tri[:, 0]]).sum(1) < 0
    core.tri[wrong] = core.tri[wrong][:, ::-1]
    log(f'hair: {sum(len(s["tri"]) for s in sets)} triangles in {[len(s["tri"]) for s in sets]}, core {len(core.tri)}')
    return out, core


def tree_near(P, k):
    return cKDTree(P).query(P, k)[1]


def under_hair(portrait, place, P):
    """Shade on the skin next to and below the hair."""
    line, _, _ = ribbons(portrait['Hair'], 5, place)
    crowd = cKDTree(line.reshape(-1, 3)[::3]).query(P, 10)[0][:, -1]
    return 0.42 + 0.58 * smoothstep(0.003, 0.020, crowd)


def beard(portrait, place, head, log=print):
    """Beard, moustache and brows, one tapered triangle per bristle. They belong
    to the head's mesh. `root` is the point of the skin they grow from and
    follow when he speaks."""
    rng = np.random.default_rng(5)
    line, _, _ = ribbons(portrait['FacialHair'], 3, place)
    middle = line[:, 1]
    way = unit(line[:, 2] - line[:, 0])
    k = tree_near(middle, 14)
    calm = unit(way[k].mean(1) * 1.4 + way)
    long = np.linalg.norm(np.diff(line, axis=1), axis=2).sum(1)
    brow = middle[:, 1] > np.percentile(middle[:, 1], 99.5) - 0.03
    eyes = np.array([place(portrait[k]['P']).mean(0) for k in ('eyeL', 'eyeR')])
    lash = (np.linalg.norm(middle[:, None] - eyes[None], axis=2) < 0.021).any(1)
    free = np.flatnonzero(~lash)
    pick = free[spread(line[free, 0], rng.permutation(len(free)), np.where(brow[free], 0.0008, 0.0011))]
    root = cKDTree(head['P']).query(line[pick, 0])[1]
    n, N, a = len(pick), head['N'][root], calm[pick]
    # bristles lie against the skin, they do not stand up from it
    lean = (a * N).sum(1, keepdims=True)
    a = unit(a - N * (lean - np.clip(lean, 0.08, 0.42)))
    reach = np.clip(long[pick], 0.004, 0.011)[:, None]
    side = unit(np.cross(a, N)) * (np.where(brow[pick], 0.00030, 0.00038) * rng.uniform(0.8, 1.25, n))[:, None]
    start = line[pick, 0] - N * 0.0005
    P = np.stack([start + side, start - side, start + a * reach], 1)
    tone = rng.uniform(0.55, 1.0, (n, 1)) * (0.6, 0.6, 1.0)
    m = Mesh(np.arange(n * 3).reshape(n, 3), P=P.reshape(-1, 3), N=np.repeat(N, 3, 0), ao=tone.reshape(-1), root=np.repeat(head['P'][root], 3, 0), W=np.repeat(head['W'][root], 3, 0))
    log(f'beard: {n} bristles')
    return m
