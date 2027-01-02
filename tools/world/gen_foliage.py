#!/usr/bin/env python3
"""Leaf, needle and frond cards for every plant: gen_foliage.py [layer names...] -> .scratch/foliage/<name>_{a,b}.png and cards.json
a = albedo sRGB + coverage, b = normal x, normal y, roughness, thinness (how much light shines through)."""
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image

from sprig import Sheet
from splat import hexes

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/foliage")
LAYERS = ["redwood", "spruce", "broadleaf", "willow", "acacia", "cypress", "araucaria", "fern", "cycad", "ginkgo", "shrub", "waterside"]
TWIG = hexes("#6a4c34", "#7a5a40", "#5a4430", "#806448")


def tone(rng, pal, j=0.10):
    c = pal[rng.integers(0, len(pal))]
    return np.clip(c * (1 + rng.normal(0, j)) * (1 + rng.normal(0, j * 0.35, 3)), 0.004, 0.9)


def along(x, w, yaw, length, sway, t):
    """Point and direction at share t of a stem that bends by `sway` radians."""
    a = yaw + sway * t
    r = length * t
    mid = yaw + sway * t * 0.5
    return x + math.cos(mid) * r, w + math.sin(mid) * r, a


def stem(s, x, w, yaw, length, sway, r0, r1, z0, z1, colour, parts=8):
    p = [along(x, w, yaw, length, sway, t) for t in np.linspace(0, 1, parts + 1)]
    for i in range(parts):
        a, b = i / parts, (i + 1) / parts
        s.rod(p[i][0], p[i][1], p[i + 1][0], p[i + 1][1], r0 + (r1 - r0) * a, r0 + (r1 - r0) * b, z0 + (z1 - z0) * a, z0 + (z1 - z0) * b, 0, colour)


def needles(s, x, w, yaw, length, sway, z, nl, nw, step, angle, pal, tip_pal, dens=1.0, droop=0.0, flat=True):
    """A twig with two rows of needles (flat) or needles all around."""
    r = s.rng
    n = max(int(length / step), 2)
    for i in range(n):
        t = (i + r.random() * 0.6) / n
        px, pw, a = along(x, w, yaw, length, sway, t)
        young = t ** 3
        for side in (-1, 1):
            if r.random() > dens:
                continue
            ll = nl * (0.62 + 0.55 * math.sin(math.pi * min(t * 0.9 + 0.12, 1.0))) * r.uniform(0.85, 1.12)
            c = tone(r, tip_pal if r.random() < young * 0.85 else pal)
            ang = angle * r.uniform(0.82, 1.15) * (1.0 - 0.35 * t)
            if not flat:
                ang = angle * r.uniform(0.15, 1.25)
            s.leaf(px, pw, a + side * ang, ll, nw, z + r.normal(0, nw * 0.6), r.normal(0.0, 0.25) - droop, 0, 0.2, 0, c, c * 1.15, 0.48, 0.55)


# ---------------------------------------------------------------- conifers
def redwood(s):
    pal = hexes("#3f5428", "#4a602e", "#364a22", "#546a34", "#3a4f2a")
    tip = hexes("#6f8a40", "#7c9648", "#647e3a")
    for k, (u0, seed) in enumerate(((0.0, 1), (0.5, 2))):
        s.card("branch%d" % k, (u0, 0, u0 + 0.5, 1), 1.15)
        r = s.rng
        H = s.height
        sway = [0.22, -0.25][k]
        stem(s, 0, 0, math.pi / 2 - sway * 0.5, H * 0.97, sway, 0.014, 0.003, 0.012, 0.0, TWIG[k])
        n = 34
        for i in range(n):
            t = 0.05 + 0.93 * (i + r.random() * 0.5) / n
            x, w, a = along(0, 0, math.pi / 2 - sway * 0.5, H * 0.97, sway, t)
            side = 1 if i % 2 else -1
            ln = 0.60 * (math.sin(math.pi * min(0.16 + t * 0.86, 1.0)) ** 0.75) * r.uniform(0.75, 1.1) + 0.05
            ya = a + side * r.uniform(0.85, 1.1) * (1 - 0.35 * t)
            z = r.uniform(-0.04, 0.03)
            sw = -side * r.uniform(0.1, 0.4)
            stem(s, x, w, ya, ln, sw, 0.0042, 0.0016, z, z - 0.02, tone(r, TWIG), 4)
            m = int(ln / 0.050)
            for j in range(m):
                tt = 0.10 + 0.88 * (j + r.random() * 0.4) / m
                xx, ww, aa = along(x, w, ya, ln, sw, tt)
                sd = 1 if j % 2 else -1
                l2 = 0.17 * (1.05 - tt * 0.75) * r.uniform(0.7, 1.15)
                yb = aa + sd * r.uniform(0.7, 0.95)
                needles(s, xx, ww, yb, l2, -sd * 0.25, z + r.uniform(-0.02, 0.016), 0.021, 0.0046, 0.0058, 1.0, pal, tip, 0.95, 0.1)
            needles(s, x, w, ya, ln, sw, z + 0.004, 0.021, 0.0046, 0.0066, 1.0, pal, tip, 0.9)


