"""Procedural materials evaluated at surface points (object space), so nothing depends on UV seams.

A material is a function  f(s, **options) -> Out.  s has: p points, n normals, ao 0..1, edge (convex wear 0..1+), cav (concave 0..1+).
Colours are written as sRGB hex and mixed in linear light. Heights are metres, they become the normal map.
"""
import math

import numpy as np

from .noise import cells, fbm, mix, smooth


def lin(c):
    """sRGB hex or 0..255 triple -> linear float triple"""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    a = np.array(c, np.float32) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)


class Out:
    def __init__(self, n, color, rough, metal, height=0.0):
        self.c = np.broadcast_to(np.asarray(color, np.float32), (n, 3)).copy()
        self.r = np.broadcast_to(np.asarray(rough, np.float32), (n,)).copy()
        self.m = np.broadcast_to(np.asarray(metal, np.float32), (n,)).copy()
        self.h = np.broadcast_to(np.asarray(height, np.float32), (n,)).copy()

    def blend(self, mask, color=None, rough=None, metal=None, height=0.0):
        """Puts a layer on top where mask > 0."""
        if color is not None:
            self.c = mix(self.c, color, mask)
        if rough is not None:
            self.r = mix(self.r, rough, mask)
        if metal is not None:
            self.m = mix(self.m, metal, mask)
        self.h = self.h + mask * height
        return self


# ------------------------------------------------------------------------------------------------ wood
def walnut(s, light="#a87646", mid="#754a29", dark="#2c180e", pith=(0.11, -0.24), rings=1.0, streak=0.7, figure=0.0, rough=0.42, wear=0.5,
           grime=0.6, dents=0.6, scratches=0.6, flow=None, seed=3, worn_color=None, pores=1.0):
    """Gunstock walnut. flow(y) -> z offset that bends the grain with the stock; figure 0..1 adds curl bands."""
    p = s.p.copy()
    if flow is not None:
        p[:, 2] -= flow(p[:, 1]).astype(np.float32)
    # growth rings are shells around the pith; all colour follows their warped radius d, which is what makes wood look like wood
    w1 = fbm(p, (7, 1.9, 7), 3, seed=seed)
    w2 = fbm(p, (36, 6, 36), 3, seed=seed + 1)
    d = np.hypot(p[:, 0] - pith[0], p[:, 2] - pith[1]) + w1 * 0.016 + w2 * 0.0020
    q = np.stack([d, p[:, 1], np.full_like(d, seed * 0.37)], 1)
    broad = fbm(q, (62, 1.3, 1), 3, seed=seed + 2)
    bands = fbm(q, (230, 2.2, 1), 3, seed=seed + 3)
    lines = fbm(q, (900, 5.0, 1), 2, seed=seed + 4)
    smoke = smooth(0.20, 0.75, fbm(q, (105, 1.6, 1), 4, seed=seed + 5) + 0.25 * w1)
    fiber = fbm(p, (1150, 24, 1150), 3, seed=seed + 6)
    tone = 0.56 + 0.20 * broad + rings * (0.17 * bands + 0.09 * lines) + 0.09 * fiber - 0.50 * streak * smoke
    tone = np.clip(tone, 0, 1)
    lo, mi, hi = lin(dark), lin(mid), lin(light)
    c = np.where((tone < 0.5)[:, None], mix(lo, mi, tone * 2), mix(mi, hi, tone * 2 - 1))
    hue = fbm(p, (11, 1.4, 11), 3, seed=seed + 8)
    c = c * (1 + np.stack([hue * 0.12, hue * 0.02, -hue * 0.10], 1))
    if figure > 0:
        g = np.stack([p[:, 0] * 14 + w1 * 1.5, p[:, 1] * 120 + w2 * 2.5 + w1 * 6, p[:, 2] * 14], 1)
        curl = fbm(g, 1, 2, seed=seed + 9) * 0.75 + fbm(g, 2.3, 2, seed=seed + 10) * 0.25
        patch = smooth(-0.55, 0.35, fbm(p, (16, 7, 16), 2, seed=seed + 11))
        c = c * (1 + curl * patch * figure * 0.75)[:, None]
    f1, _, cid = cells(p, (1700, 120, 1700), seed=seed + 7)
    pore = (1 - smooth(0.16, 0.46, f1)) * (cid > 0.45) * smooth(-0.6, 0.5, bands + 0.25) * pores
    c = c * (1 - pore * 0.50)[:, None]
    o = Out(len(p), c, rough + 0.16 * pore + 0.05 * hue + 0.03 * fiber, 0.0, -pore * 9e-5 + fiber * 1.6e-5 + bands * 1.2e-5)
    if dents > 0:
        k = s.dent * dents
        o.h -= k * 4.5e-4
        o.blend(np.clip(k, 0, 1) * 0.35, lin(dark) * 1.4)
    if scratches > 0:
        o.blend(s.fine * 0.45 * scratches, lin(light) * 1.05, rough + 0.14, None, -5e-5)
        o.blend(s.deep * 0.60 * scratches, lin(light) * 0.9, 0.64, None, -1.5e-4)
    if wear > 0:
        nz = fbm(s.p, 75, 4, seed=seed + 13) * 0.5 + fbm(s.p, (420, 50, 420), 2, seed=seed + 14) * 0.25
        k = smooth(0.55, 1.05, s.edge * 0.9 + nz * 0.9 * wear + (wear - 0.5) * 0.5)
        o.blend(k * 0.75, lin(worn_color or light) * (1.05 + 0.2 * fiber)[:, None], rough + 0.10)
    if grime > 0:
        g = np.clip(smooth(0.72, 0.25, s.ao) * 0.9 + s.cav * 0.7 + 0.25 * smooth(0.1, 0.8, w2) * smooth(0.95, 0.6, s.ao), 0, 1) * grime
        o.blend(g * 0.78, lin("#150d08"), 0.62)
    return o


