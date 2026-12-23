"""Writes the assembled character (and its motion) as one raw GLB.

  python pack-avatar.py <avatar.npz> <out.glb> <motion.npz> <cloth_stand.npz> <cloth_type.npz> <cloth_wave.npz>

Compressed afterwards by pack-avatar.mjs. Skinned meshes: head (with face
shapes), eyes, body (with the shirt's folds). The hair is rigid, stored in the
head bone's space.
"""
import json
import struct
import sys

import numpy as np

A = dict(np.load(sys.argv[1], allow_pickle=False))
MOTION = dict(np.load(sys.argv[3]))
CLOTH = dict(zip(('stand', 'type', 'wave'), (np.load(f) for f in sys.argv[4:7])))
data, views, accessors = bytearray(), [], []
COMPONENT = {'float32': 5126, 'uint8': 5121, 'uint16': 5123, 'uint32': 5125, 'int8': 5120}
KIND = {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}


def add(a, target=None, normalized=False, bounds=False):
    a = np.ascontiguousarray(a)
    a2 = a.reshape(len(a), -1)
    while len(data) % 4:
        data.append(0)
    view = dict(buffer=0, byteOffset=len(data), byteLength=a2.nbytes)
    if target:
        view['target'] = target
    views.append(view)
    data.extend(a2.tobytes())
    acc = dict(bufferView=len(views) - 1, componentType=COMPONENT[a.dtype.name], count=len(a2), type=KIND[a2.shape[1]])
    if normalized:
        acc['normalized'] = True
    if bounds:
        acc['min'], acc['max'] = a2.min(0).astype(float).tolist(), a2.max(0).astype(float).tolist()
    accessors.append(acc)
    return len(accessors) - 1


f32 = lambda a: np.asarray(a, np.float32)  # noqa: E731
unorm = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)  # noqa: E731
names, parents, world = [str(n) for n in A['names']], A['parents'], A['world']
nodes = []
for i, name in enumerate(names):
    m = world[i] if parents[i] < 0 else np.linalg.inv(world[parents[i]]) @ world[i]
    # Rotation part to a quaternion.
    r = m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)
    w = np.sqrt(max(0, 1 + r[0, 0] + r[1, 1] + r[2, 2])) / 2
    if w > 1e-4:
        q = [(r[2, 1] - r[1, 2]) / (4 * w), (r[0, 2] - r[2, 0]) / (4 * w), (r[1, 0] - r[0, 1]) / (4 * w), w]
    else:
        k = int(np.argmax(np.diag(r)))
        a, b = (k + 1) % 3, (k + 2) % 3
        s = np.sqrt(max(1e-12, 1 + r[k, k] - r[a, a] - r[b, b])) * 2
        q = [0, 0, 0, (r[b, a] - r[a, b]) / s]
        q[k], q[a], q[b] = s / 4, (r[a, k] + r[k, a]) / s, (r[b, k] + r[k, b]) / s
    q = np.array(q) / np.linalg.norm(q)
    nodes.append(dict(name=name, translation=m[:3, 3].round(6).tolist(), rotation=q.round(7).tolist(), children=[]))
for i, p in enumerate(parents):
    if p >= 0:
        nodes[p]['children'].append(i)
for n in nodes:
    if not n['children']:
        del n['children']
inverse = np.array([np.linalg.inv(w).T.ravel() for w in world])
skins = [dict(joints=list(range(len(names))), inverseBindMatrices=add(f32(inverse)), skeleton=0)]
meshes, scene = [], [0]


def mesh(name, attributes, tri, targets=None, skinned=True, parent=None, extras=None):
    prim = dict(attributes={k: add(v, 34962, n, k == 'POSITION') for k, (v, n) in attributes.items()}, indices=add(tri.astype(np.uint32).ravel(), 34963), material=0)
    m = dict(name=name, primitives=[prim])
    if targets:
        prim['targets'] = [{k: add(f32(v), 34962, bounds=k == 'POSITION') for k, v in t.items()} for t in targets.values()]
        m['extras'] = dict(targetNames=list(targets), **(extras or {}))
        m['weights'] = [0] * len(targets)
    meshes.append(m)
    node = dict(name=name, mesh=len(meshes) - 1)
    if skinned:
        node['skin'] = 0
    nodes.append(node)
    if parent is None:
        scene.append(len(nodes) - 1)
    else:
        nodes[parent].setdefault('children', []).append(len(nodes) - 1)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def shirt():
    """The shirt's shapes: folds for each pose, split into the two arms and the
    rest so that they can mix freely, then breath and the swing of the hem."""
    P = A['body_P']
    part = {str(k): A['body_part'][:, i] > 0.5 for i, k in enumerate(A['parts'])}
    cloth = part['torso'] | part['collar'] | part['sleeve'] | part['cuff']
    x, y, z = P.T
    arm = np.where(part['sleeve'] | part['cuff'], 1, smoothstep(0.085, 0.165, np.abs(x)) * smoothstep(1.12, 1.27, y))
    share = dict(L=arm * (x > 0), R=arm * (x < 0), T=1 - arm)
    # The arm that waves is the one held highest.
    up = max('LR', key=lambda s: np.linalg.norm(CLOTH['wave'][f'at_{s}'] - CLOTH['stand'][f'at_{s}']))
    out, poses = {}, []
    for pose, sides in dict(stand='LRT', type='LRT', wave=up).items():
        for s in sides:
            w = share[s][:, None]
            out[f'{pose}{s}'] = dict(POSITION=CLOTH[pose]['D'] * w, NORMAL=CLOTH[pose]['N'] * w)
            poses.append(dict(part=s, at=CLOTH[pose][f'at_{s}'].round(4).tolist()))
    none = np.zeros(P.shape)
    # The ribs widen and rise; the belly follows a little.
    chest = smoothstep(1.08, 1.3, y) * smoothstep(1.52, 1.4, y) * smoothstep(0.24, 0.13, np.abs(x))
    belly = smoothstep(0.93, 1.03, y) * smoothstep(1.2, 1.08, y) * smoothstep(0, 0.08, z)
    ribs = (cloth | part['vest']) & ~part['cuff']
    out['breath'] = dict(POSITION=(np.c_[x * 0.022, 0.003 + 0 * x, np.maximum(z, 0) * 0.05] * chest[:, None] + np.c_[0 * x, 0 * x, z * 0.022] * belly[:, None]) * ribs[:, None], NORMAL=none)
    low = part['torso'] * smoothstep(1.08, 0.86, y) ** 1.5
    for k, axis in (('swingX', 0), ('swingZ', 2)):
        d = none.copy()
        d[:, axis] = low * 0.05
        out[k] = dict(POSITION=d, NORMAL=none)
    rest = {s: CLOTH['stand'][f'rest_{s}'].round(4).tolist() for s in 'LRT'}
    return out, dict(poses=poses, rest=rest, upright=CLOTH['stand']['upright'].round(6).tolist())


