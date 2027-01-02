"""Curves on the map: smooth sampling of hand-drawn polylines and fast nearest-point queries for whole grids."""
import wnoise  # noqa: F401  sets the thread count before numba starts
import numpy as np
from numba import njit, prange
from scipy.spatial import cKDTree


def catmull(points, step=1.0):
    """Centripetal Catmull-Rom through points (n, k); every column is interpolated, the first two are x and z."""
    p = np.asarray(points, np.float64)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1[:2] - p0[:2]), 1e-3) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2[:2] - p1[:2]), 1e-3) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3[:2] - p2[:2]), 1e-3) ** 0.5
        n = max(int(np.ceil(np.linalg.norm(p2[:2] - p1[:2]) / step)), 1)
        t = (t1 + (t2 - t1) * np.arange(n) / n)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        c = (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2
        # only x and z are curved; the other columns stay monotone between the hand-set values
        u = ((t - t1) / (t2 - t1))
        c[:, 2:] = p1[2:] + (p2[2:] - p1[2:]) * u
        out.append(c)
    out.append(p[-2:-1])
    return np.vstack(out)


def arc_length(c):
    d = np.linalg.norm(np.diff(c[:, :2], axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(d)])


@njit(parallel=True, cache=True)
def _project(px, pz, idx, cx, cz):
    n = len(cx)
    m = len(px)
    dist = np.empty(m, np.float32)
    pos = np.empty(m, np.float32)
    side = np.empty(m, np.float32)
    for q in prange(m):
        k = idx[q]
        best = 1e30
        bp = 0.0
        bs = 1.0
        for a in range(max(k - 1, 0), min(k + 1, n - 1)):
            ex = cx[a + 1] - cx[a]
            ez = cz[a + 1] - cz[a]
            l2 = ex * ex + ez * ez + 1e-9
            t = ((px[q] - cx[a]) * ex + (pz[q] - cz[a]) * ez) / l2
            t = min(max(t, 0.0), 1.0)
            dx = px[q] - (cx[a] + ex * t)
            dz = pz[q] - (cz[a] + ez * t)
            d2 = dx * dx + dz * dz
            if d2 < best:
                best = d2
                bp = a + t
                bs = 1.0 if ex * dz - ez * dx >= 0.0 else -1.0
        dist[q] = np.sqrt(best)
        pos[q] = bp
        side[q] = bs
    return dist, pos, side


class Curve:
    """A sampled polyline with per-sample columns. query() gives distance, sample position and side for grid points."""

    def __init__(self, points, step=1.0):
        self.c = catmull(points, step) if step else np.asarray(points, np.float64)
        self.s = arc_length(self.c)
        self.tree = cKDTree(self.c[:, :2])
        d = np.gradient(self.c[:, :2], axis=0)
        self.tangent = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9)

    def query(self, X, Z, max_dist):
        """Returns (mask indices, distance, sample position, side) of all grid points nearer than max_dist."""
        x0, z0 = self.c[:, 0].min() - max_dist, self.c[:, 1].min() - max_dist
        x1, z1 = self.c[:, 0].max() + max_dist, self.c[:, 1].max() + max_dist
        box = np.flatnonzero((X >= x0) & (X <= x1) & (Z >= z0) & (Z <= z1))
        px = X.ravel()[box].astype(np.float64)
        pz = Z.ravel()[box].astype(np.float64)
        d, i = self.tree.query(np.column_stack([px, pz]), distance_upper_bound=max_dist, workers=3)
        ok = np.isfinite(d)
        box, px, pz, i = box[ok], px[ok], pz[ok], i[ok]
        dist, pos, side = _project(px, pz, i, self.c[:, 0], self.c[:, 1])
        return box, dist, pos, side

    def at(self, column, pos):
        return np.interp(pos, np.arange(len(self.c)), self.c[:, column])

    def value(self, values, pos):
        return np.interp(pos, np.arange(len(self.c)), values)
