"""Floor plan of the motherboard the site flies over, in metres (x right,
z toward the viewer, y up). Real boards are about forty times smaller."""
import math
import random

W, D = 12.8, 10.4  # board size
CPU = (-0.6, -0.8)
GPU = (1.7, 3.35)
RAM_X = (1.75, 2.2, 3.3, 3.75)
RAM_Z = (-3.75, 1.35)
BANK = (-3.85, 2.95)  # one socketed chip per skill
BANK_COLS, BANK_ROWS, BANK_PITCH, CHIP = 5, 4, (0.8, 0.68), (0.6, 0.4)
SSD = (5.15, -1.7)
PCH = (5.1, 1.35)
OPTIC = (-5.35, -4.05)  # fibre transceiver, the way out
PORT = (5.75, -4.25)  # display connector, the way in
CELL = (4.75, 4.1)  # coin cell

CHOKES = [(-2.55, -2.75 + i * 0.62) for i in range(7)] + [(-1.75 + i * 0.62, -3.1) for i in range(5)]
CAPS = [(-2.1, -2.5 + i * 0.5) for i in range(8)] + [(-1.55 + i * 0.5, -2.55) for i in range(5)] + [(1.02, 0.85), (1.02, 0.4), (-0.85, 2.3), (-0.4, 2.3), (3.9, 2.35), (3.9, 2.85), (3.9, 3.35), (-5.7, 0.3), (-5.7, 0.75)]


def bank_slots():
    out = []
    for r in range(BANK_ROWS):
        for c in range(BANK_COLS):
            out.append((BANK[0] + (c - (BANK_COLS - 1) / 2) * BANK_PITCH[0], BANK[1] + (r - (BANK_ROWS - 1) / 2) * BANK_PITCH[1]))
    return out


# Footprints other traces must avoid: x0, z0, x1, z1.
def box(c, w, d):
    return (c[0] - w / 2, c[1] - d / 2, c[0] + w / 2, c[1] + d / 2)


KEEP_OUT = [
    box(CPU, 2.35, 2.35),
    box(GPU, 2.1, 2.1),
    *[box((x, sum(RAM_Z) / 2), 0.34, RAM_Z[1] - RAM_Z[0] + 0.5) for x in RAM_X],
    *[box(p, CHIP[0] + 0.12, CHIP[1] + 0.14) for p in bank_slots()],
    box(SSD, 0.95, 3.4),
    box(PCH, 1.45, 1.45),
    box(OPTIC, 1.0, 1.5),
    box(PORT, 1.1, 1.0),
    box(CELL, 1.1, 1.1),
    (-3.85, -3.1, -3.0, 1.35),
    (-2.1, -4.05, 1.1, -3.45),
    *[box(p, 0.5, 0.5) for p in CHOKES],
    # Room for the larger lettering.
    (-2.1, 1.5, 0.95, 1.9),
    (-5.2, 4.35, -2.5, 4.55),
    (-4.95, -4.6, -3.85, -4.36),
    (4.3, -3.66, 5.35, -3.42),
    (-4.5, 1.3, -2.3, 1.42),
]


def offset(points, d):
    """Parallel copy of a polyline at distance d, mitred at the bends."""
    out = []
    n = len(points)
    for i, (x, z) in enumerate(points):
        a = points[max(0, i - 1)]
        b = points[min(n - 1, i + 1)]
        if i in (0, n - 1):
            q, r = (points[0], points[1]) if i == 0 else (points[-2], points[-1])
            l = math.dist(q, r)
            nx, nz = -(r[1] - q[1]) / l, (r[0] - q[0]) / l
            out.append((x + nx * d, z + nz * d))
            continue
        l1, l2 = math.dist(a, (x, z)), math.dist((x, z), b)
        n1 = (-(z - a[1]) / l1, (x - a[0]) / l1)
        n2 = (-(b[1] - z) / l2, (b[0] - x) / l2)
        m = (n1[0] + n2[0], n1[1] + n2[1])
        k = d / max(0.2, (m[0] * n1[0] + m[1] * n1[1]))
        out.append((x + m[0] * k, z + m[1] * k))
    return out


def meander(points, seg, amp, pitch, count):
    """Length-matching squiggle inside one straight segment."""
    a, b = points[seg], points[seg + 1]
    l = math.dist(a, b)
    ux, uz = (b[0] - a[0]) / l, (b[1] - a[1]) / l
    nx, nz = -uz, ux
    start = (l - pitch * 2 * count) / 2
    mid, c = [], 0.028
    for i in range(count * 2):
        s, side = start + i * pitch, 1 if i % 2 == 0 else 0
        h0, h1 = (0, amp) if side else (amp, 0)
        s += pitch / 2
        for t, h in ((s - c, h0), (s, h0 + (c if side else -c)), (s, h1 - (c if side else -c)), (s + c, h1)):
            mid.append((a[0] + ux * t + nx * h, a[1] + uz * t + nz * h))
    return points[: seg + 1] + mid + points[seg + 1 :]


