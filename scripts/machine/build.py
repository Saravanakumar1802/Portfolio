"""Models the motherboard world and saves it for previews, baking and export.

  python build.py --art <dir from pcb.py> --out machine.blend
"""
import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'studio')]

import bpy  # noqa: E402
import kit  # noqa: E402
from build_lights import camera, light  # noqa: E402
from kit import at, box, cyl, define, lathe, part, prism, raw, slab, tube  # noqa: E402
import layout as L  # noqa: E402

PI = math.pi
CELLS = {}


def materials():
    define('board', '#ffffff', 0.4, art='pcb-color', lm='tex', spec=0.5)
    define('edge', '#1d2a44', 0.6)
    define('black', '#0f1117', 0.42, spec=0.5)
    define('plastic', '#12151d', 0.5)
    define('crimson', '#a3202f', 0.42)
    define('nickel', '#cfd3db', 0.3, 1.0)
    define('steel', '#aeb4c0', 0.28, 1.0)
    define('gold', '#e2ad55', 0.3, 1.0)
    define('copper', '#c8764a', 0.24, 1.0)
    define('alu', '#343a48', 0.4, 0.9)
    define('aludark', '#1b1f2a', 0.42, 0.85)
    define('choke', '#2b2e37', 0.62)
    define('substrate', '#12231f', 0.38)
    define('stick', '#0c1220', 0.45)
    define('spreader', '#262d46', 0.34, 0.75)
    define('die', '#131829', 0.05, 0.95)
    define('tan', '#a4845c', 0.5)
    define('tin', '#c8cdd8', 0.32, 0.9)
    define('ceramic', '#cfd2da', 0.55)
    define('rubber', '#0a0b0f', 0.75)
    for i, c in enumerate(('#ff3a55', '#e2468f', '#9b62ff', '#5b8dff', '#3fd0ff')):
        define(f'rgb{i}', c, 0.4, emit=5.0, glow='decor')
    define('line', '#ff3a55', 0.4, emit=5.0, glow='decor')
    define('ring', '#8fdcff', 0.4, emit=9.0, glow='lamp')
    define('gpuline', '#ff5a6e', 0.4, emit=8.0, glow='monitor')
    define('led', '#5ee0a8', 0.4, emit=8.0, glow='pc')
    define('mouth', '#bfe6ff', 0.4, emit=6.0, glow='lightning')
    define('print', '#ffffff', 0.5, bucket='print')


def decal(cell, w, d, loc, rot=(0, 0, 0), color='#c9d2e8', rough=0.5):
    """Printed or etched label: a quad whose UVs point into the print sheet."""
    u0, v0, u1, v1 = CELLS[cell]
    with at(loc, rot):
        o = raw('print', [(-w / 2, 0, d / 2), (w / 2, 0, d / 2), (w / 2, 0, -d / 2), (-w / 2, 0, -d / 2)], [(0, 1, 2, 3)], 'print', [(u0, 1 - v1), (u1, 1 - v1), (u1, 1 - v0), (u0, 1 - v0)], weighted=False)
    o['tint'] = color
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    o['tag'] = 'decal'


def board():
    w, d = L.W, L.D
    raw('board', [(-w / 2, 0, d / 2), (w / 2, 0, d / 2), (w / 2, 0, -d / 2), (-w / 2, 0, -d / 2)], [(0, 1, 2, 3)], 'board', [(0, 0), (1, 0), (1, 1), (0, 1)], weighted=False)
    box('slab', (w, 0.07, d), 'edge', (0, -0.0385, 0), bevel=0.01)


def pins(w, d, n, y, sides='zz', size=(0.026, 0.05, 0.05), mat='tin'):
    """Little bent legs along two or four sides of a chip."""
    for k in range(n):
        t = (k + 0.5) / n - 0.5
        for s in (-1, 1):
            if 'z' in sides:
                box('pin', size, mat, (t * w * 0.92, y, s * (d / 2 + 0.012)), bevel=0.006, seg=1)
            if 'x' in sides:
                box('pin', (size[2], size[1], size[0]), mat, (s * (w / 2 + 0.012), y, t * d * 0.92), bevel=0.006, seg=1)


