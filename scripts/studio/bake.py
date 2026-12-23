"""Bakes the studio's light, one light group at a time.

  python bake.py prepare studio.blend work/          merge meshes, unwrap lightmap
  python bake.py light work/ lamp --samples 96       path-trace one light group
  python bake.py ao work/                            occlusion for the chair

After moving a small prop, `light ... --objects walnut,suede,atlas` path-traces
only those buckets (the desk, its mat and the prop itself) and keeps the rest of
the last bake.
"""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from kit import lin  # noqa: E402

GROUPS = ['base', 'decor', 'lamp', 'monitor', 'key', 'neon', 'pc', 'lightning']
TINTED = {'base', 'decor', 'neon', 'pc'}  # keep their own colours; others bake as white light
LM_SIZE = 2048
THREADS = int(os.environ.get('BAKE_THREADS', os.cpu_count()))
# Lightmap texel density relative to the default for each surface.
DENSITY = dict(floor=0.85, ceiling=0.3, wall=0.7, hallwall=0.35, wood=1.5, mat=2.2, rug=1.4, trim=0.6, case=1.2, feltback=0.35, stone=1.0, poster=0.8, poster2=0.8, wooddark=0.8)


def bucket(name, p):
    if p.get('bucket'):
        return p['bucket']
    if p.get('screen'):
        return name
    if p.get('glass'):
        return 'glass'
    if p.get('keycap'):
        return 'keys'
    if p.get('emit') and p.get('glow'):
        return 'glow'
    if p.get('art'):
        return name if p['art'] != 'phone' else 'phone'
    if p.get('atlas'):
        return 'atlas'
    t = {'smoked_walnut_veneer': 'walnut', 'beige_wall_001': 'plaster', 'herringbone_parquet': 'floor', 'polar_fleece': 'fleece', 'rough_linen': 'linen', 'brown_leather': 'leather', 'scuba_suede': 'suede'}.get(p.get('tex'), 'solid')
    return t


def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def densify(me, limit):
    """Split long edges, so light stored per vertex has somewhere to live."""
    bm = bmesh.new()
    bm.from_mesh(me)
    for _ in range(5):
        long = [e for e in bm.edges if e.calc_length() > limit]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(me)
    bm.free()


