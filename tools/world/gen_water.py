#!/usr/bin/env python3
"""Water surfaces from the water level map: 2 m grid on rivers and ponds, 16 m grid on the big flat lake and swamp, curtains at the falls.
Vertex: UV2 = flow (m/s), COLOR = depth / 6 m, white water, still water, brown swamp water.
Writes .scratch/world/pack/water.bin + water.json for pack_water.gd and the wave textures."""
import json
import os
import sys

import wnoise
import numpy as np
from PIL import Image
from scipy import ndimage
from wnoise import smoothstep

import layout as L
from pack_arrays import TEX, flat_import

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/world")
CHUNK = 256


def surface():
    land = np.load(os.path.join(OUT, "land_1.npz"))
    H, W, flow = land["H"], land["water"], np.nan_to_num(land["flow"].astype(np.float32))
    swamp = np.clip(land["mask_swamp"] * 1.3, 0, 1)
    wet = ~np.isnan(W)
    idx = ndimage.distance_transform_edt(~wet, return_distances=False, return_indices=True)
    level = W[idx[0], idx[1]]
    flow = np.stack([ndimage.gaussian_filter(flow[idx[0], idx[1], k], 1.5) for k in range(2)], -1)
    deep = wet & (W > H + 0.01)
    gy, gx = np.gradient(ndimage.gaussian_filter(level, 1.0))
    fall = np.hypot(gx, gy)
    white = np.clip(ndimage.gaussian_filter(smoothstep(0.035, 0.22, fall), 2.0) * 1.2, 0, 1)
    for x, z, r in ((121, -680, 13), (128, -640, 12), (121, -592, 17)):
        zz, xx = np.ogrid[-1024:1025, -1024:1025]
        white = np.maximum(white, 0.95 * smoothstep(r, r * 0.25, np.hypot(xx - x, zz - z)))
    sea = wet & (np.abs(W - L.SEA) < 0.03)
    chunks = {}

    def grid(step, cell_mask, flat):
        """cell_mask[z, x]: which cells of `step` metres become two triangles."""
        n = 2048 // step
        zs, xs = np.nonzero(cell_mask)
        ck = (zs * step // CHUNK) * (2048 // CHUNK) + xs * step // CHUNK
        for c in np.unique(ck):
            z, x = zs[ck == c], xs[ck == c]
            corner = np.stack([z * (n + 1) + x, z * (n + 1) + x + 1, (z + 1) * (n + 1) + x, (z + 1) * (n + 1) + x + 1], -1)
            ids, inv = np.unique(corner, return_inverse=True)
            inv = inv.reshape(corner.shape)
            vz, vx = ids // (n + 1) * step, ids % (n + 1) * step
            y = np.full(len(ids), L.SEA, np.float32) if flat else level[vz, vx]
            tri = np.stack([inv[:, 0], inv[:, 1], inv[:, 2], inv[:, 1], inv[:, 3], inv[:, 2]], -1)
            depth = y - H[vz, vx]
            col = np.stack([np.clip(depth / 6, 0, 1), np.zeros(len(ids)) if flat else white[vz, vx], np.ones(len(ids)) if flat else np.clip(1 - np.hypot(flow[vz, vx, 0], flow[vz, vx, 1]) * 4, 0, 1),
                            np.clip(swamp[vz, vx] * smoothstep(9.0, 4.4, y), 0, 1)], -1)
            f = flow[vz, vx] * (0.0 if flat else 1.0)
            part = (np.stack([vx - 1024.0, y, vz - 1024.0], -1), f, col, tri)
            chunks.setdefault(int(c), []).append(part)

    def cells(mask, step, grow):
        m = ndimage.binary_dilation(mask, iterations=grow)[:2048, :2048]
        return m.reshape(2048 // step, step, 2048 // step, step).any((1, 3))

    sea_cells = cells(sea & deep, 16, 2)
    only_sea = ~cells(deep & ~sea, 16, 0)
    flat_cells = sea_cells & only_sea
    grid(16, flat_cells, True)
    fine = cells(deep, 2, 1) & ~np.repeat(np.repeat(flat_cells, 8, 0), 8, 1)
    lv = level[:2049:2, :2049:2]
    corner = np.stack([lv[:-1, :-1], lv[:-1, 1:], lv[1:, :-1], lv[1:, 1:]])
    drop = corner.max(0) - corner.min(0)
    fine &= drop < 2.6
    grid(2, fine, False)
    return chunks, H, level


def curtains(H):
    """Falling water: three layers per step, parabolas from the lip into the pool."""
    parts = []
    lips = [((120, -694.5), (0.1, 1), 7.0, 98.0, 81.8), ((128, -653.5), (0.0, 1), 7.5, 81.3, 67.3), ((120, -610.5), (0.0, 1), 8.5, 66.9, 41.8)]
    rng = np.random.default_rng(5)
    for c, d, w, y0, y1 in lips:
        d = np.array(d) / np.hypot(*d)
        side = np.array([d[1], -d[0]])
        for k in range(3):
            cols, rows = 25, 21
            u = np.linspace(-1, 1, cols)
            t = np.linspace(0, 1, rows) ** 0.8
            fall = np.sqrt(2 * (y0 - y1) / 9.81)
            v0 = [1.5, 2.3, 3.1][k] * (1.0 + 0.25 * np.sin(u * 5.0 + k * 2.1) + 0.12 * rng.normal(0, 1, cols))
            tau = t[:, None] * fall
            out = v0[None, :] * tau - 0.8
            y = y0 + 0.12 - 0.5 * 9.81 * np.maximum(tau - 0.10, 0) ** 2 + 0.05 * k
            y = np.maximum(y, y1 - 0.5)
            x = c[0] + side[0] * u * w * (1 + 0.12 * t[:, None]) + d[0] * out
            z = c[1] + side[1] * u * w * (1 + 0.12 * t[:, None]) + d[1] * out
            V = np.stack([x, np.broadcast_to(y, x.shape), z], -1).reshape(-1, 3)
            uv = np.stack([np.broadcast_to((u * w + 40 + k * 3.3), x.shape), np.broadcast_to(tau, x.shape)], -1).reshape(-1, 2)
            uv2 = np.stack([np.broadcast_to(u, x.shape), np.broadcast_to(t[:, None], x.shape)], -1).reshape(-1, 2)
            col = np.zeros((len(V), 4))
            col[:, 0] = k / 2
            col[:, 1] = (y0 - y1) / 30.0
            i = np.arange((rows - 1) * (cols - 1)).reshape(rows - 1, cols - 1)
            a = (i // (cols - 1)) * cols + i % (cols - 1)
            tri = np.stack([a, a + 1, a + cols, a + 1, a + cols + 1, a + cols], -1).reshape(-1, 6)
            parts.append((V, uv, uv2, col, tri))
    return parts


def waves(res=512):
    """Tiling wave normals (rg), foam (b); and streaks for falling water (r fine, g broad, b bubbles)."""
    rng = np.random.default_rng(9)
    k = np.fft.fftfreq(res, 1.0 / res)
    kx, kz = np.meshgrid(k, k)
    q = np.hypot(kx, kz) + 1e-9
    way = np.abs(kx * 0.8 + kz * 0.6) / q
    amp = np.where((q > 2) & (q < 120), q ** -1.9 * (0.35 + 0.65 * way ** 2), 0)
    h = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((res, res)))))
    h -= 0.35 * np.abs(h) * np.sign(h.std())
    h = (h - h.mean()) / h.std()
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    s = 2.2 / np.percentile(np.hypot(gx, gz), 99)
    n = np.stack([-gx * s, -gz * s, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    P = (np.arange(res) + 0.5) / res
    X, Z = np.meshgrid(P, P)

    def tile_noise(nx, nz, seed, octaves=4):
        import gen_bark
        return gen_bark.stretched(res, nx, nz, octaves, seed, 0.55, np.zeros((res, res), np.float32))
    from scipy.spatial import cKDTree

    def bubbles(count, seed):
        p = np.random.default_rng(seed).random((count, 2))
        allp = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        d, _ = cKDTree(allp).query(np.stack([X.ravel(), Z.ravel()], -1), k=2)
        return (d[:, 1] - d[:, 0]).reshape(res, res) * np.sqrt(count)
    lace = np.minimum(bubbles(260, 1), bubbles(900, 2) * 1.15)
    foam = np.clip(1.15 - 3.2 * lace, 0, 1) * np.clip(0.62 + 1.5 * tile_noise(5, 5, 21), 0, 1)
    os.makedirs(os.path.join(TEX, "water"), exist_ok=True)
    a = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, foam], -1)
    p = os.path.join(TEX, "water/waves.png")
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)
    flat_import(p, mode=2, hq=True, border=False)
    fine = np.clip(0.5 + 1.9 * tile_noise(46, 3, 31), 0, 1)
    broad = np.clip(0.5 + 1.8 * tile_noise(9, 2, 32, 3), 0, 1)
    b = np.stack([fine, broad, np.clip(0.5 + 1.6 * tile_noise(24, 12, 33), 0, 1)], -1)
    p = os.path.join(TEX, "water/falls.png")
    Image.fromarray((b * 255 + 0.5).astype(np.uint8)).save(p)
    flat_import(p, mode=2, hq=True, border=False)