def cpu():
    x, z = L.CPU
    with at((x, 0, z)):
        slab('socket', 2.2, 2.2, 0.13, 0.08, 'plastic', (0, 0.065, 0), bevel=0.02)
        for s in (-1, 1):  # retention frame and lever
            box('frame', (2.06, 0.05, 0.16), 'steel', (0, 0.17, s * 0.98), bevel=0.012)
            box('frame', (0.16, 0.05, 1.82), 'steel', (s * 0.98, 0.17, 0), bevel=0.012)
            for t in (-0.92, 0.92):
                cyl('screw', 0.065, 0.05, 'nickel', (s * 0.98, 0.21, t), seg=20, bevel=0.012)
                box('slot', (0.08, 0.008, 0.014), 'black', (s * 0.98, 0.2365, t), (0, 0.6 * s + t, 0), bevel=0)
        tube('lever', [(1.12, 0.2, -0.95), (1.14, 0.2, 0.0), (1.14, 0.2, 0.9), (1.2, 0.24, 1.05), (1.3, 0.24, 1.08)], 0.028, 'steel', seg=10)
        slab('substrate', 1.74, 1.74, 0.07, 0.04, 'substrate', (0, 0.175, 0), bevel=0.008)
        slab('flange', 1.62, 1.62, 0.05, 0.08, 'nickel', (0, 0.235, 0), bevel=0.012)
        slab('ihs', 1.42, 1.42, 0.16, 0.1, 'nickel', (0, 0.325, 0), bevel=0.035)
        for s in (-1, 1):
            box('ring', (1.72, 0.018, 0.016), 'ring', (0, 0.216, s * 0.845), bevel=0)
            box('ring', (0.016, 0.018, 1.72), 'ring', (s * 0.845, 0.216, 0), bevel=0)
        decal('cpu', 1.3, 1.3, (0, 0.4065, 0), color='#3a4152')
        prism('pin1', [(0, 0), (0.09, 0), (0, 0.09)], 0.004, 'gold', (-0.82, 0.213, 0.82), (-PI / 2, 0, 0), bevel=0)


def chokes():
    for i, (x, z) in enumerate(L.CHOKES):
        with at((x, 0, z)):
            box('foot', (0.46, 0.03, 0.4), 'tin', (0, 0.015, 0), bevel=0.006)
            box('choke', (0.43, 0.3, 0.43), 'choke', (0, 0.17, 0), bevel=0.045, seg=3)
            decal('R30' if i % 3 else 'R15', 0.36, 0.17, (0, 0.3215, 0), (0, PI / 2 if i < 7 else 0, 0), '#aeb6ca')


def capacitors():
    for i, (x, z) in enumerate(L.CAPS):
        with at((x, 0, z), (0, i * 1.3, 0)):
            r, h = 0.155, 0.44
            lathe('base', [(0, 0), (r + 0.02, 0), (r + 0.02, 0.05), (r, 0.06)], 'plastic', seg=24)
            lathe('can', [(r, 0.05), (r, 0.1), (r - 0.012, 0.115), (r, 0.13), (r, h - 0.03), (r - 0.012, h - 0.008), (r - 0.032, h), (0, h)], 'tin' if i % 4 else 'aludark', seg=28)
            for a in (0, PI / 2):
                box('vent', (0.2, 0.004, 0.012), 'alu', (0, h + 0.001, 0), (0, a, 0), bevel=0)
            prism('mark', [(r * 0.94 * math.cos(t), r * 0.94 * math.sin(t)) for t in [0.5 + k * 0.2 for k in range(11)]], 0.004, 'crimson' if i % 4 else 'black', (0, h + 0.002, 0), (-PI / 2, 0, 0), bevel=0)


def heatsinks():
    # Two finned blocks joined by a copper heat pipe.
    with at((-3.42, 0, -0.87)):
        box('hs', (0.72, 0.2, 4.3), 'aludark', (0, 0.16, 0), bevel=0.02)
        for k in range(22):
            box('fin', (0.72 - 0.1 * (k % 2), 0.52, 0.07), 'alu', (0, 0.5, -2.05 + k * 0.195), bevel=0.012, seg=1)
        box('cover', (0.26, 0.04, 4.3), 'aludark', (0.12, 0.79, 0), bevel=0.014)
        box('stripe', (0.03, 0.012, 4.1), 'line', (0.12, 0.812, 0), bevel=0)
    with at((-0.5, 0, -3.78)):
        box('hs', (3.2, 0.2, 0.52), 'aludark', (0, 0.16, 0), bevel=0.02)
        for k in range(16):
            box('fin', (0.07, 0.46, 0.52 - 0.08 * (k % 2)), 'alu', (-1.5 + k * 0.2, 0.47, 0), bevel=0.012, seg=1)
        box('cover', (3.2, 0.04, 0.2), 'aludark', (0, 0.72, 0.05), bevel=0.014)
    for dz in (0, 0.13):
        tube('pipe', [(-3.35 + dz, 0.3, -2.2), (-3.35 + dz, 0.3, -3.1), (-3.2 + dz, 0.3, -3.6 + dz * 0.3), (-2.7, 0.3, -3.85 + dz), (-1.6, 0.3, -3.85 + dz)], 0.055, 'copper', seg=14)


