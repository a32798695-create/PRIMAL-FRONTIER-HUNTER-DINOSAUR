"""Vectorised 3D noise for texture painting in rest-pose space (numba)."""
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


@njit(cache=True, inline="always")
def _fade(t):
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


@njit(cache=True, parallel=True)
def perlin(p, seed=0):
    n = p.shape[0]
    out = np.empty(n, dtype=np.float32)
    for i in prange(n):
        x, y, z = p[i, 0], p[i, 1], p[i, 2]
        ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        fx, fy, fz = x - ix, y - iy, z - iz
        u, v, w = _fade(fx), _fade(fy), _fade(fz)
        r = 0.0
        for dz in range(2):
            wz = w if dz else 1.0 - w
            for dy in range(2):
                wy = v if dy else 1.0 - v
                for dx in range(2):
                    wx = u if dx else 1.0 - u
                    r += wx * wy * wz * _grad(_hash(ix + dx, iy + dy, iz + dz, seed), fx - dx, fy - dy, fz - dz)
        out[i] = r
    return out


def fbm(p, octaves=4, lacunarity=2.03, gain=0.5, seed=0):
    p = np.ascontiguousarray(p, dtype=np.float64)
    a, s, out = 1.0, 0.0, np.zeros(len(p), dtype=np.float32)
    for o in range(octaves):
        out += a * perlin(p * lacunarity ** o + 17.3 * o, seed + o)
        s += a
        a *= gain
    return out / s


def ridged(p, octaves=4, seed=0):
    p = np.ascontiguousarray(p, dtype=np.float64)
    a, s, out = 1.0, 0.0, np.zeros(len(p), dtype=np.float32)
    for o in range(octaves):
        out += a * (1.0 - np.abs(perlin(p * 2.07 ** o + 9.1 * o, seed + o)) * 2.0)
        s += a
        a *= 0.5
    return out / s


@njit(cache=True, parallel=True)
def worley(p, seed=0, jitter=0.9):
    """Returns (F1, F2, cell id 0..1)."""
    n = p.shape[0]
    f1 = np.empty(n, dtype=np.float32)
    f2 = np.empty(n, dtype=np.float32)
    cid = np.empty(n, dtype=np.float32)
    for i in prange(n):
        x, y, z = p[i, 0], p[i, 1], p[i, 2]
        ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        a, b, c = 1e9, 1e9, 0
        for dz in range(-1, 2):
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    h = _hash(ix + dx, iy + dy, iz + dz, seed)
                    px = ix + dx + 0.5 + jitter * ((h & 1023) / 1023.0 - 0.5)
                    py = iy + dy + 0.5 + jitter * (((h >> 10) & 1023) / 1023.0 - 0.5)
                    pz = iz + dz + 0.5 + jitter * (((h >> 20) & 1023) / 1023.0 - 0.5)
                    d = (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2
                    if d < a:
                        b = a
                        a = d
                        c = h
                    elif d < b:
                        b = d
        f1[i] = np.sqrt(a)
        f2[i] = np.sqrt(b)
        cid[i] = (c & 4095) / 4095.0
    return f1, f2, cid
