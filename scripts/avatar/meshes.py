"""What the avatar scripts share: small vector helpers, the dumps written by
extract.mjs, an indexed mesh, and the portrait model that he is made to match."""
import io
import json
import os
import struct

import numpy as np

SCALE = 0.0097  # source centimetres -> metres, for a 1.76 m man


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Source:
    """One avatar dump with everything in a common space (metres, y up)."""

    def __init__(self, path):
        m = json.load(open(path + '.json'))
        raw = open(path + '.bin', 'rb').read()
        a = {k: np.frombuffer(raw, np.float32, v['width'] * v['count'], v['offset']).reshape(-1, v['width']) for k, v in m['arrays'].items()}
        W = np.array(m['matrixWorld'], np.float64).reshape(4, 4).T
        self.P = (a['position'] @ W[:3, :3].T + W[:3, 3]) * SCALE
        self.N = unit(a['normal'] @ W[:3, :3].T)
        self.uv = a['uv'] * (1.0, -1.0) + (0.0, 1.0)  # origin at the top left
        self.shapes = {k: a['shape:' + k] @ W[:3, :3].T * SCALE for k in m['shapes']}
        self.names = [b['name'] for b in m['bones']]
        self.parents = [b['parent'] for b in m['bones']]
        self.world = np.array([np.array(b['world']).reshape(4, 4).T for b in m['bones']])
        self.world[:, :3, 3] *= SCALE
        self.joints = np.array(m['joints'])[a['skinIndex'].astype(int)]
        self.weights = a['skinWeight'].astype(np.float64)
        self.material = np.zeros(len(self.P), int)
        for g in m['groups']:
            self.material[g['start'] : g['start'] + g['count']] = g['materialIndex']
        self.materials = [n.split('_')[1] for n in m['materials']]

    def part(self, material):
        return self.material == self.materials.index(material)


class Mesh:
    """Indexed triangle mesh with any number of per-vertex arrays."""

    def __init__(self, tri, **data):
        self.tri, self.data = np.asarray(tri), data

    def __getitem__(self, key):
        return self.data[key]

    @classmethod
    def weld(cls, **data):
        key = np.c_[np.round(data['P'] * 2e4), np.round(data['uv'] * 8192)].astype(np.int64)
        _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inverse = inverse.reshape(-1)
        out = {k: v[first] for k, v in data.items()}
        N = np.stack([np.bincount(inverse, data['N'][:, c], len(first)) for c in range(3)], 1)
        out['N'] = unit(N)
        tri = inverse.reshape(-1, 3)
        ok = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
        return cls(tri[ok], **out)

    def places(self, P=None):
        """Index of the distinct position each vertex sits at (UV seams split)."""
        _, inverse = np.unique(np.round((self.data['P'] if P is None else P) * 2e4).astype(np.int64), axis=0, return_inverse=True)
        return inverse.reshape(-1)

    def smooth_normals(self, places=None):
        w = self.places() if places is None else places
        P = self.data['P']
        a, b, c = (P[self.tri[:, i]] for i in range(3))
        f = np.cross(b - a, c - a)
        acc = np.zeros((w.max() + 1, 3))
        for i in range(3):
            np.add.at(acc, w[self.tri[:, i]], f)
        return unit(acc)[w]

    def compact(self):
        used, inverse = np.unique(self.tri, return_inverse=True)
        self.tri = inverse.reshape(-1, 3)
        self.data = {k: v[used] for k, v in self.data.items()}
        return self

    def pick(self, faces):
        return Mesh(self.tri[faces], **self.data).compact()

    def islands(self):
        """Which connected piece of the texture layout each triangle is on."""
        root = np.arange(len(self.data['P']))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i

        for a, b, c in self.tri:
            r = find(a)
            root[find(b)] = r
            root[find(c)] = r
        return np.array([find(i) for i in self.tri[:, 0]])

    def subdivide(self, sharp=False):
        """One 4:1 split; new points bulge along a cubic through the normals,
        so round shapes gain a round silhouette without moving old points."""
        n = len(self.data['P'])
        S = self.smooth_normals()
        e = np.sort(np.concatenate([self.tri[:, [0, 1]], self.tri[:, [1, 2]], self.tri[:, [2, 0]]]), 1)
        edges, inverse = np.unique(e, axis=0, return_inverse=True)
        i, j = edges.T
        P = self.data['P']
        d = P[j] - P[i]
        mid = (P[i] + P[j]) / 2
        w1, w2 = (d * S[i]).sum(1, keepdims=True), (-d * S[j]).sum(1, keepdims=True)
        # Sharp folds (cuffs, collar edge) keep straight edges.
        soft = smoothstep(0.35, 0.75, (S[i] * S[j]).sum(1))[:, None]
        new = {k: (v[i] + v[j]) / 2 for k, v in self.data.items()}
        new['P'] = mid - (w1 * S[i] + w2 * S[j]) / 8 * soft * (not sharp)
        new['N'] = unit(new['N'])
        m = inverse.reshape(3, -1).T + n
        a, b, c = self.tri.T
        ab, bc, ca = m.T
        self.tri = np.concatenate([np.c_[a, ab, ca], np.c_[ab, b, bc], np.c_[ca, bc, c], np.c_[ab, bc, ca]])
        self.data = {k: np.concatenate([v, new[k]]) for k, v in self.data.items()}
        return self


