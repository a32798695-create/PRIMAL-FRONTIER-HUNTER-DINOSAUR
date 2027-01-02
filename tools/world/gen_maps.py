#!/usr/bin/env python3
"""Turns the land into everything that is painted on it: territories, ground materials, forest plan, footstep surfaces, cover.
Reads .scratch/world/land_1.npz, writes .scratch/world/maps.npz (arrays at 1 m unless noted)."""
import os
import pickle
import time

import numpy as np
from scipy import ndimage

import erosion
import layout as L
from curves import Curve
from wnoise import fbm, mix, ridged, smoothstep, worley

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/world")
LAYERS = ["leaves", "moss", "grass", "drygrass", "dirt", "mud", "swamp", "gravel", "sand", "cliff", "redrock", "needles"]
LI = {n: i for i, n in enumerate(LAYERS)}
SURFACES = ["grass", "leaves", "dirt", "mud", "sand", "gravel", "rock", "water", "wood"]
LAYER_SURFACE = ["leaves", "leaves", "grass", "grass", "dirt", "mud", "mud", "gravel", "sand", "rock", "rock", "leaves"]
_t0 = time.time()


def log(m):
    print("%6.1fs  %s" % (time.time() - _t0, m), flush=True)


class Maps:
    def __init__(self):
        d = np.load(os.path.join(OUT, "land_1.npz"))
        self.H, self.skin, self.water, self.silt = d["H"], d["skin"], d["water"], d["silt"]
        self.masks = {k[5:]: d[k] for k in d.files if k.startswith("mask_")}
        with open(os.path.join(OUT, "vectors.pkl"), "rb") as f:
            self.vec = pickle.load(f)
        self.n = self.H.shape[0]
        g = np.linspace(-L.HALF, L.HALF, self.n, dtype=np.float32)
        self.X, self.Z = np.meshgrid(g, g)
        h = ndimage.gaussian_filter(self.H, 1.0)
        gz, gx = np.gradient(h)
        self.slope = np.hypot(gx, gz)
        self.gx, self.gz = gx, gz
        self.wet = ~np.isnan(self.water) & (self.water > self.H)
        self.depth = np.where(self.wet, self.water - self.H, 0.0).astype(np.float32)
        self.to_water = ndimage.distance_transform_edt(~self.wet).astype(np.float32)
        self.above = self.H - np.where(np.isnan(self.water), 1e9, self.water)
        # height above the nearest water surface
        idx = ndimage.distance_transform_edt(~self.wet, return_distances=False, return_indices=True)
        self.over_water = self.H - self.water[idx[0], idx[1]]


def territories(m):
    wx = 34.0 * fbm(m.X, m.Z, 150.0, 4, 201)
    wz = 34.0 * fbm(m.X, m.Z, 150.0, 4, 202)
    # the look of the land changes along a much more winding line than the border on the map
    sx = wx + 95.0 * fbm(m.X, m.Z, 290.0, 4, 203)
    sz = wz + 95.0 * fbm(m.X, m.Z, 290.0, 4, 204)
    best = np.full_like(m.H, 1e9)
    ids = np.zeros(m.H.shape, np.uint8)
    soft = []
    for i, (_name, x, z, r) in enumerate(L.TERRITORIES):
        d = np.hypot(m.X + wx - x, m.Z + wz - z) / r
        e = np.hypot(m.X + sx - x, m.Z + sz - z) / r
        if _name == "hunter_camps":
            d = np.where(np.hypot(m.X - x, m.Z - z) / r < 1.0, 0.0, 9.0)
            e = e * 1.1
        if _name == "hidden_lake":
            d = d * 0.95
            e = np.hypot(m.X + wx - x, m.Z + wz - z) / r * 0.95       # the crater rim keeps its own look
        ids = np.where(d < best, i, ids)
        best = np.minimum(best, d)
        soft.append(np.exp(-np.clip(e, 0, 4) ** 2 * 2.2))
    m.territory = ids.astype(np.uint8)
    s = np.stack(soft)
    m.tw = s / (s.sum(0) + 1e-6)                # soft territory weights for blending looks
    log("territories")


def t(m, name):
    return m.tw[L.TERRITORY_INDEX[name]]


