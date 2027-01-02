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


def cloudy(n, size, rng):
    """Repeating noise without preferred directions; size = width of a spot in pixels."""
    return spread(ndimage.gaussian_filter(rng.standard_normal((n, n)), size, mode="wrap"))


def beams():
    """r: openings between crowns, g: small gaps between twigs."""
    rng = np.random.default_rng(8)
    n = 256
    r = smoothstep(0.64, 0.93, cloudy(n, 9.0, rng) * 0.86 + cloudy(n, 3.0, rng) * 0.14)
    g = smoothstep(0.42, 0.80, cloudy(n, 4.2, rng) * 0.8 + cloudy(n, 1.8, rng) * 0.2)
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


# --- Drawing helpers ------------------------------------------------------------------------------------------------------

def spline(points, n=24):
    """Closed Catmull-Rom curve through the points."""
    p = np.array(points, dtype=float)
    out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.vstack(out)


def mask(points, n):
    """Anti-aliased filled shape, points in 0..1, y up."""
    k = 4
    im = Image.new("L", (n * k, n * k))
    ImageDraw.Draw(im).polygon([(x * n * k, (1 - y) * n * k) for x, y in points], fill=255)
    return np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0


def lines(segments, n, width):
    k = 4
    im = Image.new("L", (n * k, n * k))
    d = ImageDraw.Draw(im)
    for seg in segments:
        d.line([(x * n * k, (1 - y) * n * k) for x, y in seg], fill=255, width=max(int(width * n * k), 1), joint="curve")
    return np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.0


def spill(rgb, a):
    """Carries colour under the transparent border, so that mip maps do not darken the edge."""
    hard = a > 0.5
    if not hard.any():
        return rgb
    idx = ndimage.distance_transform_edt(~hard, return_distances=False, return_indices=True)
    return rgb[idx[0], idx[1]]


def save(name, rgb, a):
    img = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))


# --- Rain -----------------------------------------------------------------------------------------------------------------

def rain():
    """rain_drop: one streak. rain_veil: many thin ones for the distance, repeats in both directions. Alpha only, white."""
    rng = np.random.default_rng(3)
    y, x = np.linspace(0, 1, 128), np.arange(16)
    core = np.exp(-(((x - 7.5) / 3.0) ** 2))
    along = smoothstep(0, 0.25, y) * (1 - smoothstep(0.55, 1.0, y)) * 0.8 + 0.2 * np.exp(-(((y - 0.3) / 0.06) ** 2))
    save("rain_drop.png", np.ones((128, 16, 3)), along[:, None] * core[None, :])
    n = 256
    a = np.zeros((n, n))
    yy, xx = np.linspace(0, 1, n, endpoint=False), np.arange(n)
    for _ in range(60):
        cx, cy, ln, wd, st = rng.uniform(0, n), rng.random(), rng.uniform(0.07, 0.2), rng.uniform(0.6, 1.1), rng.uniform(0.2, 0.8)
        fade = np.clip(1 - np.abs((yy - cy + 0.5) % 1.0 - 0.5) / ln, 0, 1) ** 0.8
        dx = (xx - cx + n / 2) % n - n / 2
        a += st * fade[:, None] * np.exp(-((dx / wd) ** 2))[None, :]
    save("rain_veil.png", np.ones((n, n, 3)), np.clip(a, 0, 1))


