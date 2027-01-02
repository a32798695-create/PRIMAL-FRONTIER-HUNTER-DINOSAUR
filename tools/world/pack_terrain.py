#!/usr/bin/env python3
"""Writes the terrain textures into assets/ and the raw arrays for pack_world.gd into .scratch/world/pack/."""
import json
import os
import pickle

import numpy as np
from PIL import Image
from scipy import ndimage

from wnoise import fbm  # first: it sets the thread count before numba starts
import layout as L
from gen_maps import OUT, SURFACES, log
from pack_arrays import TEX, flat_import
from numba import njit, prange

PACK = os.path.join(OUT, "pack")


@njit(parallel=True, cache=True)
def sky_visibility(h, cell, radius, directions, steps):
    """Open sky above each point, 0..1; gives canyons and hollows their shade."""
    n = h.shape[0]
    out = np.empty((n, n), np.float32)
    for i in prange(n):
        for j in range(n):
            occ = 0.0
            for d in range(directions):
                a = d * 2 * np.pi / directions + 0.2
                ca, sa = np.cos(a), np.sin(a)
                best = 0.0
                for s in range(1, steps + 1):
                    t = radius * (s / steps) ** 1.7
                    jj = min(max(int(j + ca * t / cell + 0.5), 0), n - 1)
                    ii = min(max(int(i + sa * t / cell + 0.5), 0), n - 1)
                    dz = h[ii, jj] - h[i, j]
                    if dz > 0:
                        best = max(best, dz / np.sqrt(dz * dz + t * t))
                occ += best
            out[i, j] = 1.0 - occ / directions
    return out


def centre(a):
    """Corner samples (2049) to texel centres (2048)."""
    return 0.25 * (a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:])


def cave_dark(X, Z):
    """1 deep inside a cave, 0 at its mouth and everywhere outside (same falloff as gen_caves.py)."""
    with open(os.path.join(OUT, "vectors.pkl"), "rb") as f:
        caves = pickle.load(f)["caves"]
    out = np.zeros_like(X, dtype=np.float32)
    for c in caves.values():
        cur = np.asarray(c["curve"])
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(cur[:, :2], axis=0).T))])
        box = (X > cur[:, 0].min() - 16) & (X < cur[:, 0].max() + 16) & (Z > cur[:, 1].min() - 16) & (Z < cur[:, 1].max() + 16)
        d = np.hypot(X[box][:, None] - cur[None, :, 0], Z[box][:, None] - cur[None, :, 1])
        k = d.argmin(1)
        half = cur[k, 2]
        day = np.clip(1 - s[k] / (5.0 + 1.6 * half), 0, 1) ** 1.4
        if c["open_end"]:
            day = np.maximum(day, np.clip(1 - (s[-1] - s[k]) / (5.0 + 1.6 * half), 0, 1) ** 1.4)
        out[box] = np.maximum(out[box], np.where(d.min(1) < half + 1.5, 1 - day, 0.0))
    return out