def forest_plan(m):
    """Where the trees stand: total cover 0..1 and shares of the tree communities."""
    X, Z = m.X, m.Z
    glade = fbm(X, Z, 95.0, 3, 211)
    patch = fbm(X, Z, 42.0, 3, 212)
    alt = m.H
    dense = t(m, "dense_forest") * (0.25 + 0.75 * smoothstep(-0.34, -0.14, glade)) * 1.05
    mount = t(m, "mountain_forest") * 0.92 * (0.35 + 0.65 * smoothstep(-0.30, -0.05, glade + 0.3 * patch))
    valley = t(m, "river_valley") * np.clip(0.10 + 1.5 * smoothstep(-0.02, 0.22, glade + 0.25 * patch) * 0.62, 0, 1)
    savanna = t(m, "grasslands") * (0.02 + 0.55 * smoothstep(0.24, 0.36, glade + 0.3 * patch))
    falls = t(m, "waterfall") * (0.25 + 0.55 * smoothstep(-0.18, 0.12, glade))
    swamp = t(m, "swamp") * (0.35 + 0.35 * smoothstep(-0.15, 0.2, patch))
    ruins = t(m, "ancient_ruins") * (0.14 + 0.6 * smoothstep(-0.05, 0.2, glade + 0.4 * patch))
    cliffs = t(m, "rocky_cliffs") * (0.03 + 0.26 * smoothstep(0.05, 0.3, patch + 0.5 * glade))
    crater = t(m, "hidden_lake") * (0.22 + 0.5 * smoothstep(0.0, 0.25, glade + 0.4 * patch))
    camps = t(m, "hunter_camps") * (0.10 + 0.55 * smoothstep(0.05, 0.3, glade + 0.4 * patch))
    border = m.masks["border"]
    total = dense + mount + valley + savanna + falls + swamp + ruins + cliffs + crater + camps
    total = np.maximum(total, border * 0.85 * smoothstep(-0.3, 0.0, glade))
    total *= 1.0 - smoothstep(0.75, 1.15, m.slope)
    total *= 1.0 - 0.9 * smoothstep(235, 300, alt + 30 * patch)
    total *= 1.0 - m.masks["beach"] * 0.95
    total *= 1.0 - 0.85 * m.masks["canyon_floor"]
    total *= 1.0 - m.masks["kopje"] * 0.9
    # river meadow: open banks with willows only
    near = smoothstep(26.0, 5.0, m.to_water) * (1 - t(m, "swamp")) * (1 - 0.6 * t(m, "dense_forest"))
    total *= 1.0 - 0.72 * near
    keep = np.ones_like(total)
    for name, x, z, r, soft, _h in L.PADS:
        d = np.hypot(X - x, Z - z)
        keep = np.minimum(keep, smoothstep(r * 0.96, r + soft * 0.55, d + 5 * patch))
    keep = np.minimum(keep, 1.0 - 0.75 * smoothstep(0.1, 0.8, m.masks["ruins"]))
    keep = np.minimum(keep, 1 - smoothstep(0.02, 0.2, ndimage.gaussian_filter(m.masks["road"], 1.5)))
    m.keep = keep
    m.forest = np.clip(total * keep, 0, 1).astype(np.float32)
    m.glade = glade
    log("forest plan")


def wetness(m):
    k = 2
    h = ndimage.uniform_filter(m.H, k)[::k, ::k].astype(np.float32)
    order = np.argsort(-h, axis=None, kind="stable")
    acc = erosion.flow_accumulation(h, order)
    gz, gx = np.gradient(h, k)
    twi = np.log(acc * k * k / (np.hypot(gx, gz) + 0.02))
    twi = ndimage.gaussian_filter(twi, 1.2)
    full = ndimage.zoom(twi, k, order=1)[:m.n, :m.n]
    if full.shape != m.H.shape:
        full = ndimage.map_coordinates(twi, [(m.Z + L.HALF) / k, (m.X + L.HALF) / k], order=1, mode="nearest")
    m.flow_wet = smoothstep(7.5, 12.5, full).astype(np.float32)
    log("drainage")


