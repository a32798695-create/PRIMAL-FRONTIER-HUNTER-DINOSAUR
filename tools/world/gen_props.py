#!/usr/bin/env python3
"""Every prop of the camps: gen_props.py [names...] -> .scratch/props/<name>_<lod>.npz and props.json (solids, circles for walkers, lights).
Fronts look along -Z. Sizes follow the camp people: work tops 0.92 m, seats 0.45 m, crates 0.46 x 0.34 x 0.34 m."""
import json
import os
import sys

import wnoise  # noqa: F401
import numpy as np

from plantmesh import SCRATCH
from propkit import Prop, WHITE

OUT = os.path.join(SCRATCH, "props")
OLIVE, SAND, RUST, DUSK = (0.50, 0.56, 0.34), (1.05, 0.98, 0.84), (0.72, 0.33, 0.20), (0.42, 0.42, 0.36)
DARK, PALE, RED, BRASS = (0.55, 0.5, 0.46), (1.35, 1.3, 1.2), (0.75, 0.30, 0.20), (1.5, 1.1, 0.55)
COAL = (0.10, 0.09, 0.085)
PROPS = {}


def prop(fn):
    PROPS[fn.__name__] = fn
    return fn


def guy(p, top, foot, r=0.007):
    """Rope from a tent to a peg in the ground."""
    p.pole(top, foot, r, r, 5, "rope", WHITE, False, bend=0.04)
    x, _y, z = foot
    p.pole((x * 1.0, 0.16, z), (x, -0.1, z), 0.016, 0.012, 5, "timber")


def sag_sheet(p, a, b, c, d, rows, cols, sag, tint, layer="canvas", wrinkle=0.012, belly=None, seed=0, wind=None):
    """Cloth between four corners (a b along the top, d c along the bottom) that hangs through by `sag` metres."""
    rows, cols = p.pick(rows, max(rows // 2, 2)), p.pick(cols, max(cols // 2, 2))
    u, v = np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1))
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d))
    g = (a * (1 - u)[..., None] + b * u[..., None]) * (1 - v)[..., None] + (d * (1 - u)[..., None] + c * u[..., None]) * v[..., None]
    k = np.sin(np.pi * u) * np.sin(np.pi * v)
    rng = np.random.default_rng(seed + 7)
    f = rng.uniform(2, 5, 4)
    w = wrinkle * (np.sin(u * f[0] * 6 + v * f[1] * 4) + 0.6 * np.sin(v * f[2] * 7 - u * f[3] * 3)) * (0.25 + 0.75 * k)
    n = np.cross(b - a, d - a)
    n = n / (np.linalg.norm(n) + 1e-9)
    way = np.array([0, -1.0, 0]) if belly is None else np.asarray(belly, float)
    g = g + way * (sag * k)[..., None] + n * w[..., None]
    p.sheet(g, layer, tint, wind=None if wind is None else wind * k)
    return g


# ------------------------------------------------------------------ tents
def house_tent(p, w, l, wall, ridge, tint, awning=0.0, flap=True, inner=True, seed=0):
    """Walls, ridge roof, open front with tied flaps. l runs along z, front at -l/2."""
    x, z = w / 2, l / 2
    for s in (-1, 1):
        sag_sheet(p, (0, ridge, -z), (0, ridge, z), (s * (x + 0.28), wall - 0.16, z), (s * (x + 0.28), wall - 0.16, -z), 6, 10, 0.11, tint, seed=seed + s + 1)
        sag_sheet(p, (s * x, wall, -z), (s * x, wall, z), (s * (x + 0.05), 0.0, z), (s * (x + 0.05), 0.0, -z), 4, 9, 0.07, tint, belly=(-s, 0, 0), seed=seed + 4 + s)
    # back wall with gable
    for s in (-1, 1):
        sag_sheet(p, (0, ridge, z), (s * x, wall, z), (s * x, 0, z + 0.04), (0, 0, z + 0.04), 5, 4, 0.05, tint, belly=(0, 0, -1), seed=seed + 8 + s)
        if flap:        # front flaps, rolled to the side
            sag_sheet(p, (0, ridge, -z), (s * x, wall, -z), (s * (x + 0.02), 0, -z), (s * x * 0.55, 0, -z - 0.15), 6, 4, 0.10, tint, belly=(s * 0.6, 0, -0.6), seed=seed + 12 + s)
            p.pole((s * x * 0.60, ridge * 0.42, -z - 0.13), (s * x * 0.98, ridge * 0.40, -z - 0.05), 0.012, None, 5, "rope", bend=0.03)
    p.pole((0, 0, -z), (0, ridge + 0.12, -z), 0.045, 0.040, 8)
    p.pole((0, 0, z), (0, ridge + 0.12, z), 0.045, 0.040, 8)
    p.pole((0, ridge - 0.04, -z - 0.15), (0, ridge - 0.04, z + 0.15), 0.040, 0.040, 8)
    for s in (-1, 1):
        for k, zz in enumerate(np.linspace(-z, z, 4 if l > 4 else 3)):
            p.pole((s * x, 0, zz), (s * x, wall + 0.02, zz), 0.030, 0.026, 6)
            guy(p, (s * (x + 0.26), wall - 0.13, zz), (s * (x + 1.15), 0, zz + 0.1 * (k - 1)))
    guy(p, (0, ridge + 0.05, z), (0, 0, z + 1.5))
    if awning:
        for s in (-1, 1):
            p.pole((s * (x * 0.96), 0, -z - awning), (s * (x * 0.96), wall + 0.30, -z - awning), 0.040, 0.034, 7)
            guy(p, (s * (x * 0.96), wall + 0.28, -z - awning), (s * (x + 0.9), 0, -z - awning - 0.9))
            sag_sheet(p, (0, ridge, -z), (s * (x + 0.1), wall + 0.05, -z), (s * (x + 0.02), wall + 0.28, -z - awning), (0, wall + 0.62, -z - awning), 5, 5, 0.10, tint, seed=seed + 20 + s)
        p.pole((0, 0, -z - awning), (0, wall + 0.66, -z - awning), 0.040, 0.034, 7)
    for s in (-1, 1):
        p.solid_box(s * x, wall / 2, 0, 0.16, wall, l)
        p.block_line(s * x, -z, s * x, z, 0.45)
    p.solid_box(0, wall / 2, z, w, wall, 0.16)
    p.block_line(-x, z, x, z, 0.45)


@prop
def tent_command(p):
    house_tent(p, 5.0, 6.6, 1.75, 3.1, SAND, awning=2.5, seed=3)
    p.sheet(np.stack([np.stack([np.linspace(-2.4, 2.4, 3), np.full(3, 0.02), np.full(3, z)], -1) for z in np.linspace(3.2, -3.2, 4)]), "planks", (0.9, 0.85, 0.8), both=False)
    with p.at(1.4, 0, 1.6, 90):
        bed(p)
    with p.at(-1.55, 0, 2.2, 180):
        cabinet(p)
    with p.at(0.1, 0, 0.5):
        folding_table(p, 1.5, 0.75)
        p.paper(0.9, 0.6, (0, 0), (0, 0.935, 0), 0.01, True, span=2)
        lamp(p, 0.55, 0.93, 0.18)
    with p.at(0.05, 0, 1.5, 170):
        stool(p)
    p.lights.append((0.0, 2.1, -3.9, "lamp"))


@prop
def tent_wall(p):
    house_tent(p, 3.6, 4.6, 1.5, 2.55, (0.95, 0.90, 0.76), seed=31)
    with p.at(-0.95, 0, 0.9, 0):
        bed(p)
    with p.at(0.95, 0, 0.9, 0):
        bed(p, (0.55, 0.62, 0.6))
    with p.at(0.0, 0, 1.75, 0):
        small_crate(p, 0.0, 0.0, 0.0)
        lamp(p, 0, 0.34, 0)
    p.lights.append((0.0, 1.7, 0.0, "lamp"))


@prop
def tent_ridge(p):
    w, l, h = 2.3, 3.0, 1.62
    x, z = w / 2, l / 2
    for s in (-1, 1):
        sag_sheet(p, (0, h, -z - 0.1), (0, h, z), (s * x, 0.06, z), (s * x, 0.06, -z - 0.1), 7, 9, 0.12, OLIVE, belly=(-s * 0.75, -0.6, 0), seed=40 + s)
        sag_sheet(p, (0, h, z), (s * x * 0.5, h * 0.5, z + 0.02), (s * x, 0.02, z + 0.03), (0, 0.0, z + 0.03), 4, 3, 0.05, OLIVE, belly=(0, 0, -1), seed=44 + s)
        sag_sheet(p, (0, h - 0.03, -z), (s * x * 0.55, h * 0.45, -z), (s * (x - 0.03), 0.02, -z), (s * x * 0.62, 0.0, -z - 0.20), 6, 3, 0.09, OLIVE, belly=(s * 0.8, 0, -0.5), seed=48 + s)
        for zz in (-z * 0.9, 0.05, z * 0.95):
            p.pole((s * (x + 0.02), 0.08, zz), (s * (x + 0.32), 0, zz), 0.006, None, 4, "rope", caps=False)
            p.pole((s * (x + 0.33), 0.12, zz), (s * (x + 0.31), -0.08, zz), 0.014, 0.010, 5)
    for zz in (-z, z):
        p.pole((0, 0, zz), (0, h + 0.10, zz), 0.030, 0.026, 7)
        guy(p, (0, h + 0.05, zz), (0.1, 0, zz + np.sign(zz) * 1.35))
    p.pole((0, h - 0.03, -z - 0.12), (0, h - 0.03, z + 0.1), 0.026, None, 7)
    bedroll(p, -0.45, 0.1)
    p.lump((0.5, 0.34, 0.34), "canvas", DUSK, (0.55, 0.15, 0.95), 0.06, 3.0, 6, 5, floor=-0.14)
    for s in (-1, 1):
        p.solid_box(s * x * 0.62, 0.42, 0, 0.5, 0.85, l)
        p.block_line(s * x * 0.7, -z, s * x * 0.7, z, 0.5)
    p.solid_box(0, 0.6, z, 1.6, 1.2, 0.14)


