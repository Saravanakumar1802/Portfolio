"""Builds the hero's illuminated sign: the name as channel letters, the way
sign makers build them. Deep metal cans, a rounded trim, an acrylic face set
back behind it, all on two rails that hang from wires.

  python sign.py <syne.woff2> <out.raw.glb> <light.webp> [--text "Saravana Kumar"]

Units are em, so the site can scale the sign to its headline: x = 0 is the left
edge, y = 0 the first baseline, each word one line lower (LINE). _PART holds the
letter's number and what a vertex belongs to: 0 can or rail, 1 trim, 2 face.
"""
import argparse
import io
import json
import math
import struct

import bpy  # must load before bmesh
import bmesh
import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib.instancer import instantiateVariableFont
from mathutils.geometry import tessellate_polygon
from PIL import Image, ImageDraw, ImageFilter

LINE = 1.01  # see the headline in Hero.jsx
TRACK = -0.005
DEPTH, ROUND, TRIM, SET_BACK = 0.15, 0.011, 0.012, 0.012

ap = argparse.ArgumentParser()
ap.add_argument('font')
ap.add_argument('out')
ap.add_argument('light')
ap.add_argument('--text', default='Saravana Kumar')
a = ap.parse_args()

font = instantiateVariableFont(TTFont(a.font), {'wght': 700})
# The glyphs are drawn as overlapping strokes; a can has one outline. (Needs the
# skia-pathops package.)
removeOverlaps(font, [font.getBestCmap()[ord(c)] for c in set(a.text) if c != ' '])
EM = font['head'].unitsPerEm
glyphs, cmap = font.getGlyphSet(), font.getBestCmap()


class Outline(BasePen):
    """Glyph outlines as closed polygons."""

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.loops = []

    def _moveTo(self, p):
        self.loops.append([p])

    def _lineTo(self, p):
        self.loops[-1].append(p)

    def _curveToOne(self, b, c, d):
        p = self.loops[-1][-1]
        n = max(3, min(10, int(math.dist(p, d) / EM * 38)))
        for i in range(1, n + 1):
            t = i / n
            s = 1 - t
            self.loops[-1].append(tuple(s**3 * p[k] + 3 * s * s * t * b[k] + 3 * s * t * t * c[k] + t**3 * d[k] for k in (0, 1)))


def clean(loop):
    out = [p for i, p in enumerate(loop) if math.dist(p, loop[i - 1]) > 0.5]
    return [(x / EM, y / EM) for x, y in out]


letters = []  # word, x, loops
width = 0
for w, word in enumerate(a.text.split()):
    x = 0
    for c in word:
        name = cmap[ord(c)]
        pen = Outline(glyphs)
        glyphs[name].draw(pen)
        letters.append((w, x, [clean(l) for l in pen.loops]))
        x += glyphs[name].width / EM + TRACK
    width = max(width, x)
words = a.text.count(' ') + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
P, N, PART, T = [], [], [], []


def add(me, part, kinds=None):
    """Appends a mesh with its own corner normals."""
    me.calc_loop_triangles()
    base = len(P)
    seen = {}
    for t in me.loop_triangles:
        kind = kinds[t.polygon_index] if kinds is not None else 0
        for l in t.loops:
            v = me.loops[l].vertex_index
            n = tuple(round(k, 3) for k in me.corner_normals[l].vector)
            key = (v, n, kind)
            if key not in seen:
                seen[key] = len(P)
                P.append(tuple(me.vertices[v].co)), N.append(n), PART.append((part, kind))
            T.append(seen[key])
    return base


def inward(loop, side):
    """How each corner of an outline moves per unit of inset; sharp corners are
    kept from running away."""
    p = np.array(loop)
    d = np.roll(p, -1, 0) - p
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1) * side
    both = n + np.roll(n, 1, 0)
    return both / np.maximum(0.45, (both * both).sum(1) / 2)[:, None]


# The section of a can from its back to the wall behind the trim: how far in
# from the outline, how high.
TOP = DEPTH / 2
SECTION = [(0, -TOP), (0, TOP - ROUND)]
SECTION += [(ROUND * (1 - math.cos(t)), TOP - ROUND * (1 - math.sin(t))) for t in (math.pi / 6, math.pi / 3, math.pi / 2)]
SECTION += [(ROUND + TRIM, TOP), (ROUND + TRIM, TOP - SET_BACK)]

for i, (w, x, loops) in enumerate(letters):
    area = lambda l: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(l, l[1:] + l[:1])) / 2  # noqa: E731
    side = math.copysign(1, area(max(loops, key=lambda l: abs(area(l)))))  # which side the metal is on
    bm = bmesh.new()
    kinds, floor = [], []
    for loop in loops:
        move, at = inward(loop, side), np.array(loop) + (x, -w * LINE)
        rings = [[bm.verts.new((*(at[k] + move[k] * inset), z)) for k in range(len(loop))] for inset, z in SECTION]
        for level, (r0, r1) in enumerate(zip(rings, rings[1:])):
            for k in range(len(loop)):
                j = (k + 1) % len(loop)
                face = (r0[k], r0[j], r1[j], r1[k])
                bm.faces.new(face if side > 0 else face[::-1])
                kinds.append(1 if level else 0)
        floor.append(rings[-1])
    corners = [v for ring in floor for v in ring]
    for tri in tessellate_polygon([[v.co for v in ring] for ring in floor]):
        face = [corners[k] for k in tri]
        up = (face[1].co - face[0].co).cross(face[2].co - face[0].co).z
        if abs(up) < 1e-10:
            continue
        bm.faces.new(face if up > 0 else face[::-1])
        kinds.append(2)
    me = bpy.data.meshes.new(f'l{i}')
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(35))
    add(me, i, kinds)


