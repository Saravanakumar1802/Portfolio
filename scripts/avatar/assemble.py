"""Builds the site's character: a Rocketbox avatar's skeleton, body, clothes and
face shapes under the head, hair and beard of the portrait model. The shirt
gets folds from a cloth simulation that follow his movements (cloth.py).

  python assemble.py <dump dir> <portrait.glb> <out dir>

Reads the dump a08 written by extract.mjs, the model he has to look like and
face-points.json, and writes avatar.npz, which pack-avatar.py turns into a GLB
together with the motion. Needs Blender's Python module for ray casting.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402, F401  (mathutils comes with it)
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from hair import beard, hair, under_hair  # noqa: E402
from likeness import Fit, eyelids, tree_of  # noqa: E402
from meshes import Mesh, Portrait, Source, join, smoothstep, unit  # noqa: E402
from teeth import make_room, on_tongue, teeth  # noqa: E402

DUMPS, PORTRAIT, OUT = sys.argv[1:4]
# Left/right pairs are always used together, so they ship as one shape.
SHAPES = {
    'browDown': ['browDownL', 'browDownR'],
    'browInner': ['browInnerUp'],
    'browUp': ['browUpL', 'browUpR'],
    'cheek': ['cheekL', 'cheekR'],
    'blinkL': ['blinkL'],
    'blinkR': ['blinkR'],
    'jaw': ['jawOpen'],
    'smile': ['smileL', 'smileR'],
    # one per mouth position in speech
    **{k: [k] for k in ('PP', 'FF', 'TH', 'DD', 'KK', 'CH', 'SS', 'NN', 'RR', 'aa', 'E', 'I', 'O', 'U')},
    'pucker': ['pucker'],
    'tongueUp': ['tongueUp'],
    'tongueOut': ['tongueOut'],
}
EYE = (0.2635, 0.932, 0.0555)  # centre and radius of the eye on the head's texture
EYE_ANGLE = np.radians(80)  # how much of the eyeball that disc shows
SCALP = (0.13, 0.2)  # a dark spot on it, below the hair


body = Source(os.path.join(DUMPS, 'a08'))
portrait = Portrait(PORTRAIT)
points = json.load(open(os.path.join(HERE, 'face-points.json')))
bone = {n: i for i, n in enumerate(body.names)}
FACE = {i for i, n in enumerate(body.names) if i > bone['Bip01_Head'] and i < bone['Bip01_L_Clavicle']}
EYES = {bone['Bip01_REye'], bone['Bip01_LEye']}
keep = [i for i in range(len(body.names)) if i not in FACE or i in EYES]
slot = {i: k for k, i in enumerate(keep)}
names = [body.names[i] for i in keep]
parents = [slot.get(body.parents[i], -1) for i in keep]
rest = body.world[keep]
at = {n: i for i, n in enumerate(names)}


def skin(mask):
    """Dense weights over the kept bones; face bones ride on the head."""
    W = np.zeros((mask.sum(), len(keep)))
    J, w = body.joints[mask], body.weights[mask]
    for c in range(4):
        target = np.array([slot.get(j, slot[bone['Bip01_Head']]) for j in J[:, c]])
        np.add.at(W, (np.arange(len(W)), target), w[:, c])
    return W


# --------------------------------------------------------------------- head
hm = body.part('head')
flat = {'shape:' + k: sum(body.shapes[s][hm] for s in v) for k, v in SHAPES.items()}
H = Mesh.weld(P=body.P[hm], N=body.N[hm], uv=body.uv[hm], W=skin(hm), **flat)
isle = H.islands()
ids, count = np.unique(isle, return_counts=True)
face = isle == ids[count.argmax()]
ball = np.isin(isle, ids[count == 126])  # the two eyeballs
H.data['mouth'] = np.ones(len(H['P']))
H.data['mouth'][np.unique(H.tri[face])] = 0


def sphere(q):
    """Centre and radius of the sphere through some points."""
    r = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q**2).sum(1), rcond=None)[0]
    return r[:3], np.sqrt(r[3] + (r[:3] ** 2).sum())


Q = H['P'][np.unique(H.tri[ball])]
old = {s: sphere(Q[Q[:, 0] * x > 0]) for s, x in (('L', 1), ('R', -1))}
H = H.pick(~ball)
w = H.places()
P0 = np.zeros((w.max() + 1, 3))
P0[w] = H['P']
H.data['rim'], H.data['tip'] = np.zeros(len(w)), np.zeros(len(w))
for s in 'LR':
    tip, rim = eyelids(P0, w[H.tri], old[s][0])
    H.data['rim'][np.isin(w, rim)] = 1
    H.data['tip'][w == tip] = 1
H.subdivide()
w = H.places()
n = w.max() + 1


def per_place(a):
    out = np.zeros((n, *a.shape[1:]))
    out[w] = a
    return out


fit = Fit(per_place(H['P']), w[H.tri], per_place(H['mouth']) > 0.5, per_place(H['rim']) > 0.99, per_place(H['tip']) > 0.01, dict(L=old['L'][0], R=old['R'][0], radius=old['L'][1]), portrait, points)
# The shirt collar was made for the base head's neck, which is a little wider:
# from the jaw down to where the collar hides it, the neck returns to that.
below = fit.P[:, 1] + 0.6 * np.maximum(0, fit.P[:, 2] - 0.05)
keep_new = np.where(per_place(H['mouth']) > 0.5, 1, smoothstep(1.455, 1.535, below))
H.data['P'] = (fit.P + fit.D * keep_new[:, None])[w]
for k in SHAPES:
    H.data['shape:' + k] = fit.shape(per_place(H['shape:' + k]))[w]
bite = teeth(H, SHAPES)
make_room(H)
H.data['N'] = H.smooth_normals(w)
for s in 'LR':
    rest[at[f'Bip01_{s}Eye'], :3, 3] = fit.eyes[s][0]

# --------------------------------------------------------------------- eyes
parts = []
for s in 'LR':
    c, r = fit.eyes[s]
    rings, seg = 9, 28
    d, uv = [(0, 0, 1.0)], [EYE[:2]]
    for i in range(1, rings + 1):
        a = EYE_ANGLE * (i / rings) ** 0.85
        for k in range(seg):
            f = k / seg * 2 * np.pi
            d.append((np.sin(a) * np.cos(f), np.sin(a) * np.sin(f), np.cos(a)))
            uv.append((EYE[0] + EYE[2] * a / EYE_ANGLE * np.cos(f), EYE[1] - EYE[2] * a / EYE_ANGLE * np.sin(f)))
    tri = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)]
    for i in range(rings - 1):
        a, b = 1 + i * seg, 1 + (i + 1) * seg
        for k in range(seg):
            j = (k + 1) % seg
            tri += [(a + k, b + k, b + j), (a + k, b + j, a + j)]
    d = np.array(d)
    W = np.zeros((len(d), len(names)))
    W[:, at[f'Bip01_{s}Eye']] = 1
    parts.append(Mesh(tri, P=c + d * r, N=d, uv=np.array(uv), W=W))
E = join(*parts)

# --------------------------------------------------------------------- body
bm = body.part('body')
B = Mesh.weld(P=body.P[bm], N=body.N[bm], uv=body.uv[bm], W=skin(bm))
isle = B.islands()
PARTS = ['torso', 'collar', 'vest', 'sleeve', 'cuff', 'arm', 'legs', 'shoes']
part = np.empty(len(B['P']), dtype='<U8')
for i in np.unique(isle):
    q = B.tri[isle == i]
    u, v = B['uv'][q].mean((0, 1))
    edge = min(u, 1 - u)
    if 0.4 < u < 0.6:
        name = 'torso' if len(q) > 300 else 'vest' if 50 < len(q) < 100 else 'collar'
    elif v < 0.44:
        name = 'legs'
    elif edge < 0.2:
        name = 'sleeve' if v < 0.69 else 'cuff' if v < 0.74 else 'arm'
    else:
        name = 'shoes'
    part[np.unique(q)] = name
B.data['part'] = np.stack([part == k for k in PARTS], 1).astype(float)
cloth = B['part'][B.tri[:, 0]][:, [PARTS.index(k) for k in ('torso', 'collar', 'sleeve', 'cuff')]].any(1)
# Folds need finer cloth than skin and jeans do.
B = join(B.pick(cloth).subdivide().subdivide(), B.pick(~cloth).subdivide())
# Below the shirt the waistband steps back, or it would show through the hem
# when he sits.
under = B['part'][:, PARTS.index('legs')] * smoothstep(0.86, 0.90, B['P'][:, 1])
B.data['P'] = B['P'] - B.smooth_normals() * (0.008 * under)[:, None]
print('triangles: head', len(H.tri), 'teeth', len(bite.tri), 'eyes', len(E.tri), 'body', len(B.tri))

# --------------------------------------------------------------------- hair
locks, core = hair(portrait, fit.place, H)
bristles = beard(portrait, fit.place, H)


def like_head(m):
    """Gives a dark addition to the head all of the head's arrays."""
    m.data.update({k: np.zeros((len(m['P']), *v.shape[1:])) for k, v in H.data.items() if k not in m.data})
    m.data['uv'][:] = SCALP
    return m


