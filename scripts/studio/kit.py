"""Modelling kit for the studio: small helpers that build meshes in the site's
own coordinates (metres, Y up, camera looking toward -Z) and convert to
Blender's Z-up space on the way out."""
import math
import os
from contextlib import contextmanager

import bpy  # must load first: it provides bmesh and mathutils
import bmesh
from mathutils import Matrix, Vector

T2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
TAU = math.tau

STACK = [Matrix()]  # current assembly transform
PART = [None]  # current moving part, exported as its own node
PIVOTS = {}
MATS = {}  # name -> parameters, shared with the web runtime
TEXROOT = ['']


def lin(hexcolor):
    h = hexcolor.lstrip('#')
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def xf(loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    r = Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[2], 4, 'Z')
    return Matrix.Translation(loc) @ r @ Matrix.Diagonal((*s, 1))


@contextmanager
def at(loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    STACK.append(STACK[-1] @ xf(loc, rot, scale))
    yield
    STACK.pop()


@contextmanager
def part(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Everything built inside keeps its own pivot so the site can animate it."""
    STACK.append(STACK[-1] @ xf(loc, rot))
    PART.append(name)
    PIVOTS[name] = STACK[-1].copy()
    yield
    PART.pop()
    STACK.pop()


# ---------------------------------------------------------------- materials
def define(name, color='#808080', rough=0.6, metal=0.0, tex=None, size=1.0, nrm=0.6, emit=0.0, sheen=0.0, coat=0.0, lm='vtx', spec=0.5, **extra):
    MATS[name] = dict(color=color, rough=rough, metal=metal, tex=tex, size=size, nrm=nrm, emit=emit, sheen=sheen, coat=coat, lm=lm, spec=spec, **extra)


def _image(path, data=False):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return img


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    p = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    col = (*lin(p['color']), 1)
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = p['rough']
    b.inputs['Metallic'].default_value = p['metal']
    b.inputs['Specular IOR Level'].default_value = p['spec']
    if p['sheen']:
        b.inputs['Sheen Weight'].default_value = p['sheen']
    if p['coat']:
        b.inputs['Coat Weight'].default_value = p['coat']
    if p['emit']:
        b.inputs['Emission Color'].default_value = col
        b.inputs['Emission Strength'].default_value = p['emit']
    if p.get('art'):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = _image(os.path.join(TEXROOT[0], '..', 'art', p['art'] + '.png'))
        nt.links.new(t.outputs[0], b.inputs['Base Color'])
        if p['emit']:
            nt.links.new(t.outputs[0], b.inputs['Emission Color'])
    if p['tex']:
        d = os.path.join(TEXROOT[0], p['tex'])
        uv = nt.nodes.new('ShaderNodeUVMap')
        uv.uv_map = 'UVMap'
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / p['size'], 1 / p['size'], 1)
        nt.links.new(uv.outputs[0], mp.inputs[0])

        def tex(file, data):
            f = next((os.path.join(d, file + e) for e in ('.jpg', '.png') if os.path.exists(os.path.join(d, file + e))), None)
            if not f:
                return None
            n = nt.nodes.new('ShaderNodeTexImage')
            n.image = _image(f, data)
            nt.links.new(mp.outputs[0], n.inputs[0])
            return n

        if p.get('albedo', True):
            t = tex('Diffuse', False)
            mix = nt.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1
            mix.inputs[7].default_value = col
            nt.links.new(t.outputs[0], mix.inputs[6])
            nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        r = tex('Rough', True)
        if r and p.get('roughtex', True):
            mul = nt.nodes.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = p['rough'] * 2
            nt.links.new(r.outputs[0], mul.inputs[0])
            nt.links.new(mul.outputs[0], b.inputs['Roughness'])
        n = tex('nor_gl', True)
        if n:
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nm.inputs['Strength'].default_value = p['nrm']
            nm.uv_map = 'UVMap'
            nt.links.new(n.outputs[0], nm.inputs['Color'])
            nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


# ------------------------------------------------------------------ emitters
def _boxuv(bm, grain=None):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            u = (c.z, c.y) if a == 0 else (c.x, c.z) if a == 1 else (c.x, c.y)
            if grain == 'y':
                u = (u[1], u[0])
            l[uv].uv = u


def emit(bm, name, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, bevel=0, seg=2, uv=None, grain=None, sharp=38, lm=None, weighted=True, tag=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if uv != 'keep' else None
    if bevel:
        bm.normal_update()
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28)]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    bm.normal_update()
    if uv is None:
        _boxuv(bm, grain)
    elif callable(uv):
        layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for l in f.loops:
                l[layer].uv = uv(l.vert.co)
    bm.transform(STACK[-1] @ xf(loc, rot, scale))
    if (STACK[-1] @ xf(loc, rot, scale)).determinant() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.transform(T2B)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if me.uv_layers:
        me.uv_layers[0].name = 'UVMap'
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material(mat))
    ob['part'] = PART[-1] or ''
    ob['lm'] = lm or MATS[mat]['lm']
    ob['mat'] = mat
    ob['tag'] = tag or ''
    if weighted:
        w = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
        w.keep_sharp = True
        w.weight = 60
    return ob


def raw(name, verts, faces, mat, uvs=None, both=False, **kw):
    if both:  # paper-thin pieces seen from either side
        n = len(verts)
        verts, uvs = list(verts) * 2, list(uvs) * 2 if uvs else uvs
        faces = list(faces) + [tuple(i + n for i in f[::-1]) for f in faces]
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    layer = bm.loops.layers.uv.verify()
    for f in faces:
        try:
            face = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        if uvs:
            for l, i in zip(face.loops, f):
                l[layer].uv = uvs[i]
    return emit(bm, name, mat, uv='keep' if uvs else kw.pop('uv', None), **kw)


def box(name, size, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.003, seg=2, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    return emit(bm, name, mat, loc, rot, bevel=min(bevel, min(size) * 0.49), seg=seg, **kw)


def prism(name, outline, depth, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.002, seg=2, **kw):
    """2D outline (x, y), extruded along z and centred."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y, depth / 2)) for x, y in outline]
    b = [bm.verts.new((x, y, -depth / 2)) for x, y in outline]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    return emit(bm, name, mat, loc, rot, bevel=bevel, seg=seg, **kw)


def rrect(w, h, r, n=6):
    """Rounded rectangle outline."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 1), (-w / 2 + r, -h / 2 + r, 2), (w / 2 - r, -h / 2 + r, 3)):
        for i in range(n + 1):
            a = (a0 + i / n) * math.pi / 2
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, w, d, h, r, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.002, **kw):
    """Rounded-corner slab lying flat: w along x, d along z, h thick."""
    with at(loc, rot):
        return prism(name, rrect(w, d, r, kw.pop('n', 6)), h, mat, rot=(-math.pi / 2, 0, 0), bevel=bevel, **kw)


def ngon(n, r, a0=0.0):
    return [(r * math.cos(a0 + i / n * TAU), r * math.sin(a0 + i / n * TAU)) for i in range(n)]


def cyl(name, r, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=32, bevel=0.0015, r2=None, **kw):
    r2 = r if r2 is None else r2
    b = min(bevel, h * 0.45, r * 0.45)
    prof = [(0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (r2 - b, h / 2), (0, h / 2)] if b else [(0, -h / 2), (r, -h / 2), (r2, h / 2), (0, h / 2)]
    return lathe(name, prof, mat, loc, rot, seg=seg, **kw)


def lathe(name, prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), seg=40, arc=TAU, **kw):
    """Revolve (radius, y) points around the y axis."""
    verts, faces, uvs, ring = [], [], [], []
    full = abs(arc - TAU) < 1e-6
    cols = seg if full else seg + 1
    L = [0]
    for a, b in zip(prof, prof[1:]):
        L.append(L[-1] + math.dist(a, b))
    rm = max(p[0] for p in prof)
    for k, (r, y) in enumerate(prof):
        if r < 1e-7:
            ring.append([len(verts)])
            verts.append((0, y, 0))
            uvs.append((0, L[k]))
        else:
            idx = []
            for i in range(cols):
                a = i / seg * arc
                idx.append(len(verts))
                verts.append((r * math.cos(a), y, -r * math.sin(a)))
                uvs.append((a * rm, L[k]))
            ring.append(idx)
    for k in range(len(prof) - 1):
        a, b = ring[k], ring[k + 1]
        for i in range(seg):
            j = (i + 1) % cols if full else i + 1
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                faces.append((a[0], b[j], b[i]))
            elif len(b) == 1:
                faces.append((a[i], a[j], b[0]))
            else:
                faces.append((a[i], a[j], b[j], b[i]))
    # A profile drawn from the top down would come out inside-out.
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(prof, prof[1:])) < 0:
        faces = [f[::-1] for f in faces]
    return raw(name, verts, faces, mat, uvs, loc=loc, rot=rot, weighted=False, **kw)


def spline(pts, n=10, closed=False):
    p = [Vector(q) for q in pts]
    if len(p) == 2:
        return p
    out, m = [], len(p)
    for i in range(m if closed else m - 1):
        g = (lambda k: p[k % m]) if closed else (lambda k: p[max(0, min(m - 1, k))])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for s in range(n):
            t = s / n
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    if not closed:
        out.append(p[-1])
    return out


def tube(name, pts, r, mat, seg=8, n=10, closed=False, smooth=True, caps=True, loc=(0, 0, 0), rot=(0, 0, 0), flat=1.0, **kw):
    """Sweep a circle (or ellipse, via `flat`) along a smooth path."""
    path = spline(pts, n, closed) if smooth else [Vector(p) for p in pts]
    m = len(path)
    rad = r if callable(r) else (lambda t: r)
    tan = [(path[(i + 1) % m if closed else min(i + 1, m - 1)] - path[(i - 1) % m if closed else max(i - 1, 0)]).normalized() for i in range(m)]
    up = Vector((0, 1, 0)) if abs(tan[0].y) < 0.9 else Vector((1, 0, 0))
    u = tan[0].cross(up).normalized()
    verts, uvs, faces, L = [], [], [], 0
    for i in range(m):
        if i:
            u = (u - tan[i] * u.dot(tan[i])).normalized()
            L += (path[i] - path[i - 1]).length
        w = tan[i].cross(u)
        rr = rad(i / max(1, m - 1))
        for k in range(seg):
            a = k / seg * TAU
            verts.append(path[i] + (u * math.cos(a) + w * math.sin(a) * flat) * rr)
            uvs.append((L, a * rr))
    for i in range(m if closed else m - 1):
        for k in range(seg):
            a, b = i * seg, ((i + 1) % m) * seg
            faces.append((a + k, a + (k + 1) % seg, b + (k + 1) % seg, b + k))
    if caps and not closed:
        faces += [tuple(range(seg))[::-1], tuple((m - 1) * seg + k for k in range(seg))]
    return raw(name, [tuple(v) for v in verts], faces, mat, uvs, loc=loc, rot=rot, weighted=False, **kw)


def grid(name, fn, nu, nv, mat, uv=None, toward=None, **kw):
    """Parametric surface: fn(u, v) -> point, u and v in 0..1. `toward` is the
    direction its outside should face; 'both' makes it two-sided."""
    verts = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    uvs = [uv(i / nu, j / nv) if uv else (i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    q = nu + 1
    faces = [(j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i) for j in range(nv) for i in range(nu)]
    if toward == 'both':
        n = len(verts)
        verts, uvs = verts * 2, uvs * 2
        faces += [tuple(i + n for i in f[::-1]) for f in faces]
    elif toward:
        P = [Vector(v) for v in verts]
        if sum(((P[f[1]] - P[f[0]]).cross(P[f[3]] - P[f[0]])).dot(Vector(toward)) for f in faces) < 0:
            faces = [f[::-1] for f in faces]
    return raw(name, verts, faces, mat, uvs, weighted=False, sharp=kw.pop('sharp', 180), **kw)


def soft(name, size, mat, loc=(0, 0, 0), rot=(0, 0, 0), power=4.0, cuts=8, fn=None, **kw):
    """Upholstered pad: a cube pushed onto a superellipsoid; fn reshapes it."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        c = v.co
        k = (abs(c.x) ** power + abs(c.y) ** power + abs(c.z) ** power) ** (1 / power)
        c /= k
        c.x, c.y, c.z = c.x * size[0] / 2, c.y * size[1] / 2, c.z * size[2] / 2
        if fn:
            v.co = Vector(fn(c.x, c.y, c.z))
    return emit(bm, name, mat, loc, rot, sharp=180, weighted=False, **kw)


def text(name, body, size, mat, font=None, depth=0.001, loc=(0, 0, 0), rot=(0, 0, 0), align='CENTER', res=2, bend=None, **kw):
    """Letters as geometry; bend(x, y) -> point lays them onto a curved surface."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = body, size, depth, align, 'CENTER'
    cu.resolution_u = res
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    if bend:
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
        for v in bm.verts:
            v.co = Vector(bend(v.co.x, v.co.y))
        kw['uv'] = 'keep'  # and with it the side the letters face
    return emit(bm, name, mat, loc, rot, weighted=False, **kw)


def loft(name, rings, mat, caps=True, closed=True, **kw):
    """Skin a list of equal-length point rings."""
    n = len(rings[0])
    verts = [tuple(p) for r in rings for p in r]
    faces, uvs, L = [], [], 0
    for k, r in enumerate(rings):
        if k:
            L += sum(math.dist(p, q) for p, q in zip(r, rings[k - 1])) / n
        c = 0
        for i, p in enumerate(r):
            if i:
                c += math.dist(p, r[i - 1])
            uvs.append((c, L))
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    if caps:
        faces += [tuple(range(n))[::-1], tuple((len(rings) - 1) * n + i for i in range(n))]
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    layer = bm.loops.layers.uv.verify()
    for f in faces:
        try:
            face = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        for l, i in zip(face.loops, f):
            l[layer].uv = uvs[i]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return emit(bm, name, mat, uv='keep', weighted=kw.pop('weighted', False), sharp=kw.pop('sharp', 50), **kw)


def sellipse(a, b, p, n, a0=0.0):
    """Superellipse outline; p = 2 is an ellipse, larger is boxier."""
    out = []
    for i in range(n):
        t = a0 + i / n * TAU
        c, s = math.cos(t), math.sin(t)
        out.append((a * math.copysign(abs(c) ** (2 / p), c), b * math.copysign(abs(s) ** (2 / p), s)))
    return out
