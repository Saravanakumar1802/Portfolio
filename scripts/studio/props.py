"""Places the CC0 Poly Haven props and the hand-made extras around them."""
import glob
import json
import math
import os
import random

import bpy
import bmesh
import guitar
import kit
from kit import T2B, at, box, define, lathe, part, text, xf
from desk import FONT, TOP
from shell import ZB

ATLAS = {}
ROOT = ['']
CUP = (1.3, TOP, -1.39)
CLOCK = (1.8, 1.64, ZB + 0.002)


def materials():
    define('pot', '#d9d6d0', 0.42)
    define('soil', '#1a120d', 1.0)
    for n, c in (('bookA', '#a3222f'), ('bookB', '#22305f'), ('bookC', '#e6dfcf'), ('bookD', '#1f5a47'), ('bookE', '#d9a53a'), ('bookF', '#15182a'), ('bookG', '#5d86b8')):
        define(n, c, 0.62, tex='rough_linen', size=0.16, nrm=0.35, albedo=False, roughtex=False)
    define('gold', '#d8b25a', 0.28, 1.0)
    define('bulb', '#ffd9a0', 0.4, emit=30.0, glow='lamp')
    define('flame', '#ffb45a', 0.4, emit=14.0, glow='base')
    guitar.materials()


def atlas_material(folder):
    """One shared material for every downloaded prop."""
    for name in ('atlas', 'atlasmask'):
        kit.MATS[name] = dict(color='#ffffff', rough=1, metal=0, tex=None, size=1, nrm=1, emit=0, sheen=0, coat=0, lm='vtx', spec=0.5, atlas=True, mask=name == 'atlasmask')
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes['Principled BSDF']

        def tex(k, data):
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(os.path.join(folder, f'atlas_{k}.png'), check_existing=True)
            t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
            return t

        c, o, n = tex('color', False), tex('orm', True), tex('normal', True)
        L = nt.links.new
        sep, nm = nt.nodes.new('ShaderNodeSeparateColor'), nt.nodes.new('ShaderNodeNormalMap')
        L(c.outputs[0], b.inputs['Base Color'])
        L(o.outputs[0], sep.inputs[0])
        L(sep.outputs[1], b.inputs['Roughness'])
        L(sep.outputs[2], b.inputs['Metallic'])
        L(n.outputs[0], nm.inputs['Color'])
        L(nm.outputs[0], b.inputs['Normal'])
        if name == 'atlasmask':
            L(c.outputs[1], b.inputs['Alpha'])


