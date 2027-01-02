#!/usr/bin/env python3
"""Materials of everything that people built: gen_prop_tex.py [names...] -> .scratch/props_tex/<name>_{a,b}.png
One tile is 1.6 m (paper: an atlas of 4 x 4 sheets). x runs along boards and threads, except bark and timber where y does."""
import os
import sys
import time

import wnoise  # noqa: F401
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import gen_ground as G
import splat as S
from gen_bark import furrows, grade, st
from gen_ground import Kit
from splat import hexes
from wnoise import mix, smoothstep

LAYERS = ["canvas", "planks", "timber", "bark", "paint", "steel", "leather", "thatch", "stone", "relief", "bone", "paper", "hide", "blanket", "shingle", "rope"]
SIZE = 1.6


def stains(k, lo, hi, scale, seed, power=1.0):
    return smoothstep(lo, hi, k.cv.noise(scale, 4, seed)) * power


def canvas():
    k = Kit(SIZE, 301)
    cv = k.cv
    n = 190
    u, v = cv.U / SIZE * n, cv.V / SIZE * n
    weave = np.abs(np.sin(np.pi * u)) * (np.sin(np.pi * v) > 0) + np.abs(np.sin(np.pi * v)) * (np.sin(np.pi * v) <= 0)
    folds = 0.010 * cv.noise(0.55, 3, 2) + 0.006 * cv.ridges(0.4, 2, 3)
    creases = 0.0022 * (1 - np.exp(-np.abs(cv.noise(0.3, 3, 4)) * 28))
    cv.h += folds + creases + 0.00045 * weave
    c = mix(hexes("#b5a684")[0], hexes("#cdbf9c")[0], np.clip(0.5 + 1.1 * cv.noise(0.3, 4, 5), 0, 1)[..., None])
    c = mix(c, hexes("#8d7a58")[0], stains(k, 0.10, 0.42, 0.35, 6, 0.55)[..., None])
    c = mix(c, hexes("#6a5a40")[0], stains(k, 0.24, 0.5, 0.10, 7, 0.45)[..., None])
    c = c * (1 + 0.10 * (weave - 0.6) + 0.05 * cv.noise(0.006, 2, 8))[..., None]
    # seam every 0.8 m
    d = np.abs((cv.V / 0.8) % 1.0 - 0.5) * 0.8
    seam = smoothstep(0.018, 0.012, d)
    cv.h += 0.0015 * seam
    stitch = seam * smoothstep(0.002, 0.0008, np.abs(d - 0.009)) * (np.sin(cv.U / SIZE * 2 * np.pi * 160) > -0.2)
    c = mix(c * (1 - 0.10 * seam)[..., None], hexes("#5c5038")[0], (stitch * 0.7)[..., None])
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = 0.86
    k.finish("canvas", 0.02, 0.7, 0.35, strength=0.9)


