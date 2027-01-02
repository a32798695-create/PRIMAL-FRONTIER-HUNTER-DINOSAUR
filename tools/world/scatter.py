#!/usr/bin/env python3
"""Sows the whole map: every tree, bush and stone gets its place once, offline, by the needs of its species.
Reads maps.npz, land_1.npz, clear.npy, data/world/plants.json. Writes .scratch/world/pack/{trees,under}.bin + cells, canopy.npy, cover.npy and grass.npy.
Record: u16 x, u16 z (1/32 m from the north-west corner), u8 plant, u8 size, u8 yaw, u8 lean."""
import json
import os
import time

import wnoise
import numpy as np
from numba import njit
from scipy import ndimage
from wnoise import fbm, smoothstep

import layout as L

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
OUT = os.path.join(ROOT, ".scratch/world")
NAMES = [t[0] for t in L.TERRITORIES]
SIZE_MIN, SIZE_SPAN = 0.35, 1.30        # size byte 0..255
TREE_CELL, UNDER_CELL = 32, 16
T0 = time.time()
rng = np.random.default_rng(4711)


def log(msg):
    print("%6.1fs  %s" % (time.time() - T0, msg), flush=True)


@njit(cache=True)
def sow(x, z, gap, solid, head, nxt, px, pz, pg, count, cell, n, soft):
    """Takes candidates in order; one is kept when nobody kept before stands closer than the sum of both gaps. soft < 1 lets crowns overlap."""
    ok = np.zeros(len(x), np.uint8)
    reach = 2
    for i in range(len(x)):
        cx, cz = int((x[i] + 1024.0) / cell), int((z[i] + 1024.0) / cell)
        good = True
        for dz in range(-reach, reach + 1):
            for dx in range(-reach, reach + 1):
                gx, gz = cx + dx, cz + dz
                if gx < 0 or gz < 0 or gx >= n or gz >= n:
                    continue
                j = head[gz * n + gx]
                while j >= 0:
                    d = (px[j] - x[i]) ** 2 + (pz[j] - z[i]) ** 2
                    m = (pg[j] + gap[i]) * soft
                    if d < m * m:
                        good = False
                        break
                    j = nxt[j]
                if not good:
                    break
            if not good:
                break
        if good:
            k = count[0]
            px[k], pz[k], pg[k] = x[i], z[i], solid[i]
            nxt[k] = head[cz * n + cx]
            head[cz * n + cx] = k
            count[0] += 1
            ok[i] = 1
    return ok


class Bed:
    """Remembers where something stands already."""

    def __init__(self, cell, room):
        self.cell, self.n = cell, int(np.ceil(2048.0 / cell))
        self.head = np.full(self.n * self.n, -1, np.int64)
        self.nxt = np.full(room, -1, np.int64)
        self.px, self.pz, self.pg = (np.zeros(room, np.float32) for _ in range(3))
        self.count = np.zeros(1, np.int64)

    def sow(self, x, z, gap, solid=None, soft=1.0):
        gap = np.broadcast_to(np.asarray(gap, np.float32), x.shape).copy()
        solid = gap if solid is None else np.broadcast_to(np.asarray(solid, np.float32), x.shape).copy()
        return sow(x, z, gap, solid, self.head, self.nxt, self.px, self.pz, self.pg, self.count, self.cell, self.n, soft).astype(bool)


