"""Worn paths: least-cost routes between the places of layout.NODES, then a shallow, slightly sunken tread in the land."""
import numpy as np
from scipy import ndimage
from skimage.graph import MCP_Geometric

import layout as L
from curves import Curve, catmull
from wnoise import fbm, mix, smoothstep

CELL = 4.0


def _cost(w):
    k = int(CELL / w.step)
    H = ndimage.uniform_filter(w.H, k)[::k, ::k]
    water = w.water[::k, ::k]
    depth = np.where(np.isnan(water), 0.0, np.clip(water - ndimage.minimum_filter(w.H, k)[::k, ::k], 0, None))
    gz, gx = np.gradient(H, CELL)
    slope = np.hypot(gx, gz)
    n = fbm(w.X[::k, ::k], w.Z[::k, ::k], 60.0, 3, 151)
    cost = 1.0 + 26.0 * slope ** 2 + 90.0 * np.clip(slope - 0.42, 0, None) + 1.1 * (n + 0.5)
    cost += np.where(depth > 0.05, 14.0 + 30.0 * depth, 0.0)
    border = np.minimum(np.minimum(w.X + L.HALF, L.HALF - w.X), np.minimum(w.Z + L.HALF, L.HALF - w.Z))[::k, ::k]
    cost += np.clip(70.0 - border, 0, None) * 0.5
    return cost


def _cell(w, p):
    return int(round((p[1] + L.HALF) / CELL)), int(round((p[0] + L.HALF) / CELL))


def build_roads(w):
    cost = _cost(w)
    w.roads = []
    used = np.zeros_like(cost, bool)
    for a, b in L.ROADS:
        c = cost.copy()
        c[used] = np.minimum(c[used], 0.55)          # paths like to join existing ones
        mcp = MCP_Geometric(c, fully_connected=True)
        start, end = _cell(w, L.NODES[a]), _cell(w, L.NODES[b])
        mcp.find_costs([start], [end])
        tr = np.array(mcp.traceback(end))
        used[tr[:, 0], tr[:, 1]] = True
        p = np.column_stack([tr[:, 1] * CELL - L.HALF, tr[:, 0] * CELL - L.HALF]).astype(np.float64)
        p[0], p[-1] = L.NODES[a], L.NODES[b]
        q = ndimage.gaussian_filter1d(p, 2.2, axis=0, mode="nearest")
        q[0], q[-1] = p[0], p[-1]
        keep = np.unique(np.concatenate([np.arange(0, len(q), 4), [len(q) - 1]]))
        w.roads.append(dict(a=a, b=b, points=catmull(q[keep], 1.0)))
    _wear(w)


def _wear(w):
    mask = np.zeros_like(w.H)
    for r in w.roads:
        c = Curve(r["points"], 0)
        r["width"] = 1.25
        h = w.sample(c.c[:, 0], c.c[:, 1])
        prof = ndimage.gaussian_filter1d(h, 7.0, mode="nearest")
        wl = ndimage.map_coordinates(np.nan_to_num(w.water, nan=-999.0), [(c.c[:, 1] + L.HALF) / w.step, (c.c[:, 0] + L.HALF) / w.step], order=0)
        wet = ndimage.maximum_filter1d((wl > h - 0.35).astype(np.float32), 9)
        r["wet"] = wet > 0
        idx, d, pos, _s = c.query(w.X, w.Z, 9.0)
        nx, nz = w.X.ravel()[idx], w.Z.ravel()[idx]
        half = 1.15 + 0.35 * fbm(nx[None], nz[None], 9.0, 2, 152)[0]
        target = np.interp(pos, np.arange(len(prof)), prof) - 0.10
        k = (1.0 - smoothstep(half, half + 3.6, d)) * (1.0 - np.interp(pos, np.arange(len(wet)), wet))
        H = w.H.ravel()[idx]
        w.H.ravel()[idx] = mix(H, target, k * 0.9)
        m = (1.0 - smoothstep(half * 0.6, half + 1.3, d + 0.5 * fbm(nx[None], nz[None], 2.6, 2, 153)[0]))
        mask.ravel()[idx] = np.maximum(mask.ravel()[idx], m * (1.0 - 0.8 * np.interp(pos, np.arange(len(wet)), wet)))
    w.masks["road"] = mask
