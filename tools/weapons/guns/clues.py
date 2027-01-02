"""What animals leave beside their tracks: droppings of plant-eaters and meat-eaters, a snapped sapling. Z is up, the ground is z = 0."""
import numpy as np

from gunkit.gun import Gun
from gunkit.mesh import lathe, sweep, circle
from gunkit.noise import fbm


def lump(r, squash, seed, mat="dung", seg=11, rings=7):
    a = np.linspace(-np.pi / 2, np.pi / 2, rings)
    s = lathe([(float(np.sin(t)) * r, max(float(np.cos(t)) * r, 0.0)) for t in a], seg, mat)
    s = s.rot("X", 90)

    def rough(p):
        n = p / (np.linalg.norm(p, axis=1, keepdims=True) + 1e-9)
        d = fbm(p + seed * 3.1, (1.1 / r, 1.1 / r, 1.1 / r), 3, seed=seed) * r * 0.30
        return (p + n * d[:, None]) * np.array([1.0, 1.0, squash])
    return s.warp(rough)


def roll(length, r, seed, bend=0.35):
    """Twisted, tapering at both ends."""
    t = np.linspace(0, 1, 12)
    s = lathe([((float(x) - 0.5) * length, float(r * max(np.sin(np.pi * min(max(x, 0.0), 1.0)) ** 0.42, 0.0)) * (1 + 0.16 * np.sin(x * 17 + seed))) for x in t], 9, "dung_meat")

    def curve(p):
        q = p.copy()
        q[:, 0] += np.sin(p[:, 1] / length * 3.4 + seed) * length * bend * 0.35
        q += fbm(p + seed, (26, 26, 26), 3, seed=seed)[:, None] * r * 0.16
        return q
    return s.warp(curve)


def build():
    g = Gun("clues")
    rng = np.random.default_rng(5)
    heap = [lump(0.085, 0.72, 1).move(z=0.045)]
    for i in range(6):
        a = i / 6 * 6.283 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.045, 0.072)
        heap.append(lump(r, rng.uniform(0.66, 0.85), i + 2).move(x=np.cos(a) * 0.105, y=np.sin(a) * 0.100, z=r * 0.50))
    heap += [lump(0.055, 0.8, 11).move(x=0.030, y=0.020, z=0.110), lump(0.036, 0.8, 12).move(x=0.20, y=-0.08, z=0.018), lump(0.030, 0.8, 13).move(x=-0.19, y=0.07, z=0.016)]
    g.part("DungPlant", *heap, pivot=(0, 0, 0))

    rolls = [roll(0.27, 0.032, 1).rot("Z", 18).move(z=0.024), roll(0.21, 0.029, 2).rot("Z", 74).move(x=0.035, y=0.02, z=0.058), roll(0.13, 0.024, 3).rot("Z", -40).move(x=-0.085, y=-0.07, z=0.018)]
    chips = [lathe([(-0.014, 0.0), (-0.012, 0.005), (0.010, 0.0035), (0.016, 0.0)], 6, "bone").rot("Z", d).move(x=x, y=y, z=z) for d, x, y, z in ((30, 0.05, -0.02, 0.050), (100, -0.05, 0.015, 0.047), (70, 0.02, 0.06, 0.088))]
    g.part("DungMeat", *rolls, *chips, pivot=(0, 0, 0))

    def gnarl(p):
        q = p.copy()
        h = np.clip(p[:, 2], 0, 2)
        q[:, 0] += np.sin(h * 5.0) * 0.012 + h * 0.06
        q[:, 1] += np.cos(h * 4.0) * 0.010
        return q + fbm(p, (20, 20, 7), 3, seed=9)[:, None] * 0.0035
    stem = lathe([(-0.10, 0.0), (-0.10, 0.052), (0.0, 0.046), (0.05, 0.036), (0.20, 0.031), (0.40, 0.029), (0.58, 0.028), (0.60, 0.022), (0.60, 0.0)], 10, "bark", mats=["bark"] * 6 + ["splinter"] * 2)
    stem = stem.rot("X", 90).warp(gnarl)
    teeth = []
    for i in range(9):
        a = i / 9 * 6.283
        h = float(rng.uniform(0.03, 0.13))
        teeth.append(lathe([(0.0, 0.0), (0.0, 0.0075), (h * 0.5, 0.0045), (h, 0.0)], 5, "splinter").rot("X", 90).rot("Y", float(rng.uniform(-9, 9))).move(x=np.cos(a) * 0.017 + 0.036, y=np.sin(a) * 0.017 - 0.006, z=0.595))
    # the crown hangs over, held by a strip of bark
    path = [(0.045, 0.0, 0.600), (0.075, 0.05, 0.615), (0.11, 0.16, 0.55), (0.14, 0.34, 0.38), (0.16, 0.56, 0.17), (0.17, 0.80, 0.045), (0.17, 1.02, 0.030)]
    crown = sweep(path, circle(0.024, 8), "bark", up=(0, 0, 1), closed=True, scale=[0.9, 1.0, 1.0, 0.85, 0.65, 0.42, 0.12])
    twigs = []
    for k, (x, y, z), dx, dy, dz, r in ((0, (0.14, 0.34, 0.38), 0.22, 0.20, 0.02, 0.009), (1, (0.155, 0.50, 0.22), -0.24, 0.24, -0.10, 0.008), (2, (0.165, 0.68, 0.10), 0.20, 0.22, -0.06, 0.007),
                                        (3, (0.145, 0.38, 0.34), -0.16, 0.14, 0.10, 0.006), (4, (0.17, 0.84, 0.045), -0.12, 0.20, -0.015, 0.005)):
        mid = (x + dx * 0.5, y + dy * 0.5, z + dz * 0.5 + 0.035)
        twigs.append(sweep([(x, y, z), mid, (x + dx, y + dy, max(z + dz, 0.012))], circle(r, 5), "bark", up=(0, 0, 1), closed=True, scale=[1.0, 0.8, 0.25]))
    g.part("Sapling", stem, *teeth, crown, *twigs, pivot=(0, 0, 0))
    g.marker("Muzzle", (0, 0.05, 0))
    g.paint = {"damage": {"fine": 0, "deep": 0, "dents": 0}}
    g.view = {"hip": {"pos": (0.1, 0.3, -0.1), "rot": (0, 0, 0)}, "fov": 52.0}
    g.texture_size = 512
    return g
