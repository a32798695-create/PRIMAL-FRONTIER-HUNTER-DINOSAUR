"""Deterministic gradient noise for the world generator (numba). Every function takes metres or any other unit and an
integer seed; `period` > 0 makes the lattice repeat, which the texture generators use for seamless tiles."""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "3")
import numpy as np
from numba import njit, prange

_C = 0.7071067811865476


@njit(inline="always")
def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return h ^ (h >> 13)


@njit(inline="always")
def rand01(ix, iy, seed):
    return _hash(ix, iy, seed) / 4294967295.0


@njit(inline="always")
def _grad(h, x, y):
    k = h & 7
    if k == 0:
        return x
    if k == 1:
        return -x
    if k == 2:
        return y
    if k == 3:
        return -y
    if k == 4:
        return (x + y) * _C
    if k == 5:
        return (x - y) * _C
    if k == 6:
        return (-x + y) * _C
    return (-x - y) * _C


@njit(inline="always")
def perlin(x, y, seed, period=0):
    """Gradient noise, about -1..1."""
    fx = np.floor(x)
    fy = np.floor(y)
    ix = int(fx)
    iy = int(fy)
    dx = x - fx
    dy = y - fy
    ix1 = ix + 1
    iy1 = iy + 1
    if period > 0:
        ix = ix % period
        iy = iy % period
        ix1 = ix1 % period
        iy1 = iy1 % period
    u = dx * dx * dx * (dx * (dx * 6.0 - 15.0) + 10.0)
    v = dy * dy * dy * (dy * (dy * 6.0 - 15.0) + 10.0)
    a = _grad(_hash(ix, iy, seed), dx, dy)
    b = _grad(_hash(ix1, iy, seed), dx - 1.0, dy)
    c = _grad(_hash(ix, iy1, seed), dx, dy - 1.0)
    d = _grad(_hash(ix1, iy1, seed), dx - 1.0, dy - 1.0)
    return 1.5 * ((a + (b - a) * u) * (1.0 - v) + (c + (d - c) * u) * v)


@njit(inline="always")
def fbm1(x, y, octaves, seed, period=0, gain=0.5):
    amp = 1.0
    norm = 0.0
    total = 0.0
    p = period
    for o in range(octaves):
        total += amp * perlin(x, y, seed + o * 101, p)
        norm += amp
        amp *= gain
        x *= 2.0
        y *= 2.0
        p *= 2
    return total / norm


@njit(inline="always")
def ridged1(x, y, octaves, seed, period=0, gain=0.5):
    """Sharp crests, 0..1, detail grows on the crests (Musgrave)."""
    amp = 0.5
    norm = 0.0
    total = 0.0
    weight = 1.0
    p = period
    for o in range(octaves):
        n = 1.0 - abs(perlin(x, y, seed + o * 97, p))
        n = n * n * weight
        weight = min(max(n * 1.8, 0.0), 1.0)
        total += n * amp
        norm += amp
        amp *= gain
        x *= 2.0
        y *= 2.0
        p *= 2
    return total / norm


@njit(inline="always")
def worley1(x, y, seed, period=0):
    """Distance to the nearest and second nearest jittered point and the id of the nearest."""
    ix = int(np.floor(x))
    iy = int(np.floor(y))
    f1 = 9.0
    f2 = 9.0
    best = 0
    for j in range(-1, 2):
        for i in range(-1, 2):
            cx = ix + i
            cy = iy + j
            hx = cx % period if period > 0 else cx
            hy = cy % period if period > 0 else cy
            h = _hash(hx, hy, seed)
            px = cx + (h & 0xFFFF) / 65535.0
            py = cy + ((h >> 16) & 0xFFFF) / 65535.0
            d = np.sqrt((px - x) ** 2 + (py - y) ** 2)
            if d < f1:
                f2 = f1
                f1 = d
                best = h
            elif d < f2:
                f2 = d
    return f1, f2, best


@njit(parallel=True, cache=True)
def fbm(X, Y, scale, octaves, seed, gain=0.5):
    """Fractal noise over coordinate arrays; `scale` is the size of the largest features."""
    out = np.empty(X.shape, np.float32)
    f = 1.0 / scale
    for i in prange(X.shape[0]):
        for j in range(X.shape[1]):
            out[i, j] = fbm1(X[i, j] * f, Y[i, j] * f, octaves, seed, 0, gain)
    return out


@njit(parallel=True, cache=True)
def ridged(X, Y, scale, octaves, seed, gain=0.5):
    out = np.empty(X.shape, np.float32)
    f = 1.0 / scale
    for i in prange(X.shape[0]):
        for j in range(X.shape[1]):
            out[i, j] = ridged1(X[i, j] * f, Y[i, j] * f, octaves, seed, 0, gain)
    return out


@njit(parallel=True, cache=True)
def worley(X, Y, scale, seed):
    f1 = np.empty(X.shape, np.float32)
    f2 = np.empty(X.shape, np.float32)
    ident = np.empty(X.shape, np.float32)
    f = 1.0 / scale
    for i in prange(X.shape[0]):
        for j in range(X.shape[1]):
            a, b, h = worley1(X[i, j] * f, Y[i, j] * f, seed, 0)
            f1[i, j] = a
            f2[i, j] = b
            ident[i, j] = (h % 65521) / 65521.0
    return f1, f2, ident


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return a + (b - a) * t


def smin(a, b, k):
    """Polynomial smooth minimum with blend width k."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)