def prepare(a):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
    S = bpy.context.scene
    K = json.loads(S['kit'])
    mats = K['mats']
    parts = [''] + sorted({o['part'] for o in S.objects if o.type == 'MESH' and o['part']})
    glows = sorted({p['glow'] for p in mats.values() if p.get('glow')})
    dg = bpy.context.evaluated_depsgraph_get()
    made = {}
    for o in [o for o in S.objects if o.type == 'MESH']:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        name, p = o['mat'], mats[o['mat']]
        if not me.uv_layers:
            me.uv_layers.new(name='UVMap')
        if p.get('tex') and not p.get('art'):  # store UVs in texture tiles
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].data.foreach_get('uv', uv)
            me.uv_layers[0].data.foreach_set('uv', uv / p['size'])
        n = len(me.vertices)
        col = (1, 1, 1) if p.get('art') or p.get('atlas') else lin(o.get('tint') or p['color'])
        tint = np.tile(np.array([*col, p['rough']], np.float32), (n, 1))
        aux = np.tile(np.array([p['metal'], parts.index(o['part']), glows.index(p['glow']) if p.get('glow') else 0, p['emit']], np.float32), (n, 1))
        for k, v in (('tint', tint), ('aux', aux)):
            at = me.attributes.new(k, 'FLOAT_COLOR', 'POINT')
            at.data.foreach_set('color', v.ravel())
        key = me.attributes.new('key', 'FLOAT', 'POINT')
        key.data.foreach_set('value', np.full(n, o.get('key', -1), np.float32))
        nr = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get('vector', nr)
        na = me.attributes.new('N', 'FLOAT_VECTOR', 'CORNER')
        na.data.foreach_set('vector', nr)
        if o['lm'] == 'vtx' and not p.get('glass'):
            densify(me, 0.03 if o.get('tag') == 'wall_clock' else 0.14 if p.get('atlas') else 0.4)
        chair = o['part'].startswith(('chair', 'caster'))
        lm = 'none' if o['lm'] == 'none' else 'ao' if chair else o['lm']
        b = ('chair:' if chair else '') + bucket(name, p)
        q = bpy.data.objects.new(f'{b}|{lm}', me)
        S.collection.objects.link(q)
        q['bucket'], q['lm'], q['mat'] = b, lm, name
        for f in ('visible_shadow', 'visible_diffuse', 'visible_glossy'):
            setattr(q, f, getattr(o, f))
        split = o.get('tag') == 'backdrop' or not o.visible_shadow
        made.setdefault((b, lm, name if split else ''), []).append(q)
        bpy.data.objects.remove(o)
    for n, p in mats.items():
        m = bpy.data.materials.get(n)
        if m and p.get('tex') and not p.get('art'):
            for nd in m.node_tree.nodes:
                if nd.type == 'MAPPING':
                    nd.inputs['Scale'].default_value = (1, 1, 1)
    joined = []
    for (b, lm, _), obs in made.items():
        select(obs)
        if len(obs) > 1:
            bpy.ops.object.join()
        q = bpy.context.view_layer.objects.active
        q.name = f'{b}|{lm}' + (f'|{_}' if _ else '')
        joined.append(q)
    tex = [q for q in joined if q['lm'] == 'tex']
    for q in tex:
        me = q.data
        me.uv_layers.new(name='LM')
        me.uv_layers.active = me.uv_layers['LM']
    select(tex)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for q in tex:  # density per material, applied about each face's own island
        me = q.data
        uv = np.empty(len(me.loops) * 2, np.float32)
        lay = me.uv_layers['LM'].data
        lay.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', mi)
        tot = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('loop_total', tot)
        d = np.array([DENSITY.get(m.name, 0.9) for m in me.materials], np.float32)
        uv *= np.repeat(d[mi], tot)[:, None]
        lay.foreach_set('uv', uv.ravel())
    select(tex)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=2.5 / LM_SIZE, shape_method='CONVEX')
    bpy.ops.object.mode_set(mode='OBJECT')
    S['kit'] = json.dumps(dict(K, parts=parts, glows=glows))
    os.makedirs(a.work, exist_ok=True)
    for q in joined:
        t = sum(len(p.vertices) - 2 for p in q.data.polygons)
        print(f"{q.name:28s} verts {len(q.data.vertices):7d} tris {t:7d}")
    print('parts', parts)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(a.work, 'merged.blend')))


def cycles(samples):
    S = bpy.context.scene
    S.render.engine = 'CYCLES'
    S.render.threads_mode, S.render.threads = 'FIXED', THREADS
    c = S.cycles
    c.samples, c.use_adaptive_sampling = samples, False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 6, 5, 1, 8
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 3, False, False
    c.use_denoising = False
    return S


