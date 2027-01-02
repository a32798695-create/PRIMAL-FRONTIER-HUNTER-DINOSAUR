"""Mesh building for plants: tapered tubes for wood, bent cards for foliage, in the vertex layout of plant.gdshader.

COLOR  r light that reaches the spot, g phase of its movement, b how far it swings with its branch, a how much it flutters
UV2    x texture layer (0-7 wood, 8+ foliage), y free tint 0..1"""
import json
import os

import numpy as np

SCRATCH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch")
BARK = {n: i for i, n in enumerate(["redwood", "conifer", "oak", "smooth", "fibrous", "scales", "deadwood", "mossy"])}
FOLIAGE_BASE = 8
TILE = 1.6


def load_cards():
    return json.load(open(os.path.join(SCRATCH, "foliage/cards.json")))


def norm(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def spin(v, axis, a):
    axis = norm(np.asarray(axis, float))
    v = np.asarray(v, float)
    return v * np.cos(a) + np.cross(axis, v) * np.sin(a) + axis * (v @ axis)[..., None] * (1 - np.cos(a)) if v.ndim > 1 else v * np.cos(a) + np.cross(axis, v) * np.sin(a) + axis * (v @ axis) * (1 - np.cos(a))


def resample(points, n):
    """n points at even distance along a polyline."""
    p = np.asarray(points, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(3)], -1)


