"""Scales: irregular cells on the surface whose size, shape and direction follow region maps.

Seeds are drawn with a density that matches the wanted size and relaxed a few times (Lloyd), which gives the slightly uneven
pavement of real reptile skin; large feature scales can be placed by hand and keep their place."""
import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree


class Cells:
    def __init__(self, c, r, d, a, rnd):
        self.c, self.r, self.d, self.a, self.rnd = c, r, d, a, rnd
        self.tree = cKDTree(c)

    def query(self, p, k=7):
        _, idx = self.tree.query(p, k=k, workers=4)
        return idx.astype(np.int32)


@njit(cache=True, parallel=True)
def _shade(p, idx, c, r, d, a):
    """For every point: normalised distances to the two closest cells, their gradients, index of the closest cell."""
    n, k = idx.shape
    f1, f2 = np.empty(n, np.float32), np.empty(n, np.float32)
    g1, g2 = np.empty((n, 3), np.float32), np.empty((n, 3), np.float32)
    who = np.empty(n, np.int32)
    for i in prange(n):
        b1, b2, i1, i2 = 1e30, 1e30, 0, 0
        for m in range(k):
            j = idx[i, m]
            x, y, z = p[i, 0] - c[j, 0], p[i, 1] - c[j, 1], p[i, 2] - c[j, 2]
            t = x * d[j, 0] + y * d[j, 1] + z * d[j, 2]
            q = (x * x + y * y + z * z + (1.0 / (a[j] * a[j]) - 1.0) * t * t) / (r[j] * r[j])
            if q < b1:
                b2, i2 = b1, i1
                b1, i1 = q, j
            elif q < b2:
                b2, i2 = q, j
        for w in range(2):
            j = i1 if w == 0 else i2
            x, y, z = p[i, 0] - c[j, 0], p[i, 1] - c[j, 1], p[i, 2] - c[j, 2]
            s = (1.0 / (a[j] * a[j]) - 1.0) * (x * d[j, 0] + y * d[j, 1] + z * d[j, 2])
            l = np.sqrt(b1 if w == 0 else b2) + 1e-6
            g = g1 if w == 0 else g2
            f = 1.0 / (l * r[j] * r[j])
            g[i, 0], g[i, 1], g[i, 2] = (x + s * d[j, 0]) * f, (y + s * d[j, 1]) * f, (z + s * d[j, 2]) * f
        f1[i], f2[i], who[i] = np.sqrt(b1), np.sqrt(b2), i1
    return f1, f2, g1, g2, who


def scatter(points, size, dirs, aspect, area, fixed=None, rounds=5, seed=0):
    """points: dense even samples of the surface (each stands for `area` square metres) with the wanted cell radius `size`,
    stretching direction and aspect. fixed: optional (centres, radii) of hand-placed large scales."""
    rng = np.random.default_rng(seed)
    want = area / (np.pi * size * size * aspect * 0.92)
    count = max(int(want.sum()), 8)
    # Systematic resampling keeps the count per region exact.
    cum = np.cumsum(want) / want.sum()
    order = rng.permutation(len(points))
    cum = np.cumsum(want[order]) / want.sum()
    pick = order[np.minimum(np.searchsorted(cum, (np.arange(count) + rng.random(count)) / count), len(points) - 1)]
    pick = np.unique(pick)
    c, r, d, a = points[pick].copy(), size[pick].copy(), dirs[pick].copy(), aspect[pick].copy()
    nf = 0
    if fixed is not None and len(fixed[0]):
        fc, fr = fixed
        near = cKDTree(fc).query(c)[0] > fr[cKDTree(fc).query(c)[1]] * 0.95
        c, r, d, a = c[near], r[near], d[near], a[near]
        _, own = cKDTree(points).query(fc)
        c, r = np.vstack([fc, c]), np.concatenate([fr, r])
        d, a = np.vstack([dirs[own], d]), np.concatenate([np.ones(len(fc)), a])
        nf = len(fc)
    for _ in range(rounds):
        cells = Cells(c, r, d, a, None)
        _, _, _, _, who = _shade(points, cells.query(points), c, r, d, a)
        w = np.ones(len(points))
        tot = np.bincount(who, w, len(c))
        new = np.stack([np.bincount(who, points[:, k] * w, len(c)) for k in range(3)], 1) / np.maximum(tot, 1e-9)[:, None]
        nd = np.stack([np.bincount(who, dirs[:, k], len(c)) for k in range(3)], 1)
        nr = np.bincount(who, size, len(c)) / np.maximum(tot, 1e-9)
        ok = tot > 0
        ok[:nf] = False
        c[ok], r[ok] = new[ok], nr[ok]
        l = np.linalg.norm(nd, axis=1)
        good = ok & (l > 1e-6)
        d[good] = nd[good] / l[good][:, None]
        # Scales that touch the symmetry plane are centred on it, so that no scale is cut in two halves of different shape.
        mid = c[:, 2] < 0.45 * r
        mid[:nf] = False
        c[mid, 2] = 0.0
        keep = tot > 0
        keep[:nf] = True
        c, r, d, a = c[keep], r[keep], d[keep], a[keep]
    return Cells(c, r, d, a, rng.random((len(c), 4)).astype(np.float32)), nf


def relief(cells, p, depth, rim=0.34, dome=0.22, k=7):
    """Height of the scales over the crease level. depth: height relative to the cell radius per point.
    Returns height (m), gradient (3D), edge parameter 0 at the border .. 1 inside, cell index, F1."""
    f1, f2, g1, g2, who = _shade(p, cells.query(p, k), cells.c, cells.r, cells.d, cells.a)
    s = f1 + f2
    e = (f2 - f1) / s
    ge = ((g2 - g1) * s[:, None] - (f2 - f1)[:, None] * (g1 + g2)) / (s * s)[:, None]
    q = np.minimum(e / rim, 1.0)
    prof = 1.0 - (1.0 - q) ** 2.2
    dprof = 2.2 * (1.0 - q) ** 1.2 / rim
    amp = depth * cells.r[who] * (0.72 + 0.56 * cells.rnd[who, 0])
    x = np.minimum(f1, 1.2)
    h = amp * (prof - dome * x * x)
    grad = (amp * dprof)[:, None] * ge - (amp * dome * 2.0 * x)[:, None] * g1
    return h, grad, q, who, f1