def trodden(m):
    """Where people of a camp walk and work the ground is bare: around the fire, in front of tents and benches, on the ways between."""
    import camps
    out = np.zeros_like(m.H)
    for cid, c in camps.CAMPS.items():
        _n, cx, cz, r, *_ = camps.PAD[c["origin"]]
        box = (np.abs(m.X - cx) < r * 1.5 + 8) & (np.abs(m.Z - cz) < r * 1.5 + 8)
        px, pz = m.X[box] - cx, m.Z[box] - cz
        best = np.full(px.shape, 99.0)
        fire = next((p[1], p[2]) for p in c["props"] if p[0] == "campfire")
        best = np.minimum(best, np.hypot(px - fire[0], pz - fire[1]) - 4.2)
        stops = [(w[1], w[2], 1.5) for w in c["work"]] + [(u[1], u[2], 1.2) for u in c.get("use", [])] + [(c["spawn"][0], c["spawn"][1], 1.6)]
        for p in c["props"]:
            if p[0].startswith(("tent", "trader", "mission", "log_cabin", "stilt", "watch", "crate_stack", "wagon", "dock")):
                a = np.radians(p[3])
                d = 3.6 if p[0] in ("tent_command", "log_cabin", "stilt_hut") else 1.9
                stops.append((p[1] - np.sin(a) * d, p[2] - np.cos(a) * d, 1.7))
        for x, z, w in stops:
            # a way that bends a little, from the fire to the spot
            bx, bz = x - fire[0], z - fire[1]
            l = max(np.hypot(bx, bz), 0.1)
            t = np.clip(((px - fire[0]) * bx + (pz - fire[1]) * bz) / l ** 2, 0, 1)
            bow = np.sin(np.pi * t) * l * 0.08 * (1 if (x * 7 + z * 3) % 2 > 1 else -1)
            qx, qz = fire[0] + bx * t - bz / l * bow, fire[1] + bz * t + bx / l * bow
            best = np.minimum(best, np.hypot(px - qx, pz - qz) - 0.75)
            best = np.minimum(best, np.hypot(px - x, pz - z) - w)
        n = fbm(m.X, m.Z, 5.0, 3, 241)[box]
        v = smoothstep(1.3, -0.5, best + 1.5 * n)
        out[box] = np.maximum(out[box], v)
    return out