def place(model, loc, rot=(0, 0, 0), scale=1.0, keep=None, drop=None, tris=None, moving=None, shift=None):
    """Import a glTF, move its UVs into the atlas and thin it to `tris`."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=glob.glob(os.path.join(ROOT[0], model, '*.gltf'))[0])
    obs = [o for o in bpy.context.scene.objects if o not in before]
    bpy.context.view_layer.update()
    M = T2B @ kit.STACK[-1] @ xf(loc, rot, scale) @ T2B.inverted()
    out = []
    meshes = [o for o in obs if o.type == 'MESH' and (not keep or any(k in o.name for k in keep)) and not (drop and any(k in o.name for k in drop))]
    total = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    for o in meshes:
        me = o.data.copy()
        me.transform(o.matrix_world)
        if shift:
            me.transform(kit.Matrix.Translation(shift))
        me.transform(M)
        names = [m.name.split('.')[0] for m in me.materials]
        uv = me.uv_layers[0]
        uv.name = 'UVMap'
        while len(me.uv_layers) > 1:
            me.uv_layers.remove(me.uv_layers[1])
        # split by source material so every piece lands in its own atlas cell
        for k, n in enumerate(names):
            if n not in ATLAS and not any(s in n for s in ('light', 'flame')):
                continue
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != k], context='FACES')
            if not bm.faces:
                bm.free()
                continue
            special = 'bulb' if 'light' in n else 'flame' if 'flame' in n else None
            lay = bm.loops.layers.uv[0]
            c = ATLAS.get(n)
            if c and not special:
                for f in bm.faces:
                    ou = math.floor(sum(l[lay].uv.x for l in f.loops) / len(f.loops))
                    ov = math.floor(sum(l[lay].uv.y for l in f.loops) / len(f.loops))
                    for l in f.loops:
                        u, v = min(1, max(0, l[lay].uv.x - ou)), min(1, max(0, l[lay].uv.y - ov))
                        l[lay].uv = (c['x'] + u * c['s'], 1 - (c['y'] + (1 - v) * c['s']))
            for f in bm.faces:
                f.material_index = 0
            nm = bpy.data.meshes.new(f'{model}_{n}')
            bm.to_mesh(nm)
            bm.free()
            mat = special or ('atlasmask' if c['mask'] else 'atlas')
            nm.materials.append(kit.material(mat) if special else bpy.data.materials[mat])
            ob = bpy.data.objects.new(nm.name, nm)
            bpy.context.scene.collection.objects.link(ob)
            ob['mat'], ob['lm'], ob['tag'] = mat, 'vtx', model
            ob['part'] = (moving(o.name) if moving else None) or kit.PART[-1] or ''
            if special:  # the real light sits inside, so the bulb must not shade it
                ob.visible_shadow = False
            if tris and tris < total and not special:
                d = ob.modifiers.new('d', 'DECIMATE')
                d.ratio = tris / total
                d.use_collapse_triangulate = True
            out.append(ob)
    for o in obs:
        bpy.data.objects.remove(o)
    return out


def book(x, y, z, h, d, t, mat, title=None, lean=0.0, lie=False):
    """x is the spine's left edge; covers overhang the page block."""
    rot = (0, 0, -lean) if not lie else (0, 0, math.pi / 2)
    with at((x, y, z), rot):
        c = 0.0022
        for s in (0, 1):
            box('bk', (c, h, d), mat, (c / 2 + s * (t - c), h / 2, -d / 2), bevel=0.0007, seg=1)
        box('bksp', (t, h, c), mat, (t / 2, h / 2, 0), bevel=0.0009, seg=1)
        box('bkpg', (t - 2 * c, h - 0.007, d - 0.006), 'paper', (t / 2, h / 2, -d / 2 - 0.001), bevel=0)
        dark = mat in ('bookC', 'bookE')
        for yy in (0.12, 0.86):
            box('bkl', (t * 0.98, 0.0012, 0.0004), 'bookF' if dark else 'gold', (t / 2, h * yy, 0.0013), bevel=0)
        if title:
            text('bkt', title, min(t * 0.5, 0.015), 'bookF' if dark else 'gold', loc=(t / 2, h * 0.5, 0.0012), rot=(0, 0, -math.pi / 2), depth=0, res=1, font=FONT[0])


def shelf_items():
    r = random.Random(11)
    x, y, z = 1.66, 2.0, ZB + 0.19
    for t, m, h, title in ((0.03, 'bookA', 0.232, 'ALGORITHMS'), (0.022, 'bookC', 0.205, 'TYPE & GRID'), (0.034, 'bookB', 0.24, 'DISTRIBUTED'), (0.024, 'bookE', 0.21, 'PROMPTS'), (0.028, 'bookD', 0.226, 'DATABASES'), (0.018, 'bookG', 0.198, 'REACT'), (0.031, 'bookF', 0.236, 'DEEP LEARNING')):
        book(x, y, z + r.uniform(-0.008, 0.006), h, 0.15, t, m, title)
        x += t + 0.0012
    book(x + 0.012, y, z, 0.215, 0.145, 0.024, 'bookA', 'LATENCY', lean=-0.21)
    place('Camera_01', (2.03, y, ZB + 0.12), (0, 0.35, 0), 0.72, tris=5200)
    place('potted_plant_04', (2.24, y, ZB + 0.12), (0, 0.8, 0), 0.62, tris=2800)


