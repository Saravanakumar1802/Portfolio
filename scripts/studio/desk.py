"""Desk, screens and everything within reach."""
import math

from kit import at, box, cyl, define, grid, lathe, loft, part, raw, rrect, sellipse, slab, text, tube

TOP = 0.76
FONT = [None, None]  # lettering, handwriting


def materials():
    define('mat', '#151a30', 0.93, tex='scuba_suede', size=0.35, nrm=0.5, lm='tex', albedo=False, roughtex=False)
    define('stitch', '#b32535', 0.8)
    define('bezel', '#0b0c10', 0.42)
    define('screenMain', '#0b1020', 0.18, emit=1.0, screen=True, lm='none')
    define('screenSide', '#0b1020', 0.18, emit=1.0, screen=True, lm='none')
    define('lightbar', '#ffe9cf', 0.4, emit=9.0, glow='monitor')
    define('digits', '#ff4a5e', 0.4, emit=5.0, glow='decor')
    define('led', '#7cc4ff', 0.4, emit=6.0, glow='decor')
    define('keycase', '#1a2038', 0.36, 0.75)
    define('key', '#20284a', 0.55, keycap=True)
    define('keylight', '#ff6a7c', 0.5, emit=2.2, glow='decor')
    define('mousebody', '#e4e6ec', 0.36)
    define('rubber', '#0d0e11', 0.82)
    define('mug', '#b8202f', 0.22, coat=0.6)
    define('coffee', '#1a0b05', 0.08)
    define('cork', '#a87d52', 0.95)
    define('headcup', '#12141b', 0.4)
    define('cushion', '#1a1c24', 0.9, tex='brown_leather', size=0.3, nrm=0.6, albedo=False, roughtex=False)
    define('chrome', '#d6dae2', 0.08, 1.0)
    define('string', '#c8ccd6', 0.6)
    define('wire', '#30343f', 0.5)
    define('phone', '#0a0b0f', 0.15, coat=1.0)
    define('phonescreen', '#101a38', 0.1, emit=0.9, art='phone', lm='none')
    define('cloth', '#1c1f29', 0.95, tex='polar_fleece', size=0.12, nrm=0.8, albedo=False, roughtex=False)
    define('notecover', '#1d2747', 0.7, tex='brown_leather', size=0.3, nrm=0.5, albedo=False, roughtex=False)
    define('sticky', '#ffd45c', 0.9)
    define('sticky2', '#8fd0ff', 0.9)
    define('ink', '#161d45', 0.7)


