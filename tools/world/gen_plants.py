#!/usr/bin/env python3
"""Grows every plant of the game: gen_plants.py [names...] -> .scratch/plants/<name>_<variant>_<lod>.npz and plants.json
lod 0 = close, 1 = middle distance, 2 = shadow only. The same random stream is used for all three, so they have the same shape."""
import json
import os
import sys

import numpy as np

from plantmesh import BARK, SCRATCH, Mesh, load_cards, norm, resample, spin

OUT = os.path.join(SCRATCH, "plants")
CARDS = load_cards()
UP = np.array([0.0, 1.0, 0.0])
GOLDEN = 2.39996


def azi(a):
    return np.array([np.cos(a), 0.0, np.sin(a)])


class Plant:
    """Collects wood and cards of one plant and writes them in three levels of detail."""

    def __init__(self, seed, lod):
        self.r = np.random.default_rng(seed)
        self.lod = lod
        self.m = Mesh()
        self.cards = []

    def pick(self, a, b, c):
        return (a, b, c)[self.lod]

    def trunk(self, path, radii, layer, sides=(14, 7, 4), rings=(16, 7, 3), flare=0.0, ribs=0, rib_depth=0.2, flare_height=1.5, ao0=0.55, flex=(0, 0), cap=False, tint=0.5):
        n = self.pick(*rings)
        s = np.linspace(0, 1, len(radii))
        # more rings near the ground, where people look at it
        want = np.linspace(0, 1, n) ** (1.7 if flare else 1.0)
        fine = resample(path, 200)
        p = np.stack([np.interp(want, np.linspace(0, 1, 200), fine[:, k]) for k in range(3)], -1)
        rr = np.interp(want, s, radii)
        h = p[:, 1] - p[0, 1]
        rr = rr * (1 + flare * np.exp(-h / flare_height))
        ph = self.r.uniform(0, 6.28, 3)

        def shape(th, i):
            e = np.exp(-max(h[i], 0) / (flare_height * 1.5))
            w = 1 + 0.035 * np.sin(2 * th + ph[0] + h[i] * 0.3) + 0.03 * np.sin(3 * th + ph[1])
            if ribs:
                w = w + rib_depth * e * (np.abs(np.cos(ribs * 0.5 * th + ph[2] + 0.5 * np.sin(th))) ** 0.8 * 1.6 - 0.9)
            return w
        ao = np.clip(ao0 + (1 - ao0) * np.minimum(h / 1.2, 1.0), 0, 1)
        self.m.tube(p, rr, self.pick(*sides), BARK[layer], ao=ao, flex=flex, shape=shape if self.lod < 2 else None, cap=cap, tint=tint)

    def branch(self, path, r0, r1, layer, phase, flex, sides=(5, 3, 0), rings=(5, 3, 0), ao=(0.6, 0.85), tint=0.5):
        s, n = self.pick(*sides), self.pick(*rings)
        if not s:
            return
        p = resample(path, n)
        self.m.tube(p, np.linspace(r0, r1, n), s, BARK[layer], ao=np.linspace(ao[0], ao[1], n), phase=phase, flex=flex, tint=tint)

    def leafcard(self, sheet, name, foot, up, side, width, length, **kw):
        self.cards.append((CARDS[sheet][name], foot, up, side, width, length, kw))

    def finish(self, keep=(1, 3, 9), grow=(1.0, 1.55, 2.5), rows=(2, 1, 1)):
        k, g = self.pick(*keep), self.pick(*grow)
        if k > 1:
            order = np.random.default_rng(5).permutation(len(self.cards))
            chosen = [self.cards[i] for i in sorted(order[:max(len(self.cards) // k, 3)])]
        else:
            chosen = self.cards
        for card, foot, up, side, w, l, kw in chosen:
            kw = dict(kw)
            kw.setdefault("rows", self.pick(*rows))
            if self.lod > 0:
                kw["rows"] = 1
                foot = np.asarray(foot) - norm(np.asarray(up, float)) * l * (g - 1) * 0.35
            self.m.card(card, foot, up, side, w * g, l * g, **kw)
        return self.m


def arc(start, direction, length, sag, n=8, wiggle=0.0, r=None):
    """A branch that starts in `direction` and bends by `sag` metres per metre squared at its end (negative = upwards)."""
    t = np.linspace(0, 1, n)[:, None]
    p = np.asarray(start) + norm(np.asarray(direction, float)) * t * length
    p[:, 1] -= sag * length * t[:, 0] ** 2
    if wiggle and r is not None:
        q = r.normal(0, wiggle * length, (n, 3)) * np.sin(np.pi * t) * 0.5
        p += np.cumsum(q, 0) * 0.4
    return p


def at(path, t):
    s = np.linspace(0, 1, len(path))
    p = np.array([np.interp(t, s, path[:, k]) for k in range(3)])
    e = 0.02
    q = np.array([np.interp(min(t + e, 1), s, path[:, k]) - np.interp(max(t - e, 0), s, path[:, k]) for k in range(3)])
    return p, norm(q)


def sprays(g, path, names, sheet, size, count, t0, centre, ao, phase, flex, roll=0.5, out=0.75, droop=0.18, flutter=0.4, tint=0.5, aspect=0.5):
    """Flat conifer sprays left and right of a branch plus one at its end."""
    r = g.r
    for i in range(count):
        t = t0 + (1 - t0) * (i + 0.5) / count
        p, d = at(path, min(t, 0.98))
        end = i == count - 1
        sd = 1 if i % 2 else -1
        side = norm(np.cross(d, UP) + 1e-6)
        up = d if end else norm(d * (1 - out) + side * sd * out + UP * r.normal(0.05, 0.12))
        across = norm(np.cross(up, UP) + 1e-6)
        across = spin(across, up, r.normal(0, roll))
        L = size * r.uniform(0.8, 1.15) * (1.15 - 0.35 * t)
        a = ao * (0.72 + 0.28 * t)
        g.leafcard(sheet, names[r.integers(len(names))], p - up * 0.04 * L, up, across, L * aspect, L, droop=droop * r.uniform(0.6, 1.5), ao=(a * 0.72, a), phase=(phase + r.random() * 0.15) % 1,
                   flex=(flex * t, flex * (t + 0.25)), centre=centre, flutter=flutter, tint=np.clip(tint + r.normal(0, 0.16), 0, 1))


def tufts(g, at_point, radius, flat, count, sheet, names, size, centre, phase, flex, ao_inner=0.45, flutter=0.7, tint=0.5, down=0.0, aspect=1.0):
    """A cloud of leaf tufts around a branch end, pointing outwards."""
    r = g.r
    off = r.random() * 6.28
    for i in range(count):
        y = 1 - 2 * (i + 0.5) / count
        q = np.sqrt(max(1 - y * y, 0))
        a = off + i * GOLDEN + r.normal(0, 0.25)
        d = norm(np.array([np.cos(a) * q, y * 0.9 - down, np.sin(a) * q]))
        pos = np.asarray(at_point) + d * np.array([radius, radius * flat, radius]) * r.uniform(0.25, 0.62)
        up = norm(d + np.array([0, 0.22 * flat, 0]) + r.normal(0, 0.22, 3))
        side = spin(norm(np.cross(up, UP + r.normal(0, 0.1, 3))), up, r.uniform(-1.2, 1.2))
        s = size * r.uniform(0.82, 1.18)
        depth = np.clip(0.5 + 0.5 * (pos - np.asarray(centre)) @ d / (np.linalg.norm(pos - np.asarray(centre)) + 1e-6), 0, 1)
        ao = ao_inner + (1 - ao_inner) * depth * (0.72 + 0.28 * max(d[1] + 0.3, 0))
        g.leafcard(sheet, names[r.integers(len(names))], pos - up * s * 0.30, up, side, s * aspect, s, droop=r.uniform(0.0, 0.25), ao=(ao * 0.68, min(ao * 1.05, 1)), phase=(phase + r.random() * 0.2) % 1, flex=(flex, flex * 1.2),
                   centre=centre, flutter=flutter, tint=np.clip(tint + r.normal(0, 0.17), 0, 1), bend=0.75)


# ------------------------------------------------------------------ trees
def redwood(g, v):
    r = g.r
    H = [54.0, 46.0, 60.0][v]
    R = [1.55, 1.15, 1.9][v]
    lean = r.normal(0, 0.012, 2)
    y = np.linspace(-0.6, H, 12)
    path = np.stack([lean[0] * y + 0.25 * np.sin(y * 0.10 + v), y, lean[1] * y + 0.2 * np.sin(y * 0.08 + 1)], -1)
    rad = R * np.clip(1 - np.linspace(0, 1, 12), 0, 1) ** 0.85 + 0.05
    g.trunk(path, rad, "redwood", sides=(18, 8, 5), rings=(20, 8, 4), flare=0.75, ribs=9, rib_depth=0.13, flare_height=2.4, flex=(0, 0.1))
    n = 74
    first = [0.36, 0.30, 0.42][v]
    for i in range(n):
        u = (i + r.random() * 0.6) / n
        t = first + (0.985 - first) * u ** 0.92
        p, _ = at(path, t)
        prof = np.sin(np.pi * np.clip(0.12 + u * 0.88, 0, 1) ** 0.62) ** 0.8
        L = (6.4 * prof + 0.9) * r.uniform(0.72, 1.18)
        el = np.radians(-14 + 52 * u ** 1.5) + r.normal(0, 0.1)
        a = i * GOLDEN + r.normal(0, 0.25)
        d = azi(a) * np.cos(el) + UP * np.sin(el)
        q = arc(p, d, L, 0.16 * (1 - u), 8, 0.03, r)
        ph = r.random()
        g.branch(q, 0.055 + 0.018 * L, 0.018, "redwood", ph, (0.0, 0.5), sides=(5, 3, 0), rings=(4, 2, 0), ao=(0.5, 0.8))
        sprays(g, q, ["branch0", "branch1"], "redwood", 3.3 if L > 3 else 2.4, int(2 + L * 1.05), 0.22, p + UP * 0.2, 0.62 + 0.38 * u ** 0.4, ph, 0.5, roll=0.75, droop=0.20)
    p, _ = at(path, 0.985)
    for k in range(4):
        g.leafcard("redwood", "branch0", p - UP * 0.6, norm(UP + azi(k * 1.6) * 0.3), azi(k * 1.6 + 1.57), 1.5, 3.0, centre=p - UP * 2, ao=(0.9, 1), phase=0.3, flex=(0.5, 0.7))
    return dict(height=H, radius=R * 1.25, crown=7.0)


def spruce(g, v):
    r = g.r
    H = [25.0, 18.0, 31.0][v]
    R = [0.36, 0.27, 0.46][v]
    y = np.linspace(-0.4, H, 10)
    path = np.stack([0.1 * np.sin(y * 0.2 + v), y, 0.1 * np.cos(y * 0.17)], -1)
    g.trunk(path, R * np.clip(1 - np.linspace(0, 1, 10), 0, 1) ** 0.9 + 0.03, "conifer", sides=(11, 6, 4), rings=(13, 5, 3), flare=0.55, ribs=6, flare_height=0.7, flex=(0, 0.1))
    n = [96, 80, 112][v]
    first = [0.10, 0.06, 0.20][v]
    W = [4.3, 3.5, 4.9][v]
    for i in range(n):
        u = (i + r.random() * 0.5) / n
        t = first + (0.97 - first) * u
        p, _ = at(path, t)
        L = (W * (1 - u) ** 0.82 * (0.55 + 0.45 * min(u / 0.10, 1)) + 0.35) * r.uniform(0.75, 1.15)
        el = np.radians(-16 + 50 * u) + r.normal(0, 0.08)
        a = i * GOLDEN + r.normal(0, 0.2)
        d = azi(a) * np.cos(el) + UP * np.sin(el)
        q = arc(p, d, L, 0.10 * (1 - u), 8, 0.02, r)
        q[-3:, 1] += np.array([0.02, 0.05, 0.10]) * L           # tips lift again
        ph = r.random()
        g.branch(q, 0.022 + 0.012 * L, 0.010, "conifer", ph, (0.0, 0.35), sides=(4, 3, 0), rings=(4, 2, 0), ao=(0.35, 0.7))
        sprays(g, q, ["branch0", "branch1"], "spruce", min(0.95 + L * 0.42, 2.5), int(2 + L * 1.5), 0.12, p, 0.50 + 0.50 * (0.3 + 0.7 * u), ph, 0.35, roll=0.55, out=0.62, droop=0.26, flutter=0.25, aspect=0.66)
    p, _ = at(path, 0.96)
    for k in range(3):
        g.leafcard("spruce", "branch0", p - UP * 0.2, norm(UP + azi(k * 2.1) * 0.12), azi(k * 2.1 + 1.57), 0.8, 1.7, centre=p - UP, ao=(0.9, 1), phase=0.3, flex=(0.35, 0.5))
    return dict(height=H, radius=R * 1.2, crown=W)


def limbs(g, path, count, t0, t1, spread, length, layer, r0, sag=-0.05, up=0.45, wiggle=0.05, rings=(6, 3, 0), sides=(7, 4, 0)):
    """Main limbs of a broad tree. Returns their paths and phases."""
    r = g.r
    out = []
    for i in range(count):
        t = t0 + (t1 - t0) * (i + 0.5) / count
        p, d = at(path, t)
        a = i * GOLDEN + r.normal(0, 0.3)
        dr = norm(azi(a) * spread + UP * (up + r.normal(0, 0.1)))
        L = length * r.uniform(0.8, 1.15) * (1.1 - 0.35 * (i / count))
        q = arc(p - dr * 0.05, dr, L, sag, 10, wiggle, r)
        ph = r.random()
        g.branch(q, r0 * (1 - 0.35 * t) * r.uniform(0.85, 1.1), 0.05, layer, ph, (0.02, 0.35), sides=sides, rings=rings, ao=(0.7, 0.75))
        out.append((q, ph, L))
    return out


def broadleaf(g, v):
    r = g.r
    H = [19.0, 15.0, 23.0][v]
    R = [0.50, 0.38, 0.72][v]
    y = np.linspace(-0.4, H * 0.62, 9)
    path = np.stack([0.35 * np.sin(y * 0.28 + v * 2) * (y / H), y, 0.35 * np.cos(y * 0.25 + v) * (y / H)], -1)
    g.trunk(path, R * (1 - 0.62 * np.linspace(0, 1, 9) ** 0.8), "oak" if v != 1 else "mossy", sides=(13, 7, 4), rings=(13, 6, 3), flare=0.75, ribs=7, rib_depth=0.2, flare_height=0.9, flex=(0, 0.1))
    centre = np.array([0, H * 0.66, 0])
    W = [6.4, 5.0, 8.2][v]
    ends = []
    for q, ph, L in limbs(g, path, [7, 6, 9][v], 0.42, 1.0, 1.0, W * 0.86, "oak", R * 0.50, up=0.62, sag=0.03):
        for k in range(3):
            t = [0.55, 0.78, 1.0][k]
            p, d = at(q, t)
            if k < 2:
                sd = norm(np.cross(d, UP)) * (1 if (k + len(ends)) % 2 else -1)
                q2 = arc(p, norm(d * 0.45 + sd + UP * 0.35), L * 0.42, 0.0, 6, 0.05, r)
                g.branch(q2, 0.075, 0.025, "oak", ph, (0.2, 0.45), sides=(5, 3, 0), rings=(4, 2, 0))
                p = q2[-1]
            ends.append((p, ph))
    top, _ = at(path, 1.0)
    ends.append((top + UP * H * 0.10, 0.4))
    ends.append((top + UP * H * 0.20 + azi(1.0) * 1.2, 0.6))
    ends.append((top + UP * H * 0.02 + azi(3.2) * W * 0.28, 0.1))
    ends.append((top + UP * H * 0.05 + azi(5.2) * W * 0.30, 0.8))
    for p, ph in ends:
        rad = W * 0.33 * r.uniform(0.85, 1.2)
        tufts(g, p, rad, 0.74, int(17 + rad * 3.4), "broadleaf", ["tuft0", "tuft1", "tuft2", "tuft3"], 1.22 + 0.14 * rad, centre, ph, 0.4)
    return dict(height=H, radius=R * 1.3, crown=W)


def willow(g, v):
    r = g.r
    H = [12.5, 10.0][v]
    R = [0.46, 0.34][v]
    y = np.linspace(-0.3, H * 0.52, 8)
    k = np.maximum(y, 0) / H
    path = np.stack([0.9 * k ** 1.3 + 0.1 * np.sin(y), y, 0.5 * k ** 1.5 * (1 if v else -1)], -1)
    g.trunk(path, R * (1 - 0.5 * np.linspace(0, 1, 8)), "fibrous", sides=(12, 6, 4), rings=(11, 5, 3), flare=0.6, ribs=6, flare_height=0.6, flex=(0, 0.05))
    centre = np.array([0.5, H * 0.60, 0])
    W = [5.4, 4.3][v]
    for q, ph, L in limbs(g, path, 9, 0.5, 1.0, 0.9, W * 0.95, "fibrous", R * 0.45, up=0.95, sag=0.42, wiggle=0.04):
        for k in range(13):
            t = 0.30 + 0.70 * (k + r.random()) / 13
            p, d = at(q, t)
            a = r.uniform(0, 6.28)
            p = p + azi(a) * r.uniform(0.1, 0.9)
            ln = min(H * 0.30 * r.uniform(0.75, 1.3), p[1] - 0.5)
            out = norm(azi(a) * 0.14 + norm(p * np.array([1, 0, 1])) * 0.10 - UP)
            side = spin(norm(np.cross(out, azi(a))), out, r.uniform(-0.8, 0.8))
            g.leafcard("willow", "strand%d" % r.integers(4), p + UP * 0.25, out, side, 1.15, ln, ao=(0.72 + 0.28 * t, 0.95), phase=(ph + r.random() * 0.25) % 1, flex=(0.35, 1.0), flutter=0.55, centre=centre - UP * 1.5,
                       bend=0.7, tint=np.clip(0.5 + r.normal(0, 0.16), 0, 1), rows=g.pick(3, 1, 1))
        for k in range(3):
            p, d = at(q, 0.5 + 0.17 * k)
            tufts(g, p + UP * 0.2, 1.0, 0.5, 4, "willow", ["strand0", "strand2"], 1.7, centre, ph, 0.5, aspect=0.5)
    return dict(height=H, radius=R * 1.25, crown=W)


def acacia(g, v):
    r = g.r
    H = [10.5, 8.2, 12.5][v]
    R = [0.34, 0.26, 0.42][v]
    y = np.linspace(-0.3, H * 0.36, 7)
    path = np.stack([0.35 * np.sin(y * 0.7 + v), y, 0.25 * np.sin(y * 0.6 + 2 * v)], -1)
    g.trunk(path, R * (1 - 0.35 * np.linspace(0, 1, 7)), "conifer", sides=(11, 6, 4), rings=(10, 4, 3), flare=0.5, ribs=5, flare_height=0.45)
    W = [6.2, 4.8, 7.4][v]
    centre = np.array([0, H * 0.45, 0])
    for q, ph, L in limbs(g, path, [7, 6, 8][v], 0.72, 1.0, 0.86, W * 0.92, "conifer", R * 0.55, up=0.86, sag=0.20, wiggle=0.07):
        for k, t in enumerate((0.62, 0.82, 1.0)):
            p, d = at(q, t)
            if k < 2:
                sd = norm(np.cross(d, UP)) * (1 if k else -1)
                q2 = arc(p, norm(d * 0.5 + sd * 0.9 + UP * 0.55), L * 0.34, 0.2, 5, 0.05, r)
                g.branch(q2, 0.05, 0.018, "conifer", ph, (0.15, 0.3), sides=(4, 3, 0), rings=(4, 2, 0))
                p = q2[-1]
            p = np.array([p[0], H * 0.90 + 0.10 * (p[1] - H * 0.9) + r.normal(0, 0.18) - 0.011 * (p[0] ** 2 + p[2] ** 2), p[2]])
            tufts(g, p, W * 0.27, 0.30, 15, "acacia", ["tuft0", "tuft1", "tuft2", "tuft3"], 1.75, centre, ph, 0.25, ao_inner=0.55, flutter=0.5)
    p = np.array([0, H * 0.96, 0])
    tufts(g, p, W * 0.33, 0.28, 16, "acacia", ["tuft0", "tuft1"], 1.8, centre, 0.5, 0.25, ao_inner=0.55)
    return dict(height=H, radius=R * 1.2, crown=W)


def cypress(g, v):
    r = g.r
    H = [25.0, 20.0][v]
    R = [0.55, 0.42][v]
    y = np.linspace(-1.2, H, 11)
    path = np.stack([0.18 * np.sin(y * 0.2 + v), y, 0.15 * np.cos(y * 0.23)], -1)
    g.trunk(path, R * np.clip(1 - np.linspace(0, 1, 11), 0, 1) ** 0.75 + 0.04, "fibrous", sides=(17, 8, 5), rings=(16, 7, 3), flare=2.1, ribs=9, rib_depth=0.30, flare_height=1.5, flex=(0, 0.1))
    n = 62
    W = [5.6, 4.6][v]
    for i in range(n):
        u = (i + r.random() * 0.6) / n
        t = 0.40 + 0.585 * u
        p, _ = at(path, t)
        L = (W * (0.55 + 0.45 * np.sin(np.pi * min(u * 1.1 + 0.1, 1))) * (1 - 0.55 * u ** 3)) * r.uniform(0.7, 1.15)
        el = np.radians(4 + 26 * u) + r.normal(0, 0.1)
        a = i * GOLDEN + r.normal(0, 0.25)
        q = arc(p, azi(a) * np.cos(el) + UP * np.sin(el), L, 0.07, 8, 0.04, r)
        ph = r.random()
        g.branch(q, 0.035 + 0.012 * L, 0.014, "fibrous", ph, (0, 0.35), sides=(5, 3, 0), rings=(4, 2, 0))
        sprays(g, q, ["branch0", "branch1"], "cypress", 2.5, int(2 + L * 1.25), 0.20, p, 0.62 + 0.38 * u, ph, 0.4, roll=0.8, droop=0.24, aspect=0.55)
        if i % 3 == 0 and u < 0.85:
            for k in range(2):
                pp, _d = at(q, r.uniform(0.35, 0.95))
                ln = r.uniform(1.3, 3.0)
                g.leafcard("cypress", "moss", pp + UP * 0.05, -UP + r.normal(0, 0.04, 3), azi(r.uniform(0, 6.28)), 0.62, ln, ao=(0.85, 0.95), phase=ph, flex=(0.3, 0.9), flutter=0.25, centre=p, bend=0.4, tint=0.5)
    return dict(height=H, radius=R * 2.2, crown=W)


def araucaria(g, v):
    r = g.r
    H = [32.0, 25.0][v]
    R = [0.50, 0.38][v]
    y = np.linspace(-0.4, H, 10)
    path = np.stack([0.1 * np.sin(y * 0.15 + v), y, 0.08 * np.cos(y * 0.13)], -1)
    g.trunk(path, R * (1 - 0.72 * np.linspace(0, 1, 10)), "scales", sides=(12, 7, 4), rings=(13, 6, 3), flare=0.4, ribs=0, flare_height=0.8, flex=(0, 0.08))
    for w in range(9):
        u = w / 8
        t = 0.60 + 0.39 * u
        p, _ = at(path, t)
        cnt = 6
        for k in range(cnt):
            a = 6.283 * (k + 0.5 * (w % 2)) / cnt + r.normal(0, 0.1)
            L = (6.2 - 3.6 * u ** 1.5) * r.uniform(0.88, 1.1)
            d = norm(azi(a) + UP * (0.10 + 0.55 * u))
            q = arc(p, d, L, -0.16, 9, 0.01, r)
            ph = r.random()
            g.branch(q, 0.085, 0.03, "scales", ph, (0, 0.3), sides=(5, 3, 0), rings=(5, 3, 0))
            m = 7
            for j in range(m):
                tt = 0.40 + 0.58 * j / (m - 1)
                pp, dd = at(q, min(tt, 0.97))
                sd = 1 if j % 2 else -1
                side = norm(np.cross(dd, UP))
                up = norm(dd * 0.55 + side * sd * (0.75 if j < m - 1 else 0.05) + UP * (0.25 + 0.5 * tt))
                ln = r.uniform(1.25, 1.75) * (1.15 - 0.3 * abs(tt - 0.7))
                for q2 in range(2):
                    sv = spin(norm(np.cross(up, UP)), up, q2 * 1.57 + r.normal(0, 0.2))
                    g.leafcard("araucaria", "rope%d" % r.integers(4), pp, up, sv, 0.48, ln, droop=-0.14, ao=(0.62, 1.0), phase=ph, flex=(0.2, 0.4), flutter=0.12, centre=p - UP * 1.0, bend=0.5, tint=np.clip(0.5 + r.normal(0, 0.12), 0, 1))
    return dict(height=H, radius=R * 1.15, crown=6.0)


def fronds(g, foot, count, length, width, sheet, names, el0, el1, droop, ao=(0.5, 1.0), phase=0.0, rows=(5, 2, 1), cup=0.0, flex=(0.0, 0.5), dead=0, flutter=0.3, tint=0.5):
    r = g.r
    for i in range(count):
        a = i * GOLDEN + r.normal(0, 0.12)
        q = i / max(count - 1, 1)
        el = el0 + (el1 - el0) * q + r.normal(0, 0.07)
        up = norm(azi(a) * np.cos(el) + UP * np.sin(el))
        side = spin(norm(np.cross(up, UP)), up, r.normal(0, 0.16))
        L = length * r.uniform(0.85, 1.1)
        g.cards.append((CARDS[sheet][names[r.integers(len(names))]], np.asarray(foot) + azi(a) * 0.04, up, side, width, L,
                        dict(droop=droop * (0.7 + 0.6 * np.cos(el)) * r.uniform(0.85, 1.2), ao=(ao[0], ao[1]), phase=r.random(), flex=flex, flutter=flutter, rows=g.pick(*rows), cup=cup, centre=np.asarray(foot) - UP * length * 0.5, bend=0.35, tint=np.clip(tint + r.normal(0, 0.15), 0, 1))))


def tree_fern(g, v):
    r = g.r
    H = [4.2, 2.6, 5.6][v]
    y = np.linspace(-0.3, H, 7)
    path = np.stack([0.35 * (y / H) ** 2 * (1 - v), y, 0.2 * np.sin(y * 0.5 + v)], -1)
    g.trunk(path, np.array([0.19, 0.16, 0.145, 0.14, 0.14, 0.15, 0.17]), "scales", sides=(9, 6, 4), rings=(8, 4, 2), flare=0.5, flare_height=0.25)
    top = path[-1]
    fronds(g, top, 17, 2.9, 0.86, "fern", ["tree_fern"], -0.05, 1.15, 0.62, rows=(5, 2, 1), flex=(0.0, 0.8))
    for i in range(5):
        a = r.uniform(0, 6.28)
        up = norm(azi(a) * 0.35 - UP)
        g.leafcard("fern", "tree_fern", top + azi(a) * 0.15 - UP * 0.05, up, norm(np.cross(up, azi(a + 1.57)) + azi(a + 1.57)), 0.62, 1.8, ao=(0.5, 0.6), phase=r.random(), flex=(0, 0.3), tint=0.97, centre=top)
    return dict(height=H + 1.2, radius=0.24, crown=2.6)


def cycad(g, v):
    r = g.r
    H = [0.9, 0.45, 1.7][v]
    y = np.linspace(-0.25, H, 5)
    path = np.stack([0.05 * y, y, 0.04 * y], -1)
    g.trunk(path, np.array([0.24, 0.25, 0.25, 0.24, 0.20]), "scales", sides=(10, 6, 4), rings=(6, 3, 2), flare=0.15, flare_height=0.3)
    fronds(g, path[-1], [26, 20, 30][v], 1.75, 0.50, "cycad", ["frond0", "frond1"], 0.05, 1.25, 0.34, rows=(4, 2, 1), cup=0.06, flex=(0, 0.3), flutter=0.15)
    return dict(height=H + 1.1, radius=0.3, crown=1.6)


def ginkgo(g, v):
    r = g.r
    H = [16.0, 12.0][v]
    R = [0.36, 0.27][v]
    y = np.linspace(-0.3, H * 0.86, 9)
    path = np.stack([0.15 * np.sin(y * 0.4 + v), y, 0.12 * np.cos(y * 0.37)], -1)
    g.trunk(path, R * (1 - 0.82 * np.linspace(0, 1, 9)), "oak", sides=(11, 6, 4), rings=(11, 5, 3), flare=0.5, ribs=5, flare_height=0.6, flex=(0, 0.1))
    centre = np.array([0, H * 0.58, 0])
    W = [4.4, 3.4][v]
    for q, ph, L in limbs(g, path, [15, 12][v], 0.28, 0.98, 0.9, W, "oak", R * 0.42, up=0.85, sag=-0.02, wiggle=0.03, sides=(5, 3, 0), rings=(5, 3, 0)):
        for t in (0.42, 0.68, 0.96):
            p, d = at(q, t)
            tufts(g, p, W * 0.27, 0.85, 12, "ginkgo", ["tuft0", "tuft1", "tuft2", "tuft3"], 1.0, centre, ph, 0.3, flutter=0.85)
    tufts(g, path[-1] + UP * 0.3, W * 0.27, 1.1, 14, "ginkgo", ["tuft0", "tuft1"], 1.05, centre, 0.2, 0.3)
    return dict(height=H, radius=R * 1.2, crown=W)


def snag(g, v):
    r = g.r
    H = [13.0, 7.5][v]
    R = [0.45, 0.55][v]
    y = np.linspace(-0.4, H, 8)
    path = np.stack([0.3 * np.sin(y * 0.3 + v), y, 0.2 * np.sin(y * 0.24)], -1)
    g.trunk(path, R * (1 - [0.62, 0.35][v] * np.linspace(0, 1, 8)), "deadwood", sides=(13, 7, 4), rings=(13, 6, 3), flare=0.7, ribs=7, rib_depth=0.28, flare_height=0.7, cap=True)
    for i in range([11, 5][v]):
        t = 0.32 + 0.66 * i / 11
        p, _ = at(path, t)
        d = norm(azi(i * GOLDEN) + UP * r.uniform(-0.1, 0.7))
        L = r.uniform(0.7, 3.4) * (1.1 - 0.5 * t)
        q = arc(p, d, L, 0.05, 6, 0.10, r)
        g.branch(q, 0.10 * (1.1 - 0.6 * t), 0.02, "deadwood", 0, (0, 0.05), sides=(5, 3, 3), rings=(5, 3, 2))
        if L > 1.6:
            pp, dd = at(q, 0.6)
            g.branch(arc(pp, norm(dd + spin(UP, dd, r.uniform(0, 6)) * 0.9), L * 0.45, 0, 4, 0.1, r), 0.03, 0.01, "deadwood", 0, (0, 0.05), sides=(4, 3, 0), rings=(3, 2, 0))
    return dict(height=H, radius=R * 1.2, crown=2.0)


def sapling(g, v):
    r = g.r
    H = [3.6, 2.6, 4.6][v]
    kind = v
    y = np.linspace(-0.1, H * 0.95, 6)
    path = np.stack([0.12 * np.sin(y * 1.2 + v), y, 0.1 * np.cos(y)], -1)
    g.trunk(path, 0.045 * (1 - 0.8 * np.linspace(0, 1, 6)) + 0.004, "smooth" if kind != 1 else "conifer", sides=(6, 4, 3), rings=(6, 3, 2), flare=0.3, flare_height=0.12, flex=(0, 0.25))
    centre = np.array([0, H * 0.5, 0])
    if kind == 1:
        for i in range(24):
            u = (i + 0.5) / 24
            p, _ = at(path, 0.08 + 0.88 * u)
            el = np.radians(5 + 45 * u)
            d = azi(i * GOLDEN) * np.cos(el) + UP * np.sin(el)
            L = 1.15 * (1 - u) ** 0.8 + 0.22
            g.leafcard("spruce", "branch%d" % (i % 2), p, d, spin(norm(np.cross(d, UP)), d, r.normal(0, 0.4)), L * 0.55, L, droop=0.16, ao=(0.5, 0.95), phase=r.random(), flex=(0.1, 0.3), flutter=0.25, centre=p - UP * 0.2)
    else:
        sheet = "broadleaf" if kind == 0 else "ginkgo"
        for i in range(13):
            u = (i + 0.5) / 13
            p, _ = at(path, 0.25 + 0.74 * u)
            d = norm(azi(i * GOLDEN) + UP * (0.35 + 0.6 * u))
            L = 1.05 * (1 - 0.55 * u)
            q = arc(p, d, L * 0.6, 0.1, 4)
            g.branch(q, 0.014, 0.006, "smooth", 0, (0.1, 0.3), sides=(3, 0, 0), rings=(3, 0, 0))
            for k in range(2):
                g.leafcard(sheet, "tuft%d" % r.integers(4), q[-1] - d * 0.2, norm(d + r.normal(0, 0.3, 3)), spin(norm(np.cross(d, UP)), d, k * 1.3 + r.normal(0, 0.3)), 0.95, 0.95, ao=(0.6, 1), phase=r.random(), flex=(0.25, 0.4), flutter=0.8, centre=centre, droop=0.1)
    return dict(height=H, radius=0.06, crown=1.2)


# ------------------------------------------------------------------ undergrowth
def sword_fern(g, v):
    fronds(g, [0, 0.02, 0], [15, 11, 19][v], [1.05, 0.75, 1.3][v], [0.27, 0.22, 0.32][v], "fern", ["sword"], 0.25, 1.15, 0.50, rows=(4, 2, 1), flex=(0, 0.3), ao=(0.35, 1.0))
    return dict(height=0.9, radius=0, crown=1.0)


def bracken(g, v):
    r = g.r
    for i in range([8, 11][v]):
        a = i * GOLDEN + r.normal(0, 0.3)
        foot = azi(a) * r.uniform(0.0, 0.5)
        el = r.uniform(0.62, 1.15)
        up = norm(azi(a + r.normal(0, 0.5)) * np.cos(el) + UP * np.sin(el))
        g.leafcard("fern", "bracken", foot, up, norm(np.cross(up, UP)), 0.80, r.uniform(1.05, 1.5), droop=0.50, ao=(0.45, 1), phase=r.random(), flex=(0, 0.35), flutter=0.35, rows=g.pick(4, 2, 1), centre=foot - UP * 0.6, bend=0.35, tint=np.clip(0.5 + r.normal(0, 0.2), 0, 1))
    return dict(height=1.2, radius=0, crown=1.0)


def horsetail(g, v):
    r = g.r
    for i in range([11, 16][v]):
        a, q = r.uniform(0, 6.28), np.sqrt(r.random()) * 0.55
        foot = azi(a) * q
        up = norm(UP + azi(a) * r.normal(0.06, 0.08))
        h = r.uniform(0.7, 1.45)
        for k in range(2):
            s = azi(a + k * 1.57)
            g.leafcard("waterside", "horsetail", foot, up, s, 0.32 * (0.6 + 0.4 * h), h, ao=(0.55, 1), phase=r.random(), flex=(0, 0.25), flutter=0.25, rows=g.pick(2, 1, 1), centre=foot - UP * 0.3, bend=0.5, tint=np.clip(0.5 + r.normal(0, 0.15), 0, 1))
    return dict(height=1.3, radius=0, crown=0.7)


def bush(g, v):
    r = g.r
    names = [["bush0"], ["bush1"], ["berry"]][v]
    size = [0.95, 1.05, 0.85][v]
    H = [1.5, 1.7, 1.2][v]
    centre = np.array([0, H * 0.35, 0])
    for i in range(7):
        a = i * GOLDEN
        el = r.uniform(0.5, 1.3)
        d = azi(a) * np.cos(el) + UP * np.sin(el)
        q = arc([0, -0.05, 0], d, H * 0.62, 0.1, 4, 0.05, r)
        g.branch(q, 0.018, 0.007, "smooth", 0, (0, 0.25), sides=(3, 0, 0), rings=(3, 0, 0))
        tufts(g, q[-1], 0.42, 0.8, 5, "shrub", names, size, centre, r.random(), 0.25, ao_inner=0.4, flutter=0.7)
    return dict(height=H, radius=0, crown=1.1)


def clover(g, v):
    r = g.r
    for i in range([9, 6][v]):
        a, q = i * GOLDEN, 0.12 + 0.32 * np.sqrt(i / 9)
        foot = azi(a) * q + UP * r.uniform(0.03, 0.10)
        up = norm(azi(r.uniform(0, 6.28)) + UP * r.uniform(-0.05, 0.25))
        g.leafcard("shrub", "clover", foot - up * 0.2, up, norm(np.cross(up, UP)), 0.5, 0.5, ao=(0.8, 1), phase=r.random(), flex=(0, 0.02), flutter=0.1, rows=1, centre=foot - UP, bend=0.85)
    return dict(height=0.12, radius=0, crown=0.5)


def arum(g, v):
    r = g.r
    for i in range([8, 6][v]):
        a = i * GOLDEN + r.normal(0, 0.2)
        el = r.uniform(0.65, 1.25)
        up = norm(azi(a) * np.cos(el) + UP * np.sin(el))
        g.leafcard("cycad", "arum%d" % (i % 2), azi(a) * 0.05, up, norm(np.cross(up, UP)), 0.62, r.uniform(0.85, 1.15), droop=0.55, ao=(0.4, 1), phase=r.random(), flex=(0, 0.25), flutter=0.25, rows=g.pick(4, 2, 1), cup=0.05, centre=[0, -0.4, 0], bend=0.25, tint=np.clip(0.5 + r.normal(0, 0.2), 0, 1))
    return dict(height=0.9, radius=0, crown=0.9)


def reeds(g, v):
    """0 reed blades with plumes, 1 cattails"""
    r = g.r
    for i in range([20, 17][v]):
        a, q = r.uniform(0, 6.28), np.sqrt(r.random()) * 0.42
        foot = azi(a) * q - UP * 0.25
        up = norm(UP + azi(a) * r.normal(0.13, 0.10))
        h = r.uniform(1.5, 2.5)
        g.leafcard("waterside", "blade%d" % (i % 3 == 0), foot, up, azi(a + 1.57 + r.normal(0, 0.5)), 0.085, h, droop=r.uniform(0.02, 0.28), ao=(0.5, 1), phase=r.random(), flex=(0, 0.7), flutter=0.2, rows=g.pick(4, 2, 1), centre=foot - UP, bend=0.5, tint=np.clip(0.5 + r.normal(0, 0.2), 0, 1))
    for i in range([5, 7][v]):
        a, q = r.uniform(0, 6.28), np.sqrt(r.random()) * 0.35
        foot = azi(a) * q - UP * 0.25
        h = r.uniform(2.1, 2.9)
        for k in range(2):
            name, w = (("plume", 0.20), ("cattail", 0.16))[v]
            g.leafcard("waterside", name, foot, norm(UP + azi(a) * 0.05), azi(a + k * 1.57), w, h, droop=0.03, ao=(0.5, 1), phase=0.3 + 0.1 * i, flex=(0, 0.7), flutter=0.1, rows=g.pick(3, 1, 1), centre=foot - UP, bend=0.4)
    return dict(height=2.4, radius=0, crown=0.7)


def tall_grass(g, v):
    r = g.r
    name = ["tuft_gold", "tuft_green"][v]
    for i in range(7):
        a = i * GOLDEN
        foot = azi(a) * r.uniform(0.02, 0.30) - UP * 0.03
        up = norm(UP + azi(a) * r.normal(0.12, 0.08))
        h = r.uniform(0.8, 1.25) * [1.05, 0.75][v]
        g.leafcard("waterside", name, foot, up, azi(a + 1.57 + r.normal(0, 0.4)), h * 0.72, h, droop=0.12, ao=(0.45, 1), phase=r.random(), flex=(0, 0.45), flutter=0.3, rows=g.pick(3, 1, 1), centre=foot - UP * 0.5, bend=0.6, tint=np.clip(0.5 + r.normal(0, 0.2), 0, 1))
    return dict(height=1.1, radius=0, crown=0.6)


def flowers(g, v):
    r = g.r
    name = ["flower_white", "flower_yellow", "flower_violet"][v]
    for i in range(4):
        a = i * 1.6
        up = norm(UP + azi(a) * 0.25)
        g.leafcard("waterside", "herb", azi(a) * 0.07, up, azi(a + 1.57), 0.42, 0.36, ao=(0.5, 1), phase=r.random(), flex=(0, 0.12), flutter=0.4, rows=1, centre=[0, -0.3, 0])
    for i in range(9):
        a, q = i * GOLDEN, 0.05 + 0.22 * np.sqrt(i / 9)
        p = azi(a) * q + UP * r.uniform(0.26, 0.42)
        up = norm(azi(r.uniform(0, 6.28)) + UP * r.uniform(0.1, 0.9))
        s = r.uniform(0.075, 0.11)
        g.leafcard("waterside", name, p - up * s * 0.5, up, norm(np.cross(up, UP)), s, s, ao=(1, 1), phase=r.random(), flex=(0.12, 0.12), flutter=0.3, rows=1, centre=p - UP, bend=0.6)
    return dict(height=0.45, radius=0, crown=0.35)


# name -> (function, variants, role). Roles decide LOD distances and how the plant is streamed.
PLANTS = dict(
    redwood=(redwood, 3, "tree"), spruce=(spruce, 3, "tree"), broadleaf=(broadleaf, 3, "tree"), willow=(willow, 2, "tree"), acacia=(acacia, 3, "tree"), cypress=(cypress, 2, "tree"),
    araucaria=(araucaria, 2, "tree"), ginkgo=(ginkgo, 2, "tree"), snag=(snag, 2, "tree"), tree_fern=(tree_fern, 3, "small"), cycad=(cycad, 3, "small"), sapling=(sapling, 3, "small"),
    sword_fern=(sword_fern, 3, "under"), bracken=(bracken, 2, "under"), horsetail=(horsetail, 2, "under"), bush=(bush, 3, "under"), clover=(clover, 2, "under"), arum=(arum, 2, "under"),
    reeds=(reeds, 2, "under"), tall_grass=(tall_grass, 2, "under"), flowers=(flowers, 3, "under"),
)
THIN = {"broadleaf": ((1, 3, 8), (1.0, 1.55, 2.4)), "acacia": ((1, 3, 8), (1.0, 1.5, 2.2)), "ginkgo": ((1, 3, 8), (1.0, 1.55, 2.4)), "redwood": ((1, 3, 9), (1.0, 1.5, 2.4)), "spruce": ((1, 2, 6), (1.0, 1.32, 2.1)),
        "araucaria": ((1, 2, 7), (1.0, 1.25, 1.9)), "willow": ((1, 2, 5), (1.0, 1.32, 1.9)), "cypress": ((1, 2, 6), (1.0, 1.35, 2.1))}


def main():
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "plants.json")
    info = json.load(open(path)) if os.path.exists(path) else {}
    for name in sys.argv[1:] or PLANTS:
        fn, variants, role = PLANTS[name]
        info[name] = dict(role=role, variants=[])
        for v in range(variants):
            row = []
            for lod in range(3):
                g = Plant(1000 + 37 * list(PLANTS).index(name) + v, lod)
                meta = fn(g, v)
                keep, grow = THIN.get(name, ((1, 1, 2), (1.0, 1.0, 1.35)) if role == "under" else ((1, 1, 3), (1.0, 1.0, 1.5)))
                m = g.finish(keep, grow)
                np.savez(os.path.join(OUT, "%s_%d_%d.npz" % (name, v, lod)), **m.arrays())
                row.append(m.triangles())
            meta["triangles"] = row
            info[name]["variants"].append(meta)
        print("  %-10s %s" % (name, "  ".join("%d/%d/%d" % tuple(x["triangles"]) for x in info[name]["variants"])), flush=True)
    json.dump(info, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
