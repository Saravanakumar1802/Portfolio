"""Paints the board as distance fields, which stay razor sharp however close
the camera flies: copper traces, bare gold pads and white silkscreen.

  python pcb.py mesh-font.ttf mono-font.ttf <out dir>

Writes pcb.png (R copper, G gold, B silkscreen), print.png (labels etched on
the parts), pcb-color.png (flat colour, for light bouncing in the bake) and
routes.json (paths the electricity follows).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L  # noqa: E402

FONT, MONO, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
PX = 200  # final pixels per metre
SS = 2  # paint larger, then shrink
SPREAD = 7.0  # distance range in final pixels
S = PX * SS
SIZE = (round(L.W * S), round(L.D * S))


def pt(x, z):
    return ((x + L.W / 2) * S, (z + L.D / 2) * S)


def field(im):
    """Signed distance to the painted shape, 0.5 on its edge."""
    a = np.asarray(im) > 127
    d = distance_transform_edt(a) - distance_transform_edt(~a)
    small = Image.fromarray(d.astype(np.float32)).resize((im.size[0] // SS, im.size[1] // SS), Image.BOX)
    return np.clip(np.asarray(small) / SS / SPREAD * 0.5 + 0.5, 0, 1)


def polyline(draw, line, width):
    p = [pt(*q) for q in line]
    w = max(1, round(width * S))
    draw.line(p, fill=255, width=w, joint='curve')
    r = w / 2
    for x, y in (p[0], p[-1]):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=255)


copper, gold, holes, silk = (Image.new('L', SIZE) for _ in range(4))
dc, dg, dh, ds = (ImageDraw.Draw(i) for i in (copper, gold, holes, silk))


def via(x, z, r=0.03):
    X, Y = pt(x, z)
    R = r * S
    dg.ellipse((X - R, Y - R, X + R, Y + R), fill=255)
    R *= 0.45
    dh.ellipse((X - R, Y - R, X + R, Y + R), fill=255)


def pad(x0, z0, x1, z1):
    a, b = pt(x0, z0), pt(x1, z1)
    dg.rounded_rectangle((*a, *b), radius=0.008 * S, fill=255)


def outline(x0, z0, x1, z1, w=0.012):
    ds.rounded_rectangle((*pt(x0, z0), *pt(x1, z1)), radius=0.03 * S, outline=255, width=max(2, round(w * S)))


def label(x, z, body, size, font=FONT, anchor='mm', rot=0):
    f = ImageFont.truetype(font, round(size * S))
    if not rot:
        ds.text(pt(x, z), body, fill=255, font=f, anchor=anchor)
        return
    w, h = f.getbbox(body)[2:]
    t = Image.new('L', (w + 8, h + 8))
    ImageDraw.Draw(t).text((4, 4), body, fill=255, font=f)
    t = t.rotate(rot, expand=True)
    X, Y = pt(x, z)
    silk.paste(255, (round(X - t.size[0] / 2), round(Y - t.size[1] / 2)), t)


routes = L.routes()
WIDTH = dict(power=0.09, chips=0.017, net=0.034, **{'in': 0.034})
for name, lines in routes.items():
    for line in lines:
        polyline(dc, line, WIDTH.get(name, 0.03))
for line in L.walkers():
    polyline(dc, line, 0.026)
    via(*line[0], 0.024)
    via(*line[-1], 0.024)

parts = L.passives()
for n, (x, z, rot, kind) in enumerate(parts):
    a, b = (0.052, 0.03) if rot == 0 else (0.03, 0.052)
    if rot == 0:
        pad(x - a - 0.012, z - b, x - a + 0.028, z + b)
        pad(x + a - 0.028, z - b, x + a + 0.012, z + b)
    else:
        pad(x - a, z - b - 0.012, x + a, z - b + 0.028)
        pad(x - a, z + b - 0.028, x + a, z + b + 0.012)
    if n % 3 == 0:
        label(x + (0.0 if rot == 0 else 0.085), z + (0.07 if rot == 0 else 0.0), f"{dict(cap='C', res='R', led='D', ic3='Q')[kind]}{100 + n}", 0.045, MONO)
for x, z in L.CAPS:
    X, Y = pt(x, z)
    R = 0.2 * S
    ds.ellipse((X - R, Y - R, X + R, Y + R), outline=255, width=round(0.012 * S))
    label(x - 0.2, z - 0.2, '+', 0.09)
for i, (x, z) in enumerate(L.CHOKES):
    label(x + (0 if i > 6 else -0.33), z + (-0.34 if i > 6 else 0), f'L{i + 1}', 0.07, MONO)
for n, (x, z, w, d, name, _) in enumerate(L.CHIPS):
    outline(x - w / 2 - 0.09, z - d / 2 - 0.09, x + w / 2 + 0.09, z + d / 2 + 0.09)
    label(x - w / 2 - 0.02, z - d / 2 - 0.15, f'U{11 + n}', 0.06, MONO)
    for k in range(6):
        t = -0.4 + k * 0.16
        for s in (-1, 1):
            pad(x + t * w - 0.014, z + s * (d / 2 + 0.03) - 0.03, x + t * w + 0.014, z + s * (d / 2 + 0.03) + 0.03)

cx, cz = L.CPU
outline(cx - 1.24, cz - 1.24, cx + 1.24, cz + 1.24, 0.016)
label(cx - 1.05, cz + 1.32, 'CPU0', 0.11)
for i in range(4):
    label(L.RAM_X[i], L.RAM_Z[1] + 0.42, f"DIMM_{'AB'[i // 2]}{i % 2 + 1}", 0.075, MONO)
gx, gz = L.GPU
outline(gx - 1.78, gz - 1.28, gx + 1.78, gz + 1.32, 0.016)
label(gx - 1.52, gz + 1.42, 'GPU0', 0.11)
bx0, bz0 = L.BANK[0] - 2.1, L.BANK[1] - 1.42
outline(bx0, bz0, bx0 + 4.15, bz0 + 2.85, 0.016)
label(L.BANK[0], bz0 + 2.98, 'TOOLKIT  ·  ONE SOCKET PER SKILL', 0.1)
for i, (x, z) in enumerate(L.bank_slots()):
    label(x + 0.16, z + 0.275, f'S{i + 1:02d}', 0.05, MONO)
label(L.PCH[0], L.PCH[1] + 0.86, 'CHIPSET', 0.08, MONO)
label(L.SSD[0], L.SSD[1] + 1.86, 'M2_1', 0.08, MONO)
label(L.OPTIC[0] + 0.95, L.OPTIC[1] - 0.42, 'OPTICAL OUT', 0.09)
label(L.PORT[0] - 0.95, L.PORT[1] + 0.49, 'DISPLAY IN', 0.09)
label(-0.86, 1.66, 'AFTER HOURS  B1', 0.2)
label(-0.86, 1.86, 'REV 4.0   DESIGNED & BUILT BY SARAVANA KUMAR', 0.058, MONO)
label(-0.5, 0.77, 'CAUTION  RUNS ON COFFEE', 0.06, MONO)
label(6.3, 0.0, 'TAMIL NADU, INDIA', 0.07, MONO, rot=90)
for x, z in ((-6.05, -4.85), (6.05, -4.85), (-6.05, 4.85), (6.05, 4.85), (-6.05, -0.1), (2.75, 1.78)):
    X, Y = pt(x, z)
    R = 0.17 * S
    dg.ellipse((X - R, Y - R, X + R, Y + R), fill=255)
    R = 0.085 * S
    dh.ellipse((X - R, Y - R, X + R, Y + R), fill=255)

# Drilled holes read as gaps in the gold; silkscreen never prints over pads.
gold = Image.fromarray(np.where(np.asarray(holes) > 127, 0, np.asarray(gold)).astype(np.uint8))
near = distance_transform_edt(np.asarray(gold) < 128) < 0.012 * S
silk = Image.fromarray(np.where(near, 0, np.asarray(silk)).astype(np.uint8))
C, G, K = field(copper), field(gold), field(silk)
Image.fromarray((np.dstack([C, G, K]) * 255).round().astype(np.uint8)).save(os.path.join(OUT, 'pcb.png'))

edge = lambda f: np.clip((f - 0.5) * SPREAD * 2 + 0.5, 0, 1)[..., None]  # noqa: E731
rgb = np.array([12, 20, 48.0]) * (1 - edge(C)) + np.array([24, 40, 92.0]) * edge(C)
rgb = rgb * (1 - edge(G)) + np.array([196, 150, 70.0]) * edge(G)
rgb = rgb * (1 - edge(K)) + np.array([214, 220, 236.0]) * edge(K)
Image.fromarray(rgb.astype(np.uint8)).resize((1536, round(1536 * L.D / L.W)), Image.LANCZOS).save(os.path.join(OUT, 'pcb-color.png'))

# ------------------------------------------------------------------ labels
N = 1024
atlas = Image.new('L', (N * 2, N * 2))
da = ImageDraw.Draw(atlas)
cells = {}


def cell(name, x, y, w, h, rows):
    """rows: (text, height, font, dy, dx) from the centre of the cell. A text
    wider than its cell would run onto the next label."""
    for body, size, font, dy, *dx in rows:
        f = ImageFont.truetype(font, size * 2)
        assert f.getlength(body) <= (w - 2 * abs(sum(dx))) * 2, f'{name}: "{body}" does not fit'
        da.text(((x + w / 2 + sum(dx)) * 2, (y + h / 2 + dy) * 2), body, fill=255, font=f, anchor='mm')
    cells[name] = [x / N, y / N, (x + w) / N, (y + h) / N]


cell('cpu', 0, 0, 512, 512, [('SARAVANA', 74, FONT, -120), ('KUMAR', 74, FONT, -48), ('FULL-STACK CORE', 30, MONO, 40), ('2.3 YEARS  ·  REACT / NODE / AI', 19, MONO, 92), ('SK1802', 24, MONO, 146), ('MADE IN TAMIL NADU, INDIA', 17, MONO, 184)])
cell('gpu', 512, 0, 256, 256, [('RENDERS', 40, FONT, -40), ('IDEAS', 40, FONT, 4), ('GX-60FPS', 18, MONO, 56)])
cell('pch', 768, 0, 256, 256, [('after', 60, FONT, -30), ('hours', 60, FONT, 30)])
cell('ssd', 512, 256, 512, 128, [('EXPERIENCE  2 TB', 40, FONT, -14), ('NVMe  ·  read / write / ship', 19, MONO, 30)])
cell('ram', 512, 384, 512, 96, [('MEMORY  ·  WORK EXPERIENCE  ·  DDR', 18, MONO, 0, 36)])
for i, (_, _, _, _, a, b) in enumerate(L.CHIPS):
    cell('chip' + a, (i % 6) * 170, 512 + (i // 6) * 110, 168, 108, [(a, 40, FONT, -14), (b, 16, MONO, 26)])
for i, t in enumerate(('R30', 'R15', '820', '16V', 'K4D8', 'GDDR')):
    cell(t, (i % 6) * 170, 740, 168, 80, [(t, 40, MONO, 0)])
cell('cr', 0, 830, 256, 190, [('3V', 64, FONT, -20), ('CR2032', 30, MONO, 44)])
P = field(atlas)
Image.fromarray((P * 255).round().astype(np.uint8)).save(os.path.join(OUT, 'print.png'))

flat = {k: [[[round(x, 4), round(z, 4)] for x, z in line] for line in v] for k, v in routes.items()}
json.dump(dict(routes=flat, slots=[[round(v, 4) for v in s] for s in L.bank_slots()], chip=L.CHIP, size=[L.W, L.D], cells=cells), open(os.path.join(OUT, 'routes.json'), 'w'), separators=(',', ':'))
print('board', copper.size, '->', C.shape[::-1], 'routes', {k: len(v) for k, v in routes.items()}, 'parts', len(parts))