def bundle(points, n, pitch=0.062):
    return [offset(points, (i - (n - 1) / 2) * pitch) for i in range(n)]


def routes():
    """Traces that carry visible electricity: name -> polylines, all ending
    at the CPU (or leaving it, for the network)."""
    cx, cz = CPU
    out = {}
    # Display input: from the connector, around the memory, into the CPU.
    out['in'] = bundle([(5.3, -4.4), (4.35, -4.62), (0.75, -4.62), (0.25, -4.12), (0.25, -3.62), (0.05, -3.35), (0.05, -2.75), (-0.15, -2.45), (-0.15, cz - 1.0)], 4, 0.07)
    # Memory bus: eight lanes per pair of sticks, with matched lengths.
    lanes = []
    for k, (x, z) in enumerate(((1.62, -2.6), (1.62, -1.75), (1.62, -0.9), (1.62, -0.05))):
        for i, line in enumerate(bundle([(x, z), (1.25, z), (1.0, z + 0.25 if z < cz else z - 0.25), (cx + 0.98, z + 0.25 if z < cz else z - 0.25)], 6, 0.062)):
            lanes.append(meander(line, 0, 0.0, 0.05, 0) if i % 2 else line)
    out['ram'] = lanes
    # Graphics lanes.
    out['gpu'] = bundle([(GPU[0] - 0.3, GPU[1] - 0.95), (GPU[0] - 0.3, 1.95), (GPU[0] - 0.8, 1.45), (0.35, 1.45), (-0.25, 0.85), (-0.25, cz + 1.0)], 12, 0.062)
    # Power, broad and hot, from the regulators on two sides.
    out['power'] = [[(-2.3, z), (-1.95, z), (cx - 1.0, min(cz + 0.85, max(cz - 0.85, z * 0.55 - 0.35)))] for z in (-2.44, -1.82, -1.2, -0.58, 0.04, 0.66)]
    out['power'] += [[(x, -2.85), (x, -2.35), (min(cx + 0.85, max(cx - 0.85, x * 0.7 - 0.2)), cz - 1.0)] for x in (-1.44, -0.82, 0.42)]
    # One lane per skill chip: up its column, then a shared channel. The lanes
    # nest (rightmost column on the inside), so they never cross.
    chips = []
    for i, (x, z) in enumerate(bank_slots()):
        r, c = divmod(i, BANK_COLS)
        k = (BANK_COLS - 1 - c) * BANK_ROWS + (BANK_ROWS - 1 - r)
        lane = x + 0.34 + (r - 1.5) * 0.028
        top = BANK[1] - (BANK_ROWS / 2) * BANK_PITCH[1] - 0.12 - k * 0.03
        end = (cx - 0.88 + (19 - k) * 0.038, cz + 1.0)
        chips.append([(x + 0.29, z - 0.02), (lane, z - 0.02 - (lane - x - 0.29)), (lane, top + 0.08), (lane + 0.08, top), (end[0] - 0.08, top), (end[0], top - 0.08), end])
    out['chips'] = chips
    # Storage and chipset.
    out['pch'] = bundle([(PCH[0] - 0.72, PCH[1] + 0.35), (4.1, PCH[1] + 0.35), (3.85, 1.95), (2.6, 1.95), (2.35, 1.7), (1.35, 1.7), (0.55, 0.9), (0.55, 0.55), (cx + 1.0, 0.0)], 5, 0.055)
    # The way out: optical link to the network.
    out['net'] = bundle([(cx - 0.55, cz - 1.0), (cx - 0.55, -2.3), (-2.3, -3.45), (-2.3, -3.95), (-2.65, -4.3), (-4.8, -4.3)], 4, 0.07)
    return out


