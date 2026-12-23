"""Simulates his shirt as real cloth in one pose, to get the folds that
skinning alone cannot make.

  python cloth.py <avatar.npz> <motion.npz> <pose> <out.npz>

pose: stand, type or wave. He moves from the pose he was modelled in to a frame
of his performance while the shirt keeps the lengths it was cut to, resists
bending, hangs down and stays outside his body. Where joints squeeze it, there
is only one way left for it: folds. What comes out is how far every point ends up from where skinning puts
it, taken back to the modelled pose: a face shape for cloth, so to speak. The
site blends these shapes by how close he is to each pose (Drape.js).
"""
import sys

import numpy as np
from scipy.sparse import coo_matrix, diags

from meshes import Mesh, smoothstep, unit
from motion import Clip, Skeleton, nlerp, qinv, qmul, qrot, smooth

AVATAR, MOTION, POSE, OUT = sys.argv[1:5]
FRAMES = dict(stand=('intro', 5.6), type=('work', 2.0), wave=('intro', 7.3))  # clip, seconds
STEPS, EACH, REST = 16, 60, 1400  # poses on the way, rounds for each, rounds to settle
EASE = 0.03  # cut a little wider than the model, so that there is cloth to fold
BEND, WEIGHT = 0.12, 0.000012  # stiffness of a fold, pull of gravity per round

A, M = np.load(AVATAR), np.load(MOTION)
sk = Skeleton(AVATAR)
part = {str(k): A['body_part'][:, i] for i, k in enumerate(A['parts'])}
P, N, tri, W = A['body_P'], unit(A['body_N']), A['body_tri'], np.zeros((len(A['body_P']), len(sk.names)))
np.put_along_axis(W, A['body_J'].astype(int), A['body_W'], 1)


def matrices(q, x):
    a, b, c, w = np.moveaxis(q, -1, 0)
    m = np.zeros(q.shape[:-1] + (4, 4))
    m[..., 0, :3] = np.stack([1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w)], -1)
    m[..., 1, :3] = np.stack([2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w)], -1)
    m[..., 2, :3] = np.stack([2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b)], -1)
    m[..., :3, 3], m[..., 3, 3] = x, 1
    return m


def world_quats():
    """The modelled pose as world rotations; robust for half turns."""
    out = []
    for m in sk.world[:, :3, :3]:
        k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0], [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)]]) / 3
        out.append(np.linalg.eigh(k, 'L')[1][:, -1])
    return np.array(out)


rest_world = world_quats()
rest_q = np.array([rest_world[i] if p < 0 else qmul(qinv(rest_world[p]), rest_world[i]) for i, p in enumerate(sk.parents)])
clip, seconds = FRAMES[POSE]
frame = int(seconds * float(M['fps']))
goal = Clip(M[f'{clip}|q'], M[f'{clip}|p']).place(0, 0, 0, frame)
hips = sk.world[0, :3, 3]
back = np.linalg.inv(sk.world)


def skinning(t):
    """Blend matrix of every point, `t` of the way into the pose."""
    Q, X = sk.fk(nlerp(rest_q, goal.q[frame], np.full(len(rest_q), t)), hips)
    return np.einsum('nj,jab->nab', W, matrices(Q, X) @ back)


def put(m, p):
    return np.einsum('nab,nb->na', m[:, :3, :3], p) + m[:, :3, 3]


assert np.abs(put(skinning(0), P) - P).max() < 1e-4, 'the modelled pose must not move anything'
steps = [skinning(float(smooth((i + 1) / STEPS))) for i in range(STEPS)]

# ------------------------------------------------------------- the garment
cloth = part['torso'] + part['sleeve'] + part['cuff'] + part['collar'] > 0.5
whole = Mesh(tri, P=P)
at = whole.places()
used = np.unique(at[cloth])
first = np.zeros(at.max() + 1, int)
first[at[::-1]] = np.arange(len(at))[::-1]
number = np.full(at.max() + 1, -1)
number[used] = np.arange(len(used))
src = first[used]  # one body point per point of the garment
G = number[at[tri[cloth[tri].all(1)]]]
G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]

x, y = np.abs(P[src, 0]), P[src, 1]
of = {k: v[src] for k, v in part.items()}
# How firmly each point keeps to the body: collar and shoulders carry the
# shirt, the rolled cuffs are stiff, everything else hangs.
hold = np.full(len(src), 0.004)
hold = np.maximum(hold, of['cuff'] * 0.12)
hold = np.maximum(hold, 0.08 * smoothstep(1.38, 1.46, y) * (x < 0.2))
hold = np.maximum(hold, 0.03 * smoothstep(0.03, 0.012, x) * (P[src, 2] > 0) * of['torso'])  # button strip
# In the armpit and along the lap the body itself folds shut; loose cloth would
# be caught in there.
joints = [sk.world[sk[f'{s}_UpperArm'], :3, 3] for s in 'LR']
pit = np.max([smoothstep(0.17, 0.09, np.linalg.norm(P[src] - j - (0, -0.075, 0), axis=1)) for j in joints], 0)
lap = smoothstep(0.17, 0.08, x) * smoothstep(1.0, 0.92, y) * (P[src, 2] > 0) * of['torso']
hold = np.maximum(hold, 0.05 * pit)
hold = np.maximum(hold, 0.03 * lap)
hold[of['collar'] > 0.5] = 1
normal = unit(np.stack([np.bincount(at, N[:, c]) for c in range(3)], 1))[used]
deep = 0.005 + 0.004 * of['sleeve'] + 0.002 * of['cuff']  # air between cloth and body
OUTWARD = 0.03

