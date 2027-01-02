#!/usr/bin/env python3
"""Builds the land: heights and water. Usage: gen_terrain.py [grid step in metres, default 1] -> .scratch/world/land_<step>.npz
Order matters: large relief, character of each territory, erosion, then everything that must be exact
(rivers with falling beds, lakes, level camp ground, roads, caves)."""
import os
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.interpolate import RBFInterpolator

import erosion
import layout as L
from curves import Curve, arc_length, catmull
from wnoise import fbm, mix, ridged, smax, smin, smoothstep, worley

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/world")
_t0 = time.time()


def log(msg):
    print("%6.1fs  %s" % (time.time() - _t0, msg), flush=True)


class Land:
    def __init__(self, step):
        self.step = step
        self.n = int(L.SIZE / step) + 1
        g = np.linspace(-L.HALF, L.HALF, self.n, dtype=np.float32)
        self.g = g
        self.X, self.Z = np.meshgrid(g, g)
        self.H = None
        self.water = np.full((self.n, self.n), np.nan, np.float32)   # water surface level
        self.flow = np.zeros((self.n, self.n, 2), np.float32)        # direction * speed (m/s)
        self.masks = {}

    def dist(self, x, z):
        return np.hypot(self.X - x, self.Z - z)

    def territory_weight(self, name, inner=0.75, outer=1.12):
        t = L.TERRITORIES[L.TERRITORY_INDEX[name]]
        d = self.dist(t[1], t[2]) / t[3] + 0.10 * self.wn
        return 1.0 - smoothstep(inner, outer, d)

    def sample(self, x, z, field=None):
        f = self.H if field is None else field
        return ndimage.map_coordinates(f, [np.atleast_1d((np.asarray(z) + L.HALF) / self.step), np.atleast_1d((np.asarray(x) + L.HALF) / self.step)], order=1)


# --- large relief ----------------------------------------------------------------------------------

def relief(w):
    X, Z = w.X, w.Z
    w.wn = fbm(X, Z, 210.0, 4, 11)
    wx = 30.0 * fbm(X, Z, 260.0, 4, 1) + 7.0 * fbm(X, Z, 60.0, 3, 2)
    wz = 30.0 * fbm(X, Z, 260.0, 4, 3) + 7.0 * fbm(X, Z, 60.0, 3, 4)
    pts = np.array(L.CONTROL, np.float64)
    rbf = RBFInterpolator(pts[:, :2], pts[:, 2], kernel="thin_plate_spline", smoothing=0.5)
    m = 129
    c = np.linspace(-L.HALF, L.HALF, m)
    cx, cz = np.meshgrid(c, c)
    coarse = rbf(np.column_stack([cx.ravel(), cz.ravel()])).reshape(m, m)
    s = (m - 1) / L.SIZE
    macro = ndimage.map_coordinates(coarse, [(Z + wz + L.HALF) * s, (X + wx + L.HALF) * s], order=3, mode="nearest").astype(np.float32)
    w.macro = macro

    edge = np.minimum(np.minimum(X + L.HALF, L.HALF - X), Z + L.HALF)          # distance to the west, east and north border
    w.masks["border"] = 1.0 - smoothstep(60.0, 260.0, edge + 40.0 * w.wn)
    mountain = np.clip(w.territory_weight("mountain_forest", 0.7, 1.25) + 0.9 * w.masks["border"] * (Z < 820), 0, 1)
    mountain = np.clip(mountain + 0.5 * w.territory_weight("waterfall", 0.5, 1.2) * smoothstep(-560, -760, Z), 0, 1)
    forest = w.territory_weight("dense_forest", 0.7, 1.15)
    grass = w.territory_weight("grasslands", 0.75, 1.15)
    swamp = w.territory_weight("swamp", 0.62, 0.98)
    rocky = w.territory_weight("rocky_cliffs", 0.72, 1.08)
    w.masks.update(mountain=mountain, forest=forest, grass=grass, swamp=swamp, rocky=rocky)

    r1 = ridged(X + 0.6 * wx, Z + 0.6 * wz, 360.0, 6, 21, 0.44)
    r2 = ridged(X + 0.4 * wx, Z + 0.4 * wz, 130.0, 4, 22, 0.42)
    hills = fbm(X + 0.5 * wz, Z + 0.5 * wx, 170.0, 5, 23, 0.42)
    small = fbm(X, Z, 46.0, 3, 24, 0.4)
    H = macro.copy()
    H += mountain * ((r1 - 0.42) * 78.0 + (r2 - 0.45) * 20.0)
    H += w.masks["border"] * (Z < 860) * (r1 * 60.0 + 10.0) * smoothstep(0, 1, w.masks["border"])
    H += forest * (1 - mountain) * (hills * 24.0 + small * 4.0)
    H += grass * (1 - w.masks["border"]) * (hills * 12.0 + small * 1.2)
    other = np.clip(1 - mountain - forest - grass - swamp, 0, 1)
    H += other * (hills * 13.0 + small * 3.0)
    w.H = H.astype(np.float32)