def materials(m):
    X, Z = m.X, m.Z
    W = np.zeros((len(LAYERS),) + m.H.shape, np.float32)
    n1 = fbm(X, Z, 22.0, 4, 221)
    n2 = fbm(X, Z, 7.5, 3, 222)
    n3 = fbm(X, Z, 60.0, 3, 223)
    F = ndimage.gaussian_filter(m.forest, 4.0)
    redwood = np.clip(t(m, "dense_forest") * smoothstep(-0.10, 0.16, n3 + 0.2), 0, 1)
    conifer = np.clip(t(m, "mountain_forest") + m.masks["border"] * 0.9 + redwood * 0.7, 0, 1)
    dry = np.clip(t(m, "grasslands") * 1.1 + t(m, "rocky_cliffs") * 0.95 + 0.25 * t(m, "ancient_ruins") + 0.35 * m.masks["border"] + 0.3 * n3, 0, 1)
    dry *= 1.0 - 0.8 * smoothstep(40.0, 6.0, m.to_water)
    shade = smoothstep(0.28, 0.62, F + 0.35 * n1)

    def over(layer, amount):
        a = np.clip(amount, 0, 1)
        W[:] *= 1.0 - a
        W[LI[layer]] += a

    over("grass", np.ones_like(m.H))
    over("drygrass", smoothstep(0.35, 0.70, dry + 0.28 * n1 + 0.12 * n2))
    over("dirt", 0.75 * smoothstep(0.20, 0.42, n2 + 0.35 * n1) * smoothstep(0.3, 0.7, dry))
    over("leaves", shade)
    over("needles", shade * smoothstep(0.35, 0.65, conifer + 0.35 * n1))
    damp = np.clip(m.flow_wet * 0.8 + 0.55 * t(m, "waterfall") + 0.42 * t(m, "dense_forest") + 0.25 * t(m, "mountain_forest") + 0.3 * t(m, "ancient_ruins"), 0, 1)
    over("moss", 0.92 * smoothstep(0.42, 0.75, damp * shade + 0.55 * n1 + 0.30 * n2 + 0.12) * (1 - 0.8 * dry))
    # mountain heights: thin soil over rock
    high = smoothstep(190, 250, m.H + 26 * n3)
    over("drygrass", high * 0.55 * smoothstep(-0.1, 0.2, n1))
    over("gravel", high * 0.55 * smoothstep(0.0, 0.25, n2 + 0.4 * n1))
    # swamp
    sw = t(m, "swamp") * smoothstep(L.SEA + 3.4, L.SEA + 0.7, m.H + 1.2 * n2)
    over("swamp", np.clip(sw * 1.35, 0, 1) * smoothstep(0.30, 0.6, t(m, "swamp") + 0.1 * n1))
    over("mud", np.clip(sw, 0, 1) * smoothstep(0.02, 0.22, n2) * 0.8)
    over("moss", np.clip(sw, 0, 1) * smoothstep(0.10, 0.28, n1) * smoothstep(L.SEA + 0.3, L.SEA + 0.9, m.H) * 0.8)
    # canyon floors: sand, gravel, dry grass tufts
    cf = m.masks["canyon_floor"]
    over("sand", cf * smoothstep(-0.25, 0.1, n1) * 0.9)
    over("gravel", cf * smoothstep(0.08, 0.3, n2 - 0.3 * n1) * 0.8)
    # shores
    notsw = 1 - smoothstep(0.35, 0.6, t(m, "swamp"))
    ow = m.over_water + 0.35 * n2
    rocky_stream = smoothstep(0.03, 0.10, m.slope)
    shore = smoothstep(1.35, 0.35, ow) * smoothstep(16.0, 4.0, m.to_water) * notsw
    lake = np.clip(m.masks["beach"] * 1.5 + m.masks["crater"] * 0.9, 0, 1)
    over("gravel", shore * (1 - lake) * smoothstep(-0.25, 0.10, n1 + 0.5 * rocky_stream))
    over("mud", shore * (1 - lake) * smoothstep(0.05, 0.25, -n1) * 0.9)
    over("sand", np.clip(shore * lake * 1.3 + m.masks["beach"] * smoothstep(2.1, 0.9, ow), 0, 1))
    pond = np.zeros_like(m.H)
    for _n, x, z, _lv, r, _d in L.PONDS:
        pond = np.maximum(pond, smoothstep(r * 1.75, r * 1.05, np.hypot(X - x, Z - z) + 5 * n2))
    over("mud", pond * 0.95)
    # river bed
    bed = m.wet & (m.masks["sea"] < 0.5)
    over("gravel", bed * 0.9)
    over("sand", bed * smoothstep(0.0, 0.25, n1 + 0.4 * n2) * 0.75)
    over("sand", (m.masks["sea"] > 0.5) * notsw * 0.85)
    over("mud", (m.masks["sea"] > 0.5) * (1 - notsw) * 0.9)
    # roads, camps, trampled places
    over("dirt", smoothstep(0.12, 0.62, m.masks["road"] + 0.25 * n2 * (m.masks["road"] > 0.02)))
    for name, x, z, r, _s, _h in L.PADS:
        if name == "ruins_plaza":
            continue
        d = np.hypot(X - x, Z - z)
        inside = smoothstep(r * 1.1, r * 0.7, d + r * 0.3 * n1)
        over("grass", inside * 0.7)
        over("dirt", inside * smoothstep(0.05, 0.3, n2 + 0.3 * n1) * 0.55)
        over("leaves", inside * smoothstep(0.05, 0.25, -n2 + 0.3 * n1) * 0.45)
    m.trodden = trodden(m)
    over("dirt", m.trodden * 0.95)
    over("dirt", m.masks["ruins"] * smoothstep(0.02, 0.25, n2 + 0.4 * n1) * 0.7)
    over("moss", m.masks["ruins"] * smoothstep(0.05, 0.3, -n1 + 0.2 * n2) * 0.7)
    # rock
    steep = np.hypot(*np.gradient(ndimage.gaussian_filter(m.H, 1.6)))
    lim = 0.72 + 0.22 * n1 + 0.15 * n2 - 0.15 * smoothstep(180, 260, m.H)
    rock = smoothstep(lim, lim + 0.26, steep)
    rock = np.maximum(rock, m.masks["kopje"] * smoothstep(-0.28, -0.02, n2 + 0.3 * n1))
    rock = np.maximum(rock, ndimage.maximum_filter(smoothstep(1.5, 2.4, steep), 5))      # a cliff foot is rock, not stretched sand
    talus = smoothstep(0.35, 0.8, ndimage.gaussian_filter(rock, 5.0)) * (1 - rock)
    over("gravel", talus * 0.6 * smoothstep(-0.1, 0.2, n2))
    red = smoothstep(0.42, 0.58, t(m, "rocky_cliffs") + 0.12 * n3 + 0.35 * cf)
    over("cliff", rock * (1 - red))
    over("redrock", rock * red)
    over("dirt", m.masks["trench"] * 0.9)
    # one narrow moss seam on wet rock near the falls
    over("moss", rock * smoothstep(0.35, 0.8, t(m, "waterfall")) * smoothstep(0.02, 0.25, n2) * 0.55 * smoothstep(2.2, 1.2, steep))
    W /= W.sum(0, keepdims=True)
    m.W = W
    log("materials")
    top = W.argmax(0)
    surf = np.array([SURFACES.index(s) for s in LAYER_SURFACE], np.uint8)[top]
    surf[m.depth > 0.12] = SURFACES.index("water")
    m.surface = surf
    m.dry = dry
    m.conifer = conifer
    m.redwood = redwood
    m.rock = rock


