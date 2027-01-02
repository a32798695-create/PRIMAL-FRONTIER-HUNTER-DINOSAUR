#!/usr/bin/env python3
"""Finds the spots for everything that has a name: nests, drinking places, lairs, viewpoints, herds ...
Writes .scratch/world/pack/pois.json (for pack_world.gd) and .scratch/world/clear.npy (x, z, radius, how clear) for scatter.py."""
import json
import os
import pickle

import wnoise  # noqa: F401
import numpy as np
from scipy import ndimage

import layout as L

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/world")
NAMES = [t[0] for t in L.TERRITORIES]
STEP = 4                     # metres between tested spots


def yaw_to(dx, dz):
    """People and animals look along -Z turned by yaw."""
    return float(np.arctan2(-dx, -dz))


class Land:
    def __init__(self):
        land = np.load(os.path.join(OUT, "land_1.npz"))
        maps = np.load(os.path.join(OUT, "maps.npz"))
        self.H = land["H"]
        self.water = land["water"]
        s = STEP
        self.T = maps["territory"][::s, ::s]
        g = lambda a: np.asarray(a[::s, ::s], np.float32)  # noqa: E731
        self.h = g(self.H)
        self.flat = g(ndimage.uniform_filter(np.asarray(maps["slope"], np.float32), 13))
        self.rough = g(ndimage.maximum_filter(np.asarray(maps["slope"], np.float32), 9))
        self.depth = g(maps["depth"])
        self.depth_far = g(ndimage.maximum_filter(np.asarray(maps["depth"], np.float32), 13))
        self.to_water = g(maps["to_water"])
        self.forest = g(ndimage.uniform_filter(np.asarray(maps["forest"], np.float32), 21))
        self.grass = g(ndimage.uniform_filter(np.asarray(maps["grass_short"], np.float32) + np.asarray(maps["grass_tall"], np.float32), 15))
        self.green = g(ndimage.uniform_filter(np.asarray(maps["low_green"], np.float32), 15))
        self.rock = g(ndimage.uniform_filter(np.asarray(maps["rock"], np.float32), 9))
        self.road = g(ndimage.gaussian_filter(land["mask_road"], 5.0))
        self.border = g(land["mask_border"])
        n = self.h.shape[0]
        c = np.arange(n) * s - L.HALF
        self.X, self.Z = np.meshgrid(c, c)
        big = ndimage.gaussian_filter(self.h, 130 / s)
        self.prominence = self.h - big
        self.camp = np.full_like(self.h, 1e9)
        for _n, x, z, r, _b, _h in L.PADS[:5]:
            self.camp = np.minimum(self.camp, np.hypot(self.X - x, self.Z - z) - r)
        self.inside = (np.abs(self.X) < 985) & (np.abs(self.Z) < 985) & (self.border < 0.35)

    def height(self, x, z):
        fx, fz = np.clip(x + L.HALF, 0, 2047.99), np.clip(z + L.HALF, 0, 2047.99)
        ix, iz = int(fx), int(fz)
        u, v = fx - ix, fz - iz
        a, b, c, d = self.H[iz, ix], self.H[iz, ix + 1], self.H[iz + 1, ix], self.H[iz + 1, ix + 1]
        return float(a + (b - a) * u + (c - a) * v) if u + v <= 1 else float(d + (c - d) * (1 - u) + (b - d) * (1 - v))

    def at(self, a, x, z):
        return a[int(round((z + L.HALF) / STEP)), int(round((x + L.HALF) / STEP))]


land = None
pois, clear = [], []


def add(kind, pid, name, x, z, yaw=0.0, radius=6.0, data=None, y=None, hole=None, hole_share=1.0):
    t = NAMES[int(land.at(land.T, x, z))]
    pois.append(dict(id=pid, kind=kind, name=name, position=[float(x), land.height(x, z) if y is None else float(y), float(z)], yaw=float(yaw), radius=float(radius), territory=t, data=data or {}))
    if hole:
        clear.append((x, z, hole, hole_share))


def pick(score, count, gap, taken=()):
    """Best spots first, never closer than `gap` metres to another one."""
    s = np.where(land.inside, score, -1e9).copy()
    for x, z in taken:
        s[np.hypot(land.X - x, land.Z - z) < gap] = -1e9
    out = []
    for _ in range(count):
        i = int(np.argmax(s))
        if s.flat[i] < -1e8:
            break
        x, z = float(land.X.flat[i]), float(land.Z.flat[i])
        out.append((x, z))
        s[np.hypot(land.X - x, land.Z - z) < gap] = -1e9
    return out