def join(*meshes):
    """One mesh out of several with the same arrays."""
    at = np.cumsum([0] + [len(m['P']) for m in meshes])
    keys = set.intersection(*(set(m.data) for m in meshes))
    return Mesh(np.concatenate([m.tri + o for m, o in zip(meshes, at)]), **{k: np.concatenate([m[k] for m in meshes]) for k in keys})


class Portrait:
    """The model he has to look like, as a dictionary of parts. A part has
    points P, triangles tri and, where the model has them, N, uv and colour;
    `map` and `bump` are the numbers of its pictures."""

    def __init__(self, path):
        raw = open(path, 'rb').read()
        size = struct.unpack('<I', raw[12:16])[0]
        self.doc = json.loads(raw[20 : 20 + size])
        self.bin = raw[28 + size :]
        self.parts = {}
        for i in self.doc['scenes'][self.doc.get('scene', 0)]['nodes']:
            self._walk(i, np.eye(4))

    def _array(self, i):
        a = self.doc['accessors'][i]
        v = self.doc['bufferViews'][a['bufferView']]
        kind = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']]
        width = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]
        assert v.get('byteStride', 0) in (0, width * np.dtype(kind).itemsize)
        r = np.frombuffer(self.bin, kind, width * a['count'], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, width)
        return r / np.iinfo(kind).max if a.get('normalized') else r

    def _walk(self, i, M):
        node = self.doc['nodes'][i]
        if 'matrix' in node:
            L = np.array(node['matrix'], float).reshape(4, 4).T
        else:
            x, y, z, w = node.get('rotation', (0, 0, 0, 1))
            L = np.eye(4)
            L[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * node.get('scale', (1, 1, 1))
            L[:3, 3] = node.get('translation', (0, 0, 0))
        M = M @ L
        if 'mesh' in node:
            p = self.doc['meshes'][node['mesh']]['primitives'][0]
            at = p['attributes']
            m = self.doc['materials'][p['material']]
            picture = lambda t: self.doc['textures'][t['index']]['source'] if t else None  # noqa: E731
            part = dict(P=self._array(at['POSITION']) @ M[:3, :3].T + M[:3, 3], tri=self._array(p['indices']).reshape(-1, 3).astype(np.int64))
            part['N'] = unit(self._array(at['NORMAL']) @ np.linalg.inv(M[:3, :3]))
            if 'TEXCOORD_0' in at:
                part['uv'] = self._array(at['TEXCOORD_0']).astype(float)
            if 'COLOR_0' in at:
                part['colour'] = self._array(at['COLOR_0'])[:, :3].astype(float)
            part['map'], part['bump'] = picture(m.get('pbrMetallicRoughness', {}).get('baseColorTexture')), picture(m.get('normalTexture'))
            self.parts[node['name']] = part
        for c in node.get('children', []):
            self._walk(c, M)

    def __getitem__(self, name):
        return self.parts[name]

    def picture(self, i, mode='RGB'):
        from PIL import Image

        v = self.doc['bufferViews'][self.doc['images'][i]['bufferView']]
        at = v.get('byteOffset', 0)
        return np.asarray(Image.open(io.BytesIO(self.bin[at : at + v['byteLength']])).convert(mode), np.float32) / 255


def sample(picture, uv):
    """Bilinear lookup, uv from the top left corner."""
    h, w = picture.shape[:2]
    x, y = np.clip(uv[..., 0] * w - 0.5, 0, w - 1.001), np.clip(uv[..., 1] * h - 0.5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    a, b = (x - i)[..., None], (y - j)[..., None]
    p = picture if picture.ndim == 3 else picture[..., None]
    return (p[j, i] * (1 - a) + p[j, i + 1] * a) * (1 - b) + (p[j + 1, i] * (1 - a) + p[j + 1, i + 1] * a) * b


def picture_file(path, mode='RGB'):
    from PIL import Image

    assert os.path.exists(path), path
    return np.asarray(Image.open(path).convert(mode), np.float32) / 255