def spruce(s):
    pal = hexes("#33472a", "#3d5230", "#2c3f26", "#465c36", "#37492f")
    tip = hexes("#5f7a44", "#54703e", "#6b8449")
    for k, u0 in enumerate((0.0, 0.5)):
        s.card("branch%d" % k, (u0, 0, u0 + 0.5, 1), 1.05)
        r = s.rng
        H = s.height
        sway = [0.16, -0.2][k]
        stem(s, 0, 0, math.pi / 2 - sway * 0.5, H * 0.97, sway, 0.016, 0.004, 0.012, 0.0, TWIG[2])
        n = 30
        for i in range(n):
            t = 0.04 + 0.94 * (i + r.random() * 0.5) / n
            x, w, a = along(0, 0, math.pi / 2 - sway * 0.5, H * 0.97, sway, t)
            side = 1 if i % 2 else -1
            ln = 0.56 * (1.0 - t * 0.72) * r.uniform(0.78, 1.1) * min(t * 7 + 0.4, 1)
            ya = a + side * r.uniform(0.75, 0.98)
            z = r.uniform(-0.04, 0.03)
            sw = -side * r.uniform(0.15, 0.45)
            stem(s, x, w, ya, ln, sw, 0.005, 0.002, z, z - 0.03, tone(r, TWIG), 4)
            m = int(ln / 0.07)
            for j in range(m):
                tt = 0.12 + 0.85 * (j + r.random() * 0.4) / max(m, 1)
                xx, ww, aa = along(x, w, ya, ln, sw, tt)
                sd = 1 if j % 2 else -1
                needles(s, xx, ww, aa + sd * r.uniform(0.6, 0.85), 0.20 * (1.05 - tt * 0.7) * r.uniform(0.7, 1.1), -sd * 0.3, z + r.uniform(-0.02, 0.015), 0.022, 0.0038, 0.0044, 0.85, pal, tip, 1.0, 0.05, False)
            needles(s, x, w, ya, ln, sw, z + 0.004, 0.023, 0.0038, 0.0042, 0.85, pal, tip, 1.0, 0.0, False)
        needles(s, 0, H * 0.4, math.pi / 2 - sway * 0.1, H * 0.57, sway * 0.6, 0.014, 0.024, 0.0038, 0.0044, 0.8, pal, tip, 1.0, 0, False)


def cypress(s):
    pal = hexes("#6a7f3c", "#768b45", "#5d7234", "#82964e", "#67793a")
    tip = hexes("#93a757", "#9cae60")
    for k, (u0, u1) in enumerate(((0.0, 0.40), (0.40, 0.80))):
        s.card("branch%d" % k, (u0, 0, u1, 1), 0.92)
        r = s.rng
        H = s.height
        sway = [0.3, -0.26][k]
        stem(s, 0, 0, math.pi / 2 - sway * 0.5, H * 0.97, sway, 0.011, 0.003, 0.01, 0.0, TWIG[1])
        n = 30
        for i in range(n):
            t = 0.06 + 0.92 * (i + r.random() * 0.5) / n
            x, w, a = along(0, 0, math.pi / 2 - sway * 0.5, H * 0.97, sway, t)
            side = 1 if i % 2 else -1
            ln = 0.44 * (math.sin(math.pi * min(0.2 + t * 0.8, 1.0)) ** 0.7) * r.uniform(0.7, 1.15) + 0.05
            needles(s, x, w, a + side * r.uniform(0.7, 1.05), ln, -side * r.uniform(-0.1, 0.5), r.uniform(-0.03, 0.02), 0.026, 0.0038, 0.0052, 1.05, pal, tip, 0.95)
            for _ in range(2):
                tt = r.uniform(0.2, 0.8)
                xx, ww, aa = along(x, w, a + side * 0.9, ln, -side * 0.2, tt)
                needles(s, xx, ww, aa + r.choice((-1, 1)) * 0.7, ln * 0.45, 0.2, r.uniform(-0.03, 0.02), 0.024, 0.0038, 0.0054, 1.05, pal, tip, 0.9)
    # Spanish moss: hangs, so the card is attached at the lower edge and turned over by the mesh
    grey = hexes("#8f9a80", "#7d8870", "#9ea88e", "#6f7a62")
    s.card("moss", (0.80, 0, 1, 1), 0.5)
    r = s.rng
    H = s.height
    for i in range(210):
        x = r.normal(0, 0.085)
        ln = H * r.uniform(0.25, 0.97) * (1 - abs(x) * 2.2)
        yaw = math.pi / 2 + r.normal(0, 0.05)
        c = tone(r, grey)
        stem(s, x, 0, yaw, ln, r.normal(0, 0.22), 0.0030, 0.0012, r.uniform(-0.03, 0.03), 0, c, 9)
        for j in range(int(ln / 0.05)):
            xx, ww, aa = along(x, 0, yaw, ln, 0, r.random())
            s.leaf(xx, ww, aa + r.choice((-1, 1)) * r.uniform(0.3, 0.9), r.uniform(0.03, 0.07), 0.0032, r.uniform(-0.03, 0.03), 0, 0.3, 0, 0, tone(r, grey), None, 0.9, 0.6)


