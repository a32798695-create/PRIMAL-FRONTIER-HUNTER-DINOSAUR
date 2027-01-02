#!/usr/bin/env python3
"""Ground material sets: gen_ground.py [names...] -> .scratch/ground/<name>_{a,b}.png
a = albedo sRGB + height in alpha, b = normal x, normal z, roughness, ambient occlusion."""
import os
import sys
import time

import numpy as np
from PIL import Image

import splat as S
from splat import Canvas, hexes
from wnoise import mix, smoothstep

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/ground")
RES = 1024
SUPER = 2


def pick(rng, palette, n, jitter=0.12):
    c = palette[rng.integers(0, len(palette), n)]
    c = c * (1.0 + rng.normal(0, jitter, (n, 1))) * (1.0 + rng.normal(0, jitter * 0.35, (n, 3)))
    return np.clip(c, 0.004, 0.95).astype(np.float32)


class Kit:
    """Convenience around the splat primitives for one canvas and random stream."""

    def __init__(self, size, seed):
        self.cv = Canvas(size, RES * SUPER)
        self.rng = np.random.default_rng(seed)
        self.seed = seed

    def spots(self, n, mask=None):
        r = self.rng
        x = r.random(n) * self.cv.size
        y = r.random(n) * self.cv.size
        if mask is not None:
            m = mask[(y / self.cv.px).astype(int) % self.cv.res, (x / self.cv.px).astype(int) % self.cv.res]
            k = r.random(n) < m
            x, y = x[k], y[k]
        return x, y

    def leaves(self, n, length, aspect, palette, palette2=None, kinds=(1,), mask=None, curl=1.0, rough=0.72, settle=0.75, lift=0.10):
        r = self.rng
        x, y = self.spots(n, mask)
        n = len(x)
        L = length * np.exp(r.normal(0, 0.28, n))
        W = L * aspect * np.exp(r.normal(0, 0.16, n))
        c1 = pick(r, palette, n)
        c2 = pick(r, palette if palette2 is None else palette2, n)
        cv = self.cv
        S.leaves(cv.h, cv.c, cv.r, cv.px, x, y, r.random(n) * 6.283, L, W, r.normal(0.0, 0.34, n) * curl, r.normal(0.08, 0.28, n) * curl, r.normal(0, lift * 0.7, n),
                 np.asarray(kinds)[r.integers(0, len(kinds), n)].astype(np.int64), c1, c2, np.clip(r.normal(rough, 0.06, n), 0.2, 1), self.seed, settle)

    def strokes(self, n, length, radius, palette, mask=None, bend=0.25, arch=0.02, taper=0.4, flat=1.0, rough=0.8, settle=0.7, bury=0.2, jitter=0.3, colour_jitter=0.12, yaw=None):
        r = self.rng
        x, y = self.spots(n, mask)
        n = len(x)
        L = length * np.exp(r.normal(0, jitter, n))
        R = radius * np.exp(r.normal(0, jitter, n))
        cv = self.cv
        a = r.random(n) * 6.283 if yaw is None else r.normal(yaw[0], yaw[1], n)
        S.strokes(cv.h, cv.c, cv.r, cv.px, x, y, a, L, R, R * taper, r.normal(0, bend, n), np.abs(r.normal(0, arch, n)), np.full(n, flat), pick(r, palette, n, colour_jitter),
                  np.full(n, rough), self.seed + 1, np.clip(r.normal(settle, 0.15, n), 0, 1), np.full(n, bury))

    def stones(self, n, radius, palette, palette2=None, mask=None, spread=0.35, flatness=0.55, rough=0.62, bury=0.25, edge=0.0):
        r = self.rng
        x, y = self.spots(n, mask)
        n = len(x)
        a = radius * np.exp(r.normal(0, spread, n))
        b = a * r.uniform(0.62, 1.0, n)
        z = np.minimum(a, b) * flatness * r.uniform(0.7, 1.25, n)
        o = np.argsort(a)[::-1]         # big ones first
        cv = self.cv
        S.stones(cv.h, cv.c, cv.r, cv.px, x[o], y[o], r.random(n) * 6.283, a[o], b[o], z[o], pick(r, palette, n), pick(r, palette if palette2 is None else palette2, n),
                 np.clip(r.normal(rough, 0.07, n), 0.15, 1), self.seed + 2, 0.7, np.full(n, bury), edge)

    def finish(self, name, ao_radius=0.05, ao_power=1.0, cavity=0.45, strength=1.0, height_range=None, tint=None):
        cv = self.cv
        ao = S.horizon_ao(S.wrap_blur(cv.h, 0.8), cv.px, ao_radius)
        ao2 = S.horizon_ao(S.downsample(cv.h, 4), cv.px * 4, ao_radius * 5)
        ao2 = np.repeat(np.repeat(ao2, 4, 0), 4, 1)
        ao = np.clip(ao, 0, 1) ** (1.25 * ao_power) * np.clip(ao2, 0, 1) ** 0.6
        col = cv.c * (1.0 - cavity * (1.0 - ao))[..., None]
        if tint is not None:
            col = tint(cv, col)
        nrm = S.normal_xy(S.wrap_blur(cv.h, 0.7), cv.px, strength)
        h = cv.h
        lo, hi = np.percentile(h, 0.5), np.percentile(h, 99.5)
        if height_range:
            lo, hi = height_range
        hh = np.clip((h - lo) / max(hi - lo, 1e-6), 0, 1)
        k = SUPER
        a = np.concatenate([S.srgb(S.downsample(col, k)), S.downsample(hh, k)[..., None]], -1)
        b = np.concatenate([S.downsample(nrm, k) * 0.5 + 0.5, np.clip(S.downsample(cv.r, k), 0.05, 1)[..., None], S.downsample(ao, k)[..., None]], -1)
        os.makedirs(OUT, exist_ok=True)
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + "_a.png"))
        Image.fromarray((np.clip(b, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + "_b.png"))
        m = S.srgb(S.downsample(col, k).mean((0, 1)))
        print("  %-10s mean sRGB %3d %3d %3d  ao %.2f  height span %.0f mm" % ((name,) + tuple((m * 255).astype(int)) + (float(ao.mean()), (hi - lo) * 1000)))


BROWN = hexes("#7a5230", "#8a5f38", "#6b4528", "#9a7044", "#5b3a22", "#a8804e", "#74492a", "#8f5a30")
RUST = hexes("#9a5428", "#a8622e", "#8a4522", "#b57a3c", "#7a3c1e")
OLD = hexes("#4c3826", "#5a432c", "#403022", "#65503a", "#372a1e")
GREEN = hexes("#5d7036", "#4e6030", "#6b7c40", "#45552b", "#788a4a")
MOSS = hexes("#5b6f2e", "#697d38", "#4d6028", "#7a8a42", "#415222", "#85924a")
STRAW = hexes("#c9a860", "#b8964e", "#d8bc78", "#a88644", "#e2ca8c", "#96763c")
NEEDLE = hexes("#7c4a28", "#8e5a30", "#6a3c20", "#9c6a3a", "#5a3420", "#a87844")
TWIG = hexes("#5c4a38", "#6e5a46", "#4a3a2c", "#7e6c58", "#8a7a66")
GREY = hexes("#8c8a84", "#7a7974", "#9c9890", "#6a6964", "#a8a298")
EARTH = hexes("#5a4430", "#4a3726", "#6a5038")


def soil(k, colour, rough_h=0.018, grain=0.0035, seed=0):
    cv = k.cv
    cv.h += rough_h * cv.noise(0.9, 5, 11 + seed) + rough_h * 0.5 * cv.noise(0.22, 4, 12 + seed) + grain * cv.noise(0.03, 3, 13 + seed)
    n = cv.noise(0.5, 5, 14 + seed)
    f = cv.noise(0.02, 3, 15 + seed)
    base = np.asarray(colour, np.float32)
    cv.c[:] = base * (1.0 + 0.35 * n + 0.28 * f)[..., None]
    cv.r[:] = 0.93


def leaves():
    k = Kit(2.4, 101)
    soil(k, hexes("#3c2c1e")[0], 0.03)
    k.strokes(900, 0.16, 0.0022, TWIG, bend=0.5, rough=0.9)
    k.leaves(2600, 0.075, 0.52, OLD, OLD, (0, 1, 2), curl=0.7, rough=0.85)
    k.leaves(2600, 0.085, 0.55, BROWN, OLD, (0, 1, 2, 4), curl=1.0, rough=0.76)
    k.strokes(130, 0.30, 0.0036, TWIG, bend=0.45, arch=0.03, rough=0.88)
    k.leaves(1700, 0.085, 0.58, BROWN, BROWN, (1, 2, 4), curl=1.2, rough=0.68)
    k.leaves(420, 0.08, 0.56, RUST, BROWN, (1, 2, 4), curl=1.3, rough=0.62)
    k.leaves(150, 0.075, 0.6, STRAW * 0.85, BROWN, (1, 2, 3), curl=1.1, rough=0.6)
    k.leaves(120, 0.05, 0.6, GREEN, GREEN, (1,), curl=0.8, rough=0.5)
    k.strokes(36, 0.42, 0.006, TWIG, bend=0.3, arch=0.02, rough=0.85)
    k.finish("leaves", 0.045, 1.0, 0.55)


def needles():
    k = Kit(2.4, 102)
    soil(k, hexes("#3a281c")[0], 0.03)
    k.strokes(26000, 0.055, 0.0011, NEEDLE * 0.55, bend=0.25, rough=0.9, taper=0.5)
    k.leaves(260, 0.05, 0.45, OLD, OLD, (0, 1), rough=0.85)
    k.strokes(300, 0.18, 0.0028, TWIG, bend=0.45, arch=0.03)
    k.strokes(36000, 0.06, 0.0011, NEEDLE, bend=0.25, arch=0.02, rough=0.82, taper=0.5)
    # cones
    k.stones(26, 0.024, hexes("#6a4830", "#7a5636"), hexes("#4c3322"), flatness=0.9, rough=0.85, bury=0.25, edge=1.0)
    k.strokes(9000, 0.06, 0.0011, NEEDLE * 1.35, bend=0.3, arch=0.03, rough=0.75, taper=0.5)
    k.strokes(1400, 0.05, 0.0011, GREEN * 0.8, bend=0.3, arch=0.03, rough=0.6, taper=0.5)
    k.strokes(60, 0.34, 0.005, TWIG, bend=0.35, arch=0.02)
    k.finish("needles", 0.035, 1.0, 0.55)


def moss():
    k = Kit(2.4, 103)
    cv = k.cv
    cushion = np.clip(0.55 + 1.1 * cv.noise(0.24, 3, 21) + 0.35 * cv.noise(0.09, 2, 22), 0, 1.3)
    cv.h += 0.040 * np.sqrt(cushion) + 0.022 * cv.noise(0.8, 4, 23)
    tone = np.clip(0.5 + 0.9 * cv.noise(0.5, 4, 24), 0, 1)[..., None]
    cv.c[:] = (hexes("#3a4a1a")[0] * (1 - tone) + hexes("#69792f")[0] * tone) * (0.55 + 0.55 * cushion[..., None])
    cv.r[:] = 0.95
    k.strokes(90000, 0.0135, 0.0011, MOSS, bend=0.5, arch=0.22, rough=0.9, settle=0.9, taper=0.2, bury=0.0, colour_jitter=0.2)
    k.strokes(26000, 0.016, 0.0011, MOSS * 1.35, bend=0.5, arch=0.3, rough=0.85, settle=1.0, taper=0.2, bury=0.0, colour_jitter=0.2)
    k.strokes(900, 0.05, 0.0011, NEEDLE, bend=0.2, rough=0.8, settle=0.9)
    k.leaves(130, 0.05, 0.55, BROWN, OLD, (1, 2), rough=0.75)
    k.leaves(260, 0.022, 0.95, GREEN * 1.1, GREEN, (1,), rough=0.5, curl=0.6)
    k.strokes(26, 0.26, 0.0032, TWIG, bend=0.4, arch=0.03)
    k.finish("moss", 0.03, 0.6, 0.5, strength=0.85)


def grass():
    k = Kit(2.4, 104)
    soil(k, hexes("#46361f")[0], 0.03, seed=3)
    n = k.cv.noise(0.45, 4, 31)
    k.strokes(3000, 0.05, 0.0013, STRAW * 0.45, bend=0.5, arch=0.04, rough=0.9)
    k.strokes(26000, 0.07, 0.0019, GREEN * 0.5, bend=0.6, arch=0.10, flat=0.3, rough=0.8, settle=0.25, taper=0.15, mask=np.clip(0.8 + 1.2 * n, 0.25, 1))
    k.leaves(700, 0.024, 0.95, GREEN * 0.9, GREEN, (1,), rough=0.55, curl=0.7)
    k.strokes(30000, 0.085, 0.0020, GREEN, bend=0.7, arch=0.16, flat=0.3, rough=0.7, settle=0.3, taper=0.12, colour_jitter=0.2, mask=np.clip(0.75 + 1.2 * n, 0.15, 1))
    k.strokes(3600, 0.09, 0.0018, STRAW * 0.9, bend=0.6, arch=0.14, flat=0.3, rough=0.75, taper=0.12)
    k.strokes(7000, 0.08, 0.0020, GREEN * 1.35, bend=0.7, arch=0.22, flat=0.3, rough=0.6, settle=0.35, taper=0.1, mask=np.clip(0.6 + 1.2 * n, 0.1, 1))
    k.leaves(90, 0.045, 0.55, BROWN, OLD, (1, 2), rough=0.75)
    k.finish("grass", 0.03, 0.42, 0.42, strength=0.75)


def drygrass():
    k = Kit(2.4, 105)
    soil(k, hexes("#6a5233")[0], 0.022, seed=5)
    n = k.cv.noise(0.5, 4, 41)
    k.stones(160, 0.012, GREY, hexes("#8a7454"), rough=0.8, edge=0.5)
    k.strokes(16000, 0.10, 0.0015, STRAW * 0.55, bend=0.35, arch=0.03, flat=0.5, rough=0.85, settle=0.3, mask=np.clip(0.75 + 1.3 * n, 0.15, 1))
    k.strokes(22000, 0.13, 0.0016, STRAW * 1.12, bend=0.35, arch=0.07, flat=0.5, rough=0.78, settle=0.35, taper=0.3, colour_jitter=0.16, mask=np.clip(0.65 + 1.4 * n, 0.08, 1))
    k.strokes(900, 0.07, 0.0019, GREEN * 0.9, bend=0.6, arch=0.14, flat=0.3, rough=0.7, taper=0.12, mask=np.clip(0.4 + 1.2 * n, 0.0, 1))
    k.strokes(5000, 0.17, 0.0017, STRAW * 1.15, bend=0.3, arch=0.10, flat=0.5, rough=0.7, taper=0.3, mask=np.clip(0.5 + 1.4 * n, 0.03, 1))
    k.leaves(70, 0.04, 0.5, BROWN, STRAW, (1,), rough=0.8)
    k.finish("drygrass", 0.03, 0.5, 0.42, strength=0.8)


def dirt():
    k = Kit(2.8, 106)
    cv = k.cv
    soil(k, hexes("#6e543b")[0], 0.016, 0.0026, seed=7)
    # trodden plates with fine cracks and a few soft footprints
    cv.h += 0.007 * np.clip(cv.noise(0.30, 3, 51) * 3.0, -0.6, 0.6)
    cv.c *= (1.0 + 0.22 * cv.noise(0.35, 3, 53))[..., None]
    wear = np.clip(0.5 + 1.2 * cv.noise(1.0, 4, 52), 0, 1)[..., None]
    cv.c[:] = cv.c * (1 - 0.35 * wear) + hexes("#8c7254")[0] * 0.35 * wear
    k.stones(1500, 0.0055, GREY, hexes("#8a7050"), rough=0.85, edge=0.5, bury=0.45)
    k.stones(150, 0.016, GREY, hexes("#947a58"), rough=0.8, edge=0.35, bury=0.5)
    k.stones(16, 0.038, GREY, hexes("#8a7e6c"), rough=0.75, edge=0.3, bury=0.55)
    k.strokes(800, 0.05, 0.0009, STRAW * 0.8, bend=0.4, rough=0.85)
    k.strokes(16, 0.30, 0.0022, hexes("#6d573f", "#7c654a"), bend=0.35, rough=0.9, bury=1.1, settle=0.3)
    k.leaves(70, 0.05, 0.55, BROWN, OLD, (1, 2), rough=0.8, curl=0.8)
    k.finish("dirt", 0.05, 1.0, 0.45)


def mud():
    k = Kit(2.8, 107)
    cv = k.cv
    big = cv.noise(0.7, 4, 61)
    cv.h += 0.035 * big + 0.012 * cv.noise(0.2, 4, 62) + 0.0016 * cv.noise(0.03, 2, 63)
    r = k.rng
    dx = r.random((18, 2)) * cv.size
    _dimples(cv.h, cv.px, dx[:, 0], dx[:, 1], r.uniform(0.05, 0.10, 18), r.uniform(0.006, 0.014, 18))
    cv.h += 0.006 * cv.ridges(0.28, 3, 67)
    pool = smoothstep(-0.10, -0.28, big)
    base = hexes("#4a3a2a")[0]
    cv.c[:] = base * (1.0 + 0.4 * cv.noise(0.4, 4, 64) + 0.15 * cv.noise(0.02, 2, 65))[..., None]
    cv.c *= (1 - 0.45 * pool)[..., None]
    cv.r[:] = 0.52 + 0.18 * cv.noise(0.15, 3, 66) - 0.32 * pool
    cv.h = np.where(pool > 0, np.maximum(cv.h, mix(cv.h, np.percentile(cv.h, 9), pool)), cv.h).astype(np.float32)
    k.stones(240, 0.008, GREY * 0.6, hexes("#5a4a38"), rough=0.5, bury=0.5)
    k.leaves(150, 0.055, 0.55, OLD, BROWN, (1, 2), rough=0.5, curl=0.5, settle=0.2)
    k.strokes(90, 0.16, 0.0022, TWIG * 0.6, bend=0.4, rough=0.6, bury=0.6)
    k.strokes(700, 0.06, 0.001, STRAW * 0.45, bend=0.4, rough=0.6, bury=0.5)
    k.finish("mud", 0.06, 1.0, 0.4)


def swamp():
    k = Kit(2.8, 108)
    cv = k.cv
    big = cv.noise(0.8, 4, 71)
    cv.h += 0.045 * big + 0.02 * cv.noise(0.18, 4, 72) + 0.004 * cv.noise(0.03, 3, 73)
    cv.c[:] = hexes("#2e271c")[0] * (1.0 + 0.45 * cv.noise(0.3, 4, 74))[..., None]
    cv.r[:] = 0.7
    k.leaves(2200, 0.07, 0.5, OLD * 0.6, OLD * 0.8, (0, 1, 2), curl=0.6, rough=0.62)
    k.strokes(1500, 0.14, 0.0022, TWIG * 0.5, bend=0.5, rough=0.75, bury=0.5)
    k.strokes(70, 0.4, 0.008, TWIG * 0.55, bend=0.4, rough=0.75, bury=0.7)
    pool = smoothstep(-0.05, -0.22, big)
    lvl = np.percentile(cv.h, 14)
    wet = pool * (cv.h < lvl + 0.004)
    cv.c[:] = mix(cv.c, hexes("#1d1c12")[0] * (1 + 0.3 * cv.noise(0.2, 3, 75))[..., None], (wet * 0.8)[..., None])
    cv.r[:] = mix(cv.r, 0.12, wet)
    cv.h = np.maximum(cv.h, np.where(pool > 0.5, lvl, -1)).astype(np.float32)
    k.strokes(16000, 0.014, 0.0012, MOSS * 0.55, bend=0.5, arch=0.2, rough=0.85, settle=0.9, mask=np.clip(1.6 * cv.noise(0.5, 4, 76), 0, 1))
    k.leaves(900, 0.010, 1.0, hexes("#7d9238", "#8ca044", "#6a8030"), None, (1,), rough=0.45, curl=0.1, mask=np.clip(pool * 1.5 * (cv.noise(0.35, 3, 77) > 0.0), 0, 1))
    k.leaves(420, 0.075, 0.5, OLD, BROWN * 0.6, (1, 2), curl=0.9, rough=0.55)
    k.finish("swamp", 0.05, 1.0, 0.5)


def gravel():
    k = Kit(2.4, 109)
    soil(k, hexes("#6a5c48")[0], 0.02, 0.003, seed=9)
    warm = hexes("#a08a6c", "#8c7860", "#b29c7c", "#7c6852", "#97705a")
    cool = hexes("#7e8482", "#6a706f", "#949a98", "#585e5e", "#a6aaa4")
    k.stones(4600, 0.008, np.vstack([GREY, warm]), cool, rough=0.7, bury=0.3)
    k.stones(2600, 0.018, np.vstack([cool, warm, GREY]), GREY, rough=0.62, bury=0.3, flatness=0.6)
    k.stones(620, 0.036, np.vstack([cool, warm, GREY]), cool, rough=0.55, bury=0.3, flatness=0.6)
    k.stones(90, 0.068, np.vstack([cool, GREY]), warm, rough=0.52, bury=0.35, flatness=0.55)
    k.stones(1500, 0.010, np.vstack([cool, warm]), GREY, rough=0.62, bury=0.2)
    k.strokes(60, 0.12, 0.0018, TWIG, bend=0.3, rough=0.85)
    k.leaves(46, 0.05, 0.5, BROWN, OLD, (1, 2), rough=0.75)
    k.finish("gravel", 0.055, 1.0, 0.55)


def sand():
    k = Kit(3.2, 110)
    cv = k.cv
    w = 0.10 * cv.noise(1.2, 3, 81) + 0.03 * cv.noise(0.4, 3, 82)
    ph = (cv.V + w) / cv.size * 2 * np.pi * 26.0
    amp = np.clip(0.55 + 1.3 * cv.noise(0.9, 3, 83), 0.08, 1.0)
    ripple = (0.5 + 0.5 * np.sin(ph + 0.5 * np.sin(ph))) ** 1.25
    cv.h += 0.011 * amp * ripple + 0.02 * cv.noise(1.4, 3, 84) + 0.0011 * cv.noise(0.012, 2, 85)
    tone = np.clip(0.55 + 0.7 * cv.noise(0.8, 4, 86) + 0.18 * ripple, 0, 1)[..., None]
    g = cv.noise(0.010, 2, 87)
    cv.c[:] = (hexes("#96805c")[0] * (1 - tone) + hexes("#c2ab80")[0] * tone) * (1.0 + 0.24 * g)[..., None]
    cv.r[:] = 0.9
    k.stones(700, 0.0035, np.vstack([GREY, STRAW]), hexes("#6e5a44"), rough=0.75, bury=0.4)
    k.stones(60, 0.013, GREY, hexes("#a08a6a"), rough=0.7, bury=0.45)
    k.strokes(70, 0.08, 0.0011, STRAW * 0.8, bend=0.4)
    k.strokes(16, 0.2, 0.003, TWIG * 1.1, bend=0.4, rough=0.85)
    k.finish("sand", 0.04, 1.0, 0.3)


def _warp(cv, seed, big, small):
    return (big * cv.noise(1.3, 4, seed) + small * cv.noise(0.3, 4, seed + 1)).astype(np.float32)


def cliff():
    """Grey gneiss: blocks within blocks, each face tilted its own way, worn edges, lichen and a little moss in the seams."""
    k = Kit(6.4, 111)
    cv = k.cv
    z = np.zeros_like(cv.h)
    seams = np.zeros_like(cv.h)
    for cx, cy, amp, tilt, seed in [(3, 4, 0.26, 1.1, 1), (8, 11, 0.105, 1.2, 2), (21, 27, 0.036, 1.3, 3), (56, 70, 0.011, 1.3, 4)]:
        size = cv.size / cx
        f, e = S.facets(cv.res, cx, cy, 900 + seed, _warp(cv, 200 + seed * 10, 0.95, 0.35), _warp(cv, 300 + seed * 10, 0.95, 0.35), tilt)
        z += amp * f
        open_seam = np.clip(0.5 + 2.2 * cv.noise(size * 1.3, 2, 400 + seed), 0, 1)
        g = np.exp(-(e * size / (0.016 + 0.010 * size)) ** 2) * open_seam
        z -= amp * 0.5 * g
        seams = np.maximum(seams, g * min(amp * 8, 1.0))
    z += 0.10 * cv.noise(2.0, 4, 95) + 0.030 * cv.ridges(0.55, 5, 96) + 0.006 * cv.noise(0.06, 4, 97) + 0.0025 * cv.noise(0.015, 2, 98)
    z = S.wrap_blur(z, 1.3)
    cv.h += z.astype(np.float32)
    n = cv.noise(1.4, 5, 88)
    m = cv.noise(0.22, 4, 99)
    curv = np.clip((z - S.wrap_blur(z, 14)) * 22, -1, 1)            # worn edges are paler, hollows hold dirt
    base = mix(hexes("#7b7870")[0], hexes("#9b968b")[0], np.clip(0.5 + 0.9 * n + 0.45 * curv, 0, 1)[..., None])
    base = mix(base, hexes("#7a6a56")[0], np.clip(0.9 * cv.noise(0.8, 4, 90) + 0.05, 0, 0.75)[..., None])
    base = base * (1.0 + 0.20 * m + 0.22 * cv.noise(0.014, 3, 89) + 0.18 * curv)[..., None] * (1 - 0.55 * seams)[..., None]
    lichen = smoothstep(0.10, 0.26, cv.noise(0.30, 4, 87) + 0.3 * cv.noise(0.05, 3, 86)) * smoothstep(-0.15, 0.2, n) * np.clip(0.4 + curv, 0, 1)
    base = mix(base, hexes("#b3b394")[0] * (1 + 0.3 * m)[..., None], (lichen * 0.6)[..., None])
    rust = smoothstep(0.14, 0.34, cv.noise(0.6, 4, 85)) * 0.35
    base = mix(base, hexes("#8a6238")[0], rust[..., None])
    cv.c[:] = base
    cv.r[:] = 0.88 + 0.08 * m
    moss_m = np.clip(seams * 1.4 + np.clip(2.2 * cv.noise(0.9, 4, 84) - 0.35, 0, 1), 0, 1) * np.clip(0.6 - curv, 0, 1)
    k.strokes(30000, 0.020, 0.0032, MOSS * 0.8, bend=0.5, arch=0.15, rough=0.93, settle=0.5, bury=0.3, mask=moss_m * 0.8)
    k.finish("cliff", 0.20, 0.8, 0.5, strength=0.95)


def redrock():
    """Sandstone in beds of uneven thickness; joints split the beds into blocks, soft beds are hollowed out."""
    k = Kit(6.4, 112)
    cv = k.cv
    res = cv.res
    rng = np.random.default_rng(23)
    vy = (cv.V + 0.34 * cv.noise(2.1, 3, 121) + 0.085 * cv.noise(0.5, 4, 122)) / cv.size % 1.0
    vx = (cv.U + 0.60 * cv.noise(1.3, 4, 123) + 0.14 * cv.noise(0.25, 3, 124)) / cv.size
    thick = np.exp(rng.normal(-0.9, 0.75, 17))
    edges = np.concatenate([[0], np.cumsum(thick)])
    edges /= edges[-1]
    rows = len(thick)
    q = np.clip(np.searchsorted(edges, vy, side="right") - 1, 0, rows - 1)
    th = (edges[1:] - edges[:-1]) * cv.size
    fy = (vy - edges[q]) / (edges[q + 1] - edges[q])
    dy = np.minimum(fy, 1 - fy) * th[q]
    hard = rng.random(rows)
    z = np.zeros_like(cv.h)
    dx = np.full_like(cv.h, 9.0)
    block = np.zeros_like(cv.h)
    tilt = np.zeros_like(cv.h)
    joint_s = np.zeros_like(cv.h)
    for r0 in range(rows):
        m = q == r0
        count = max(int(round(cv.size / np.clip(th[r0] * rng.uniform(1.6, 4.0), 0.35, 3.2))), 2)
        cuts = np.sort((np.arange(count) + rng.uniform(0.15, 0.85, count)) / count)
        u = vx[m] % 1.0
        b = np.searchsorted(cuts, u, side="right")
        lo = np.concatenate([[cuts[-1] - 1], cuts])[b]
        hi = np.concatenate([cuts, [cuts[0] + 1]])[b]
        dx[m] = np.minimum(u - lo, hi - u) * cv.size
        ident = rng.random(count + 1)
        ident[-1] = ident[0]
        block[m] = ident[b]
        tilt[m] = (u - (lo + hi) / 2) * cv.size * (rng.random(count + 1)[b % count] - 0.5)
        seen = rng.random(count + 1) ** 2.2                     # most joints are healed, a few gape
        seen[-1] = seen[0]
        near_lo = (u - lo) < (hi - u)
        joint_s[m] = np.where(near_lo, seen[np.maximum(b - 1, 0)], seen[b])
    joint = joint_s * np.clip(0.55 + 1.6 * cv.noise(0.8, 3, 125), 0, 1)
    part = rng.random(rows + 1) ** 1.6
    dy = dy / (0.15 + 0.85 * np.where(fy < 0.5, part[q], part[(q + 1) % rows])) * np.clip(1.0 - 1.1 * cv.noise(0.9, 3, 136), 0.5, 3.0)
    rim = 1 - np.exp(-dy / 0.030)
    rimx = 1 - joint * np.exp(-dx / 0.022)
    z += 0.10 * hard[q] + 0.055 * (block - 0.5) + 0.10 * tilt
    z += 0.060 * rim + 0.045 * rimx
    z -= 0.030 * np.clip(0.45 - hard[q], 0, 1) * np.clip(2.0 * cv.noise(0.16, 3, 126) + 0.5, 0, 1) * 2.0          # wind hollows in the soft beds
    lam = np.sin(vy * 2 * np.pi * 130 + 5.0 * cv.noise(0.6, 3, 127))
    z += 0.0035 * lam * (1 - 0.6 * hard[q]) + 0.045 * cv.noise(1.1, 5, 128) + 0.012 * cv.ridges(0.22, 4, 129) + 0.0030 * cv.noise(0.02, 3, 130)
    for c0, c1, amp, sd in [(6, 9, 0.075, 931), (26, 34, 0.020, 932)]:
        f, _e = S.facets(res, c0, c1, sd, _warp(cv, 510 + c0, 0.9, 0.4), _warp(cv, 520 + c0, 0.9, 0.4), 1.2)
        z += amp * f
    z = S.wrap_blur(z, 1.4)
    cv.h += z.astype(np.float32)
    curv = np.clip((z - S.wrap_blur(z, 14)) * 20, -1, 1)
    pal = hexes("#a9623f", "#b87450", "#9a5638", "#c4885c", "#ae6a48", "#8e4f36")
    mixr = rng.random(rows)
    base = pal[rng.integers(0, 6, rows)][q] * (0.55 + 0.45 * 1.0) * 0.55 + pal[1] * 0.45
    base = base * (1.0 + 0.16 * (block - 0.5) + 0.05 * (mixr[q] - 0.5))[..., None]
    n = cv.noise(1.5, 5, 131)
    base = base * (1.0 + 0.22 * n + 0.10 * cv.noise(0.14, 4, 132) + 0.16 * cv.noise(0.012, 3, 133) + 0.05 * lam + 0.20 * curv)[..., None]
    streak = S._pfbm(res, 9, 4, 134, 0.5)
    yy = (np.arange(res) // 7)[:, None]
    streak = streak[yy % res, np.arange(res)[None, :]]                   # varnish runs down the wall
    var = smoothstep(0.02, 0.35, streak + 0.5 * n) * 0.55
    base = mix(base, hexes("#54302a")[0], var[..., None])
    dust = smoothstep(0.35, 1.0, curv + 0.4 * cv.noise(0.3, 3, 135)) * 0.45
    base = mix(base, hexes("#d9b083")[0], dust[..., None])
    cv.c[:] = base * (1 - 0.16 * np.exp(-dy / 0.012) - 0.16 * joint * np.exp(-dx / 0.012))[..., None]
    cv.r[:] = 0.9 + 0.05 * n
    k.finish("redrock", 0.20, 0.8, 0.45, strength=0.9)


def _dimples(h, px, x, y, rad, depth):
    res = h.shape[0]
    for a, b, r, d in zip(x, y, rad, depth):
        k = int(r * 2.2 / px)
        jj = np.arange(-k, k + 1)
        u, v = np.meshgrid(jj * px / r, jj * px / r)
        q = np.sqrt(u * u + v * v)
        f = -d * np.exp(-(q * 1.4) ** 4) + 0.35 * d * np.exp(-((q - 1.15) * 4) ** 2)
        iy = (int(b / px) + jj) % res
        ix = (int(a / px) + jj) % res
        h[np.ix_(iy, ix)] += f.astype(np.float32)


SETS = dict(leaves=leaves, moss=moss, grass=grass, drygrass=drygrass, dirt=dirt, mud=mud, swamp=swamp, gravel=gravel, sand=sand, cliff=cliff, redrock=redrock, needles=needles)

if __name__ == "__main__":
    for name in (sys.argv[1:] or SETS):
        t0 = time.time()
        SETS[name]()
        print("    %.1f s" % (time.time() - t0), flush=True)