@prop
def tarp(p):
    w, l, h = 4.2, 3.4, 2.15
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.pole((sx * w / 2, 0, sz * l / 2), (sx * w / 2 * 0.97, h + 0.05, sz * l / 2 * 0.97), 0.040, 0.032, 7)
            guy(p, (sx * w / 2 * 0.97, h, sz * l / 2 * 0.97), (sx * (w / 2 + 0.95), 0, sz * (l / 2 + 0.55)))
    p.pole((-w / 2 - 0.05, h + 0.5, 0), (w / 2 + 0.05, h + 0.5, 0), 0.034, None, 7)
    for sx in (-1, 1):
        p.pole((sx * w / 2 * 0.98, 0, 0), (sx * w / 2 * 0.98, h + 0.55, 0), 0.042, 0.034, 7)
    for s in (-1, 1):
        sag_sheet(p, (-w / 2 - 0.1, h + 0.53, 0), (w / 2 + 0.1, h + 0.53, 0), (w / 2 + 0.08, h + 0.02, s * (l / 2 + 0.1)), (-w / 2 - 0.08, h + 0.02, s * (l / 2 + 0.1)), 6, 10, 0.15, OLIVE, seed=60 + s)
    for sx in (-1, 1):
        for sz in (-1, 0, 1):
            p.solid_round(sx * w / 2, sz * l / 2, 0.06, 0, 2.2)
            p.block(sx * w / 2, sz * l / 2, 0.16)


# ------------------------------------------------------------------ small things
def plank_legs(p, w, d, h, r=0.03):
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box((r * 2, h, r * 2), "timber", WHITE, (sx * (w / 2 - 0.07), h / 2, sz * (d / 2 - 0.07)), 0.006, 1)


def folding_table(p, w, d, h=0.92, tint=(1, 0.95, 0.9)):
    n = 4
    for i in range(n):
        p.box((w, 0.028, d / n - 0.006), "planks", tint, (0, h - 0.014, (i - (n - 1) / 2) * d / n), 0.005)
    for sx in (-1, 1):
        x = sx * (w / 2 - 0.16)
        p.pole((x, 0, -d / 2 + 0.06), (x, h - 0.05, d / 2 - 0.08), 0.019, None, 6)
        p.pole((x, 0, d / 2 - 0.06), (x, h - 0.05, -d / 2 + 0.08), 0.019, None, 6)
        p.box((0.045, 0.045, d * 0.92), "timber", WHITE, (x, h - 0.05, 0), 0.006)
    p.pole((-w / 2 + 0.16, h * 0.48, 0), (w / 2 - 0.16, h * 0.48, 0), 0.016, None, 6)
    p.solid_box(0, h / 2, 0, w, h, d)
    p.block_line(-w / 2 + d / 2, 0, w / 2 - d / 2, 0, d / 2)


def stool(p, tint=(0.62, 0.66, 0.42)):
    for s in (-1, 1):
        p.pole((s * 0.20, 0, -0.18), (-s * 0.20, 0.44, -0.16), 0.014, None, 6)
        p.pole((s * 0.20, 0, 0.18), (-s * 0.20, 0.44, 0.16), 0.014, None, 6)
        p.pole((s * 0.20, 0.44, -0.20), (s * 0.20, 0.44, 0.20), 0.015, None, 6)
    sag_sheet(p, (-0.20, 0.45, -0.18), (0.20, 0.45, -0.18), (0.20, 0.45, 0.18), (-0.20, 0.45, 0.18), 4, 4, 0.05, tint)


def bed(p, tint=(0.9, 0.55, 0.45)):
    """Camp bed along z, 1.95 m long."""
    for s in (-1, 1):
        p.pole((s * 0.34, 0.38, -0.97), (s * 0.34, 0.38, 0.97), 0.018, None, 6)
    for z in (-0.75, 0, 0.75):
        for s in (-1, 1):
            p.pole((s * 0.34, 0, z - 0.05), (-s * 0.34, 0.38, z + 0.05), 0.014, None, 5)
    sag_sheet(p, (-0.34, 0.39, -0.95), (0.34, 0.39, -0.95), (0.34, 0.39, 0.95), (-0.34, 0.39, 0.95), 5, 4, 0.05, OLIVE)
    p.lump((0.66, 0.12, 1.35), "blanket", tint, (0, 0.43, -0.22), 0.05, 4.0, 7, 3)
    p.lump((0.50, 0.13, 0.30), "canvas", PALE, (0, 0.46, 0.74), 0.05, 3.0, 6, 4)


def bedroll(p, x, z):
    p.lump((0.62, 0.07, 1.9), "blanket", WHITE, (x, 0.04, z), 0.03, 5.0, 7, 9)
    p.lump((0.5, 0.12, 0.26), "canvas", PALE, (x, 0.10, z + 0.78), 0.05, 3.0, 5, 10)


def cabinet(p):
    """Field desk with drawers."""
    p.box((0.9, 0.85, 0.42), "planks", (0.75, 0.62, 0.5), (0, 0.52, 0), 0.012)
    for i in range(3):
        for s in (-1, 1):
            p.box((0.40, 0.22, 0.02), "planks", (0.95, 0.78, 0.6), (s * 0.215, 0.24 + i * 0.26, -0.215), 0.006, 0)
            p.lathe([(0.0, -0.012), (0.014, -0.010), (0.014, 0.010), (0.0, 0.012)], 8, "steel", BRASS, (s * 0.215, 0.24 + i * 0.26, -0.235))
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box((0.05, 0.12, 0.05), "timber", WHITE, (sx * 0.4, 0.05, sz * 0.16), 0.006)
    p.solid_box(0, 0.48, 0, 0.9, 0.95, 0.42)


def lamp(p, x, y, z, glow=True):
    """Storm lantern, 0.3 m high, brass and glass."""
    with p.at(x, y, z):
        p.lathe([(0.0, 0.0), (0.075, 0.0), (0.078, 0.02), (0.075, 0.055), (0.045, 0.07)], 10, "steel", BRASS)
        p.lathe([(0.040, 0.07), (0.058, 0.10), (0.060, 0.14), (0.045, 0.19)], 10, "paper", (1.0, 0.72, 0.35), glow=0.9 if glow else 0.0)
        p.lathe([(0.050, 0.19), (0.062, 0.20), (0.040, 0.23), (0.030, 0.27), (0.0, 0.28)], 10, "steel", BRASS)
        for s in (-1, 1):
            p.pole((s * 0.070, 0.04, 0), (s * 0.066, 0.21, 0), 0.005, None, 4, "steel", BRASS, False)
        if not p.lod:
            a = np.linspace(0, np.pi, 8)
            p.tube(np.stack([np.cos(a) * 0.068, 0.21 + np.sin(a) * 0.11, a * 0], -1), 0.0035, 4, "steel", BRASS, False)


def small_crate(p, x, y, z, yaw=0.0, tint=WHITE, label=None, open_=False):
    """The crate that workers carry: 0.46 x 0.34 x 0.34 m."""
    with p.at(x, y, z, yaw):
        w, h, d, t = 0.46, 0.34, 0.34, 0.018
        for i in range(3):
            yy = h * (i + 0.5) / 3
            for s in (-1, 1):
                p.box((w - 0.01, h / 3 - 0.006, t), "planks", tint, (0, yy, s * (d / 2 - t / 2 - 0.008)), 0.004)
                p.box((t, h / 3 - 0.006, d - 0.05), "planks", tint, (s * (w / 2 - t / 2 - 0.008), yy, 0), 0.004)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p.box((0.045, h, 0.022), "planks", np.multiply(tint, 0.85), (sx * (w / 2 - 0.022), h / 2, sz * (d / 2 - 0.006)), 0.004, 1)
        if not open_:
            for i in range(3):
                p.box((w, 0.016, d / 3 - 0.005), "planks", np.multiply(tint, 1.05), (0, h - 0.006, (i - 1) * d / 3), 0.004)
        if label is not None:
            p.paper(0.20, 0.14, label, (0, h * 0.52, -d / 2 - 0.004), 0.0)


def big_crate(p, w=0.9, h=0.62, d=0.6, tint=WHITE, label=(0, 3), lid=True):
    n = 4
    for i in range(n):
        y = h * (i + 0.5) / n
        for s in (-1, 1):
            p.box((w - 0.02, h / n - 0.006, 0.022), "planks", tint, (0, y, s * (d / 2 - 0.02)), 0.004)
            p.box((0.022, h / n - 0.006, d - 0.05), "planks", tint, (s * (w / 2 - 0.02), y, 0), 0.004)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box((0.07, h, 0.026), "planks", np.multiply(tint, 0.82), (sx * (w / 2 - 0.035), h / 2, sz * (d / 2)), 0.005, 1)
    for sz in (-1, 1):
        with p.at(0, h / 2, sz * d / 2, 0, 0, 34 * sz):
            p.box((w * 0.86, 0.06, 0.022), "planks", np.multiply(tint, 0.82), (0, 0, 0), 0.004)
    if lid:
        for i in range(4):
            p.box((w + 0.02, 0.02, d / 4 - 0.005), "planks", np.multiply(tint, 1.05), (0, h + 0.008, (i - 1.5) * d / 4), 0.004)
    for s in (-1, 1):
        if not p.lod:
            a = np.linspace(-1, 1, 7)
            p.tube(np.stack([np.full(7, s * (w / 2 + 0.025)) + s * 0.03 * (1 - a ** 2), h * 0.66 - 0.09 * (1 - a ** 2), a * 0.10], -1), 0.011, 5, "rope", caps=False)
    if label:
        p.paper(0.34, 0.24, label, (w * 0.16, h * 0.5, -d / 2 - 0.018), 0.0)
    p.solid_box(0, h / 2, 0, w, h, d)
    p.block(0, 0, max(w, d) / 2)