def splash():
    """Four moments of a drop that hits the ground: crown opens, throws droplets, sinks."""
    rng = np.random.default_rng(12)
    n = 128
    out = np.zeros((n, n * 4))
    yy, xx = np.mgrid[0:n, 0:n]
    px, py = (xx + 0.5) / n * 2 - 1, 1 - (yy + 0.5) / n
    for f in range(4):
        t = (f + 0.6) / 4
        a = np.zeros((n, n))
        r = 0.18 + 0.55 * t
        rim = 0.05 + 0.55 * t * (1 - t) * 1.6
        # ring seen from the side
        a += np.exp(-(((np.hypot(px, (py - 0.05) * 4.5) - r) / 0.10) ** 2)) * 0.55 * (1 - t) ** 0.7
        for k in range(11):
            ang = rng.uniform(0, 2 * np.pi)
            bx = np.cos(ang) * r
            top = 0.06 + rim * rng.uniform(0.6, 1.25)
            lean = bx * 0.35
            d = np.abs(px - bx - lean * (py / top)) / (0.030 * (1 - 0.6 * np.clip(py / top, 0, 1)) + 0.006)
            a += np.exp(-(d**2)) * (py < top) * (py > 0.02) * 0.5 * (1 - t) ** 0.8
            dx, dy = bx * (1.35 + 0.3 * t), top + 0.10 * t + rng.uniform(0, 0.10)
            a += np.exp(-(((px - dx) ** 2 + (py - dy) ** 2) / 0.0011)) * 0.95 * (1 - 0.55 * t)
        out[:, f * n:(f + 1) * n] = np.clip(a, 0, 1)
    save("splash.png", np.ones((n, n * 4, 3)), out)


# --- Leaves ---------------------------------------------------------------------------------------------------------------

