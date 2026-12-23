"""Gaming PC: tempered-glass side, full interior, spinning RGB fans."""
import math

from kit import at, box, cyl, define, grid, lathe, part, text, tube
from desk import FONT

W, H, D = 0.225, 0.47, 0.44
POS = (2.03, 0.0, -1.06)


def materials():
    define('case', '#0e1016', 0.45, 0.55, lm='tex')
    define('pcb', '#0b1418', 0.5)
    define('trace', '#1c3a3a', 0.4, 0.4)
    define('sink', '#30343e', 0.35, 0.85)
    define('gpu', '#171a22', 0.38, 0.4)
    define('rgb', '#8f6bff', 0.4, emit=4.5, glow='pc')
    define('rgb2', '#3fd0ff', 0.4, emit=5.0, glow='pc')
    define('blade', '#5a6072', 0.45, spec=0.6)
    define('cap', '#b8bcc8', 0.3, 0.9)
    define('glass', '#0b1020', 0.04, glass=True, lm='none')
    define('ram', '#1b2032', 0.35, 0.6)


def fan(name, r, loc, rot, blades=9, ring='rgb'):
    with at(loc, rot):
        d = 0.024
        lathe(name + 'o', [(r + 0.0035, -d / 2), (r + 0.0035, d / 2), (r - 0.001, d / 2), (r - 0.001, -d / 2), (r + 0.0035, -d / 2)], 'gpu', rot=(math.pi / 2, 0, 0), seg=44)
        lathe(name + 'l', [(r + 0.002, d / 2 + 0.0006), (r - 0.0025, d / 2 + 0.0012), (r - 0.0032, d / 2 - 0.004)], ring, rot=(math.pi / 2, 0, 0), seg=44)
        for k in range(4):
            a = k * math.pi / 2 + 0.4
            tube(name + 's', [(0, 0, -d / 2 + 0.001), (r * math.cos(a), r * math.sin(a), -d / 2 + 0.001)], 0.002, 'gpu', seg=5, smooth=False)
        with part(name, (0, 0, 0)):
            lathe('hub', [(0, 0.0095), (0.0135, 0.0095), (0.0165, 0.007), (0.0168, -0.008), (0, -0.008)], 'gpu', rot=(math.pi / 2, 0, 0), seg=28)
            lathe('hubl', [(0.0095, 0.0098), (0.0122, 0.0098)], ring, rot=(math.pi / 2, 0, 0), seg=28)
            for b in range(blades):
                a0 = b / blades * math.tau

                def fn(u, v, a0=a0):
                    rr = 0.0162 + (r - 0.0195) * v
                    sweep = 0.35 * v * v
                    a = a0 + (u - 0.5) * (0.62 - 0.14 * v) + sweep
                    return (rr * math.cos(a), rr * math.sin(a), (u - 0.5) * 0.0155 * (1 - 0.35 * v) + 0.0025 * math.sin(u * math.pi))

                grid('blade', fn, 4, 4, 'blade', toward='both')