def frame():
    slab('top', 1.7, 0.76, 0.03, 0.035, 'wood', (0.85, TOP - 0.015, -1.16), bevel=0.004, seg=3)
    for x in (0.22, 1.48):
        box('foot', (0.075, 0.028, 0.66), 'blacksteel', (x, 0.022, -1.16), bevel=0.006)
        for z in (-1.45, -0.87):
            cyl('glide', 0.022, 0.01, 'rubber', (x, 0.005, z), seg=20)
        box('leg0', (0.07, 0.36, 0.05), 'blacksteel', (x, 0.21, -1.16), bevel=0.004)
        box('leg1', (0.06, 0.36, 0.04), 'blacksteel', (x, 0.53, -1.16), bevel=0.004)
        box('arm', (0.05, 0.03, 0.62), 'blacksteel', (x, 0.713, -1.16), bevel=0.003)
        for z in (-1.38, -0.94):
            cyl('bolt', 0.007, 0.004, 'steel', (x, 0.696, z), seg=12)
    for z in (-1.2, -1.12):
        box('beam', (1.26, 0.034, 0.024), 'blacksteel', (0.85, 0.711, z), bevel=0.003)
    box('box', (0.26, 0.036, 0.07), 'blacksteel', (0.85, 0.71, -1.33), bevel=0.004)
    # height controller under the front edge
    with at((1.36, TOP - 0.043, -0.806)):
        box('ctl', (0.11, 0.024, 0.05), 'plastic', bevel=0.004)
        for i in range(4):
            cyl('btn', 0.0045, 0.003, 'steel', (-0.012 + i * 0.015, 0, 0.0255), (math.pi / 2, 0, 0), seg=14, bevel=0.0006)
        text('ctln', '076', 0.013, 'digits', loc=(-0.034, 0, 0.0254), depth=0.0001, font=FONT[0])
    # cable tray, power strip and a tidy bundle down to the socket
    for i in range(9):
        z = -1.5 + i * 0.012
        tube('tray', [(0.4, 0.69, z), (0.4, 0.62 + abs(i - 4) * 0.0035, z), (1.3, 0.62 + abs(i - 4) * 0.0035, z), (1.3, 0.69, z)], 0.0018, 'blacksteel', seg=5, smooth=False)
    box('strip', (0.36, 0.035, 0.05), 'plasticwhite', (0.72, 0.652, -1.45), bevel=0.005)
    for i, x in enumerate((0.6, 0.7, 0.8)):
        box('plug', (0.036, 0.03, 0.036), 'plastic', (x, 0.683, -1.45), bevel=0.005)
        tube('pc', [(x, 0.7, -1.45), (x + 0.02, 0.73, -1.47), (x + 0.1, 0.7, -1.5), (x + 0.22, 0.66, -1.49)], 0.0035, 'cable', seg=6)
    tube('main', [(0.55, 0.65, -1.45), (0.46, 0.63, -1.5), (0.3, 0.45, -1.555), (0.12, 0.4, -1.575), (0.045, 0.434, -1.572)], 0.0042, 'cable', seg=7)
    box('mplug', (0.036, 0.036, 0.03), 'plastic', (0.055, 0.434, -1.572), bevel=0.006)
    for k, (dz, r, m) in enumerate(((0, 0.004, 'cable'), (0.01, 0.0035, 'cable'), (0.019, 0.003, 'cablered'))):
        tube('tower', [(1.28, 0.66, -1.47 + dz), (1.42, 0.6 - k * 0.02, -1.5 + dz), (1.62, 0.36 - k * 0.03, -1.53 + dz), (1.8, 0.2, -1.5 + dz), (1.93, 0.3 + k * 0.03, -1.36), (1.97, 0.33 + k * 0.03, -1.29)], r, m, seg=7)
    box('ledstrip', (1.5, 0.004, 0.009), 'cove', (0.85, 0.727, -1.525), bevel=0)


def deskmat():
    with at((0.78, TOP + 0.0016, -1.0)):
        slab('mat', 0.92, 0.4, 0.003, 0.022, 'mat', bevel=0.0009)
        p = [(x, 0.0017, -y) for x, y in rrect(0.915, 0.395, 0.021, 8)]
        tube('stitch', p, 0.0011, 'stitch', seg=5, closed=True, smooth=False)


MR = 1.3  # monitor curve radius


def curve(x, back=0.0):
    a = x / MR
    return (MR * math.sin(a) + back * math.sin(a), MR - MR * math.cos(a) - back * math.cos(a))


