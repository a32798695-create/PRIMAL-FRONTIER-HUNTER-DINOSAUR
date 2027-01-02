"""Mesh building for everything that people made: bevelled boxes, turned parts, poles, ropes and cloth, with baked ambient shade.

COLOR  rgb tint (linear), a shade baked by rays
UV2    x texture layer (gen_prop_tex.LAYERS), y glow 0..1, or -1..0 how far cloth moves in the wind"""
from contextlib import contextmanager

import numpy as np

from plantmesh import Mesh, norm

TILE = 1.6
LAYER = {n: i for i, n in enumerate(["canvas", "planks", "timber", "bark", "paint", "steel", "leather", "thatch", "stone", "relief", "bone", "paper", "hide", "blanket", "shingle", "rope"])}
ALONG_V = {"timber", "bark", "rope", "bone", "shingle"}       # layers whose grain runs along v
WHITE = (1.0, 1.0, 1.0)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    """Degrees; yaw turns -Z towards -X like in Godot, pitch lifts the front, roll around the front axis."""
    a, b, c = np.radians([yaw, pitch, roll])
    Y = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    X = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


class Prop:
    """One thing. Front looks along -Z, origin on the ground."""

    def __init__(self, seed=1, lod=0):
        self.r = np.random.default_rng(seed)
        self.lod = lod
        self.m = Mesh()
        self.frames = [(np.eye(3), np.zeros(3))]
        self.solids = []        # ("box", x, y, z, sx, sy, sz, yaw) or ("round", x, z, radius, y0, y1)
        self.blocks = []        # (x, z, radius) that walkers keep away from
        self.lights = []        # (x, y, z, kind)
        self.extra = {}

    def pick(self, fine, coarse):
        return coarse if self.lod else fine

    @contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0):
        R, t = self.frames[-1]
        self.frames.append((R @ rot(yaw, pitch, roll), t + R @ np.array([x, y, z], float)))
        try:
            yield self
        finally:
            self.frames.pop()

    def point(self, p):
        R, t = self.frames[-1]
        return R @ np.asarray(p, float) + t

    def _add(self, v, n, t, uv, layer, tint, idx, glow=0.0):
        R, o = self.frames[-1]
        v, n, t = np.asarray(v, float), np.asarray(n, float), np.asarray(t, float)
        c = np.ones((len(v), 4))
        c[:, :3] = tint
        l = np.tile([LAYER[layer], 0.0], (len(v), 1))
        l[:, 1] = glow
        n = norm(n @ R.T)
        tan = norm(t @ R.T)
        # v runs against the binormal of Godot's convention: fix the sign per vertex from the uv orientation
        self.m.add(v @ R.T + o, n, np.concatenate([tan, np.ones((len(v), 1))], -1), uv, c, l, idx)

    # ------------------------------------------------------------ solid shapes
    def box(self, size, layer="planks", tint=WHITE, pos=(0, 0, 0), bevel=0.008, grain=None, glow=0.0, uv_at=None, sheet=None):
        """Box around pos. sheet = (column, row) of the paper atlas shown on the front (-Z) face."""
        h = np.asarray(size, float) / 2
        b = 0.0 if self.lod else min(bevel, h.min() * 0.45)
        long = int(np.argmax(h)) if grain is None else grain
        off = self.r.random(2) * 3 if uv_at is None else np.asarray(uv_at, float)
        V, N, T, U = [], [], [], []
        corner = {}
        for ax in range(3):
            for s in (-1, 1):
                o1, o2 = [a for a in range(3) if a != ax]
                along, across = (long, o1 if o2 == long else o2) if long in (o1, o2) else (o1, o2)
                nn = np.zeros(3)
                nn[ax] = s
                for i in (-1, 1):
                    for j in (-1, 1):
                        p = np.zeros(3)
                        p[ax] = s * h[ax]
                        p[along] = i * (h[along] - b)
                        p[across] = j * (h[across] - b)
                        key = [0, 0, 0]
                        key[ax], key[along], key[across] = s, i, j
                        corner[(ax, tuple(key))] = len(V)
                        V.append(p + np.asarray(pos, float))
                        N.append(nn)
                        tt = np.zeros(3)
                        uv = np.array([p[along], p[across]]) / TILE + off
                        if layer in ALONG_V:
                            uv = uv[::-1]
                            tt[across] = 1
                        else:
                            tt[along] = 1
                        T.append(tt)
                        U.append(uv)
        idx = []

        def quad(a, b_, c, d, want):
            p = [V[k] for k in (a, b_, c)]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            # Godot's front faces are clockwise
            idx.extend([a, b_, c, a, c, d] if n @ want < 0 else [a, c, b_, a, d, c])
        for ax in range(3):
            o1, o2 = [a for a in range(3) if a != ax]
            for s in (-1, 1):
                k = []
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    key = [0, 0, 0]
                    key[ax], key[o1], key[o2] = s, i, j
                    k.append(corner[(ax, tuple(key))])
                w = np.zeros(3)
                w[ax] = s
                quad(*k, w)
        if b > 0:
            for ax in range(3):                       # edges parallel to ax
                o1, o2 = [a for a in range(3) if a != ax]
                for s1 in (-1, 1):
                    for s2 in (-1, 1):
                        k = []
                        for face, e in ((o1, -1), (o1, 1), (o2, 1), (o2, -1)):
                            key = [0, 0, 0]
                            key[ax], key[o1], key[o2] = e, s1, s2
                            k.append(corner[(face, tuple(key))])
                        w = np.zeros(3)
                        w[o1], w[o2] = s1, s2
                        quad(*k, w)
            for s in np.ndindex(2, 2, 2):
                key = tuple(int(2 * q - 1) for q in s)
                k = [corner[(ax, key)] for ax in range(3)]
                n = np.cross(V[k[1]] - V[k[0]], V[k[2]] - V[k[0]])
                idx.extend(k if n @ np.array(key) < 0 else [k[0], k[2], k[1]])
        self._add(V, N, T, U, layer, tint, idx, glow)
        if sheet is not None:
            self.paper(size[0] * 0.94, size[1] * 0.94, sheet, (pos[0], pos[1], pos[2] - h[2] - 0.002), curl=0.0)

    def paper(self, w, h, sheet, pos, curl=0.02, flat=False, span=1, tint=WHITE):
        """A sheet of the atlas: upright facing -Z, or lying on a table."""
        n = self.pick(3, 1) if curl else 1
        s = np.linspace(0, 1, n + 1)
        q = 0.25
        V, U = [], []
        for v in s:
            for u in s:
                bulge = -curl * ((2 * u - 1) ** 4 + (2 * v - 1) ** 4) * 0.5
                # seen from -Z the picture must not be mirrored
                p = [-(u - 0.5) * w, (0.5 - v) * h, bulge] if not flat else [(u - 0.5) * w, -bulge, (v - 0.5) * h]
                V.append(np.array(p) + np.asarray(pos, float))
                U.append([(sheet[0] + 0.01 + u * (span - 0.02)) * q, (sheet[1] + 0.01 + v * (span - 0.02)) * q])
        N = np.tile([0, 1, 0] if flat else [0, 0, -1], (len(V), 1))
        T = np.tile([1, 0, 0] if flat else [-1, 0, 0], (len(V), 1))
        idx = []
        for i in range(n):
            for j in range(n):
                a = i * (n + 1) + j
                idx += [a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1]
        self._add(V, N, T, U, "paper", tint, idx)

    def lathe(self, profile, sides=12, layer="timber", tint=WHITE, pos=(0, 0, 0), glow=0.0, squash=1.0, jitter=0.0, around=None):
        """Turned body around the y axis: profile = [(radius, y), ...] from bottom to top. Repeat a point for a hard edge."""
        sides = self.pick(sides, max(sides // 2, 5))
        pr = np.asarray(profile, float)
        th = np.linspace(0, 2 * np.pi, sides + 1)
        wob = 1 + self.r.normal(0, jitter, sides + 1) if jitter else np.ones(sides + 1)
        wob[-1] = wob[0]
        d = np.diff(pr, axis=0)
        ln = np.hypot(d[:, 0], d[:, 1])
        arc = np.concatenate([[0], np.cumsum(ln)])
        rep = around if around else max(round(2 * np.pi * pr[:, 0].max() / TILE * 1.2), 1)
        off = self.r.random(2)
        V, N, T, U, idx = [], [], [], [], []
        k = 0
        for i in range(len(pr) - 1):
            if ln[i] < 1e-6:
                continue
            slope = np.array([d[i, 1], -d[i, 0]]) / ln[i]
            # smooth across soft bends, hard where a point is repeated
            a = slope if i == 0 or ln[i - 1] < 1e-6 else norm(slope + np.array([d[i - 1, 1], -d[i - 1, 0]]) / ln[i - 1])
            b = slope if i == len(pr) - 2 or ln[i + 1] < 1e-6 else norm(slope + np.array([d[i + 1, 1], -d[i + 1, 0]]) / ln[i + 1])
            for q, nn in ((i, a), (i + 1, b)):
                for j, t in enumerate(th):
                    V.append([np.cos(t) * pr[q, 0] * wob[j] + pos[0], pr[q, 1] + pos[1], np.sin(t) * pr[q, 0] * wob[j] * squash + pos[2]])
                    N.append([np.cos(t) * nn[0], nn[1], np.sin(t) * nn[0]])
                    T.append([-np.sin(t), 0, np.cos(t)])
                    U.append([t / (2 * np.pi) * rep + off[0], -arc[q] / TILE + off[1]] if layer in ALONG_V else [arc[q] / TILE + off[0], t / (2 * np.pi) * rep + off[1]])
            for j in range(sides):
                p = k + j
                idx += [p, p + 1, p + sides + 1, p + 1, p + sides + 2, p + sides + 1]
            k += 2 * (sides + 1)
        self._add(V, N, T, U, layer, tint, idx, glow)

    def pole(self, a, b, r0, r1=None, sides=8, layer="timber", tint=WHITE, caps=True, bend=0.0, glow=0.0, rings=None):
        """Round pole, rope or wire from a to b. bend = sag in metres (catenary, positive hangs down)."""
        r1 = r0 if r1 is None else r1
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = rings if rings else (2 if bend == 0 else self.pick(9, 4))
        sides = self.pick(sides, max(min(sides, 5) - 1, 3))
        t = np.linspace(0, 1, n)[:, None]
        p = a + (b - a) * t
        p[:, 1] -= bend * 4 * t[:, 0] * (1 - t[:, 0])
        self.tube(p, np.linspace(r0, r1, n), sides, layer, tint, caps, glow)

    def tube(self, path, radii, sides=8, layer="timber", tint=WHITE, caps=True, glow=0.0, shape=None):
        p = np.asarray(path, float)
        r = np.broadcast_to(np.asarray(radii, float), (len(p),))
        d = norm(np.gradient(p, axis=0))
        ref = np.array([0, 1.0, 0]) if abs(d[0, 1]) < 0.9 else np.array([1.0, 0, 0])
        e = norm(ref - d[0] * (ref @ d[0]))
        th = np.linspace(0, 2 * np.pi, sides + 1)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        rep = max(round(2 * np.pi * r.max() / TILE * 1.3), 1) if layer != "rope" else 1 / 16
        if layer in ("timber", "bark") and r.max() < 0.09:
            rep = 0.25
        off = self.r.random(2) if layer != "rope" else np.array([self.r.integers(0, 16) / 16, self.r.random()])
        V, N, T, U, idx = [], [], [], [], []
        for i in range(len(p)):
            e = norm(e - d[i] * (e @ d[i]))
            f = np.cross(d[i], e)
            k = np.ones(sides + 1) if shape is None else shape(th, i)
            out = np.cos(th)[:, None] * e + np.sin(th)[:, None] * f
            V.append(p[i] + out * (r[i] * k)[:, None])
            N.append(out)
            T.append(-np.sin(th)[:, None] * e + np.cos(th)[:, None] * f)
            u = np.stack([th / (2 * np.pi) * rep + off[0], np.full(sides + 1, -arc[i] / TILE + off[1])], -1)
            U.append(u if layer in ALONG_V else u[:, ::-1])
        V, N = np.array(V), np.array(N)
        if shape is not None:
            du = np.roll(V[:, :-1], -1, 1) - np.roll(V[:, :-1], 1, 1)
            du = np.concatenate([du, du[:, :1]], 1)
            nn = np.cross(du, np.gradient(V, axis=0))
            N = norm(nn * np.sign((nn * N).sum(-1, keepdims=True) + 1e-9))
        s1 = sides + 1
        for i in range(len(p) - 1):
            for j in range(sides):
                a = i * s1 + j
                idx += [a, a + s1, a + 1, a + 1, a + s1, a + s1 + 1]
        self._add(V.reshape(-1, 3), N.reshape(-1, 3), np.array(T).reshape(-1, 3), np.array(U).reshape(-1, 2), layer, tint, idx, glow)
        if caps and r.max() > 0.012:
            for i, s in ((0, -1), (len(p) - 1, 1)):
                ring = V[i, :-1]
                c = p[i]
                k = len(ring)
                vv = np.concatenate([ring, c[None]])
                uu = np.concatenate([np.stack([np.cos(th[:-1]), np.sin(th[:-1])], -1) * r[i] / TILE, [[0, 0]]]) + 0.3
                ii = []
                for j in range(k):
                    ii += [j, (j + 1) % k, k] if s < 0 else [(j + 1) % k, j, k]
                cap = "timber" if layer == "bark" else layer
                self._add(vv, np.tile(d[i] * s, (k + 1, 1)), np.tile(e, (k + 1, 1)), uu, cap, np.asarray(tint) * (1.25 if layer == "bark" else 1.0), ii, glow)

    def sheet(self, grid, layer="canvas", tint=WHITE, uv=None, both=True, wind=None, thick=0.012):
        """Cloth or any bent surface: grid (rows, columns, 3). Both sides get their own faces. wind: 0..1 per point."""
        g = np.asarray(grid, float)
        R, C = g.shape[:2]
        du = np.gradient(g, axis=1)
        dv = np.gradient(g, axis=0)
        n = np.cross(du, dv)
        n = norm(n + 1e-9)
        if uv is None:
            s = np.cumsum(np.concatenate([np.zeros((R, 1)), np.linalg.norm(np.diff(g, axis=1), axis=2)], 1), 1)
            t = np.cumsum(np.concatenate([np.zeros((1, C)), np.linalg.norm(np.diff(g, axis=0), axis=2)], 0), 0)
            uv = np.stack([s, t], -1) / TILE + self.r.random(2)
        idx = []
        for i in range(R - 1):
            for j in range(C - 1):
                a = i * C + j
                idx += [a, a + 1, a + C, a + 1, a + C + 1, a + C]
        idx = np.array(idx)
        glow = np.zeros(R * C) if wind is None else -np.asarray(wind, float).reshape(-1)
        # indices above are clockwise seen from -n, so the front side carries the turned normal
        self._add((g - n * thick / 2).reshape(-1, 3), (-n).reshape(-1, 3), du.reshape(-1, 3), uv.reshape(-1, 2), layer, tint, idx, glow)
        if both:
            self._add((g + n * thick / 2).reshape(-1, 3), n.reshape(-1, 3), du.reshape(-1, 3), uv.reshape(-1, 2), layer, np.asarray(tint) * 0.92, idx[::-1], glow)

    def lump(self, size, layer="canvas", tint=WHITE, pos=(0, 0, 0), rough=0.12, power=2.6, detail=7, seed=None, floor=None, yaw=0.0):
        """Rounded block: stone, sack, loaf. power 2 = ellipsoid, higher = boxier. floor = y below which it is cut flat."""
        r = np.random.default_rng(int(self.r.integers(1 << 30)) if seed is None else seed)
        nu, nv = self.pick((detail * 2, detail), (max(detail, 6), max(detail // 2, 4)))
        th, ph = np.meshgrid(np.linspace(0, 2 * np.pi, nu + 1), np.linspace(0, np.pi, nv + 1))
        d = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], -1)
        k = (np.abs(d) ** power).sum(-1) ** (-1 / power)
        w = np.zeros(d.shape[:2])
        for o in range(3):
            f = r.normal(0, 1.6 * 1.9 ** o, (3, 3))
            w += np.sin(d @ f[0] + r.uniform(0, 6)) * np.sin(d @ f[1] + r.uniform(0, 6)) * 0.55 ** o
        k = k * (1 + rough * w)
        v = d * k[..., None] * np.asarray(size, float) / 2
        v[:, -1] = v[:, 0]
        v[0], v[-1] = v[0].mean(0), v[-1].mean(0)
        v = v @ rot(yaw).T
        if floor is not None:
            v[..., 1] = np.maximum(v[..., 1], floor)
        du, dv = np.gradient(v, axis=1), np.gradient(v, axis=0)
        du[:, 0] = du[:, -1] = (v[:, 1] - v[:, -2]) / 2
        n = np.cross(du, dv)
        n[0], n[-1] = (0, 1, 0), (0, -1, 0)
        n = norm(n * np.sign((n * v).sum(-1, keepdims=True) + 1e-9) + 1e-9)
        m = float(np.mean(size))
        rep = max(round(np.pi * m / TILE * 1.1), 1)
        u = np.stack([th / (2 * np.pi) * rep, ph / np.pi * max(m * 1.57 / TILE, 0.25)], -1) + r.random(2)
        idx = []
        for i in range(nv):
            for j in range(nu):
                a = i * (nu + 1) + j
                idx += [a, a + 1, a + nu + 1, a + 1, a + nu + 2, a + nu + 1]
        self._add(v.reshape(-1, 3) + np.asarray(pos, float), n.reshape(-1, 3), (du + 1e-6).reshape(-1, 3), u.reshape(-1, 2), layer, tint, idx)

    # ------------------------------------------------------------ what the game has to know
    def solid_box(self, x, y, z, sx, sy, sz, yaw=0.0):
        self.solids.append(("box", x, y, z, sx, sy, sz, yaw))

    def solid_round(self, x, z, r, y0, y1):
        self.solids.append(("round", x, z, r, y0, y1))

    def block(self, x, z, r):
        self.blocks.append((x, z, r))

    def block_line(self, x0, z0, x1, z1, r):
        n = max(int(np.hypot(x1 - x0, z1 - z0) / (r * 1.3)), 1) + 1
        for t in np.linspace(0, 1, n):
            self.blocks.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, r))

    def arrays(self, shade=True):
        a = self.m.arrays()
        # tangent sign: v of our textures points against the binormal cross(n, t) or along it, measured per triangle
        tri = a["i"].reshape(-1, 3)
        v, uv, n, t = a["v"], a["uv"], a["n"], a["t"][:, :3]
        e1, e2 = v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]
        d1, d2 = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        tu = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]
        tv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
        TU, TV = np.zeros_like(v), np.zeros_like(v)
        for k in range(3):
            np.add.at(TU, tri[:, k], norm(tu))
            np.add.at(TV, tri[:, k], norm(tv))
        T = norm(TU - n * (TU * n).sum(-1, keepdims=True) + t * 1e-4)
        a["t"] = np.concatenate([T, np.where((np.cross(n, T) * TV).sum(-1) >= 0, 1.0, -1.0)[:, None]], -1).astype(np.float32)
        if shade:
            a["c"][:, 3] = shade_of(a["v"], a["n"], tri)
        return a


