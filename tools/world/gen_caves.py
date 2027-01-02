#!/usr/bin/env python3
"""Caves: the land has a trench for each one. Here it gets its vault of rock, a mouth, and the untouched hillside as a lid.
Writes .scratch/caves/all.{bin,json}; pack_caves.gd turns that into meshes and collision."""
import json
import os
import pickle

import wnoise  # noqa: F401
import numpy as np

import layout as L
from gen_places import blob
from plantmesh import SCRATCH, norm
from propkit import shade_of

OUT = os.path.join(SCRATCH, "caves")
RED = {"tyrant_cave"}


def noise3(p, scale, seed):
    """Smooth value in about -1..1 from a few turned waves: enough for lumps of rock, no lattice."""
    r = np.random.default_rng(seed)
    out = np.zeros(p.shape[:-1])
    amp, total = 1.0, 0.0
    for o in range(4):
        for _ in range(3):
            d = norm(r.normal(size=3)) * 2 * np.pi / (scale * 0.5 ** o) * r.uniform(0.6, 1.3)
            e = norm(r.normal(size=3)) * 2 * np.pi / (scale * 0.5 ** o) * r.uniform(0.5, 1.1)
            out += amp * np.sin(p @ d + r.uniform(0, 6.28) + 1.3 * np.sin(p @ e + r.uniform(0, 6.28)))
            total += amp * 0.62
        amp *= 0.52
    return out / total


def grid_mesh(V, want):
    """Rows x columns of points -> positions, smooth normals, clockwise indices. want: rough direction of the visible side per point."""
    R, C = V.shape[:2]
    du, dv = np.gradient(V, axis=1), np.gradient(V, axis=0)
    n = -norm(np.cross(du, dv) + 1e-9)
    flip = (n * want).sum() < 0
    idx = []
    for i in range(R - 1):
        for j in range(C - 1):
            a = i * C + j
            q = [a, a + 1, a + C, a + 1, a + C + 1, a + C]
            idx += q if not flip else q[::-1]
    return V.reshape(-1, 3), (-n if flip else n).reshape(-1, 3), np.array(idx)