def hollows(w):
    """Dells of the old forest and granite domes of the savannah."""
    for x, z, r, dh in [(-480, 140, 46, -8), (-330, -66, 50, -8), (-566, 196, 44, -10), (-250, 54, 38, -5), (-640, -20, 40, -8), (-352, 176, 40, -5)]:
        d = w.dist(x, z) / r + 0.25 * w.wn
        w.H += dh * np.exp(-d * d * 1.3)
    rough = fbm(w.X, w.Z, 16.0, 4, 31)
    w.masks["kopje"] = np.zeros_like(w.H)
    for x, z, r, h in [(-560, 556, 30, 17), (-322, 556, 20, 11), (-648, 766, 34, 20), (-262, 646, 16, 8), (-806, 668, 27, 15), (-470, 774, 18, 9), (-372, 748, 13, 6)]:
        d = w.dist(x, z) / r + 0.22 * rough
        m = np.sqrt(np.clip(1.0 - d * d, 0.0, 1.0))
        dome = h * m * (1.0 + 0.25 * rough)
        # exfoliation shelves of granite
        st = 3.2
        q = dome / st
        dome = mix(dome, st * (np.floor(q) + smoothstep(0.55, 0.95, q - np.floor(q))), 0.55)
        w.H = np.maximum(w.H, w.H + dome)
        w.masks["kopje"] = np.maximum(w.masks["kopje"], smoothstep(0.02, 0.35, m))


def ledges(w):
    """Rock bands in the mountains: part of every steep slope is cut into steps."""
    X, Z = w.X, w.Z
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(w.H, 6.0 / w.step), w.step))
    band = smoothstep(0.38, 0.75, slope) * smoothstep(0.02, 0.35, fbm(X, Z, 130.0, 3, 41) + 0.12)
    amount = band * np.clip(w.masks["mountain"] + w.masks["border"], 0, 1)
    st = 15.0
    q = (w.H + 9.0 * fbm(X, Z, 70.0, 4, 42)) / st
    f = q - np.floor(q)
    stepped = st * (np.floor(q) + 0.28 * f + 0.72 * smoothstep(0.60, 0.86, f)) - 9.0 * fbm(X, Z, 70.0, 4, 42)
    w.H = mix(w.H, stepped, np.clip(amount, 0, 0.92)).astype(np.float32)
    w.masks["ledge"] = amount


def crater(w):
    X, Z = w.X, w.Z
    dx, dz = X + 780.0, Z + 240.0
    ang = np.arctan2(dz, dx)
    r = np.hypot(dx * 1.0, dz * 1.06)
    r = r + 9.0 * fbm(X, Z, 90.0, 4, 51) + 3.0 * ridged(X, Z, 26.0, 3, 52)
    lvl = L.CRATER_LAKE
    rim_h = 146.0 + 13.0 * np.sin(ang * 2.0 + 0.7) + 16.0 * fbm(X, Z, 80.0, 4, 53)
    prof_r = [0, 40, 66, 78, 84, 104, 113, 119, 124, 131, 136, 150]
    prof = [lvl - 11, lvl - 9, lvl - 3.0, lvl - 0.6, lvl + 0.7, lvl + 4.2, lvl + 11, lvl + 27, lvl + 30, 0, 0, 0]
    inner = np.interp(r, prof_r[:9], prof[:9])
    wall = lvl + 30 + (rim_h - lvl - 30) * smoothstep(124, 134, r)
    top = np.where(r < 124, inner, wall)
    outer = rim_h - np.clip(r - 150, 0, None) * 0.62 - 9.0 * ridged(X, Z, 48.0, 4, 54) * smoothstep(150, 190, r)
    shape = np.where(r < 150, top, outer)
    blend = 1.0 - smoothstep(150, 215, r)
    w.H = np.where(r < 150, shape, np.maximum(smax(w.H, outer, 6.0) * blend + w.H * (1 - blend), w.H)).astype(np.float32)
    w.masks["crater"] = (1.0 - smoothstep(130, 160, r)).astype(np.float32)
    w.masks["crater_r"] = r.astype(np.float32)


def wall_profile(e):
    """Height of a canyon wall above its floor as a function of the distance from the floor edge."""
    xs = [-14, -5, 0, 2.2, 4, 12, 14.5, 17, 28, 31, 34, 60]
    ys = [0, 0.5, 3.0, 15, 19, 23, 37, 41, 46, 58, 61, 66]
    return np.interp(e, xs, ys)