def boards(k, rows, joints, seed, gap, grain=1.0, tone=("#4a3222", "#80583a"), worn="#9a7a58"):
    """Sawn boards along x: returns gap mask."""
    cv = k.cv
    r = np.random.default_rng(seed)
    row = np.floor(cv.V / SIZE * rows).astype(int) % rows
    fv = (cv.V / SIZE * rows) % 1.0
    cut = r.random(rows) * SIZE
    u = (cv.U - cut[row]) % SIZE
    wide = SIZE / joints
    col = np.floor(u / wide).astype(int) % joints
    fu = (u % wide)
    ids = row * joints + col
    edge = np.minimum(np.minimum(fv, 1 - fv) * SIZE / rows, np.minimum(fu, wide - fu))
    in_ = smoothstep(gap * 0.35, gap * 1.6, edge + 0.0015 * cv.noise(0.03, 3, seed + 1))
    off, tilt, shade, hue = r.normal(0, 0.0022, rows * joints), r.normal(0, 0.05, rows * joints), r.normal(0, 0.16, rows * joints), r.random(rows * joints)
    fib = np.roll(st(cv, 3, 120, 5, seed + 2, 0.6, 0.25 * st(cv, 3, 3, 3, seed + 3)).T, 0, 0).T
    rings = np.sin(2 * np.pi * (fib * 1.6 + hue[ids] * 7 + 9 * cv.V / SIZE))
    cv.h += in_ * 0.010 + in_ * (off[ids] + tilt[ids] * (fv - 0.5) * SIZE / rows * 0.4) + 0.0011 * fib * grain + 0.0005 * rings
    t = np.clip(0.45 + shade[ids] * 1.6 + 0.55 * fib + 0.10 * rings + 0.25 * cv.noise(0.25, 3, seed + 4), 0, 1)
    c = mix(hexes(tone[0])[0], hexes(tone[1])[0], t[..., None])
    c = mix(c, hexes(worn)[0], (stains(k, 0.05, 0.4, 0.3, seed + 5, 0.4) * in_)[..., None])
    c = mix(c, hexes("#1d1510")[0], ((1 - in_) * 0.85)[..., None])
    # nails near the ends of every board
    for side in (0.030, wide - 0.030):
        for fy in (0.25, 0.75):
            d = np.hypot(fu - side, (fv - fy) * SIZE / rows)
            head = smoothstep(0.0055, 0.0040, d)
            cv.h += head * 0.0012 - smoothstep(0.010, 0.005, d) * 0.0012
            c = mix(c, hexes("#2c2622")[0], (head * 0.9)[..., None])
            c = mix(c, hexes("#3a2a1e")[0], (smoothstep(0.05, 0.0, np.hypot((fu - side) * 0.35, (fv - fy) * SIZE / rows)) * 0.35)[..., None])
    return c


def planks():
    k = Kit(SIZE, 302)
    k.cv.c[:] = np.clip(boards(k, 9, 2, 31, 0.0035), 0.004, 0.9)
    k.cv.r[:] = np.clip(0.66 + 0.2 * k.cv.noise(0.2, 3, 9), 0.4, 0.95)
    k.finish("planks", 0.02, 1.0, 0.55, strength=1.0)


def timber():
    """Round poles and beams without bark: fibres and drying cracks along y."""
    k = Kit(SIZE, 303)
    cv = k.cv
    fib = st(cv, 120, 3, 5, 41, 0.6, 1.0 * st(cv, 4, 2, 3, 42))
    crack = furrows(cv, 9, 1, 43, 34.0, 0.5)
    cv.h += S.wrap_blur(0.0035 * fib + 0.010 * crack + 0.006 * cv.noise(0.4, 3, 44), 0.8)
    c = grade(k, 0.55 * fib + 0.45 * crack + 0.3 * cv.noise(0.3, 3, 45), "#4d3927", "#a5835c", "#77603f", 1.0)
    for _ in range(9):
        x, y = k.rng.random(2) * SIZE
        d = np.hypot(np.minimum(np.abs(cv.U - x), SIZE - np.abs(cv.U - x)) * 1.5, np.minimum(np.abs(cv.V - y), SIZE - np.abs(cv.V - y)))
        knot = smoothstep(0.028, 0.012, d)
        cv.h -= knot * 0.002
        c = mix(c, hexes("#3a2718")[0], (knot * 0.8)[..., None])
    cv.c[:] = np.clip(c * (1 + 0.28 * fib)[..., None], 0.004, 0.9)
    cv.r[:] = 0.8
    k.finish("timber", 0.025, 0.9, 0.5, strength=0.95)


def bark():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/bark/conifer_%s.png")
    os.makedirs(G.OUT, exist_ok=True)
    for s in "ab":
        Image.open(src % s).save(os.path.join(G.OUT, "bark_%s.png" % s))


