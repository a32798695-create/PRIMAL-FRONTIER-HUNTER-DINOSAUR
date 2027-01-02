"""Builds ground textures like a diorama: thousands of modelled leaves, needles, twigs, stones and blades are dropped one after another
onto a height field seen from above. Everything wraps around the tile border, so the result repeats without a seam.

A Canvas covers `size` metres with `res` pixels and stores height (metres), linear-ish albedo 0..1, roughness and a mask per pixel."""
import wnoise  # noqa: F401  sets the thread count before numba starts
import numpy as np
from numba import njit, prange
from scipy import ndimage

from wnoise import fbm1, perlin, rand01, ridged1, worley1


class Canvas:
    def __init__(self, size, res=2048):
        self.size = float(size)
        self.res = res
        self.px = size / res
        self.h = np.zeros((res, res), np.float32)
        self.c = np.zeros((res, res, 3), np.float32)
        self.r = np.full((res, res), 0.9, np.float32)
        g = (np.arange(res, dtype=np.float32) + 0.5) * self.px
        self.U, self.V = np.meshgrid(g, g)

    def noise(self, scale, octaves, seed, gain=0.5):
        """Periodic fractal noise, feature size close to `scale` metres."""
        p = max(int(round(self.size / scale)), 1)
        return _pfbm(self.res, p, octaves, seed, gain)

    def ridges(self, scale, octaves, seed, gain=0.5, warp=None):
        p = max(int(round(self.size / scale)), 1)
        return _pridged(self.res, p, octaves, seed, gain)

    def cells(self, scale, seed):
        p = max(int(round(self.size / scale)), 1)
        return _pworley(self.res, p, seed)

    def paint(self, colour, amount=1.0):
        a = np.asarray(amount, np.float32)
        a = a[..., None] if a.ndim == 2 else a
        self.c = self.c * (1 - a) + np.asarray(colour, np.float32) * a


@njit(parallel=True, cache=True)
def _pfbm(res, p, octaves, seed, gain):
    out = np.empty((res, res), np.float32)
    f = p / res
    for i in prange(res):
        for j in range(res):
            out[i, j] = fbm1((j + 0.5) * f, (i + 0.5) * f, octaves, seed, p, gain)
    return out


@njit(parallel=True, cache=True)
def _pridged(res, p, octaves, seed, gain):
    out = np.empty((res, res), np.float32)
    f = p / res
    for i in prange(res):
        for j in range(res):
            out[i, j] = ridged1((j + 0.5) * f, (i + 0.5) * f, octaves, seed, p, gain)
    return out


@njit(parallel=True, cache=True)
def _pworley(res, p, seed):
    f1 = np.empty((res, res), np.float32)
    f2 = np.empty((res, res), np.float32)
    ident = np.empty((res, res), np.float32)
    f = p / res
    for i in prange(res):
        for j in range(res):
            a, b, h = worley1((j + 0.5) * f, (i + 0.5) * f, seed, p)
            f1[i, j] = a
            f2[i, j] = b
            ident[i, j] = (h % 65521) / 65521.0
    return f1, f2, ident


