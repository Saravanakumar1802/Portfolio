"""Turns the merged scene and its baked light into web assets: a raw GLB
(meshopt-compressed afterwards by pack.mjs), light textures and a manifest.

  python export.py work/ <out dir> [name]

`name` is "studio" (the default) or "machine", the world inside the computer.
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from kit import Matrix, xf  # noqa: E402

WORK, OUT = sys.argv[1:3]
NAME = sys.argv[3] if len(sys.argv) > 3 else 'studio'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(WORK, 'merged.blend')))
S = bpy.context.scene
K = json.loads(S['kit'])
PARTS, GLOWS = K['parts'], K['glows']
T2, BOARD = Matrix(), xf((0.78, 0.76 + 0.0045, -1.0), (0.085, 0, 0))
CHAIR = [p for p in PARTS if p.startswith(('chair', 'caster'))]
# Light is stored as sqrt(value / RANGE) in 8 bits.
RANGE = dict(base=1.6, decor=2.0, lamp=4.0, monitor=2.0, key=2.5, neon=1.0, pc=1.5, lightning=8.0)


def attr(me, name, n, k, field):
    a = np.empty(n * k, np.float32)
    me.attributes[name].data.foreach_get(field, a)
    return a.reshape(n, k)


def mesh_arrays(o):
    me = o.data
    me.calc_loop_triangles()
    nl, nv, nt = len(me.loops), len(me.vertices), len(me.loop_triangles)
    tri = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tri)
    vi = np.empty(nl, np.int32)
    me.loops.foreach_get('vertex_index', vi)
    P = np.empty(nv * 3, np.float32)
    me.vertices.foreach_get('co', P)
    P = P.reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1)
    N = attr(me, 'N', nl, 3, 'vector')[:, [0, 2, 1]] * (1, 1, -1)
    uv = np.empty(nl * 2, np.float32)
    me.uv_layers['UVMap'].data.foreach_get('uv', uv)
    out = dict(P=P[vi], N=N, uv=uv.reshape(-1, 2), tint=attr(me, 'tint', nv, 4, 'color')[vi], aux=attr(me, 'aux', nv, 4, 'color')[vi], key=attr(me, 'key', nv, 1, 'value')[vi])
    if 'LM' in me.uv_layers:
        lm = np.empty(nl * 2, np.float32)
        me.uv_layers['LM'].data.foreach_get('uv', lm)
        out['lm'] = lm.reshape(-1, 2)
    return out, tri, vi


def weld(d, tri):
    """Merge identical corners back into shared vertices."""
    q = np.concatenate([np.round(d['P'] * 2e4), np.round(d['N'] * 500), np.round(d['uv'] * 2e4)] + ([np.round(d['lm'] * 2e5)] if 'lm' in d else []) + [np.round(d['tint'] * 255), d['aux'], d['key']], 1).astype(np.int32)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    order = np.argsort(first)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    return {k: v[first[order]] for k, v in d.items()}, rank[inv][tri], first[order]


def enc(x, g):
    return np.clip(np.sqrt(np.clip(x, 0, None) / RANGE[g]), 0, 1)


class Glb:
    def __init__(self):
        self.bin, self.views, self.acc, self.meshes, self.nodes = bytearray(), [], [], [], []

    def add(self, a, target=34962):
        comp = {np.dtype(np.float32): 5126, np.dtype(np.uint8): 5121, np.dtype(np.uint32): 5125, np.dtype(np.uint16): 5123}[a.dtype]
        a2 = a if a.ndim > 1 else a.reshape(-1, 1)
        k = a2.shape[1]
        raw = a2.tobytes()
        while len(self.bin) % 4:
            self.bin.append(0)
        self.views.append(dict(buffer=0, byteOffset=len(self.bin), byteLength=len(raw), target=target))
        self.bin += raw
        e = dict(bufferView=len(self.views) - 1, componentType=comp, count=len(a2), type='SCALAR' if k == 1 else f'VEC{k}')
        if comp == 5121 and target == 34962:
            e['normalized'] = True
        if comp == 5126 and target == 34962:
            e['min'], e['max'] = a2.min(0).tolist(), a2.max(0).tolist()
        self.acc.append(e)
        return len(self.acc) - 1

    def mesh(self, name, attrs, idx, matrix=None):
        self.meshes.append(dict(name=name, primitives=[dict(attributes={k: self.add(v) for k, v in attrs.items()}, indices=self.add(idx.astype(np.uint32), 34963), material=0)]))
        n = dict(name=name, mesh=len(self.meshes) - 1)
        if matrix is not None:
            n['matrix'] = matrix
        self.nodes.append(n)

    def save(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        j = dict(asset=dict(version='2.0', generator='studio'), scene=0, scenes=[dict(nodes=list(range(len(self.nodes))))], nodes=self.nodes, meshes=self.meshes, materials=[dict(name='studio')], accessors=self.acc, bufferViews=self.views, buffers=[dict(byteLength=len(self.bin))])
        s = json.dumps(j).encode()
        s += b' ' * (-len(s) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(s) + 8 + len(self.bin)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(self.bin), b'BIN\0') + self.bin)


def settle(o, x):
    """Clean per-vertex light: clamp stray bright samples to what their
    neighbours receive, then smooth once along edges that do not fold."""
    me = o.data
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', e)
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', P)
    # Vertices that share a place belong together even across hard edges.
    _, w = np.unique(np.round(P.reshape(-1, 3) * 5e3).astype(np.int32), axis=0, return_inverse=True)
    w = w.reshape(-1)
    k = w.max() + 1
    cnt = np.bincount(w, minlength=k)[:, None]
    y = np.stack([np.bincount(w, x[:, c], k) for c in range(3)], 1) / cnt
    a, b = w[e[0::2]], w[e[1::2]]
    keep = a != b
    a, b = np.r_[a[keep], b[keep]], np.r_[b[keep], a[keep]]
    deg = np.maximum(np.bincount(a, minlength=k), 1)[:, None]
    for _ in range(2):
        mean = np.stack([np.bincount(a, y[b, c], k) for c in range(3)], 1) / deg
        y = np.minimum(y, mean * 1.6 + 0.01)
    mean = np.stack([np.bincount(a, y[b, c], k) for c in range(3)], 1) / deg
    out = np.minimum(x, y[w] * 2.2 + 0.02)
    return (out * 0.55 + (y * 0.5 + mean * 0.5)[w] * 0.45).astype(np.float32)


# Tiled surfaces keep UVs in texture repeats; the shader undoes this scale.
TILED, TILES = {'floor', 'plaster', 'walnut', 'linen', 'fleece', 'leather', 'suede'}, 64


def tiled(b, uv):
    if b.split(':')[-1] not in TILED:
        return uv
    lo, hi = uv.min(), uv.max()
    assert -TILES / 2 < lo and hi < TILES / 2, (b, lo, hi)
    return uv / TILES + 0.5


PLAIN = {'solid', 'glass'}  # no texture, so texture coordinates are dropped
u8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)  # noqa: E731
light = {g: dict(np.load(os.path.join(WORK, f'vx_{g}.npz'))) for g in RANGE}
if NAME != 'studio':  # fit each group's range to what it actually lights
    for g in RANGE:
        v = np.concatenate([a.reshape(-1).astype(np.float32) for a in light[g].values()] + [np.load(os.path.join(WORK, f'lm_{g}.npy')).reshape(-1)[::7].astype(np.float32)])
        RANGE[g] = float(np.clip(np.percentile(v[v > 0], 99.7), 0.05, 12).round(3))
    print('ranges', RANGE)
aof = os.path.join(WORK, 'vx_ao.npz')
ao = np.load(aof) if os.path.exists(aof) else {}
room, chair = Glb(), Glb()
piv = {k: np.array(v) for k, v in K['pivots'].items()}
static = [p for p in PARTS if p not in CHAIR]
boxes = {}


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


glow_acc = {}
for o in sorted((o for o in S.objects if o.type == 'MESH'), key=lambda o: o.name):
    if 'cityview' in o.name:
        continue
    d, tri, vi = mesh_arrays(o)
    b, lm = o['bucket'], o['lm']
    plain = b.split(':')[-1] in PLAIN
    if plain:
        d['uv'][:] = 0
    d, tri, first = weld(d, tri)
    src = vi[first]
    part = np.round(d['aux'][:, 1]).astype(int)
    base = dict(POSITION=d['P'].astype(np.float32), NORMAL=(d['N'] / np.maximum(1e-6, np.linalg.norm(d['N'], axis=1, keepdims=True))).astype(np.float32))
    tint = u8(np.concatenate([srgb(d['tint'][:, :3]), d['tint'][:, 3:]], 1))
    for i in set(part.tolist()):
        if PARTS[i]:
            p = d['P'][part == i]
            lo, hi = p.min(0), p.max(0)
            if PARTS[i] in boxes:
                lo, hi = np.minimum(lo, boxes[PARTS[i]][0]), np.maximum(hi, boxes[PARTS[i]][1])
            boxes[PARTS[i]] = (lo, hi)
    if b.startswith('chair:'):
        # each chair piece is its own node around its pivot
        for i in sorted(set(part.tolist())):
            name = PARTS[i]
            used = np.all(part[tri.reshape(-1, 3)] == i, axis=1)
            t = tri.reshape(-1, 3)[used]
            uq, inv = np.unique(t, return_inverse=True)
            m = np.linalg.inv(piv[name])
            P = np.c_[d['P'][uq], np.ones(len(uq))] @ m.T
            N = base['NORMAL'][uq] @ m[:3, :3].T
            a = u8(np.clip(ao[o.name][src[uq]] if o.name in ao else np.ones((len(uq), 1)), 0, 1))
            chair.mesh(f'{name}|{b[6:]}', dict(POSITION=P[:, :3].astype(np.float32), NORMAL=N.astype(np.float32), **({} if plain else dict(TEXCOORD_0=tiled(b, d['uv'][uq]).astype(np.float32))), COLOR_0=np.c_[tint[uq][:, :3], np.full(len(uq), 255, np.uint8)], _SURF=np.c_[tint[uq][:, 3:], u8(d['aux'][uq][:, :1]), a, np.zeros((len(uq), 1), np.uint8)]), inv.reshape(-1))
        continue
    remap = np.array([static.index(p) if p in static else 0 for p in PARTS], np.uint8)
    # surf: roughness, metalness, moving part (0..255), key index
    surf = np.c_[tint[:, 3:], u8(d['aux'][:, :1]), remap[part].reshape(-1, 1), np.where(d['key'] < 0, 0, d['key'] + 1).astype(np.uint8)]
    if b == 'glow':
        at = dict(base, COLOR_0=np.c_[tint[:, :3], u8(d['aux'][:, 3:] / 32)], _SURF=np.c_[np.round(d['aux'][:, 2:3]).astype(np.uint8), np.zeros((len(part), 1), np.uint8), remap[part].reshape(-1, 1), np.zeros((len(part), 1), np.uint8)])
        glow_acc.setdefault('glow', []).append((at, tri))
        continue
    at = dict(base, TEXCOORD_0=d['uv'].astype(np.float32), COLOR_0=np.c_[tint[:, :3], np.full(len(tint), 255, np.uint8)], _SURF=surf)
    if lm == 'tex':
        at['TEXCOORD_1'] = np.c_[d['lm'][:, 0], 1 - d['lm'][:, 1]].astype(np.float32)
    elif lm == 'vtx':
        L = {g: settle(o, light[g][o.name].astype(np.float32))[src] for g in RANGE}
        lum = lambda g: L[g] @ np.array([0.2126, 0.7152, 0.0722], np.float32)  # noqa: E731
        z = np.zeros((len(part), 1), np.uint8)
        at['_LA'] = np.c_[u8(enc(L['base'], 'base')), z]
        at['_LB'] = np.c_[u8(enc(L['decor'], 'decor')), z]
        at['_LC'] = np.c_[u8(enc(lum('lamp'), 'lamp')), u8(enc(lum('monitor'), 'monitor')), u8(enc(lum('key'), 'key')), z]
        at['_LD'] = np.c_[u8(enc(lum('neon'), 'neon')), u8(enc(lum('pc'), 'pc')), u8(enc(lum('lightning'), 'lightning')), z]
    at['TEXCOORD_0'][:, 1] = 1 - at['TEXCOORD_0'][:, 1]
    at['TEXCOORD_0'] = tiled(b, at['TEXCOORD_0'])
    if plain:
        del at['TEXCOORD_0']
    if b == 'keys':  # legends are printed from straight above the board
        inv = np.linalg.inv(np.array(T2 @ BOARD))
        q = np.c_[d['P'], np.ones(len(d['P']))] @ inv.T
        at['TEXCOORD_0'] = np.c_[q[:, 0] / (16 * 0.01905) + 0.5, q[:, 2] / (6.3 * 0.01905) + 0.5].astype(np.float32)
    room.mesh(f'{b}|{lm}', at, tri)
parts_, off = glow_acc['glow'], 0
room.mesh('glow|none', {k: np.concatenate([p[0][k] for p in parts_]) for k in parts_[0][0]}, np.concatenate([t + sum(len(q[0]['POSITION']) for q in parts_[:i]) for i, (_, t) in enumerate(parts_)]))
room.save(os.path.join(OUT, 'room.raw.glb' if NAME == 'studio' else f'{NAME}.raw.glb'))
if chair.meshes:
    chair.save(os.path.join(OUT, 'chair.raw.glb'))

# ---------------------------------------------------------------- lightmaps
from PIL import Image  # noqa: E402

n = None


def dn(g):
    """Denoise in the compositor; OIDN keeps the contact shadows crisp."""
    global n
    a = np.load(os.path.join(WORK, f'lm_{g}.npy')).astype(np.float32)
    n = a.shape[0]
    img = bpy.data.images.new('src_' + g, n, n, float_buffer=True, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.concatenate([a, np.ones((n, n, 1), np.float32)], 2).ravel())
    img.update()
    img.filepath_raw, img.file_format = os.path.join(WORK, f'src_{g}.exr'), 'OPEN_EXR'
    img.save()
    t = bpy.data.node_groups.new('dn' + g, 'CompositorNodeTree')
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    i, d, o = t.nodes.new('CompositorNodeImage'), t.nodes.new('CompositorNodeDenoise'), t.nodes.new('NodeGroupOutput')
    i.image = bpy.data.images.load(img.filepath_raw)
    i.image.colorspace_settings.name = 'Non-Color'
    t.links.new(i.outputs[0], d.inputs[0])
    t.links.new(d.outputs[0], o.inputs[0])
    S.compositing_node_group = t
    S.render.use_compositing, S.render.use_sequencer = True, False
    S.render.engine = 'CYCLES'
    S.render.resolution_x = S.render.resolution_y = n
    S.render.resolution_percentage = 100
    S.view_settings.view_transform = 'Raw'
    S.render.image_settings.file_format, S.render.image_settings.color_depth = 'OPEN_EXR', '32'
    S.render.filepath = os.path.join(WORK, f'dn_{g}.exr')
    for ob in S.objects:
        ob.hide_render = True
    S.cycles.samples = 1
    if S.camera is None:
        S.camera = next(ob for ob in S.objects if ob.type == 'CAMERA')
    bpy.ops.render.render(write_still=True)
    r = bpy.data.images.load(S.render.filepath)
    r.colorspace_settings.name = 'Non-Color'
    px = np.empty(n * n * 4, np.float32)
    r.pixels.foreach_get(px)
    return np.maximum(px.reshape(n, n, 4)[..., :3], 0)


den = {g: dn(g) for g in RANGE}
Y = np.array([0.2126, 0.7152, 0.0722], np.float32)
A, B = enc(den['base'], 'base'), enc(den['decor'], 'decor')
C = np.stack([enc(den[g] @ Y, g) for g in ('lamp', 'monitor', 'key')], -1)
D = np.stack([enc(den[g] @ Y, g) for g in ('neon', 'pc', 'lightning')], -1)
for k, a in (('a', A), ('b', B), ('c', C), ('d', D)):
    im = Image.fromarray(u8(a[::-1]))
    im.save(os.path.join(OUT, f'light-{k}.png'))
hsum = {}
for g in ('neon', 'pc', 'lightning', 'lamp', 'monitor', 'key'):
    s = den[g].reshape(-1, 3).sum(0)
    hsum[g] = (s / max(1e-6, s.max())).round(3).tolist()
man = dict(range=RANGE, glows=GLOWS, parts=static, pivots={k: np.array(v).T.ravel().round(6).tolist() for k, v in K['pivots'].items() if k in PARTS}, boxes={k: [np.round(v[0], 4).tolist(), np.round(v[1], 4).tolist()] for k, v in boxes.items()}, keys=K['keys'], hue=hsum)
json.dump(man, open(os.path.join(OUT, f'{NAME}.json'), 'w'), separators=(',', ':'))
print('room', len(room.bin) // 1024, 'kB raw; chair', len(chair.bin) // 1024, 'kB raw; hues', hsum)