def canyons(w):
    X, Z = w.X, w.Z
    warp = 8.0 * fbm(X, Z, 62.0, 4, 61) + 3.2 * (ridged(X, Z, 19.0, 3, 62) - 0.45) + 1.1 * fbm(X, Z, 6.0, 2, 63)
    num = np.zeros_like(w.H)
    den = np.zeros_like(w.H) + 1e-9
    e = np.full_like(w.H, 999.0)
    for poly in L.CANYONS:
        c = Curve(poly, 2.0)
        idx, d, pos, _side = c.query(X, Z, 120.0)
        floor = c.at(2, pos)
        ek = d - c.at(3, pos)
        k = np.exp(-np.clip(ek, -30, 200) / 9.0)
        num.ravel()[idx] += floor * k
        den.ravel()[idx] += k
        e.ravel()[idx] = np.minimum(e.ravel()[idx], ek)
    near = e < 900
    floor = np.where(near, num / den, 0)
    e = e + warp
    # lonely buttes that stand in the wide places
    for x, z, r in [(596, -470, 9), (706, -612, 8), (474, -366, 7), (640, -520, 6), (770, -430, 6)]:
        d = np.hypot(X - x, Z - z) + 0.6 * warp
        e = np.maximum(e, np.minimum((r - d) * 1.5, 24.0) - 2.0)
    wall = floor + wall_profile(e) * (1.0 + 0.10 * fbm(X, Z, 90.0, 2, 64)) + 0.6 * fbm(X, Z, 9.0, 3, 65)
    wall = wall + 7.0 * np.clip(e - 34.0, 0, None)           # further out the land is left as it is, also the ridge at the border
    # flat table tops
    _f1, _f2, ident = worley(X + 2 * warp, Z + 2 * warp, 120.0, 66)
    mesa = w.macro + 12.0 + 22.0 * (ident - 0.35) + 5.0 * fbm(X, Z, 70.0, 4, 67)
    st = 17.0
    q = mesa / st
    mesa = mix(mesa, st * (np.floor(q) + smoothstep(0.35, 0.65, q - np.floor(q))), 0.75)
    rocky = w.masks["rocky"]
    top = mix(w.H, smin(mesa, w.H + 30.0, 10.0), rocky)
    w.H = np.where(near, smin(top, wall, 2.5), top).astype(np.float32)
    w.masks["canyon_floor"] = np.where(near, 1.0 - smoothstep(-3.0, 3.0, e), 0.0).astype(np.float32)


def falls(w):
    """The escarpment with three steps. Cliff lines follow z, bent by noise, and sharpen towards the river."""
    X, Z = w.X, w.Z
    bend = 9.0 * fbm(X, Z, 85.0, 4, 71) * smoothstep(8.0, 46.0, np.abs(X - 122.0)) + 2.2 * fbm(X, Z, 17.0, 3, 72) * smoothstep(6.0, 18.0, np.abs(X - 122.0))
    bow = (np.clip(np.abs(X - 122.0) - 14.0, 0, None) / 26.0) ** 1.6 * 4.5     # amphitheatre: the cliff comes forward at the sides
    t = -(Z + bend - bow)
    xs = [470, 560, 590, 598, 601.5, 606, 640, 643.2, 646.0, 650, 686, 688.4, 691.0, 696, 760, 900]
    ys = [40.8, 42.3, 43.4, 47.5, 65.5, 67.5, 68.3, 70.0, 81.0, 82.4, 83.2, 85.5, 97.0, 99.0, 103.0, 124.0]
    step = np.interp(t, xs, ys)
    step = step + 7.0 * smoothstep(20.0, 75.0, np.abs(X - 122.0)) * smoothstep(596, 604, t) + 3.0 * fbm(X, Z, 34.0, 4, 73)
    blend = (1.0 - smoothstep(70.0, 190.0, np.abs(X - 122.0) + 18.0 * w.wn)) * smoothstep(-470, -520, Z) * smoothstep(-900, -790, Z)
    w.H = mix(w.H, step, blend).astype(np.float32)
    w.masks["falls"] = blend.astype(np.float32)


def swamp(w):
    X, Z = w.X, w.Z
    m = w.masks["swamp"]
    hum = 1.5 * fbm(X, Z, 46.0, 3, 81) + 0.9 * fbm(X, Z, 15.0, 3, 82)
    channel = 1.0 - np.abs(fbm(X, Z, 95.0, 2, 83)) * 5.0
    target = L.SEA + 0.18 + hum - 1.9 * np.clip(channel, 0, 1) ** 1.5
    for x, z, r, h in [(596, 610, 26, 1.7), (500, 560, 18, 1.5), (690, 560, 24, 1.9), (640, 700, 20, 1.5), (742, 660, 18, 2.0), (470, 660, 16, 1.4)]:
        d = np.hypot(X - x, Z - z) / r + 0.3 * w.wn
        target = np.maximum(target, L.SEA + h * np.clip(1.25 - d, 0, 1) ** 0.5 + 0.2 * hum - 0.6 * (d > 1.25) * 9)
    rise = np.clip(w.macro - 7.5, 0, None)
    w.H = mix(w.H, target + rise * 0.9, m).astype(np.float32)


def ruins_frame():
    a = np.radians(12.0)
    return 620.0, 70.0, np.cos(a), np.sin(a)


