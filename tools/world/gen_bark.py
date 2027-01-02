#!/usr/bin/env python3
"""Bark and wood that wrap around a trunk: gen_bark.py [names...] -> .scratch/bark/<name>_{a,b}.png (same channels as the ground sets).
One tile is 1.6 m of trunk height; x runs around the trunk."""
import os
import sys
import time

import wnoise  # noqa: F401
import numpy as np
from numba import njit, prange

import gen_ground as G
import splat as S
from gen_ground import Kit
from splat import hexes
from wnoise import mix, smoothstep

LAYERS = ["redwood", "conifer", "oak", "smooth", "fibrous", "scales", "deadwood", "mossy"]


@njit(parallel=True, cache=True)
def stretched(res, nx, ny, octaves, seed, gain, warp):
    """Periodic gradient noise with a different number of cells around (nx) and along (ny) the trunk."""
    out = np.empty((res, res), np.float32)
    for i in prange(res):
        for j in range(res):
            s = 0.0
            a = 1.0
            t = 0.0
            for o in range(octaves):
                px, py = nx << o, ny << o
                x = (j + 0.5) / res * px + warp[i, j] * px / nx
                y = (i + 0.5) / res * py
                ix, iy = int(np.floor(x)), int(np.floor(y))
                fx, fy = x - ix, y - iy
                ux, uy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
                v = 0.0
                for b in range(2):
                    for c in range(2):
                        g = wnoise._grad(wnoise._hash((ix + c) % px, (iy + b) % py, seed + o * 17), fx - c, fy - b)
                        v += g * (ux if c else 1 - ux) * (uy if b else 1 - uy)
                s += a * v
                t += a
                a *= gain
            out[i, j] = s / t
    return out


def st(cv, nx, ny, octaves, seed, gain=0.5, warp=None):
    w = np.zeros((cv.res, cv.res), np.float32) if warp is None else warp.astype(np.float32)
    return stretched(cv.res, nx, ny, octaves, seed, gain, w)