folds, drape = shirt()
faces = {str(k): dict(POSITION=A[f'head_shape_{k}']) for k in A['shapes']}
for part in ('body', 'head', 'eyes'):
    W = np.round(A[f'{part}_W'] * 255).astype(int)
    W[:, 0] += 255 - W.sum(1)
    ao = unorm(A[f'{part}_ao'])
    mesh(
        part,
        dict(
            POSITION=(f32(A[f'{part}_P']), False),
            NORMAL=(f32(A[f'{part}_N']), False),
            TEXCOORD_0=(f32(A[f'{part}_uv']), False),
            COLOR_0=(np.c_[ao, ao, ao, np.full(len(ao), 255, np.uint8)], True),
            JOINTS_0=(A[f'{part}_J'].astype(np.uint8), False),
            WEIGHTS_0=(W.astype(np.uint8), True),
            # where bristles grow from; pack-avatar.mjs turns it into point numbers
            **({'_ROOT': (f32(A['head_root']), False)} if part == 'head' else {}),
        ),
        A[f'{part}_tri'],
        dict(body=folds, head=faces).get(part),
        extras=dict(drape=drape) if part == 'body' else None,
    )

h = names.index('Bip01_Head')
to_head = np.linalg.inv(world[h])
P = A['hair_P'] @ to_head[:3, :3].T + to_head[:3, 3]
N, T = A['hair_N'] @ to_head[:3, :3].T, A['hair_T'] @ to_head[:3, :3].T
mesh(
    'hair',
    dict(
        POSITION=(f32(P), False),
        NORMAL=(f32(N), False),
        TANGENT=(f32(np.c_[T, np.ones(len(T))]), False),
        TEXCOORD_0=(f32(A['hair_uv']), False),
        # occlusion, place along the lock, brightness (5 = full)
        COLOR_0=(np.c_[unorm(A['hair_ao']), unorm(A['hair_t']), unorm(A['hair_tone'] / 5), np.full(len(P), 255, np.uint8)], True),
    ),
    A['hair_tri'],
    skinned=False,
    parent=h,
)

animations = []
# chair: an empty whose motion the runtime copies onto the real chair
events = dict(e.split('=') for e in MOTION['events'].tolist())
nodes.append(dict(name='chairTrack', extras=dict(events={k: float(v) for k, v in events.items()})))
chair = len(nodes) - 1
scene.append(chair)
for clip in sorted({k.split('|')[0] for k in MOTION if '|' in k}):
    q, p, c, fps = MOTION[f'{clip}|q'], MOTION[f'{clip}|p'], MOTION[f'{clip}|chair'], float(MOTION['fps'])
    time = add(f32(np.arange(len(q)) / fps), bounds=True)
    samplers, channels = [], []

    def track(node, path, values):
        if np.ptp(values, axis=0).max() < 1e-5:
            values, t = values[:1], add(f32([0.0]), bounds=True)
        else:
            t = time
        samplers.append(dict(input=t, output=add(f32(values)), interpolation='LINEAR'))
        channels.append(dict(sampler=len(samplers) - 1, target=dict(node=node, path=path)))

    for j in range(q.shape[1]):
        track(j, 'rotation', q[:, j])
    track(0, 'translation', p)
    # x, z position and yaw of the chair, packed into one translation
    track(chair, 'translation', c)
    animations.append(dict(name=clip, samplers=samplers, channels=channels))

doc = dict(
    asset=dict(version='2.0', generator='avatar'),
    scene=0,
    scenes=[dict(nodes=scene)],
    nodes=nodes,
    meshes=meshes,
    skins=skins,
    materials=[dict(name='avatar')],
    accessors=accessors,
    bufferViews=views,
    buffers=[dict(byteLength=len(data) + (-len(data) % 4))],
    animations=animations,
)
while len(data) % 4:
    data.append(0)
text = json.dumps(doc, separators=(',', ':')).encode()
text += b' ' * (-len(text) % 4)
with open(sys.argv[2], 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(text) + 8 + len(data)))
    f.write(struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(data), b'BIN\0') + data)
print('raw', (len(text) + len(data)) // 1024, 'kB', 'clips', [a['name'] for a in animations])