def main_monitor():
    cx, cy, cz = 0.78, 1.1, -1.38
    W, H = 0.86, 0.37
    with at((cx, cy, cz)):
        n = 48

        def scr(u, v):
            x, z = curve((u - 0.5) * W)
            return (x, (v - 0.5) * H, z)

        with part('screenMain'):
            grid('screenMain', scr, n, 1, 'screenMain')
        # slim housing: one closed ring per column, thicker in the middle
        rings = []
        ow, top, bot = W + 0.012, H / 2 + 0.006, -H / 2 - 0.016
        for i in range(n + 1):
            t = i / n * 2 - 1
            x = t * ow / 2
            th = 0.013 + 0.034 * (1 - abs(t) ** 3.2) ** 0.8
            r = []
            for y, b in ((H / 2 - 0.0005, 0.0), (H / 2 - 0.0005, -0.003), (top - 0.002, -0.0034), (top, -0.001), (top, 0.008), (top - 0.004, 0.011), (top * 0.72, th * 0.9), (top * 0.4, th), (bot * 0.4, th), (bot * 0.72, th * 0.9), (bot + 0.004, 0.011), (bot, 0.008), (bot, -0.001), (bot + 0.002, -0.0034), (-H / 2 + 0.0005, -0.003), (-H / 2 + 0.0005, 0.0)):
                px, pz = curve(x, b)
                r.append((px, y, pz))
            rings.append(r)
        loft('house', rings, 'bezel', caps=False, closed=False, sharp=35)
        for s in (0, -1):  # side cheeks, closing the shell and its inner edge
            r = rings[s]
            f = tuple(range(16))
            raw('cheek', [(p[0], p[1], p[2]) for p in r], [f if s else f[::-1]], 'bezel', [(p[1], p[2]) for p in r], weighted=False)
        for s in (-1, 1):
            a, b = curve(s * (W / 2 - 0.0005), -0.003), curve(s * ow / 2, -0.0034)
            c = curve(s * (W / 2 - 0.0005), 0.0005)
            raw('lip', [(a[0], -H / 2, a[1]), (b[0], bot, b[1]), (b[0], top, b[1]), (a[0], H / 2, a[1]), (c[0], -H / 2, c[1]), (c[0], H / 2, c[1])], [(0, 1, 2, 3), (4, 0, 3, 5)], 'bezel', [(0, 0)] * 6, both=True, weighted=False)
        text('logo', 'AFTER HOURS', 0.0062, 'steel', loc=(0, -H / 2 - 0.0085, 0.0036), depth=0.0002, font=FONT[0])
        cyl('pwr', 0.0014, 0.001, 'led', (0.392, -H / 2 - 0.009, 0.0633), (math.pi / 2, 0, 0), seg=10, bevel=0)
        # back light ring, neck and base
        lathe('ring', [(0.066, 0), (0.074, 0.003), (0.08, 0), (0.066, 0)], 'led', (0, 0, -0.048), (math.pi / 2, 0, 0), seg=48)
        loft('neck', [[(x * k, y, z0 + z) for x, z in sellipse(0.036, 0.013, 4, 20)] for y, z0, k in ((0.03, -0.062, 1), (-0.05, -0.066, 1), (-0.2, -0.07, 1.05), (-0.328, -0.07, 1.25))], 'keycase')
        with at((0, -0.336, -0.03)):
            slab('mbase', 0.27, 0.2, 0.008, 0.02, 'keycase', bevel=0.002, seg=3)
        tube('mcab', [(0.06, -0.06, -0.05), (0.07, -0.16, -0.075), (0.045, -0.27, -0.1), (0.05, -0.33, -0.13), (0.03, -0.42, -0.16)], 0.003, 'cable', seg=6)
        # light bar on the top edge
        with at((0, H / 2 + 0.02, 0.016)):
            cyl('bar', 0.0095, 0.45, 'blacksteel', rot=(0, 0, math.pi / 2), seg=24, bevel=0.002)
            box('barl', (0.42, 0.002, 0.007), 'lightbar', (0, -0.0088, 0.0034), (0.4, 0, 0), bevel=0)
            box('clip', (0.05, 0.022, 0.03), 'blacksteel', (0, -0.003, -0.02), bevel=0.004)
            box('clip2', (0.05, 0.05, 0.012), 'blacksteel', (0, -0.026, -0.047), bevel=0.004)
        for dx, dy, m, r, lines in ((-0.431, 0.06, 'sticky', 0.05, ('TODO:', 'sleep')), (-0.429, -0.045, 'sticky2', -0.07, ("it's always", 'DNS'))):

            def paper(px, py, lift=0.0):  # stuck to the curved edge at the top, curling away below
                x, z = curve(dx + px * math.cos(r) - py * math.sin(r), -0.0045 - lift - 0.009 * max(0, 0.5 - py / 0.05) ** 2.5)
                return (x, dy + px * math.sin(r) + py * math.cos(r), z)

            grid('sticky', lambda u, v: paper((u - 0.5) * 0.05, (v - 0.5) * 0.05), 4, 6, m, toward='both')
            for i, line in enumerate(lines):
                size = min(0.021, 0.165 / len(line))
                text('ink', line, size, 'ink', depth=0, res=1, font=FONT[1], bend=lambda x, y: paper(x, y + 0.009 - 0.018 * i, 0.0008))