def furrows(cv, nx, ny, seed, sharp, wander):
    """Ridges that run up the trunk, fork and join again. 0 in the furrow, 1 on the plate."""
    w = wander * st(cv, max(nx // 3, 2), max(ny, 2), 3, seed + 50)
    n = np.abs(st(cv, nx, ny, 3, seed, 0.45, w))
    return 1.0 - np.exp(-n * sharp)


def grade(k, height, lo, hi, dirt, power=1.0):
    t = np.clip((height - np.percentile(height, 2)) / (np.percentile(height, 98) - np.percentile(height, 2)), 0, 1) ** power
    c = mix(hexes(lo)[0], hexes(hi)[0], t[..., None])
    return mix(c, hexes(dirt)[0], np.clip(0.9 * k.cv.noise(0.5, 4, k.seed + 31), 0, 0.5)[..., None])


def redwood():
    k = Kit(1.6, 201)
    cv = k.cv
    f = furrows(cv, 9, 2, 1, 9.0, 0.55)
    fib = st(cv, 90, 5, 4, 2, 0.6, 1.2 * st(cv, 5, 3, 3, 3))
    strands = furrows(cv, 34, 4, 5, 6.0, 1.2)
    z = 0.060 * f ** 0.8 + 0.012 * strands * f + 0.006 * fib + 0.010 * cv.noise(0.4, 3, 7)
    cv.h += S.wrap_blur(z, 1.0)
    c = grade(k, 0.7 * f + 0.25 * strands + 0.25 * fib, "#36241c", "#86614e", "#6b5a4b", 0.9)
    c = c * (1 + 0.5 * fib + 0.18 * cv.noise(0.03, 3, 8))[..., None]
    cv.c[:] = np.clip(c, 0.004, 0.9)
    cv.r[:] = 0.92
    k.finish("redwood", 0.05, 0.9, 0.5, strength=0.9)


def conifer():
    k = Kit(1.6, 202)
    cv = k.cv
    w1, w2 = (0.55 * cv.noise(0.3, 4, 11)).astype(np.float32), (0.55 * cv.noise(0.3, 4, 12)).astype(np.float32)
    f, e = S.facets(cv.res, 22, 16, 13, w1, w2, 0.9)
    plate = smoothstep(0.0, 0.16, e)
    f2, e2 = S.facets(cv.res, 52, 40, 14, w1 * 2, w2 * 2, 1.0)
    big = furrows(cv, 7, 3, 15, 7.0, 0.5)
    z = 0.016 * plate + 0.010 * f * plate + 0.006 * smoothstep(0, 0.2, e2) + 0.004 * f2 + 0.016 * big + 0.003 * cv.noise(0.02, 3, 16)
    cv.h += S.wrap_blur(z, 1.0)
    c = grade(k, plate * 0.6 + 0.35 * f + 0.2 * big + 0.15 * f2, "#33271f", "#8d7a68", "#7c5b44", 1.0)
    cv.c[:] = np.clip(c * (1 + 0.35 * cv.noise(0.02, 4, 17) + 0.10 * f2)[..., None], 0.004, 0.9)
    cv.r[:] = 0.9
    k.finish("conifer", 0.04, 0.9, 0.5, strength=0.95)


def oak():
    k = Kit(1.6, 203)
    cv = k.cv
    f = furrows(cv, 12, 5, 21, 8.0, 0.9)
    cross = furrows(cv, 7, 14, 22, 9.0, 0.8)
    plate = np.minimum(f, 0.35 + 0.65 * cross)
    z = 0.036 * plate ** 0.7 + 0.007 * st(cv, 40, 14, 4, 23, 0.6) + 0.004 * cv.noise(0.03, 4, 24) + 0.012 * cv.noise(0.5, 3, 25)
    cv.h += S.wrap_blur(z, 1.0)
    c = grade(k, plate + 0.3 * cv.noise(0.05, 4, 26), "#2f2821", "#8b8071", "#6c5d48", 1.0)
    lichen = smoothstep(0.12, 0.3, cv.noise(0.22, 4, 27)) * plate * 0.55
    c = mix(c, hexes("#98a07e")[0], lichen[..., None])
    moss = smoothstep(0.02, 0.3, cv.noise(0.45, 4, 28)) * (1 - plate * 0.5) * 0.6
    c = mix(c, hexes("#56652c")[0] * 0.9, moss[..., None])
    cv.c[:] = np.clip(c * (1 + 0.3 * cv.noise(0.015, 3, 29))[..., None], 0.004, 0.9)
    cv.r[:] = 0.92
    k.finish("oak", 0.045, 0.9, 0.5, strength=0.95)


def smooth():
    k = Kit(1.6, 204)
    cv = k.cv
    wr = st(cv, 5, 26, 3, 31, 0.55)
    crack = furrows(cv, 10, 3, 32, 22.0, 0.7)
    z = 0.006 * wr + 0.007 * crack + 0.010 * cv.noise(0.35, 3, 33) + 0.0012 * cv.noise(0.015, 3, 34)
    len_ = np.zeros_like(cv.h)
    r = k.rng
    cv.h += z
    cv.c[:] = np.clip(grade(k, 0.5 * wr + 0.6 * crack + 0.4 * cv.noise(0.25, 4, 35), "#5c5646", "#a39c86", "#77805a", 1.0) * (1 + 0.14 * cv.noise(0.012, 3, 36))[..., None], 0.004, 0.9)
    cv.r[:] = 0.78 + len_
    k.strokes(420, 0.05, 0.0035, hexes("#4a4236", "#5e5442", "#857a62"), bend=0.05, rough=0.85, bury=1.2, settle=0.2, yaw=(0.0, 0.06))
    k.strokes(70, 0.10, 0.006, hexes("#3f392f", "#4f463a"), bend=0.25, rough=0.85, bury=1.4, settle=0.2, yaw=(0.0, 0.2))
    del r
    k.finish("smooth", 0.03, 0.8, 0.45, strength=0.9)


def fibrous():
    k = Kit(1.6, 205)
    cv = k.cv
    f = furrows(cv, 16, 3, 41, 6.0, 0.8)
    fib = st(cv, 110, 7, 4, 42, 0.6, 1.6 * st(cv, 4, 3, 3, 43))
    z = 0.020 * f ** 0.8 + 0.006 * fib + 0.010 * cv.noise(0.4, 3, 44)
    cv.h += S.wrap_blur(z, 0.9)
    cv.c[:] = np.clip(grade(k, 0.6 * f + 0.5 * fib, "#463a2e", "#a3917a", "#7a6a52", 0.9) * (1 + 0.45 * fib)[..., None], 0.004, 0.9)
    cv.r[:] = 0.92
    k.finish("fibrous", 0.035, 0.9, 0.5, strength=0.95)


def scales():
    """Old leaf bases of cycads and tree ferns in a spiral pattern."""
    k = Kit(1.6, 206)
    cv = k.cv
    nx, ny = 14, 20
    wx, wy = 0.10 * cv.noise(0.2, 3, 51), 0.12 * cv.noise(0.2, 3, 52)
    u, v = cv.U / cv.size * nx + wx, cv.V / cv.size * ny + wy
    row = np.floor(v)
    uu = (u + 0.5 * (row % 2)) % 1.0 - 0.5
    vv = v % 1.0
    wd = np.clip(1.0 - vv, 0, 1) ** 0.55 * 0.5
    ins = smoothstep(0.0, 0.14, wd - np.abs(uu))
    z = 0.050 * ins * (0.35 + 0.65 * vv) + 0.006 * st(cv, 90, 8, 4, 53) + 0.006 * cv.noise(0.06, 4, 54)
    cv.h += S.wrap_blur(z, 1.4)
    cv.c[:] = np.clip(grade(k, ins * (0.4 + 0.6 * vv) + 0.25 * cv.noise(0.05, 4, 55), "#2a211a", "#84705a", "#5d5a3a", 1.0) * (1 + 0.25 * st(cv, 90, 8, 4, 56))[..., None], 0.004, 0.9)
    cv.r[:] = 0.92
    k.strokes(900, 0.06, 0.0018, hexes("#6e5a40", "#8a744e", "#4e4030"), bend=0.3, rough=0.9, settle=0.4, yaw=(1.57, 0.5))
    k.finish("scales", 0.05, 0.9, 0.5, strength=0.95)


def deadwood():
    k = Kit(1.6, 207)
    cv = k.cv
    fib = st(cv, 70, 3, 5, 61, 0.6, 1.4 * st(cv, 4, 2, 3, 62))
    crack = furrows(cv, 13, 2, 63, 26.0, 0.6)
    z = 0.007 * fib + 0.016 * crack + 0.008 * cv.noise(0.4, 3, 64)
    cv.h += S.wrap_blur(z, 0.8)
    cv.c[:] = np.clip(grade(k, 0.5 * fib + 0.6 * crack, "#4b4238", "#b3a894", "#8a7458", 1.0) * (1 + 0.4 * fib)[..., None], 0.004, 0.9)
    cv.r[:] = 0.82
    k.finish("deadwood", 0.03, 0.9, 0.5, strength=0.95)


def mossy():
    k = Kit(1.6, 208)
    cv = k.cv
    f = furrows(cv, 11, 4, 71, 7.0, 0.8)
    z = 0.030 * f ** 0.8 + 0.006 * st(cv, 50, 9, 4, 72)
    cv.h += S.wrap_blur(z, 1.0)
    cv.c[:] = np.clip(grade(k, f, "#2c241c", "#70604e", "#5a4c36", 1.0), 0.004, 0.9)
    cv.r[:] = 0.93
    m = np.clip(0.55 + 1.6 * cv.noise(0.4, 4, 73) + 0.4 * (f - 0.5), 0, 1)
    pal = G.MOSS
    k.strokes(70000, 0.016, 0.0017, pal * 0.9, bend=0.5, arch=0.35, rough=0.93, settle=0.55, bury=0.0, mask=m)
    k.strokes(16000, 0.018, 0.0016, pal * 1.25, bend=0.5, arch=0.4, rough=0.93, settle=0.8, bury=0.0, mask=m ** 2)
    k.finish("mossy", 0.03, 0.7, 0.45, strength=0.85)


def main():
    G.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/bark")
    for n in sys.argv[1:] or LAYERS:
        t0 = time.time()
        globals()[n]()
        print("    %.1f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
