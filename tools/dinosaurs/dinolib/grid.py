"""Rectilinear sample grids with local refinement (head, hands and feet fine, trunk coarse) and surface extraction."""
from dataclasses import dataclass

import numpy as np
from skimage.measure import marching_cubes

from . import sdf


def axis(lo, hi, knots):
    """Sample positions from lo to hi; knots = [(coordinate, spacing)...], spacing is interpolated between them."""
    kx = np.array([k[0] for k in knots], float)
    kh = np.array([k[1] for k in knots], float)
    o = np.argsort(kx)
    kx, kh = kx[o], kh[o]
    out = [lo]
    while out[-1] < hi:
        h = np.interp(out[-1], kx, kh)
        h = 0.5 * (h + np.interp(out[-1] + h, kx, kh))
        out.append(out[-1] + h)
    return np.array(out)


@dataclass
class Grid:
    xs: np.ndarray
    ys: np.ndarray
    zs: np.ndarray
    vol: np.ndarray

    def world(self, idx):
        return np.stack([np.interp(idx[:, k], np.arange(len(a)), a) for k, a in enumerate((self.xs, self.ys, self.zs))], 1)


def build(program, reg, bounds, knots, coarse=1.0):
    """bounds: ((f0, f1), (h0, h1), s1). knots: three knot lists for f, h, s. coarse > 1 gives a quick draft."""
    k = [[(c, d * coarse) for c, d in kk] for kk in knots]
    xs = axis(bounds[0][0], bounds[0][1], k[0])
    ys = axis(bounds[1][0], bounds[1][1], k[1])
    zs = axis(0.0, bounds[2], k[2])
    bumps = program.opf[program.opi[:, 0] == sdf.BUMP, 7]
    slack = 1.3 * max(np.abs(program.rp[:, 4]).max(), np.abs(bumps).max() if len(bumps) else 0.0)
    vol = sdf.eval_grid(program, xs, ys, zs, reg, 6, slack)
    return Grid(xs, ys, zs, vol)


def extract(grid: Grid):
    """Triangles of the zero level; vertices on the symmetry plane have side exactly 0. Outward orientation."""
    v, f, _, _ = marching_cubes(grid.vol, 0.0, allow_degenerate=False)
    return grid.world(v), f[:, ::-1].astype(np.int32)