def laminate(s, layers=("#767c80", "#2f3337", "#767c80", "#b06f30"), thickness=0.0017, rough=0.34, wear=0.3, grime=0.45, seed=160):
    """Glued veneers standing upright: curved surfaces show them as contour lines."""
    warp = fbm(s.p, (9, 3, 9), 2, seed=seed) * 0.0007
    u = (s.p[:, 0] + warp) / thickness + 0.5
    i = np.floor(u)
    f = u - i
    pal = np.stack([lin(c) for c in layers])
    c = pal[np.mod(i, len(layers)).astype(int)]
    grain = fbm(s.p + np.stack([i * 0.013, i * 0.17, i * 0.05], 1).astype(np.float32), (900, 18, 900), 3, seed=seed + 1)
    broad = fbm(s.p, (40, 5, 40), 3, seed=seed + 2)
    c = c * (1 + 0.20 * grain + 0.10 * broad)[:, None]
    glue = smooth(0.07, 0.02, np.minimum(f, 1 - f))
    o = Out(len(s.p), c, rough + 0.05 * grain, 0.0, grain * 1.2e-5)
    o.blend(glue * 0.45, lin("#14120f"), 0.5)
    o.blend(np.maximum(s.fine * 0.35, s.deep * 0.6) * wear * 1.6, c * 1.5, rough + 0.16, None, -5e-5)
    return o.blend(np.clip(smooth(0.7, 0.3, s.ao) * 0.9 + s.cav * 0.6, 0, 1) * grime, lin("#15120e"), 0.62)