class Mesh:
    def __init__(self):
        self.v, self.n, self.t, self.uv, self.c, self.l, self.i = [], [], [], [], [], [], []
        self.count = 0

    def add(self, v, n, t, uv, c, l, idx):
        self.v.append(np.asarray(v, np.float32))
        self.n.append(norm(np.asarray(n, np.float32)))
        self.t.append(np.asarray(t, np.float32))
        self.uv.append(np.asarray(uv, np.float32))
        self.c.append(np.clip(np.asarray(c, np.float32), 0, 1))
        self.l.append(np.asarray(l, np.float32))
        self.i.append(np.asarray(idx, np.int32).ravel() + self.count)
        self.count += len(v)

    def triangles(self):
        return sum(len(i) for i in self.i) // 3

    def tube(self, path, radii, sides, layer, ao=1.0, phase=0.0, flex=(0.0, 0.0), shape=None, tiles=None, tint=0.5, cap=False, v0=0.0):
        """Skin around a path. shape(theta, i) multiplies the radius, flex = swing at start and end, ao = number or one value per ring."""
        p = np.asarray(path, float)
        r = np.asarray(radii, float)
        k = len(p)
        d = np.gradient(p, axis=0)
        d = norm(d)
        ref = np.array([1.0, 0, 0]) if abs(d[0, 0]) < 0.8 else np.array([0, 0, 1.0])
        a = norm(ref - d[0] * (ref @ d[0]))
        th = np.linspace(0, 2 * np.pi, sides + 1)
        arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        tile = TILE * float(np.clip(np.median(r) / 0.35, 1.0, 1.9))
        around = tiles if tiles is not None else max(round(2 * np.pi * np.median(r) / tile * 1.15), 1)
        V, N, T, U = [], [], [], []
        for i in range(k):
            a = norm(a - d[i] * (a @ d[i]))
            b = np.cross(d[i], a)
            m = np.ones(sides + 1) if shape is None else shape(th, i)
            out = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b
            V.append(p[i] + out * (r[i] * m)[:, None])
            N.append(out)
            T.append(-np.sin(th)[:, None] * a + np.cos(th)[:, None] * b)
            U.append(np.stack([th / (2 * np.pi) * around, np.full(sides + 1, v0 - arc[i] / tile)], -1))
        V, N, T, U = np.array(V), np.array(N), np.array(T), np.array(U)
        if shape is not None or k > 2:          # real slopes of the skin
            du = np.roll(V[:, :-1], -1, 1) - np.roll(V[:, :-1], 1, 1)
            du = np.concatenate([du, du[:, :1]], 1)
            dv = np.gradient(V, axis=0)
            nn = np.cross(du, dv)
            nn *= np.sign((nn * N).sum(-1, keepdims=True) + 1e-9)
            N = norm(nn)
        q = np.arange((k - 1) * sides).reshape(k - 1, sides)
        row = q // sides
        col = q % sides
        s1 = sides + 1
        A, B, C, D = row * s1 + col, row * s1 + col + 1, (row + 1) * s1 + col, (row + 1) * s1 + col + 1
        idx = np.stack([A, B, C, B, D, C], -1)
        c = np.zeros((k, s1, 4))
        c[..., 0] = np.asarray(ao)[:, None] if np.ndim(ao) else ao
        c[..., 1] = phase
        c[..., 2] = np.linspace(flex[0], flex[1], k)[:, None]
        l = np.zeros((k, s1, 2))
        l[..., 0] = layer
        l[..., 1] = tint
        # Godot draws clockwise faces; +v runs down the trunk, so the binormal sign is -1 for this winding
        tan = np.concatenate([T, np.full(T.shape[:-1] + (1,), 1.0)], -1)
        self.add(V.reshape(-1, 3), N.reshape(-1, 3), tan.reshape(-1, 4), U.reshape(-1, 2), c.reshape(-1, 4), l.reshape(-1, 2), idx[..., ::-1])
        if cap:
            e = len(p) - 1
            ring = V[e, :-1]
            mid = p[e] + d[e] * r[e] * 0.15
            vv = np.concatenate([ring, mid[None]])
            u = np.stack([np.cos(th[:-1]), np.sin(th[:-1])], -1) * r[e] / TILE + 0.5
            uu = np.concatenate([u, [[0.5, 0.5]]])
            ii = [[(j + 1) % sides, j, sides] for j in range(sides)]
            cc = np.tile([np.asarray(ao).ravel()[-1], phase, flex[1], 0], (sides + 1, 1))
            self.add(vv, np.tile(d[e], (sides + 1, 1)), np.tile(np.append(a, 1.0), (sides + 1, 1)), uu, cc, np.tile([BARK["deadwood"], tint], (sides + 1, 1)), ii)

    def card(self, card, foot, up, side, width, length, droop=0.0, rows=2, ao=(0.8, 1.0), phase=0.0, flex=(0.2, 0.3), flutter=0.5, centre=None, bend=0.7, tint=0.5, cup=0.0, lift=(0.0, 1.0)):
        """A leaf card that starts at `foot`, runs along `up` and sags by `droop` (share of its length). centre = middle of the crown:
        normals lean away from it so that the crown is shaded like a volume."""
        up, side = norm(np.asarray(up, float)), np.asarray(side, float)
        side = norm(side - up * (side @ up))
        u0, v0, u1, v1 = card["rect"]
        k = rows + 1
        t = np.linspace(0, 1, k)
        mid = np.asarray(foot, float) + up * (t * length)[:, None]
        mid[:, 1] -= droop * length * t ** 2
        d = norm(np.gradient(mid, axis=0))
        face = norm(np.cross(side, d))
        L, R = mid - side * width / 2, mid + side * width / 2
        if cup:
            L, R = L + face * cup * width, R + face * cup * width
        V = np.stack([L, R], 1).reshape(-1, 3)
        N = np.repeat(face, 2, 0)
        if centre is not None:
            out = norm(V - np.asarray(centre, float))
            flip = np.sign((N * out).sum(-1, keepdims=True) + 1e-9)
            N = norm(N * flip * (1 - bend) + out * bend + np.array([0, 0.12, 0]))
        U = np.stack([np.tile([u0, u1], k), np.repeat(v1 - (v1 - v0) * (lift[0] + (lift[1] - lift[0]) * t), 2)], -1)
        c = np.zeros((2 * k, 4))
        c[:, 0] = np.repeat(ao[0] + (ao[1] - ao[0]) * t, 2)
        c[:, 1] = phase
        c[:, 2] = np.repeat(flex[0] + (flex[1] - flex[0]) * t, 2)
        c[:, 3] = np.repeat(flutter * t, 2)
        l = np.tile([FOLIAGE_BASE + card["layer"], tint], (2 * k, 1))
        idx = [[2 * j, 2 * j + 1, 2 * j + 2, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(rows)]
        # binormal must point along +v, which is against `up`
        tan = np.tile(side, (2 * k, 1))
        sign = np.sign((np.cross(N, tan) * -np.repeat(d, 2, 0)).sum(-1) + 1e-9)
        self.add(V, N, np.concatenate([tan, sign[:, None]], -1), U, c, l, idx)

    def arrays(self):
        v = np.concatenate(self.v)
        t = np.concatenate(self.t)
        return dict(v=v, n=np.concatenate(self.n), t=np.concatenate([norm(t[:, :3]), t[:, 3:]], -1), uv=np.concatenate(self.uv), c=np.concatenate(self.c), l=np.concatenate(self.l), i=np.concatenate(self.i))