def ruins(w):
    """Three walled terraces on a hill, a sunken court on the south side."""
    cx, cz, ca, sa = ruins_frame()
    u = (w.X - cx) * ca + (w.Z - cz) * sa
    v = -(w.X - cx) * sa + (w.Z - cz) * ca
    wear = 0.8 * fbm(w.X, w.Z, 13.0, 3, 91)
    flat = 0.10 * fbm(w.X, w.Z, 9.0, 3, 92) + 0.16 * fbm(w.X, w.Z, 30.0, 2, 93)

    def box(a, b):
        return np.maximum(np.abs(u) - a, np.abs(v) - b) + wear * 0.5

    H = w.H
    base = 50.2
    b1 = box(92, 74)
    H = np.where(b1 < 40, mix(base + flat * 2, H, smoothstep(0, 40, b1)), H)
    for a, b, h in [(84, 66, 52.6), (60, 47, 55.4), (34, 27, 58.4)]:
        H = mix(h + flat, H, smoothstep(0.0, 1.3, box(a, b)))
    court = np.maximum(np.abs(u + 2) - 13.5, np.abs(v - 55.5) - 9.0)        # inside the first terrace
    H = mix(48.7 + flat * 0.5, H, smoothstep(0.0, 1.0, court))
    w.H = H.astype(np.float32)
    w.masks["ruins"] = (1.0 - smoothstep(0, 30, b1)).astype(np.float32)
    w.masks["ruins_court"] = (court < 0).astype(np.float32)


# --- exact things: water, pads, roads, caves --------------------------------------------------------

def river_levels(c, steep_lips):
    """Water level per sample: strictly falling, flat pools between short riffles; the three waterfalls drop at their lip."""
    pts = c.raw
    s = c.s
    knots = []
    for p in pts:
        k = np.argmin(np.hypot(c.c[:, 0] - p[0], c.c[:, 1] - p[1]))
        knots.append(k)
    lvl = np.empty(len(s))
    for a in range(len(pts) - 1):
        i0, i1 = knots[a], knots[a + 1]
        t = np.linspace(0, 1, i1 - i0 + 1)
        y0, y1 = pts[a][2], pts[a + 1][2]
        if y0 - y1 > 9.0 and steep_lips:
            f = smoothstep(0.10, 0.42, t)
        else:
            k = max(int(round((s[i1] - s[i0]) / 75.0)), 1)
            f = t + 0.13 / k * np.sin(t * k * 2 * np.pi)
        lvl[i0:i1 + 1] = y0 + (y1 - y0) * f
    return lvl


def stream_levels(w, c):
    """Streams follow the land: walked upstream from the junction, the level climbs with the ground but never falls."""
    ground = ndimage.gaussian_filter1d(w.sample(c.c[:, 0], c.c[:, 1]), 5.0, mode="nearest") - 0.7
    lvl = np.empty(len(ground))
    lvl[-1] = c.c[-1, 2]
    for i in range(len(ground) - 2, -1, -1):
        ds = c.s[i + 1] - c.s[i]
        lvl[i] = np.clip(ground[i], lvl[i + 1] + 0.006 * ds, lvl[i + 1] + 0.55 * ds)
    # small falls and pools instead of one even ramp
    rough = np.interp(c.s, np.arange(0, c.s[-1] + 14, 7.0), np.random.default_rng(5).random(int(c.s[-1] / 7.0) + 3))
    k = np.round(lvl / 1.1 + rough * 0.4) * 1.1
    stepped = np.minimum.accumulate(mix(lvl, np.minimum(k, lvl + 0.25), 0.65))
    return ndimage.gaussian_filter1d(np.minimum(stepped, lvl + 0.2), 0.8, mode="nearest")