def downhill(x, z, r=10.0):
    gx = land.height(x + r, z) - land.height(x - r, z)
    gz = land.height(x, z + r) - land.height(x, z - r)
    return (-gx, -gz) if abs(gx) + abs(gz) > 1e-3 else (0.0, 1.0)


def to_water_dir(x, z, reach=14):
    best, way = 0.0, (0.0, 1.0)
    for a in np.linspace(0, 2 * np.pi, 24, endpoint=False):
        d = sum(max(float(land.water[int(z + np.sin(a) * r + L.HALF), int(x + np.cos(a) * r + L.HALF)]) - land.height(x + np.cos(a) * r, z + np.sin(a) * r), 0.0) for r in (3, 6, 9, reach))
        if d > best:
            best, way = d, (np.cos(a), np.sin(a))
    return way


def only(*names):
    m = np.zeros(land.T.shape, bool)
    for n in names:
        m |= land.T == NAMES.index(n)
    return np.where(m, 0.0, -1e9)


def main():
    global land
    land = Land()
    vectors = pickle.load(open(os.path.join(OUT, "vectors.pkl"), "rb"))
    rng = np.random.default_rng(77)
    noise = rng.random(land.h.shape).astype(np.float32)
    dry = np.where(land.depth > 0.02, -1e9, 0.0)
    level = -14.0 * np.clip(land.flat - 0.10, 0, 2) - 3.0 * land.rough
    away = -3.0 * np.clip(1 - land.camp / 110.0, 0, 1) * 10

    # water
    add("waterfall", "great_falls", "Thunder Steps", 120, -572, yaw_to(0, -1), 42, {"steps": [[120, -694, 98.0, 82.0], [128, -653, 81.3, 67.5], [120, -610, 66.9, 42.0]]})
    for pid, name, x, z, r, y in (("crater_lake", "Hidden Lake", -780, -240, 95, L.CRATER_LAKE), ("south_lake", "Long Shore", 0, 980, 260, L.SEA), ("forest_pond", "Mirror Pond", -352, 176, 20, 41.0),
                                  ("dark_hollow", "Dark Hollow", -566, 196, 17, 51.5), ("watering_hole", "Old Watering Hole", -410, 664, 30, 14.2), ("mountain_tarn", "Cloud Tarn", -646, -560, 26, 173.0),
                                  ("valley_oxbow", "Oxbow", 262, 120, 22, 20.6), ("cliff_spring", "Red Spring", 792, -404, 13, 77.0)):
        add("lake", pid, name, x, z, 0.0, r, {"level": y}, y=y)
    drink = []
    score = dry + np.where((land.to_water < 4.5) & (land.depth_far > 0.35), 0.0, -1e9) + level * 1.4 + away * 0.3 + noise
    for names, count, gap in ((("river_valley",), 7, 85), (("grasslands",), 3, 70), (("swamp",), 3, 120), (("dense_forest",), 3, 80), (("waterfall",), 2, 70), (("hidden_lake",), 2, 90), (("mountain_forest",), 2, 120),
                              (("rocky_cliffs",), 1, 90), (("ancient_ruins",), 1, 90)):
        drink += pick(score + only(*names), count, gap, drink)
    for i, (x, z) in enumerate(drink):
        add("drink", "drink_%02d" % (i + 1), "Drinking place", x, z, yaw_to(*to_water_dir(x, z)), 7, hole=5.0, hole_share=0.9)

    # food
    feed = []
    score = dry + level + 3.0 * land.grass + 2.5 * land.green - 4 * land.rock + away * 0.5 + noise - 6 * land.road
    for names, count, gap, food in ((("river_valley",), 6, 80, "horsetail"), (("grasslands",), 7, 130, "grass"), (("dense_forest",), 5, 120, "fern"), (("swamp",), 3, 130, "reed"), (("waterfall",), 2, 90, "fern"),
                                    (("mountain_forest",), 2, 150, "shrub"), (("ancient_ruins",), 2, 90, "cycad"), (("hidden_lake",), 2, 70, "fern")):
        spots = pick(score + only(*names) - (2.5 * land.forest if food != "fern" else 0), count, gap, feed)
        for x, z in spots:
            add("feed", "feed_%02d" % (len(feed) + 1), "Feeding ground", x, z, rng.uniform(-3, 3), 9, {"food": food})
            feed.append((x, z))

    # lairs of the hunters among the animals: hand-chosen neighbourhoods, best level spot close by
    def near(x, z, r):
        d = np.hypot(land.X - x, land.Z - z)
        return np.where(d < r, -2.0 * d / r, -1e9)
    lairs = (("lair_tyrant", "Tyrant's Hall", "tyrannosaurus_rex", 742, -640, 24), ("lair_tyrant_old", "Old King's Gorge", "tyrannosaurus_rex", 560, -440, 60), ("lair_spino", "Black Water Bend", "spinosaurus", 640, 700, 90),
             ("lair_spino_lake", "Crater Shore", "spinosaurus", -700, -250, 70), ("lair_allo", "Broken Pines", "allosaurus", -520, -640, 110), ("lair_carno", "Red Kopje", "carnotaurus", -760, 660, 120),
             ("lair_raptor", "Whispering Hollow", "velociraptor", -540, 30, 90), ("lair_dilo", "Night Fen", "dilophosaurus", 480, 560, 90))
    for pid, name, species, x, z, r in lairs:
        px, pz = pick(dry + level * 0.7 + near(x, z, r) + away * 0.5 + noise * 0.5, 1, 10)[0]
        add("lair", pid, name, px, pz, yaw_to(*downhill(px, pz)), 16, {"species": species}, hole=11.0)
    taken = [(p["position"][0], p["position"][2]) for p in pois if p["kind"] in ("lair",)]

    nests = (("triceratops", "grasslands", "Horned Meadow"), ("carnotaurus", "grasslands", "Ember Nest"), ("parasaurolophus", "river_valley", "Singing Bank"), ("stegosaurus", "river_valley", "Plated Glade"),
             ("velociraptor", "dense_forest", "Fern Cradle"), ("tyrannosaurus_rex", "rocky_cliffs", "King's Cradle"), ("pachycephalosaurus", "rocky_cliffs", "Ram's Ledge"), ("allosaurus", "mountain_forest", "High Brood"),
             ("ankylosaurus", "mountain_forest", "Armour Hollow"), ("spinosaurus", "swamp", "Mud Cradle"), ("dilophosaurus", "ancient_ruins", "Crested Court"), ("brachiosaurus", "waterfall", "Giant's Cradle"))
    for species, where, name in nests:
        x, z = pick(dry + level + only(where) + away - 3 * land.road - 2.0 * np.abs(land.forest - 0.35) + np.where(land.to_water > 14, 0, -6) + 2.5 * noise, 1, 75, taken)[0]
        taken.append((x, z))
        add("nest", "nest_" + species, name, x, z, rng.uniform(-3, 3), 7, {"species": species}, hole=7.0)

    graves = (("grasslands", "Sun-bleached Giants"), ("grasslands", "Dust Bowl"), ("rocky_cliffs", "Canyon of Ribs"), ("rocky_cliffs", "Skull Shelf"), ("rocky_cliffs", "The Feast"), ("swamp", "Drowned Herd"),
              ("dense_forest", "Mossy Ribs"), ("ancient_ruins", "Last Procession"), ("mountain_forest", "Frost Bones"))
    for i, (where, name) in enumerate(graves):
        x, z = pick(dry + level + only(where) + away - 3 * land.forest - 2 * land.road + 2.5 * noise, 1, 90, taken)[0]
        taken.append((x, z))
        add("bones", "bones_%d" % (i + 1), name, x, z, rng.uniform(-3, 3), 13, {"size": ["giant", "herd"][i % 2]}, hole=11.0, hole_share=0.95)

    # viewpoints: stand high above the land around, with a level square metre to stand on
    views = (("dense_forest", "Canopy Rock"), ("mountain_forest", "Eagle's Chair"), ("mountain_forest", "Wind Saddle"), ("rocky_cliffs", "Red Balcony"), ("rocky_cliffs", "Mesa Edge"), ("waterfall", "Spray Terrace"),
             ("hidden_lake", "Crater Rim"), ("ancient_ruins", "Watcher's Stair"), ("grasslands", "Golden Kopje"), ("river_valley", "Two Rivers Bluff"), ("swamp", "Heron Hill"))
    for i, (where, name) in enumerate(views):
        x, z = pick(dry + only(where) + 0.16 * np.clip(land.prominence, -20, 45) - 9 * np.clip(land.flat - 0.35, 0, 2) - 1.5 * land.forest + noise - 0.002 * np.hypot(land.X, land.Z), 1, 120, [(p["position"][0], p["position"][2]) for p in pois if p["kind"] == "viewpoint"])[0]
        # look where the land falls away furthest
        ways = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        drop = [np.mean([land.height(np.clip(x + np.cos(a) * r, -1020, 1020), np.clip(z + np.sin(a) * r, -1020, 1020)) for r in (40, 80, 140, 220, 320)]) for a in ways]
        a = ways[int(np.argmin(ndimage.uniform_filter1d(np.array(drop), 5, mode="wrap")))]
        add("viewpoint", "view_%02d" % (i + 1), name, x, z, yaw_to(np.cos(a), np.sin(a)), 4, hole=7.0)

    cave_names = dict(falls_cave="Behind the Curtain", crater_tunnel="Crater Passage", bear_cave="Cold Den", tyrant_cave="Tyrant's Hall", root_cellar="Root Cellar", crypt="Silent Crypt")
    for pid, line, where in L.CAVES:
        (x, z, r, _v), (x2, z2, _r, _v2) = line[0], line[1]
        add("cave", pid, cave_names[pid], x, z, yaw_to(x - x2, z - z2), r + 2, {"path": [[p[0], land.height(p[0], p[1]), p[1]] for p in line]}, hole=7.0)
    for pid, name, x, z, r in (("temple_court", "Sunken Temple", 620, 70, 40), ("east_terraces", "Hanging Terraces", 700, 130, 26), ("north_gate", "Gate of Giants", 560, 20, 16), ("stone_circle", "Rain Circle", -300, 300, 15),
                               ("river_stones", "Three Sentinels", 40, 30, 12)):
        add("ruin", pid, name, x, z, 0.0, r, hole=r * 0.55 if r < 20 else None, hole_share=0.85)

    # herds and packs: several places per species, in the territories of its data file
    habitats = dict(allosaurus=("mountain_forest", "ancient_ruins"), ankylosaurus=("mountain_forest", "hidden_lake"), brachiosaurus=("waterfall", "hidden_lake", "grasslands"), carnotaurus=("grasslands", "rocky_cliffs"),
                    dilophosaurus=("swamp", "dense_forest", "ancient_ruins"), pachycephalosaurus=("mountain_forest", "rocky_cliffs", "dense_forest"), parasaurolophus=("river_valley", "swamp", "grasslands", "waterfall"),
                    spinosaurus=("swamp", "hidden_lake", "river_valley"), stegosaurus=("river_valley", "dense_forest", "waterfall"), triceratops=("grasslands", "river_valley"),
                    tyrannosaurus_rex=("rocky_cliffs", "grasslands", "dense_forest"), velociraptor=("dense_forest", "ancient_ruins", "river_valley"))
    used = [(58, 520)]
    for species, places in habitats.items():
        k = 0
        for where in places:
            for _ in range(2 if where == places[0] else 1):
                far = -0.035 * np.clip(190 - land.camp, 0, 190)
                x, z = pick(dry + level + only(where) + far - 2 * land.road - (0 if "forest" in where else 2.0) * land.forest + 3 * noise, 1, 60, used)[0]
                used.append((x, z))
                k += 1
                add("spawn_dinosaur", "spawn_%s_%d" % (species, k), "Range", x, z, rng.uniform(-3, 3), 10, {"species": species})

    # long walks of the rangers between the camps, along the roads
    roads = {}
    for road in vectors["roads"]:
        roads[(road["a"], road["b"])] = np.asarray(road["points"])
    def walk(*stops):
        pts = []
        for a, b in zip(stops, stops[1:]):
            c = roads[(a, b)] if (a, b) in roads else roads[(b, a)][::-1]
            pts += list(c)
        pts = np.array(pts)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        t = np.linspace(0, s[-1], max(int(s[-1] / 40), 2) + 1)
        return [[float(np.interp(u, s, pts[:, 0])), 0.0, float(np.interp(u, s, pts[:, 1]))] for u in t]
    for pid, name, stops in (("route_valley", "Valley round", ("camp", "valley", "ford", "outpost")), ("route_forest", "Forest road", ("camp", "lodge", "forest_gate", "valley")),
                             ("route_east", "East road", ("camp", "camp_bridge", "ruins")), ("route_south", "Shore road", ("camp_south", "south_shore", "savanna", "lodge"))):
        pts = walk(*stops)
        for p in pts:
            p[1] = land.height(p[0], p[2])
        add("patrol_route", pid, name, pts[0][0], pts[0][2], 0.0, 5, {"points": pts})
    import camps
    camps.register(land, add, clear, vectors)
    order = {"camp": 0, "spawn_hunter": 1}
    pois.sort(key=lambda p: order.get(p["kind"], 2))
    os.makedirs(os.path.join(OUT, "pack"), exist_ok=True)
    json.dump(pois, open(os.path.join(OUT, "pack/pois.json"), "w"))
    np.save(os.path.join(OUT, "clear.npy"), np.array(clear, np.float32))
    kinds = {}
    for p in pois:
        kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1
    print(kinds)
    return kinds


if __name__ == "__main__":
    main()