def araucaria(s):
    pal = hexes("#3c5630", "#46623a", "#334a2a", "#527042")
    tip = hexes("#6f9050", "#7c9a58")
    for k in range(4):
        u0 = k * 0.25
        s.card("rope%d" % k, (u0, 0, u0 + 0.25, 1), 0.34)
        r = s.rng
        H = s.height
        sway = r.uniform(-0.18, 0.18)
        yaw = math.pi / 2 - sway * 0.5
        stem(s, 0, 0, yaw, H * 0.96, sway, 0.022, 0.014, -0.02, -0.02, TWIG[0])
        n = 250
        for i in range(n):           # overlapping scale leaves, spiralled around the branch
            t = i / n
            x, w, a = along(0, 0, yaw, H * 0.94, sway, t)
            ph = i * 2.3999
            off = math.sin(ph)
            front = math.cos(ph)
            if front < -0.35:
                continue
            size = 0.062 * (1.0 - 0.35 * t ** 3) * r.uniform(0.9, 1.1)
            c = tone(r, tip if t > 0.86 and r.random() < 0.8 else pal)
            s.leaf(x + off * 0.020 * math.sin(a), w - off * 0.02 * math.cos(a), a - off * 1.0, size, 0.021, front * 0.025, 0.25 - 0.2 * front, 0.25, 0.35, 0, c, c * 1.2, 0.42, 0.3)


# ---------------------------------------------------------------- broad leaves
def leafy(s, width, count, ll, lw, kind, pal, tip, twigs=7, spread=1.0, rough=0.5, thick=1.0, shape=0.9, light=0.22):
    """A roundish tuft: twigs fan out from the foot, leaves sit along them and turn to the viewer."""
    r = s.rng
    H = s.height
    for i in range(twigs):
        a0 = math.pi / 2 + spread * (i / max(twigs - 1, 1) - 0.5) * 1.9 + r.normal(0, 0.08)
        ln = H * shape * r.uniform(0.72, 1.0) * (1.0 - 0.22 * abs(a0 - math.pi / 2))
        sw = r.normal(0, 0.3)
        z0 = r.uniform(-0.03, 0.05)
        stem(s, 0, 0, a0, ln, sw, 0.0055, 0.0018, z0 - 0.03, z0 - 0.02, tone(r, TWIG), 6)
        m = int(count / twigs)
        for j in range(m):
            t = 0.16 + 0.84 * (j + r.random()) / m
            x, w, a = along(0, 0, a0, ln, sw, t)
            sd = 1 if j % 2 else -1
            q = r.uniform(0.03, 0.10) * H * (1.2 - t)
            ya = a + sd * r.uniform(0.5, 1.25)
            x2, w2 = x + math.cos(ya) * q, w + math.sin(ya) * q
            s.rod(x, w, x2, w2, 0.0016, 0.0010, z0, z0 + 0.01, 0, tone(r, TWIG))
            size = r.uniform(0.72, 1.18)
            c1 = tone(r, tip if r.random() < light * (0.4 + t) else pal)
            c2 = tone(r, pal)
            s.leaf(x2, w2, ya + r.normal(0, 0.45), ll * size, lw * size * r.uniform(0.8, 1.1), z0 + r.uniform(-0.02, 0.05), r.normal(0, 0.35), r.normal(-0.15, 0.3), r.normal(0.1, 0.25), kind, c1, c2, rough + r.normal(0, 0.04), thick)