def memory():
    z0, z1 = L.RAM_Z
    zm, length = (z0 + z1) / 2, z1 - z0
    for i, x in enumerate(L.RAM_X):
        with at((x, 0, zm)):
            box('slot', (0.22, 0.24, length + 0.55), 'plastic' if i % 2 else 'crimson', (0, 0.12, 0), bevel=0.02)
            for s in (-1, 1):
                with at((0, 0, s * (length / 2 + 0.22))):
                    box('latch', (0.17, 0.5, 0.13), 'plastic', (0, 0.36, 0), (s * 0.12, 0, 0), bevel=0.02)
                    box('grip', (0.2, 0.06, 0.2), 'plastic', (0, 0.6, s * 0.07), (s * 0.12, 0, 0), bevel=0.02)
            box('stick', (0.036, 1.16, length), 'stick', (0, 0.72, 0), bevel=0.004, seg=1)
            box('contacts', (0.044, 0.07, length - 0.2), 'gold', (0, 0.265, 0), bevel=0)
            # Folded aluminium spreaders with a stepped crown.
            y0, y1, h = 0.36, 1.2, length / 2 - 0.06
            top = [(-h, y1 - 0.14), (-h + 0.25, y1), (-1.1, y1), (-0.95, y1 - 0.1), (0.95, y1 - 0.1), (1.1, y1), (h - 0.25, y1), (h, y1 - 0.14)]
            for s in (-1, 1):
                with at((s * 0.052, 0, 0), (0, PI / 2, 0)):
                    prism('spreader', [(-h, y0), (h, y0)] + top[::-1], 0.055, 'spreader', bevel=0.012)
                    for k in range(5):
                        box('groove', (1.3, 0.014, 0.012), 'aludark', (-1.62, 0.56 + k * 0.1, s * 0.028), bevel=0)
                    box('band', (0.05, y1 - y0 - 0.16, 0.012), 'crimson', (0.98, (y0 + y1) / 2 - 0.05, s * 0.028), (0, 0, 0.35), bevel=0)
                    box('band', (0.018, y1 - y0 - 0.16, 0.012), 'tin', (1.09, (y0 + y1) / 2 - 0.05, s * 0.028), (0, 0, 0.35), bevel=0)
                with at((s * 0.0815, 0.74, -0.05), (0, s * PI / 2, 0)):
                    decal('ram', 1.9, 0.36, (0.15 * s, 0, 0), (PI / 2, 0, 0), '#d5dcf0')
            n = 5
            for k in range(n):  # the light bar changes colour along its length
                l = (length - 0.5) / n
                box('bar', (0.1, 0.1, l - 0.012), f'rgb{k}', (0, y1 + 0.03, -(length - 0.5) / 2 + l * (k + 0.5)), bevel=0.02)


