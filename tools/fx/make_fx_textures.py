#!/usr/bin/env python3
"""Textures of the air: gaps in the crowns for light shafts, soft dots, leaves, wings, drops. Writes assets/textures/fx.
Usage: python3 tools/fx/make_fx_textures.py"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "textures", "fx")
os.makedirs(OUT, exist_ok=True)


def tiling_noise(n, cells, rng, octaves=1, gain=0.5):
    """Smooth noise that repeats at the border."""
    total, weight, amp = np.zeros((n, n)), 0.0, 1.0
    for o in range(octaves):
        c = cells * 2**o
        g = rng.random((c, c))
        x = np.arange(n) * c / n
        i = np.floor(x).astype(int)
        f = x - i
        f = f * f * f * (f * (f * 6 - 15) + 10)
        a, b = i % c, (i + 1) % c
        top = g[np.ix_(a, a)] * (1 - f)[None, :] + g[np.ix_(a, b)] * f[None, :]
        low = g[np.ix_(b, a)] * (1 - f)[None, :] + g[np.ix_(b, b)] * f[None, :]
        total += amp * (top * (1 - f)[:, None] + low * f[:, None])
        weight += amp
        amp *= gain
    return total / weight


def spread(v):
    """Even distribution 0..1."""
    order = np.argsort(np.argsort(v.ravel()))
    return (order / (v.size - 1)).reshape(v.shape)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def beams():
    """r: openings between crowns, g: small gaps between twigs."""
    rng = np.random.default_rng(8)
    n = 256
    big = spread(tiling_noise(n, 5, rng, 3, 0.45))
    fine = spread(tiling_noise(n, 11, rng, 2, 0.5))
    r = smoothstep(0.66, 0.90, big)
    g = smoothstep(0.38, 0.72, fine)
    r = ndimage.gaussian_filter(r, 1.2, mode="wrap")
    img = np.stack([r, g, np.zeros_like(r)], -1)
    Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(OUT, "beams.png"))


def dots():
    """Soft dot for dust and glow (alpha only, white)."""
    n = 64
    y, x = np.mgrid[0:n, 0:n]
    d = np.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2)
    a = np.clip(1 - d, 0, 1) ** 1.7
    img = np.zeros((n, n, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(img).save(os.path.join(OUT, "dot.png"))


if __name__ == "__main__":
    beams()
    dots()
    print("written", sorted(os.listdir(OUT)))