def build(pos=POS, rot=0.0):
    with at(pos, (0, rot, 0)):
        t, f = 0.0035, 0.012
        for x in (-0.085, 0.085):
            for z in (-0.17, 0.17):
                cyl('ft', 0.016, f, 'rubber', (x, f / 2, z), seg=18)
                lathe('ftr', [(0.0165, 0.004), (0.0172, 0.006), (0.0165, 0.008)], 'steel', (x, 0, z), seg=18)
        y0, y1 = f, H
        h = y1 - y0
        cy = (y0 + y1) / 2
        box('bot', (W, t, D), 'case', (0, y0 + t / 2, 0), bevel=0.001)
        box('topp', (W, t, D), 'case', (0, y1 - t / 2, 0), bevel=0.0015)
        box('sideR', (t, h, D), 'case', (W / 2 - t / 2, cy, 0), bevel=0.001)
        box('rear', (W, h, t), 'case', (0, cy, -D / 2 + t / 2), bevel=0.001)
        for i in range(5):  # top vent bars and rear slots
            box('vent', (W - 0.06, 0.003, 0.010), 'rubber', (0, y1 + 0.0004, -0.1 + i * 0.05), bevel=0.001)
        for x in (-W / 2 + 0.006, W / 2 - 0.006):  # corner posts
            for z in (-D / 2 + 0.006, D / 2 - 0.006):
                box('post', (0.012, h, 0.012), 'case', (x, cy, z), bevel=0.002)
        for s in (1, -1):
            box('rail', (0.008, 0.012, D), 'case', (-W / 2 + 0.004, cy + s * (h / 2 - 0.006), 0), bevel=0.002)
        # mesh front with three intake fans
        zf = D / 2
        for s in (-1, 1):
            box('ff', (0.013, h, 0.016), 'case', (s * (W / 2 - 0.0065), cy, zf + 0.004), bevel=0.003)
            box('ff', (W, 0.013, 0.016), 'case', (0, cy + s * (h / 2 - 0.0065), zf + 0.004), bevel=0.003)
        nx, ny = 17, 38
        for i in range(nx):
            x = (i / (nx - 1) - 0.5) * (W - 0.03)
            box('mesh', (0.0016, h - 0.026, 0.0012), 'case', (x, cy, zf + 0.006), bevel=0, lm='vtx')
        for j in range(ny):
            y = cy + (j / (ny - 1) - 0.5) * (h - 0.03)
            box('mesh', (W - 0.026, 0.0016, 0.0012), 'case', (0, y, zf + 0.0062), bevel=0, lm='vtx')
        for i in range(3):
            fan(f'fanF{i}', 0.0615, (0, y0 + 0.079 + i * 0.15, zf - 0.03), (0, 0, 0), ring='rgb' if i != 1 else 'rgb2')
        fan('fanR', 0.056, (0.005, y1 - 0.1, -D / 2 + 0.022), (0, 0, 0), ring='rgb')
        cyl('pbtn', 0.006, 0.003, 'rgb2', (W / 2 - 0.03, y1 + 0.001, D / 2 - 0.03), seg=20)
        # PSU shroud
        sh = 0.098
        box('shroud', (W - 0.02, 0.003, D - 0.075), 'case', (0.006, y0 + sh, -0.032), bevel=0.001)
        box('shroudf', (0.003, sh, D - 0.075), 'case', (-W / 2 + 0.018, y0 + sh / 2, -0.032), bevel=0.001)
        text('shrt', 'AFTER HOURS', 0.017, 'steel', loc=(-W / 2 + 0.0162, y0 + 0.05, -0.02), rot=(0, -math.pi / 2, 0), depth=0.0003, font=FONT[0])
        # motherboard on the right-hand tray, facing the glass
        with at((W / 2 - 0.022, y0 + sh + 0.018, -0.205), (0, -math.pi / 2, 0)):
            motherboard()
        # graphics card, sagging a hair like they all do
        with at((0.008, y0 + sh + 0.105, -0.06), (0.006, 0, 0)):
            box('gbody', (0.125, 0.036, 0.295), 'gpu', (0, 0, 0), bevel=0.006, seg=3)
            box('gback', (0.122, 0.003, 0.288), 'sink', (0, 0.0195, 0), bevel=0.001)
            for i in range(7):
                box('gslit', (0.05, 0.001, 0.004), 'rubber', (0.02, 0.0213, 0.07 + i * 0.009), bevel=0)
            text('gtxt', 'SK / 24 GB', 0.017, 'plasticwhite', loc=(-0.012, 0.0213, -0.03), rot=(-math.pi / 2, 0, -math.pi / 2), depth=0.0002, font=FONT[0])
            box('gled', (0.002, 0.005, 0.2), 'rgb2', (-0.0627, 0.006, 0.02), bevel=0.0006)
            text('gside', 'GEOMETRY', 0.012, 'plasticwhite', loc=(-0.0629, -0.007, -0.04), rot=(0, -math.pi / 2, 0), depth=0.0002, font=FONT[0])
            for i in range(3):
                fan(f'fanG{i}', 0.043, (-0.004, -0.0205, -0.097 + i * 0.096), (math.pi / 2, 0, 0), blades=11, ring='rgb2')
        # power leads, combed and gently bowed
        for i in range(8):
            z = 0.085 + i * 0.0052
            tube('lead', [(0.088, y0 + sh + 0.2 + i * 0.0045, 0.05), (0.055, y0 + sh + 0.198 + i * 0.0045, z), (0.05, y0 + sh + 0.09, z + 0.012), (0.075, y0 + sh + 0.004, z + 0.01)], 0.0019, 'cablered' if i % 3 == 0 else 'cable', seg=6)
        for i in range(6):
            x = -0.03 + i * 0.0052
            tube('glead', [(x, y0 + sh + 0.123, 0.0), (x, y0 + sh + 0.15, 0.018), (x + 0.012, y0 + sh + 0.13, 0.098), (x + 0.02, y0 + sh + 0.02, 0.118), (x + 0.02, y0 + sh, 0.116)], 0.0019, 'cablered' if i % 2 else 'cable', seg=6)
        # radiator in the roof with its tubes
        box('rad', (0.12, 0.027, 0.32), 'rubber', (0.01, y1 - 0.02, -0.03), bevel=0.003)
        for i in range(40):
            box('fin', (0.112, 0.024, 0.0012), 'sink', (0.01, y1 - 0.0205, -0.18 + i * 0.0077), bevel=0)
        for k, dz in enumerate((-0.012, 0.012)):
            tube('hose', [(0.064, y0 + sh + 0.215, -0.088 + dz), (0.018 - 0.01 * k, y0 + sh + 0.225, -0.078 + dz), (0.002 - 0.012 * k, y0 + sh + 0.262, 0.0 + dz * 1.4), (0.0, y1 - 0.055, 0.075 + dz * 1.5), (0.0, y1 - 0.03, 0.09 + dz * 1.5)], 0.0062, 'rubber', seg=12)
        box('strip1', (0.004, 0.004, D - 0.06), 'rgb', (W / 2 - 0.012, y1 - 0.012, 0), bevel=0)
        box('strip2', (0.004, h - sh - 0.03, 0.004), 'rgb', (W / 2 - 0.02, y0 + sh + (h - sh) / 2, D / 2 - 0.062), bevel=0)
        # tempered glass with four thumbscrews
        with part('pcGlass', (-W / 2 - 0.0022, cy, 0)):
            box('glass', (0.004, h - 0.004, D - 0.004), 'glass', bevel=0.0012, lm='none')
        for y in (y0 + 0.02, y1 - 0.02):
            for z in (-D / 2 + 0.02, D / 2 - 0.02):
                cyl('screw', 0.0075, 0.007, 'steel', (-W / 2 - 0.006, y, z), (0, 0, math.pi / 2), seg=24, bevel=0.001)