class Map:
    def __init__(self):
        m, land = np.load(os.path.join(OUT, "maps.npz")), np.load(os.path.join(OUT, "land_1.npz"))
        s = 2
        for k in ("forest", "keep", "flow_wet", "dry", "conifer", "redwood", "grass_short", "grass_tall", "grass_dry", "low_green", "slope", "depth", "to_water", "over_water", "rock"):
            setattr(self, k, np.asarray(m[k][::s, ::s], np.float32))
        self.T = m["territory"][::s, ::s]
        tw = np.asarray(m["tw"], np.float32)
        self.tw = {n: ndimage.zoom(tw[i], 2, order=1)[:1025, :1025] for i, n in enumerate(NAMES)}
        self.tw = {n: np.pad(a, ((0, 1025 - a.shape[0]), (0, 1025 - a.shape[1])), mode="edge") for n, a in self.tw.items()}
        self.H = land["H"]
        self.h = self.H[::s, ::s]
        self.border = np.asarray(land["mask_border"][::s, ::s], np.float32)
        self.canyon = np.asarray(land["mask_canyon_floor"][::s, ::s], np.float32)
        self.ruins = np.asarray(land["mask_ruins"][::s, ::s], np.float32)
        c = (np.arange(1025) * s - 1024).astype(np.float32)
        self.X, self.Z = np.meshgrid(c, c)
        self.clear = np.ones_like(self.X)
        self.half_clear = np.ones_like(self.X)
        wob = fbm(self.X, self.Z, 7.0, 3, 501)
        for x, z, r, share in np.load(os.path.join(OUT, "clear.npy")):
            d = np.hypot(self.X - x, self.Z - z) + 0.35 * r * wob
            k = 1 - share * (1 - smoothstep(r * 0.92, r * 1.18, d))
            self.clear = np.minimum(self.clear, k)
            self.half_clear = np.minimum(self.half_clear, 1 - share * (1 - smoothstep(r * 0.55, r * 1.05, d)))

    def t(self, *names):
        return np.minimum(sum(self.tw[n] for n in names), 1.0)

    def at(self, a, x, z):
        return a[np.clip(((z + 1024) / 2 + 0.5).astype(np.int32), 0, 1024), np.clip(((x + 1024) / 2 + 0.5).astype(np.int32), 0, 1024)]


def sizes(n, mean, spread):
    return np.clip(rng.normal(mean, spread, n), 0.4, 1.6)