def side_monitor():
    with at((1.48, 1.14, -1.26), (0, -0.55, 0)):
        w, h = 0.3, 0.5
        with part('screenSide'):
            raw('screenSide', [(-w / 2, -h / 2, 0.0005), (w / 2, -h / 2, 0.0005), (w / 2, h / 2, 0.0005), (-w / 2, h / 2, 0.0005)], [(0, 1, 2, 3)], 'screenSide', [(0, 0), (1, 0), (1, 1), (0, 1)], weighted=False)
        for s in (-1, 1):
            box('sb', (0.007, h + 0.02, 0.016), 'bezel', (s * (w / 2 + 0.0034), 0, -0.004), bevel=0.0015)
            box('sb', (w, 0.01 if s > 0 else 0.014, 0.016), 'bezel', (0, s * (h / 2 + (0.0049 if s > 0 else 0.0069)), -0.004), bevel=0.0015)
        slab('sback', w + 0.008, h + 0.016, 0.022, 0.012, 'bezel', (0, 0, -0.02), (math.pi / 2, 0, 0), bevel=0.005, seg=3)
        box('smount', (0.09, 0.09, 0.03), 'plastic', (0, -0.02, -0.044), bevel=0.006)
        loft('sneck', [[(x, y, -0.066 + z) for x, z in sellipse(0.02, 0.011, 4, 20)] for y in (0.05, -0.1, -0.374)], 'keycase')
        lathe('sbase', [(0, 0.008), (0.092, 0.008), (0.098, 0.005), (0.1, 0.0), (0, 0)], 'keycase', (0, -0.38, -0.045), seg=48)


KEYS = []