# ------------------------------------------------------------------------------------------------ metals
def steel(s, color="#3c4048", worn="#a8a399", rough=0.34, worn_rough=0.34, wear=0.5, rust=0.0, turned=0.0, brushed=0.3, blotch=0.35,
          scratches=0.5, grime=0.5, tint=None, seed=20, grain=(260, 9, 260), patina="#4b3527"):
    """Blued, parkerised, dark painted or bare steel, depending on colour and roughness."""
    n = len(s.p)
    b1 = fbm(s.p, 24, 4, seed=seed)
    b2 = fbm(s.p, 130, 3, seed=seed + 1)
    br = fbm(s.p, grain, 3, seed=seed + 2)
    fine = fbm(s.p, 1700, 2, seed=seed + 3)
    c = lin(color) * (1 + blotch * (0.30 * b1 + 0.15 * b2) + 0.05 * br)[:, None]
    if tint is not None:
        c = mix(c, lin(tint) * (1 + 0.2 * b2)[:, None], smooth(-0.1, 0.6, fbm(s.p, 15, 3, seed=seed + 4)) * 0.6)
    o = Out(n, c, rough + brushed * 0.12 * br + 0.06 * b1 + 0.03 * fine, 1.0, br * brushed * 1.0e-5 + fine * 6e-6 * (0.4 + rough))
    if turned > 0:
        q = np.zeros_like(s.p)
        q[:, 1] = s.p[:, 1]
        ln = fbm(q, (0, 1500, 0), 2, seed=seed + 5)
        o.h += ln * turned * 1.2e-5
        o.r += ln * turned * 0.06
    nz = fbm(s.p, 95, 4, seed=seed + 6) * 0.65 + fbm(s.p, 480, 2, seed=seed + 7) * 0.25
    if wear > 0:
        # long handling first thins the finish to a grey brown patina, bare metal only shows where it is really rubbed
        rub = smooth(-0.15, 0.85, fbm(s.p, (20, 9, 20), 4, seed=seed + 8) + 0.55 * wear - 0.15 + 0.35 * s.edge) * smooth(0.45, 0.95, s.ao) * wear
        o.blend(rub * 0.55, mix(lin(worn) * 0.42, lin(patina) * 1.25, 0.45 + 0.35 * b2), worn_rough + 0.08)
        k = smooth(0.70, 1.02, s.edge * (0.42 + 0.62 * wear) + nz * (0.55 + 0.75 * wear) - 0.05)
        o.blend(k * 0.80, lin(worn) * (0.80 + 0.15 * b2 + 0.10 * br)[:, None], worn_rough + 0.04 + 0.06 * b2)
    if scratches > 0:
        o.blend(s.fine * 0.45 * scratches, lin(worn), worn_rough + 0.05, None, -2.0e-5)
        o.blend(s.deep * 0.70 * scratches, lin(worn), worn_rough + 0.03, None, -5.0e-5)
        o.h -= s.dent * 1.2e-4 * scratches
    if rust > 0:
        f = fbm(s.p, 55, 5, seed=seed + 11) + 0.5 * s.cav + 0.55 * (1 - s.ao)
        k = smooth(0.95 - 0.75 * rust, 1.35 - 0.6 * rust, f + 0.25 * fbm(s.p, 700, 3, seed=seed + 12))
        o.blend(k * 0.85, lin(patina) * (1 + 0.5 * fine + 0.3 * b2)[:, None], 0.78, 0.25, 6e-5)
    if grime > 0:
        g = np.clip(smooth(0.62, 0.2, s.ao) + s.cav * 0.6, 0, 1) * grime
        o.blend(g * 0.6, lin("#14110e"), 0.66, 0.4)
    return o