def carve_river(w, points, depth, valley, main=False):
    """Cuts channel, banks and floodplain and writes water level and flow."""
    X, Z = w.X, w.Z
    c = Curve(points, 1.0)
    c.raw = points
    c.level = river_levels(c, main) if main else stream_levels(w, c)
    hw = c.c[:, 3]
    reach = float(valley.max() + 90.0)
    idx, d, pos, side = c.query(X, Z, reach)
    zw = np.interp(pos, np.arange(len(c.level)), c.level).astype(np.float32)
    half = c.at(3, pos)
    V = np.interp(pos, np.arange(len(valley)), valley)
    nx = X.ravel()[idx]
    nz = Z.ravel()[idx]
    wob = (fbm(nx[None], nz[None], 24.0, 3, 101)[0] * 0.30 + fbm(nx[None], nz[None], 7.0, 2, 102)[0] * 0.10) * half
    # curvature: point bars on the inside, cut banks on the outside
    tx = ndimage.gaussian_filter1d(c.tangent[:, 0], 14, mode="nearest")
    tz = ndimage.gaussian_filter1d(c.tangent[:, 1], 14, mode="nearest")
    curv = ndimage.gaussian_filter1d(tx * np.gradient(tz) - tz * np.gradient(tx), 10, mode="nearest")
    kv = np.interp(pos, np.arange(len(curv)), curv) * side * 60.0       # > 0 inner bend
    inner = np.clip(kv, 0, 1)
    outer = np.clip(-kv, 0, 1)
    e = d - half - wob + inner * half * 0.25
    H = w.H.ravel()[idx].astype(np.float32)
    steep = np.interp(pos, np.arange(len(c.level)), np.clip(-np.gradient(ndimage.uniform_filter1d(c.level, 9), c.s + np.arange(len(c.s)) * 1e-9), 0, 1))
    gorge = smoothstep(0.10, 0.35, steep)
    bank = (1.25 + 0.7 * outer - 0.35 * inner) * (0.55 if not main else 1.0)
    width = mix(7.5 + 7.0 * inner, 2.2, outer) * (0.45 if not main else 1.0)
    rise = bank * smoothstep(0.0, 1.0, e / width) + 0.05 * np.clip(e, 0, 3)
    beyond = np.clip(e - V, 0, None)
    cap = zw + rise + 0.018 * np.clip(e - width, 0, None) + 0.10 * beyond + 0.0085 * beyond ** 2
    cap = cap + gorge * np.clip(e, 0, None) * 1.3
    Hn = smin(H, cap, 1.6)
    # a low natural levee keeps the water in where the land beside it is lower
    lo = zw + rise * 0.9 - (0.22 if main else 0.42) * np.clip(e - width - (10.0 if main else 1.0), 0, None)
    delta = smoothstep(L.SEA + 1.3, L.SEA + 0.25, zw) if main else 0.0      # no dykes where the river dissolves into the swamp
    Hn = mix(np.maximum(Hn, lo), H, delta)
    # bed
    inside = np.clip(-e / np.maximum(half, 0.1), 0, 1)
    dep = depth * np.clip(half / 12.0, 0.35, 1.25)
    shape = np.clip(inside * 1.9, 0, 1) ** 0.85 * (1.0 + 0.45 * outer - 0.35 * inner)
    bar = np.clip(fbm(nx[None], nz[None], 34.0, 3, 103)[0] * 1.9 - 0.25, 0, 1) * (1.15 if main else 0.5) * smoothstep(0.03, 0.2, inside) * (half > 8.5)
    bed = zw - dep * shape + bar * dep * 1.12 * (1 - gorge) + 0.10 * fbm(nx[None], nz[None], 3.5, 2, 104)[0]
    soft_bed = smin(H, zw + 0.9 - (dep + 0.9) * smoothstep(-2.0, 1.0, inside * 3.0 - 1.2 + 1.3 * fbm(nx[None], nz[None], 40.0, 3, 105)[0]), 1.0)
    Hn = mix(np.where(e < 0, np.minimum(bed, zw + 0.45), Hn), soft_bed, delta)
    w.H.ravel()[idx] = Hn
    # water sheet: reaches a little under the banks, never above its own valley floor
    wet = (e < 5.0)
    k = idx[wet]
    lvl = zw[wet]
    old = w.water.ravel()[k]
    w.water.ravel()[k] = np.where(np.isnan(old), lvl, np.where(e[wet] < 0, lvl, old))
    speed = np.interp(pos[wet], np.arange(len(c.level)), np.clip(0.45 + 14.0 * np.clip(-np.gradient(c.level), 0, 0.25), 0.3, 3.2))
    speed = speed * np.clip(1.0 - np.clip(1 + e[wet] / half[wet], 0, 1) ** 2 * 0.7, 0.15, 1)
    ip = np.clip(pos[wet].astype(int), 0, len(c.level) - 1)
    f = w.flow.reshape(-1, 2)
    f[k, 0] = c.tangent[ip, 0] * speed
    f[k, 1] = c.tangent[ip, 1] * speed
    return c


def valley_route(w, pts):
    """Bends a hand-drawn stream into the hollows of the finished land."""
    from skimage.graph import MCP_Geometric
    k = int(4 / w.step)
    low = ndimage.uniform_filter(w.H, k)[::k, ::k]
    rel = low - ndimage.gaussian_filter(low, 9.0)
    rel2 = low - ndimage.gaussian_filter(low, 3.0)
    cost = 0.35 + np.clip(rel + 4.0, 0, 30) * 0.5 + np.clip(rel2 + 1.0, 0, 10) * 0.5 + 0.8 * (fbm(w.X[::k, ::k], w.Z[::k, ::k], 45.0, 2, 171) + 0.5)
    ways = [pts[0]] + list(pts[2:-2:2]) + [pts[-2], pts[-1]]
    path = []
    for a, b in zip(ways[:-1], ways[1:]):
        m = MCP_Geometric(cost, fully_connected=True)
        ca = (int(round((a[1] + L.HALF) / 4)), int(round((a[0] + L.HALF) / 4)))
        cb = (int(round((b[1] + L.HALF) / 4)), int(round((b[0] + L.HALF) / 4)))
        m.find_costs([ca], [cb])
        path += m.traceback(cb)[1 if path else 0:]
    p = np.array(path, np.float64)
    q = np.column_stack([p[:, 1] * 4 - L.HALF, p[:, 0] * 4 - L.HALF])
    q = ndimage.gaussian_filter1d(q, 2.0, axis=0, mode="nearest")
    q[-1] = pts[-1][:2]
    q = q[np.unique(np.concatenate([np.arange(0, len(q), 4), [len(q) - 1]]))]
    ref = np.array(pts, np.float64)
    from scipy.spatial import cKDTree
    fine = catmull(ref, 2.0)
    _d, i = cKDTree(fine[:, :2]).query(q)
    return [(q[a, 0], q[a, 1], fine[i[a], 2], fine[i[a], 3]) for a in range(len(q))]