@prop
def crate(p):
    big_crate(p, label=(0, 3))


@prop
def crate_open(p):
    big_crate(p, tint=(1.05, 1.0, 0.92), label=(2, 3), lid=False)
    p.sheet(np.stack([np.stack([np.linspace(-0.40, 0.40, 5), 0.50 + 0.04 * np.sin(np.linspace(0, 9, 5) + k), np.full(5, z)], -1) for k, z in enumerate(np.linspace(0.27, -0.27, 4))]), "thatch", (1.1, 1.05, 0.9), both=False)
    for i in range(3):
        with p.at(-0.24 + i * 0.24, 0.50, 0.02 * i, 10 * i, 80):
            p.lathe([(0.0, -0.13), (0.045, -0.13), (0.045, 0.05), (0.018, 0.09), (0.018, 0.15), (0.0, 0.15)], 9, "steel", (0.35, 0.6, 0.35))
    with p.at(0.68, 0.02, 0.1, 8, 0, 68):
        for i in range(4):
            p.box((0.92, 0.02, 0.14), "planks", WHITE, (0.3, 0, (i - 1.5) * 0.15), 0.004)


@prop
def crate_stack(p):
    r = p.r
    spots = [(-0.50, 0, 0.0), (0.0, 0, 0.02), (0.49, 0, -0.01), (-0.49, 0, 0.37), (0.01, 0, 0.38), (0.50, 0, 0.36), (-0.26, 0.345, 0.06), (0.24, 0.345, 0.03), (0.0, 0.345, 0.40), (-0.02, 0.69, 0.12)]
    for i, (x, y, z) in enumerate(spots):
        small_crate(p, x, y, z - 0.18, r.normal(0, 3.5), WHITE if i % 3 else (0.8, 0.85, 0.66), (i % 4, 3) if i % 2 == 0 else None)
    p.solid_box(0, 0.34, 0, 1.45, 0.68, 0.74)
    p.block(-0.4, 0, 0.42)
    p.block(0.4, 0, 0.42)


@prop
def barrel(p):
    p.lathe([(0.0, 0.03), (0.255, 0.03), (0.255, 0.0), (0.275, 0.0), (0.275, 0.0), (0.315, 0.24), (0.328, 0.44), (0.315, 0.66), (0.275, 0.90), (0.275, 0.90), (0.250, 0.90), (0.250, 0.865), (0.0, 0.868)], 18, "timber", (0.9, 0.78, 0.66), jitter=0.006)
    for y, r in ((0.07, 0.289), (0.25, 0.320), (0.64, 0.320), (0.83, 0.290)):
        p.lathe([(r, y - 0.022), (r + 0.006, y - 0.022), (r + 0.006, y - 0.022), (r + 0.006, y + 0.022), (r + 0.006, y + 0.022), (r, y + 0.022)], 18, "steel", (0.8, 0.75, 0.7))
    p.solid_round(0, 0, 0.32, 0, 0.9)
    p.block(0, 0, 0.33)


@prop
def sacks(p):
    for x, y, z, yaw, s in ((-0.36, 0.14, 0.05, 10, 1), (0.34, 0.14, 0.02, -14, 1), (0.02, 0.15, 0.42, 80, 0.95), (0.0, 0.40, 0.14, 25, 0.95)):
        p.lump((0.72 * s, 0.30 * s, 0.44 * s), "canvas", (0.95, 0.85, 0.66), (x, y, z), 0.05, 2.9, 7, int(70 + x * 9 + z * 31), floor=-0.13 if y < 0.2 else None, yaw=yaw)
        a = np.radians(yaw)
        p.lump((0.12, 0.10, 0.12), "canvas", (0.85, 0.75, 0.56), (x + 0.37 * np.cos(a) * s, y + 0.02, z - 0.37 * np.sin(a) * s), 0.2, 2.2, 5, 3)
    p.solid_box(0, 0.24, 0.15, 1.3, 0.48, 0.9)
    p.block(0, 0.15, 0.65)


@prop
def table_map(p):
    folding_table(p, 1.7, 0.85)
    p.paper(1.05, 0.70, (0, 0), (-0.16, 0.926, 0.0), 0.02, True, span=2)
    p.paper(0.26, 0.26, (0, 2), (0.58, 0.928, -0.16), 0.02, True)
    p.paper(0.24, 0.24, (2, 2), (0.66, 0.932, 0.10), 0.02, True)
    lamp(p, -0.72, 0.92, 0.28)
    for i, t in enumerate(((0.5, 0.25, 0.18), (0.30, 0.36, 0.30), (0.62, 0.5, 0.3))):
        with p.at(0.42, 0.94 + i * 0.036, 0.30, 8 * i - 6):
            p.box((0.24, 0.034, 0.17), "leather", t, (0, 0, 0), 0.004)
            p.box((0.225, 0.026, 0.172), "paper", (1, 0.95, 0.85), (-0.006, 0, 0), 0.0, uv_at=(0.1, 0.8))
    p.lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.018), (0.035, 0.024), (0.0, 0.024)], 12, "steel", BRASS, (0.30, 0.92, -0.28))
    p.lathe([(0.030, 0.0), (0.036, 0.0), (0.038, 0.085), (0.034, 0.085), (0.030, 0.01), (0.0, 0.01)], 10, "steel", (0.9, 0.9, 0.85), (-0.62, 0.92, -0.26))
    p.lights.append((-0.72, 1.1, 0.28, "lamp"))


@prop
def table_samples(p):
    folding_table(p, 1.8, 0.8)
    for i in range(9):
        x = -0.78 + i * 0.17
        p.lathe([(0.0, 0), (0.030, 0), (0.030, 0.10), (0.018, 0.12), (0.018, 0.14), (0.0, 0.14)], 8, "paper", [(0.55, 0.72, 0.6), (0.8, 0.66, 0.4), (0.5, 0.62, 0.72)][i % 3], (x, 0.92, 0.26 + 0.05 * (i % 2)))
    with p.at(0.34, 0.92, 0.02, -20):              # microscope
        p.box((0.16, 0.03, 0.20), "steel", DARK, (0, 0.015, 0), 0.006)
        p.pole((0, 0.03, 0.07), (0, 0.22, 0.05), 0.016, None, 7, "steel", BRASS)
        p.pole((0, 0.30, -0.03), (0, 0.13, -0.05), 0.017, 0.013, 8, "steel", BRASS)
        p.pole((0, 0.24, 0.05), (0, 0.24, -0.04), 0.015, None, 7, "steel", DARK)
        p.box((0.11, 0.008, 0.10), "steel", DARK, (0, 0.11, -0.04), 0.002)
    for i in range(3):
        p.lump((0.16, 0.05, 0.11), "bone", WHITE, (-0.62 + 0.20 * i, 0.94, -0.16), 0.16, 2.2, 6, 80 + i, floor=-0.02)
    p.paper(0.34, 0.34, (2, 2), (0.0, 0.926, -0.12), 0.02, True)
    p.paper(0.26, 0.26, (1, 2), (0.66, 0.926, -0.08), 0.02, True)
    for i in range(2):
        with p.at(-0.5 + i * 0.6, 0.12, 0.0):
            p.box((0.5, 0.05, 0.42), "planks", WHITE, (0, 0, 0))


@prop
def bone_table(p):
    folding_table(p, 1.5, 0.75, tint=(0.85, 0.78, 0.7))
    with p.at(0, 1.05, 0, 20):
        skull(p, 0.55)
    for i in range(4):
        p.pole((0.45 + i * 0.05, 0.945, -0.25), (0.52 + i * 0.04, 0.945, 0.2), 0.016, 0.011, 6, "bone")


def skull(p, s):
    """Small carnivore skull, snout towards -Z, length s."""
    p.lump((0.34 * s, 0.34 * s, 0.50 * s), "bone", WHITE, (0, 0.06 * s, 0.22 * s), 0.07, 2.3, 8, 11)
    p.lump((0.24 * s, 0.20 * s, 0.62 * s), "bone", WHITE, (0, 0.0, -0.18 * s), 0.05, 2.6, 8, 12)
    for a in (-1, 1):
        p.lump((0.05 * s, 0.13 * s, 0.15 * s), "bone", COAL, (a * 0.155 * s, 0.10 * s, 0.16 * s), 0.02, 2.0, 6, 13)
        p.lump((0.04 * s, 0.07 * s, 0.10 * s), "bone", COAL, (a * 0.105 * s, 0.05 * s, -0.08 * s), 0.02, 2.0, 5, 14)
        for i in range(p.pick(7, 3)):
            z = -0.44 * s + i * 0.075 * s * p.pick(1, 2)
            p.pole((a * 0.09 * s, -0.07 * s, z), (a * 0.092 * s, -0.16 * s, z + 0.02 * s), 0.016 * s, 0.002 * s, 5, "bone", PALE, False)