@njit(parallel=True, cache=True)
def facets(res, px_cells, py_cells, seed, wx, wy, tilt):
    """Broken rock: every jittered cell is its own tilted plane. wx, wy bend the cell borders (in cell units).
    Returns the plane heights (about -1..1) and the distance to the cell border."""
    out = np.empty((res, res), np.float32)
    edge = np.empty((res, res), np.float32)
    for i in prange(res):
        for j in range(res):
            x = (j + 0.5) / res * px_cells + wx[i, j]
            y = (i + 0.5) / res * py_cells + wy[i, j]
            ix = int(np.floor(x))
            iy = int(np.floor(y))
            f1 = 9.0
            f2 = 9.0
            bh = 0
            bx = 0.0
            by = 0.0
            for b in range(-1, 2):
                for a in range(-1, 2):
                    cx = ix + a
                    cy = iy + b
                    hh = wnoise._hash(cx % px_cells, cy % py_cells, seed)
                    qx = cx + (hh & 0xFFFF) / 65535.0
                    qy = cy + ((hh >> 16) & 0xFFFF) / 65535.0
                    d = np.sqrt((qx - x) ** 2 + (qy - y) ** 2)
                    if d < f1:
                        f2 = f1
                        f1 = d
                        bh = hh
                        bx = x - qx
                        by = y - qy
                    elif d < f2:
                        f2 = d
            r0 = ((bh * 7919) & 0xFFFF) / 65535.0
            r1 = ((bh * 104729) & 0xFFFF) / 65535.0
            r2 = ((bh * 1299709) & 0xFFFF) / 65535.0
            out[i, j] = (r0 * 2.0 - 1.0) * 0.6 + tilt * ((r1 * 2 - 1) * bx + (r2 * 2 - 1) * by)
            edge[i, j] = f2 - f1
    return out, edge


@njit(cache=True)
def leaves(h, c, r, px, x, y, yaw, length, width, curl, cup, lift, kind, colour, colour2, rough, seed, settle):
    """Drops leaves. kind: 0 lance, 1 oval, 2 lobed, 3 fan (ginkgo), 4 maple-like star. curl/cup in radians of bend along and across."""
    res = h.shape[0]
    for n in range(len(x)):
        L = length[n]
        W = width[n]
        ca = np.cos(yaw[n])
        sa = np.sin(yaw[n])
        # height to lie on: a few probes under the leaf
        base = 0.0
        top = -1e9
        for k in range(5):
            t = (k - 2) * 0.22 * L
            jx = int(np.floor((x[n] + ca * t) / px)) % res
            jy = int(np.floor((y[n] + sa * t) / px)) % res
            v = h[jy, jx]
            base += v * 0.2
            top = max(top, v)
        z0 = base + (top - base) * settle
        rad = 0.5 * np.sqrt(L * L + W * W) + px
        x0 = int(np.floor((x[n] - rad) / px))
        x1 = int(np.ceil((x[n] + rad) / px))
        y0 = int(np.floor((y[n] - rad) / px))
        y1 = int(np.ceil((y[n] + rad) / px))
        k = kind[n]
        for iy in range(y0, y1):
            for ix in range(x0, x1):
                dx = (ix + 0.5) * px - x[n]
                dy = (iy + 0.5) * px - y[n]
                u = (dx * ca + dy * sa) / L + 0.5        # 0 stem .. 1 tip
                v = (-dx * sa + dy * ca) / W * 2.0       # -1 .. 1 across
                if u < 0.0 or u > 1.0 or v < -1.0 or v > 1.0:
                    continue
                av = abs(v)
                vein = 0.0
                if k == 0:
                    w = np.sin(np.pi * u ** 0.75) ** 0.8
                    vein = abs(np.sin((u * 9.0 - av * 1.6) * np.pi))
                elif k == 1:
                    w = np.sin(np.pi * u ** 0.62) ** 0.62
                    vein = abs(np.sin((u * 8.0 - av * 1.9) * np.pi))
                elif k == 2:
                    w = np.sin(np.pi * min(u * 1.02, 1.0) ** 0.6) ** 0.6 * (0.66 + 0.34 * abs(np.sin(u * 3.0 * np.pi + 0.5)) ** 0.7)
                    vein = abs(np.sin((u * 6.0 - av * 1.5) * np.pi))
                elif k == 3:
                    a = np.arctan2(v * W * 0.5, max((u - 0.22) * L, 1e-5))
                    rr = np.sqrt(((u - 0.22) * L) ** 2 + (v * W * 0.5) ** 2) / (0.78 * L)
                    edge = 1.0 - 0.07 * abs(np.sin(a * 9.0 + n)) - 0.35 * np.exp(-(a * 7.0) ** 2)
                    if u < 0.24:
                        w = 0.05 if u < 0.24 else 0.0
                        if av > 0.06:
                            continue
                    elif rr > edge or abs(a) > 1.25:
                        continue
                    w = 1.0
                    vein = abs(np.sin(a * 34.0))
                else:
                    a = np.arctan2(v, (u - 0.42) * 2.0)
                    rr = np.sqrt(v * v + ((u - 0.42) * 2.0) ** 2)
                    edge = 0.42 + 0.60 * abs(np.cos(a * 2.5)) ** 1.6
                    if u < 0.3 and av < 0.05:
                        edge = 2.0
                    if rr > edge:
                        continue
                    w = 1.0
                    vein = abs(np.sin(rr * 12.0 + abs(np.sin(a * 2.5)) * 3.0))
                stem = u < 0.10 and av < 0.07 and k < 3
                if k < 3 and av > w and not stem:
                    continue
                e = av / max(w, 0.05)
                bend = curl[n] * (u - 0.45) * (u - 0.45) * L * 1.6 + cup[n] * v * v * W * 0.5
                ripple = 0.03 * W * np.sin(u * 17.0 + n) * av * np.sin(v * 6.0 + n * 1.7)
                z = z0 + lift[n] * (u - 0.3) * L + bend + ripple + 0.0012
                jx = ix % res
                jy = iy % res
                if z <= h[jy, jx]:
                    continue
                mid = np.exp(-(v * W * 0.5 / (0.018 * W + 0.0006)) ** 2)
                grain = perlin(u * 9.0 + n * 7.3, v * 4.0 + n * 3.1, seed)
                spot = perlin(u * 3.1 + n * 1.3, v * 2.3 - n * 2.1, seed + 5)
                mixc = min(max(0.5 + 0.9 * spot, 0.0), 1.0)
                f = (0.86 + 0.20 * grain) * (0.84 + 0.16 * (1.0 - (1.0 - vein) ** 6)) * (1.0 - 0.22 * e ** 4)
                f = f * (1.0 - 0.0 * mid) + 0.22 * mid
                for q in range(3):
                    c[jy, jx, q] = (colour[n, q] * (1.0 - mixc) + colour2[n, q] * mixc) * f
                h[jy, jx] = z + 0.0005 * mid - 0.00022 * (1.0 - vein) ** 4
                r[jy, jx] = rough[n] + 0.08 * grain