def rivers(w):
    w.curves = {}
    for name, pts in [("stream_mountain", L.STREAM_MOUNTAIN), ("stream_ruins", L.STREAM_RUINS), ("stream_forest", L.STREAM_FOREST)]:
        pts = valley_route(w, pts)
        n = len(catmull(pts, 1.0))
        w.curves[name] = carve_river(w, pts, 1.25, np.full(n, 7.0))
    c = catmull(L.RIVER, 1.0)
    z = c[:, 1]
    valley = np.interp(z, [-1000, -760, -700, -600, -540, -440, -330, -200, -60, 60, 200, 330, 470, 560, 640, 900],
                       [4, 8, 6, 24, 20, 18, 34, 52, 74, 92, 84, 62, 44, 40, 70, 120])
    w.curves["river"] = carve_river(w, L.RIVER, 1.75, valley, True)


def still_water(w):
    X, Z = w.X, w.Z
    w.pond_levels = {}
    for name, x, z, level, radius, depth in L.PONDS:
        r = w.dist(x, z) / radius + 0.24 * fbm(X, Z, radius * 0.9, 3, 111) + 0.05 * fbm(X, Z, 5.0, 2, 112)
        level = float(np.percentile(w.H[r < 1.15], 14)) - 0.25
        w.pond_levels[name] = level
        e = (r - 1.0) * radius
        bed = level - depth * np.clip(-e / (radius * 0.62), 0, 1) ** 0.8
        bank = level + 0.9 * smoothstep(0, 7, e) + 0.06 * np.clip(e - 5, 0, None)
        H = np.where(e < 0, bed, np.maximum(smin(w.H, bank + 0.02 * np.clip(e - 6, 0, None) ** 1.9, 1.2), level + 0.5 * smoothstep(0, 4, e) - 0.3 * np.clip(e - 12, 0, None)))
        near = e < 45
        w.H = np.where(near, H, w.H).astype(np.float32)
        w.water = np.where(e < 4.0, level, w.water).astype(np.float32)
    # crater lake
    r = w.masks["crater_r"]
    w.water = np.where(r < 92, L.CRATER_LAKE, w.water).astype(np.float32)
    # the south lake and the swamp: every low place connected to the south border or inside the swamp
    low = (w.H < L.SEA + 0.02) & (Z > 420)
    lab, _n = ndimage.label(low)
    edge = np.unique(np.concatenate([lab[-1], lab[-3]]))
    sea = np.isin(lab, edge[edge > 0]) | (low & (w.masks["swamp"] > 0.35))
    grown = ndimage.binary_dilation(sea, iterations=int(5 / w.step) + 1)
    w.water = np.where(grown & np.isnan(w.water), L.SEA, w.water).astype(np.float32)
    w.masks["sea"] = sea.astype(np.float32)


def south_shore(w):
    """Gives the long lake shore bays, beaches and low bluffs instead of one straight contour."""
    X, Z = w.X, w.Z
    line = np.interp(X, [-1024, -850, -600, -300, 0, 250, 520, 800, 1024], [985, 930, 935, 930, 920, 905, 860, 800, 985])
    line = line - 14.0 + 170.0 * fbm(X, Z, 400.0, 3, 121) + 62.0 * fbm(X, Z, 130.0, 3, 125) + 7.0 * fbm(X, Z, 34.0, 3, 122)
    line = np.minimum(line, 962.0 + 8.0 * fbm(X, Z, 60.0, 2, 126))
    e = Z - line                                             # > 0 in the lake
    bed = L.SEA - 0.12 * np.clip(e, 0, 20) - 0.05 * np.clip(e - 20, 0, 200) + 0.3 * fbm(X, Z, 30.0, 3, 123)
    beach = L.SEA + 0.055 * np.clip(-e, 0, 18) + 0.02 * np.clip(-e - 18, 0, None)
    bluff = np.clip(fbm(X, Z, 240.0, 2, 124) * 3.0, 0, 1)
    cap = beach + (0.0022 + 0.01 * bluff) * np.clip(-e - 10, 0, None) ** 1.8
    zone = smoothstep(690, 800, Z) * (1 - w.masks["swamp"]) * smoothstep(1010, 930, np.abs(X))
    H = np.where(e > 0, np.minimum(w.H, bed), np.maximum(smin(w.H, cap, 3.0), L.SEA + 0.3 * smoothstep(0, 6, -e)))
    w.H = mix(w.H, H, zone).astype(np.float32)
    w.masks["beach"] = (smoothstep(26, 8, np.abs(e + 4)) * zone).astype(np.float32)


