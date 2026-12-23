"""Fits the animated base head onto the portrait model.

The base head keeps its mesh, texture layout and skinning; only the points
move. First the matching places on both faces pull it into shape, then every
point slides onto the nearest surface while its neighbours keep the movement
even. The rims of the eyes and the lips get their own targets, and the face
shapes (blink, speech, brows) are carried over with the same movement.
"""
import bpy  # noqa: F401  (mathutils comes with it)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

from meshes import smoothstep, unit

LIDS = dict(R=[33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7], L=[263, 466, 388, 387, 386, 385, 384, 398, 362, 382, 381, 380, 374, 373, 390, 249])
INNER_LIPS = {78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 95, 88, 178, 87, 14, 317, 402, 318, 324}
OUTLINE = {10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109}


def tree_of(P, tri):
    return BVHTree.FromPolygons([Vector(p) for p in P.tolist()], np.asarray(tri).tolist())


def nearest(tree, Q, reach=1.0):
    """Closest surface points: position, normal, triangle (-1 = none in reach)."""
    P, N, F = np.zeros((len(Q), 3)), np.zeros((len(Q), 3)), np.full(len(Q), -1)
    for i, q in enumerate(Q.tolist()):
        p, n, f, _ = tree.find_nearest(Vector(q), reach)
        if f is not None:
            P[i], N[i], F[i] = p, n, f
    return P, N, F


def similarity(X, Y):
    """Scale, rotation and shift that take X onto Y with the least error."""
    mx, my = X.mean(0), Y.mean(0)
    U, S, V = np.linalg.svd((Y - my).T @ (X - mx) / len(X))
    D = np.array([1, 1, np.sign(np.linalg.det(U @ V))])
    R = U @ np.diag(D) @ V
    s = (S * D).sum() / ((X - mx) ** 2).sum() * len(X)
    return s, R, my - s * R @ mx


def align(points):
    """The portrait's place in the avatar's space, from the inner face."""
    skip = OUTLINE | set(LIDS['L']) | set(LIDS['R']) | set(range(468, 478))
    pairs = [(a, b) for i, (a, b) in enumerate(points['face']) if a and b and i not in skip]
    A, B = (np.array(x) for x in zip(*pairs))
    ok = np.abs(A[:, 2] - np.median(A[:, 2])) < 0.06
    A, B = A[ok], B[ok]
    s, R, t = similarity(A, B)
    for _ in range(6):  # leave out where the two people differ most
        e = np.linalg.norm(s * A @ R.T + t - B, axis=1)
        k = e < np.percentile(e, 80)
        s, R, t = similarity(A[k], B[k])
    return s, R, t


def neighbours(tri, n):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    i, j = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
    A = coo_matrix((np.ones(len(i)), (i, j)), (n, n)).tocsr()
    return diags(1 / np.maximum(1, np.asarray(A.sum(1)).ravel())) @ A


def openness(P, N, tree, rays=48, reach=0.05):
    """Share of free sky above each point; low in nostrils, ears and mouth."""
    u = (np.arange(rays) + 0.5) / rays
    phi = np.arange(rays) * 2.399963
    d = np.c_[np.sqrt(u) * np.cos(phi), np.sqrt(u) * np.sin(phi), np.sqrt(1 - u)]
    out = np.zeros(len(P))
    for i, (p, n) in enumerate(zip(P, N)):
        x = unit(np.cross(n, (1.0, 0, 0) if abs(n[0]) < 0.8 else (0, 1.0, 0)))
        o = Vector(p + n * 0.0004)
        out[i] = sum(tree.ray_cast(o, Vector(q), reach)[0] is None for q in d[:, :1] * x + d[:, 1:2] * np.cross(n, x) + d[:, 2:] * n) / rays
    return out


def on_ring(q, a, b):
    """Point q near the closed line a -> the same place along the line b."""
    A, B = a, np.roll(a, -1, 0)
    t = np.clip(((q - A) * (B - A)).sum(1) / np.maximum(1e-12, ((B - A) ** 2).sum(1)), 0, 1)
    k = np.linalg.norm(A + (B - A) * t[:, None] - q, axis=1).argmin()
    return b[k] * (1 - t[k]) + np.roll(b, -1, 0)[k] * t[k]


def normals(P, tri):
    f = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    N = np.zeros(P.shape)
    for i in range(3):
        np.add.at(N, tri[:, i], f)
    return unit(N)


