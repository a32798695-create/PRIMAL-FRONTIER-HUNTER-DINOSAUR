"""Shared painting helpers for cloth, leather and skin. All lengths in metres."""
import numpy as np

from .noise import fbm, perlin, ridged, worley
from .texlib import mix, smoothstep


def segments_distance(p, poly):
    """Distance from points to a polyline and the arc length of the closest point."""
    poly = np.asarray(poly, dtype=float)
    best = np.full(len(p), 1e9, dtype=np.float32)
    arc = np.zeros(len(p), dtype=np.float32)
    s = 0.0
    for a, b in zip(poly[:-1], poly[1:]):
        d = b - a
        length = float(np.linalg.norm(d))
        u = np.clip(((p - a) @ d) / length**2, 0, 1)
        q = np.linalg.norm(p - (a + u[:, None] * d), axis=1)
        m = q < best
        best[m] = q[m]
        arc[m] = s + u[m] * length
        s += length
    return best, arc


class Layers:
    """Height, colour, roughness, metal and occlusion channels that features are added to."""

    def __init__(self, n, color, rough):
        self.h = np.zeros(n, dtype=np.float32)
        self.c = np.tile(np.asarray(color, dtype=np.float32), (n, 1))
        self.r = np.full(n, rough, dtype=np.float32)
        self.m = np.zeros(n, dtype=np.float32)
        self.ao = np.ones(n, dtype=np.float32)

    def tint(self, color, amount):
        self.c = mix(self.c, np.asarray(color, dtype=np.float32), np.clip(amount, 0, 1)).astype(np.float32)

    def scale(self, factor):
        self.c *= np.asarray(factor, dtype=np.float32)[:, None] if np.ndim(factor) == 1 else factor


def seam(l, dist, arc, mask=None, width=0.0012, depth=0.0005, offset=0.0022, pitch=0.0038, length=0.0026, thread=(0.66, 0.55, 0.38),
         double=True, thick=0.0005):
    """A groove with one or two rows of stitches beside it. dist is unsigned, arc runs along the seam."""
    m = np.ones_like(dist) if mask is None else mask
    g = np.exp(-((dist / (width * 0.6)) ** 2)) * m
    l.h -= depth * g
    l.ao *= 1 - 0.45 * g
    l.scale(1 - 0.35 * g)
    if double:
        x = (dist - offset) / thick
    else:
        x = dist / thick
    k = (np.mod(arc / pitch, 1.0) - 0.5) * pitch / (length * 0.5)
    s = np.clip(1 - x**2 - np.clip(np.abs(k) - 0.75, 0, None) ** 2 * 16, 0, 1) * (np.abs(k) < 1.0) * m
    s = np.sqrt(s)
    hole = np.exp(-(x**2) * 0.5) * np.exp(-((np.abs(k) - 1.15) ** 2) * 30) * m
    l.h += 0.0004 * s - 0.00025 * hole
    l.scale(1 - 0.5 * hole)
    l.tint(thread, s * 0.95)
    l.r += 0.12 * s


def leather(l, p, scale=0.0011, depth=0.00010, seed=1, dark=0.35):
    """Pebbled grain and broad creases."""
    q = p / scale + 0.35 * np.stack([perlin(p / scale * 0.5 + 3, seed), perlin(p / scale * 0.5 + 31, seed), perlin(p / scale * 0.5 + 57, seed)], 1)
    f1, f2, cid = worley(q.astype(np.float64), seed)
    edge = np.clip((f2 - f1) * 2.2, 0, 1)
    l.h += depth * edge**0.6
    l.scale(1 - dark * (1 - edge) ** 2 * 0.8 + 0.06 * (cid - 0.5))
    big = ridged(p / 0.013, 3, seed + 7)
    crease = np.clip(big - 0.62, 0, 1) * 2.0
    l.h -= 0.00022 * crease
    l.scale(1 - 0.22 * crease)
    l.r += 0.06 * (1 - edge) - 0.05 * np.clip(big, 0, 1)
    v = fbm(p / 0.022, 3, seed=seed + 11)
    l.scale(1 + 0.30 * v)


def canvas(l, x, y, pitch=0.0011, depth=0.00007, seed=5):
    """Plain weave along two surface coordinates in metres."""
    a, b = x / pitch, y / pitch
    ia, ib = np.floor(a), np.floor(b)
    over = np.mod(ia + ib, 2)
    fa, fb = a - ia - 0.5, b - ib - 0.5
    warp = np.sqrt(np.clip(1 - (fa * 2.05) ** 2, 0, 1)) * (0.55 + 0.45 * np.cos(fb * np.pi) * over)
    weft = np.sqrt(np.clip(1 - (fb * 2.05) ** 2, 0, 1)) * (0.55 + 0.45 * np.cos(fa * np.pi) * (1 - over))
    h = np.maximum(warp, weft)
    l.h += depth * h
    l.scale(0.80 + 0.26 * h)
    pts = np.stack([ia * 0.37, y / 0.02, np.zeros_like(a)], 1)
    pts2 = np.stack([x / 0.02, ib * 0.37, np.ones_like(a) * 9], 1)
    slub = perlin(pts.astype(np.float64), seed) * over + perlin(pts2.astype(np.float64), seed + 1) * (1 - over)
    l.scale(1 + 0.16 * slub)


def dirt(l, p, amount, color=(0.30, 0.25, 0.18), scale=0.03, seed=21, rough=0.1):
    n = fbm(p / scale, 5, seed=seed) * 1.4 + 0.5
    a = np.clip(amount, 0, 1) * smoothstep(0.25, 0.85, n + np.clip(amount, 0, 1) * 0.35)
    l.tint(color, a)
    l.r += rough * a


__all__ = ["Layers", "seam", "leather", "canvas", "dirt", "segments_distance", "fbm", "perlin", "ridged", "worley", "mix", "smoothstep"]