def keyboard():
    """75% board: aluminium case, sculpted caps, volume knob, coiled cable."""
    u = 0.01905
    rows = [
        [('Esc', 1)] + [None, 0.25] + [(f'F{i}', 1) for i in range(1, 13)] + [('Del', 1)],
        [(c, 1) for c in '`1234567890-='] + [('Bksp', 2), ('Home', 1)],
        [('Tab', 1.5)] + [(c, 1) for c in 'QWERTYUIOP[]'] + [('\\', 1.5), ('PgUp', 1)],
        [('Caps', 1.75)] + [(c, 1) for c in "ASDFGHJKL;'"] + [('Enter', 2.25), ('PgDn', 1)],
        [('Shift', 2.25)] + [(c, 1) for c in 'ZXCVBNM,./'] + [('Shift', 1.75), ('\u2191', 1), ('End', 1)],
        [('Ctrl', 1.25), ('Win', 1.25), ('Alt', 1.25), ('Space', 6.25), ('Alt', 1), ('Fn', 1), ('Ctrl', 1), ('\u2190', 1), ('\u2193', 1), ('\u2192', 1)],
    ]
    W, D = 16 * u, 6.3 * u
    with at((0.78, TOP + 0.0045, -1.0), (0.085, 0, 0)):
        # case with a recessed key well
        slab('case', W + 0.016, D + 0.016, 0.014, 0.009, 'keycase', (0, 0.0085, 0), bevel=0.003, seg=3)
        slab('plate', W + 0.002, D + 0.002, 0.001, 0.003, 'rubber', (0, 0.0157, 0), bevel=0)
        box('glow', (W - 0.006, 0.0004, D - 0.006), 'keylight', (0, 0.0165, 0), bevel=0)
        for s in (-1, 1):
            box('rimx', (0.005, 0.007, D + 0.012), 'keycase', (s * (W / 2 + 0.0052), 0.0182, 0), bevel=0.0018)
            box('rimz', (W + 0.012, 0.007, 0.005), 'keycase', (0, 0.0182, s * (D / 2 + 0.0052)), bevel=0.0018)
        with part('keys'):
            idx = 0
            for r, row in enumerate(rows):
                x, z = 0.0, r * u + (0.3 * u if r else 0) + u / 2 - D / 2
                it = iter(row)
                for k in it:
                    if k is None:
                        x += next(it)
                        continue
                    label, w = k
                    if label == 'Del' and r == 0:
                        x = 14.0 - 0.25 + 0.0
                        x = 13.5
                    px = (x + w / 2 - 8) * u
                    keycap(idx, label, px, z, w * u, r)
                    KEYS.append(dict(id=idx, label=label, x=round(px, 5), z=round(z, 5), w=w, row=r))
                    x += w
                    idx += 1
        with part('knob', (7.35 * u, 0.0165, -D / 2 + 0.55 * u)):
            lathe('knob', [(0, 0.0125), (0.0068, 0.0125), (0.0082, 0.0112), (0.0085, 0.0)], 'steel', seg=36)
            box('kn', (0.0008, 0.0004, 0.0045), 'plastic', (0, 0.0127, -0.004), bevel=0)
    # coiled aviator cable
    pts, turns = [], 17
    for i in range(turns * 12 + 1):
        t = i / (turns * 12)
        a = t * turns * math.tau
        pts.append((0.6 + 0.012 * math.cos(a) - 0.02 * t, TOP + 0.0145 + 0.012 * math.sin(a), -1.13 - 0.15 * t))
    tube('coil', pts, 0.0021, 'cablered', seg=6, smooth=False)
    tube('coil1', [(0.66, TOP + 0.012, -1.062), (0.655, TOP + 0.008, -1.09), (0.62, TOP + 0.006, -1.115), (0.612, TOP + 0.0145, -1.13)], 0.0021, 'cablered', seg=6)
    tube('coil2', [(0.592, TOP + 0.0145, -1.28), (0.585, TOP + 0.004, -1.32), (0.6, TOP + 0.003, -1.45), (0.61, TOP - 0.02, -1.55)], 0.0021, 'cablered', seg=6)
    cyl('avi', 0.0065, 0.022, 'chrome', (0.588, TOP + 0.0075, -1.315), (math.pi / 2, 0, 0.1), seg=18)


def keycap(idx, label, x, z, w, row):
    g = 0.0007
    lift = (0.0013, 0.0009, 0.0004, 0.0, 0.0003, 0.0006)[row]
    tilt = (0.16, 0.12, 0.05, -0.02, -0.1, -0.12)[row]
    bw, bd = w - 2 * g, 0.01905 - 2 * g
    rings = []
    for y, iw, id_, r in ((0.0, 0, 0, 0.0012), (0.0062, 0.0042, 0.0034, 0.0018), (0.0074, 0.0054, 0.0046, 0.002), (0.0071, 0.0074, 0.0066, 0.0018)):
        rings.append([(x + px, 0.0175 + y + lift + (y > 0.001) * -pz * tilt, z + pz) for px, pz in rrect(bw - iw, bd - id_, r, 2)])
    accent = label in ('Esc', 'Enter')
    mod = len(label) > 1 and label not in ('Space',) and not accent
    ob = loft('key', rings, 'key', sharp=32)
    ob['tint'] = '#c22a3b' if accent else '#141930' if mod else '#2a3463'
    ob['key'] = idx


def mouse():
    with at((1.09, TOP + 0.0032, -0.985), (0, -0.12, 0)):
        rings = []
        for t, w, h in ((0.0, 0.018, 0.010), (0.03, 0.0245, 0.0155), (0.1, 0.028, 0.0205), (0.25, 0.0295, 0.0285), (0.45, 0.029, 0.0365), (0.62, 0.0295, 0.0385), (0.78, 0.0305, 0.034), (0.9, 0.0285, 0.024), (0.97, 0.022, 0.0145), (1.0, 0.012, 0.0075)):
            z = -0.062 + 0.124 * t
            rings.append([(x, max(0.0015, (y + 0.42) / 1.42 * h), z) for x, y in sellipse(w, 1, 2.7, 28)])
        loft('mouse', rings, 'mousebody', sharp=60)
        box('mgap', (0.0012, 0.004, 0.052), 'rubber', (0, 0.0268, -0.031), (0.37, 0, 0), bevel=0)
        cyl('wheel', 0.0095, 0.007, 'rubber', (0, 0.0235, -0.035), (0, 0, math.pi / 2), seg=24, bevel=0.0012)
        cyl('wheell', 0.0097, 0.0016, 'led', (0, 0.0235, -0.035), (0, 0, math.pi / 2), seg=24, bevel=0)
        for z in (-0.012, 0.012):
            box('mside', (0.0022, 0.006, 0.02), 'plastic', (-0.0282, 0.0205, z), (0, 0, 0.25), bevel=0.0009)