def gpu():
    x, z = L.GPU
    with at((x, 0, z)):
        slab('gsub', 1.92, 1.92, 0.08, 0.05, 'substrate', (0, 0.05, 0), bevel=0.01)
        for s in (-1, 1):
            box('stiff', (1.86, 0.045, 0.16), 'steel', (0, 0.11, s * 0.85), bevel=0.01)
            box('stiff', (0.16, 0.045, 1.54), 'steel', (s * 0.85, 0.11, 0), bevel=0.01)
            box('gline', (1.1, 0.012, 0.012), 'gpuline', (0, 0.095, s * 0.545), bevel=0)
            box('gline', (0.012, 0.012, 1.0), 'gpuline', (s * 0.595, 0.095, 0), bevel=0)
        slab('gdie', 1.12, 1.02, 0.07, 0.015, 'die', (0, 0.12, 0), bevel=0.006)
        decal('gpu', 0.82, 0.82, (0, 0.1562, 0), color='#5d6784')
        rng = random.Random(2)
        for k in range(44):  # capacitors around the die
            a = k / 44 * 4
            e, t = int(a), (a % 1) * 1.36 - 0.68
            px, pz = ((t, -0.68), (0.7, t * 0.9), (-t, 0.68), (-0.7, -t * 0.9))[e]
            box('mlcc', (0.05, 0.03, 0.028) if e % 2 == 0 else (0.028, 0.03, 0.05), rng.choice(('tan', 'tan', 'tin')), (px, 0.105, pz), bevel=0.005, seg=1)
        for s in (-1, 1):
            for dz in (-0.78, 0, 0.78):
                with at((s * 1.36, 0, dz)):
                    slab('vram', 0.5, 0.62, 0.08, 0.02, 'black', (0, 0.06, 0), bevel=0.01)
                    decal('GDDR', 0.42, 0.2, (0, 0.1012, 0), (0, PI / 2, 0), '#8f98ad')
    for k in range(4):
        with at((x + 2.02, 0, z - 0.95 + k * 0.56)):
            box('choke', (0.36, 0.26, 0.42), 'choke', (0, 0.15, 0), bevel=0.04, seg=3)
            decal('820', 0.3, 0.14, (0, 0.2815, 0), (0, PI / 2, 0), '#aeb6ca')


def bank():
    w, d = L.CHIP
    for i, (x, z) in enumerate(L.bank_slots()):
        with at((x, 0, z)):
            box('sock', (w + 0.08, 0.05, d + 0.08), 'plastic', (0, 0.025, 0), bevel=0.008, seg=1)
            pins(w, d + 0.1, 8, 0.03, size=(0.03, 0.02, 0.06), mat='gold')
            with part(f'skill{i:02d}', (0, 0.05, 0)):
                slab('chip', w, d, 0.1, 0.02, 'black', (0, 0.06, 0), bevel=0.014)
                cyl('dot', 0.018, 0.004, 'aludark', (-w / 2 + 0.06, 0.1105, d / 2 - 0.06), seg=14, bevel=0)
                pins(w, d - 0.02, 8, 0.04, size=(0.028, 0.05, 0.05))


def drive():
    x, z = L.SSD
    with at((x, 0, z)):
        box('conn', (0.86, 0.2, 0.26), 'plastic', (0, 0.1, -1.62), bevel=0.02)
        box('ssd', (0.88, 0.035, 3.2), 'stick', (0, 0.17, 0), bevel=0.004, seg=1)
        for dz in (-0.72, 0.2, 1.05):
            slab('nand', 0.62, 0.7, 0.07, 0.02, 'black', (0, 0.222, dz), bevel=0.01)
        box('sticker', (0.74, 0.004, 2.5), 'aludark', (0, 0.26, 0.17), bevel=0)
        box('stripe', (0.09, 0.005, 2.5), 'crimson', (-0.3, 0.2625, 0.17), bevel=0)
        decal('ssd', 2.1, 0.5, (0.06, 0.2665, 0.17), (0, PI / 2, 0), '#dfe5f7')
        cyl('stand', 0.09, 0.17, 'gold', (0, 0.085, 1.62), seg=20)
        cyl('screw', 0.085, 0.05, 'nickel', (0, 0.205, 1.6), seg=20, bevel=0.012)


def chipset():
    x, z = L.PCH
    with at((x, 0, z)):
        slab('pch', 1.36, 1.36, 0.26, 0.1, 'aludark', (0, 0.17, 0), bevel=0.03)
        for k in range(6):
            box('cut', (1.2, 0.012, 0.022), 'black', (0, 0.302, -0.52 + k * 0.055), (0, 0, 0), bevel=0)
        decal('pch', 1.0, 1.0, (0, 0.3012, 0.1), color='#cdd5ea')
        for s in (-1, 1):
            box('edge', (1.12, 0.02, 0.02), 'line', (0, 0.045, s * 0.68), bevel=0)
            box('edge', (0.02, 0.02, 1.12), 'line', (s * 0.68, 0.045, 0), bevel=0)