def motherboard():
    """Origin at the lower rear corner; x runs to the front, y up, z out."""
    w, h = 0.244, 0.3
    box('mb', (w, h, 0.0022), 'pcb', (w / 2, h / 2, 0), bevel=0)
    for i in range(26):  # etched runs between the socket, memory and slots
        x = 0.1 + i * 0.0044
        tube('tr', [(x, 0.02, 0.0013), (x, 0.09 + (i % 7) * 0.006, 0.0013), (x - 0.02, 0.115 + (i % 7) * 0.006, 0.0013), (x - 0.02, 0.17, 0.0013)], 0.0004, 'trace', seg=4, smooth=False)
    box('io', (0.045, 0.15, 0.032), 'gpu', (0.024, 0.213, 0.017), bevel=0.005, seg=3)
    box('iol', (0.003, 0.12, 0.003), 'rgb', (0.047, 0.213, 0.03), bevel=0)
    for i in range(9):
        box('vrm', (0.13, 0.0028, 0.02), 'sink', (0.115, 0.272 + i * 0.003, 0.011), bevel=0)
        box('vrm2', (0.0028, 0.09, 0.02), 'sink', (0.052 + i * 0.003, 0.215, 0.011), bevel=0)
    # pump head over the CPU
    with at((0.118, 0.198, 0.002)):
        box('sock', (0.062, 0.062, 0.008), 'sink', (0, 0, 0.004), bevel=0.002)
        lathe('pump', [(0, 0.044), (0.0255, 0.044), (0.029, 0.0415), (0.0295, 0.0), (0, 0)], 'gpu', rot=(math.pi / 2, 0, 0), seg=44)
        lathe('pumpl', [(0.0262, 0.0436), (0.0288, 0.0424), (0.0299, 0.0395)], 'rgb2', rot=(math.pi / 2, 0, 0), seg=44)
        text('pumpt', '</>', 0.021, 'rgb2', loc=(0, 0, 0.0443), depth=0.0002, font=FONT[0])
        for a in range(4):
            cyl('pscr', 0.0035, 0.012, 'steel', (0.026 * (1 if a % 2 else -1), 0.026 * (1 if a // 2 else -1), 0.01), (math.pi / 2, 0, 0), seg=12)
    for i in range(4):  # memory
        x = 0.176 + i * 0.0088
        box('ram', (0.0055, 0.134, 0.034), 'ram', (x, 0.2, 0.019), bevel=0.0008)
        box('raml', (0.0058, 0.13, 0.006), 'rgb' if i % 2 else 'rgb2', (x, 0.2, 0.038), bevel=0.0016)
    box('atx', (0.012, 0.055, 0.012), 'rubber', (0.232, 0.2, 0.007), bevel=0.001)
    for y in (0.03, 0.105):
        box('m2', (0.09, 0.024, 0.006), 'sink', (0.12, y, 0.004), bevel=0.0012)
        box('pci', (0.1, 0.007, 0.011), 'rubber', (0.12, y - 0.022, 0.006), bevel=0.0008)
    box('chip', (0.05, 0.05, 0.008), 'sink', (0.2, 0.06, 0.005), bevel=0.002)
    for i in range(16):
        cyl('capc', 0.0031, 0.008, 'cap', (0.082 + i * 0.0062, 0.142 - (i % 2) * 0.006, 0.005), (math.pi / 2, 0, 0), seg=12, bevel=0.0005)
    for i in range(10):
        cyl('capd', 0.0026, 0.007, 'cap', (0.018 + (i % 5) * 0.007, 0.05 + (i // 5) * 0.012, 0.0045), (math.pi / 2, 0, 0), seg=10, bevel=0.0005)
