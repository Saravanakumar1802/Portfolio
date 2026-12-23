"""Outlines that both the painted textures and the models need: the site's own
mark and the guitar. Plain data, x to the right and y up."""
import numpy as np

# The mark, one unit high: an S, a text cursor and a less-than sign, which
# together read SK. Every slope is 40 degrees and every end is cut upright.
MARK = dict(
    s=[(0, 1), (0, 0.6296), (0.42, 0.2772), (0.42, 0.2), (0, 0.2), (0, 0), (0.62, 0), (0.62, 0.3704), (0.2, 0.7228), (0.2, 0.8), (0.62, 0.8), (0.62, 1)],
    cursor=[(0.74, 0), (0.94, 0), (0.94, 1), (0.74, 1)],
    less=[(1.0, 0.48), (1.572, 0), (1.572, 0.261), (1.287, 0.5), (1.572, 0.739), (1.572, 1), (1.0, 0.52)],
)
MARK_WIDTH = 1.572


def mark(height, x=0.0, y=0.0):
    """The mark's three pieces, centred on (x, y)."""
    return {k: [((a - MARK_WIDTH / 2) * height + x, (b - 0.5) * height + y) for a, b in p] for k, p in MARK.items()}


# Electric guitar in millimetres, seen from the front with the neck up. y = 0 is
# the lower end of the body, the strings run along x = 0.
SCALE, NUT, BRIDGE = 648.0, 813.0, 165.0
fret = lambda k: NUT - SCALE * (1 - 2 ** (-k / 12))  # noqa: E731
BODY = [(0, 2.5), (40, 0.5), (78, 1.5), (112, 9), (137, 26), (153, 52), (160, 84), (160, 112), (153, 146), (139, 178), (125, 204), (116, 226), (113, 246), (116, 270), (124, 298), (132, 325), (136.5, 350), (135, 375), (126, 398), (110, 415), (93, 422), (78, 418), (66, 406), (55, 391), (43, 378), (29, 371), (29, 398), (-29, 398), (-40, 403), (-52, 414), (-63, 431), (-75, 448), (-90, 460), (-107, 464.5), (-124, 460), (-137, 446), (-144.5, 424), (-146.5, 397), (-144, 365), (-136, 331), (-125, 298), (-116.5, 270), (-113, 248), (-116, 226), (-126, 197), (-141, 163), (-154.5, 127), (-161, 92), (-158, 58), (-144, 31), (-119, 13), (-86, 5), (-44, 3)]
GUARD = [(29, 343), (29, 357), (42, 362), (55, 373), (66, 387), (77, 397), (90, 400), (103, 395), (113, 380), (117, 358), (114, 332), (106, 304), (99, 274), (97, 246), (100, 218), (108, 190), (117, 164), (122, 138), (122, 112), (116, 94), (105, 86), (93, 90), (81, 104), (69, 124), (59, 146), (52, 168), (49, 186), (40, 191), (-40, 191), (-48, 195), (-53, 206), (-55, 226), (-56, 256), (-59, 288), (-66, 322), (-76, 354), (-85, 382), (-90, 404), (-89, 420), (-80, 428), (-67, 424), (-55, 410), (-44, 398), (-29, 391), (-29, 343)]
HEAD = [(21.5, 813), (22.2, 824), (28, 838), (33.5, 860), (35, 890), (36, 920), (39.5, 950), (44, 972), (42.5, 987), (33, 994), (18, 992.5), (3, 985), (-9, 973), (-15, 958), (-21, 934), (-28, 907), (-34, 880), (-38.5, 854), (-38, 840), (-32, 829.5), (-24.5, 822), (-21.5, 813)]
POSTS = [(-19.6, 843.5), (-13.4, 867.5), (-7.0, 891.5), (-0.6, 915.5), (5.8, 939.5), (12.2, 963.5)]


def flowing(outline, step=2.6, corner=32):
    """Bends a traced outline smoothly through its points, keeping real corners."""
    p = np.array(outline, float)
    n = len(p)
    d = np.roll(p, -1, 0) - p
    L = np.hypot(*d.T)
    u = d / L[:, None]
    turn = np.degrees(np.arccos(np.clip((u * np.roll(u, 1, 0)).sum(1), -1, 1)))
    # tangent at each point, weighted towards the nearer neighbour
    w0, w1 = np.roll(L, 1), L
    t = (np.roll(u, 1, 0) * w1[:, None] + u * w0[:, None]) / (w0 + w1)[:, None]
    t /= np.maximum(1e-9, np.hypot(*t.T))[:, None]
    out = []
    for i in range(n):
        j = (i + 1) % n
        a, b = (u[i] if turn[i] > corner else t[i]), (u[i] if turn[j] > corner else t[j])
        k = max(1, int(round(L[i] / step)))
        for q in np.arange(k) / k:
            out.append((2 * q**3 - 3 * q**2 + 1) * p[i] + (q**3 - 2 * q**2 + q) * L[i] * a + (3 * q**2 - 2 * q**3) * p[j] + (q**3 - q**2) * L[i] * b)
    return np.array(out)