def light(a):
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(a.work, 'merged.blend')))
    S = cycles(a.samples)
    K = json.loads(S['kit'])
    g = a.group
    for o in S.objects:
        if o.type == 'LIGHT':
            o.hide_render = o['group'] != g
            if g not in TINTED:
                o.data.color = (1, 1, 1)
        elif o.name.startswith('chair:') or o.name.startswith('cityview') or 'cityview' in o.name:
            o.hide_render = True  # the chair moves, so it must not leave a baked shadow
        elif o.name.startswith('glass'):
            o.hide_render = True
    for n, p in K['mats'].items():
        m = bpy.data.materials.get(n)
        if m and p.get('emit'):
            s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
            # `lit`: small lights throw their glow as part of another group, and
            # `gain` makes up for how little of them there is
            s.default_value = p['emit'] * p.get('gain', 1) if p.get('lit', p.get('glow')) == g else 0
        if m and p['metal'] > 0.9:  # pure metal has no diffuse part to receive light with
            m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.9
    B = S.render.bake
    B.use_pass_direct = B.use_pass_indirect = True
    B.use_pass_color = False
    only = lambda obs: [o for o in obs if o.name.split('|')[0] in a.objects.split(',')] if a.objects else obs  # noqa: E731
    tex = [o for o in S.objects if o.type == 'MESH' and o['lm'] == 'tex']
    vtx = [o for o in S.objects if o.type == 'MESH' and o['lm'] == 'vtx' and not o.name.startswith('glow')]
    if a.only != 'vtx' and only(tex):
        n, path = a.size, os.path.join(a.work, f'lm_{g}.npy')
        img = bpy.data.images.new('LM', n, n, float_buffer=True, alpha=True)
        img.colorspace_settings.name = 'Non-Color'
        for m in {m for o in tex for m in o.data.materials}:
            nd = m.node_tree.nodes.new('ShaderNodeTexImage')
            nd.image = img
            m.node_tree.nodes.active = nd
            for q in m.node_tree.nodes:
                q.select = q == nd
        for o in tex:
            o.data.uv_layers.active = o.data.uv_layers['LM']
        select(only(tex))
        # A margin would run over the neighbours that stay as they are.
        B.margin, B.margin_type, B.target = 0 if a.objects else 6, 'EXTEND', 'IMAGE_TEXTURES'
        bpy.ops.object.bake(type='DIFFUSE', use_clear=True)
        px = np.empty(n * n * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(n, n, 4)
        lm, done = px[..., :3].astype(np.float16), px[..., 3:] > 0
        if a.objects:
            lm = np.where(done, lm, np.load(path))
        np.save(path, lm)
        print('texture', g, round(time.time() - t0, 1), 's  baked', done.mean().round(4), 'mean', lm.astype(np.float32).mean().round(4), 'max', lm.max().round(2))
    if a.only != 'tex':
        t1, path = time.time(), os.path.join(a.work, f'vx_{g}.npz')
        out = dict(np.load(path)) if a.objects else {}
        S.cycles.samples = a.vsamples
        for o in vtx:
            c = o.data.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT')
            o.data.color_attributes.active_color = c
        B.target = 'VERTEX_COLORS'
        for o in only(vtx):
            select([o])
            bpy.ops.object.bake(type='DIFFUSE', use_clear=True)
            c = np.empty(len(o.data.vertices) * 4, np.float32)
            o.data.color_attributes['bake'].data.foreach_get('color', c)
            out[o.name] = c.reshape(-1, 4)[:, :3].astype(np.float16)
        np.savez(path, **out)
        print('vertices', g, round(time.time() - t1, 1), 's')


def ao(a):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(a.work, 'merged.blend')))
    S = cycles(a.vsamples)
    out = {}
    obs = [o for o in S.objects if o.type == 'MESH' and o['lm'] == 'ao']
    for o in S.objects:
        if o not in obs:
            o.hide_render = True
    W = bpy.data.worlds.new('ao')
    S.world = W
    W.light_settings.distance = 0.35
    S.render.bake.target = 'VERTEX_COLORS'
    for o in obs:
        c = o.data.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT')
        o.data.color_attributes.active_color = c
        select([o])
        bpy.ops.object.bake(type='AO', use_clear=True)
        c = np.empty(len(o.data.vertices) * 4, np.float32)
        o.data.color_attributes['bake'].data.foreach_get('color', c)
        out[o.name] = c.reshape(-1, 4)[:, :1].astype(np.float16)
    np.savez(os.path.join(a.work, 'vx_ao.npz'), **out)
    print('ao', {k: float(v.mean().round(2)) for k, v in out.items()})


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest='cmd', required=True)
p = sub.add_parser('prepare')
p.add_argument('blend')
p.add_argument('work')
p = sub.add_parser('light')
p.add_argument('work')
p.add_argument('group', choices=GROUPS)
p.add_argument('--samples', type=int, default=96)
p.add_argument('--vsamples', type=int, default=192)
p.add_argument('--size', type=int, default=LM_SIZE)
p.add_argument('--only', default='')
p.add_argument('--objects', default='')
p = sub.add_parser('ao')
p.add_argument('work')
p.add_argument('--vsamples', type=int, default=256)
a = ap.parse_args()
dict(prepare=prepare, light=light, ao=ao)[a.cmd](a)