def main():
    plants = json.load(open(os.path.join(ROOT, "data/world/plants.json")))
    index = {p["id"]: i for i, p in enumerate(plants)}
    m = Map()
    log("maps")
    X, Z = m.X, m.Z
    grove = fbm(X, Z, 60.0, 3, 511)
    fine = fbm(X, Z, 17.0, 3, 512)
    tiny = fbm(X, Z, 6.0, 2, 513)
    hue = fbm(X, Z, 34.0, 2, 514)
    forest = m.forest * m.clear
    dry_land = smoothstep(0.02, 0.0, m.depth)
    steep = 1 - smoothstep(0.85, 1.15, m.slope)
    ground = dry_land * steep * (1 - smoothstep(0.55, 0.85, m.rock))
    t = m.t
    swamp = t("swamp")
    other = np.clip(1 - m.conifer, 0, 1)
    warm = t("rocky_cliffs") * 1.0 + 0.30 * t("waterfall") + 0.35 * t("hidden_lake") + 0.22 * t("ancient_ruins")
    savanna = t("grasslands")

    bed = Bed(8.0, 400000)
    trees, rows = [], []

    def plant(name, variants, suit, gap, mean, spread, solid=None, soft=1.0, share=1.0, lean=0.35, altitude=None, batch=2.6):
        """suit: 0..1 map. gap: half of the distance kept to a neighbour of the same kind."""
        top = 0.16 / (gap * gap)
        n = int(2048 * 2048 * top * batch)
        x, z = rng.uniform(-1020, 1020, n).astype(np.float32), rng.uniform(-1020, 1020, n).astype(np.float32)
        p = m.at(suit, x, z) * share
        k = rng.random(n) < p
        x, z = x[k], z[k]
        s = sizes(len(x), mean, spread)
        if altitude is not None:
            s *= m.at(altitude, x, z)
        # young trees at the edge of the wood
        s *= 0.80 + 0.20 * np.clip(m.at(forest, x, z) * 1.6, 0, 1)
        ok = bed.sow(x, z, gap * s, None if solid is None else solid * s, soft)
        x, z, s = x[ok], z[ok], s[ok]
        v = np.array(variants)[np.clip(((m.at(hue, x, z) * 1.3 + 0.5 + rng.normal(0, 0.28, len(x))) * len(variants)).astype(int), 0, len(variants) - 1)]
        trees.append(np.stack([x, z, np.array([index["%s_%d" % (name, q)] for q in v], np.float32).reshape(-1), s, rng.random(len(x)), np.clip(np.abs(rng.normal(0, lean, len(x))), 0, 1)], -1))
        rows.append("%s %d" % (name, len(x)))

    # the giants first, everybody else has to live between them
    height_cut = 1 - 0.55 * smoothstep(175, 290, m.h)
    plant("redwood", [0, 1, 2], forest * m.redwood * ground, 4.9, 1.0, 0.14, solid=3.0, lean=0.15)
    plant("willow", [0, 1], smoothstep(16, 7, m.to_water) * smoothstep(1.0, 2.5, m.to_water) * ground * m.clear * m.keep * (1 - 0.85 * swamp) * smoothstep(95, 60, m.h) * smoothstep(-0.12, 0.12, grove + 0.5 * fine) * (1 - 0.6 * savanna), 3.3, 1.0, 0.16, lean=0.8)
    wet_foot = smoothstep(-1.25, -0.9, m.over_water) * smoothstep(1.6, 0.6, m.over_water)
    plant("cypress", [0, 1], swamp * np.clip(m.forest * 1.25, 0, 1) * m.clear * m.keep * np.maximum(wet_foot, 0.12) * steep, 2.9, 0.98, 0.17, lean=0.45)
    plant("acacia", [0, 1, 2], ground * savanna * m.clear * m.keep * np.clip(m.forest * 1.0 + 0.035, 0, 1), 5.0, 1.0, 0.15, lean=0.6)
    plant("acacia", [1, 0], ground * t("rocky_cliffs", "ancient_ruins") * forest * 0.5, 4.5, 0.85, 0.15, lean=0.8)
    plant("araucaria", [0, 1], forest * ground * np.clip(warm, 0, 1) * smoothstep(-0.2, 0.1, grove), 3.3, 0.92, 0.15, lean=0.25)
    broad = forest * ground * other * (1 - m.redwood * 0.55) * (1 - 0.92 * swamp) * (1 - 0.85 * savanna) * (1 - 0.6 * t("rocky_cliffs"))
    plant("broadleaf", [0, 1, 2], broad * smoothstep(0.25, -0.2, hue - 0.1), 3.5, 1.0, 0.17, solid=2.8, lean=0.5)
    plant("ginkgo", [0, 1], forest * ground * np.clip(0.9 * t("ancient_ruins") + 0.45 * t("hunter_camps", "river_valley") + 0.15 * t("dense_forest", "waterfall"), 0, 1) * smoothstep(0.0, 0.25, hue), 2.8, 1.0, 0.15, lean=0.3)
    plant("broadleaf", [1, 0], broad * 0.8, 2.9, 0.82, 0.14, lean=0.6)
    conifer = forest * steep * dry_land * (1 - 0.8 * smoothstep(0.7, 1.0, m.rock)) * np.clip(m.conifer * (1 - 0.55 * m.redwood) + 0.5 * t("hidden_lake"), 0, 1)
    plant("spruce", [0, 2, 1], conifer, 2.25, 0.98, 0.20, solid=1.7, lean=0.25, altitude=height_cut)
    plant("spruce", [1], conifer * 0.25, 1.5, 0.66, 0.16, lean=0.3, altitude=height_cut)
    plant("spruce", [1, 0], t("rocky_cliffs") * forest * steep * dry_land * 0.5, 2.6, 0.72, 0.18, lean=0.5)
    plant("snag", [0, 1], m.clear * m.keep * dry_land * steep * np.clip(0.055 * m.forest + 0.05 * swamp + 0.012 * t("rocky_cliffs", "mountain_forest") + 0.10 * t("mountain_forest") * smoothstep(0.32, 0.4, fine), 0, 1), 2.6, 1.0, 0.25, lean=1.0)
    plant("snag", [0, 1], swamp * m.clear * m.keep * wet_foot * 0.10, 2.4, 0.9, 0.25, lean=1.0)
    plant("tree_fern", [0, 1, 2], m.clear * m.keep * ground * np.clip(forest * (0.55 * t("dense_forest") + 0.6 * t("waterfall") + 0.3 * swamp + 0.25 * t("ancient_ruins", "hidden_lake") + 0.15 * t("river_valley")) * smoothstep(-0.05, 0.22, fine + 0.5 * m.flow_wet - 0.1), 0, 1), 1.25, 1.0, 0.18, lean=0.9)
    plant("cycad", [0, 1, 2], m.clear * m.keep * ground * np.clip(0.10 * savanna + 0.16 * t("rocky_cliffs") + 0.16 * t("ancient_ruins") + 0.05 * t("hidden_lake", "river_valley", "hunter_camps"), 0, 1) * smoothstep(0.05, 0.3, fine + 0.3 * grove) * 0.9, 1.1, 1.0, 0.18, lean=0.4)
    edge = smoothstep(0.02, 0.25, m.forest) * (1 - 0.6 * smoothstep(0.4, 0.8, m.forest))
    plant("sapling", [0, 2], m.clear * m.keep * ground * other * np.clip(0.10 * edge + 0.06 * forest, 0, 1) * (1 - 0.8 * savanna) * (1 - 0.7 * swamp) * 0.55, 0.95, 1.0, 0.25, lean=0.9)
    plant("sapling", [1], m.clear * m.keep * dry_land * steep * np.clip(0.11 * m.conifer * (edge + 0.5 * forest), 0, 1) * 0.5, 0.95, 1.0, 0.28, lean=0.5, altitude=height_cut)
    trees_all = np.concatenate(trees).astype(np.float32)
    log("trees: " + ", ".join(rows) + "  = %d" % len(trees_all))

    # shade of the crowns, 2 m
    dens = {"redwood": 0.72, "spruce": 0.80, "broadleaf": 0.88, "willow": 0.75, "acacia": 0.55, "cypress": 0.60, "araucaria": 0.50, "ginkgo": 0.75, "snag": 0.06, "tree_fern": 0.35, "cycad": 0.10, "sapling": 0.15}
    light = np.ones((1024, 1024), np.float32)
    crowns(light, trees_all[:, 0], trees_all[:, 1], np.array([plants[int(i)]["crown"] for i in trees_all[:, 2]], np.float32) * trees_all[:, 3], np.array([dens.get(plants[int(i)]["species"], 0.0) for i in trees_all[:, 2]], np.float32))
    canopy = 1 - ndimage.gaussian_filter(light, 1.0)
    np.save(os.path.join(OUT, "canopy.npy"), canopy.astype(np.float32))
    shade = np.pad(canopy, ((0, 1), (0, 1)), mode="edge")
    log("canopy %.2f mean" % canopy.mean())

    # undergrowth
    small = Bed(4.0, 2600000)
    trunk = np.array([plants[int(i)]["radius"] for i in trees_all[:, 2]], np.float32) * trees_all[:, 3]
    small.sow(trees_all[:, 0], trees_all[:, 1], trunk * 0.0, trunk * 1.02 + 0.05)
    under, rows = [], []
    fertile = dry_land * (1 - smoothstep(0.3, 0.6, m.rock)) * (1 - smoothstep(0.95, 1.3, m.slope)) * m.half_clear * smoothstep(0.15, 0.6, m.keep)
    glow = smoothstep(0.85, 0.35, shade)

    def grow(name, variants, density, gap, mean, spread, lean=0.5):
        """density: plants per square metre."""
        top = float(density.max()) + 1e-6
        n = int(2048 * 2048 * top)
        x, z = rng.uniform(-1020, 1020, n).astype(np.float32), rng.uniform(-1020, 1020, n).astype(np.float32)
        k = rng.random(n) * top < m.at(density, x, z)
        x, z = x[k], z[k]
        s = sizes(len(x), mean, spread)
        ok = small.sow(x, z, gap * s)
        x, z, s = x[ok], z[ok], s[ok]
        v = np.array(variants)[rng.integers(0, len(variants), len(x))]
        under.append(np.stack([x, z, np.array([index["%s_%d" % (name, q)] for q in v], np.float32).reshape(-1), s, rng.random(len(x)), rng.random(len(x)) * lean], -1))
        rows.append("%s %d" % (name, len(x)))

    patch = lambda f, a, b: smoothstep(a, b, f)  # noqa: E731
    wood = t("dense_forest", "waterfall", "hidden_lake") + 0.5 * t("ancient_ruins") + 0.45 * t("river_valley", "hunter_camps") + 0.35 * t("mountain_forest")
    shore = smoothstep(9.0, 3.0, m.to_water) * dry_land
    still = ((m.depth > 0.0) | (m.to_water < 1.6)) * smoothstep(0.95, 0.5, m.depth)
    calm = np.clip(swamp + t("hidden_lake") + 0.5 * savanna + smoothstep(830, 900, Z), 0, 1)
    for x, z, r in ((262, 120, 32), (-352, 176, 30), (-566, 196, 26), (-646, -560, 34), (792, -404, 20)):
        calm = np.maximum(calm, smoothstep(r * 1.3, r, np.hypot(X - x, Z - z)))
    grow("reeds", [0], still * calm * m.half_clear * patch(fine + 0.3 * tiny, 0.02, 0.18) * 0.55, 0.34, 0.95, 0.16)
    grow("reeds", [1], still * np.clip(calm + 0.25, 0, 1) * m.half_clear * patch(-fine + 0.3 * tiny, 0.02, 0.2) * 0.50, 0.34, 0.95, 0.15)
    grow("sword_fern", [0, 1, 2], fertile * np.clip(wood, 0, 1) * smoothstep(0.15, 0.55, shade) * patch(fine + 0.25 * tiny, -0.16, 0.10) * 0.36, 0.44, 1.0, 0.22)
    grow("arum", [0, 1], fertile * np.clip(0.9 * swamp + 0.7 * t("waterfall") + 0.35 * t("dense_forest", "hidden_lake"), 0, 1) * smoothstep(0.35, 0.8, m.flow_wet + 0.5 * smoothstep(8, 2, m.to_water)) * patch(tiny + 0.4 * fine, 0.0, 0.2) * 0.38, 0.42, 1.0, 0.24)
    grow("horsetail", [0, 1], fertile * shore * np.clip(1 - 0.55 * savanna, 0, 1) * smoothstep(210, 150, m.h) * patch(fine + 0.35 * tiny, 0.0, 0.16) * 0.55, 0.38, 1.0, 0.22)
    grow("bracken", [0, 1], fertile * (1 - 0.8 * savanna) * (1 - 0.6 * swamp) * (1 - 0.7 * t("rocky_cliffs")) * smoothstep(0.04, 0.3, m.forest) * patch(-fine + 0.2 * tiny, 0.02, 0.2) * 0.24, 0.48, 1.0, 0.2)
    bushy = fertile * np.clip(edge * 1.0 + 0.35 * t("river_valley", "hunter_camps", "ancient_ruins") + 0.15, 0, 1) * (1 - 0.55 * swamp)
    grow("bush", [0, 1], bushy * patch(grove * 0.6 + tiny, 0.02, 0.24) * (1 - 0.7 * savanna) * 0.10, 0.62, 1.0, 0.24)
    grow("bush", [2], bushy * patch(tiny - 0.5 * grove, 0.10, 0.28) * 0.07, 0.55, 1.0, 0.2)
    grow("tall_grass", [0], fertile * m.grass_tall * m.grass_dry * patch(tiny + 0.4 * fine, -0.08, 0.12) * 0.30, 0.30, 1.0, 0.2)
    grow("tall_grass", [0], fertile * t("rocky_cliffs") * patch(tiny, 0.0, 0.2) * 0.10, 0.30, 0.9, 0.2)
    grow("tall_grass", [1], fertile * np.clip(m.grass_tall * (1 - m.grass_dry) + 0.3 * m.grass_short * t("river_valley", "ancient_ruins", "waterfall"), 0, 1) * patch(tiny - 0.3 * fine, -0.02, 0.16) * 0.26, 0.30, 1.0, 0.2)
    meadow = fertile * glow * np.clip(m.grass_short * 1.3, 0, 1) * (1 - 0.6 * savanna) * (1 - 0.7 * t("rocky_cliffs"))
    for v, seed in ((0, 521), (1, 522), (2, 523)):
        grow("flowers", [v], meadow * patch(fbm(X, Z, 15.0, 3, seed), 0.16, 0.30) * 0.42, 0.20, 1.0, 0.18)
    grow("clover", [0, 1], fertile * np.clip(m.low_green * 1.2 + 0.25 * m.grass_short * glow, 0, 1) * (1 - 0.8 * savanna) * (1 - 0.9 * t("rocky_cliffs")) * patch(tiny + 0.3 * fine, 0.0, 0.2) * 0.30, 0.34, 1.0, 0.2)
    under_all = np.concatenate(under).astype(np.float32)
    log("undergrowth: " + ", ".join(rows) + "  = %d" % len(under_all))

    os.makedirs(os.path.join(OUT, "pack"), exist_ok=True)
    write("trees", trees_all, TREE_CELL, plants)
    write("under", under_all, UNDER_CELL, plants)
    solid = trunk > 0.10
    c = (np.clip((trees_all[:, 1] + 1024) / 16, 0, 127).astype(int) * 128 + np.clip((trees_all[:, 0] + 1024) / 16, 0, 127).astype(int))
    k = np.nonzero(solid)[0]
    k = k[np.argsort(c[k], kind="stable")]
    np.stack([trees_all[k, 0], trees_all[k, 1], trunk[k]], -1).astype("<f4").tofile(os.path.join(OUT, "pack/trunks.bin"))
    np.concatenate([[0], np.cumsum(np.bincount(c[k], minlength=128 * 128))]).astype("<i4").tofile(os.path.join(OUT, "pack/trunks_cells.bin"))
    # concealment for animals and players, 4 m
    mass = np.zeros((512, 512), np.float32)
    u = under_all
    bulk = np.array([{"clover": 0.0, "flowers": 0.05, "sword_fern": 0.16, "bracken": 0.34, "bush": 0.55, "reeds": 0.6, "tall_grass": 0.28, "horsetail": 0.3, "arum": 0.2}.get(plants[int(i)]["species"], 0.2) for i in u[:, 2]], np.float32)
    np.add.at(mass, (np.clip(((u[:, 1] + 1024) / 4).astype(int), 0, 511), np.clip(((u[:, 0] + 1024) / 4).astype(int), 0, 511)), bulk)
    mass = ndimage.gaussian_filter(mass, 0.8)
    half = lambda a: a[:1024, :1024].reshape(512, 2, 512, 2).mean((1, 3))  # noqa: E731
    cover = np.clip(1 - np.exp(-0.65 * mass) + 0.55 * half(m.grass_tall) + 0.22 * canopy.reshape(512, 2, 512, 2).mean((1, 3)), 0, 1)
    np.save(os.path.join(OUT, "cover.npy"), cover.astype(np.float32))
    # blades drawn by the GPU: density, height, dryness
    shade_cut = 1 - 0.72 * smoothstep(0.45, 0.9, shade)
    short = np.clip(m.grass_short * (1.15 + 1.2 * tiny) * shade_cut + 0.22 * m.low_green * (1 - 0.5 * shade), 0, 1)
    density = np.clip(np.maximum(short, m.grass_tall * 1.1), 0, 1) * dry_land * (1 - smoothstep(0.9, 1.25, m.slope)) * (0.15 + 0.85 * m.half_clear)
    tall = np.clip(0.16 + 0.16 * (fine + 0.3) + 0.80 * m.grass_tall * (0.9 + 0.8 * tiny) + 0.22 * smoothstep(12, 4, m.to_water) * (1 - m.grass_dry) - 0.10 * smoothstep(0.3, 0.8, shade), 0.06, 1)
    dry = np.clip(m.grass_dry + 0.25 * fine, 0, 1)
    np.save(os.path.join(OUT, "grass.npy"), (np.stack([density, tall, dry], -1)[:1024, :1024] * 255 + 0.5).astype(np.uint8))
    log("cover %.2f, grass %.2f" % (cover.mean(), density.mean()))