@njit(cache=True)
def strokes(h, c, r, px, x, y, yaw, length, r0, r1, bend, arch, flat, colour, rough, seed, settle, bury):
    """Needles, twigs, straw, roots: a bent, tapering rod. flat < 1 presses the cross-section (blades). arch lifts the middle."""
    res = h.shape[0]
    for n in range(len(x)):
        L = length[n]
        seg = max(int(L / (max(r0[n], px) * 2.2)), 3)
        seg = min(seg, 90)
        ca = np.cos(yaw[n])
        sa = np.sin(yaw[n])
        base = 0.0
        top = -1e9
        for k in range(5):
            t = (k - 2) * 0.22 * L
            jx = int(np.floor((x[n] + ca * t) / px)) % res
            jy = int(np.floor((y[n] + sa * t) / px)) % res
            v = h[jy, jx]
            base += v * 0.2
            top = max(top, v)
        z0 = base + (top - base) * settle[n]
        phase = (n * 0.618) % 1.0
        for s in range(seg):
            ta = s / seg
            tb = (s + 1) / seg
            # quadratic bend with a little wobble
            ax = (ta - 0.5) * L
            bx = (tb - 0.5) * L
            ay = bend[n] * L * ((ta - 0.5) ** 2 - 0.08) + 0.06 * bend[n] * L * np.sin(ta * 9.0 + phase * 6.28)
            by = bend[n] * L * ((tb - 0.5) ** 2 - 0.08) + 0.06 * bend[n] * L * np.sin(tb * 9.0 + phase * 6.28)
            pax = x[n] + ax * ca - ay * sa
            pay = y[n] + ax * sa + ay * ca
            pbx = x[n] + bx * ca - by * sa
            pby = y[n] + bx * sa + by * ca
            ra = r0[n] + (r1[n] - r0[n]) * ta
            rb = r0[n] + (r1[n] - r0[n]) * tb
            za = arch[n] * L * 4.0 * ta * (1.0 - ta)
            zb = arch[n] * L * 4.0 * tb * (1.0 - tb)
            rm = max(max(ra, rb), px * 0.75)
            x0 = int(np.floor((min(pax, pbx) - rm) / px))
            x1 = int(np.ceil((max(pax, pbx) + rm) / px))
            y0 = int(np.floor((min(pay, pby) - rm) / px))
            y1 = int(np.ceil((max(pay, pby) + rm) / px))
            ex = pbx - pax
            ey = pby - pay
            l2 = ex * ex + ey * ey + 1e-12
            for iy in range(y0, y1):
                for ix in range(x0, x1):
                    dx = (ix + 0.5) * px - pax
                    dy = (iy + 0.5) * px - pay
                    t = (dx * ex + dy * ey) / l2
                    t = min(max(t, 0.0), 1.0)
                    qx = dx - t * ex
                    qy = dy - t * ey
                    d = np.sqrt(qx * qx + qy * qy)
                    rad = ra + (rb - ra) * t
                    rad_px = max(rad, px * 0.7)
                    if d > rad_px:
                        continue
                    o = np.sqrt(max(1.0 - (d / rad_px) ** 2, 0.0))
                    tt = (s + t) / seg
                    z = z0 + za + (zb - za) * t + rad * (o * flat[n] * 2.0 - bury[n])
                    jx = ix % res
                    jy = iy % res
                    if z <= h[jy, jx]:
                        continue
                    side = (qx * -ey + qy * ex) / np.sqrt(l2) / rad_px
                    fib = perlin(tt * L / max(rad, 0.0005) * 0.35 + n * 3.7, side * 2.2 + n * 1.9, seed)
                    f = 0.86 + 0.24 * fib + 0.10 * (o - 0.5)
                    for q in range(3):
                        c[jy, jx, q] = colour[n, q] * f
                    h[jy, jx] = z + fib * rad * 0.10
                    r[jy, jx] = rough[n]


