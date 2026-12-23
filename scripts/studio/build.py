"""Assemble the studio in Blender and save it as a .blend for previews,
baking and export.

  python build.py --assets <dir> --city city.png --out studio.blend
"""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import kit  # noqa: E402
from kit import T2B, at, lin  # noqa: E402
import shell  # noqa: E402
import desk  # noqa: E402
import tower  # noqa: E402
import chair  # noqa: E402
import playstation  # noqa: E402

LAMP_HEAD = dict(pos=(0.178, 1.42, -1.311), target=(0.42, 0.76, -1.22))


def light(name, group, kind, loc, target, watts, color, size=0.1, size_y=None, spread=None, angle=None, blend=0.5):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = watts, lin(color) if isinstance(color, str) else color
    if kind == 'AREA':
        d.shape = 'RECTANGLE'
        d.size, d.size_y = size, size_y or size
        if spread:
            d.spread = math.radians(spread)
    else:
        d.shadow_soft_size = size
    if kind == 'SPOT':
        d.spot_size, d.spot_blend = math.radians(angle), blend
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    a, b = T2B @ kit.Vector(loc), T2B @ kit.Vector(target)
    o.location = a
    o.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    o['group'] = group
    o['watts'] = watts
    o.visible_camera = False
    return o


def lights():
    w = shell.WIN
    cx, cy = (w['x0'] + w['x1']) / 2, (w['y0'] + w['y1']) / 2
    light('window', 'base', 'AREA', (cx, cy + 0.1, shell.ZB - 0.3), (cx, cy - 0.3, 1), 30, '#93a0ff', w['x1'] - w['x0'], w['y1'] - w['y0'])
    light('fill', 'base', 'AREA', (-0.4, 2.55, 2.2), (-0.2, 0, 1.2), 20, '#b4bcff', 3.6, 3.6)
    light('hall', 'base', 'AREA', (-4.1, 2.4, 0.05), (-4.0, 0, 0.0), 42, '#ffc98a', 0.9, 0.5)
    for x, z, tx, tz, watts in ((2.2, -0.95, 2.37, -1.0, 150), (2.2, 0.36, 2.37, 0.36, 90), (-2.55, -1.1, -2.62, -1.42, 60)):
        light('down', 'base', 'SPOT', (x, shell.H - 0.02, z), (tx, 0, tz), watts, '#ffcf9c', 0.02, angle=74, blend=0.8)
    light('gallery', 'base', 'SPOT', (1.9, shell.H - 0.02, 0.2), (2.12, 1.32, -1.55), 80, '#ffd9b0', 0.025, angle=31, blend=0.7)
    light('bolt', 'lightning', 'AREA', (cx, cy + 0.1, shell.ZB - 0.3), (cx, cy - 0.3, 1), 120, '#dfe8ff', w['x1'] - w['x0'], w['y1'] - w['y0'])
    light('lamp', 'lamp', 'SPOT', LAMP_HEAD['pos'], LAMP_HEAD['target'], 60, '#ffb877', 0.035, angle=122, blend=0.75)
    light('screen', 'monitor', 'AREA', (0.78, 1.1, -1.345), (0.78, 1.06, 0), 6.0, '#86b6ff', 0.84, 0.35)
    light('screen2', 'monitor', 'AREA', (1.47, 1.14, -1.24), (1.47 - 0.52, 1.12, -1.24 + 0.85), 2.4, '#8f9cff', 0.29, 0.48)
    light('screenbar', 'monitor', 'AREA', (0.78, 1.292, -1.36), (0.78, 0.76, -1.24), 3.0, '#ffe2c0', 0.42, 0.012, spread=110)
    light('bias', 'decor', 'AREA', (0.78, 1.1, -1.46), (0.78, 1.1, -1.7), 3.2, '#ff4060', 0.5, 0.18)
    light('pcin', 'pc', 'AREA', (2.02, 0.45, -1.02), (2.0, 0.1, -1.02), 5.0, '#a79cff', 0.15, 0.3)
    light('key', 'key', 'SPOT', (-1.9, 2.75, 2.9), (0.0, 0.85, 0.1), 210, '#ffe9d2', 0.22, angle=52, blend=0.9)