def pads(w):
    w.pads = {}
    for name, x, z, r, soft, h in L.PADS:
        d = w.dist(x, z) + 0.12 * r * fbm(w.X, w.Z, 26.0, 2, 131)
        if h is None:
            h = float(np.median(w.H[d < r * 0.8]))
        if name == "ruins_plaza":
            continue
        # not a billiard table: a part of the land's own shape stays
        ground = h + 0.10 * np.clip(w.H - h, -6, 6) + 0.10 * fbm(w.X, w.Z, 11.0, 3, 132)
        k = smoothstep(r, r + soft, d)
        land = w.H
        ww = w.water
        dry = np.isnan(ww) | (land > ww + 0.2)
        if name == "swamp_dock":        # an island that people heaped up in the swamp
            dry[:] = True
        w.H = np.where(dry, mix(ground, land, k), land).astype(np.float32)
        w.water[(w.H > w.water) & (d < r + soft)] = np.nan
        w.pads[name] = h


def cave_rock(w):
    """Each cave brings its own shoulder of rock, so that there is always enough mountain above the vault."""
    for name, pts, _terr in L.CAVES:
        c = Curve([(p[0], p[1], p[2], p[3]) for p in pts], 1.0)
        x0, z0 = pts[0][0], pts[0][1]
        dx, dz = pts[1][0] - x0, pts[1][1] - z0
        l = np.hypot(dx, dz)
        dx, dz = dx / l, dz / l
        floor0 = float(w.sample(x0 - dx * 4, z0 - dz * 4)[0])
        idx, d, pos, _side = c.query(w.X, w.Z, 46.0)
        nx, nz = w.X.ravel()[idx], w.Z.ravel()[idx]
        along = (nx - x0) * dx + (nz - z0) * dz                 # > 0 behind the entrance plane
        vault = c.at(3, pos)
        half = c.at(2, pos)
        rough = 2.6 * fbm(nx[None], nz[None], 15.0, 4, 141)[0]
        need = floor0 + vault + 3.4 + rough + 0.10 * np.clip(along, 0, 40)
        side = smoothstep(half + 15, half + 4.5, d + 0.8 * rough)
        front = smoothstep(-0.4, 2.6, along + 0.35 * rough)
        H = w.H.ravel()[idx]
        w.H.ravel()[idx] = np.maximum(H, mix(H, need, side * front))


def caves(w):
    """Trenches under the land. The untouched surface is kept: its patch closes the trench from above as a mesh."""
    w.skin = w.H.copy()
    w.caves = {}
    trench = np.zeros_like(w.H)
    for name, pts, terr in L.CAVES:
        c = Curve([(p[0], p[1], p[2], p[3]) for p in pts], 0.5)
        x0, z0 = pts[0][0], pts[0][1]
        dx, dz = pts[1][0] - x0, pts[1][1] - z0
        l = np.hypot(dx, dz)
        dx, dz = dx / l, dz / l
        f0 = float(w.sample(x0 - dx * 3.5, z0 - dz * 3.5)[0])
        length = c.s[-1]
        if name == "crater_tunnel":
            f1 = L.CRATER_LAKE + 4.6
        elif name == "crypt":
            f1 = f0 - 2.4
        else:
            f1 = f0 + 0.6
        floor = f0 + (f1 - f0) * smoothstep(0.0, 1.0, c.s / length)
        idx, d, pos, _side = c.query(w.X, w.Z, 30.0)
        nx, nz = w.X.ravel()[idx], w.Z.ravel()[idx]
        half = c.at(2, pos) + 0.55 * fbm(nx[None], nz[None], 4.5, 2, 142)[0]
        fl = np.interp(pos, np.arange(len(floor)), floor) + 0.16 * fbm(nx[None], nz[None], 4.0, 3, 143)[0] + 0.5 * np.clip((d / half - 0.72) / 0.28, 0, 1) ** 2
        along = (nx - x0) * dx + (nz - z0) * dz
        end = (nx - pts[-1][0]) * (pts[-1][0] - pts[-2][0]) + (nz - pts[-1][1]) * (pts[-1][1] - pts[-2][1])
        open_end = name == "crater_tunnel"
        inside = (d < half + 0.7) & (along > -9.0)
        H = w.H.ravel()[idx]
        t = smoothstep(half - 0.1, half + 0.7, d)
        new = mix(np.minimum(fl, H), H, t)
        # level ground in front of the entrance
        w.H.ravel()[idx] = np.where(inside, new, H)
        trench.ravel()[idx] = np.maximum(trench.ravel()[idx], ((d < half + 1.2) & (along > -1.5)).astype(np.float32))
        w.caves[name] = dict(curve=c.c.copy(), floor=floor, entrance=(x0, z0), direction=(dx, dz), open_end=open_end, territory=terr)
    w.masks["trench"] = trench


def valleys(w):
    """Broad valleys where water will run later, so that slopes, gullies and noise already lean towards it."""
    for pts, width, k in [(L.STREAM_MOUNTAIN, 9.0, 0.40), (L.STREAM_RUINS, 10.0, 0.30), (L.STREAM_FOREST, 11.0, 0.24), (L.RIVER, 26.0, 0.16)]:
        c = Curve(pts, 2.0)
        idx, d, pos, _s = c.query(w.X, w.Z, 210.0)
        nx, nz = w.X.ravel()[idx], w.Z.ravel()[idx]
        d = np.clip(d + 16.0 * fbm(nx[None], nz[None], 70.0, 3, 161)[0] * smoothstep(6, 60, d), 0, None)
        e = np.clip(d - width, 0, None)
        level = c.at(2, pos)
        H = w.H.ravel()[idx]
        cap = np.maximum(level + 1.2, 0) + k * e + 0.0022 * e * e
        # where the land is far above the plan the valley gets steeper instead of wider
        excess = np.clip(H - cap, 0, None)
        fade = smoothstep(210.0, 120.0, d)
        w.H.ravel()[idx] = mix(H, smin(H, cap + 0.25 * excess * smoothstep(0, 60, e), 6.0), fade)


