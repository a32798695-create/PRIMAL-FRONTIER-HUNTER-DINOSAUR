#!/usr/bin/env python3
"""Small seamless normal map with pebbly micro scales that the hide shader lays over every dinosaur at close range."""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dinolib.tex import save

N = 512


def pebbles(count, seed):
    rng = np.random.default_rng(seed)
    p = rng.random((count, 2))
    y, x = np.mgrid[0:N, 0:N]
    q = np.stack([(x + .5) / N, (y + .5) / N], -1).reshape(-1, 2)
    for _ in range(6):
        _, i = cKDTree(p, boxsize=1).query(q, workers=4)
        ref = p[i]
        d = (q - ref + .5) % 1.0 - .5
        n = np.bincount(i, minlength=count)
        p = (p + np.stack([np.bincount(i, d[:, k], count) for k in range(2)], 1) / np.maximum(n, 1)[:, None]) % 1.0
    d, i = cKDTree(p, boxsize=1).query(q, k=2, workers=4)
    e = np.clip((d[:, 1] - d[:, 0]) / (d[:, 1] + d[:, 0]) / .42, 0, 1)
    return ((1 - (1 - e) ** 2) * (.6 + .4 * rng.random(count)[i[:, 0]])).reshape(N, N)


h = pebbles(900, 1) * 1.0 + pebbles(5200, 2) * .30
h += gaussian_filter(np.random.default_rng(3).standard_normal((N, N)), 1.4, mode="wrap") * .35
h = gaussian_filter(h, .7, mode="wrap") * 2.4
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5
gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * .5
n = np.stack([-gx, -gy, np.ones_like(h)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
out = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets/textures/dinosaurs/common/skin_detail_normal.webp")
save(out, n * .5 + .5, quality=95)
print(out, os.path.getsize(out))