@prop
def workbench(p):
    for i in range(3):
        p.box((1.9, 0.07, 0.235), "planks", (0.95, 0.88, 0.8), (0, 0.885, (i - 1) * 0.24), 0.01)
    plank_legs(p, 1.8, 0.66, 0.86, 0.045)
    for z in (-0.26, 0.26):
        p.box((1.72, 0.10, 0.035), "timber", WHITE, (0, 0.76, z), 0.006)
    p.box((1.66, 0.03, 0.5), "planks", (0.8, 0.74, 0.68), (0, 0.22, 0), 0.006)
    with p.at(0.72, 0.92, -0.26):                     # vice
        p.box((0.16, 0.05, 0.14), "steel", DARK, (0, 0.025, 0), 0.01)
        p.box((0.14, 0.13, 0.05), "steel", DARK, (0, 0.11, 0.03), 0.01)
        p.box((0.14, 0.13, 0.05), "steel", DARK, (0, 0.11, -0.10), 0.01)
        p.pole((0, 0.07, -0.02), (0, 0.07, -0.24), 0.014, None, 6, "steel")
        p.pole((-0.09, 0.07, -0.23), (0.09, 0.07, -0.23), 0.008, None, 5, "steel")
    for i, (x, y) in enumerate(((-0.6, 0.24), (-0.25, 0.24), (0.2, 0.24))):
        p.box((0.26, 0.20, 0.30), "paint", [(1, 1, 1), (1.2, 0.5, 0.35), (0.8, 0.9, 1.0)][i], (x, y + 0.10, 0.02), 0.012)
    p.box((0.9, 0.035, 0.13), "planks", PALE, (-0.35, 0.938, 0.10), 0.004)
    p.lathe([(0.0, 0), (0.05, 0), (0.05, 0.12), (0.045, 0.12), (0.045, 0.01), (0, 0.01)], 10, "steel", (0.9, 0.8, 0.7), (-0.82, 0.92, 0.22))
    p.solid_box(0, 0.46, 0, 1.9, 0.92, 0.72)
    p.block_line(-0.6, 0, 0.6, 0, 0.42)


@prop
def sawhorse(p):
    for x in (-0.55, 0.55):
        for s in (-1, 1):
            p.pole((x - 0.02, 0, s * 0.30), (x, 0.78, -s * 0.05), 0.032, 0.030, 7)
        p.pole((x, 0.34, -0.19), (x, 0.34, 0.19), 0.022, None, 6)
    p.pole((-0.72, 0.68, 0), (0.72, 0.68, 0), 0.036, None, 8)
    p.pole((-1.0, 0.82, 0.01), (1.05, 0.83, -0.01), 0.098, 0.088, 11, "bark")
    p.lump((0.5, 0.05, 0.4), "thatch", (1.25, 1.1, 0.8), (0.55, 0.0, 0.1), 0.2, 2.2, 6, 21, floor=-0.02)
    p.solid_box(0, 0.45, 0, 1.9, 0.9, 0.5)
    p.block_line(-0.7, 0, 0.7, 0, 0.35)


@prop
def chopping_block(p):
    p.lathe([(0.30, -0.05), (0.285, 0.12), (0.27, 0.40), (0.27, 0.40), (0.0, 0.405)], 14, "bark", WHITE, jitter=0.03)
    p.lathe([(0.268, 0.401), (0.268, 0.401), (0.0, 0.408)], 14, "timber", (1.3, 1.15, 0.95))
    with p.at(0.05, 0.40, 0.02, 30, 0, 0):            # axe
        p.pole((0.0, 0.03, 0.02), (0.18, 0.55, 0.36), 0.016, 0.019, 7, "timber", PALE)
        p.box((0.030, 0.07, 0.20), "steel", WHITE, (0.0, 0.02, -0.02), 0.008, 2)
    r = p.r
    for i in range(7):
        a, d = r.uniform(0, 6.28), r.uniform(0.45, 0.85)
        with p.at(np.cos(a) * d, 0.05, np.sin(a) * d, r.uniform(0, 180), 0, r.uniform(-15, 15)):
            split_log(p, 0.36)
    p.solid_round(0, 0, 0.28, 0, 0.42)
    p.block(0, 0, 0.3)


def split_log(p, l, r0=0.085):
    """Quarter of a log, lying along x."""
    a = np.linspace(0, np.pi / 2, p.pick(4, 2))
    ring = [(0, 0)] + [(np.cos(t) * r0, np.sin(t) * r0) for t in a]
    for k in range(len(ring)):
        (y0, z0), (y1, z1) = ring[k], ring[(k + 1) % len(ring)]
        outer = 0 < k < len(ring) - 1
        g = np.array([[[-l / 2, y0, z0], [l / 2, y0, z0]], [[-l / 2, y1, z1], [l / 2, y1, z1]]]) - [0, 0.03, 0.03]
        uv = np.array([[[0, 0], [0, l]], [[0.08, 0], [0.08, l]]]) / 1.6 + p.r.random(2)
        p.sheet(g[::-1], "bark" if outer else "timber", WHITE if outer else (1.35, 1.15, 0.9), uv=uv[::-1], both=False, thick=0)
    for s in (-1, 1):
        pts = np.array([[s * l / 2, y, z] for y, z in ring]) - [0, 0.03, 0.03]
        idx = []
        for k in range(1, len(ring) - 1):
            idx += [0, k, k + 1] if s < 0 else [0, k + 1, k]
        p._add(pts, np.tile([s, 0, 0], (len(pts), 1)), np.tile([0, 0, 1], (len(pts), 1)), pts[:, [2, 1]] / 1.6 + 0.4, "timber", (1.45, 1.25, 1.0), idx)


@prop
def wood_pile(p):
    r = p.r
    w, rows = 2.5, 6
    for s in (-1, 1):
        for z in (-0.13, 0.13):
            p.pole((s * (w / 2 + 0.05), 0, z), (s * (w / 2 + 0.03), 1.05, z), 0.035, 0.030, 7)
    for i in range(rows):
        n = 14
        for j in range(n):
            x = (j + 0.5) / n * w - w / 2 + r.normal(0, 0.012)
            if i == rows - 1 and r.random() < 0.45:
                continue
            rr = 0.078 * r.uniform(0.85, 1.15)
            y = 0.085 + i * 0.152 + r.normal(0, 0.008)
            l = 0.46 + r.normal(0, 0.02)
            if r.random() < 0.5 and not p.lod:
                with p.at(x, y, 0, 90 + r.normal(0, 4), r.uniform(-180, 180) * 0, r.uniform(-4, 4)):
                    split_log(p, l, rr * 1.35)
            else:
                p.pole((x, y, -l / 2 + r.normal(0, 0.015)), (x + r.normal(0, 0.01), y, l / 2), rr, rr * 0.95, p.pick(8, 5), "bark")
    p.solid_box(0, 0.48, 0, w + 0.1, 0.96, 0.5)
    p.block_line(-w / 2, 0, w / 2, 0, 0.35)


@prop
def log_seat(p):
    def flat(th, _i):
        y = np.cos(th)          # first axis of the tube points up
        return np.where(y > 0.72, 0.72 / np.maximum(y, 1e-3), 1.0) * (1 + 0.03 * np.sin(3 * th + 1))
    l = 1.75
    x = np.linspace(-l / 2, l / 2, p.pick(7, 3))
    p.tube(np.stack([x, np.full(len(x), 0.262), 0.02 * np.sin(x * 3)], -1), 0.262 + 0.012 * np.cos(x * 4), p.pick(16, 9), "bark", shape=flat)
    g = np.stack([np.stack([np.linspace(-l / 2 + 0.01, l / 2 - 0.01, 3), np.full(3, 0.4535), np.full(3, z)], -1) for z in (0.17, 0.0, -0.17)])
    uv = np.stack([np.stack([np.full(3, k * 0.11), np.linspace(0, 1.1, 3)], -1) for k in range(3)])
    p.sheet(g, "timber", (1.25, 1.1, 0.95), uv=uv, both=False, thick=0)
    p.solid_box(0, 0.22, 0, l, 0.45, 0.44)
    p.block_line(-l / 2 + 0.25, 0, l / 2 - 0.25, 0, 0.27)


@prop
def campfire(p):
    r = p.r
    n = 13
    for i in range(n):
        a = i * 2 * np.pi / n + r.normal(0, 0.05)
        s = r.uniform(0.85, 1.25)
        p.lump((0.27 * s, 0.21 * s, 0.20 * s), "stone", (0.72, 0.70, 0.68) if i % 3 else (0.5, 0.47, 0.45), (np.cos(a) * 0.62, 0.06, np.sin(a) * 0.62), 0.14, 2.7, 6, 200 + i, floor=-0.10, yaw=-np.degrees(a) + 90)
    p.lump((1.06, 0.10, 1.06), "stone", (0.20, 0.19, 0.18), (0, 0.0, 0), 0.06, 2.2, 8, 31)
    for i in range(6):
        a = i * 2 * np.pi / 6 + 0.3
        p.pole((np.cos(a) * 0.42, 0.05, np.sin(a) * 0.42), (np.cos(a + 2.9) * 0.06, 0.42, np.sin(a + 2.9) * 0.06), 0.052, 0.036, 8, "bark", COAL)
    for i in range(9):
        a, d = r.uniform(0, 6.28), r.uniform(0.0, 0.34)
        p.lump((0.11, 0.07, 0.09), "stone", (1.0, 0.25, 0.06), (np.cos(a) * d, 0.07, np.sin(a) * d), 0.2, 2.2, 4, 220 + i)
    for i in range(3):                                # tripod with pot
        a = i * 2 * np.pi / 3 + 0.5
        p.pole((np.cos(a) * 0.95, 0, np.sin(a) * 0.95), (-np.cos(a) * 0.05, 1.62, -np.sin(a) * 0.05), 0.024, 0.018, 6)
    p.pole((0, 1.50, 0), (0, 0.98, 0), 0.006, None, 4, "steel", DARK, False)
    p.lathe([(0.0, 0.66), (0.10, 0.67), (0.155, 0.74), (0.16, 0.84), (0.145, 0.90), (0.165, 0.91), (0.165, 0.92), (0.14, 0.92), (0.14, 0.88), (0.0, 0.86)], 14, "steel", (0.22, 0.21, 0.2))
    p.lights.append((0, 0.6, 0, "fire"))
    p.solid_round(0, 0, 0.72, 0, 0.35)
    p.block(0, 0, 0.9)