QUAD = ((0, 0, 0.5, 0.5), (0.5, 0, 1, 0.5), (0, 0.5, 0.5, 1), (0.5, 0.5, 1, 1))


def broadleaf(s):
    pal = hexes("#4b6130", "#56702f", "#405528", "#617a3a", "#4a5f35", "#6b7f3c")
    tip = hexes("#83963f", "#8f9a48", "#9a8c3e", "#768f42")
    for k, rect in enumerate(QUAD):
        s.card("tuft%d" % k, rect, 1.0)
        leafy(s, 1.0, 330, 0.118, 0.066, 2 if k < 2 else 1, pal, tip, 10, 1.0, 0.5, 1.0, 0.86)


def ginkgo(s):
    pal = hexes("#7f9a42", "#8ea64a", "#728c3a", "#9db052", "#869a3e")
    tip = hexes("#c0b648", "#cdb84e", "#b0b450")
    for k, rect in enumerate(QUAD):
        s.card("tuft%d" % k, rect, 0.9)
        leafy(s, 0.9, 240, 0.115, 0.105, 3, pal, tip, 9, 0.92, 0.5, 1.0, 0.86, 0.4)


def willow(s):
    pal = hexes("#6f8444", "#7d9150", "#627639", "#8a9c5a", "#748a4c")
    tip = hexes("#a3ad62", "#b0b46a")
    for k in range(4):
        u0 = k * 0.25
        s.card("strand%d" % k, (u0, 0, u0 + 0.25, 1), 0.52)
        r = s.rng
        H = s.height
        for i in range(5):
            x = r.normal(0, 0.045)
            ln = H * r.uniform(0.62, 0.97)
            yaw = math.pi / 2 + r.normal(0, 0.06) - x * 1.4
            sw = r.normal(0, 0.16)
            z = r.uniform(-0.03, 0.03)
            stem(s, x, 0, yaw, ln, sw, 0.0042, 0.0012, z, z, tone(r, hexes("#8a8048", "#7a6a3c")), 8)
            n = int(ln / 0.030)
            for j in range(n):
                t = (j + r.random() * 0.5) / n
                xx, ww, aa = along(x, 0, yaw, ln, sw, t)
                sd = 1 if j % 2 else -1
                c = tone(r, tip if r.random() < 0.15 + 0.3 * t else pal)
                s.leaf(xx, ww, aa + sd * r.uniform(0.22, 0.62), r.uniform(0.085, 0.13), 0.0155, z + r.uniform(-0.01, 0.02), r.normal(0, 0.15), 0, 0.2, 0, c, tone(r, pal), 0.5, 0.9)


def acacia(s):
    pal = hexes("#5f7036", "#6c7c3e", "#52632e", "#788546", "#667338")
    tip = hexes("#929650", "#a09a54")
    for k, rect in enumerate(QUAD):
        s.card("tuft%d" % k, rect, 1.3)
        r = s.rng
        H = s.height
        for i in range(9):
            a0 = math.pi / 2 + (i / 8 - 0.5) * 2.1 + r.normal(0, 0.08)
            ln = H * 0.88 * r.uniform(0.7, 1.0) * (1.0 - 0.18 * abs(a0 - math.pi / 2))
            sw = r.normal(0, 0.35)
            z0 = r.uniform(-0.04, 0.05)
            stem(s, 0, 0, a0, ln, sw, 0.007, 0.002, z0 - 0.02, z0 - 0.02, tone(r, TWIG), 6)
            m = 15
            for j in range(m):
                t = 0.15 + 0.85 * (j + r.random()) / m
                x, w, a = along(0, 0, a0, ln, sw, t)
                for q in range(3):            # a feathered leaf: two rows of tiny leaflets
                    ya = a + r.choice((-1, 1)) * r.uniform(0.4, 1.4)
                    needles(s, x, w, ya, r.uniform(0.10, 0.17), r.normal(0, 0.4), z0 + r.uniform(-0.03, 0.03), 0.021, 0.0085, 0.0092, 1.25, pal, tip, 0.95)