# The core below the locks never moves in itself.
like_head(core)['W'][:, at['Bip01_Head']] = 1
H = join(H, core)

# ---------------------------------------------------------------- occlusion
solid = join(H, B)
tree = tree_of(solid['P'], solid.tri)


def occlusion(P, N, rays=40, reach=0.3):
    out = np.ones(len(P))
    u = (np.arange(rays) + 0.5) / rays
    phi = np.arange(rays) * 2.399963
    d = np.c_[np.sqrt(u) * np.cos(phi), np.sqrt(u) * np.sin(phi), np.sqrt(1 - u)]
    for i, (p, m) in enumerate(zip(P, N)):
        x = unit(np.cross(m, (1.0, 0, 0) if abs(m[0]) < 0.8 else (0, 1.0, 0)))
        o = Vector(p + m * 0.0015)
        s = 0.0
        for q in d[:, :1] * x + d[:, 1:2] * np.cross(m, x) + d[:, 2:] * m:
            h = tree.ray_cast(o, Vector(q), reach)[3]
            if h is not None:
                s += 1 - (h / reach) ** 1.5
        out[i] = 1 - s / rays
    return out


def shared(m):
    """Once per position, copied to the seams' duplicates."""
    k = m.places()
    _, first = np.unique(k, return_index=True)
    return occlusion(m['P'][first], unit(m['N'][first]))[k]