@njit(cache=True)
def stones(h, c, r, px, x, y, yaw, ra, rb, height, colour, colour2, rough, seed, settle, bury, edge):
    """River pebbles and broken rock: ellipsoids with noise. edge 0 = water-worn, 1 = fractured."""
    res = h.shape[0]
    for n in range(len(x)):
        ca = np.cos(yaw[n])
        sa = np.sin(yaw[n])
        R = max(ra[n], rb[n]) * 1.25
        base = 0.0
        for k in range(5):
            a = k * 1.2566
            jx = int(np.floor((x[n] + np.cos(a) * ra[n] * 0.5) / px)) % res
            jy = int(np.floor((y[n] + np.sin(a) * rb[n] * 0.5) / px)) % res
            base += h[jy, jx] * 0.2
        z0 = base - height[n] * bury[n]
        x0 = int(np.floor((x[n] - R) / px))
        x1 = int(np.ceil((x[n] + R) / px))
        y0 = int(np.floor((y[n] - R) / px))
        y1 = int(np.ceil((y[n] + R) / px))
        sx = n * 5.31
        sy = n * 2.77
        for iy in range(y0, y1):
            for ix in range(x0, x1):
                dx = (ix + 0.5) * px - x[n]
                dy = (iy + 0.5) * px - y[n]
                u = (dx * ca + dy * sa) / ra[n]
                v = (-dx * sa + dy * ca) / rb[n]
                d = np.sqrt(u * u + v * v)
                if d > 1.25:
                    continue
                ang = np.arctan2(v, u)
                wob = 1.0 + 0.16 * perlin(np.cos(ang) * 1.1 + sx, np.sin(ang) * 1.1 + sy, seed)
                d = d / wob
                if d >= 1.0:
                    continue
                dome = (1.0 - d ** (2.2 + 1.6 * edge)) ** (0.55)
                n1 = perlin(u * 1.7 + sx, v * 1.7 + sy, seed + 3)
                n2 = fbm1(u * 4.0 + sx, v * 4.0 + sy, 4, seed + 9)
                facet = 0.0
                if edge > 0.0:
                    f1, f2, hid = worley1(u * 1.4 + sx, v * 1.4 + sy, seed + 17)
                    facet = edge * ((hid % 97) / 97.0 - 0.5) * 0.5 - edge * 0.25 * np.exp(-((f2 - f1) * 9.0) ** 2)
                z = z0 + height[n] * (dome * (1.0 + 0.18 * n1 + facet) + 0.035 * n2)
                jx = ix % res
                jy = iy % res
                if z <= h[jy, jx]:
                    continue
                m = min(max(0.5 + 1.1 * n1 + 0.5 * n2, 0.0), 1.0)
                speck = perlin(u * 22.0 + sx, v * 22.0 + sy, seed + 31)
                f = 0.88 + 0.20 * n2 + 0.13 * speck
                # occasional quartz vein
                if rand01(n, 7, seed) > 0.86:
                    q0 = abs(u * 0.8 + v * 0.45 + 0.12 * n1 - 0.1)
                    if q0 < 0.045:
                        f = 1.5
                for q in range(3):
                    c[jy, jx, q] = min((colour[n, q] * (1.0 - m) + colour2[n, q] * m) * f, 1.0)
                h[jy, jx] = z
                r[jy, jx] = rough[n] + 0.06 * n2