# ---------------------------------------------------------------- fronds
def pinnate(s, length, leaf_len, leaf_w, step, kind, pal, tip, rib, sway=0.0, angle=1.25, foot=0.08, belly=0.45, rough=0.5, thick=0.9, sag=0.25, tipcurl=0.0):
    """Fern or cycad frond: one rib and two rows of pinnae."""
    r = s.rng
    yaw = math.pi / 2 - sway * 0.5
    stem(s, 0, 0, yaw, length, sway, rib[0], rib[1], 0.012, 0.006, rib[2], 12)
    n = int(length * (1 - foot) / step)
    for i in range(n):
        t = foot + (1 - foot) * (i + 0.5) / n
        x, w, a = along(0, 0, yaw, length, sway, t)
        q = (t - foot) / (1 - foot)
        env = (min(q / belly, 1.0) ** 0.55) * (max(1.0 - max(q - belly, 0.0) / (1.0 - belly), 0.0) ** 0.75)
        env = max(env, 0.10)
        for sd in (-1, 1):
            ll = leaf_len * env * r.uniform(0.92, 1.06)
            c1 = tone(r, tip if r.random() < 0.12 + 0.5 * q ** 4 else pal, 0.07)
            s.leaf(x, w, a + sd * angle * (1.0 - 0.38 * q) * r.uniform(0.95, 1.05), ll, leaf_w * (0.45 + 0.55 * env), 0.004 + r.uniform(-0.004, 0.004) + 0.003 * (i % 2),
                   r.normal(-0.02, 0.06), -sag * r.uniform(0.6, 1.3), 0.25, kind, c1, tone(r, pal, 0.07), rough, thick)


def fern(s):
    pal = hexes("#44602c", "#4f6d33", "#3b5526", "#5b783b", "#4a6330")
    tip = hexes("#7f9a48", "#8aa252")
    r = s.rng
    s.card("sword", (0, 0, 0.25, 1), 0.27)
    pinnate(s, s.height * 0.98, 0.125, 0.026, 0.0215, 8, pal, tip, (0.0042, 0.0014, hexes("#7a6a3a")[0]), 0.06)
    s.card("tree_fern", (0.25, 0, 0.5, 1), 0.72)
    H = s.height
    yaw = math.pi / 2
    stem(s, 0, 0, yaw, H * 0.97, 0.05, 0.011, 0.003, 0.02, 0.01, hexes("#6a5a34")[0], 12)
    n = 44
    for i in range(n):
        t = 0.05 + 0.94 * (i + 0.5) / n
        x, w, a = along(0, 0, yaw, H * 0.97, 0.05, t)
        env = min(t / 0.35, 1.0) ** 0.6 * max(1 - max(t - 0.35, 0) / 0.65, 0.0) ** 0.8
        for sd in (-1, 1):
            ln = 0.36 * max(env, 0.08) * r.uniform(0.93, 1.05)
            ya = a + sd * 1.2 * (1 - 0.4 * t)
            sw = sd * 0.16
            z = r.uniform(-0.006, 0.006)
            stem(s, x, w, ya, ln, sw, 0.0026, 0.001, z + 0.004, z, hexes("#6a6a34")[0], 3)
            m = max(int(ln / 0.0155), 2)
            for j in range(m):
                tt = 0.05 + 0.95 * j / m
                xx, ww, aa = along(x, w, ya, ln, sw, tt)
                for s2 in (-1, 1):
                    s.leaf(xx, ww, aa + s2 * 1.15, 0.050 * (1.05 - 0.8 * tt) * (0.5 + 0.5 * env), 0.0135, z + 0.002 * (j % 2), 0, -0.3, 0.3, 8, tone(r, tip if r.random() < 0.15 else pal, 0.07), None, 0.5, 0.9)
    s.card("bracken", (0.5, 0, 1, 1), 0.95)
    H = s.height
    stem(s, 0, 0, yaw, H * 0.97, -0.06, 0.008, 0.002, 0.02, 0.01, hexes("#8a7a44")[0], 12)
    pal2 = hexes("#5d7532", "#6a823a", "#50682b", "#788c44")
    tip2 = hexes("#a0994a", "#a88a44", "#98a252")
    n = 13
    for i in range(n):
        t = 0.24 + 0.74 * (i / n) ** 0.85
        x, w, a = along(0, 0, yaw, H * 0.97, -0.06, t)
        env = (1.0 - (i / n)) ** 0.85
        for sd in (-1, 1):
            ln = 0.50 * max(env, 0.10) * r.uniform(0.92, 1.05)
            ya = a + sd * 1.12 * (1 - 0.3 * i / n)
            sw = sd * 0.18
            z = r.uniform(-0.012, 0.012)
            stem(s, x, w, ya, ln, sw, 0.0034, 0.0012, z + 0.006, z, hexes("#86803e")[0], 4)
            m = max(int(ln / 0.030), 3)
            for j in range(m):
                tt = 0.08 + 0.92 * j / m
                xx, ww, aa = along(x, w, ya, ln, sw, tt)
                for s2 in (-1, 1):
                    l3 = 0.145 * env * (1.03 - 0.86 * tt) + 0.012
                    yc = aa + s2 * 1.15
                    k3 = max(int(l3 / 0.0115), 2)
                    for q in range(k3):
                        x3, w3, a3 = along(xx, ww, yc, l3, 0, q / k3)
                        for s3 in (-1, 1):
                            s.leaf(x3, w3, a3 + s3 * 1.0, 0.021 * (1.1 - 0.7 * q / k3), 0.0098, z + 0.002 * (q % 2), 0, -0.2, 0.3, 1, tone(r, tip2 if r.random() < 0.10 else pal2, 0.08), None, 0.55, 0.9)