for m in (H, B):
    m.data['ao'] = shared(m)
# the hair shades the skin along its edge
H.data['ao'] *= under_hair(portrait, fit.place, H['P'])
# this was measured with the mouth closed
H.data['ao'] = np.where(on_tongue(H['uv']), np.maximum(H['ao'], 0.42), H['ao'])
E.data['ao'] = np.ones(len(E['P']))
for m in (H, bite):
    m.data['root'] = m['P'].copy()
bite.data['W'] = np.zeros((len(bite['P']), len(names)))
bite.data['W'][:, at['Bip01_Head']] = 1
bite.data.update({k: np.zeros(len(bite['P'])) for k in H.data if k not in bite.data})
H = join(H, bite, like_head(bristles))

# --------------------------------------------------------------------- save
out = dict(names=np.array(names), parents=np.array(parents), world=rest, shapes=np.array(list(SHAPES)))
for prefix, m in (('head', H), ('eyes', E), ('body', B)):
    W = m['W']
    idx = np.argsort(-W, 1)[:, :4]
    v = np.take_along_axis(W, idx, 1)
    out.update({f'{prefix}_{k}': a for k, a in dict(P=m['P'], N=m['N'], uv=m['uv'], ao=m['ao'], J=idx, W=v / v.sum(1, keepdims=True), tri=m.tri).items()})
out['head_root'], out['body_part'], out['parts'] = H['root'], B['part'], np.array(PARTS)
out.update({f'head_shape_{k}': H['shape:' + k] for k in SHAPES})
out.update({f'hair_{k}': v for k, v in locks.items()})
os.makedirs(OUT, exist_ok=True)
np.savez(os.path.join(OUT, 'avatar.npz'), **out)
print('joints', len(names), 'saved')
