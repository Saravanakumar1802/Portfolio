"""Renders the night city outside the studio window (an invented skyline)."""
import argparse
import math
import random

import bpy

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--width', type=int, default=1024)
ap.add_argument('--samples', type=int, default=48)
a = ap.parse_args()
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
rnd = random.Random(21)


def shader(name, floor=3.3, bay=3.4, lit=0.3, warm=0.72, wall=(0.018, 0.021, 0.036), strength=5.0):
    """Facade with a grid of windows; which ones are lit, how bright and how
    warm is random per window, and distance fades into city haze."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def math_(op, *args):
        n = N('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate(args):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    uv = N('ShaderNodeUVMap')
    sep = N('ShaderNodeSeparateXYZ')
    L(uv.outputs[0], sep.inputs[0])
    u, v = math_('DIVIDE', sep.outputs[0], bay), math_('DIVIDE', sep.outputs[1], floor)
    fu, fv, iu, iv = math_('FRACT', u), math_('FRACT', v), math_('FLOOR', u), math_('FLOOR', v)
    info = N('ShaderNodeObjectInfo')
    comb = N('ShaderNodeCombineXYZ')
    L(iu, comb.inputs[0])
    L(iv, comb.inputs[1])
    L(math_('MULTIPLY', info.outputs['Random'], 917.0), comb.inputs[2])
    wn = N('ShaderNodeTexWhiteNoise')
    L(comb.outputs[0], wn.inputs[0])
    r1, rc = wn.outputs[0], N('ShaderNodeSeparateColor')
    L(wn.outputs[1], rc.inputs[0])
    r2, r3 = rc.outputs[1], rc.outputs[2]
    inside = math_('MULTIPLY', math_('MULTIPLY', math_('GREATER_THAN', fu, 0.2), math_('LESS_THAN', fu, 0.82)), math_('MULTIPLY', math_('GREATER_THAN', fv, 0.26), math_('LESS_THAN', fv, 0.84)))
    mull = math_('GREATER_THAN', math_('ABSOLUTE', math_('SUBTRACT', fu, 0.51)), 0.025)
    on = math_('GREATER_THAN', r1, 1 - lit)
    # ceilings glow brighter than floors, curtains dim one side of some rooms
    grad = math_('ADD', 0.45, math_('MULTIPLY', fv, 0.8))
    curtain = math_('SUBTRACT', 1.0, math_('MULTIPLY', math_('GREATER_THAN', fu, 0.51), math_('MULTIPLY', math_('GREATER_THAN', r3, 0.55), 0.7)))
    power = math_('MULTIPLY', math_('MULTIPLY', math_('MULTIPLY', inside, mull), math_('MULTIPLY', on, grad)), math_('MULTIPLY', curtain, math_('MULTIPLY', math_('POWER', r2, 2.0), strength)))
    ramp = N('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (1.0, 0.55, 0.2, 1)
    e[1].position, e[1].color = warm * 0.6, (1.0, 0.74, 0.42, 1)
    for p, c in ((warm, (0.62, 0.8, 1.0, 1)), (0.93, (0.35, 0.6, 1.0, 1)), (0.975, (1.0, 0.2, 0.42, 1))):
        q = e.new(p)
        q.color = c
    L(r3, ramp.inputs[0])
    em = N('ShaderNodeEmission')
    L(ramp.outputs[0], em.inputs[0])
    L(power, em.inputs[1])
    pr = N('ShaderNodeBsdfPrincipled')
    # slab edges and balcony lines catch a little more light than the walls
    band = N('ShaderNodeMix')
    band.data_type = 'RGBA'
    L(math_('MAXIMUM', math_('LESS_THAN', fv, 0.1), math_('MULTIPLY', math_('LESS_THAN', fu, 0.07), 0.6)), band.inputs['Factor'])
    band.inputs[6].default_value = (*wall, 1)
    band.inputs[7].default_value = (*(c * 3.4 for c in wall), 1)
    L(band.outputs[2], pr.inputs['Base Color'])
    pr.inputs['Roughness'].default_value = 0.5
    add = N('ShaderNodeAddShader')
    L(em.outputs[0], add.inputs[0])
    L(pr.outputs[0], add.inputs[1])
    cam = N('ShaderNodeCameraData')
    haze = N('ShaderNodeEmission')
    geo, gz, hr = N('ShaderNodeNewGeometry'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB')
    L(geo.outputs['Position'], gz.inputs[0])
    L(math_('DIVIDE', gz.outputs[2], 190.0), hr.inputs[0])
    hr.color_ramp.elements[0].color = (0.17, 0.092, 0.088, 1)
    hr.color_ramp.elements[1].color = (0.026, 0.034, 0.088, 1)
    mid = hr.color_ramp.elements.new(0.22)
    mid.color = (0.078, 0.062, 0.115, 1)
    L(hr.outputs[0], haze.inputs[0])
    haze.inputs[1].default_value = 1.0
    mix = N('ShaderNodeMixShader')
    L(math_('MINIMUM', 0.9, math_('SUBTRACT', 1.0, math_('EXPONENT', math_('DIVIDE', cam.outputs['View Distance'], -640.0)))), mix.inputs[0])
    L(add.outputs[0], mix.inputs[1])
    L(haze.outputs[0], mix.inputs[2])
    L(mix.outputs[0], N('ShaderNodeOutputMaterial').inputs[0])
    return m


def glow(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*color, 1)
    b.inputs['Emission Strength'].default_value = strength
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m


MATS = [
    shader('flats', lit=0.36, warm=0.86),
    shader('flats2', floor=3.1, bay=2.7, lit=0.27, warm=0.8, wall=(0.03, 0.026, 0.034)),
    shader('office', floor=3.8, bay=1.9, lit=0.46, warm=0.22, strength=3.2, wall=(0.010, 0.016, 0.034)),
    shader('tower', floor=3.6, bay=4.4, lit=0.3, warm=0.5, strength=4.4, wall=(0.014, 0.02, 0.036)),
]
DARK = glow('dark', (0.004, 0.005, 0.01), 1)
RED = glow('beacon', (1, 0.05, 0.05), 60)
LINES = [glow('l1', (0.95, 0.10, 0.22), 9), glow('l2', (0.2, 0.55, 1.0), 7), glow('l3', (1.0, 0.75, 0.4), 5)]


def block(x, y, w, d, h, mat, z=0.0):
    vs, fs, uv = [], [], []
    c = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        n = len(vs)
        l = math.dist(p, q)
        vs += [(*p, z), (*q, z), (*q, z + h), (*p, z + h)]
        fs.append((n, n + 1, n + 2, n + 3))
        o = i * 131.0
        uv += [(o, 0), (o + l, 0), (o + l, h), (o, h)]
    n = len(vs)
    vs += [(*p, z + h) for p in c]
    fs.append((n, n + 1, n + 2, n + 3))
    uv += [(0.0, 0.0)] * 4
    me = bpy.data.meshes.new('b')
    me.from_pydata(vs, [], fs)
    lay = me.uv_layers.new(name='UVMap')
    for i, t in enumerate(uv):
        lay.data[i].uv = t
    me.materials.append(mat)
    ob = bpy.data.objects.new('b', me)
    S.collection.objects.link(ob)
    return ob


# Streets run away from us; blocks thin out toward the river on the left.
for row, y in enumerate((150, 205, 265, 330, 400, 480, 570, 670, 790, 930, 1100, 1300)):
    x = -y * 0.66
    while x < y * 0.66:
        w = rnd.uniform(16, 30) * (1 + row * 0.05)
        near = row < 2
        h = rnd.uniform(18, 46) if near else rnd.triangular(26, 128 + row * 7, 44)
        if not near and rnd.random() < 0.13:
            h *= 1.5
        if rnd.random() > 0.1:
            d = rnd.uniform(14, 24)
            mat = rnd.choice(MATS[:2] if near or rnd.random() < 0.55 else MATS[2:])
            yy = y + rnd.uniform(-12, 12)
            block(x + w / 2, yy, w, d, h, mat)
            if rnd.random() < 0.6:  # stepped crown
                block(x + w / 2, yy, w * 0.55, d * 0.6, 4 + h * 0.1, mat, h)
            for _ in range(rnd.randint(1, 4)):  # water tanks and plant rooms
                block(x + rnd.uniform(3, w - 3), yy + rnd.uniform(-d / 3, d / 3), 2.6, 2.6, 2.6, DARK, h)
            if h > 95:
                block(x + w / 2, yy, 0.5, 0.5, h * 0.16, DARK, h + 4)
                block(x + w / 2, yy, 1.5, 1.5, 1.5, RED, h * 1.16 + 4)
                if rnd.random() < 0.55:
                    block(x + (0 if rnd.random() < 0.5 else w), yy - d / 2 - 0.3, 0.7, 0.4, h * 0.9, rnd.choice(LINES), h * 0.08)
        x += w + rnd.uniform(5, 16)

# Streets: lamps, head- and tail-lights between the blocks.
for y in range(120, 1300, 6):
    for sx, mat in ((-14, glow('h', (1, 0.85, 0.6), 30)), (-9, glow('t', (1, 0.08, 0.05), 24))):
        if rnd.random() < 0.5:
            block(sx + y * 0.05 + rnd.uniform(-1, 1), y, 1.3, 0.5, 0.5, bpy.data.materials['h' if sx == -14 else 't'], 1)
    if y % 21 == 4:
        block(-19 + y * 0.05, y, 0.7, 0.7, 0.5, glow('s', (1, 0.62, 0.28), 60), 9)
block(0, 700, 3000, 1500, 0.01, DARK, -0.1)

W = S.world = bpy.data.worlds.new('sky')
W.use_nodes = True
nt = W.node_tree
bg = nt.nodes['Background']
tc, sp, rp = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeValToRGB')
nz = nt.nodes.new('ShaderNodeTexNoise')
nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 3.4, 7
mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Scale'].default_value = (1, 1, 3.2)
el = rp.color_ramp.elements
el[0].position, el[0].color = 0.0, (0.21, 0.12, 0.135, 1)
el[1].position, el[1].color = 0.5, (0.007, 0.011, 0.035, 1)
q = el.new(0.1)
q.color = (0.062, 0.056, 0.12, 1)
mx = nt.nodes.new('ShaderNodeMix')
mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
mx.inputs['Factor'].default_value = 0.85
r2 = nt.nodes.new('ShaderNodeValToRGB')
r2.color_ramp.elements[0].position, r2.color_ramp.elements[0].color = 0.38, (0.5, 0.52, 0.6, 1)
r2.color_ramp.elements[1].position, r2.color_ramp.elements[1].color = 0.72, (1.9, 1.7, 1.75, 1)
L = nt.links.new
L(tc.outputs['Generated'], sp.inputs[0])
L(sp.outputs[2], rp.inputs[0])
L(tc.outputs['Generated'], mp.inputs[0])
L(mp.outputs[0], nz.inputs[0])
L(nz.outputs[0], r2.inputs[0])
L(rp.outputs[0], mx.inputs[6])
L(r2.outputs[0], mx.inputs[7])
L(mx.outputs[2], bg.inputs[0])

cd = bpy.data.cameras.new('c')
cam = bpy.data.objects.new('c', cd)
S.collection.objects.link(cam)
cam.location, cam.rotation_euler = (0, 0, 60), (math.radians(91.2), 0, 0)
cd.angle, cd.clip_end = math.radians(46), 5000
S.camera = cam
S.render.engine = 'CYCLES'
S.cycles.samples, S.cycles.use_denoising = a.samples, True
S.cycles.max_bounces = 2
S.render.resolution_x, S.render.resolution_y = a.width, a.width * 9 // 16
S.view_settings.view_transform = 'Standard'
S.render.image_settings.file_format = 'PNG'
S.render.filepath = a.out
bpy.ops.render.render(write_still=True)

# Lens bloom: bright windows and signs bleed into the damp air.
import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

im = Image.open(a.out).convert('RGB')
base = np.asarray(im, np.float32) / 255
hot = np.clip(base - 0.42, 0, 1)
src = Image.fromarray((hot * 255).astype(np.uint8))
k = a.width / 2048
glow_ = sum(np.asarray(src.filter(ImageFilter.GaussianBlur(r * k)), np.float32) / 255 * w for r, w in ((3, 0.5), (9, 0.7), (26, 1.0), (70, 1.3)))
out = 1 - (1 - np.clip(base, 0, 1)) * (1 - np.clip(glow_, 0, 1))
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(a.out)
