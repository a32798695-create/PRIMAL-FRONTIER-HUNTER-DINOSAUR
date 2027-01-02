#!/usr/bin/env python3
"""Cloud noise (tiling, 512 px: r = billows, g = fine erosion, b = cirrus strands, a = wide weather pattern) and the moon disc."""
import os

from wnoise import fbm, ridged, smoothstep, worley
import numpy as np
from PIL import Image

from pack_arrays import TEX, flat_import

N = 512


def tile(scale_cells, octaves, seed, kind="fbm", gain=0.5, sx=1.0):
    """Noise whose lattice repeats after the picture; scale_cells = features per side."""
    g = (np.arange(N, dtype=np.float32) + 0.5) / N * scale_cells
    X, Y = np.meshgrid(g * sx, g)
    from splat import _pfbm
    return _pfbm(N, int(scale_cells), octaves, seed, gain) if kind == "fbm" else X * 0


def worley_tile(cells, seed):
    rng = np.random.default_rng(seed)
    px = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1) + rng.random((cells, cells, 2))) / cells
    px = px.reshape(-1, 2)
    allp = np.concatenate([px + np.array([a, b]) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    from scipy.spatial import cKDTree
    g = (np.arange(N) + 0.5) / N
    X, Y = np.meshgrid(g, g)
    d, _ = cKDTree(allp).query(np.stack([X.ravel(), Y.ravel()], -1), k=1)
    return (d.reshape(N, N) * cells).astype(np.float32)


def norm(a, lo=1, hi=99):
    l, h = np.percentile(a, lo), np.percentile(a, hi)
    return np.clip((a - l) / (h - l), 0, 1)


def clouds():
    base = norm(tile(4, 6, 11))
    bill = np.zeros((N, N), np.float32)
    amp, tot = 1.0, 0.0
    for o, c in enumerate((5, 10, 20, 40, 80)):
        bill += amp * np.clip(1.0 - worley_tile(c, 20 + o), 0, 1)
        tot += amp
        amp *= 0.55
    bill = norm(bill)
    r = norm(base * 0.55 + bill * 0.55)
    g = np.zeros((N, N), np.float32)
    amp = 1.0
    for o, c in enumerate((24, 48, 96)):
        g += amp * np.clip(1.0 - worley_tile(c, 40 + o), 0, 1)
        amp *= 0.6
    g = norm(g * 0.7 + norm(tile(32, 4, 51)) * 0.5)
    # cirrus: noise smeared along one direction with a slight swirl
    fine = tile(64, 4, 61)
    swirl = tile(3, 3, 62)
    out = np.zeros((N, N), np.float32)
    jj, ii = np.meshgrid(np.arange(N), np.arange(N))
    for k in range(-24, 25):
        a = 0.35 + 0.9 * swirl
        x = (jj + np.cos(a) * k * 2.2).astype(int) % N
        y = (ii + np.sin(a) * k * 2.2).astype(int) % N
        out += fine[y, x] * np.exp(-(k / 15.0) ** 2)
    b = norm(norm(out) * smoothstep(-0.25, 0.3, tile(4, 4, 63)))
    a = norm(tile(2, 4, 71))
    img = np.stack([r, g, b, a], -1)
    p = os.path.join(TEX, "sky/clouds.png")
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(p, optimize=True)
    flat_import(p, mode=2, hq=True, border=False)


def moon():
    n = 256
    g = (np.arange(n) + 0.5) / n * 2 - 1
    X, Y = np.meshgrid(g, g)
    r2 = X * X + Y * Y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    P = np.stack([X, Y, z], -1).astype(np.float32)
    maria = smoothstep(-0.05, 0.22, fbm(X.astype(np.float32) * 100 + 300, Y.astype(np.float32) * 100, 62.0, 4, 5) + 0.10 - 0.25 * (Y + 0.1 * X))
    alb = 0.82 - 0.34 * maria + 0.10 * fbm(X.astype(np.float32) * 100, Y.astype(np.float32) * 100, 9.0, 4, 6)
    h = 0.02 * fbm(X.astype(np.float32) * 100, Y.astype(np.float32) * 100, 16.0, 5, 7)
    rng = np.random.default_rng(3)
    for _ in range(260):
        v = rng.normal(size=3)
        v /= np.linalg.norm(v)
        v[2] = abs(v[2])
        rad = 0.012 * np.exp(rng.exponential(0.75))
        d = np.sqrt(np.maximum(((P - v) ** 2).sum(-1), 0)) / rad
        h += rad * 0.32 * (np.exp(-((d - 1) / 0.28) ** 2) - 0.8 * np.clip(1 - d * d, 0, 1))
        if rad > 0.035 and rng.random() < 0.4:
            alb += 0.16 * np.exp(-d / 2.2) * (0.6 + 0.4 * np.sin(np.arctan2(P[..., 1] - v[1], P[..., 0] - v[0]) * 23))
    gy, gx = np.gradient(h, 2 / n)
    sun = np.array([-0.62, -0.30, 0.72])
    sun /= np.linalg.norm(sun)
    nx, ny, nz = X - gx * 1.6, Y - gy * 1.6, z
    l = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    lit = np.clip((nx * sun[0] + ny * sun[1] + nz * sun[2]) / l, 0, 1) ** 0.75
    a = smoothstep(1.0, 0.965, np.sqrt(r2))
    c = np.clip(alb * (lit * 0.97 + 0.03), 0, 1)
    img = np.stack([c, c * 0.985, c * 0.95, a], -1)
    p = os.path.join(TEX, "sky/moon.png")
    Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.0) * 255 + 0.5).astype(np.uint8)).save(p, optimize=True)
    flat_import(p, mode=0)


if __name__ == "__main__":
    os.makedirs(os.path.join(TEX, "sky"), exist_ok=True)
    clouds()
    moon()
    a = Image.open(os.path.join(TEX, "sky/clouds.png"))
    s = Image.new("RGB", (512 * 4 + 256, 512))
    for i, ch in enumerate(a.split()):
        s.paste(Image.merge("RGB", (ch, ch, ch)), (i * 512, 0))
    s.paste(Image.open(os.path.join(TEX, "sky/moon.png")).convert("RGB"), (2048, 0))
    s.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/sky/tex.png"))