def paint():
    """Sheet metal under olive paint; chips down to the steel. Alpha of this layer = bare metal."""
    k = Kit(SIZE, 305)
    cv = k.cv
    chips = smoothstep(0.30, 0.34, cv.noise(0.09, 5, 51, 0.62) + 0.20 * cv.noise(0.5, 2, 52))
    rust = smoothstep(0.16, 0.34, cv.noise(0.09, 5, 51, 0.62) + 0.20 * cv.noise(0.5, 2, 52))
    cv.h += 0.0035 * cv.noise(0.5, 3, 53) - 0.0006 * chips + 0.0003 * cv.noise(0.01, 3, 54)
    c = mix(hexes("#5b6140")[0], hexes("#737a54")[0], np.clip(0.5 + cv.noise(0.35, 4, 55), 0, 1)[..., None])
    c = mix(c, hexes("#8d8468")[0], stains(k, 0.1, 0.4, 0.25, 56, 0.5)[..., None])
    c = mix(c, hexes("#6e3d20")[0], (rust * 0.75)[..., None])
    c = mix(c, hexes("#7d776f")[0], chips[..., None])
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = np.clip(0.55 + 0.25 * rust - 0.15 * chips + 0.1 * cv.noise(0.1, 3, 57), 0.2, 0.95)
    k.strokes(260, 0.05, 0.0006, hexes("#9c9a8c", "#40402e"), bend=0.05, rough=0.5, settle=0.9, bury=0.9)
    k.finish("paint", 0.015, 0.8, 0.4, strength=0.9)


def steel():
    k = Kit(SIZE, 306)
    cv = k.cv
    cv.h += 0.002 * cv.noise(0.3, 3, 61) + 0.0007 * cv.noise(0.02, 4, 62)
    rust = smoothstep(0.08, 0.42, cv.noise(0.22, 5, 63, 0.6))
    c = mix(hexes("#6e6a64")[0], hexes("#8f8b84")[0], np.clip(0.5 + cv.noise(0.15, 4, 64), 0, 1)[..., None])
    cv.c[:] = np.clip(mix(c, hexes("#5f3a22")[0], (rust * 0.8)[..., None]), 0.004, 0.9)
    cv.r[:] = np.clip(0.36 + 0.45 * rust + 0.15 * cv.noise(0.06, 3, 65), 0.2, 0.95)
    k.strokes(500, 0.06, 0.0005, hexes("#a8a49c", "#4a4640"), bend=0.05, rough=0.35, settle=0.9, bury=0.9)
    k.finish("steel", 0.015, 0.8, 0.4, strength=0.9)


def leather():
    k = Kit(SIZE, 307)
    cv = k.cv
    w = (0.4 * cv.noise(0.05, 3, 71)).astype(np.float32)
    f, e = S.facets(cv.res, 150, 150, 72, w, w, 0.5)
    cv.h += 0.0008 * smoothstep(0, 0.25, e) + 0.004 * cv.noise(0.3, 3, 73) + 0.0012 * (1 - np.exp(-np.abs(cv.noise(0.16, 3, 74)) * 18))
    c = mix(hexes("#3e2416")[0], hexes("#7c4f30")[0], np.clip(0.5 + 1.1 * cv.noise(0.25, 4, 75) + 0.15 * smoothstep(0, 0.2, e), 0, 1)[..., None])
    cv.c[:] = np.clip(mix(c, hexes("#a07a54")[0], stains(k, 0.2, 0.5, 0.12, 76, 0.5)[..., None]), 0.004, 0.9)
    cv.r[:] = np.clip(0.55 + 0.2 * cv.noise(0.15, 3, 77), 0.3, 0.9)
    k.finish("leather", 0.012, 0.8, 0.4, strength=0.9)


def thatch():
    k = Kit(SIZE, 308)
    cv = k.cv
    cv.c[:] = hexes("#3d3020")[0]
    for row in range(8):
        y = (row + 0.5) * SIZE / 8
        band = smoothstep(0.13, 0.05, np.minimum(np.abs(cv.V - y), SIZE - np.abs(cv.V - y)))
        k.strokes(2600, 0.24, 0.0021, hexes("#a8905c", "#8f774a", "#bba46e", "#766038", "#9a8a5e", "#6a5a3c") * 0.9, mask=band, bend=0.10, arch=0.05, rough=0.85, settle=0.35, yaw=(1.5708, 0.09))
    k.finish("thatch", 0.03, 1.0, 0.6, strength=0.9)