# Threads: every edge, and across every edge the two points a fold brings closer.
e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]])
far = np.concatenate([G[:, 2], G[:, 0], G[:, 1]])
order = np.lexsort(np.sort(e, 1).T)
e, far = np.sort(e, 1)[order], far[order]
same = (e[1:] == e[:-1]).all(1)
edges = np.unique(e, axis=0)
hinges = np.c_[far[:-1][same], far[1:][same]]
A0, B0 = np.concatenate([edges, hinges]).T
length = np.linalg.norm(P[src][A0] - P[src][B0], axis=1)
length[: len(edges)] *= 1 + EASE
stiff = np.r_[np.ones(len(edges)), np.full(len(hinges), BEND)]
share = np.bincount(A0, stiff, len(src)) + np.bincount(B0, stiff, len(src))


def settle(X, V, S, T, rounds):
    """S: where skinning puts the points, T: the surface's direction there."""
    floor = S - T * deep[:, None]
    for _ in range(rounds):
        V *= 0.97
        V[:, 1] -= WEIGHT
        old = X
        X = X + V
        d = X[A0] - X[B0]
        l = np.linalg.norm(d, axis=1)
        pull = (stiff * (l - length) / np.maximum(l, 1e-9) * 0.5)[:, None] * d
        fix = np.stack([np.bincount(B0, pull[:, c], len(X)) - np.bincount(A0, pull[:, c], len(X)) for c in range(3)], 1)
        X = X + fix / share[:, None] * 1.9
        X += (S - X) * hold[:, None]
        out = ((X - floor) * T).sum(1)
        X -= T * (np.minimum(out, 0) + np.maximum(out - deep - OUTWARD, 0))[:, None]
        V = np.clip(X - old, -0.004, 0.004)
    return X, V


rng = np.random.default_rng(3)
X, V = P[src] + normal * rng.normal(0, 0.0004, len(src))[:, None], np.zeros((len(src), 3))
S = P[src]
for m in steps:
    here = put(m[src], P[src])
    T = unit(np.einsum('nab,nb->na', m[src][:, :3, :3], normal))
    X, V = settle(X + here - S, V * 0, here, T, EACH)
    S = here
before = X
X, V = settle(X, V, S, T, REST)
print(POSE, len(src), 'points; settling moved', round(np.linalg.norm(X - before, axis=1).mean() * 1000, 2), 'mm, last round', round(np.linalg.norm(V, axis=1).mean() * 1e6, 1), 'um')

# ------------------------------------------------- back to the modelled pose
m = steps[-1][src]
skinned = put(m, P[src])
turn = np.linalg.inv(m[:, :3, :3])
around = coo_matrix((np.ones(2 * len(edges)), (np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]])), (len(src),) * 2).tocsr()
around = diags(1 / np.maximum(1, np.asarray(around.sum(1)).ravel())) @ around
move = X - skinned
for _ in range(2):  # no creases sharper than the cloth is thick
    move = move * 0.5 + (around @ move) * 0.5
# Nowhere may a face turn over: where one would, its points go part of the way.
part_way = np.ones(len(src))
for _ in range(12):
    f0, f1 = (np.cross(p[G[:, 1]] - p[G[:, 0]], p[G[:, 2]] - p[G[:, 0]]) for p in (skinned, skinned + move * part_way[:, None]))
    bad = (unit(f0) * unit(f1)).sum(1) < 0.35
    if not bad.any():
        break
    part_way[np.unique(G[bad])] *= 0.6
    part_way = np.minimum(part_way, part_way * 0.4 + (around @ part_way) * 0.6)
print(POSE, 'held back', int((part_way < 0.99).sum()), 'points')
X = skinned + move * part_way[:, None]
delta = np.einsum('nab,nb->na', turn, X - skinned)
size = np.linalg.norm(delta, axis=1, keepdims=True)
print(POSE, 'cloth moved', np.percentile(size, [50, 90, 99, 100]).round(4) * 1000, 'mm')


def faces_to_points(p):
    f = np.cross(p[G[:, 1]] - p[G[:, 0]], p[G[:, 2]] - p[G[:, 0]])
    n = np.zeros(p.shape)
    for i in range(3):
        np.add.at(n, G[:, i], f)
    return unit(n)


# The change of the surface's own direction, applied to the drawn normals.
before, after = (np.einsum('nba,nb->na', m[:, :3, :3], faces_to_points(p)) for p in (skinned, X))
dn = unit(after) - unit(before)
D, DN = np.zeros(P.shape), np.zeros(P.shape)
D[cloth], DN[cloth] = delta[number[at[cloth]]], dn[number[at[cloth]]]


def stance(q):
    """Where arms and legs point, as Drape.js measures it at run time."""
    Q, X = sk.fk(q, hips)

    def points(a, b, seen_from):
        return qrot(qinv(Q[sk[seen_from]]), unit(X[sk[b]] - X[sk[a]]))

    arm = {s: np.r_[points(f'{s}_UpperArm', f'{s}_Forearm', 'Spine2'), points(f'{s}_Forearm', f'{s}_Hand', 'Spine2')] for s in 'LR'}
    return dict(arm, T=unit(points('L_Thigh', 'L_Calf', 'Pelvis') + points('R_Thigh', 'R_Calf', 'Pelvis')))


here, rest = stance(goal.q[frame]), stance(rest_q)
np.savez(OUT, D=D, N=DN, upright=rest_world[sk['Pelvis']], **{f'at_{k}': v for k, v in here.items()}, **{f'rest_{k}': v for k, v in rest.items()})
print('saved', OUT)