def brass(s, color="#c9a04e", dark="#6a4a1e", rough=0.30, tarnish=0.5, wear=0.5, seed=40):
    b1 = fbm(s.p, 30, 4, seed=seed)
    b2 = fbm(s.p, 240, 3, seed=seed + 1)
    o = Out(len(s.p), lin(color) * (1 + 0.10 * b2)[:, None], rough + 0.08 * b1 + 0.05 * b2, 1.0, b2 * 2e-6)
    k = smooth(-0.2, 0.9, b1 * 0.7 + (1 - s.ao) * 1.1 + s.cav * 0.6 + 0.25 * b2) * tarnish
    o.blend(k, lin(dark), rough + 0.22)
    o.blend(smooth(0.4, 0.9, s.edge * 0.9 + b2 * 0.3) * wear, lin("#efd08a"), rough - 0.06)
    o.h -= s.dent * 1e-4
    return o.blend(np.maximum(s.fine * 0.4, s.deep * 0.7), lin("#f0d79a"), rough, None, -3e-5)


def gold(s, seed=45):
    b = fbm(s.p, 90, 3, seed=seed)
    o = Out(len(s.p), lin("#e8b64c") * (1 + 0.08 * b)[:, None], 0.24 + 0.05 * b, 1.0)
    return o.blend(smooth(0.6, 0.2, s.ao) * 0.5, lin("#7a5218"), 0.4)


def case_hardened(s, seed=50, rough=0.30, wear=0.4, grime=0.5):
    """Colour case hardening: drifting islands of straw, plum, blue and grey."""
    q = s.p + 0.006 * np.stack([fbm(s.p, 40, 3, seed=seed + k) for k in range(3)], 1)
    a = fbm(q, (48, 60, 48), 4, seed=seed + 3)
    b = fbm(q, (80, 95, 80), 4, seed=seed + 4)
    c = mix(lin("#8f8a84"), lin("#a58a5c"), smooth(0.0, 0.45, a))
    c = mix(c, lin("#4c5f86"), smooth(0.05, 0.42, b))
    c = mix(c, lin("#5d3f52"), smooth(0.12, 0.35, a * b * 4.0))
    c = mix(c, lin("#2f3a55"), smooth(0.30, 0.62, b - 0.5 * a))
    c = mix(c, lin("#b9b2a6"), smooth(0.25, 0.6, -a - 0.3 * b) * 0.7)
    o = Out(len(s.p), c * 0.85, rough + 0.06 * b, 1.0, fbm(s.p, 1500, 2, seed=seed + 5) * 1.5e-6)
    k = smooth(0.45, 0.9, s.edge * (0.5 + wear) + 0.35 * fbm(s.p, 160, 3, seed=seed + 6) * wear)
    o.blend(k, lin("#bcb6aa"), 0.3)
    g = np.clip(smooth(0.6, 0.2, s.ao) + s.cav * 0.5, 0, 1) * grime
    return o.blend(g * 0.6, lin("#17130f"), 0.6, 0.4)


# ------------------------------------------------------------------------------------------------ plastics, rubber, cloth
def polymer(s, color="#26282a", rough=0.62, stipple=0.5, wear=0.35, dust=0.3, seed=60, worn="#55585a"):
    b = fbm(s.p, 40, 4, seed=seed)
    f1, _, _ = cells(s.p, 1500, seed=seed + 1)
    o = Out(len(s.p), lin(color) * (1 + 0.14 * b)[:, None], rough + 0.05 * b, 0.0, (0.5 - f1) * stipple * 1.1e-4)
    k = smooth(0.5, 1.0, s.edge * (0.45 + wear) + 0.4 * fbm(s.p, 150, 4, seed=seed + 2) * wear)
    o.blend(k * 0.8, lin(worn), rough - 0.12)
    o.blend(np.maximum(s.fine * 0.35, s.deep * 0.6) * min(1.0, wear * 2), lin(worn), rough - 0.05, None, -5e-5)
    d = np.clip(smooth(0.75, 0.3, s.ao) * 0.8 + s.cav * 0.5, 0, 1) * dust
    return o.blend(d, lin("#5b5142"), 0.85)