def main():
    os.makedirs(PACK, exist_ok=True)
    os.makedirs(os.path.join(TEX, "terrain"), exist_ok=True)
    land = np.load(os.path.join(OUT, "land_1.npz"))
    maps = np.load(os.path.join(OUT, "maps.npz"))
    H = np.round(land["H"] * 128.0) / 128.0
    H = H.astype("<f4")
    H.tofile(os.path.join(PACK, "height.bin"))
    water = land["water"]
    w2 = np.nanmean(np.stack([water[:-1:2, :-1:2], water[1::2, :-1:2], water[:-1:2, 1::2], water[1::2, 1::2]]), 0)
    enc = np.where(np.isnan(w2), 0, np.clip(np.round((np.nan_to_num(w2) + 64.0) * 128.0), 1, 65535)).astype("<u2")
    enc.tofile(os.path.join(PACK, "water.bin"))
    maps["territory"][2:-1:4, 2:-1:4].astype(np.uint8).tofile(os.path.join(PACK, "territory.bin"))
    maps["surface"][1:-1:2, 1:-1:2].astype(np.uint8).tofile(os.path.join(PACK, "surface.bin"))
    cover = np.load(os.path.join(OUT, "cover.npy")) if os.path.exists(os.path.join(OUT, "cover.npy")) else maps["forest"][2:-1:4, 2:-1:4] * 0.6
    (np.clip(cover, 0, 1) * 255).astype(np.uint8).tofile(os.path.join(PACK, "cover.bin"))
    br = np.empty((64, 64, 2), "<f4")
    for i in range(64):
        for j in range(64):
            b = H[i * 32:i * 32 + 33, j * 32:j * 32 + 33]
            br[i, j] = b.min(), b.max()
    br.tofile(os.path.join(PACK, "blocks.bin"))
    log("arrays")

    # shading normal
    gx = 0.5 * ((H[:-1, 1:] - H[:-1, :-1]) + (H[1:, 1:] - H[1:, :-1]))
    gz = 0.5 * ((H[1:, :-1] - H[:-1, :-1]) + (H[1:, 1:] - H[:-1, 1:]))
    l = np.sqrt(1 + gx * gx + gz * gz)
    n = np.stack([-gx / l, -gz / l, np.zeros_like(l)], -1) * 0.5 + 0.5
    p = os.path.join(TEX, "terrain/land_normal.png")
    Image.fromarray((np.clip(n, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, optimize=True)
    flat_import(p, mode=2, normal=True)

    W = maps["W"].astype(np.float32)
    W = np.stack([centre(w) for w in W])
    W /= W.sum(0, keepdims=True) + 1e-6
    for k in range(3):
        a = np.moveaxis(W[k * 4:k * 4 + 4], 0, -1)
        p = os.path.join(TEX, "terrain/splat_%d.webp" % k)
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, lossless=True, quality=70, method=4, exact=True)
        flat_import(p, mode=2, hq=True, border=False)
    log("splat maps")

    # large-scale tint: keeps the same ground from looking the same everywhere
    k = 2
    X, Z = np.meshgrid(np.linspace(-L.HALF + 1, L.HALF - 1, 1024, dtype=np.float32), np.linspace(-L.HALF + 1, L.HALF - 1, 1024, dtype=np.float32))
    a, b, c = fbm(X, Z, 190.0, 5, 301), fbm(X, Z, 64.0, 5, 302), fbm(X, Z, 21.0, 4, 303)
    light = 1.0 + 0.26 * b + 0.18 * c + 0.14 * a
    warm = 0.16 * a + 0.13 * fbm(X, Z, 90.0, 4, 304)
    wet = maps["flow_wet"][1::2, 1::2].astype(np.float32)
    light *= 1.0 - 0.16 * wet
    tint = np.stack([light * (1 + warm), light * (1 + 0.15 * warm), light * (1 - 1.1 * warm)], -1)
    p = os.path.join(TEX, "terrain/land_tint.webp")
    Image.fromarray((np.clip(tint * 0.5, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=92, method=5)
    flat_import(p, mode=2)

    low = land["skin"][2:-1:4, 2:-1:4].astype(np.float32)
    vis = sky_visibility(low, 4.0, 130.0, 12, 12)
    np.save(os.path.join(OUT, "sky_visibility.npy"), vis)
    canopy = np.load(os.path.join(OUT, "canopy.npy")) if os.path.exists(os.path.join(OUT, "canopy.npy")) else ndimage.gaussian_filter(maps["forest"], 4.0)[1:-1:2, 1:-1:2]
    vis2 = ndimage.zoom(vis, 2, order=1)
    c = np.arange(1024) * 2.0 - 1023.0
    img = np.stack([canopy, vis2, cave_dark(*np.meshgrid(c, c))], -1)
    p = os.path.join(TEX, "terrain/canopy.webp")
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, lossless=True, quality=60, method=4)
    flat_import(p, mode=0, border=False)
    if os.path.exists(os.path.join(OUT, "grass.npy")):
        g = os.path.join(TEX, "terrain/grass.webp")
        Image.fromarray(np.load(os.path.join(OUT, "grass.npy"))).save(g, quality=92, method=5)
        flat_import(g, mode=0, mips=False)
    log("textures")
    with open(os.path.join(OUT, "vectors.pkl"), "rb") as f:
        v = pickle.load(f)
    curves = {}
    for name, c in v["curves"].items():
        pts = np.column_stack([c["c"][::4, 0], np.asarray(c["level"])[::4], c["c"][::4, 1]])
        curves[name] = np.round(pts, 2).ravel().tolist()
    for i, r in enumerate(v["roads"]):
        q = r["points"][::6]
        hh = ndimage.map_coordinates(H, [q[:, 1] + L.HALF, q[:, 0] + L.HALF], order=1)
        curves["road_%02d" % i] = np.round(np.column_stack([q[:, 0], hh, q[:, 1]]), 2).ravel().tolist()
    with open(os.path.join(PACK, "meta.json"), "w") as f:
        json.dump(dict(territories=[t[0] for t in L.TERRITORIES], surfaces=SURFACES, curves=curves), f)
    log("done")


if __name__ == "__main__":
    main()
