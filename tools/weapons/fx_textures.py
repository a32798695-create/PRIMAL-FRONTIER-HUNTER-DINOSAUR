#!/usr/bin/env python3
"""Sprite sheets for muzzle_* and hit_* effects: assets/textures/weapons/fx_sheet.webp (8x8 cells) and fx_flash.webp (4x2 cells).

fx_sheet rows: 0 smoke, 1 dust, 2 rock chips, 3 dirt clods, 4 wood splinters, 5 leaf shreds, 6 water drops and splashes, 7 sparks, rings, hair
Usage: python3 tools/weapons/fx_textures.py
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, rotate, zoom

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gunkit.godot_files import texture_import  # noqa: E402

OUT = os.path.join(HERE, "../../assets/textures/weapons")
S = 128
rng = np.random.default_rng(41)


def grid(n=S):
    a = (np.arange(n) + 0.5) / n * 2 - 1
    return np.meshgrid(a, a)


def fbm(n=S, octaves=5, base=3, seed=None):
    r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30))
    out = np.zeros((n, n))
    amp = 1.0
    for o in range(octaves):
        k = base * 2 ** o + 3
        g = zoom(r.standard_normal((k, k)), (n + 8) / k, order=3)[:n, :n]
        out += g * amp
        amp *= 0.55
    return (out - out.mean()) / out.std()


def puff(seed, hard=0.0):
    x, y = grid()
    r = np.hypot(x, y)
    n = fbm(seed=seed, base=3)
    d = 1.0 - r * 1.18 + n * 0.16
    a = np.clip(d * (1.6 + hard * 3), 0, 1) ** 1.3
    a *= np.clip((1 - r) * 5, 0, 1)
    light = 0.80 + 0.20 * np.clip(-y * 0.7 - x * 0.3 + n * 0.35, -1, 1)
    return np.dstack([light, light, light, a * 0.92])


def polygon_mask(pts, soft=1.0):
    from PIL import ImageDraw
    im = Image.new("L", (S * 4, S * 4), 0)
    ImageDraw.Draw(im).polygon([((p[0] + 1) * S * 2, (p[1] + 1) * S * 2) for p in pts], fill=255)
    return gaussian_filter(np.asarray(im.resize((S, S), Image.LANCZOS)) / 255.0, soft * 0.5)


def chip(tone, k=7, squash=1.0, size=0.62, detail=0.25):
    ang = np.sort(rng.uniform(0, 2 * np.pi, k))
    rad = size * rng.uniform(0.65, 1.0, k)
    pts = [(np.cos(a) * r, np.sin(a) * r * squash) for a, r in zip(ang, rad)]
    m = polygon_mask(pts)
    x, y = grid()
    n = fbm(base=4)
    facet = 0.75 + 0.35 * np.sign(x * rng.uniform(-1, 1) + y * rng.uniform(-1, 1)) * 0.5
    shade = np.clip(facet + n * detail * 0.5 - y * 0.25, 0.2, 1.4)
    col = np.array(tone)[None, None] * shade[..., None]
    return np.dstack([np.clip(col, 0, 1), m])


def splinter():
    w = rng.uniform(0.05, 0.12)
    l = rng.uniform(0.65, 0.9)
    b = rng.uniform(-0.1, 0.1)
    pts = [(-l, 0), (-l * 0.5, w * 0.8 + b), (l * 0.3, w + b), (l, 0.3 * w), (l * 0.4, -w * 0.9 + b), (-l * 0.6, -w * 0.7 + b)]
    m = polygon_mask(pts, 0.6)
    n = zoom(rng.standard_normal((30, 5)), (S / 30, S / 5), order=1)
    col = np.array([0.72, 0.53, 0.33])[None, None] * (0.85 + 0.18 * n)[..., None]
    c = np.dstack([np.clip(col, 0, 1), m])
    return np.clip(rotate(c, rng.uniform(-25, 25), reshape=False, order=1), 0, 1)


def leaf():
    x, y = grid()
    l, w = rng.uniform(0.6, 0.85), rng.uniform(0.22, 0.36)
    t = np.clip((x + l) / (2 * l), 0, 1)
    half = w * np.sin(np.pi * t ** 0.8) * (1 + 0.15 * fbm(base=6))
    m = np.clip((half - np.abs(y)) * 30, 0, 1) * (np.abs(x) < l)
    cut = np.clip((x * rng.uniform(0.3, 1) + y * rng.uniform(-1, 1) + rng.uniform(0.15, 0.6)) * 18 + fbm(base=5) * 2, 0, 1)
    rib = np.exp(-(y / 0.03) ** 2) * 0.25
    tone = np.array([0.30, 0.40, 0.14]) * rng.uniform(0.75, 1.15)
    col = tone[None, None] * (0.95 + 0.15 * fbm(base=5) + rib)[..., None]
    return np.dstack([np.clip(col, 0, 1), m * cut])


def drop(kind):
    x, y = grid()
    if kind < 4:  # stretched drops
        a = np.zeros((S, S))
        for i in range(rng.integers(3, 7)):
            cx, cy, s = rng.uniform(-0.55, 0.55), rng.uniform(-0.6, 0.6), rng.uniform(0.03, 0.11)
            a += np.exp(-(((x - cx) / s) ** 2 + ((y - cy) / (s * 2.2)) ** 2))
        a = np.clip(a * 1.5, 0, 1)
    else:  # a sheet of spray, denser at the bottom
        n = fbm(base=7, octaves=6)
        h = np.clip((1 - np.abs(x) * 1.25), 0, 1) ** 0.6
        a = np.clip((y + h * 1.1 - 0.35 + n * 0.28) * 2.2, 0, 1) * np.clip((0.92 - y) * 1.3, 0, 1) * np.clip((1 - np.abs(x)) * 5, 0, 1)
        a *= 0.45 + 0.55 * np.clip(fbm(base=12, octaves=4) * 0.5 + 0.5, 0, 1)
    l = 0.86 + 0.14 * np.clip(a * 1.2, 0, 1)
    return np.dstack([l * 0.95, l * 0.98, l, a * 0.9])


def special(k):
    x, y = grid()
    r = np.hypot(x, y)
    if k < 3:  # spark: hot core with a tail along x
        a = np.exp(-(y / 0.06) ** 2) * np.clip(1 - np.abs(x) ** 1.5, 0, 1) ** 2
        return np.dstack([np.ones_like(a), 0.72 + 0.28 * a, 0.35 + 0.6 * a, a])
    if k < 5:  # ring on water
        n = fbm(base=5) * 0.03
        a = np.exp(-((r - 0.72 + n) / 0.05) ** 2) + 0.45 * np.exp(-((r - 0.48 + n) / 0.04) ** 2)
        return np.dstack([np.full_like(a, v) for v in (0.92, 0.96, 1.0)] + [np.clip(a, 0, 1) * 0.75])
    a = np.zeros((S, S))  # hair and hide dust
    for i in range(16):
        ang, l, c = rng.uniform(0, np.pi), rng.uniform(0.25, 0.7), rng.uniform(-0.3, 0.3, 2)
        u = (x - c[0]) * np.cos(ang) + (y - c[1]) * np.sin(ang)
        v = -(x - c[0]) * np.sin(ang) + (y - c[1]) * np.cos(ang) + u * u * rng.uniform(-0.6, 0.6)
        a += np.exp(-(v / 0.012) ** 2) * (np.abs(u) < l) * 0.9
    col = np.array([0.33, 0.25, 0.17])
    return np.dstack([np.full_like(a, v) for v in col] + [np.clip(a, 0, 1)])


def flash(k, size=256):
    """0..3 from the front: an irregular star; 4..7 from the side: a tongue pointing to +x."""
    a = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(a, a)
    r = np.hypot(x, y)
    t = np.arctan2(y, x)
    n = fbm(size, base=5, octaves=5)
    if k < 4:
        spikes = np.zeros_like(r)
        for i in range(rng.integers(5, 8)):
            c = rng.uniform(-np.pi, np.pi)
            d = np.angle(np.exp(1j * (t - c)))
            spikes = np.maximum(spikes, np.exp(-(d / rng.uniform(0.09, 0.28)) ** 2) * rng.uniform(0.55, 1.0))
        reach = 0.22 + 0.70 * spikes
        v = np.clip(1.15 - r / reach + n * 0.10, 0, 1.3)
    else:
        u = (x + 1) / 2
        half = 0.50 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.62) * (1 - 0.55 * u) + 0.02
        v = np.clip(1.2 - np.abs(y + n * 0.05) / half + n * 0.14, 0, 1.3) * np.clip((1 - u) * 2.2, 0, 1) * np.clip(u * 14, 0, 1)
    v = v * np.clip((1 - r) * 6, 0, 1) if k < 4 else v
    hot = np.clip(v, 0, 1)
    rgb = np.dstack([np.clip(hot * 1.9, 0, 1), np.clip(hot ** 1.5 * 1.35, 0, 1), np.clip(hot ** 2.8 * 1.25, 0, 1)])
    return np.dstack([rgb, np.clip(hot * 1.4, 0, 1)])


def save(cells, cols, name, q):
    h, w, _ = cells[0].shape
    rows = len(cells) // cols
    sheet = np.zeros((h * rows, w * cols, 4))
    for i, c in enumerate(cells):
        sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = c
    im = Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name), quality=q, alpha_quality=90, method=6, exact=True)
    texture_import(os.path.join(OUT, name), "sprite")
    print(name, im.size, os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")


cells = [puff(100 + i) for i in range(8)]
cells += [puff(200 + i, 0.5) for i in range(8)]
cells += [chip((0.50, 0.48, 0.44), squash=rng.uniform(0.6, 1)) for _ in range(8)]
cells += [chip((0.30, 0.22, 0.15), 9, 0.9, 0.55, 0.5) for _ in range(8)]
cells += [splinter() for _ in range(8)]
cells += [leaf() for _ in range(8)]
cells += [drop(i) for i in range(8)]
cells += [special(i) for i in range(8)]
save(cells, 8, "fx_sheet.webp", 88)
save([flash(i) for i in range(8)], 4, "fx_flash.webp", 90)