@prop
def lantern_post(p):
    x = np.array([0, 0.02, -0.015, 0.03, 0.05])
    p.tube(np.stack([x, np.linspace(-0.3, 2.55, 5), x * 0.5], -1), np.linspace(0.055, 0.038, 5), p.pick(8, 5), "timber")
    p.pole((0.04, 2.38, 0.0), (0.02, 2.44, -0.46), 0.022, 0.016, 6)
    p.pole((0.03, 2.05, 0.0), (0.02, 2.40, -0.30), 0.016, 0.014, 5)
    p.pole((0.02, 2.44, -0.44), (0.02, 2.33, -0.44), 0.004, None, 4, "steel", DARK, False)
    lamp(p, 0.02, 2.02, -0.44)
    p.lights.append((0.02, 2.16, -0.44, "lamp"))
    p.solid_round(0, 0, 0.07, 0, 2.5)
    p.block(0, 0, 0.12)


@prop
def string_lights(p):
    """Stands in for a cable whose length is set by the camp: one metre along x, stretched by gen_places.py."""
    p.extra["stretch"] = True


@prop
def mission_board(p):
    for s in (-1, 1):
        p.pole((s * 1.02, -0.3, 0.02), (s * 1.0, 2.35, 0.0), 0.062, 0.052, 9)
    for i in range(6):
        p.box((1.96, 0.185, 0.03), "planks", (0.92, 0.85, 0.78), (0, 0.98 + i * 0.19, 0), 0.006)
    for y in (0.90, 2.06):
        p.box((2.06, 0.06, 0.05), "timber", WHITE, (0, y, -0.02), 0.008)
    with p.at(0, 2.40, 0):
        for s in (-1, 1):
            with p.at(0, 0, 0, 0, s * 34):
                p.box((2.5, 0.05, 0.52), "shingle", WHITE, (0, 0.0, s * 0.24), 0.01, 2)
        p.pole((-1.26, 0.02, 0), (1.26, 0.02, 0), 0.035, None, 7)
    r = p.r
    notes = [(-0.70, 1.72, (2, 0), 0.40), (-0.22, 1.66, (3, 0), 0.42), (0.28, 1.74, (2, 1), 0.38), (0.72, 1.60, (3, 1), 0.42), (-0.72, 1.24, (0, 2), 0.32), (-0.34, 1.18, (1, 2), 0.28), (0.04, 1.22, (2, 2), 0.34), (0.40, 1.16, (3, 2), 0.26), (0.76, 1.14, (0, 2), 0.28)]
    for x, y, sheet, s in notes:
        with p.at(x, y, -0.022, 0, 0, r.normal(0, 3.5)):
            p.paper(s, s, sheet, (0, 0, 0), 0.02)
            p.lump((0.014, 0.014, 0.010), "steel", BRASS, (0, s * 0.44, -0.008), 0, 2, 4)
    with p.at(0.0, 2.17, -0.05):
        p.box((0.9, 0.20, 0.03), "planks", (0.6, 0.48, 0.38), (0, 0, 0), 0.006)
        p.paper(0.8, 0.16, (3, 3), (0, 0, -0.018), 0.0)
    for s in (-1, 1):
        p.solid_round(s * 1.0, 0, 0.08, 0, 2.3)
    p.solid_box(0, 1.5, 0, 2.0, 1.2, 0.08)
    p.block_line(-0.95, 0, 0.95, 0, 0.3)


@prop
def trader_stall(p):
    w, d = 2.9, 1.9
    zf, zb = -0.55, 1.55
    for sx in (-1, 1):
        p.pole((sx * w / 2, 0, zf - 0.28), (sx * w / 2, 2.35, zf - 0.28), 0.048, 0.042, 8)
        p.pole((sx * w / 2, 0, zb), (sx * w / 2, 2.75, zb), 0.048, 0.042, 8)
        p.pole((sx * w / 2, 2.33, zf - 0.30), (sx * w / 2, 2.73, zb + 0.02), 0.034, None, 7)
    p.pole((-w / 2 - 0.1, 2.36, zf - 0.28), (w / 2 + 0.1, 2.36, zf - 0.28), 0.036, None, 7)
    p.pole((-w / 2 - 0.1, 2.74, zb), (w / 2 + 0.1, 2.74, zb), 0.036, None, 7)
    n = 8
    for i in range(n):                                # striped awning, every strip hangs through a little
        x0, x1 = -w / 2 - 0.2 + (w + 0.4) * i / n, -w / 2 - 0.2 + (w + 0.4) * (i + 1) / n
        t = RUST if i % 2 == 0 else (1.05, 0.98, 0.84)
        sag_sheet(p, (x0, 2.79, zb + 0.15), (x1, 2.79, zb + 0.15), (x1, 2.40, zf - 0.42), (x0, 2.40, zf - 0.42), 6, 1, 0.10, t, wrinkle=0.0)
        sag_sheet(p, (x0, 2.40, zf - 0.42), (x1, 2.40, zf - 0.42), (x1, 2.16 - 0.04 * (i % 2), zf - 0.46), (x0, 2.16 - 0.04 * (i % 2), zf - 0.46), 2, 1, 0.0, t, wrinkle=0.0, wind=0.5)
    for i in range(3):                                # counter
        p.box((w - 0.1, 0.045, 0.20), "planks", (1.0, 0.9, 0.8), (0, 0.945, zf + (i - 1) * 0.205), 0.008)
    for i in range(5):
        p.box((w - 0.2, 0.17, 0.025), "planks", (0.72, 0.62, 0.52), (0, 0.10 + i * 0.18, zf - 0.26), 0.006)
    for s in (-1, 0, 1):
        p.box((0.07, 0.92, 0.07), "timber", WHITE, (s * (w / 2 - 0.12), 0.46, zf - 0.20), 0.008)
        p.box((0.07, 0.92, 0.07), "timber", WHITE, (s * (w / 2 - 0.12), 0.46, zf + 0.24), 0.008)
    for y in (0.55, 1.05, 1.55):                      # shelves at the back
        p.box((w - 0.16, 0.03, 0.36), "planks", (0.85, 0.76, 0.66), (0, y, zb - 0.22), 0.005)
    for x in (-w / 2 + 0.1, 0, w / 2 - 0.1):
        p.box((0.05, 1.75, 0.05), "timber", WHITE, (x, 0.87, zb - 0.38), 0.006)
    r = p.r
    for y in (0.565, 1.065, 1.565):
        x = -w / 2 + 0.25
        while x < w / 2 - 0.25:
            k = r.integers(0, 4)
            if k == 0:
                s = r.uniform(0.20, 0.30)
                p.box((s, 0.20, 0.22), "planks", [(0.9, 0.8, 0.65), (0.7, 0.75, 0.55)][r.integers(2)], (x + s / 2, y + 0.10, zb - 0.22), 0.006)
                x += s + 0.05
            elif k == 1:
                p.lathe([(0, 0), (0.05, 0), (0.055, 0.02), (0.055, 0.13), (0.035, 0.16), (0.035, 0.18), (0, 0.18)], 9, "steel", [BRASS, (0.5, 0.7, 0.45), (0.9, 0.45, 0.3)][r.integers(3)], (x + 0.06, y, zb - 0.22))
                x += 0.16
            elif k == 2:
                p.lump((0.22, 0.13, 0.20), "leather", WHITE, (x + 0.11, y + 0.06, zb - 0.22), 0.08, 3, 5, floor=-0.06)
                x += 0.28
            else:
                p.box((0.16, 0.10, 0.24), "paint", [(1, 1, 1), (1.4, 0.6, 0.4)][r.integers(2)], (x + 0.08, y + 0.05, zb - 0.22), 0.006)
                x += 0.22
    lamp(p, -1.15, 0.97, zf + 0.05)
    with p.at(0.75, 0.985, zf, 82):                   # rifle on the counter
        p.pole((0, 0.03, -0.55), (0, 0.03, 0.12), 0.011, 0.014, 7, "steel", DARK)
        p.box((0.035, 0.05, 0.50), "timber", (0.62, 0.42, 0.28), (0, 0.012, 0.02), 0.012, 2)
        with p.at(0, 0.0, 0.40, 0, 10):
            p.box((0.038, 0.10, 0.34), "timber", (0.62, 0.42, 0.28), (0, 0.0, 0.0), 0.014, 2)
    p.paper(0.30, 0.30, (1, 2), (-0.35, 0.970, zf - 0.02), 0.02, True)
    with p.at(0.15, 0.97, zf + 0.04, 12):
        p.box((0.26, 0.05, 0.16), "leather", WHITE, (0, 0.025, 0), 0.01)
    p.lights.append((-1.15, 1.15, zf + 0.05, "lamp"))
    p.solid_box(0, 0.48, zf, w, 0.96, 0.62)
    p.solid_box(0, 0.9, zb - 0.2, w, 1.8, 0.4)
    p.block_line(-w / 2, zf, w / 2, zf, 0.42)
    p.block_line(-w / 2, zb - 0.2, w / 2, zb - 0.2, 0.35)