def stone():
    """Cut blocks of the ruins: hammered faces, worn edges, lichen."""
    k = Kit(SIZE, 309)
    cv = k.cv
    rows, n = 4, 3
    r = np.random.default_rng(81)
    wob = 0.010 * cv.noise(0.2, 3, 82)
    row = np.floor((cv.V + wob) / SIZE * rows).astype(int) % rows
    fv = ((cv.V + wob) / SIZE * rows) % 1.0
    u = (cv.U + wob + np.array([0.0, 0.27, 0.11, 0.38])[row]) % SIZE
    col = np.floor(u / SIZE * n).astype(int) % n
    fu = (u / SIZE * n) % 1.0
    edge = np.minimum(np.minimum(fv, 1 - fv) * SIZE / rows, np.minimum(fu, 1 - fu) * SIZE / n)
    ids = row * n + col
    in_ = smoothstep(0.003, 0.030, edge + 0.010 * cv.noise(0.05, 4, 83))
    off = r.normal(0, 0.006, rows * n)
    cv.h += 0.034 * in_ + in_ * off[ids] + 0.006 * cv.noise(0.06, 5, 84, 0.6) + 0.008 * cv.noise(0.35, 3, 85) + 0.0015 * cv.noise(0.012, 3, 86)
    shade = r.normal(0, 0.10, rows * n)
    t = np.clip(0.5 + shade[ids] * 1.5 + 0.9 * cv.noise(0.16, 5, 87, 0.6), 0, 1)
    c = mix(hexes("#77705f")[0], hexes("#a9a08a")[0], t[..., None])
    c = mix(c, hexes("#8d7f63")[0], stains(k, 0.1, 0.4, 0.45, 88, 0.5)[..., None])
    c = mix(c, hexes("#9da081")[0], (stains(k, 0.16, 0.3, 0.16, 89, 0.55) * in_)[..., None])
    c = mix(c, hexes("#43463a")[0], stains(k, 0.18, 0.5, 0.3, 90, 0.45)[..., None])
    c = mix(c, hexes("#2e2c22")[0], ((1 - in_) * 0.75)[..., None])
    cv.c[:] = np.clip(c * (1 + 0.18 * cv.noise(0.012, 3, 91))[..., None], 0.004, 0.9)
    cv.r[:] = 0.88
    k.finish("stone", 0.05, 1.0, 0.55, strength=1.0)


