"""Fast 3D noise (numba). Inputs are N x 3 float32 arrays, outputs N float32 in about -1..1 unless noted."""
import math

import numba as nb
import numpy as np

nb.set_num_threads(min(3, nb.config.NUMBA_DEFAULT_NUM_THREADS))


@nb.njit(inline="always")
def _hash(x, y, z, seed):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return (h ^ (h >> 15)) & 0xFFFFFFFF


@nb.njit(inline="always")
def _grad(h, x, y, z):
    k = h & 15
    u = x if k < 8 else y
    v = y if k < 4 else (x if k in (12, 14) else z)
    return (u if (k & 1) == 0 else -u) + (v if (k & 2) == 0 else -v)


@nb.njit(inline="always")
def _perlin(x, y, z, seed):
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    xf, yf, zf = x - xi, y - yi, z - zi
    xi, yi, zi = int(xi), int(yi), int(zi)
    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
    v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    w = zf * zf * zf * (zf * (zf * 6 - 15) + 10)
    g000 = _grad(_hash(xi, yi, zi, seed), xf, yf, zf)
    g100 = _grad(_hash(xi + 1, yi, zi, seed), xf - 1, yf, zf)
    g010 = _grad(_hash(xi, yi + 1, zi, seed), xf, yf - 1, zf)
    g110 = _grad(_hash(xi + 1, yi + 1, zi, seed), xf - 1, yf - 1, zf)
    g001 = _grad(_hash(xi, yi, zi + 1, seed), xf, yf, zf - 1)
    g101 = _grad(_hash(xi + 1, yi, zi + 1, seed), xf - 1, yf, zf - 1)
    g011 = _grad(_hash(xi, yi + 1, zi + 1, seed), xf, yf - 1, zf - 1)
    g111 = _grad(_hash(xi + 1, yi + 1, zi + 1, seed), xf - 1, yf - 1, zf - 1)
    a = g000 + u * (g100 - g000)
    b = g010 + u * (g110 - g010)
    c = g001 + u * (g101 - g001)
    d = g011 + u * (g111 - g011)
    e = a + v * (b - a)
    f = c + v * (d - c)
    return e + w * (f - e)


@nb.njit(parallel=True, fastmath=True)
def _fbm(p, sx, sy, sz, octaves, lac, gain, seed, ridged):
    n = p.shape[0]
    out = np.empty(n, np.float32)
    norm = 0.0
    a = 1.0
    for _ in range(octaves):
        norm += a
        a *= gain
    for i in nb.prange(n):
        x, y, z = p[i, 0] * sx, p[i, 1] * sy, p[i, 2] * sz
        amp, tot = 1.0, 0.0
        for o in range(octaves):
            v = _perlin(x, y, z, seed + o * 17)
            if ridged:
                v = 1.0 - 2.0 * abs(v)
            tot += v * amp
            amp *= gain
            x, y, z = x * lac + 13.7, y * lac + 7.3, z * lac + 3.1
        out[i] = tot / norm
    return out


def fbm(p, scale=(1, 1, 1), octaves=4, lac=2.03, gain=0.5, seed=0, ridged=False):
    """Fractal gradient noise. scale: cycles per metre for each axis (number or triple)."""
    if np.isscalar(scale):
        scale = (scale, scale, scale)
    v = _fbm(np.ascontiguousarray(p, np.float64), *map(float, scale), octaves, lac, gain, seed, ridged)
    return v if ridged else v * 1.6


@nb.njit(parallel=True, fastmath=True)
def _cells(p, sx, sy, sz, seed, jitter):
    n = p.shape[0]
    f1 = np.empty(n, np.float32)
    f2 = np.empty(n, np.float32)
    cid = np.empty(n, np.float32)
    for i in nb.prange(n):
        x, y, z = p[i, 0] * sx, p[i, 1] * sy, p[i, 2] * sz
        xi, yi, zi = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
        d1, d2, best = 9.0, 9.0, 0
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    h = _hash(xi + a, yi + b, zi + c, seed)
                    jx = (h & 1023) / 1023.0
                    jy = ((h >> 10) & 1023) / 1023.0
                    jz = ((h >> 20) & 1023) / 1023.0
                    dx = xi + a + 0.5 + (jx - 0.5) * jitter - x
                    dy = yi + b + 0.5 + (jy - 0.5) * jitter - y
                    dz = zi + c + 0.5 + (jz - 0.5) * jitter - z
                    d = dx * dx + dy * dy + dz * dz
                    if d < d1:
                        d2 = d1
                        d1 = d
                        best = h
                    elif d < d2:
                        d2 = d
        f1[i] = math.sqrt(d1)
        f2[i] = math.sqrt(d2)
        cid[i] = (best & 0xFFFF) / 65535.0
    return f1, f2, cid


def cells(p, scale, seed=0, jitter=1.0):
    """Worley noise: distance to the nearest and second nearest point and a random id 0..1 of the cell."""
    if np.isscalar(scale):
        scale = (scale, scale, scale)
    return _cells(np.ascontiguousarray(p, np.float64), *map(float, scale), seed, jitter)


def smooth(a, b, x):
    """smoothstep that also accepts a > b"""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    """Blends scalars or colours (rows of 3) by a mask."""
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    t = np.asarray(t, np.float32)
    if (a.ndim and a.shape[-1] == 3) or (b.ndim and b.shape[-1] == 3):
        t = t[..., None]
    return a + (b - a) * t