@prop
def fence(p):
    """One 3.1 m field of rough poles."""
    r = p.r
    p.pole((-1.5, -0.3, 0), (-1.48, 1.18, 0.02), 0.065, 0.055, 8, "bark")
    for y in (0.48, 0.92):
        q = np.linspace(-1.62, 1.62, 6)
        p.tube(np.stack([q, y + r.normal(0, 0.018, 6), 0.06 + r.normal(0, 0.014, 6)], -1), np.linspace(0.042, 0.034, 6), p.pick(7, 4), "bark")
    p.solid_box(0, 0.6, 0, 3.1, 1.2, 0.16)
    p.block_line(-1.5, 0, 1.5, 0, 0.22)


@prop
def flag_pole(p):
    p.pole((0, -0.3, 0), (0, 6.2, 0), 0.050, 0.032, 8)
    p.lathe([(0, 0), (0.05, 0.02), (0.055, 0.05), (0.0, 0.10)], 8, "steel", BRASS, (0, 6.2, 0))
    rows, cols = p.pick((5, 12), (2, 5))
    u, v = np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1))
    g = np.stack([0.04 + u * 1.55, 6.02 - v * 0.95 - 0.10 * u ** 2 + u * (v - 0.5) * 0.35, 0.06 * np.sin(u * 7)], -1)
    p.sheet(g, "canvas", RUST, wind=u)
    p.solid_round(0, 0, 0.06, 0, 6)
    p.block(0, 0, 0.15)


@prop
def rifle_rack(p):
    for s in (-1, 1):
        p.pole((s * 0.62, 0, 0.20), (s * 0.60, 1.25, 0.0), 0.034, 0.030, 7)
        p.pole((s * 0.62, 0, -0.22), (s * 0.60, 1.05, 0.0), 0.026, None, 6)
    for y, z in ((0.20, 0.05), (0.92, 0.0)):
        p.box((1.3, 0.07, 0.05), "timber", WHITE, (0, y, z), 0.008)
    for i in range(4):
        x = -0.42 + i * 0.28
        p.pole((x, 0.74, 0.02), (x, 1.36, -0.03), 0.010, 0.008, 6, "steel", DARK)
        p.box((0.035, 0.52, 0.05), "timber", (0.60, 0.40, 0.27), (x, 0.56, 0.02), 0.012, 1)
        p.box((0.032, 0.20, 0.10), "timber", (0.60, 0.40, 0.27), (x, 0.28, 0.05), 0.012, 1)
    p.solid_box(0, 0.6, 0, 1.3, 1.2, 0.4)
    p.block_line(-0.4, 0, 0.4, 0, 0.32)


@prop
def drying_rack(p):
    r = p.r
    for s in (-1, 1):
        for t in (-1, 1):
            p.pole((s * 1.15, 0, t * 0.55), (s * 1.12, 2.0, -t * 0.08), 0.036, 0.030, 7)
    for y, z in ((1.85, 0), (1.35, -0.26), (1.35, 0.26)):
        p.pole((-1.3, y, z), (1.3, y, z), 0.028, 0.025, 7)
    for i in range(9):
        x = -1.0 + i * 0.25
        l = r.uniform(0.35, 0.6)
        g = np.array([[[x - 0.055, 1.36, -0.28], [x + 0.055, 1.36, -0.28]], [[x - 0.06, 1.36 - l * 0.5, -0.30], [x + 0.05, 1.36 - l * 0.5, -0.29]], [[x - 0.035, 1.36 - l, -0.28], [x + 0.03, 1.36 - l, -0.28]]])
        p.sheet(g[::-1], "leather", (1.1, 0.45, 0.35), wind=np.array([[0.0, 0.0], [0.1, 0.1], [0.2, 0.2]])[::-1], thick=0.02)
    u, v = np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 1, 7))
    p.sheet(np.stack([-0.85 + u * 1.5, 1.88 - v * 1.15 + 0.05 * np.sin(u * 8), 0.05 + 0.05 * np.sin(u * 6 + v * 3)], -1)[::-1], "hide", WHITE, wind=(v * 0.15)[::-1])
    p.solid_box(0, 0.9, 0, 2.5, 1.8, 0.8)
    p.block_line(-1.1, 0, 1.1, 0, 0.5)


@prop
def bear_hide_frame(p):
    for s in (-1, 1):
        p.pole((s * 1.0, 0, 0.0), (s * 0.95, 2.3, 0.35), 0.042, 0.035, 7)
    for y, z in ((0.25, 0.04), (2.15, 0.33)):
        p.pole((-1.15, y, z), (1.15, y, z), 0.036, None, 7)
    p.pole((-0.5, 0, 1.25), (-0.1, 2.15, 0.36), 0.030, None, 6)
    a = np.linspace(0, 2 * np.pi, p.pick(26, 12))
    shape = 1 + 0.16 * np.cos(4 * a + 0.4) + 0.07 * np.cos(7 * a)
    rings = np.linspace(0, 1, p.pick(5, 3))
    g = []
    for q in rings:
        x, y = np.cos(a) * 0.72 * shape * q, 1.2 + np.sin(a) * 0.80 * shape * q
        g.append(np.stack([x, y, 0.04 + 0.335 * (y - 0.25) / 2.1 * 0.87 + 0.01], -1))
    uv = np.stack([np.stack([np.cos(a) * q, np.sin(a) * q], -1) * 0.45 + 0.5 for q in rings])
    p.sheet(np.array(g), "hide", (1.05, 0.95, 0.85), uv=uv)
    for k in range(0, len(a) - 1, p.pick(2, 4)):
        e = np.array(g[-1][k])
        d = np.array([np.cos(a[k]), np.sin(a[k]), 0])
        t = min(abs((1.0 - abs(e[0])) / (abs(d[0]) + 1e-3)), abs(((2.15 if d[1] > 0 else 0.25) - e[1]) / (d[1] + np.copysign(1e-3, d[1]))))
        f = e + d * t
        f[2] = 0.04 + 0.335 * (f[1] - 0.25) / 2.1 * 0.87
        p.pole(e, f, 0.006, None, 4, "rope", caps=False)
    p.solid_box(0, 1.1, 0.2, 2.1, 2.2, 0.35)
    p.block_line(-0.9, 0.1, 0.9, 0.1, 0.3)


@prop
def radio_table(p):
    folding_table(p, 1.1, 0.6)
    with p.at(0.05, 0.92, 0.05):
        p.box((0.52, 0.34, 0.26), "paint", (0.9, 0.95, 0.9), (0, 0.17, 0), 0.014)
        p.box((0.46, 0.28, 0.01), "steel", DARK, (0, 0.17, -0.135), 0.003)
        for x, y, s in ((-0.15, 0.24, 0.05), (0.0, 0.24, 0.05), (0.15, 0.24, 0.045), (-0.17, 0.10, 0.022), (-0.09, 0.10, 0.022), (0.0, 0.10, 0.022), (0.10, 0.10, 0.022), (0.17, 0.10, 0.022)):
            with p.at(x, y, -0.14, 0, 90):
                p.lathe([(0.0, 0.0), (s, 0.0), (s, 0.015), (s * 0.8, 0.02), (0.0, 0.02)], 10, "paper" if s > 0.04 else "steel", (1.2, 1.0, 0.7) if s > 0.04 else BRASS, glow=0.25 if s > 0.04 else 0.0)
    with p.at(-0.40, 0.92, -0.06, 15):
        p.lathe([(0.05, 0), (0.055, 0.0), (0.06, 0.03), (0.03, 0.05), (0.0, 0.05)], 9, "leather", DARK, (-0.07, 0, 0))
        p.lathe([(0.05, 0), (0.055, 0.0), (0.06, 0.03), (0.03, 0.05), (0.0, 0.05)], 9, "leather", DARK, (0.07, 0, 0.02))
    p.box((0.34, 0.26, 0.24), "paint", (0.6, 0.65, 0.6), (-0.2, 0.13, 0.05), 0.012)
    p.pole((0.1, 1.05, 0.18), (-0.2, 0.25, 0.10), 0.008, None, 5, "steel", COAL, False, bend=0.1)
    p.paper(0.22, 0.22, (1, 2), (0.42, 0.926, -0.12), 0.01, True)


@prop
def antenna(p):
    p.pole((0, -0.3, 0), (0, 4.2, 0), 0.045, 0.036, 8, "steel", (0.8, 0.8, 0.78))
    p.pole((0, 4.1, 0), (0, 8.0, 0), 0.026, 0.014, 7, "steel", (0.9, 0.9, 0.88))
    for y, l in ((7.7, 0.9), (6.9, 1.15), (6.1, 1.4)):
        p.pole((-l / 2, y, 0), (l / 2, y, 0), 0.008, None, 5, "steel", WHITE)
    for i in range(3):
        a = i * 2 * np.pi / 3
        for y in (4.1, 6.4):
            p.pole((0, y, 0), (np.cos(a) * 2.6, 0, np.sin(a) * 2.6), 0.005, None, 4, "steel", DARK, False, bend=0.08)
        p.pole((np.cos(a) * 2.6, 0.14, np.sin(a) * 2.6), (np.cos(a) * 2.6, -0.1, np.sin(a) * 2.6), 0.02, None, 5, "timber")
    p.solid_round(0, 0, 0.07, 0, 7)
    p.block(0, 0, 0.2)


@prop
def cot(p):
    bed(p)
    p.solid_box(0, 0.22, 0, 0.75, 0.45, 1.95)
    p.block_line(0, -0.6, 0, 0.6, 0.4)