def main():
    if "waves" in sys.argv[1:] or not os.path.exists(os.path.join(TEX, "water/waves.png")):
        waves()
    chunks, H, _level = surface()
    blob, index, at = [], [], 0

    def push(name, **parts):
        nonlocal at
        e = dict(name=name, parts={})
        for k, v in parts.items():
            b = np.ascontiguousarray(v).astype("<i4" if k == "i" else "<f4").tobytes()
            e["parts"][k] = [at, len(b)]
            blob.append(b)
            at += len(b)
        index.append(e)
    tris = 0
    for c, parts in sorted(chunks.items()):
        off, V, F, C, I = 0, [], [], [], []
        for v, f, col, tri in parts:
            V.append(v), F.append(f), C.append(col), I.append(tri.reshape(-1) + off)
            off += len(v)
        tris += sum(len(i) for i in I) // 3
        push("water_%02d" % c, v=np.concatenate(V), f=np.concatenate(F), c=np.concatenate(C), i=np.concatenate(I))
    off, V, U, U2, C, I = 0, [], [], [], [], []
    for v, uv, uv2, col, tri in curtains(H):
        V.append(v), U.append(uv), U2.append(uv2), C.append(col), I.append(tri.reshape(-1) + off)
        off += len(v)
    push("falls", v=np.concatenate(V), uv=np.concatenate(U), f=np.concatenate(U2), c=np.concatenate(C), i=np.concatenate(I))
    open(os.path.join(OUT, "pack/water.bin"), "wb").write(b"".join(blob))
    json.dump(index, open(os.path.join(OUT, "pack/water.json"), "w"))
    print(len(chunks), "chunks", tris, "triangles", at // 1000, "KB")


if __name__ == "__main__":
    main()