def relief():
    """Carved band: spirals, steps and animals worn by rain."""
    k = Kit(SIZE, 310)
    cv = k.cv
    u, v = cv.U / SIZE, cv.V / SIZE
    cut = np.zeros_like(cv.h)
    line = lambda d, w: smoothstep(w, w * 0.45, np.abs(d))  # noqa: E731
    for b in range(4):                       # four friezes of 0.4 m
        fv = (v * 4 - b)
        m = (fv >= 0) & (fv < 1)
        y = fv - 0.5
        cut = np.where(m, np.maximum(cut, np.maximum(line(np.abs(y) - 0.44, 0.022), line(np.abs(y) - 0.38, 0.014))), cut)
        if b in (0, 2):
            x = (u * 8 + b * 0.25) % 1.0 - 0.5
            rad, ang = np.hypot(x, y * 1.15), np.arctan2(y, x)
            spiral = np.abs(((rad * 6.0 - ang / (2 * np.pi) * (1 if b == 0 else -1)) % 1.0) - 0.5) * 2
            cut = np.where(m & (rad < 0.34), np.maximum(cut, smoothstep(0.45, 0.75, spiral)), cut)
        elif b == 1:
            x = (u * 10) % 1.0
            steps = np.floor(np.abs(x - 0.5) * 2 * 4) / 4
            cut = np.where(m & (np.abs(y) < 0.34), np.maximum(cut, smoothstep(0.02, -0.02, y + 0.34 - 0.62 * (1 - steps))), cut)
        else:                                 # long-necked animals in a row
            x = (u * 4) % 1.0 - 0.5
            body = np.hypot(x / 0.20, (y + 0.02) / 0.15) < 1
            neck = (np.abs(x - 0.20 - 0.35 * (-(y + 0.02))) < 0.035) & (y < 0.02) & (y > -0.33)
            head = np.hypot((x - 0.345) / 0.07, (y + 0.31) / 0.038) < 1
            tail = (np.abs(y + 0.02 - 0.55 * np.abs(x + 0.15) ** 1.2) < 0.035 * (1 + (x + 0.2))) & (x < -0.1) & (x > -0.42)
            legs = ((np.abs(x + 0.11) < 0.028) | (np.abs(x - 0.10) < 0.028)) & (y > 0.05) & (y < 0.33)
            beast = ndimage.gaussian_filter((body | neck | head | tail | legs).astype(np.float32), 5)
            cut = np.where(m, np.maximum(cut, smoothstep(0.25, 0.75, beast)), cut)
    wear = smoothstep(-0.25, 0.3, cv.noise(0.3, 4, 92))
    z = -0.016 * S.wrap_blur(cut.astype(np.float32), 2.0) * (0.35 + 0.65 * wear)
    cv.h += z + 0.005 * cv.noise(0.08, 5, 93, 0.6) + 0.0015 * cv.noise(0.012, 3, 94) + 0.006 * cv.noise(0.4, 3, 95)
    t = np.clip(0.55 + 0.9 * cv.noise(0.16, 5, 96, 0.6), 0, 1)
    c = mix(hexes("#776f5d")[0], hexes("#ada48d")[0], t[..., None])
    c = mix(c, hexes("#6d4a34")[0], (S.wrap_blur(cut.astype(np.float32), 3.0) * 0.45 * (1 - wear * 0.5))[..., None])
    c = mix(c, hexes("#9da081")[0], stains(k, 0.16, 0.3, 0.16, 97, 0.5)[..., None])
    c = mix(c, hexes("#43463a")[0], stains(k, 0.2, 0.5, 0.3, 98, 0.4)[..., None])
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = 0.88
    k.finish("relief", 0.03, 1.0, 0.55, strength=1.0)


def bone():
    k = Kit(SIZE, 311)
    cv = k.cv
    fib = st(cv, 60, 4, 4, 101, 0.6, 0.8 * st(cv, 4, 2, 3, 102))
    crack = furrows(cv, 8, 2, 103, 40.0, 0.6)
    pits = smoothstep(0.25, 0.45, cv.noise(0.014, 3, 104))
    cv.h += 0.0012 * fib + 0.0035 * crack - 0.0012 * pits + 0.006 * cv.noise(0.25, 3, 105)
    c = mix(hexes("#8c7b5c")[0], hexes("#d2c6a8")[0], np.clip(0.55 + 0.5 * fib + 0.9 * cv.noise(0.22, 4, 106), 0, 1)[..., None])
    c = mix(c, hexes("#5f4f36")[0], np.clip((1 - crack) * 0.8 + 0.4 * pits + stains(k, 0.15, 0.45, 0.3, 107, 0.6), 0, 0.85)[..., None])
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = 0.72
    k.finish("bone", 0.02, 0.9, 0.5, strength=0.95)