def wheel(p, r0=0.55, spokes=12):
    """Spoked wheel in the x-y plane around its hub."""
    n = p.pick(20, 10)
    a = np.linspace(0, 2 * np.pi, n + 1)
    p.tube(np.stack([np.cos(a) * r0, np.sin(a) * r0, a * 0], -1), 0.034, p.pick(8, 5), "timber", (0.8, 0.68, 0.58), False)
    p.tube(np.stack([np.cos(a) * (r0 + 0.030), np.sin(a) * (r0 + 0.030), a * 0], -1), 0.018, 5, "steel", DARK, False)
    for i in range(p.pick(spokes, spokes // 2)):
        t = i * 2 * np.pi / p.pick(spokes, spokes // 2)
        p.pole((np.cos(t) * 0.05, np.sin(t) * 0.05, 0), (np.cos(t) * r0, np.sin(t) * r0, 0), 0.018, 0.015, 5, "timber", (0.85, 0.72, 0.6), False)
    with p.at(0, 0, 0, 0, 90):
        p.lathe([(0.0, -0.11), (0.05, -0.11), (0.085, -0.05), (0.085, 0.05), (0.05, 0.11), (0.0, 0.11)], 10, "timber", (0.7, 0.58, 0.48))


@prop
def cart_wheel(p):
    with p.at(0, 0.58, 0, 0, -14):
        wheel(p, 0.56)
    p.block(0, 0, 0.45)
    p.solid_box(0, 0.55, 0, 1.1, 1.1, 0.2)


@prop
def wagon(p):
    """Supply wagon with a canvas hood, 3 m long."""
    l, w, y = 3.0, 1.45, 0.78
    for i in range(6):
        p.box((w / 6 - 0.008, 0.04, l), "planks", (0.85, 0.76, 0.66), ((i - 2.5) * w / 6, y, 0), 0.006)
    for s in (-1, 1):
        for i in range(3):
            p.box((0.03, 0.155, l), "planks", (0.62, 0.66, 0.5), (s * (w / 2 + 0.015), y + 0.10 + i * 0.162, 0), 0.006)
        for z in (-l / 2 + 0.1, -0.5, 0.5, l / 2 - 0.1):
            p.box((0.05, 0.62, 0.07), "timber", WHITE, (s * (w / 2 + 0.05), y + 0.22, z), 0.008)
    for z in (-l / 2, l / 2):
        for i in range(2 if z < 0 else 3):
            p.box((w, 0.155, 0.03), "planks", (0.62, 0.66, 0.5), (0, y + 0.10 + i * 0.162, z), 0.006)
    for z, r0 in ((-1.05, 0.48), (1.0, 0.58)):
        p.box((w + 0.25, 0.09, 0.10), "timber", WHITE, (0, r0, z), 0.01)
        for s in (-1, 1):
            with p.at(s * (w / 2 + 0.20), r0, z, 90):
                wheel(p, r0)
    for s in (-1, 1):
        p.pole((s * 0.28, 0.48, -1.1), (s * 0.05, 0.36, -3.1), 0.035, 0.030, 7)
    hoops = np.linspace(-l / 2 + 0.05, l / 2 - 0.05, 5)
    a = np.linspace(0, np.pi, p.pick(12, 7))
    zs = np.linspace(-l / 2 - 0.12, l / 2 + 0.12, p.pick(13, 5))
    g = []
    for z in zs:
        d = np.min(np.abs(hoops - z))
        k = 1.0 - 0.05 * np.clip(d / 0.35, 0, 1) ** 1.5
        g.append(np.stack([np.cos(a) * (w / 2 + 0.07) * k, y + 0.52 + np.sin(a) * 0.95 * k, np.full(len(a), z)], -1))
    p.sheet(np.array(g), "canvas", SAND)
    for z in hoops[[0, -1]]:
        p.tube(np.stack([np.cos(a) * (w / 2 + 0.04), y + 0.50 + np.sin(a) * 0.92, np.full(len(a), z)], -1), 0.016, 5, "timber")
    with p.at(0, y, 0.5):
        big_crate(p, 0.8, 0.5, 0.55)
    small_crate(p, -0.3, y + 0.02, -0.8, 5)
    p.lump((0.55, 0.34, 0.42), "canvas", DUSK, (0.3, y + 0.17, -0.9), 0.06, 2.8, 6, 91)
    p.solids, p.blocks = [], []
    p.solid_box(0, 0.95, 0, w + 0.4, 1.9, l)
    p.block_line(0, -1.0, 0, 1.0, 0.95)


@prop
def watch_tower(p):
    h, a, b = 5.2, 1.75, 1.20
    c = {}
    for sx in (-1, 1):
        for sz in (-1, 1):
            f, t = np.array([sx * a, -0.3, sz * a]), np.array([sx * b, h + 2.35, sz * b])
            c[(sx, sz)] = (f, t)
            p.tube(f + (t - f) * np.linspace(0, 1, 4)[:, None], np.linspace(0.105, 0.070, 4), p.pick(9, 6), "timber")
            p.solid_round(sx * a * 0.95, sz * a * 0.95, 0.13, 0, 3.0)
            p.block(sx * a * 0.95, sz * a * 0.95, 0.25)

    def on(k, y):
        f, t = c[k]
        return f + (t - f) * ((y - f[1]) / (t[1] - f[1]))
    sides = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))]
    for i, (k, q) in enumerate(sides):
        for y0, y1 in ((0.5, 2.6), (2.7, 4.8)):
            if i == 0 and y0 < 1:
                continue
            p.pole(on(k, y0), on(q, y1), 0.042, 0.038, 7)
            p.pole(on(q, y0), on(k, y1), 0.040, 0.036, 7)
        for y in (2.65, h - 0.12):
            p.pole(on(k, y), on(q, y), 0.050, None, 7)
        for y in (h + 0.55, h + 1.02):
            if not (i == 0 and y < h + 2):
                p.pole(on(k, y), on(q, y), 0.034, None, 6)
        p.pole(on(k, h + 2.3), on(q, h + 2.3), 0.045, None, 7)
    for i in range(12):
        p.box((3.0, 0.045, 0.24), "planks", (0.9, 0.84, 0.76), (0, h, (i - 5.5) * 0.25), 0.006)
    top = h + 3.45
    for k in range(4):                                # shingle roof, four faces
        with p.at(0, 0, 0, k * 90):
            e = 1.85
            n = p.pick(5, 2)
            g = np.array([[[x * e * (1 - t), h + 2.22 + (top - h - 2.22) * t, -e * (1 - t)] for x in np.linspace(1, -1, n + 1)] for t in np.linspace(1, 0, n + 1)])
            uv = np.array([[[x * e * (1 - t) / 1.6, (1 - t) * 2.3 / 1.6] for x in np.linspace(1, -1, n + 1)] for t in np.linspace(1, 0, n + 1)])
            p.sheet(g, "shingle", WHITE, uv=uv, thick=0.05)
    for s in (-1, 1):                                 # ladder on the front
        p.pole((s * 0.24, 0, -a - 0.62), (s * 0.22, h + 0.95, -b - 0.22), 0.032, 0.030, 7)
    for i in range(15):
        t = (i + 0.7) / 17
        z = -a - 0.62 + (a + 0.62 - b - 0.22) * t
        p.pole((-0.26, t * (h + 0.95), z), (0.26, t * (h + 0.95), z), 0.019, None, 5)
    p.pole((0.9, h + 2.2, -0.9), (0.9, h + 1.95, -0.9), 0.004, None, 4, "steel", DARK, False)
    lamp(p, 0.9, h + 1.65, -0.9)
    small_crate(p, -0.8, h + 0.02, 0.8, 20)
    p.lights.append((0.9, h + 1.8, -0.9, "lamp"))
    p.solid_box(0, h, 0, 3.0, 0.1, 3.0)
    p.extra["lod_far"] = 420


@prop
def telescope(p):
    for i in range(3):
        a = i * 2 * np.pi / 3 + 0.5
        p.pole((np.cos(a) * 0.42, 0, np.sin(a) * 0.42), (0, 1.22, 0), 0.018, 0.014, 6)
    with p.at(0, 1.30, 0, 0, 6):
        with p.at(0, 0, 0, 0, -90):
            p.lathe([(0.0, -0.38), (0.022, -0.38), (0.022, -0.22), (0.030, -0.22), (0.030, 0.08), (0.038, 0.08), (0.038, 0.42), (0.046, 0.42), (0.046, 0.48), (0.0, 0.47)], 12, "steel", BRASS)
    p.lathe([(0.0, 1.20), (0.04, 1.20), (0.04, 1.28), (0.0, 1.28)], 8, "steel", DARK)
    p.block(0, 0, 0.4)
    p.solid_round(0, 0, 0.2, 0, 1.3)


@prop
def cairn(p):
    y = 0.0
    for i in range(7):
        s = 1.0 - i * 0.115
        p.lump((0.95 * s, 0.34 * s, 0.80 * s), "stone", (0.8, 0.8, 0.78), (p.r.normal(0, 0.03), y + 0.15 * s, p.r.normal(0, 0.03)), 0.10, 3.2, 7, 300 + i, yaw=p.r.uniform(0, 180))
        y += 0.265 * s
    p.solid_round(0, 0, 0.45, 0, 1.2)
    p.block(0, 0, 0.5)