@njit(parallel=True, cache=True)
def horizon_ao(h, px, radius, directions=12, steps=9):
    """Ambient occlusion of a repeating height field, 1 = open."""
    res = h.shape[0]
    out = np.empty((res, res), np.float32)
    dirs = np.empty((directions, 2))
    for d in range(directions):
        a = d * 2 * np.pi / directions + 0.13
        dirs[d, 0] = np.cos(a)
        dirs[d, 1] = np.sin(a)
    for i in prange(res):
        for j in range(res):
            z = h[i, j]
            occ = 0.0
            for d in range(directions):
                best = 0.0
                for s in range(1, steps + 1):
                    t = radius * (s / steps) ** 1.6
                    jj = int(j + dirs[d, 0] * t / px + 0.5) % res
                    ii = int(i + dirs[d, 1] * t / px + 0.5) % res
                    dz = h[ii, jj] - z
                    if dz > 0.0:
                        l = max(t, px)
                        sn = dz / np.sqrt(dz * dz + l * l)
                        fall = 1.0 - (t / radius) ** 2 * 0.5
                        best = max(best, sn * fall)
                occ += best
            out[i, j] = 1.0 - occ / directions
    return out


def wrap_blur(a, sigma):
    return ndimage.gaussian_filter(a, sigma, mode="wrap")


def downsample(a, k):
    if k == 1:
        return a
    s = a.shape
    return a.reshape(s[0] // k, k, s[1] // k, k, *s[2:]).mean((1, 3))


def normal_xy(h, px, strength=1.0, limit=2.2):
    """Slopes to tangent normal, x right, y down the image (world +x and +z), packed later as 0.5 + 0.5 n."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * strength
    l = np.sqrt(gx * gx + gy * gy) + 1e-9
    k = np.tanh(l / limit) * limit / l
    gx, gy = gx * k, gy * k
    n = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
    return np.stack([-gx * n, -gy * n], -1)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def linear(x):
    x = np.asarray(x, np.float32)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def hexes(*names):
    """'#a07c4a' -> linear rgb rows"""
    return np.array([[linear(int(s[i:i + 2], 16) / 255.0) for i in (1, 3, 5)] for s in names], np.float32)