def rubber(s, color="#2a1712", rough=0.82, dust=0.5, seed=70, fine=1.0):
    b = fbm(s.p, 60, 4, seed=seed)
    g = fbm(s.p, 1200, 3, seed=seed + 1)
    o = Out(len(s.p), lin(color) * (1 + 0.2 * b)[:, None], rough + 0.05 * g, 0.0, g * 3e-5 * fine)
    o.blend(smooth(0.5, 1.1, s.edge + 0.4 * b) * 0.5, lin(color) * 2.1, rough - 0.1)
    d = np.clip(smooth(0.8, 0.3, s.ao) + 0.35 * smooth(0, 0.6, b), 0, 1) * dust
    return o.blend(d * 0.5, lin("#6a5c48"), 0.92)


def leather(s, color="#5e341b", rough=0.55, wear=0.6, seed=80):
    b = fbm(s.p, 35, 4, seed=seed)
    f1, f2, _ = cells(s.p, 900, seed=seed + 1)
    crease = 1 - smooth(0.0, 0.25, f2 - f1)
    o = Out(len(s.p), lin(color) * (1 + 0.25 * b - 0.25 * crease)[:, None], rough + 0.08 * b + 0.1 * crease, 0.0, -crease * 1.1e-4)
    crack = smooth(0.90, 0.98, fbm(s.p, (260, 90, 260), 3, seed=seed + 2, ridged=True)) * smooth(0, 0.5, b + 0.2)
    o.blend(crack * 0.7, lin("#2a150b"), 0.8, None, -1.5e-4)
    o.blend(smooth(0.35, 0.95, s.edge + 0.5 * b) * wear * 0.7, lin("#a06a3c"), rough - 0.1)
    return o.blend(smooth(0.7, 0.2, s.ao) * 0.5, lin("#1f110a"), 0.75)


def canvas(s, color="#8a7a55", rough=0.92, thread=1150.0, dirt=0.6, seed=90, axes=None):
    """Woven cloth. Threads follow object axes: around the band and along it."""
    p = s.p
    a = np.arctan2(p[:, 2], p[:, 0]) * 0.021 if axes is None else axes(p)
    u, v = a * thread * math.pi, p[:, 1] * thread * math.pi
    weave = np.sin(u) * np.sin(v)
    over = np.where(np.sin(u * 0.5) * np.sin(v * 0.5) > 0, np.abs(np.sin(u)), np.abs(np.sin(v)))
    b = fbm(p, 50, 4, seed=seed)
    o = Out(len(p), lin(color) * (1 + 0.16 * b + 0.16 * (over - 0.5) + 0.06 * weave)[:, None], rough, 0.0, over * 1.6e-4 + b * 1e-4)
    d = np.clip(smooth(0.8, 0.3, s.ao) * 0.9 + smooth(0.1, 0.8, b) * 0.45, 0, 1) * dirt
    o.blend(d * 0.8, lin("#3e3020"), 0.95)
    return o.blend(smooth(0.5, 1.0, s.edge + 0.3 * b) * 0.5, lin("#b9a982"), 0.95)


def carbon(s, seed=100, tow=0.0020, rough=0.26):
    """2x2 twill carbon weave under clear coat, mapped on the dominant plane of the surface."""
    p, n = s.p, s.n
    side = np.abs(n[:, 0]) > 0.62
    u = p[:, 1]
    v = np.where(side, p[:, 2], p[:, 0])
    iu, iv = np.floor(u / tow), np.floor(v / tow)
    warp = np.mod(iu + iv, 4) < 2
    fu, fv = u / tow - iu, v / tow - iv
    prof = np.where(warp, 1 - (2 * fv - 1) ** 2, 1 - (2 * fu - 1) ** 2)
    line = fbm(np.stack([np.where(warp, v, u) * 1.0, iu * 0.31, iv * 0.17], 1), (9000, 1, 1), 1, seed=seed)
    c = lin("#17191c") * np.where(warp, 1.55, 0.65)[:, None] * (0.7 + 0.5 * prof + 0.10 * line)[:, None]
    o = Out(len(p), c, rough + np.where(warp, 0.05, 0.0) + 0.03 * fbm(p, 60, 3, seed=seed + 1), np.where(warp, 0.55, 0.45), prof * 2.0e-6)
    return o.blend(np.maximum(s.fine * 0.25, s.deep * 0.45), lin("#5a5c60"), 0.5, None, -2e-5)