def build(root):
    ROOT[0] = root
    ATLAS.update(json.load(open(os.path.join(os.path.dirname(root), 'atlas', 'atlas.json'))))
    materials()
    atlas_material(os.path.join(os.path.dirname(root), 'atlas'))
    shelf_items()
    guitar.CELL.update(ATLAS)
    guitar.build()
    # desk
    with part('lamp', (0.0, TOP, -1.38)):
        place('desk_lamp_arm_01', (-0.014, 0.0, 0), (0, -1.92, 0), 1.0, tris=7500)
    # the rubber duck watches him work, in the open where visitors can reach it
    duck = (0.345, TOP, -1.2)
    place('rubber_duck_toy', duck, (0, 0.55, 0), 0.27, tris=1700, moving=lambda n: 'duck')
    kit.PIVOTS['duck'] = xf(duck)
    place('potted_plant_04', (1.62, TOP, -1.42), (0, 2.1, 0), 0.75, tris=2800)
    lathe('cup', [(0, 0.004), (0.036, 0.004), (0.037, 0.0), (0.039, 0.002), (0.0405, 0.1), (0.0395, 0.102), (0.038, 0.1), (0.0365, 0.008), (0, 0.008)], 'chairmetal', CUP, seg=44, sharp=50)
    lathe('cupb', [(0.0402, 0.078), (0.0408, 0.0815), (0.0403, 0.085)], 'brass', CUP, seg=44)
    for i, k in enumerate(('pencil_new_a', 'pen_blue', 'pencil_new_b')):
        lean = 0.16 + 0.05 * i
        with at((CUP[0] + 0.018 * math.cos(i * 2.2), TOP + 0.012, CUP[2] + 0.018 * math.sin(i * 2.2)), (0, i * 2.2, 0)):
            with at((0, 0, 0), (0, 0, -lean)):
                lathe('pencil', [(0, 0), (0.0036, 0), (0.0036, 0.145), (0.0012, 0.162), (0, 0.163)], ('bookE', 'bookA', 'bookG')[i], seg=6, sharp=20)
    # real-time wall clock beside the guitar
    kit.PIVOTS['clockH'] = kit.PIVOTS['clockM'] = kit.PIVOTS['clockS'] = xf(CLOCK)
    place('wall_clock', CLOCK, scale=0.86, drop=None, tris=3000, moving=lambda n: {'wall_clock_hours_hand': 'clockH', 'wall_clock_minute_hand': 'clockM', 'wall_clock_second_hand': 'clockS'}.get(n.split('.')[0]))
    # sideboard under the window
    with at((-1.86, 0, -1.17)):
        place('modern_wooden_cabinet', (0, 0, 0), scale=0.86, tris=6500)
        y = 0.68 * 0.86
        place('boombox', (0.62, y, 0.0), (0, -0.2, 0), 0.66, tris=5000)
        place('brass_diya_lantern', (0.18, y, 0.06), (0, 0.3, 0), 1.0, drop=['chain'], tris=4200)
        place('potted_plant_02', (-0.66, y, -0.02), (0, 0.6, 0), 0.82, tris=6500)
        for i, (t, m, tt) in enumerate(((0.03, 'bookF', 'EDGE CASES'), (0.024, 'bookC', 'CRAFT'), (0.026, 'bookA', 'FOCUS'))):
            h0 = sum((0.03, 0.024, 0.026)[:i])
            with at((-0.12, y + h0, 0.09), (0, 0.12 - i * 0.1, 0)):
                book(0.1, 0, 0, 0.2 - i * 0.01, 0.15, t, m, tt, lie=True)
        place('carved_wooden_elephant', (-0.18, y + 0.08, 0.02), (0, -0.5, 0), 0.95, tris=2400)
    # money tree between the curtain and the desk
    with at((-0.47, 0, -1.17)):
        lathe('pot', [(0, 0.02), (0.13, 0.02), (0.15, 0.03), (0.168, 0.12), (0.178, 0.3), (0.176, 0.312), (0.166, 0.314), (0.16, 0.302), (0.156, 0.262), (0, 0.258)], 'pot', seg=56, sharp=60)
        lathe('potfoot', [(0.12, 0.02), (0.118, 0.0), (0, 0.0)], 'wooddark', seg=40, lm='vtx')
        lathe('soil', [(0, 0.268), (0.08, 0.266), (0.157, 0.26)], 'soil', seg=40)
        place('pachira_aquatica_01', (0, 0.255, 0), (0, 0.9, 0), 0.92, keep=['bark_a', 'leaves_a'], tris=11000, shift=(2.0, 0, 0))