def mug():
    with at((1.385, TOP, -1.0)):
        cyl('coaster', 0.052, 0.005, 'cork', (0, 0.0025, 0), seg=40)
        with part('mug', (0, 0.005, 0), (0, 0.6, 0)):
            lathe('mug', [(0, 0.0), (0.034, 0.0), (0.0385, 0.004), (0.0405, 0.012), (0.041, 0.088), (0.0405, 0.0915), (0.0385, 0.0925), (0.0368, 0.0905), (0.0365, 0.086), (0.036, 0.012), (0.03, 0.007), (0, 0.007)], 'mug', seg=56, sharp=80)
            lathe('coffee', [(0, 0.0745), (0.0362, 0.0745)], 'coffee', seg=40)
            tube('handle', [(0.039, 0.074, 0), (0.054, 0.077, 0), (0.066, 0.066, 0), (0.068, 0.047, 0), (0.06, 0.029, 0), (0.0395, 0.02, 0)], 0.0058, 'mug', seg=12, flat=1.35)
            text('mugt', '</>', 0.024, 'plasticwhite', loc=(-0.0412, 0.047, 0), rot=(0, -math.pi / 2, 0), depth=0.0002, font=FONT[0])


def headphones():
    with at((1.6, TOP, -1.0), (0, -0.55, 0)):
        lathe('hbase', [(0, 0.012), (0.056, 0.012), (0.062, 0.009), (0.064, 0.0), (0, 0)], 'wood', seg=44, lm='vtx')
        cyl('hpole', 0.0065, 0.235, 'blacksteel', (0, 0.128, 0), seg=16)
        loft('hrest', [[(x, 0.249 + y * 0.012 - 0.35 * x * x / 0.02 * 0.02, z) for z, y in sellipse(0.021, 1, 3, 18)] for x in (-0.036, -0.02, 0, 0.02, 0.036)], 'wood', lm='vtx')
        band = [(0.087 * math.cos(a), 0.175 + 0.094 * math.sin(a), 0) for a in [math.pi * i / 22 for i in range(-1, 24)]]
        tube('hband', band, 0.0085, 'headcup', seg=14, smooth=False, flat=1.9)
        tube('hpad', [(x * 0.9, 0.175 + (y - 0.175) * 0.9, z) for x, y, z in band[6:-6]], 0.0085, 'cushion', seg=12, smooth=False, flat=1.7)
        for s in (-1, 1):
            tube('yoke', [(s * 0.087, 0.176, 0), (s * 0.093, 0.155, 0.0), (s * 0.096, 0.13, 0.0)], 0.0055, 'steel', seg=10)
            with at((s * 0.083, 0.122, 0), (0, 0, s * (math.pi / 2 + 0.05))):
                lathe('cup', [(0, -0.026), (0.026, -0.0255), (0.0385, -0.021), (0.043, -0.01), (0.043, 0.002), (0, 0.002)], 'headcup', seg=40, sharp=45)
                lathe('cupring', [(0.0275, -0.0262), (0.0302, -0.0272), (0.033, -0.0246)], 'feltred', seg=40)
                pts = [(0.031 * math.cos(a), 0.0125, 0.031 * math.sin(a)) for a in [i / 28 * math.tau for i in range(28)]]
                tube('cupcush', pts, 0.0125, 'cushion', seg=12, closed=True, smooth=False)