def cycad(s):
    pal = hexes("#3c5a30", "#476838", "#33502a", "#547442")
    tip = hexes("#73904a", "#809a52")
    s.card("frond0", (0, 0, 0.36, 1), 0.52)
    pinnate(s, s.height * 0.97, 0.25, 0.0175, 0.0185, 5, pal, tip, (0.009, 0.003, hexes("#7c7a3e")[0]), 0.05, 0.95, 0.10, 0.4, 0.38, 0.6, 0.12)
    s.card("frond1", (0.36, 0, 0.72, 1), 0.52)
    pinnate(s, s.height * 0.95, 0.245, 0.0185, 0.0195, 5, pal, tip, (0.009, 0.003, hexes("#86743e")[0]), -0.14, 1.05, 0.12, 0.45, 0.38, 0.6, 0.12)
    # big soft leaf (gunnera / arum like) for the forest floor and the swamp
    s.card("arum0", (0.72, 0, 1, 0.5), 0.40)
    r = s.rng
    g = hexes("#4c6a34", "#5a7a3c", "#42602e")
    H = s.height
    s.rod(0, 0, 0, H * 0.20, 0.008, 0.006, 0, 0, 0, hexes("#76863e")[0])
    s.leaf(0, H * 0.16, math.pi / 2, H * 0.82, 0.37, 0.01, 0, -0.05, 0.10, 6, tone(r, g, 0.05), tone(r, tip, 0.05), 0.36, 0.95)
    s.card("arum1", (0.72, 0.5, 1, 1), 0.40)
    s.rod(0, 0, 0.01, H * 0.22, 0.008, 0.006, 0, 0, 0.05, hexes("#76863e")[0])
    s.leaf(0.01, H * 0.16, math.pi / 2 + 0.07, H * 0.80, 0.34, 0.01, 0, -0.05, -0.10, 6, tone(r, g, 0.05), tone(r, g, 0.05), 0.36, 0.95)


# ---------------------------------------------------------------- undergrowth
def shrub(s):
    r = s.rng
    s.card("bush0", QUAD[0], 0.85)
    leafy(s, 0.85, 120, 0.105, 0.055, 1, hexes("#48602f", "#547037", "#3d5428", "#62803f"), hexes("#8a9a48", "#7c9246"), 8, 1.1, 0.45)
    s.card("bush1", QUAD[1], 0.85)
    leafy(s, 0.85, 90, 0.135, 0.058, 0, hexes("#44602f", "#507036", "#3a5428", "#5d7a40"), hexes("#82924a", "#93904a"), 7, 1.1, 0.4)
    s.card("berry", QUAD[2], 0.75)
    leafy(s, 0.75, 130, 0.070, 0.040, 1, hexes("#566c34", "#4a602c", "#64793c"), hexes("#a05a34", "#8f8a42", "#b0703a"), 8, 1.1, 0.5)
    red = hexes("#8a2018", "#a02a1c", "#6e1a20")
    for _ in range(34):
        a = r.uniform(0.35, 2.8)
        q = r.uniform(0.16, 0.62)
        x, w = math.cos(a) * q * 0.55, 0.04 + math.sin(a) * q
        for _k in range(r.integers(2, 5)):
            c = tone(r, red, 0.1)
            xx, ww = x + r.normal(0, 0.012), w + r.normal(0, 0.012)
            s.rod(xx, ww, xx + 0.001, ww + 0.001, 0.0085, 0.0085, 0.07, 0.07, 0, c, 0.25)
    # clover and low herbs seen from above
    s.card("clover", QUAD[3], 0.34)
    g = hexes("#4f7034", "#5c7f3e", "#44622c", "#6a8c48")
    for _ in range(150):
        a, q = r.uniform(0, 6.283), math.sqrt(r.random()) * 0.155
        x, w = math.cos(a) * q, 0.17 + math.sin(a) * q
        y0 = r.uniform(0, 6.283)
        sz = r.uniform(0.016, 0.026)
        z = r.uniform(-0.01, 0.02)
        for k in range(3):
            s.leaf(x, w, y0 + k * 2.094, sz, sz * 0.95, z, 0.1, 0, 0.2, 7, tone(r, g, 0.07), tone(r, g, 0.05) * 1.25, 0.55, 1.0)