def leaves():
    """Four leaves of the forest: ginkgo fan, broad leaf, willow leaf, fern leaflet."""
    n = 256
    rng = np.random.default_rng(21)
    sheet_rgb, sheet_a = np.zeros((n * 2, n * 2, 3)), np.zeros((n * 2, n * 2))
    noise = tiling_noise(n, 6, rng, 4, 0.55)

    fan = [(0.50, 0.30)] + [(0.5 + 0.44 * np.sin(a) * (1 - 0.05 * np.cos(a * 9)), 0.34 + 0.50 * np.cos(a) * (1 - 0.16 * np.exp(-((a / 0.10) ** 2))) + 0.02 * np.cos(a * 14)) for a in np.linspace(-1.25, 1.25, 27)]
    fan_lines = [[(0.5, 0.30), (0.5 + 0.42 * np.sin(a), 0.34 + 0.47 * np.cos(a))] for a in np.linspace(-1.2, 1.2, 34)]
    broad = spline([(0.50, 0.08), (0.24, 0.26), (0.17, 0.52), (0.32, 0.80), (0.50, 0.96), (0.68, 0.80), (0.83, 0.52), (0.76, 0.26)])
    broad_lines = [[(0.5, 0.05), (0.5, 0.94)]] + [[(0.5, y), (0.5 + s * 0.31 * np.sin(np.pi * np.clip((y - 0.02) / 0.9, 0, 1)) ** 0.8, y + 0.13)] for y in np.linspace(0.16, 0.78, 8) for s in (1, -1)]
    willow = spline([(0.50, 0.04), (0.41, 0.24), (0.39, 0.52), (0.45, 0.82), (0.50, 0.98), (0.55, 0.82), (0.61, 0.52), (0.59, 0.24)])
    willow_lines = [[(0.5, 0.03), (0.5, 0.97)]] + [[(0.5, y), (0.5 + s * 0.10, y + 0.09)] for y in np.linspace(0.12, 0.84, 13) for s in (1, -1)]
    fern = np.zeros((n, n))
    fern_mid = [[(0.5, 0.03), (0.5, 0.97)]]
    for y in np.linspace(0.14, 0.92, 13):
        ln = 0.34 * np.sin(np.pi * np.clip((1.02 - y) / 1.0, 0, 1)) ** 0.75
        for s in (1, -1):
            fern = np.maximum(fern, mask(spline([(0.5, y - 0.020), (0.5 + s * ln * 0.55, y + 0.008), (0.5 + s * ln, y + 0.055), (0.5 + s * ln * 0.5, y + 0.050), (0.5, y + 0.022)], 8), n))
    stalk = lines([[(0.5, 0.02), (0.5, 0.32)]], n, 0.018)
    items = [
        (np.maximum(mask(fan, n), stalk), lines(fan_lines, n, 0.004), (0.80, 0.62, 0.16), (0.60, 0.55, 0.14)),
        (np.maximum(mask(broad, n), lines([[(0.5, 0.0), (0.5, 0.2)]], n, 0.016)), lines(broad_lines, n, 0.008), (0.50, 0.30, 0.10), (0.38, 0.36, 0.11)),
        (mask(willow, n), lines(willow_lines, n, 0.006), (0.52, 0.50, 0.17), (0.66, 0.54, 0.20)),
        (np.maximum(fern, lines(fern_mid, n, 0.012)), lines(fern_mid, n, 0.010), (0.34, 0.26, 0.11), (0.30, 0.34, 0.12)),
    ]
    for i, (a, veins, c1, c2) in enumerate(items):
        t = smoothstep(0.35, 0.65, noise)[..., None]
        rgb = np.array(c1) * t + np.array(c2) * (1 - t)
        rgb = rgb * (0.86 + 0.28 * np.roll(noise, 60, 0)[..., None]) * (1 + 0.20 * veins[..., None])
        edge = ndimage.gaussian_filter(a, 5)[..., None]
        rgb = rgb * (0.72 + 0.28 * smoothstep(0.45, 0.95, edge))
        spots = smoothstep(0.80, 0.90, spread(np.roll(noise, 99, 1)))[..., None]
        rgb = rgb * (1 - 0.45 * spots)
        y0, x0 = (i // 2) * n, (i % 2) * n
        sheet_rgb[y0:y0 + n, x0:x0 + n] = spill(rgb, a)
        sheet_a[y0:y0 + n, x0:x0 + n] = a
    save("leaves.png", sheet_rgb, sheet_a)


# --- Insects ---------------------------------------------------------------------------------------------------------------

def wings():
    """Right wings of four insects, the body runs along the left edge: three lacewings of the age of dinosaurs and a dragonfly."""
    n = 256
    rng = np.random.default_rng(31)
    yy, xx = np.mgrid[0:n, 0:n]
    px, py = (xx + 0.5) / n, 1 - (yy + 0.5) / n
    fore = spline([(0.00, 0.50), (0.12, 0.72), (0.42, 0.95), (0.80, 0.98), (0.95, 0.86), (0.82, 0.62), (0.46, 0.48), (0.05, 0.46)])
    hind = spline([(0.00, 0.50), (0.30, 0.50), (0.66, 0.46), (0.80, 0.28), (0.66, 0.08), (0.38, 0.04), (0.14, 0.20), (0.02, 0.40)])
    fan_f = [[(0.01, 0.49), (0.01 + np.cos(a) * 1.1, 0.49 + np.sin(a) * 1.1)] for a in np.linspace(0.06, 0.98, 11)]
    fan_h = [[(0.01, 0.48), (0.01 + np.cos(a) * 1.0, 0.48 + np.sin(a) * 1.0)] for a in np.linspace(-1.25, 0.0, 10)]
    sheet_rgb, sheet_a = np.zeros((n * 2, n * 2, 3)), np.zeros((n * 2, n * 2))
    palettes = [((0.86, 0.45, 0.10), (0.10, 0.06, 0.04), (0.95, 0.85, 0.62)), ((0.90, 0.84, 0.58), (0.34, 0.22, 0.10), (0.98, 0.95, 0.85)), ((0.24, 0.42, 0.66), (0.05, 0.06, 0.10), (0.75, 0.86, 0.95))]
    grain = tiling_noise(n, 16, rng, 3, 0.5)
    for i, (base, dark, light) in enumerate(palettes):
        mf, mh = mask(fore, n), mask(hind, n)
        a = np.maximum(mf, mh)
        inner = np.minimum(1, ndimage.distance_transform_edt(a > 0.5) / (n * 0.10))
        veins = np.maximum(lines(fan_f, n, 0.006) * mf, lines(fan_h, n, 0.006) * mh)
        rgb = np.array(base) * (0.80 + 0.35 * grain[..., None])
        rgb = rgb * inner[..., None] ** 0.35 + np.array(dark) * (1 - inner[..., None] ** 0.35)
        rgb = rgb * (1 - 0.75 * veins[..., None]) + np.array(dark) * 0.75 * veins[..., None]
        # eye spots frighten small hunters
        for cx, cy, r in ((0.66, 0.80, 0.085), (0.52, 0.24, 0.075)):
            d = np.hypot(px - cx, py - cy) / r
            ring = smoothstep(1.25, 1.05, d)[..., None]
            rgb = rgb * (1 - ring) + np.array(dark) * ring
            mid = smoothstep(0.92, 0.80, d)[..., None]
            rgb = rgb * (1 - mid) + np.array(light) * mid
            core = smoothstep(0.58, 0.46, d)[..., None]
            rgb = rgb * (1 - core) + np.array(dark) * core
        dots = np.zeros((n, n))
        rim = (1 - smoothstep(0.25, 0.45, inner)) * a
        for ang in np.linspace(0.05, 0.95, 9):
            k = int(ang * (len(fore) - 1) * 0.55) + len(fore) // 6
            x, y = fore[k] * 0.94 + np.array([0.02, 0.03])
            dots = np.maximum(dots, smoothstep(0.016, 0.009, np.hypot(px - x, py - y)))
        rgb = rgb * (1 - (dots * rim)[..., None]) + np.array(light) * (dots * rim)[..., None]
        sheet_rgb[(i // 2) * n:(i // 2 + 1) * n, (i % 2) * n:(i % 2 + 1) * n] = spill(rgb, a)
        sheet_a[(i // 2) * n:(i // 2 + 1) * n, (i % 2) * n:(i % 2 + 1) * n] = a
    f = spline([(0.00, 0.55), (0.20, 0.64), (0.60, 0.76), (0.93, 0.80), (0.98, 0.75), (0.86, 0.66), (0.50, 0.57), (0.10, 0.52)])
    h = spline([(0.00, 0.47), (0.25, 0.49), (0.62, 0.46), (0.92, 0.40), (0.95, 0.34), (0.74, 0.27), (0.38, 0.30), (0.08, 0.41)])
    mf, mh = mask(f, n), mask(h, n)
    net = [[(x, 0), (x + 0.10, 1)] for x in np.linspace(-0.1, 1.0, 46)]
    veins = np.maximum(lines([[(0, 0.54), (0.5, 0.68), (0.97, 0.78)], [(0, 0.535), (0.5, 0.62), (0.9, 0.70)], [(0, 0.48), (0.5, 0.44), (0.94, 0.37)], [(0, 0.47), (0.4, 0.37), (0.80, 0.30)]], n, 0.008), 0.55 * lines(net, n, 0.0035))
    outline = np.maximum(lines([[tuple(q) for q in f]], n, 0.010), lines([[tuple(q) for q in h]], n, 0.010))
    a = np.maximum(mf, mh)
    stigma = np.maximum(np.exp(-(((px - 0.84) / 0.045) ** 2 + ((py - 0.772) / 0.014) ** 2)), np.exp(-(((px - 0.83) / 0.045) ** 2 + ((py - 0.395) / 0.014) ** 2)))
    ink = np.clip(np.maximum(veins, outline) + stigma, 0, 1)
    rgb = np.array((0.62, 0.72, 0.70)) * (1 - ink[..., None]) + np.array((0.10, 0.08, 0.05)) * ink[..., None]
    sheet_rgb[n:, n:] = spill(rgb, a)
    sheet_a[n:, n:] = a * np.clip(0.34 + 0.66 * ink, 0, 1)
    save("wings.png", sheet_rgb, sheet_a)


if __name__ == "__main__":
    beams()
    dots()
    rain()
    splash()
    leaves()
    wings()
    print("written", sorted(f for f in os.listdir(OUT) if f.endswith(".png")))