def main():
    os.makedirs(OUT, exist_ok=True)
    z = np.load(os.path.join(SCRATCH, "world/land_1.npz"))
    H, skin, trench = z["H"], z["skin"], z["mask_trench"]
    caves = pickle.load(open(os.path.join(SCRATCH, "world/vectors.pkl"), "rb"))["caves"]

    def at(a, x, zz):
        fx, fz = np.clip(x + L.HALF, 0, 2047.99), np.clip(zz + L.HALF, 0, 2047.99)
        ix, iz = fx.astype(int), fz.astype(int)
        u, v = fx - ix, fz - iz
        return (a[iz, ix] * (1 - u) + a[iz, ix + 1] * u) * (1 - v) + (a[iz + 1, ix] * (1 - u) + a[iz + 1, ix + 1] * u) * v
    info, names = {}, []
    for name, c in caves.items():
        cur, floor = np.asarray(c["curve"]), np.asarray(c["floor"])
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(cur[:, :2], axis=0).T))])
        L0 = s[-1]
        st = np.linspace(-1.6, L0 + (1.6 if c["open_end"] else 0.0), max(int(L0 / 0.85), 12))
        x, zz = np.interp(st, s, cur[:, 0]), np.interp(st, s, cur[:, 1])
        d0 = norm(cur[1, :2] - cur[0, :2])
        d1 = norm(cur[-1, :2] - cur[-2, :2])
        x, zz = x + np.minimum(st, 0) * d0[0] + np.maximum(st - L0, 0) * d1[0], zz + np.minimum(st, 0) * d0[1] + np.maximum(st - L0, 0) * d1[1]
        half, vault, fl = np.interp(st, s, cur[:, 2]), np.interp(st, s, cur[:, 3]), np.interp(st, s, floor)
        if not c["open_end"]:                       # rounded end
            k = np.sqrt(np.clip(1 - np.linspace(0, 1, 7)[1:] ** 2, 0, 1))
            reach = half[-1] * 0.75
            e = np.linspace(0, 1, 7)[1:] * reach
            x, zz = np.append(x, x[-1] + d1[0] * (e - 0.4)), np.append(zz, zz[-1] + d1[1] * (e - 0.4))
            half, vault, fl, st = np.append(half, half[-1] * np.maximum(k, 0.03)), np.append(vault, vault[-1] * np.maximum(k, 0.03)), np.append(fl, np.full(6, fl[-1])), np.append(st, L0 + e)
        t = norm(np.stack([np.gradient(x), np.gradient(zz)], -1))
        right = np.stack([-t[:, 1], t[:, 0]], -1)
        n = 26 if half.max() < 7 else 34
        a = np.linspace(-0.32, np.pi + 0.32, n)
        ca, sa = np.cos(a), np.sin(a)
        prof_x = np.sign(ca) * np.abs(ca) ** 0.85
        prof_y = np.sign(sa) * np.abs(sa) ** 0.80
        w = (half - 0.12)[:, None]
        V = np.stack([x[:, None] + right[:, :1] * prof_x * w, fl[:, None] + np.where(prof_y > 0, prof_y * vault[:, None], prof_y * 1.6), zz[:, None] + right[:, 1:] * prof_x * w], -1)
        out = np.stack([right[:, :1] * ca, np.broadcast_to(sa, (len(x), n)), right[:, 1:] * ca], -1)
        lump = noise3(V, 4.6, 11) * 0.42 + noise3(V, 1.7, 12) * 0.16
        up = np.clip(sa, 0, 1)[None, :]
        inner = V - out * (np.clip(0.30 - lump, 0.0, 1.1) * (0.35 + 0.65 * up))[..., None] * np.clip(half / 3.0, 0.15, 1.3)[:, None, None]
        daylight = np.clip(1 - np.maximum(st, 0) / (5.0 + 1.6 * half), 0, 1) ** 1.4
        if c["open_end"]:
            daylight = np.maximum(daylight, np.clip(1 - np.maximum(L0 - st, 0) / (5.0 + 1.6 * half), 0, 1) ** 1.4)
        red = 1.0 if name in RED else 0.0
        parts = [grid_mesh(inner, -out)]
        cols = [np.stack([np.ones(V.shape[:2]), np.zeros(V.shape[:2]), np.full(V.shape[:2], red), np.broadcast_to(daylight[:, None], V.shape[:2])], -1).reshape(-1, 4)]
        ends = [0] + ([len(x) - 1] if c["open_end"] else [])
        for e in ends:                              # the mouth: outer shell over the first metres, lip between inside and outside
            rows = np.arange(0, 9) if e == 0 else np.arange(len(x) - 1, len(x) - 10, -1)
            over = 0.55 + 0.40 * np.clip(noise3(V[rows], 2.6, 21), -1, 1) + 0.35 * np.linspace(0, 1, len(rows))[:, None]
            shell = V[rows] + out[rows] * over[..., None]
            lip = (inner[rows[0]] + shell[0]) / 2 + (-d0[0] if e == 0 else d1[0]) * np.array([0.34, 0, 0]) + (-d0[1] if e == 0 else d1[1]) * np.array([0, 0, 0.34])
            shell = np.concatenate([inner[rows[:1]], lip[None], shell], 0)
            parts.append(grid_mesh(shell, np.concatenate([out[rows[:1]], out[rows[:1]], out[rows]], 0)))
            k = np.ones(shell.shape[:2])
            cols.append(np.stack([k, k * 0.65, k * red, k], -1).reshape(-1, 4))
        # rocks that lean against the mouth
        r = np.random.default_rng(len(name))
        from propkit import Prop
        for e in ends:
            way = -d0 if e == 0 else d1
            for i in range(11):
                side = -1 if i % 2 else 1
                size = r.uniform(0.8, 2.3) * (1.25 if half[e] > 6 else 1.0) * (0.75 if i > 6 else 1.0)
                off, fwd = half[e] + 0.25 + r.uniform(0.1, 1.0) + size * 0.35, r.uniform(-2.2, 1.2)
                if i > 7:                           # fallen stones in front
                    off, fwd, size = half[e] * r.uniform(0.75, 1.2), r.uniform(1.0, 4.2), r.uniform(0.35, 0.8)
                px, pz = x[e] + right[e, 0] * side * off + way[0] * fwd, zz[e] + right[e, 1] * side * off + way[1] * fwd
                p = Prop(100 + i, 0)
                p.lump((size * 1.25, size, size * 1.05), "stone", (1, 1, 1), (0, 0, 0), 0.13, 2.9, 8, 1000 + i + len(name) * 31, yaw=r.uniform(0, 360))
                v, nn = np.concatenate(p.m.v), np.concatenate(p.m.n)
                y = float(at(H, np.array([px]), np.array([pz]))[0]) + size * 0.22
                v = v + [px, y, pz]
                parts.append((v, nn, np.concatenate(p.m.i)))
                cols.append(np.tile([1.0, 0.8, red, 1.0], (len(v), 1)))
        off = np.cumsum([0] + [len(p[0]) for p in parts[:-1]])
        v = np.concatenate([p[0] for p in parts])
        nn = np.concatenate([p[1] for p in parts])
        idx = np.concatenate([p[2] + o for p, o in zip(parts, off)])
        col = np.concatenate(cols)
        centre = np.array([x[len(x) // 3], fl[0], zz[len(x) // 3]]).round(1)
        sh = shade_of(v - centre + [0, 0.0, 0], nn, idx.reshape(-1, 3), 14, 3.0)
        col[:, 0] = np.clip(sh * 1.1, 0.25, 1)
        zero = np.zeros((len(v), 2))
        np.savez(os.path.join(OUT, name + "_rock.npz"), v=v - centre, n=nn, t=np.tile([1.0, 0, 0, 1], (len(v), 1)), uv=zero, c=col, l=zero, i=idx)

        # the hillside above: every cell of the trench whose four corners lie over the vault
        ix0, ix1 = int(x.min() + L.HALF) - 16, int(x.max() + L.HALF) + 17
        iz0, iz1 = int(zz.min() + L.HALF) - 16, int(zz.max() + L.HALF) + 17
        gx, gz = np.meshgrid(np.arange(ix0, ix1 + 1), np.arange(iz0, iz1 + 1))
        px, pz = gx - L.HALF, gz - L.HALF
        sk, tr = skin[iz0:iz1 + 1, ix0:ix1 + 1], trench[iz0:iz1 + 1, ix0:ix1 + 1]
        land_ = H[iz0:iz1 + 1, ix0:ix1 + 1]
        q = np.stack([px.ravel(), pz.ravel()], -1)
        dist = np.hypot(q[:, None, 0] - x[None], q[:, None, 1] - zz[None])
        k = dist.argmin(1)
        dd = dist.min(1)
        top = (fl[k] + vault[k] * np.sqrt(np.clip(1 - (dd / (half[k] + 0.3)) ** 2, 0, 1)) + 0.1).reshape(px.shape)
        open_ = (sk < top) & (dd.reshape(px.shape) < half[k].reshape(px.shape) + 0.6) & (sk - land_ > 0.15)
        in_front = (((px - x[0]) * d0[0] + (pz - zz[0]) * d0[1]) < 0.2) & (sk - land_ > 0.15)
        sk = np.where(open_, np.maximum(sk, top + 0.35), sk)      # the edge of the hole lies on the arch
        from scipy import ndimage
        near = ndimage.maximum_filter(tr, 5) > 0.5
        ok = near[:-1, :-1] & near[1:, 1:] & near[:-1, 1:] & near[1:, :-1]
        ok &= ~(in_front[:-1, :-1] | in_front[1:, 1:] | in_front[:-1, 1:] | in_front[1:, :-1])
        ok &= ~(open_[:-1, :-1] & open_[1:, 1:] & open_[:-1, 1:] & open_[1:, :-1])
        gy, gxx = np.gradient(skin[iz0 - 1:iz1 + 2, ix0 - 1:ix1 + 2])
        nrm = norm(np.stack([-gxx[1:-1, 1:-1], np.ones_like(sk), -gy[1:-1, 1:-1]], -1)).reshape(-1, 3)
        sv = np.stack([px, sk + 0.03, pz], -1).reshape(-1, 3).astype(float)
        W = px.shape[1]
        tri = []
        for j, i in zip(*np.nonzero(ok)):
            p0 = j * W + i
            tri += [p0, p0 + 1, p0 + W, p0 + 1, p0 + W + 1, p0 + W]
        tri = np.array(tri, int)
        used = np.unique(tri)
        remap = np.full(len(sv), -1)
        remap[used] = np.arange(len(used))
        sv, nrm, tri = sv[used], nrm[used], remap[tri]
        zero = np.zeros((len(sv), 2))
        np.savez(os.path.join(OUT, name + "_lid.npz"), v=sv - centre, n=nrm, t=np.tile([1.0, 0, 0, 1], (len(sv), 1)), uv=zero, c=np.tile([1.0, 0.9, red, 1.0], (len(sv), 1)), l=zero, i=tri)
        names += [name + "_rock", name + "_lid"]
        info[name] = dict(at=centre.tolist(), radius=float(np.abs(v - centre).max()), deep=[float(x[len(x) // 2]), float(fl[len(x) // 2]), float(zz[len(x) // 2])])
        print("  %-14s rock %5d  lid %5d triangles, length %.0f m" % (name, len(idx) // 3, len(tri) // 3, L0))
    json.dump(dict(meshes=blob(OUT, names, "all"), caves=info), open(os.path.join(OUT, "all.json"), "w"))


if __name__ == "__main__":
    main()
