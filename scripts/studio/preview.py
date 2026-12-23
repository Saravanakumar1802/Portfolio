"""Quick path-traced preview of one of the site's cameras.

  python preview.py studio.blend wide out.png [--width 960] [--samples 32]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('blend')
ap.add_argument('cam')
ap.add_argument('out')
ap.add_argument('--width', type=int, default=960)
ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--groups', default='')
ap.add_argument('--exposure', type=float, default=0.6)
ap.add_argument('--hide', default='')
ap.add_argument('--pos', default='')
ap.add_argument('--backfaces', action='store_true', help='paint inside-out surfaces red')
a = ap.parse_args()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
S = bpy.context.scene
groups = a.groups.split(',') if a.groups else None
mats = json.loads(S['kit'])['mats']
for o in S.objects:
    if o.type == 'LIGHT':
        g = o['group']
        o.hide_render = g == 'lightning' if groups is None else g not in groups
    if a.hide and o.type == 'MESH' and any(o.name.startswith(h) for h in a.hide.split(',')):
        o.hide_render = True
for n, p in mats.items():
    m = bpy.data.materials.get(n)
    if m and p.get('emit') and groups is not None and p.get('glow') and p.get('lit', p['glow']) not in groups:
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
    if m and p.get('glass'):  # previews only: thin clear pane
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Alpha'].default_value = 0.12
    if m and p.get('screen'):
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0.05, 0.12, 0.28, 1)
if a.backfaces:
    for m in bpy.data.materials:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        geo, mix, red, grey = (nt.nodes.new(t) for t in ('ShaderNodeNewGeometry', 'ShaderNodeMixShader', 'ShaderNodeEmission', 'ShaderNodeBsdfDiffuse'))
        red.inputs[0].default_value = (1, 0, 0, 1)
        red.inputs[1].default_value = 2
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
        nt.links.new(grey.outputs[0], mix.inputs[1])
        nt.links.new(red.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
S.camera = bpy.data.objects['cam_' + a.cam]
if a.pos:
    from kit import T2B, Vector

    v = [float(x) for x in a.pos.split(',')]
    p, t = T2B @ Vector(v[:3]), T2B @ Vector(v[3:6])
    S.camera.location, S.camera.rotation_euler = p, (t - p).to_track_quat('-Z', 'Y').to_euler()
    S.camera.data.shift_x = 0
W = S.world or bpy.data.worlds.new('w')
S.world = W
W.use_nodes = True
W.node_tree.nodes['Background'].inputs[0].default_value = (0.01, 0.012, 0.03, 1)
S.render.engine = 'CYCLES'
c = S.cycles
c.samples, c.use_denoising = a.samples, True
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 5, 3, 3, 8
c.sample_clamp_indirect = 4
S.render.resolution_x, S.render.resolution_y = a.width, a.width * 9 // 16
S.render.use_persistent_data = False
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = a.exposure
S.render.image_settings.file_format = 'JPEG' if a.out.endswith('jpg') else 'PNG'
S.render.filepath = os.path.abspath(a.out)
bpy.ops.render.render(write_still=True)