def cradle():
    """Newton's cradle; the site swings the balls."""
    with at((0.49, TOP, -1.255), (0, 0.05, 0)):
        slab('cbase', 0.15, 0.1, 0.012, 0.008, 'blacksteel', (0, 0.006, 0), bevel=0.002, seg=3)
        h, l, d = 0.135, 0.062, 0.038
        for s in (-1, 1):
            tube('cfr', [(-l, 0.01, s * d), (-l, h - 0.01, s * d), (-l + 0.0028, h - 0.003, s * d), (-l + 0.01, h, s * d), (l - 0.01, h, s * d), (l - 0.0028, h - 0.003, s * d), (l, h - 0.01, s * d), (l, 0.01, s * d)], 0.0026, 'chrome', seg=12, smooth=False)
        r = 0.0098
        for i in range(5):
            with part(f'ball{i}', ((i - 2) * r * 2.002, h, 0)):
                lathe('ball', [(r * math.sin(k / 16 * math.pi), -r * math.cos(k / 16 * math.pi) - (h - 0.034)) for k in range(17)], 'chrome', seg=28, sharp=180)
                for s in (-1, 1):
                    tube('str', [(0, -(h - 0.034) + r, 0), (0, 0, s * d)], 0.0006, 'string', seg=4, smooth=False)


def small_things():
    # phone face up on the mat's left edge
    with at((0.405, TOP + 0.0072, -0.9), (0, 0.22, 0)):
        slab('phone', 0.072, 0.148, 0.008, 0.012, 'phone', bevel=0.003, seg=3)
        raw('phonescr', [(-0.0338, 0.0042, 0.0715), (0.0338, 0.0042, 0.0715), (0.0338, 0.0042, -0.0715), (-0.0338, 0.0042, -0.0715)], [(0, 1, 2, 3)], 'phonescreen', [(0, 0), (1, 0), (1, 1), (0, 1)], weighted=False)
    # notebook with elastic band and a pen
    with at((1.5, TOP, -0.885), (0, -0.3, 0)):
        slab('nb0', 0.135, 0.19, 0.003, 0.006, 'notecover', (0, 0.0015, 0), bevel=0.001)
        slab('nb1', 0.129, 0.184, 0.0105, 0.004, 'paper', (0.001, 0.00825, 0), bevel=0.0006)
        slab('nb2', 0.135, 0.19, 0.003, 0.006, 'notecover', (0, 0.015, 0), bevel=0.001)
        box('nbe', (0.005, 0.0186, 0.1915), 'stitch', (0.052, 0.0082, 0), bevel=0.0006)
        with at((-0.012, 0.0208, 0.012), (0, 0.5, math.pi / 2)):
            lathe('pen', [(0.0003, -0.07), (0.0019, -0.064), (0.0042, -0.054), (0.0044, 0.03), (0.0046, 0.031), (0.0046, 0.066), (0.003, 0.069), (0, 0.0695)], 'keycase', seg=18, sharp=40)
            lathe('penr', [(0.0047, 0.029), (0.0048, 0.0305), (0.0047, 0.032)], 'brass', seg=18)
    # soundbar beneath the main screen
    with at((0.78, TOP, -1.36)):
        slab('sbar', 0.44, 0.075, 0.056, 0.02, 'plastic', (0, 0.034, 0), bevel=0.006, seg=3)
        slab('sbarf', 0.436, 0.0765, 0.044, 0.02, 'cloth', (0, 0.034, 0.0008), bevel=0.002)
        for x in (-0.18, 0.18):
            box('sbft', (0.03, 0.008, 0.05), 'rubber', (x, 0.004, 0), bevel=0.002)
        cyl('sbl', 0.0013, 0.001, 'led', (0.2, 0.034, 0.0392), (math.pi / 2, 0, 0), seg=8, bevel=0)


def build():
    frame()
    deskmat()
    main_monitor()
    side_monitor()
    keyboard()
    mouse()
    mug()
    headphones()
    cradle()
    small_things()