def grass_plan(m):
    """Blade grass, drawn by the GPU: short green, tall, dryness, low forest plants."""
    n1 = fbm(m.X, m.Z, 14.0, 3, 231)
    n2 = fbm(m.X, m.Z, 48.0, 3, 232)
    n3 = fbm(m.X, m.Z, 4.0, 2, 233)
    W = m.W
    soil = W[LI["grass"]] + W[LI["drygrass"]] + 0.30 * W[LI["moss"]] + 0.12 * W[LI["leaves"]] + 0.08 * W[LI["needles"]] + 0.25 * W[LI["dirt"]] * (1 - m.masks["road"])
    bare = smoothstep(0.25, 0.7, m.rock) + (m.depth > 0.05)
    open_ = np.clip(soil, 0, 1) * np.clip(1 - bare, 0, 1)
    tall = np.clip(t(m, "grasslands") * (0.75 + 0.9 * n2) + t(m, "river_valley") * 0.7 * smoothstep(0.02, 0.2, n2) + 0.5 * t(m, "rocky_cliffs") * smoothstep(0.0, 0.2, n2)
                   + 0.4 * t(m, "hidden_lake") * smoothstep(0, 0.2, n2) + 0.3 * t(m, "ancient_ruins") * smoothstep(0.05, 0.25, n2), 0, 1)
    camp = np.zeros_like(m.H)
    for name, x, z, r, _s, _h in L.PADS:
        camp = np.maximum(camp, smoothstep(r * 1.5, r * 0.9, np.hypot(m.X - x, m.Z - z)))
    tall *= 1 - camp
    road = smoothstep(0.1, 0.5, m.masks["road"])
    m.grass_short = np.clip(open_ * (0.95 + 0.5 * n1) * (1 - 0.55 * tall) * (1 - road) * (1 - 0.35 * camp * smoothstep(-0.1, 0.2, n3)) * (1 - m.trodden), 0, 1)
    m.grass_tall = np.clip(open_ * tall * smoothstep(-0.28, 0.1, n1) * (1 - road), 0, 1)
    dryness = smoothstep(0.30, 0.75, m.dry + 0.3 * n2 + 0.15 * n1)
    m.grass_dry = np.clip(dryness * (1 - 0.6 * smoothstep(0.3, 0.6, ndimage.gaussian_filter(m.forest, 5.0))), 0, 1)
    m.low_green = np.clip((W[LI["moss"]] * 0.9 + W[LI["leaves"]] * 0.35 + W[LI["needles"]] * 0.18) * smoothstep(-0.15, 0.2, n1) * (1 - bare) * (1 - road), 0, 1)
    log("grass plan")


def main():
    m = Maps()
    log("loaded")
    territories(m)
    forest_plan(m)
    wetness(m)
    materials(m)
    grass_plan(m)
    np.savez(os.path.join(OUT, "maps.npz"), territory=m.territory, forest=m.forest, keep=m.keep, W=m.W.astype(np.float16), surface=m.surface, dry=m.dry.astype(np.float16),
             conifer=m.conifer.astype(np.float16), redwood=m.redwood.astype(np.float16), flow_wet=m.flow_wet.astype(np.float16), grass_short=m.grass_short.astype(np.float16),
             grass_tall=m.grass_tall.astype(np.float16), grass_dry=m.grass_dry.astype(np.float16), low_green=m.low_green.astype(np.float16), slope=m.slope.astype(np.float16),
             depth=m.depth.astype(np.float16), to_water=m.to_water.astype(np.float16), over_water=np.clip(m.over_water, -50, 300).astype(np.float16), tw=m.tw[:, ::4, ::4].astype(np.float16),
             rock=m.rock.astype(np.float16))
    log("saved")


if __name__ == "__main__":
    main()