def walkers(seed=11):
    """Everyday traces that fill the board: random walks on a fine grid that
    turn by 45 degrees, never cross and end in a via."""
    rng = random.Random(seed)
    g = 0.056
    nx, nz = int(W / g), int(D / g)
    busy = [[False] * nz for _ in range(nx)]

    def block(x0, z0, x1, z1):
        for i in range(max(0, int((x0 + W / 2) / g)), min(nx, int((x1 + W / 2) / g) + 1)):
            for j in range(max(0, int((z0 + D / 2) / g)), min(nz, int((z1 + D / 2) / g) + 1)):
                busy[i][j] = True

    for k in KEEP_OUT:
        block(*k)
    for lines in routes().values():
        for line in lines:
            for a, b in zip(line, line[1:]):
                m = max(1, int(math.dist(a, b) / (g * 0.5)))
                for s in range(m + 1):
                    x, z = a[0] + (b[0] - a[0]) * s / m, a[1] + (b[1] - a[1]) * s / m
                    block(x - g * 0.6, z - g * 0.6, x + g * 0.6, z + g * 0.6)
    dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    lines = []

    def free(i, j):
        return 1 < i < nx - 2 and 1 < j < nz - 2 and not busy[i][j]

    for _ in range(5200):
        i, j, d = rng.randrange(nx), rng.randrange(nz), rng.randrange(8)
        if not free(i, j):
            continue
        group = rng.choice((1, 1, 2, 3, 5, 8))
        side = (d + 2) % 8
        starts = [(i + dirs[side][0] * k, j + dirs[side][1] * k) for k in range(group)]
        for i0, j0 in starts:
            if not free(i0, j0):
                break
            path, i1, j1, dd, run = [(i0, j0)], i0, j0, d, 0
            busy[i0][j0] = True
            limit = rng.randint(6, 46)
            r2 = random.Random(i * 7919 + j)  # neighbours in a group turn together
            while run < limit:
                if r2.random() < 0.12:
                    t = (dd + r2.choice((-1, 1))) % 8
                    if free(i1 + dirs[t][0], j1 + dirs[t][1]):
                        dd = t
                a, b = i1 + dirs[dd][0], j1 + dirs[dd][1]
                if not free(a, b) or (dirs[dd][0] and dirs[dd][1] and busy[a][j1] and busy[i1][b]):
                    break
                busy[a][b] = True
                path.append((a, b))
                i1, j1, run = a, b, run + 1
            if len(path) > 4:
                lines.append([(-W / 2 + (p + 0.5) * g, -D / 2 + (q + 0.5) * g) for p, q in path])
    return lines


def passives(seed=4):
    """Small surface-mounted parts: x, z, rotation, kind, label."""
    rng = random.Random(seed)
    out = []

    def row(x, z, n, dx, dz, rot, kind):
        for i in range(n):
            out.append((x + dx * i, z + dz * i, rot, kind))

    cx, cz = CPU
    for s in (-1, 1):
        row(cx - 0.95, cz + s * 1.36, 14, 0.146, 0, 90, 'cap')
        row(cx + s * 1.36, cz - 0.95, 14, 0, 0.146, 0, 'cap')
    gx, gz = GPU
    row(gx - 1.6, gz - 1.16, 22, 0.15, 0, 90, 'cap')
    row(gx - 1.6, gz + 1.2, 22, 0.15, 0, 90, 'res')
    for x, z in bank_slots():
        out.append((x - 0.36, z - 0.27, 0, 'cap'))
        out.append((x - 0.24, z - 0.27, 0, 'res'))
    row(4.5, -3.55, 9, 0.17, 0, 90, 'res')
    row(PCH[0] - 0.85, PCH[1] - 0.6, 8, 0, 0.17, 0, 'cap')
    row(-4.4, -2.9, 12, 0, 0.19, 0, 'res')
    row(-4.62, -2.9, 12, 0, 0.19, 0, 'cap')
    row(-5.5, -1.6, 9, 0, 0.21, 0, 'led')
    for _ in range(420):
        x, z = rng.uniform(-W / 2 + 0.3, W / 2 - 0.3), rng.uniform(-D / 2 + 0.3, D / 2 - 0.3)
        if any(a - 0.12 < x < c + 0.12 and b - 0.12 < z < d + 0.12 for a, b, c, d in KEEP_OUT):
            continue
        if any(math.dist((x, z), p[:2]) < 0.17 for p in out) or any(math.dist((x, z), p) < 0.3 for p in CAPS):
            continue
        out.append((round(x / 0.056) * 0.056, round(z / 0.056) * 0.056, rng.choice((0, 90)), rng.choice(('cap', 'res', 'cap', 'ic3'))))
    return [p for p in out if not any(math.dist(p[:2], q) < 0.22 for q in CAPS)]


# Small support chips: x, z, w, d, label lines.
CHIPS = [
    (-1.1, 4.45, 0.62, 0.44, 'BIOS', 'SK-OS 4.0'),
    (-0.4, 4.6, 0.44, 0.44, 'CLK', '25.000 MHz'),
    (4.75, 2.75, 0.6, 0.6, 'USB', 'HUB 3.2'),
    (5.6, 2.9, 0.4, 0.4, 'TPM', '2.0'),
    (-5.6, -2.35, 0.62, 0.62, 'NET', '10G PHY'),
    (-5.05, 1.05, 0.5, 0.36, 'SPI', 'FLASH'),
    (-3.45, -4.62, 0.5, 0.36, 'PWM', '12 PHASE'),
    (4.55, -4.3, 0.55, 0.55, 'DP', 'RECEIVER'),
]