MIXED = {"bush", "sapling", "snag", "flowers", "reeds", "tall_grass"}      # their variants are different things


def wnoise_hash(a, b):
    h = (a.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + b.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    h ^= h >> np.uint64(29)
    return ((h * np.uint64(0xBF58476D1CE4E5B9)) >> np.uint64(33)).astype(np.int64)


@njit(cache=True)
def crowns(light, x, z, r, a):
    n = light.shape[0]
    for i in range(len(x)):
        if a[i] <= 0:
            continue
        cx, cz = (x[i] + 1024) / 2, (z[i] + 1024) / 2
        R = max(r[i] / 2, 0.5)
        for iz in range(max(int(cz - R - 1), 0), min(int(cz + R + 2), n)):
            for ix in range(max(int(cx - R - 1), 0), min(int(cx + R + 2), n)):
                d = np.sqrt((ix + 0.5 - cx) ** 2 + (iz + 0.5 - cz) ** 2) / R
                if d < 1:
                    light[iz, ix] *= 1 - a[i] * min((1 - d) * 2.2, 1.0)


def write(name, a, cell, plants):
    n = 2048 // cell
    x, z = np.clip(((a[:, 0] + 1024) * 32).astype(np.int64), 0, 65535), np.clip(((a[:, 1] + 1024) * 32).astype(np.int64), 0, 65535)
    c = (z // (32 * cell)) * n + x // (32 * cell)
    # one variant per species and cell keeps the number of draw calls low; neighbours get another one
    a = a.copy()
    first, many = {}, {}
    for i, p in enumerate(plants):
        first.setdefault(p["species"], i)
        many[p["species"]] = many.get(p["species"], 0) + 1
    kind = a[:, 2].astype(int)
    f = np.array([first[p["species"]] for p in plants])[kind]
    m = np.array([many[p["species"]] if p["species"] not in MIXED else 1 for p in plants])[kind]
    pick = (wnoise_hash(c, f) % m).astype(int)
    a[:, 2] = np.where(m > 1, f + pick, kind)
    order = np.lexsort((rng.random(len(a)), c))       # random inside a cell: the first part of a cell is a thinner version of it
    a, x, z, c = a[order], x[order], z[order], c[order]
    rec = np.zeros((len(a), 8), np.uint8)
    rec[:, 0], rec[:, 1], rec[:, 2], rec[:, 3] = x & 255, x >> 8, z & 255, z >> 8
    rec[:, 4] = a[:, 2].astype(np.uint8)
    rec[:, 5] = np.clip((a[:, 3] - SIZE_MIN) / SIZE_SPAN * 255 + 0.5, 0, 255)
    rec[:, 6] = (a[:, 4] * 256).astype(np.int64) & 255
    rec[:, 7] = np.clip(a[:, 5], 0, 1) * 255
    rec.tofile(os.path.join(OUT, "pack/%s.bin" % name))
    np.concatenate([[0], np.cumsum(np.bincount(c, minlength=n * n))]).astype("<i4").tofile(os.path.join(OUT, "pack/%s_cells.bin" % name))


if __name__ == "__main__":
    main()