def connectors():
    # Fibre transceiver: cage, latch and status lights. The fibre itself is
    # drawn by the site so light can run along it.
    x, z = L.OPTIC
    with at((x, 0, z), (0, math.radians(45), 0)):
        t = 0.03
        box('cage', (0.62, t, 1.15), 'steel', (0, 0.46, 0), bevel=0.01)
        for s in (-1, 1):
            box('cage', (t, 0.44, 1.15), 'steel', (s * 0.295, 0.24, 0), bevel=0.01)
            box('led', (0.07, 0.035, 0.02), 'led', (s * 0.15, 0.42, -0.58), bevel=0)
            box('leds', (0.05, 0.012, 0.09), 'led', (s * 0.18, 0.482, 0.42), bevel=0)
        for k in range(7):
            box('hole', (0.42, 0.004, 0.035), 'black', (0, 0.477, 0.22 - k * 0.09), bevel=0)
        box('module', (0.54, 0.36, 1.2), 'aludark', (0, 0.24, -0.08), bevel=0.02)
        box('latch', (0.5, 0.05, 0.3), 'crimson', (0, 0.1, -0.78), bevel=0.02)
        cyl('ferrule', 0.085, 0.3, 'nickel', (0, 0.26, -0.8), (PI / 2, 0, 0), seg=24)
        cyl('boot', 0.075, 0.42, 'rubber', (0, 0.26, -1.1), (PI / 2, 0, 0), seg=20, r2=0.05)
    x, z = L.PORT
    with at((x, 0, z)):  # display input, mouth facing the board's edge
        t = 0.03
        box('shell', (1.0, t, 0.86), 'steel', (0.1, 0.47, 0), bevel=0.012)
        for s in (-1, 1):
            box('shell', (1.0, 0.46, t), 'steel', (0.1, 0.24, s * 0.415), bevel=0.012)
        box('shell', (t, 0.46, 0.86), 'steel', (-0.38, 0.24, 0), bevel=0.012)
        box('tongue', (0.8, 0.07, 0.6), 'plastic', (0.12, 0.24, 0), bevel=0.01)
        box('glow', (0.01, 0.34, 0.74), 'mouth', (0.02, 0.24, 0), bevel=0)
    x, z = L.CELL
    with at((x, 0, z)):
        cyl('holder', 0.52, 0.1, 'plastic', (0, 0.05, 0), seg=40, bevel=0.02)
        lathe('cell', [(0, 0.17), (0.4, 0.17), (0.44, 0.15), (0.455, 0.1), (0.455, 0.04), (0, 0.04)], 'nickel', seg=48)
        box('clip', (0.16, 0.03, 0.4), 'steel', (0, 0.185, 0.42), (0.1, 0, 0), bevel=0.008)
        decal('cr', 0.56, 0.42, (0, 0.1712, -0.04), color='#5b6478')
    # 24-pin power with sleeved cables leaving the board.
    with at((6.02, 0, -1.9)):
        box('atx', (0.42, 0.5, 2.3), 'plastic', (0, 0.25, 0), bevel=0.02)
        for k in range(12):
            for s in (-1, 1):
                za, xa = -1.03 + k * 0.187, s * 0.09
                m = 'crimson' if (k + (s > 0)) % 4 == 0 else 'rubber'
                tube('cable', [(xa, 0.48, za), (xa, 0.95, za), (0.3 + xa * 0.6, 1.5 + 0.02 * k, za + 0.02), (1.3, 1.95 + 0.05 * s, za * 0.9), (3.6, 1.5 + 0.05 * s, za * 0.75 - 0.3), (6.5, 1.1, za * 0.6 - 0.9)], 0.052, m, seg=8, n=6)
    # Front-panel headers.
    for k in range(9):
        for s in (0, 1):
            box('hdr', (0.026, 0.3, 0.026), 'gold', (-2.95 + k * 0.1 + 5.9, 0.15, 4.86 + s * 0.1), bevel=0.004, seg=1)
    box('hdrb', (1.0, 0.09, 0.24), 'plastic', (3.35, 0.045, 4.91), bevel=0.01)