CAMS = {
    'wide': ((-0.7, 1.75, 5.7), (0.32, 1.0, -0.35), 1),
    'desk': ((-1.75, 1.65, 2.15), (0.6, 1.0, -0.75), 1),
    'close': ((-0.35, 1.35, -0.2), (0.62, 0.86, -1.2), 0),
    'right': ((0.6, 1.5, 0.9), (1.9, 0.75, -1.2), 0),
    'left': ((0.6, 1.55, 2.4), (-2.0, 1.2, -1.0), 0),
    'chair': ((-0.35, 1.35, 1.15), (0.8, 0.75, -0.34), 0),
    'chairb': ((1.7, 1.3, -1.35), (0.8, 0.75, -0.34), 0),
    'keys': ((0.5, 1.04, -0.72), (0.86, 0.78, -1.06), 0),
    'pc': ((1.2, 0.5, -0.12), (2.0, 0.27, -1.0), 0),
    'intro': ((-1.2, 3.4, 10.5), (0.3, 1.2, -0.4), 1),
}


def camera(name):
    pos, tgt, off = CAMS[name]
    c = bpy.data.cameras.new('cam_' + name)
    c.sensor_fit, c.angle = 'VERTICAL', math.radians(36)
    c.sensor_fit = 'VERTICAL'
    c.angle_y = math.radians(36)
    c.clip_start = 0.02
    if off:
        c.shift_x = -0.1484 * 16 / 9
    o = bpy.data.objects.new('cam_' + name, c)
    bpy.context.scene.collection.objects.link(o)
    a, b = T2B @ kit.Vector(pos), T2B @ kit.Vector(tgt)
    o.location, o.rotation_euler = a, (b - a).to_track_quat('-Z', 'Y').to_euler()
    return o


def city(path):
    m = bpy.data.materials.new('cityview')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    t, e, o = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
    t.image = bpy.data.images.load(path)
    e.inputs[1].default_value = 1.0
    nt.links.new(t.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    kit.MATS['cityview'] = dict(color='#000000', rough=1, metal=0, tex=None, size=1, nrm=0, emit=0, sheen=0, coat=0, lm='none', spec=0)
    x, y, z, w, h = -2.0, 1.55, -9.0, 9.2, 5.175
    ob = shell.raw('cityview', [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)], [(0, 1, 2, 3)], 'cityview', [(0, 0), (1, 0), (1, 1), (0, 1)], weighted=False)
    ob['tag'] = 'backdrop'
    for k in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'):
        setattr(ob, k, k == 'visible_glossy')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--assets', required=True)
    ap.add_argument('--city', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--props', type=int, default=1)
    ap.add_argument('--seated', type=int, default=0, help='preview the chair at the desk')
    a = ap.parse_args()
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.TEXROOT[0] = os.path.join(a.assets, 'tex')
    desk.FONT[:] = [os.path.abspath(os.path.join(a.assets, 'art', name)) for name in ('mesh-font.ttf', 'hand-font.ttf')]
    for mod in (shell, desk, tower, chair, playstation):
        mod.materials()
    shell.build()
    desk.build()
    tower.build()
    playstation.build()
    with at((0.8, 0, -0.62 if a.seated else -0.34), (0, math.radians(168) if a.seated else 0, 0)):
        chair.build()
    if a.props:
        import props

        props.build(os.path.join(a.assets, 'model'))
    lights()
    city(a.city)
    for c in CAMS:
        camera(c)
    bpy.context.scene['kit'] = json.dumps(dict(mats=kit.MATS, pivots={k: [list(r) for r in v] for k, v in kit.PIVOTS.items()}, keys=desk.KEYS))
    tris = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            n = sum(len(p.vertices) - 2 for p in o.data.polygons)
            tris[o['mat']] = tris.get(o['mat'], 0) + n
    print('tris', sum(tris.values()), sorted(tris.items(), key=lambda t: -t[1])[:16])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out))
    print('built in', round(time.time() - t0, 1), 's')