def camo(s, colors=("#5b5a3a", "#3c4229", "#2a261b", "#8a7c58"), scale=22.0, rough=0.72, wear=0.5, seed=110, under="#2c2e2e"):
    q = s.p + 0.010 * np.stack([fbm(s.p, 30, 3, seed=seed + k) for k in range(3)], 1)
    a, b, d = (fbm(q, (scale, scale * 0.55, scale), 3, seed=seed + 5 + k) for k in range(3))
    c = np.broadcast_to(lin(colors[0]), (len(s.p), 3))
    c = np.where((a > 0.08)[:, None], lin(colors[1]), c)
    c = np.where((b > 0.22)[:, None], lin(colors[2]), c)
    c = np.where((d > 0.34)[:, None], lin(colors[3]), c)
    g = fbm(s.p, 1400, 2, seed=seed + 9)
    o = Out(len(s.p), c * (1 + 0.08 * g)[:, None], rough, 0.0, g * 6e-6)
    k = smooth(0.45, 0.8, s.edge * (0.5 + wear) + 0.5 * wear * fbm(s.p, 130, 4, seed=seed + 10))
    o.blend(k, lin(under), 0.5, 0.0, -2.5e-5)
    return o.blend(np.clip(smooth(0.7, 0.3, s.ao), 0, 1) * 0.5, lin("#4a3e2b"), 0.9)


def paint(s, color="#c8c2b2", rough=0.48, wear=0.5, under="#3a3d40", seed=120, dust=0.4, under_metal=0.9):
    """Coloured lacquer with chipped edges."""
    b = fbm(s.p, 32, 4, seed=seed)
    f = fbm(s.p, 900, 3, seed=seed + 1)
    o = Out(len(s.p), lin(color) * (1 + 0.07 * b)[:, None], rough + 0.06 * b, 0.0, f * 5e-6)
    k = smooth(0.58, 0.66, s.edge * (0.45 + wear) + 0.55 * wear * fbm(s.p, 190, 4, seed=seed + 2) + 0.05)
    o.blend(k, lin(under), 0.42, under_metal, -4e-5)
    d = np.clip(smooth(0.75, 0.3, s.ao) + 0.3 * smooth(0.2, 0.8, b), 0, 1) * dust
    o.blend(d * 0.6, lin("#5d4f3a"), 0.85)
    return o.blend(np.maximum(s.fine * 0.35, s.deep * 0.8), lin(under), 0.5, under_metal * 0.6, -6e-5)


def flat(s, color="#808080", rough=0.5, metal=0.0, var=0.05, seed=130, scale=200):
    b = fbm(s.p, scale, 3, seed=seed)
    return Out(len(s.p), lin(color) * (1 + var * b)[:, None], rough + 0.04 * b, metal)


def bone(s, seed=140, color="#d9cba6"):
    b = fbm(s.p, (60, 200, 60), 4, seed=seed)
    line = smooth(0.7, 0.97, fbm(s.p, (700, 40, 700), 3, seed=seed + 1, ridged=True))
    o = Out(len(s.p), lin(color) * (1 + 0.10 * b)[:, None], 0.38 + 0.05 * b, 0.0, -line * 1.5e-5)
    o.blend(line * 0.5, lin("#8a6a3e"), 0.5)
    return o.blend(np.clip(smooth(0.8, 0.3, s.ao) + s.cav * 0.6, 0, 1) * 0.7, lin("#6b4a25"), 0.55)