def hide():
    k = Kit(SIZE, 313)
    cv = k.cv
    cv.h += 0.006 * cv.noise(0.35, 3, 111)
    cv.c[:] = hexes("#4a3424")[0]
    zone = smoothstep(-0.1, 0.25, cv.noise(0.4, 3, 112))
    k.strokes(60000, 0.028, 0.00075, hexes("#6a4a30", "#58402c", "#7c5a3c", "#48321f"), bend=0.35, arch=0.10, rough=0.75, settle=0.3, bury=0.0, yaw=(1.35, 0.25))
    k.strokes(26000, 0.026, 0.0007, hexes("#a8865c", "#bfa078", "#8c6c48"), mask=zone, bend=0.35, arch=0.10, rough=0.75, settle=0.4, bury=0.0, yaw=(1.35, 0.25))
    k.finish("hide", 0.012, 0.8, 0.45, strength=0.8)


def blanket():
    k = Kit(SIZE, 314)
    cv = k.cv
    n = 110
    u, v = cv.U / SIZE * n, cv.V / SIZE * n
    weave = np.abs(np.sin(np.pi * u + np.pi * np.floor(v) * 0.5)) * np.abs(np.sin(np.pi * v)) ** 0.5
    cv.h += 0.0011 * weave + 0.008 * cv.noise(0.4, 3, 121)
    y = (cv.V / SIZE * 4) % 1.0
    x = (cv.U / SIZE * 16) % 1.0
    zig = np.abs(x - 0.5) * 0.30
    c = np.broadcast_to(hexes("#7a3a26")[0], cv.c.shape).copy()
    for a, b, col in ((0.10, 0.20, "#c9b07c"), (0.26, 0.30, "#2f3b38"), (0.62, 0.66, "#2f3b38"), (0.72, 0.82, "#c9b07c")):
        c = mix(c, hexes(col)[0], ((y > a) & (y < b)).astype(np.float32)[..., None])
    c = mix(c, hexes("#3f5a50")[0], ((np.abs(y - 0.46 + zig - 0.07) < 0.045)).astype(np.float32)[..., None])
    c = mix(c, c * 0.55, stains(k, 0.15, 0.45, 0.3, 122, 0.6)[..., None])
    cv.c[:] = np.clip(c * (0.72 + 0.4 * weave)[..., None], 0.004, 0.9)
    cv.r[:] = 0.95
    k.finish("blanket", 0.012, 0.7, 0.35, strength=0.9)


def shingle():
    """Split wooden shingles in rows, y runs down the roof."""
    k = Kit(SIZE, 315)
    cv = k.cv
    rows, n = 8, 13
    r = np.random.default_rng(131)
    row = np.floor(cv.V / SIZE * rows).astype(int) % rows
    shift = r.random(rows)
    u = (cv.U / SIZE * n + shift[row]) % n
    col = np.floor(u).astype(int) % n
    ids = row * n + col
    end = r.normal(0, 0.05, rows * n)
    fv = (cv.V / SIZE * rows) % 1.0
    fu = u % 1.0
    low = smoothstep(0.02, 0.0, fv - 0.96 - end[ids])
    gap = smoothstep(0.02, 0.07, np.minimum(fu, 1 - fu))
    fib = st(cv, 130, 4, 4, 132, 0.6)
    cv.h += (0.016 * fv * low + 0.006 * r.normal(0, 1, rows * n)[ids] * 0.5) * gap + 0.0018 * fib
    t = np.clip(0.5 + r.normal(0, 0.2, rows * n)[ids] + 0.6 * fib, 0, 1)
    c = mix(hexes("#3f352b")[0], hexes("#84786a")[0], t[..., None])
    c = mix(c, hexes("#56602f")[0], (stains(k, 0.06, 0.3, 0.35, 133, 0.7) * (0.4 + 0.6 * (1 - fv)))[..., None])
    c = mix(c, hexes("#17120e")[0], (np.clip((1 - gap) + (1 - low), 0, 1) * 0.8)[..., None])
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = 0.9
    k.finish("shingle", 0.03, 1.0, 0.55, strength=1.0)