def waterside(s):
    r = s.rng
    reed = hexes("#7a8a48", "#6c7e3e", "#8a9450", "#5e7034")
    dry = hexes("#b09a5c", "#a08a50", "#c0aa6a")
    s.card("horsetail", (0, 0, 0.125, 1), 0.20)
    H = s.height
    g = hexes("#56743a", "#4a6632", "#648244")
    for i in range(22):
        w0, w1 = H * 0.97 * i / 22, H * 0.97 * (i + 1) / 22
        rad = 0.0085 * (1 - 0.75 * i / 22)
        s.rod(0, w0, 0, w1, rad, rad * 0.95, 0.02, 0.02, 0, tone(r, g, 0.05), 0.6)
        s.rod(-rad, w1, rad, w1, 0.0022, 0.0022, 0.032, 0.032, 0, hexes("#3a3020")[0])
        if i < 2:
            continue
        ln = 0.090 * (1 - (i / 22) ** 2.2) * min(i / 5, 1)
        for k in range(15):
            a = math.pi * (k + 0.5) / 15 + r.normal(0, 0.05)
            d = math.cos(a)
            s.rod(0, w1, d * ln, w1 + ln * (0.42 + 0.18 * math.sin(a)), 0.0014, 0.0007, 0.02 + 0.02 * math.sin(a), 0, -0.10 * d, tone(r, g, 0.08), 0.6)
    s.card("blade0", (0.125, 0, 0.1875, 1), 0.05)
    H = s.height
    s.leaf(0, 0, math.pi / 2, H * 0.98, 0.030, 0, 0, 0, 0.5, 5, tone(r, reed, 0.05), tone(r, reed, 0.05), 0.5, 0.9)
    s.card("blade1", (0.1875, 0, 0.25, 1), 0.05)
    s.leaf(0, 0, math.pi / 2, H * 0.98, 0.030, 0, 0, 0, 0.5, 5, tone(r, dry, 0.05), tone(r, reed, 0.05), 0.6, 0.9)
    s.card("cattail", (0.25, 0, 0.3125, 1), 0.07)
    H = s.height
    s.rod(0, 0, 0, H * 0.96, 0.0045, 0.0022, 0, 0, 0, hexes("#86904c")[0])
    s.rod(0, H * 0.70, 0, H * 0.87, 0.0145, 0.0145, 0.0, 0.0, 0, hexes("#5a3a22")[0], 0.95)
    s.card("plume", (0.3125, 0, 0.4375, 1), 0.16)
    H = s.height
    s.rod(0, 0, 0.005, H * 0.74, 0.0035, 0.002, 0, 0, 0, hexes("#a89a5c")[0])
    for i in range(420):
        t = r.random() ** 0.8
        w = H * (0.62 + 0.33 * t)
        sd = r.choice((-1, 1))
        s.leaf(0.004, w, math.pi / 2 - sd * r.uniform(0.15, 0.75), 0.075 * (1.05 - 0.6 * t) * r.uniform(0.6, 1.1), 0.0032, r.uniform(-0.02, 0.02), 0, -0.2, 0, 0, tone(r, hexes("#c9b184", "#b79c70", "#d8c49a")), None, 0.9, 1.0)
    # grass tuft for cards: green and golden
    for name, rect, pal_, hh in (("tuft_green", (0.4375, 0.5, 0.71875, 1), hexes("#55702f", "#627d38", "#4a6229", "#708a42"), 0.62), ("tuft_gold", (0.71875, 0.5, 1, 1), hexes("#b79a54", "#c8ac66", "#a5894a", "#9c9450"), 0.8)):
        s.card(name, rect, 0.5 if hh < 0.7 else 0.62)
        for i in range(85):
            x = r.normal(0, 0.035)
            ln = s.height * r.uniform(0.45, 0.97)
            lean = r.normal(0, 0.26)
            n = 5
            p = [(x + lean * ln * 0.75 * (k / n) ** 2, ln * (k / n) * (1 - 0.14 * abs(lean) * k / n)) for k in range(n + 1)]
            c = tone(r, pal_)
            z = r.uniform(-0.03, 0.03)
            for k in range(n):
                wd = 0.0042 * (1 - (k / n) ** 1.6)
                s.rod(p[k][0], p[k][1], p[k + 1][0], p[k + 1][1], wd, 0.0042 * (1 - ((k + 1) / n) ** 1.6) + 0.0004, z, z, 0, c * (0.75 + 0.45 * k / n), 0.6)
    # small flowers from above
    sets = [("flower_white", (0.4375, 0, 0.625, 0.25), hexes("#e8e2cf", "#f2ecd8"), 9, 0.34), ("flower_yellow", (0.625, 0, 0.8125, 0.25), hexes("#d8a62a", "#e6b83a"), 6, 0.5), ("flower_violet", (0.8125, 0, 1, 0.25), hexes("#6a5aa0", "#8070b4", "#5a4a8a"), 5, 0.55)]
    for name, rect, pal_, petals, wd in sets:
        s.card(name, rect, 0.10)
        c0 = 0.05 * rect[3] / 0.25 * (rect[3] - rect[1]) / (rect[2] - rect[0])
        for ring in range(2):
            for k in range(petals):
                a = 6.283 * (k + ring * 0.5) / petals
                s.leaf(0, c0, a, 0.042 - 0.008 * ring, 0.042 * wd, 0.002 * ring, 0.15, -0.2, 0.15, 7, tone(r, pal_, 0.05), tone(r, pal_, 0.05), 0.6, 1.0)
        s.rod(-0.001, c0, 0.001, c0, 0.008, 0.008, 0.012, 0.012, 0, hexes("#b8862a")[0], 0.8)
    # stems with leaves that carry the flowers
    s.card("herb", (0.4375, 0.25, 0.71875, 0.5), 0.30)
    g2 = hexes("#587236", "#4c6430", "#678244")
    for i in range(9):
        a = math.pi / 2 + r.normal(0, 0.45)
        ln = s.height * r.uniform(0.6, 0.95)
        stem(s, 0, 0, a, ln, r.normal(0, 0.3), 0.0022, 0.0012, 0, 0, tone(r, g2), 4)
        for j in range(9):
            x, w, aa = along(0, 0, a, ln, 0, 0.1 + 0.85 * j / 9)
            s.leaf(x, w, aa + (1 if j % 2 else -1) * 0.8, 0.05 * (1.2 - j / 12), 0.014, r.uniform(-0.01, 0.02), 0, -0.2, 0.2, 0, tone(r, g2), None, 0.55, 1.0)
    s.card("ivy", (0.71875, 0.25, 1, 0.5), 0.34)
    g3 = hexes("#3e5a2c", "#4a6834", "#35502a", "#587640")
    for i in range(4):
        x0 = r.normal(0, 0.05)
        for j in range(20):
            t = j / 20
            s.leaf(x0 + 0.04 * math.sin(t * 9 + i) + r.normal(0, 0.012), 0.005 + t * s.height * 0.86, math.pi / 2 + r.normal(0, 1.1), r.uniform(0.035, 0.058), 0.045, r.uniform(-0.01, 0.02), 0, -0.1, 0.15, 6, tone(r, g3), tone(r, g3) * 1.2, 0.42, 0.8)


def main():
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "cards.json")
    cards = json.load(open(path)) if os.path.exists(path) else {}
    for n in sys.argv[1:] or LAYERS:
        t0 = time.time()
        s = Sheet(500 + LAYERS.index(n))
        globals()[n](s)
        a, b = s.finish()
        Image.fromarray(a).save(os.path.join(OUT, n + "_a.png"))
        Image.fromarray(b).save(os.path.join(OUT, n + "_b.png"))
        for c in s.cards.values():
            c["layer"] = LAYERS.index(n)
        cards[n] = s.cards
        print("  %-10s %5.1f s  cover %.2f" % (n, time.time() - t0, (a[..., 3] > 127).mean()), flush=True)
    json.dump(cards, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