def tuft(s, color="#d8452a", seed=150):
    """Fluffy dart tail."""
    p = s.p
    a = np.arctan2(p[:, 2] - p[:, 2].mean(), p[:, 0] - p[:, 0].mean())
    f = fbm(np.stack([a, p[:, 1], p[:, 2]], 1), (22, 90, 300), 3, seed=seed)
    return Out(len(p), lin(color) * (1 + 0.5 * f)[:, None], 0.95, 0.0, f * 2e-4)


REGISTRY = {
    "walnut": walnut,
    "walnut_dark": lambda s, **k: walnut(s, **{"light": "#4a2f1c", "mid": "#332013", "dark": "#1a0f09", "wear": 0.1, "scratches": 0.0, **k}),
    "wood_ebony": lambda s, **k: walnut(s, **{"light": "#33261e", "mid": "#1f1612", "dark": "#0d0907", "rings": 0.4, "rough": 0.3, "wear": 0.2,
                                              "dents": 0.1, "scratches": 0.3, **k}),
    "steel_blued": lambda s, **k: steel(s, **{"color": "#55575c", "tint": "#454c5c", **k}),
    "steel_park": lambda s, **k: steel(s, **{"color": "#454745", "rough": 0.56, "worn": "#99968c", "worn_rough": 0.4, "wear": 0.35, "brushed": 0.1, **k}),
    "steel_worn": lambda s, **k: steel(s, **{"color": "#6a6862", "worn": "#b9b4a8", "rough": 0.46, "wear": 0.7, "rust": 0.35, "blotch": 0.6, **k}),
    "steel_bare": lambda s, **k: steel(s, **{"color": "#b4b1aa", "worn": "#d0cdc6", "rough": 0.27, "wear": 0.4, "turned": 1.0, "blotch": 0.18, **k}),
    "steel_satin": lambda s, **k: steel(s, **{"color": "#8d9094", "worn": "#c4c6c8", "rough": 0.36, "wear": 0.35, "blotch": 0.12, "scratches": 0.2, **k}),
    "titanium": lambda s, **k: steel(s, **{"color": "#8b857d", "worn": "#c0b9ae", "rough": 0.40, "wear": 0.3, "blotch": 0.15, "scratches": 0.2, **k}),
    "anodised": lambda s, **k: steel(s, **{"color": "#2b2c2f", "worn": "#8f9094", "rough": 0.50, "wear": 0.28, "brushed": 0.05, "blotch": 0.12,
                                           "scratches": 0.2, "grime": 0.35, **k}),
    "grime": lambda s, **k: flat(s, **{"color": "#15110d", "rough": 0.9, "metal": 0.1, "var": 0.3, **k}),
    "bore": lambda s, **k: flat(s, **{"color": "#08080a", "rough": 0.7, "metal": 0.5, **k}),
    "brass": brass, "gold": gold, "case_hard": case_hardened,
    "copper": lambda s, **k: brass(s, **{"color": "#c07a4c", "dark": "#5a2f1a", "tarnish": 0.35, **k}),
    "laminate": laminate,
    "polymer": polymer, "rubber": rubber, "leather": leather, "canvas": canvas, "carbon": carbon, "camo": camo, "paint": paint, "bone": bone,
    "tuft": tuft,
    "fluid": lambda s, **k: flat(s, **{"color": "#3f8f6a", "rough": 0.12, "var": 0.15, **k}),
    "shell_red": lambda s, **k: flat(s, **{"color": "#8c1f18", "rough": 0.42, "var": 0.12, **k}),
    "lens": lambda s, **k: flat(s, **{"color": "#140d1f", "rough": 0.06, "var": 0.0, **k}),
}


from . import nature  # noqa: E402  (uses the helpers above)

REGISTRY.update({"dung": nature.dung, "bark": nature.bark, "splinter": nature.splinter,
                  "dung_meat": lambda s, **k: nature.dung(s, **{"color": "#33241a", "fibre": 0.15, "seed": 305, **k})})
