"""Moulded panels: flat outlines, filled with triangles, lifted onto curved
surfaces and given a rounded edge."""
import math

import numpy as np
from kit import raw
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def table(points):
    """Smooth curve through (position, value) pairs."""
    p = np.array(points, float)
    x, y = p[:, 0], p[:, 1]
    m = np.gradient(y, x)

    def fn(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1])
        i = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2)
        h = x[i + 1] - x[i]
        t = (q - x[i]) / h
        return (2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (3 * t**2 - 2 * t**3) * y[i + 1] + (t**3 - t**2) * h * m[i + 1]

    return fn


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def inset(p, d):
    """Move a counter-clockwise outline inwards."""
    e = np.roll(p, -1, 0) - p
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    n /= np.maximum(1e-9, np.hypot(*n.T))[:, None]
    m = n + np.roll(n, 1, 0)
    m /= np.maximum(1e-9, np.hypot(*m.T))[:, None]
    k = np.clip((m * n).sum(1), 0.45, 1)
    return p + m * (d / k)[:, None]


def inside(p, q):
    """Which points q lie in the outline p, and how far from its edge."""
    a, b = p, np.roll(p, -1, 0)
    d = b - a
    x, y = q[:, None, 0], q[:, None, 1]
    cross = (a[None, :, 1] > y) != (b[None, :, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        xi = a[None, :, 0] + (y - a[None, :, 1]) / d[None, :, 1] * d[None, :, 0]
    odd = ((x < xi) & cross).sum(1) % 2 == 1
    t = np.clip(((x - a[None, :, 0]) * d[None, :, 0] + (y - a[None, :, 1]) * d[None, :, 1]) / (d**2).sum(1)[None], 0, 1)
    dist = np.hypot(x - a[None, :, 0] - t * d[None, :, 0], y - a[None, :, 1] - t * d[None, :, 1]).min(1)
    return odd, dist


def foot(p, q):
    """Nearest place on the counter-clockwise outline p for each point q: its
    distance, the place itself and the direction that leads inwards."""
    a = p
    d = np.roll(p, -1, 0) - p
    r = q[:, None] - a[None]
    t = np.clip((r * d[None]).sum(-1) / (d**2).sum(1)[None], 0, 1)
    e = r - t[..., None] * d[None]
    i = np.argmin((e**2).sum(-1), 1)
    k = np.arange(len(q))
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.hypot(*d.T)[:, None]
    m = n + np.roll(n, 1, 0)  # corner normals, blended along each side
    m /= np.hypot(*m.T)[:, None]
    w = t[k, i][:, None]
    m = m[i] * (1 - w) + np.roll(m, -1, 0)[i] * w
    return np.hypot(*e[k, i].T), a[i] + w * d[i], m / np.hypot(*m.T)[:, None]


def rounded(corners, n=5):
    """Outline from (x, y, radius) corners."""
    out, m = [], len(corners)
    for i, (x, y, r) in enumerate(corners):
        p = np.array((x, y), float)
        if r <= 0:
            out.append(p)
            continue
        a, b = np.array(corners[i - 1][:2]) - p, np.array(corners[(i + 1) % m][:2]) - p
        a, b = a / np.hypot(*a), b / np.hypot(*b)
        half = math.acos(np.clip(a @ b, -1, 1)) / 2
        c = p + (a + b) / np.hypot(*(a + b)) * r / math.sin(half)
        s, e = p + a * r / math.tan(half) - c, p + b * r / math.tan(half) - c
        w0, w1 = math.atan2(s[1], s[0]), math.atan2(e[1], e[0])
        dw = (w1 - w0 + math.pi) % math.tau - math.pi
        out += [c + r * np.array((math.cos(w0 + dw * k / n), math.sin(w0 + dw * k / n))) for k in range(n + 1)]
    return np.array(out)


def fill(outline, step, extra=()):
    """Triangles over a flat outline, with evenly spread points inside."""
    lo, hi = outline.min(0), outline.max(0)
    rows = np.arange(lo[1] + step * 0.4, hi[1], step * 0.866)
    q = np.array([(x, y) for k, y in enumerate(rows) for x in np.arange(lo[0] + (k % 2) * step / 2, hi[0], step)]).reshape(-1, 2)
    if len(q):
        ok, d = inside(outline, q)
        q = q[ok & (d > step * 0.45)]
    for e in extra:  # keep the spread points out of the way of the given ones
        if len(q):
            q = q[np.hypot(q[:, None, 0] - e[None, :, 0], q[:, None, 1] - e[None, :, 1]).min(1) > step * 0.4]
    p = np.vstack([outline, *extra, q]) if len(q) or len(extra) else outline
    v, _, f, src, _, _ = delaunay_2d_cdt([Vector(a) for a in p], [], [list(range(len(outline)))], 1, 1e-7)
    if any(not s for s in src):
        raise ValueError('the outline crosses itself')
    return p, [tuple(src[i][0] for i in t) for t in f]


def bands(o, offsets):
    """Rows of points that follow the outline, where a surface bends most."""
    out = []
    for k, d in enumerate(offsets):
        q = inset(o, d) if d < 4 else inset(o, d)[k % 2 :: 2]
        ok, r = inside(o, q)
        out.append(q[ok & (r > d * 0.92)])
    return out


def plate(name, outline, lift, mat, thick, edge=0.6, step=8.0, extra=(), rows=(), back=0, turns=2, paint=None, **kw):
    """Moulded panel with a rounded edge. lift(u, v, d) is the point d below the
    surface; back > 0 closes the hidden side with points that far apart; paint
    turns a place on the outline into texture coordinates."""
    o = np.array(outline, float)
    o = o[::-1] if area(o) < 0 else o
    n = len(o)
    extra = [*bands(o, rows), *extra]
    p, tris = fill(inset(o, edge), step, extra)
    V, Q = np.array(lift(p[:, 0], p[:, 1], np.zeros(len(p)))).T.tolist(), [p]
    F = [t if area(p[list(t)]) > 0 else t[::-1] for t in tris]
    ring, k0 = list(range(n)), len(V)
    walls = [(edge * (1 - math.sin(a)), edge * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, turns + 1)[1:]]
    if thick > edge:
        walls.append((0, thick))
    for off, d in walls:
        r = inset(o, off) if off > 1e-6 else o
        V += np.array(lift(r[:, 0], r[:, 1], np.full(n, d))).T.tolist()
        Q.append(r)
        nxt = list(range(k0, k0 + n))
        F += [(ring[i], nxt[i], nxt[(i + 1) % n], ring[(i + 1) % n]) for i in range(n)]
        ring, k0 = nxt, k0 + n
    if back:
        p, tris = fill(o, back)
        V += np.array(lift(p[:, 0], p[:, 1], np.full(len(p), thick))).T.tolist()
        Q.append(p)
        F += [tuple(k0 + i for i in (t[::-1] if area(p[list(t)]) > 0 else t)) for t in tris]
    uv = [paint(a, b) for a, b in np.vstack(Q)] if paint else [(0, 0)] * len(V)
    return raw(name, V, F, mat, uv, sharp=kw.pop('sharp', 60), **kw)


def decal(name, outline, put, mat):
    """Flat sign: outline points mapped onto a surface by put(u, v)."""
    o = np.array(outline, float)
    o = o[::-1] if area(o) < 0 else o
    return raw(name, [put(u, v) for u, v in o], [tuple(range(len(o)))], mat, [(0, 0)] * len(o), weighted=False)
