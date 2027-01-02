"""Gradient noise in rest-pose space (numba). Values are roughly -1..1."""
import numpy as np
from numba import njit, prange


@njit(cache=True, inline="always")
def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return (h ^ (h >> 15)) & 0xFFFFFFFF


@njit(cache=True, inline="always")
def _grad(h, x, y, z):
    h &= 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h == 12 or h == 14 else z)
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)


@njit(cache=True, parallel=True)
def perlin(p, seed=0):
    n = p.shape[0]
    out = np.empty(n, dtype=np.float32)
    for i in prange(n):
        x, y, z = p[i, 0], p[i, 1], p[i, 2]
        ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        fx, fy, fz = x - ix, y - iy, z - iz
        u = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
        v = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
        w = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)
        r = 0.0
        for dz in range(2):
            wz = w if dz else 1.0 - w
            for dy in range(2):
                wy = (v if dy else 1.0 - v) * wz
                for dx in range(2):
                    r += (u if dx else 1.0 - u) * wy * _grad(_hash(ix + dx, iy + dy, iz + dz, seed), fx - dx, fy - dy, fz - dz)
        out[i] = r
    return out


def fbm(p, octaves=4, seed=0, gain=0.5):
    p = np.ascontiguousarray(p, dtype=np.float64)
    a, s, out = 1.0, 0.0, np.zeros(len(p), dtype=np.float32)
    for o in range(octaves):
        out += a * perlin(p * 2.03 ** o + 17.3 * o, seed + o)
        s += a
        a *= gain
    return out / s * 1.45


def ridged(p, octaves=3, seed=0):
    """1 on thin lines, falling to about -0.5 between them."""
    p = np.ascontiguousarray(p, dtype=np.float64)
    a, s, out = 1.0, 0.0, np.zeros(len(p), dtype=np.float32)
    for o in range(octaves):
        out += a * (1.0 - np.abs(perlin(p * 2.07 ** o + 9.1 * o, seed + o)) * 2.6)
        s += a
        a *= 0.5
    return out / s
