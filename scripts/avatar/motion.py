"""Small motion toolkit: clips as arrays of local rotations, forward
kinematics, blending, two-bone IK. Everything is metres, y up, facing +z."""
import json
import os

import numpy as np

SCALE = 0.0097  # must match assemble.py
NEUTRAL = np.array([-0.5, -0.5, -0.5, 0.5])  # root rotation when facing +z


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0)
    bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qinv(q):
    return q * np.array([-1, -1, -1, 1])


def qrot(q, v):
    u, w = q[..., :3], q[..., 3:]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def axis(a, angle):
    a, angle = unit(np.asarray(a, float)), np.asarray(angle, float)[..., None]
    return np.concatenate([np.broadcast_to(a, angle.shape[:-1] + (3,)) * np.sin(angle / 2), np.cos(angle / 2)], -1)


def yaw(angle):
    return axis([0, 1, 0], angle)


def between(a, b):
    """Shortest rotation taking direction a to direction b."""
    a, b = unit(a), unit(b)
    q = np.concatenate([np.cross(a, b), 1 + (a * b).sum(-1, keepdims=True)], -1)
    return unit(q)


def nlerp(a, b, t):
    t = np.asarray(t, float)
    while t.ndim < a.ndim:
        t = t[..., None]
    s = np.where((a * b).sum(-1, keepdims=True) < 0, -1.0, 1.0)
    return unit(a * (1 - t) + b * s * t)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def heading(q):
    f = qrot(qmul(q, qinv(NEUTRAL)), np.array([0.0, 0, 1]))
    return np.arctan2(f[..., 0], f[..., 2])


class Skeleton:
    def __init__(self, avatar):
        A = np.load(avatar)
        self.names = [str(n) for n in A['names']]
        self.parents = A['parents']
        W = A['world']
        self.offset = np.array([(W[i] if p < 0 else np.linalg.inv(W[p]) @ W[i])[:3, 3] for i, p in enumerate(self.parents)])
        self.world = W
        self.index = {n.replace('Bip01_', ''): i for i, n in enumerate(self.names)}
        self.rest = None

    def __getitem__(self, name):
        return self.index[name]

    def fk(self, q, p):
        """World rotation and position of every joint for every frame."""
        Q, X = np.empty_like(q), np.empty(q.shape[:-1] + (3,))
        for j, par in enumerate(self.parents):
            if par < 0:
                Q[..., j, :], X[..., j, :] = q[..., j, :], p
            else:
                Q[..., j, :] = qmul(Q[..., par, :], q[..., j, :])
                X[..., j, :] = X[..., par, :] + qrot(Q[..., par, :], np.broadcast_to(self.offset[j], X[..., par, :].shape))
        return Q, X


class Clip:
    def __init__(self, q, p):
        self.q, self.p = q, p

    def __len__(self):
        return len(self.q)

    def cut(self, a, b=None):
        return Clip(self.q[a:b].copy(), self.p[a:b].copy())

    def time(self, frames):
        """Resample to a new length."""
        t = np.linspace(0, len(self) - 1, frames)
        i = np.minimum(t.astype(int), len(self) - 2)
        f = t - i
        return Clip(nlerp(self.q[i], self.q[i + 1], f), self.p[i] + (self.p[i + 1] - self.p[i]) * f[:, None])

    def place(self, x, z, angle, frame=0):
        """Move the clip so that `frame` stands at (x, z) facing `angle`."""
        turn = angle - heading(self.q[frame, 0])
        r = yaw(turn)
        p = qrot(r, self.p - self.p[frame] * [1, 0, 1]) + [x, 0, z]
        q = self.q.copy()
        q[:, 0] = qmul(np.broadcast_to(r, q[:, 0].shape), q[:, 0])
        return Clip(q, p)

    @property
    def spot(self):
        return self.p[-1, 0], self.p[-1, 2], heading(self.q[-1, 0])


def load(folder, name, skeleton):
    m = json.load(open(os.path.join(folder, name + '.json')))
    raw = open(os.path.join(folder, name + '.bin'), 'rb').read()
    a = {k: np.frombuffer(raw, np.float32, v['width'] * v['count'], v['offset']).astype(float) for k, v in m['arrays'].items()}
    n, f = len(m['bones']), m['frames']
    q, p = a['quaternion'].reshape(f, n, 4), a['position'].reshape(f, n, 3) * SCALE
    where = {b['name']: i for i, b in enumerate(m['bones'])}
    root, pelvis = where['Bip01'], where['Bip01_Pelvis']
    out = np.empty((f, len(skeleton.names), 4))
    for j, name_ in enumerate(skeleton.names):
        out[:, j] = q[:, where[name_]] if name_ in where else [0, 0, 0, 1]
    # Keep quaternions on one side so blends take the short way round.
    for i in range(1, f):
        flip = (out[i] * out[i - 1]).sum(-1) < 0
        out[i, flip] *= -1
    return Clip(unit(out), p[:, root] + qrot(q[:, root], p[:, pelvis]))


def join(a, b, frames):
    """Cross-fade the last frames of a into the first frames of b."""
    w = smooth((np.arange(frames) + 1) / (frames + 1))
    q = nlerp(a.q[-frames:], b.q[:frames], w)
    p = a.p[-frames:] + (b.p[:frames] - a.p[-frames:]) * w[:, None]
    return Clip(np.concatenate([a.q[:-frames], q, b.q[frames:]]), np.concatenate([a.p[:-frames], p, b.p[frames:]]))


def two_bone(sk, Q, X, q, root, mid, end, target, pole=None):
    """Bend root-mid-end so `end` reaches `target` (frames, 3); edits q."""
    par = sk.parents[root]
    a, b, c = X[:, root], X[:, mid], X[:, end]
    l1, l2 = np.linalg.norm(b - a, axis=-1), np.linalg.norm(c - b, axis=-1)
    d = target - a
    dist = np.clip(np.linalg.norm(d, axis=-1), 1e-4, (l1 + l2) * 0.9995)
    d = unit(d)
    hinge = b - a - d * ((b - a) * d).sum(-1, keepdims=True) if pole is None else pole - d * (pole * d).sum(-1, keepdims=True)
    hinge = unit(hinge)
    cos = np.clip((l1**2 + dist**2 - l2**2) / (2 * l1 * dist), -1, 1)
    b2 = a + d * (cos * l1)[:, None] + hinge * (np.sqrt(1 - cos**2) * l1)[:, None]
    c2 = a + d * dist[:, None]
    r1 = between(b - a, b2 - a)
    Qr = qmul(r1, Q[:, root])
    mid_dir = qrot(r1, c - b)
    Qm = qmul(between(mid_dir, c2 - b2), qmul(r1, Q[:, mid]))
    q[:, root] = qmul(qinv(Q[:, par]), Qr)
    q[:, mid] = qmul(qinv(Qr), Qm)
    return Qm
