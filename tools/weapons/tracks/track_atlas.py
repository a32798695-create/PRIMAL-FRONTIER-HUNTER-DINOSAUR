"""Footprint atlas: 4 x 4 cells, drawn as signed distance shapes and turned into relief.

    python3 tools/weapons/tracks/track_atlas.py [preview.png]

Output assets/textures/weapons/tracks.png: RG = normal, B = depth, A = coverage. The toes point to the top of a cell, a print fills two thirds of it.
Cell order = TrackSystem.CELLS.
"""

import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CELL, SS = 256, 2
N = CELL * SS
yy, xx = np.mgrid[0:N, 0:N]
X = (xx + 0.5) / N - 0.5
Y = 0.5 - (yy + 0.5) / N


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def dot(x, y, r, sx=1.0, sy=1.0, deg=0.0):
    a = np.radians(deg)
    u, v = (X - x) * np.cos(a) + (Y - y) * np.sin(a), -(X - x) * np.sin(a) + (Y - y) * np.cos(a)
    return (np.hypot(u / sx, v / sy) - r) * min(sx, sy)


def chain(points, radii):
    """Round pads along a line through the points."""
    p, r = np.array(points, float), np.array(radii, float)
    way = np.hypot(*np.diff(p, axis=0).T).sum()
    t, s = np.linspace(0, 1, len(p)), np.linspace(0, 1, max(26, int(way / max(r.mean() * 0.16, 0.002))))
    d = np.full((N, N), 9.0)
    for x, y, q in zip(np.interp(s, t, p[:, 0]), np.interp(s, t, p[:, 1]), np.interp(s, t, r)):
        d = np.minimum(d, np.hypot(X - x, Y - y) - q)
    return d


def toe(base, deg, length, r0, r1, curl=0.0, claw=0.0, pads=3):
    """One toe. Returns (outline, pads that press deeper)."""
    a = np.radians(90 - deg)
    pts, rad = [], []
    for i in range(7):
        s = i / 6
        b = a + np.radians(curl) * s
        pts.append((base[0] + np.cos(b) * length * s, base[1] + np.sin(b) * length * s))
        rad.append(r0 + (r1 - r0) * s)
    shape = chain(pts, rad)
    marks = np.full((N, N), 9.0)
    for i in range(pads):
        s = (i + 0.45) / pads
        j = s * 6
        k = int(j)
        q = [pts[k][c] + (pts[min(k + 1, 6)][c] - pts[k][c]) * (j - k) for c in (0, 1)]
        marks = np.minimum(marks, np.hypot(X - q[0], Y - q[1]) - (r0 + (r1 - r0) * s) * 0.78)
    if claw > 0:
        b = a + np.radians(curl) * 1.15
        tip = pts[-1]
        c = chain([(tip[0] + np.cos(b) * r1 * 0.5, tip[1] + np.sin(b) * r1 * 0.5), (tip[0] + np.cos(b) * (claw + r1), tip[1] + np.sin(b) * (claw + r1))], [r1 * 0.52, 0.0025])
        shape = smin(shape, c, 0.008)
        marks = np.minimum(marks, c + 0.004)
    return shape, marks


def noise(scale, seed):
    n = gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), scale * SS, mode="wrap")
    return n / n.std()


def press(outline, pads=None, depth=1.0, edge=0.030, rim=0.022, rough=0.10, seed=1):
    """Outline (negative inside) -> height map and coverage. The soil is pushed up around the print."""
    wob = noise(5, seed) * 0.0035 + noise(1.6, seed + 50) * 0.0016
    d = outline + wob
    inside = np.clip(-d / edge, 0, 1)
    inside = inside * inside * (3 - 2 * inside)
    h = -inside * depth * 0.72
    if pads is not None:
        p = np.clip(-(pads + wob) / (edge * 0.8), 0, 1)
        h -= p * p * (3 - 2 * p) * depth * 0.28
    h += np.exp(-((d - rim * 0.55) / (rim * 0.55)) ** 2) * (0.65 + 0.35 * np.clip(noise(9, seed + 9), -1, 1)) * 0.30 * depth
    h += (noise(1.3, seed + 20) * 0.5 + noise(4, seed + 30) * 0.5) * 0.45 * rough * np.clip(1 - d / (rim * 2.6), 0, 1)
    cover = np.clip(1 - (d - rim * 0.4) / (rim * 2.2), 0, 1)
    return h, cover * cover * (3 - 2 * cover)


def union(parts, k=0.02):
    out, marks = parts[0]
    for s, m in parts[1:]:
        out, marks = smin(out, s, k), np.minimum(marks, m)
    return out, marks


