"""Packs UV charts of any shape tightly into a square: greedy placement on a coarse bitmap with FFT collision tests."""
import numpy as np
from numba import njit
from scipy import fft, ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

GRID = 360


def charts_of(n_vertices, faces):
    """Chart number of every vertex; charts are the connected pieces of an already split mesh."""
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n_vertices, n_vertices)),
                                  directed=False)
    return lab


@njit(cache=True)
def _fill(mask, tri):
    h, w = mask.shape
    for t in range(tri.shape[0]):
        x0, y0, x1, y1, x2, y2 = tri[t, 0, 0], tri[t, 0, 1], tri[t, 1, 0], tri[t, 1, 1], tri[t, 2, 0], tri[t, 2, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        xa, xb = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, w)
        ya, yb = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, h)
        for y in range(ya, yb):
            for x in range(xa, xb):
                if abs(det) < 1e-12:
                    mask[y, x] = True
                    continue
                px, py = x + 0.5, y + 0.5
                b = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                c = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                if b > -0.6 and c > -0.6 and b + c < 1.6:
                    # Conservative: count the cell when its centre is within about half a cell of the triangle.
                    mask[y, x] = mask[y, x] or (b >= 0 and c >= 0 and b + c <= 1) or _near(px, py, tri[t])


@njit(cache=True)
def _near(px, py, t):
    for k in range(3):
        ax, ay = t[k, 0], t[k, 1]
        bx, by = t[(k + 1) % 3, 0] - ax, t[(k + 1) % 3, 1] - ay
        l = bx * bx + by * by + 1e-12
        s = min(max(((px - ax) * bx + (py - ay) * by) / l, 0.0), 1.0)
        if (px - ax - s * bx) ** 2 + (py - ay - s * by) ** 2 < 0.55:
            return True
    return False


def _area(p, t):
    a, b = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
    return 0.5 * np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()


def _min_box_angle(p):
    """Rotation that gives the smallest bounding box."""
    best, ang = 1e30, 0.0
    for a in np.linspace(0, np.pi / 2, 46)[:-1]:
        c, s = np.cos(a), np.sin(a)
        q = p @ np.array([[c, -s], [s, c]])
        e = np.ptp(q, axis=0)
        if e[0] * e[1] < best:
            best, ang = e[0] * e[1], a
    return ang


def _try(charts, scale, pad):
    occ = np.zeros((GRID, GRID), np.float32)
    shape = (GRID * 2, GRID * 2)
    yy, xx = np.mgrid[0:GRID, 0:GRID]
    out = []
    for pts, tri in charts:
        q = pts * scale
        choice = None
        f_occ = fft.rfft2(occ, shape, workers=2)
        for rot in range(4):
            r = np.rot90(np.eye(2), rot).round()
            p = q @ r
            p = p - p.min(0) + pad
            w, h = np.ceil(p.max(0) + pad).astype(int)
            if w > GRID or h > GRID:
                continue
            m = np.zeros((h, w), np.bool_)
            _fill(m, p[tri])
            m = ndimage.binary_dilation(m, iterations=pad)
            f_m = fft.rfft2(m[::-1, ::-1].astype(np.float32), shape, workers=2)
            hit = fft.irfft2(f_occ * f_m, shape, workers=2)[h - 1:GRID, w - 1:GRID]
            free = hit < 0.5
            if not free.any():
                continue
            y, x = yy[:free.shape[0], :free.shape[1]], xx[:free.shape[0], :free.shape[1]]
            cost = np.where(free, np.maximum(x + w, y + h) * 4.0 + x + y, 1e9)
            k = int(cost.argmin())
            if choice is None or cost.flat[k] < choice[0]:
                choice = (cost.flat[k], divmod(k, free.shape[1]), r, m, p)
        if choice is None:
            return None
        _, (y, x), r, m, p = choice
        occ[y:y + m.shape[0], x:x + m.shape[1]][m] = 1.0
        out.append(p + (x, y))
    return out


def pack(uv, faces, pad=1, steps=7):
    """uv in world units times density. Returns uv in 0..1 and the scale (share of the sheet per unit)."""
    lab = charts_of(len(uv), faces)
    ids = np.unique(lab)
    charts, members = [], []
    for c in ids:
        vi = np.flatnonzero(lab == c)
        fi = faces[lab[faces[:, 0]] == c]
        remap = np.zeros(len(uv), np.int64)
        remap[vi] = np.arange(len(vi))
        p = uv[vi]
        a = _min_box_angle(p)
        p = p @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        charts.append((p, remap[fi]))
        members.append(vi)
    area = [np.ptp(p, axis=0).prod() for p, _ in charts]
    order = np.argsort(area)[::-1]
    charts = [charts[i] for i in order]
    total = sum(_area(p, t) for p, t in charts)
    lo, hi, best = 0.0, GRID / np.sqrt(total), None
    scale = hi * 0.72
    for _ in range(steps):
        res = _try(charts, scale, pad)
        if res is None:
            hi = scale
        else:
            lo, best = scale, (scale, res)
        scale = 0.5 * (lo + hi) if lo > 0 else scale * 0.88
    out = np.zeros_like(uv)
    for i, p in zip(order, best[1]):
        out[members[i]] = p / GRID
    return out, best[0] / GRID, total * (best[0] / GRID) ** 2