_DIRS = None


def shade_of(v, n, tri, rays=26, reach=1.6):
    """Share of the sky a vertex sees, by ray casting against the thing itself and the ground."""
    global _DIRS
    import bpy  # noqa: F401
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([Vector(p) for p in v.tolist()], tri.tolist(), all_triangles=True)
    if _DIRS is None:
        k = np.arange(rays) + 0.5
        ph = np.arccos(1 - k / rays * 0.97)
        th = k * 2.39996
        _DIRS = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], -1)
    # equal points with equal normals share a result
    key = np.round(np.concatenate([v * 200, n * 8], -1)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    out = np.zeros(len(first), np.float32)
    for q, i in enumerate(first):
        nn = n[i].astype(float)
        a = norm(np.cross(nn, [0.3, 0.1, 0.9] if abs(nn[1]) > 0.8 else [0, 1, 0]))
        b = np.cross(nn, a)
        D = _DIRS[:, :1] * a + _DIRS[:, 1:2] * nn + _DIRS[:, 2:] * b
        o = v[i].astype(float) + nn * 0.012
        s = 0.0
        for d in D:
            hit = tree.ray_cast(Vector(o), Vector(d), reach)
            f = hit[3]
            light = 1.0
            if f is not None:
                light = (f / reach) ** 0.7 * 0.75
            if d[1] < -0.02:
                g = o[1] / -d[1]
                if f is None or g < f:
                    light = min(0.35 + 0.35 * min(g / reach, 1.0), light)
            s += light
        out[q] = s / len(D)
    return np.clip(out[inv.reshape(-1)] * 1.12, 0.05, 1.0)