def theropod(spread, mid, side, r0, r1, claw, heel, heel_y=-0.20, hallux=0.0, curl=0.0, k=0.022):
    parts = [toe((0.0, heel_y + 0.13), 1.5, mid, r0, r1, 0, claw, 3),
             toe((-heel * 0.45, heel_y + 0.10), -spread, side, r0 * 0.96, r1, curl, claw, 2),
             toe((heel * 0.45, heel_y + 0.09), spread, side * 0.97, r0 * 0.96, r1, -curl, claw, 3),
             (dot(0.008, heel_y + 0.045, heel, 1.0, 1.12), dot(0.01, heel_y + 0.03, heel * 0.66))]
    if hallux > 0:
        parts.append(toe((-heel * 0.9, heel_y + 0.01), -118, hallux, r1 * 0.85, r1 * 0.5, 0, claw * 0.6, 1))
    return union(parts, k)


def round_foot(pad, toes, k):
    return union([pad] + [toe(*t) for t in toes], k)


def cells():
    # 0 velociraptor: walks on two toes, the sickle claw stays off the ground
    yield press(*union([toe((-0.028, -0.10), -4, 0.27, 0.046, 0.030, 2, 0.085, 3), toe((0.055, -0.13), 11, 0.245, 0.044, 0.029, -3, 0.080, 3),
                        (dot(-0.085, -0.10, 0.032, 1, 1.25), dot(-0.085, -0.10, 0.020)), (dot(0.012, -0.175, 0.052, 1.15, 1.0), dot(0.012, -0.18, 0.030))], 0.018), 0.9, 0.022, 0.018, seed=11)
    # 1 dilophosaurus: slender, sharp, a trace of the rear toe
    yield press(*theropod(27, 0.33, 0.235, 0.038, 0.024, 0.075, 0.052, hallux=0.07, curl=5), 0.85, 0.020, 0.018, seed=12)
    # 2 pachycephalosaurus: short and stout
    yield press(*theropod(25, 0.265, 0.19, 0.054, 0.040, 0.030, 0.072), 0.9, 0.026, 0.020, seed=13)
    # 3 parasaurolophus: clover leaf with a two-lobed heel
    yield press(*union([toe((0, -0.02), 0, 0.20, 0.088, 0.078, 0, 0, 1), toe((-0.06, -0.06), -34, 0.185, 0.080, 0.070, 4, 0, 1), toe((0.06, -0.06), 34, 0.185, 0.080, 0.070, -4, 0, 1),
                        (dot(-0.055, -0.20, 0.083), dot(-0.055, -0.20, 0.055)), (dot(0.055, -0.20, 0.083), dot(0.055, -0.20, 0.055))], 0.030), 1.0, 0.045, 0.026, seed=14)
    # 4 stegosaurus: a wedge with three hooves
    yield press(*round_foot((dot(0, -0.10, 0.155, 0.92, 1.22), dot(0, -0.15, 0.09)),
                            [((-0.085, 0.04), -16, 0.13, 0.060, 0.056, 0, 0, 1), ((0, 0.06), 0, 0.15, 0.064, 0.060, 0, 0, 1), ((0.085, 0.04), 16, 0.13, 0.060, 0.056, 0, 0, 1)], 0.022), 1.0, 0.040, 0.026, seed=15)
    # 5 triceratops: wide pad, four toes
    yield press(*round_foot((dot(0, -0.08, 0.185, 1.08, 1.05), dot(0, -0.10, 0.11, 1.2, 1)),
                            [((x * 0.55, 0.03), g, 0.165, 0.060, 0.058, 0, 0, 1) for x, g in ((-0.25, -40), (-0.09, -13), (0.09, 13), (0.25, 40))], 0.020), 1.0, 0.045, 0.028, seed=16)
    # 6 carnotaurus: narrow, long claws, built for running
    yield press(*theropod(20, 0.325, 0.225, 0.045, 0.030, 0.090, 0.056, curl=3), 0.95, 0.026, 0.020, seed=17)
    # 7 allosaurus
    yield press(*theropod(28, 0.315, 0.235, 0.056, 0.036, 0.080, 0.070, hallux=0.05, curl=4), 1.0, 0.030, 0.022, seed=18)
    # 8 ankylosaurus: a star of short toes
    yield press(*round_foot((dot(0, -0.09, 0.150, 1.12, 1.0), dot(0, -0.10, 0.09, 1.2, 1)),
                            [((np.sin(np.radians(g)) * 0.07, -0.04 + np.cos(np.radians(g)) * 0.05), g, 0.175, 0.047, 0.040, 0, 0.012, 1) for g in (-62, -24, 12, 48)], 0.016), 1.0, 0.036, 0.026, seed=19)
    # 9 spinosaurus: four long flat toes with webbing between them
    h, c = press(*union([toe((0.0, -0.08), 2, 0.30, 0.044, 0.030, 0, 0.070, 3), toe((-0.03, -0.10), -25, 0.275, 0.042, 0.028, 3, 0.066, 3), toe((0.035, -0.10), 28, 0.265, 0.042, 0.028, -3, 0.066, 3),
                         toe((-0.05, -0.15), -58, 0.215, 0.036, 0.024, 6, 0.055, 2), (dot(0.0, -0.17, 0.068, 1.1, 1), dot(0, -0.18, 0.045))], 0.018), 0.95, 0.026, 0.020, seed=20)
    web = np.maximum(dot(-0.01, -0.06, 0.205, 1.1, 1.0), -(Y + 0.17)) + noise(6, 77) * 0.004
    w = np.clip(-web / 0.05, 0, 1)
    yield np.minimum(h, np.where(h < 0.05, -w * 0.30, h)), np.maximum(c, np.clip(-web / 0.03, 0, 1) * 0.75)
    # 10 tyrannosaurus: massive toes, deep heel
    yield press(*theropod(33, 0.265, 0.215, 0.088, 0.060, 0.062, 0.108, heel_y=-0.19, hallux=0.04), 1.15, 0.045, 0.032, seed=21)
    # 11 brachiosaurus: round hind foot, crescent of the front foot before it
    pes = round_foot((dot(0, -0.13, 0.165, 1.0, 1.12), dot(0, -0.14, 0.11)), [((x, 0.00), g, 0.075, 0.034, 0.018, 0, 0.026, 1) for x, g in ((-0.085, -28), (-0.025, -14), (0.035, 0))], 0.020)
    arc = [(np.sin(np.radians(g)) * 0.105, 0.20 + np.cos(np.radians(g)) * 0.100) for g in range(-105, 106, 15)]
    ring = chain(arc, [0.022 + 0.030 * np.sin(np.pi * i / (len(arc) - 1)) for i in range(len(arc))])
    yield press(np.minimum(pes[0], ring), np.minimum(pes[1], ring + 0.02), 1.05, 0.045, 0.030, seed=22)
    # 12 hunter's boot with lugs
    sole = smin(dot(0.008, 0.13, 0.098, 0.98, 1.72), dot(-0.004, -0.20, 0.078, 0.92, 1.35), 0.07)
    lugs = np.maximum(sole + 0.020, 0.0125 - np.abs(((Y + np.abs(X) * 0.55) * 17) % 1 - 0.5) / 17 - 0.004)
    yield press(np.maximum(sole, 0.016 - np.abs(Y + 0.085)), lugs, 0.75, 0.014, 0.013, seed=23)
    # 13 drag mark of a limping leg
    d = np.minimum(chain([(-0.05, 0.36), (-0.03, 0.05), (-0.055, -0.38)], [0.030, 0.022, 0.006]), chain([(0.05, 0.33), (0.045, 0.0), (0.02, -0.30)], [0.022, 0.016, 0.005]))
    yield press(d, d + 0.008, 0.8, 0.018, 0.018, seed=24)
    # 14 resting place: a pressed hollow with folded legs and a swept tail
    legs = np.minimum(dot(-0.16, -0.06, 0.075, 0.8, 1.6, 20), dot(0.19, -0.04, 0.075, 0.8, 1.6, -20))
    body = smin(smin(dot(0.02, 0.02, 0.23, 0.86, 1.30), legs, 0.05), chain([(0.02, -0.25), (0.05, -0.36), (0.12, -0.43)], [0.060, 0.040, 0.012]), 0.05)
    yield press(body, legs, 0.62, 0.085, 0.040, 0.20, seed=25)
    # 15 dug up ground
    d = np.minimum.reduce([dot(x, y, r, 1, s, g) for x, y, r, s, g in ((-0.12, 0.10, 0.09, 1.5, 20), (0.10, 0.02, 0.10, 1.3, -30), (-0.02, -0.15, 0.085, 1.4, 60), (0.15, -0.18, 0.05, 1, 0), (-0.20, -0.14, 0.045, 1, 0))])
    yield press(d, d + 0.03, 0.9, 0.05, 0.034, 0.28, seed=26)