def tube(p0, p1, r, part, n=8):
    """A straight rod between two points."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (0, 1, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    base = len(P)
    for p in (p0, p1):
        for k in range(n):
            t = math.tau * k / n
            q = u * math.cos(t) + v * math.sin(t)
            P.append(tuple(p + q * r)), N.append(tuple(q)), PART.append((part, 0))
    for k in range(n):
        j = (k + 1) % n
        T.extend((base + k, base + j, base + n + k, base + j, base + n + j, base + n + k))


FRAME = 255  # what does not swing
ends = [max(x + max(p[0] for l in loops for p in l) for ww, x, loops in letters if ww == w) for w in range(words)]
back = -DEPTH / 2 - 0.03
rails = [0.13, 0.43]
for w in range(words):
    for y in rails:
        tube((0.02, y - w * LINE, back), (ends[w] - 0.02, y - w * LINE, back), 0.017, FRAME)
for x in (1.95, min(ends) - 0.4):
    tube((x, rails[0] - (words - 1) * LINE, back), (x, 9, back), 0.0075, FRAME, 6)

# ------------------------------------------------------------- light on paper
# r: how brightly an acrylic face glows, dimmer towards its walls.
# g: light in the air close to the letters. b: the wide glow around them.
PAD, SCALE = 0.6, 100
x0, x1, y0, y1 = -PAD, max(ends) + PAD, -(words - 1) * LINE - 0.25 - PAD, 0.75 + PAD
size = (round((x1 - x0) * SCALE), round((y1 - y0) * SCALE))
big = Image.new('L', (size[0] * 4, size[1] * 4))
for w, x, loops in letters:
    layer = np.zeros((big.height, big.width), bool)
    for loop in loops:
        one = Image.new('1', big.size)
        ImageDraw.Draw(one).polygon([((px + x - x0) * SCALE * 4, (y1 - py + w * LINE) * SCALE * 4) for px, py in loop], fill=1)
        layer ^= np.asarray(one)
    big = Image.fromarray(np.maximum(np.asarray(big), layer * np.uint8(255)))


def soft(em, gain=1.0):
    im = big.filter(ImageFilter.GaussianBlur(em * SCALE * 4)).resize(size, Image.LANCZOS)
    return Image.fromarray(np.clip(np.asarray(im, float) * gain, 0, 255).astype(np.uint8))


Image.merge('RGB', (soft(0.035), soft(0.07), soft(0.24, 1.5))).save(a.light, quality=82, method=6)

# ------------------------------------------------------------------ write glb
P, N, PART, T = np.array(P, np.float32), np.array(N, np.float32), np.array([(p, k, 0, 0) for p, k in PART], np.uint8), np.array(T, np.uint32)
N /= np.maximum(1e-6, np.linalg.norm(N, axis=1))[:, None]
chunks, views, accessors = io.BytesIO(), [], []
for data, kind, comp, target in ((P, 'VEC3', 5126, 34962), (N, 'VEC3', 5126, 34962), (PART, 'VEC4', 5121, 34962), (T, 'SCALAR', 5125, 34963)):
    views.append(dict(buffer=0, byteOffset=chunks.tell(), byteLength=data.nbytes, target=target))
    acc = dict(bufferView=len(views) - 1, componentType=comp, count=len(data), type=kind)
    if data is P:
        acc.update(min=P.min(0).tolist(), max=P.max(0).tolist())
    accessors.append(acc)
    chunks.write(data.tobytes())
names = [dict(letters=len(letters), first=[next(i for i, l in enumerate(letters) if l[0] == w) for w in range(words)], box=[x0, x1, y0, y1], centres=[round(x + float(np.mean([min(p[0] for l in g for p in l), max(p[0] for l in g for p in l)])), 4) for _, x, g in letters], hinge=rails[1], back=back, line=LINE, width=max(ends))]
doc = dict(
    asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name='sign', extras=names[0])],
    meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, _PART=2), indices=3)])],
    accessors=accessors, bufferViews=views, buffers=[dict(byteLength=chunks.tell())],
)
head = json.dumps(doc).encode()
head += b' ' * (-len(head) % 4)
body = chunks.getvalue() + b'\0' * (-chunks.tell() % 4)
with open(a.out, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(head) + 8 + len(body)))
    f.write(struct.pack('<II', len(head), 0x4E4F534A) + head)
    f.write(struct.pack('<II', len(body), 0x004E4942) + body)
assert np.abs(P[:, 0]).max() < 9.1 and np.abs(P[:, 1]).max() < 9.1, 'a corner ran away'
print('sign', len(T) // 3, 'triangles,', len(P), 'vertices,', names[0])