def erode(w, strength):
    """Rain at three scales: wide valleys first, then ravines, then the fine rills of the final grid."""
    H = w.H.astype(np.float32)
    w.silt = np.zeros_like(H)
    keep = np.clip(np.maximum.reduce([w.masks["crater"] * 1.2, w.masks["kopje"] * 0.8, w.masks["falls"] * 0.75, w.masks["swamp"]]), 0, 1)
    for cell, count, amount, radius in [(8, 9000, 0.9, 2), (4, 36000, 0.8, 2), (2, 120000, 0.6, 3), (1, 260000, 0.45, 3)]:
        if cell < w.step:
            continue
        k = int(cell / w.step)
        low = H if k == 1 else ndimage.uniform_filter(H, k)[::k, ::k].copy()
        work = (low / cell).astype(np.float32)            # slopes, not metres: every scale erodes alike
        st = (strength[::k, ::k] * amount).astype(np.float32).copy()
        b = erosion.droplets(work, count, 7 + cell, st, radius=radius, stop=(L.SEA + 0.4) / cell)
        delta = work * cell - low
        b = b * cell
        if k > 1:
            delta = ndimage.map_coordinates(
                delta, [(w.Z + L.HALF) / cell, (w.X + L.HALF) / cell], order=1, mode="nearest")
            b = ndimage.map_coordinates(b, [(w.Z + L.HALF) / cell, (w.X + L.HALF) / cell], order=1, mode="nearest")
        H = (H + delta * (1.0 - keep)).astype(np.float32)
        w.silt += b
        log("rain at %d m: %.2f m mean change" % (cell, np.abs(delta).mean()))
    H = erosion.thermal(H, 8, 1.15 * w.step, 0.5, np.clip(strength + 0.1, 0, 1).astype(np.float32))
    # soil creep rounds everything that is not rock
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(H, 3.0 / w.step), w.step))
    soft = (1.0 - smoothstep(0.45, 0.95, slope)) * (1.0 - np.maximum(w.masks["kopje"], 0.8 * w.masks["falls"]))
    return mix(H, ndimage.gaussian_filter(H, 2.6 / w.step), 0.85 * soft).astype(np.float32)


def main():
    step = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    os.makedirs(OUT, exist_ok=True)
    w = Land(step)
    relief(w)
    log("relief")
    hollows(w)
    canyons(w)
    log("canyons")
    ledges(w)
    crater(w)
    falls(w)
    swamp(w)
    log("territories")
    south_shore(w)
    strength = np.clip(0.35 + 0.9 * w.masks["mountain"] + 0.5 * w.masks["border"] + 0.35 * w.masks["forest"] - 0.25 * w.masks["rocky"]
                       - 0.8 * w.masks["swamp"] - 0.6 * w.masks["falls"] - 0.9 * w.masks["kopje"] - 1.2 * w.masks["crater"], 0.02, 1.3).astype(np.float32)
    valleys(w)
    log("valleys")
    h = erode(w, strength)
    w.H = h
    ruins(w)
    cave_rock(w)
    rivers(w)
    log("rivers")
    still_water(w)
    pads(w)
    log("lakes and pads")
    slope = np.hypot(*np.gradient(w.H, w.step))
    steep = ndimage.gaussian_filter(smoothstep(1.3, 2.4, slope), 1.0 / w.step)
    w.H = mix(w.H, ndimage.gaussian_filter(w.H, 1.05 / w.step), np.clip(steep * 1.3, 0, 1)).astype(np.float32)
    from roads import build_roads
    build_roads(w)
    log("roads")
    caves(w)
    # water never lies above dry land it cannot reach: clear sheets that are far below ground
    w.water[(w.H > w.water + 6.0)] = np.nan
    np.savez(os.path.join(OUT, "land_%g.npz" % step), H=w.H.astype(np.float32), skin=w.skin.astype(np.float32), water=w.water, flow=w.flow.astype(np.float16),
             silt=w.silt.astype(np.float32), **{"mask_" + k: v.astype(np.float32) for k, v in w.masks.items()})
    import pickle
    with open(os.path.join(OUT, "vectors.pkl"), "wb") as f:
        pickle.dump(dict(curves={k: dict(c=v.c, s=v.s, level=v.level) for k, v in w.curves.items()}, pads=w.pads, caves=w.caves, roads=w.roads, ponds=w.pond_levels), f)
    log("saved  height %.1f .. %.1f" % (w.H.min(), w.H.max()))


if __name__ == "__main__":
    main()