def small_parts():
    for x, z, w, d, name, _ in L.CHIPS:
        with at((x, 0, z)):
            slab('ic', w, d, 0.1, 0.02, 'black', (0, 0.07, 0), bevel=0.012)
            pins(w, d, 6, 0.035, size=(0.03, 0.05, 0.055))
            decal('chip' + name, w * 0.86, w * 0.86 * 108 / 168, (0, 0.1213, 0), color='#aab3c9')
    for x, z, rot, kind in L.passives():
        with at((x, 0, z), (0, math.radians(rot), 0)):
            if kind == 'ic3':
                box('q', (0.09, 0.04, 0.055), 'black', (0, 0.03, 0), bevel=0.006, seg=1)
                for px, pz in ((-0.03, 0.036), (0.03, 0.036), (0, -0.036)):
                    box('ql', (0.016, 0.02, 0.026), 'tin', (px, 0.012, pz), bevel=0)
                continue
            body = dict(cap='tan', res='black', led='ceramic')[kind]
            h = dict(cap=0.045, res=0.026, led=0.03)[kind]
            box('smd', (0.066, h, 0.05), body, (0, h / 2 + 0.004, 0), bevel=0)
            for s in (-1, 1):
                box('end', (0.024, h + 0.002, 0.052), 'tin', (s * 0.043, h / 2 + 0.004, 0), bevel=0)
            if kind == 'led':
                box('lit', (0.036, 0.006, 0.034), 'led', (0, h + 0.006, 0), bevel=0)


def lights():
    cx, cz = L.CPU
    gx, gz = L.GPU
    light('top', 'base', 'AREA', (0.5, 6.5, -1.5), (0, 0, 0), 340, '#8fa4ff', 11, 6)
    light('back', 'base', 'AREA', (-3.5, 3.2, -9.0), (0, 0.2, 0), 260, '#5f7dff', 9, 2.2)
    light('warm', 'base', 'AREA', (9.5, 2.4, 4.0), (0.5, 0.2, 0), 150, '#ff9d6b', 4, 1.6)
    light('front', 'base', 'AREA', (-4.0, 4.5, 9.0), (-1, 0, 1), 110, '#a9b6ff', 6, 2)
    light('key', 'key', 'SPOT', (-3.4, 5.6, 3.4), (cx, 0, cz), 520, '#ffffff', 0.35, angle=44, blend=0.9)
    light('cpu', 'lamp', 'AREA', (cx, 1.7, cz), (cx, 0, cz), 26, '#ffffff', 1.3, 1.3)
    light('gpu', 'monitor', 'AREA', (gx, 1.6, gz), (gx, 0, gz), 40, '#ffffff', 1.5, 1.2)
    light('bank', 'neon', 'AREA', (L.BANK[0], 1.9, L.BANK[1] - 0.4), (*(L.BANK[0], 0), L.BANK[1]), 46, '#9fd2ff', 3.6, 1.6)
    light('optic', 'pc', 'AREA', (L.OPTIC[0] + 0.55, 1.2, L.OPTIC[1] + 0.6), (L.OPTIC[0], 0.1, L.OPTIC[1]), 14, '#5ee0a8', 0.7, 0.7)
    light('entry', 'lightning', 'AREA', (6.9, 0.9, -4.25), (0, 0.1, -3.4), 160, '#ffffff', 0.8, 0.9)


CAMS = {
    'over': ((4.9, 4.4, 6.4), (-0.2, 0, -0.4)),
    'cpu': ((0.9, 1.6, 2.0), (-0.6, 0.35, -0.8)),
    'canyon': ((2.75, 0.95, -4.7), (2.75, 0.7, 0.4)),
    'gpu': ((3.9, 1.15, 1.9), (1.4, 0.05, 3.5)),
    'bank': ((-3.85, 2.7, 5.9), (-3.85, 0, 2.75)),
    'net': ((-3.1, 1.25, -1.7), (-5.6, 0.45, -4.6)),
}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--art', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.TEXROOT[0] = os.path.join(a.art, '..', 'tex')
    CELLS.update(json.load(open(os.path.join(a.art, 'routes.json')))['cells'])
    materials()
    for fn in (board, cpu, chokes, capacitors, heatsinks, memory, gpu, bank, drive, chipset, connectors, small_parts, lights):
        fn()
    for name, (pos, target) in CAMS.items():
        camera(name, pos, target)
    bpy.context.scene['kit'] = json.dumps(dict(mats=kit.MATS, pivots={k: [list(r) for r in v] for k, v in kit.PIVOTS.items()}, keys=[]))
    tris = {}
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            tris[o.name.split('.')[0]] = tris.get(o.name.split('.')[0], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('tris', sum(tris.values()), sorted(tris.items(), key=lambda t: -t[1])[:14])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out))