def main():
    out = np.zeros((4 * CELL, 4 * CELL, 4), np.float32)
    for i, (h, cover) in enumerate(cells()):
        gy, gx = np.gradient(gaussian_filter(h, 1.0))
        n = np.dstack([-gx * 15.0, gy * 15.0, np.ones_like(h)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        edge = np.clip(np.minimum(0.5 - np.abs(X), 0.5 - np.abs(Y)) / 0.03, 0, 1)
        img = np.dstack([n[:, :, 0] * 0.5 + 0.5, n[:, :, 1] * 0.5 + 0.5, np.clip(-h, 0, 1), cover * edge]).reshape(CELL, SS, CELL, SS, 4).mean((1, 3))
        r, c = divmod(i, 4)
        out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = img
    path = os.path.join(ROOT, "assets/textures/weapons/tracks.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True)
    print("atlas", os.path.getsize(path) // 1024, "KB")
    if len(sys.argv) > 1:
        nx, ny = out[:, :, 0] * 2 - 1, out[:, :, 1] * 2 - 1
        light = np.clip(nx * -0.55 + ny * 0.5 + np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1)) * 0.67, 0, 1)
        soil = np.array([0.42, 0.33, 0.24])
        col = soil * (1 - 0.62 * out[:, :, 2:3]) * (0.35 + 0.95 * light[:, :, None])
        a = out[:, :, 3:4]
        Image.fromarray((np.clip(soil * 0.95 * (1 - a) + col * a, 0, 1) * 255).astype(np.uint8)).resize((900, 900), Image.LANCZOS).save(sys.argv[1])


main()