def eyelids(P, tri, centre):
    """The lids of the base head are rings of points round a pocket behind the
    eyeball. Returns the pocket's tip and the innermost ring, the lid's rim."""
    near = np.where(np.linalg.norm(P - centre, axis=1) < 0.018)[0]
    tip = near[P[near, 2].argmin()]
    rim = np.setdiff1d(np.unique(tri[(tri == tip).any(1)]), [tip])
    return tip, rim


class Fit:
    """P, tri: base head welded by position; mouth: its points that belong to
    teeth, gums and tongue; lids: 1 on the rim of each eye, tips: more than 0
    behind it; eyes: centres (L, R) and radius of its eyeballs."""

    def __init__(self, P, tri, mouth, rim, pocket, eyes, portrait, points, log=print):
        s, R, t = align(points)
        place = self.place = lambda X: s * np.asarray(X, float) @ R.T + t
        self.turn = R
        face, back = place(portrait['face']['P']), place(portrait['back']['P'])
        fT, bT = portrait['face']['tri'], portrait['back']['tri']
        goal = tree_of(np.concatenate([face, back]), np.concatenate([fT, bT + len(face)]))
        skin = tree_of(face, fT)
        head = tree_of(np.concatenate([portrait['face']['P'], portrait['back']['P']]), np.concatenate([fT, bT + len(face)]))
        n = len(P)
        L = diags(np.ones(n)) - neighbours(tri, n)
        base = tree_of(P, tri)
        N = normals(P, tri)
        radius = eyes['radius']
        # The portrait's eyeballs are true spheres.
        self.eyes = {}
        for side in 'LR':
            q = place(portrait['eye' + side]['P'])
            c = (q.min(0) + q.max(0)) / 2
            self.eyes['L' if c[0] > 0 else 'R'] = (c, np.linalg.norm(q - c, axis=1).mean())
        log('eyeballs', {k: (c.round(4).tolist(), round(r, 4)) for k, (c, r) in self.eyes.items()})

        # ---------------------------------------------- eyelids: rim and pocket
        fixed = pocket | rim  # points with a target of their own
        target = P.copy()
        for side, x in (('L', 1), ('R', -1)):
            c, (c2, r2) = eyes[side], self.eyes[side]
            mine = P[:, 0] * x > 0
            target[mine & pocket] = c2 + (P[mine & pocket] - c) * (r2 / radius) * (1, 1, 0.8)
            a, b = (np.array([points['face'][i][k] or (np.nan,) * 3 for i in LIDS[side]], float) for k in (1, 0))
            for i in np.where(mine & rim)[0]:
                # outwards from the pupil to where the lid begins to cover the eye
                to = on_ring(P[i, :2], a[:, :2], place(b)[:, :2]) - c2[:2]
                for k in np.linspace(0.5, 1.6, 111):
                    q = skin.ray_cast(Vector((*(c2[:2] + to * k), c2[2] + 0.1)), Vector((0, 0, -1)))[0]
                    if q is not None and q[2] > c2[2]:
                        break
                d = np.array(q) - c2
                target[i] = c2 + d * max(1, (r2 + 0.0003) / np.linalg.norm(d))
            log(side, 'lid rim', (mine & rim).sum(), 'points, moved up to', (np.linalg.norm((target - P)[mine & rim], axis=1).max() * 1000).round(1), 'mm')
        # ------------------------------------------------ places on both heads
        rows, goals, weights = [], [], []

        def pin(b, a, w):
            p, _, f, _ = base.find_nearest(Vector(b))
            v = tri[f]
            m = np.linalg.lstsq(np.vstack([P[v].T, np.ones(3) * 0.1]), np.r_[np.array(p), 0.1], rcond=None)[0]
            rows.append((v, m))
            goals.append(a - m @ P[v])
            weights.append(w)

        lids = set(LIDS['L']) | set(LIDS['R']) | set(range(468, 478))
        for i, (a, b) in enumerate(points['face']):
            if a is None or b is None or i in lids or i in OUTLINE:
                continue
            a = place(a)
            if np.linalg.norm(a - b) < 0.02:
                pin(b, a, 3.0 if i in INNER_LIPS else 0.6)
        ears = np.zeros(n)
        ear_at = P.copy()
        for side, x in (('L', 1), ('R', -1)):
            A, B = [], []
            for out, tree, k, middle in ((A, head, 0, -0.03), (B, base, 1, 0)):
                marks = np.array([m[k] for m in points['ears'][side]])
                for m in marks:
                    # seen from the side; marks on the outline move inwards until they hit
                    for step in np.linspace(0, 0.3, 40):
                        q = m + (marks.mean(0) - m) * step
                        hit = tree.ray_cast(Vector((x, *q)), Vector((-x, 0, 0)))[0]
                        if hit is not None and (hit[0] - middle) * x > 0.05:
                            out.append(np.array(hit))
                            break
            A, B = place(A), np.array(B)
            es, eR, et = similarity(B, A)
            log(side, 'ear: size x', es.round(2), 'off by', (np.linalg.norm(es * B @ eR.T + et - A, axis=1).mean() * 1000).round(1), 'mm')
            mid = np.array([p[1] for p in points['ears'][side]]).mean(0)
            r = np.linalg.norm((P[:, 1:] - mid) / (0.036, 0.022), axis=1)
            mine = smoothstep(1.05, 0.8, r) * smoothstep(0.066, 0.072, P[:, 0] * x)
            ears = np.maximum(ears, mine)
            # beyond size and angle, let it be wider or flatter as well
            mb, ma = B.mean(0), A.mean(0)
            X, Y = np.vstack([B - mb, 0.02 * np.eye(3)]), np.vstack([A - ma, 0.02 * es * eR.T])
            ear_at = np.where((mine > 0)[:, None], (P - mb) @ np.linalg.lstsq(X, Y, rcond=None)[0] + ma, ear_at)
        k = np.arange(len(rows))
        C = coo_matrix((np.concatenate([m for _, m in rows]), (np.repeat(k, 3), np.concatenate([v for v, _ in rows]))), (len(rows), n)).tocsr()
        goals, weights = np.array(goals), np.array(weights)

        # --------------------------------------------------------- the movement
        sky = openness(P, N, base)
        follow = mouth | pocket | (sky < 0.3)
        stiff = 1 + 5 * mouth + 2 * ears + 6 * follow
        S = diags(stiff) @ L
        S = (S.T @ S).tocsc()
        D = np.zeros((n, 3))

        def solve(w, T, alpha, pull):
            A = diags(w + 1e-6) + alpha * S + C.T @ diags(weights * pull) @ C
            return splu(A.tocsc()).solve(w[:, None] * T + C.T @ ((weights * pull)[:, None] * goals))

        own = fixed * 6.0 + ears * 3.0
        first = np.where(fixed[:, None], target, ear_at) - P
        D = solve(own, first, 60, 1.0)
        for alpha, pull, reach, rounds in ((40, 1.0, 0.02, 3), (15, 0.6, 0.015, 3), (6, 0.3, 0.012, 4), (2, 0.12, 0.01, 4), (0.8, 0.05, 0.008, 5), (0.35, 0.02, 0.008, 6)):
            for _ in range(rounds):
                Q = P + D
                hit, hn, f = nearest(goal, Q, reach)
                ok = (f >= 0) & ~follow & ~fixed & ((hn * normals(Q, tri)).sum(1) > 0.35)
                w = np.where(fixed, 6.0, ok * (1 - 0.7 * ears) + 0.3 * ears * (alpha > 1))
                T = np.where(fixed[:, None] | ~ok[:, None], first, hit - P)
                D = solve(w, T, alpha, pull)
        self.P, self.D, self.ears, self.follow, self.sky = P, D, ears > 0, follow, sky
        Q = P + D
        hit, _, f = nearest(goal, Q, 0.02)
        e = np.linalg.norm(hit - Q, axis=1)[(f >= 0) & ~follow & ~(ears > 0)] * 1000
        log('head fit: off by', e.mean().round(2), 'mm on average, 95 % under', np.percentile(e, 95).round(2), 'mm; moved', (np.linalg.norm(D, axis=1).mean() * 1000).round(1), 'mm')
        self.near = cKDTree(P[~mouth])
        self.nearD = D[~mouth]

    def movement(self, Q, k=6):
        """The movement at any place near the base head's surface."""
        d, i = self.near.query(Q, k)
        w = 1 / (d + 2e-4) ** 2
        return (self.nearD[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)

    def shape(self, delta):
        """A face shape of the base head, for the fitted head."""
        moves = np.linalg.norm(delta, axis=1) > 1e-6
        out = np.zeros_like(delta)
        out[moves] = delta[moves] + self.movement((self.P + delta)[moves]) - self.movement(self.P[moves])
        return out
