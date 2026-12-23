"""Path-traces the site's logo: a machined metal key cap whose S, text cursor
and less-than sign are cut right through and lit from inside.

  python logo.py out/ [--size 512] [--samples 192]

Writes on.png (all lit), off.png (the cursor dark, for the blink) and idle.png
(no light at all), each with a transparent ground.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio'))
import bpy  # noqa: E402  must load before bmesh
import bmesh  # noqa: E402
from kit import lin  # noqa: E402
from shapes import mark  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--size', type=int, default=512)
ap.add_argument('--samples', type=int, default=192)
ap.add_argument('--only', default='')
ap.add_argument('--cap', default='#66729f')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


def metal(name, color, rough, metallic=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.08
    return m


def glow(name, color, strength):
    m = metal(name, color, 0.35, 0.0)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*lin(color), 1)
    b.inputs['Emission Strength'].default_value = strength
    return m


def ring(size, radius, z, n=14, dish=0.0):
    """A rounded square, with its edge drawn in by a shallow dish if asked."""
    h, pts = size / 2 - radius, []
    for q, (cx, cy) in enumerate(((h, h), (-h, h), (-h, -h), (h, -h))):
        for i in range(n + 1):
            t = math.pi / 2 * (q + i / n)
            pts.append((cx + radius * math.cos(t), cy + radius * math.sin(t), z))
    return pts


def loft(name, rings, mat, close=(False, True)):
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rows[0])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    if close[0]:
        bm.faces.new(rows[0][::-1])
    if close[1]:
        bm.faces.new(rows[-1])
    return put(name, bm, mat)


def put(name, bm, mat, smooth=40):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    for m in mat if isinstance(mat, (list, tuple)) else [mat]:
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(smooth))
    return o


def prism(name, outline, z0, z1, mat, grow=0.0):
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in outline])
    if grow:
        bmesh.ops.inset_region(bm, faces=[f], thickness=-grow, use_even_offset=True)
    r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    return put(name, bm, mat, 0)


CAP = metal('cap', a.cap, 0.36, coat=0.25)
EDGE = metal('edge', '#c9d2ee', 0.16)
WALL = metal('wall', '#8f9bbd', 0.3)
WHITE = glow('white', '#f2f6ff', 1)
RED = glow('red', '#ff2440', 1)
SKIRT = glow('skirt', '#ff2440', 1)

TOP = 0.36  # height of the cap, one unit wide at its foot
# side, polished chamfer, top: three rings of metal
loft('side', [ring(1.0, 0.17, 0.0), ring(0.995, 0.17, 0.03), ring(0.95, 0.175, 0.17), ring(0.9, 0.18, TOP - 0.03)], CAP, (False, False))
loft('chamfer', [ring(0.9, 0.18, TOP - 0.03), ring(0.89, 0.176, TOP - 0.01), ring(0.868, 0.168, TOP + 0.003), ring(0.852, 0.162, TOP + 0.004)], EDGE, (False, False))
top = prism('top', [p[:2] for p in ring(0.852, 0.162, 0)], TOP - 0.10, TOP + 0.004, [CAP, WALL])
pieces = mark(0.445)
for key, outline in pieces.items():
    cut = prism('cut-' + key, outline, TOP - 0.2, TOP + 0.2, WALL)
    m = top.modifiers.new(key, 'BOOLEAN')
    m.object, m.operation, m.solver = cut, 'DIFFERENCE', 'EXACT'
    cut.hide_render = True
    # polished lip around each opening, then the light, set 0.035 deep
    prism('lamp-' + key, outline, TOP - 0.09, TOP - 0.03, RED if key == 'cursor' else WHITE)
bev = top.modifiers.new('lip', 'BEVEL')
bev.width, bev.segments, bev.limit_method, bev.angle_limit, bev.material = 0.007, 3, 'ANGLE', math.radians(50), 0
# the light that leaks out below the skirt of the cap
loft('skirt', [ring(0.93, 0.16, -0.035), ring(0.93, 0.16, 0.0)], SKIRT, (False, False))


def lamp(name, loc, size, power, color, aim=(0, 0, 0.3)):
    d = bpy.data.lights.new(name, 'AREA')
    d.shape, d.size, d.size_y, d.energy, d.color = 'RECTANGLE', *size, power, lin(color)
    o = bpy.data.objects.new(name, d)
    S.collection.objects.link(o)
    from mathutils import Vector

    o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


lamp('key', (-1.5, 1.7, 2.2), (2.2, 0.8), 46, '#eef2ff')
lamp('strip', (2.3, 0.5, 1.4), (0.3, 2.6), 30, '#7cc4ff')
lamp('front', (0, -2.7, 0.9), (2.8, 0.5), 60, '#c3d0ff')
lamp('floor', (0.5, -1.9, -0.5), (2.6, 0.3), 17, '#ff4058')
W = bpy.data.worlds.new('w')
S.world = W
W.use_nodes = True
W.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.016, 0.04, 1)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
S.collection.objects.link(cam)
S.camera = cam
el, dist = math.radians(66), 4.6
cam.location = (0, -dist * math.cos(el), 0.2 + dist * math.sin(el))
from mathutils import Vector  # noqa: E402

cam.rotation_euler = (Vector((0, 0, 0.2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens, cam.data.sensor_width = 146, 36

S.render.engine = 'CYCLES'
S.cycles.samples, S.cycles.use_denoising = a.samples, True
S.cycles.max_bounces = 8
S.render.film_transparent = True
S.render.resolution_x = S.render.resolution_y = a.size
S.render.image_settings.color_mode = 'RGBA'
S.view_settings.view_transform = 'Standard'
S.view_settings.exposure = 0

level = lambda m, v: setattr(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', v)  # noqa: E731
for name, white, red, skirt in (('on', 1.25, 1.5, 3), ('off', 1.25, 0.06, 3), ('idle', 0.05, 0.03, 0)):
    if a.only and name not in a.only.split(','):
        continue
    level(WHITE, white), level(RED, red), level(SKIRT, skirt)
    S.render.filepath = os.path.abspath(os.path.join(a.out, name + '.png'))
    bpy.ops.render.render(write_still=True)