@prop
def field_bag(p):
    """Open rucksack with a rolled blanket and a few things laid out in front of it."""
    p.lump((0.40, 0.42, 0.26), "canvas", OLIVE, (0, 0.17, 0.05), 0.07, 3.0, 8, 77, floor=-0.17)
    p.lump((0.36, 0.10, 0.28), "leather", WHITE, (0, 0.37, 0.03), 0.05, 2.8, 6, 78)
    for s in (-1, 1):
        p.lump((0.14, 0.17, 0.10), "canvas", OLIVE, (s * 0.12, 0.10, -0.11), 0.07, 3.0, 5, 79 + s)
        p.box((0.025, 0.30, 0.008), "leather", DARK, (s * 0.09, 0.27, -0.088), 0.002, 1)
    with p.at(0, 0.48, 0.05):
        p.pole((-0.27, 0, 0), (0.27, 0, 0), 0.075, None, 10, "blanket")
        for s in (-1, 1):
            p.pole((s * 0.13 - 0.01, 0, 0), (s * 0.13 + 0.01, 0, 0), 0.079, None, 10, "leather", DARK)
    p.sheet(np.array([[[x, 0.012, z] for x in (0.30, 0.0, -0.30)] for z in (-0.55, -0.35, -0.16)])[::-1], "canvas", DUSK, both=False)
    p.lathe([(0, 0), (0.035, 0), (0.035, 0.12), (0.018, 0.14), (0.018, 0.16), (0, 0.16)], 8, "steel", WHITE, (-0.18, 0.015, -0.30))
    p.box((0.16, 0.035, 0.11), "leather", (0.6, 0.35, 0.25), (0.14, 0.032, -0.36), 0.004)
    p.pole((-0.05, 0.03, -0.42), (0.02, 0.03, -0.24), 0.012, 0.010, 6, "timber", PALE)


def hull(p, l, w, h, tint, layer="planks"):
    """Canoe along z, both ends raised. Returns nothing."""
    n, m = p.pick(15, 7), p.pick(9, 5)
    g = []
    for t in np.linspace(-1, 1, n):
        k = (1 - abs(t) ** 2.4)
        ww, lift = w / 2 * max(k, 0.02) ** 0.62, 0.22 * abs(t) ** 2.6
        a = np.linspace(-1, 1, m)
        g.append(np.stack([np.sign(a) * np.abs(a) ** 0.62 * ww, lift + h * np.abs(a) ** 2.3 * (1 - 0.0 * k), np.full(m, t * l / 2)], -1))
    g = np.array(g)
    p.sheet(g, layer, tint, uv=np.stack(np.meshgrid(np.linspace(0, 0.55, m), np.linspace(0, l / 1.6, n)), -1)[..., ::-1], thick=0.03)
    for s in (0, -1):
        p.tube(g[:, s] + [0, 0.008, 0], 0.018, 5, "timber", (0.75, 0.6, 0.48))
    for z in (-l * 0.24, l * 0.22):
        k = (1 - abs(2 * z / l) ** 2.4) ** 0.62
        p.box((w * k * 0.97, 0.028, 0.17), "planks", WHITE, (0, h * 0.80, z), 0.006)


@prop
def canoe(p):
    with p.at(0, 0.03, 0, 0, 0, 7):
        hull(p, 4.3, 0.84, 0.34, (0.95, 0.62, 0.42))
        for s in (-1, 1):
            p.pole((s * 0.15, 0.30, -0.9), (s * 0.10, 0.30, 0.55), 0.016, None, 6)
            p.box((0.14, 0.018, 0.42), "timber", WHITE, (s * 0.16, 0.30, -1.08), 0.006, 2)
    p.solid_box(0, 0.2, 0, 0.8, 0.4, 4.1)
    p.block_line(0, -1.7, 0, 1.7, 0.5)


@prop
def dig_pit(p):
    """Excavation with a half freed skeleton, strings and pegs. 4 x 3 m."""
    w, d = 4.0, 3.0
    n, m = p.pick((17, 13), (9, 7))
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(1, -1, m))
    e = np.clip((1 - np.maximum(np.abs(u), np.abs(v))) * 5, 0, 1)
    y = 0.15 * (1 - e) ** 0.5 * (np.maximum(np.abs(u), np.abs(v)) < 0.999) - 0.02 * e + 0.02 * np.sin(u * 9) * np.cos(v * 7)
    p.sheet(np.stack([u * w / 2 * 1.12, y + 0.02, v * d / 2 * 1.12], -1), "stone", (0.66, 0.52, 0.40), both=False)
    r = p.r
    for i in range(17):                                # spine and ribs
        t = i / 16
        x, z = -1.35 + 2.5 * t, 0.45 * np.sin(t * 3.4) - 0.1
        s = 0.16 * (1.25 - abs(t - 0.45) * 1.4)
        p.lump((s, s * 0.9, s * 1.15), "bone", WHITE, (x, 0.05, z), 0.12, 2.4, 5, 400 + i)
        if 3 < i < 12 and i % p.pick(1, 2) == 0:
            for q in (-1, 1):
                a = np.linspace(0, 1, 6)
                L = 0.62 * (1 - abs(t - 0.45) * 1.5)
                p.tube(np.stack([x + 0.16 * a * L, 0.06 + 0.10 * np.sin(a * 2.6), z + q * a * L], -1), np.linspace(0.024, 0.010, 6), 6, "bone")
    with p.at(1.42, 0.13, -0.33, -75, 0, 12):
        skull(p, 0.62)
    for sx in (-1, 0, 1):
        for sz in (-1, 1):
            p.pole((sx * w / 2 * 1.06, -0.1, sz * d / 2 * 1.06), (sx * w / 2 * 1.06, 0.42, sz * d / 2 * 1.06), 0.014, None, 5)
    for sz in (-1, 1):
        p.pole((-w / 2 * 1.06, 0.36, sz * d / 2 * 1.06), (w / 2 * 1.06, 0.36, sz * d / 2 * 1.06), 0.003, None, 3, "rope", PALE, False)
    for sx in (-1, 0, 1):
        p.pole((sx * w / 2 * 1.06, 0.36, -d / 2 * 1.06), (sx * w / 2 * 1.06, 0.36, d / 2 * 1.06), 0.003, None, 3, "rope", PALE, False)
    with p.at(-1.9, 0, 1.75, 20):
        p.lathe([(0.0, 0.0), (0.13, 0.0), (0.16, 0.26), (0.15, 0.26), (0.12, 0.02), (0, 0.02)], 12, "steel", WHITE)
    p.lump((1.3, 0.55, 0.9), "stone", (0.62, 0.48, 0.36), (2.9, 0.05, 1.3), 0.10, 2.0, 9, 55, floor=-0.1)
    p.pole((2.6, 0.35, 1.2), (2.2, 1.35, 1.0), 0.017, None, 6)
    p.block_line(-1.2, 0, 1.2, 0, 1.2)
    p.block(2.9, 1.3, 0.6)


@prop
def fish_rack(p):
    for s in (-1, 1):
        for t in (-1, 1):
            p.pole((s * 0.9, 0, t * 0.42), (s * 0.88, 1.65, -t * 0.05), 0.032, 0.026, 7)
    for y in (1.58, 1.05):
        p.pole((-1.05, y, 0), (1.05, y, 0), 0.022, None, 6)
        for i in range(8):
            x = -0.84 + i * 0.24
            p.pole((x, y, 0), (x, y - 0.06, 0), 0.003, None, 3, "rope", caps=False)
            p.lump((0.065, 0.34, 0.028), "leather", (1.2, 1.15, 1.05), (x, y - 0.23, 0), 0.05, 2.0, 5, 500 + i)
            p.lump((0.08, 0.07, 0.014), "leather", (1.0, 0.95, 0.85), (x, y - 0.42, 0), 0.05, 1.6, 4, 510)
    p.solid_box(0, 0.8, 0, 1.9, 1.6, 0.5)
    p.block_line(-0.8, 0, 0.8, 0, 0.35)


@prop
def net_rack(p):
    for s in (-1, 1):
        p.pole((s * 1.5, -0.2, 0), (s * 1.48, 1.9, 0), 0.045, 0.038, 7)
    p.pole((-1.6, 1.85, 0), (1.6, 1.85, 0), 0.030, None, 7)
    n = p.pick(13, 6)
    for i in range(n):
        for s in (-1, 1):
            x0 = -1.35 + 2.7 * i / (n - 1)
            x1 = np.clip(x0 + s * 0.75, -1.42, 1.42)
            y1 = 1.83 - abs(x1 - x0) / 0.75 * 1.25
            p.pole((x0, 1.83, 0.03), (x1, y1, 0.10 + 0.05 * np.sin(i)), 0.006, None, 3, "rope", caps=False, bend=0.03)
    for i in range(5):
        p.lump((0.10, 0.10, 0.10), "timber", RUST, (-1.2 + i * 0.6, 0.60, 0.13), 0.05, 2, 5, 530 + i)
    p.solid_box(0, 0.9, 0, 3.0, 1.8, 0.2)
    p.block_line(-1.4, 0, 1.4, 0, 0.3)


def main():
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "props.json")
    info = json.load(open(path)) if os.path.exists(path) else {}
    from gen_buildings import PROPS as LARGE
    PROPS.update(LARGE)
    for name in sys.argv[1:] or PROPS:
        tri = []
        for lod in range(2):
            p = Prop(sum(map(ord, name)), lod)
            PROPS[name](p)
            if not p.m.v:
                break
            np.savez(os.path.join(OUT, "%s_%d.npz" % (name, lod)), **p.arrays())
            tri.append(p.m.triangles())
            if lod == 0:
                info[name] = dict(solids=p.solids, blocks=p.blocks, lights=p.lights, extra=p.extra)
        if tri:
            info[name]["triangles"] = tri
            print("  %-16s %d / %d" % (name, *tri), flush=True)
    json.dump(info, open(path, "w"))


if __name__ == "__main__":
    main()