def rope():
    """Twisted rope, y along the rope: 16 strands side by side."""
    k = Kit(SIZE, 316)
    cv = k.cv
    u = cv.U / SIZE * 16
    f = u % 1.0 - 0.5
    twist = ((cv.V / SIZE * 32 + f * 1.1) % 1.0) - 0.5
    z = np.sqrt(np.clip(0.25 - f * f, 0, 1)) * 0.10 + 0.010 * np.sqrt(np.clip(0.25 - twist * twist, 0, 1))
    fib = st(cv, 200, 60, 3, 141, 0.6)
    cv.h += z * 0.5 + 0.001 * fib
    c = mix(hexes("#5a4930")[0], hexes("#b09a70")[0], np.clip(0.55 + 0.6 * fib + 0.9 * (0.3 - np.abs(twist)), 0, 1)[..., None])
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = 0.92
    k.finish("rope", 0.012, 0.9, 0.5, strength=0.7)


def paper():
    """4 x 4 sheets of 512 px: maps, notices, notes, labels, a page of sketches. Written by hand here, no fonts of others."""
    res = 2048
    rng = np.random.default_rng(151)
    img = Image.new("RGB", (res, res), (214, 196, 158))
    d = ImageDraw.Draw(img)
    q = res // 4
    ink, red, green, blue = (58, 42, 30), (146, 52, 36), (72, 92, 52), (62, 84, 104)

    def scribble(x0, y0, x1, lines, step, col=ink, w=3):
        y = y0
        for _ in range(lines):
            x = x0
            while x < x1 - 20:
                n = int(rng.integers(14, 52))
                pts = [(x + t, y + rng.normal(0, 3.2)) for t in range(0, min(n, int(x1 - x)), 5)]
                if len(pts) > 1:
                    d.line(pts, fill=col, width=w)
                x += n + 12
            y += step

    def beast(cx, cy, s, kind, col=ink):
        body = [(-1.0, 0.0), (-0.55, -0.18), (-0.15, -0.34), (0.25, -0.30), (0.52, -0.16)]
        if kind == 0:      # long neck
            body += [(0.75, -0.55), (0.90, -0.86), (1.10, -0.84), (1.08, -0.74), (0.96, -0.72), (0.82, -0.30), (0.62, 0.10)]
        elif kind == 1:    # two legs, big head
            body += [(0.70, -0.42), (0.95, -0.52), (1.22, -0.40), (1.20, -0.28), (0.96, -0.24), (0.74, -0.10), (0.50, 0.12)]
        else:              # three horns
            body += [(0.62, -0.44), (0.80, -0.30), (1.00, -0.52), (0.96, -0.24), (1.20, -0.30), (1.12, -0.02), (0.90, 0.10), (0.60, 0.14)]
        body += [(0.42, 0.14), (0.42, 0.56), (0.30, 0.56), (0.24, 0.18), (-0.10, 0.16), (-0.14, 0.56), (-0.26, 0.56), (-0.32, 0.10), (-0.60, 0.04)]
        d.polygon([(cx + x * s, cy + y * s) for x, y in body], fill=col)

    def sheet(i, base):
        x, y = (i % 4) * q, (i // 4) * q
        d.rectangle([x, y, x + q - 1, y + q - 1], fill=base)
        return x, y
    # 0..3: one big map over 2 x 2 cells on the left
    x, y = 0, 0
    d.rectangle([0, 0, 2 * q - 1, 2 * q - 1], fill=(219, 203, 165))
    n = 2 * q
    hmap = ndimage.gaussian_filter(rng.random((n, n)), 60)
    hmap = (hmap - hmap.min()) / np.ptp(hmap)
    a = np.asarray(img).copy()
    part = a[:n, :n].astype(np.float32)
    gy, gx = np.gradient(hmap)
    part *= np.clip(1 + (gx - gy) * 45, 0.72, 1.14)[..., None]
    for lv in np.linspace(0.1, 0.9, 13):
        g = np.abs(hmap - lv) / (np.hypot(gx, gy) + 1e-6)
        part = mix(part, np.array([120, 92, 60], np.float32), (smoothstep(1.6, 0.6, g) * 0.6)[..., None])
    part = mix(part, np.array([126, 148, 150], np.float32), (smoothstep(0.24, 0.20, hmap) * 0.8)[..., None])
    a[:n, :n] = np.clip(part, 0, 255)
    img.paste(Image.fromarray(a[:n, :n]), (0, 0))
    for k in range(5):
        p = [(rng.uniform(60, n - 60), rng.uniform(60, n - 60)) for _ in range(4)]
        d.line(p, fill=red if k < 2 else ink, width=5 if k < 2 else 3, joint="curve")
        cx, cy = p[-1]
        d.line([(cx - 16, cy - 16), (cx + 16, cy + 16)], fill=red, width=7)
        d.line([(cx - 16, cy + 16), (cx + 16, cy - 16)], fill=red, width=7)
    d.rectangle([18, 18, n - 19, n - 19], outline=ink, width=5)
    for i, (kind, col) in enumerate(((1, red), (2, ink), (0, green), (1, ink))):      # notices
        x, y = sheet([2, 3, 6, 7][i], [(226, 210, 172), (207, 190, 150), (221, 206, 172), (230, 216, 184)][i])
        d.rectangle([x + 26, y + 26, x + q - 27, y + 96], fill=col)
        scribble(x + 54, y + 62, x + q - 60, 1, 30, (232, 220, 190), 7)
        beast(x + q * 0.47, y + 235, 130, kind, ink)
        scribble(x + 50, y + 350, x + q - 50, 4, 32)
        d.ellipse([x + q - 130, y + q - 120, x + q - 50, y + q - 40], outline=red, width=7)
    for i in range(8, 12):                    # notebooks and letters
        x, y = sheet(i, [(236, 226, 200), (224, 212, 180), (232, 222, 196), (216, 202, 168)][i - 8])
        scribble(x + 40, y + 50, x + q - 40, 13 if i != 10 else 5, 33)
        if i == 10:
            beast(x + 250, y + 360, 120, 2, (96, 78, 58))
    for i in range(12, 16):                   # crate labels, signs
        x, y = sheet(i, [(150, 112, 70), (120, 128, 92), (196, 176, 130), (92, 74, 54)][i - 12])
        c = [(60, 40, 24), (226, 214, 176), red, (222, 204, 160)][i - 12]
        d.rectangle([x + 40, y + 120, x + q - 40, y + q - 120], outline=c, width=14)
        scribble(x + 90, y + 210, x + q - 90, 2, 90, c, 16)
    a = np.asarray(img).astype(np.float32) / 255
    pn = Kit(SIZE, 312)
    noise = ndimage.zoom(pn.cv.noise(0.25, 5, 152), res / pn.cv.res, order=1)[:res, :res]
    fine = ndimage.zoom(pn.cv.noise(0.01, 3, 153), res / pn.cv.res, order=1)[:res, :res]
    a = np.clip(a * (1 + 0.22 * noise + 0.10 * fine)[..., None], 0, 1)
    u = (np.arange(res) % q) / q
    rim = np.minimum(np.minimum(u, 1 - u)[None, :], np.minimum(u, 1 - u)[:, None])
    a *= (0.72 + 0.28 * smoothstep(0.0, 0.06, rim))[..., None]
    small = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS))
    out = np.dstack([small, np.full((1024, 1024), 255, np.uint8)])
    os.makedirs(G.OUT, exist_ok=True)
    Image.fromarray(out).save(os.path.join(G.OUT, "paper_a.png"))
    b = np.zeros((1024, 1024, 4), np.uint8)
    b[:] = (128, 128, 222, 255)
    Image.fromarray(b).save(os.path.join(G.OUT, "paper_b.png"))
    print("  paper")


def main():
    G.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/props_tex")
    for n in sys.argv[1:] or LAYERS:
        t0 = time.time()
        globals()[n]()
        print("    %.1f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
