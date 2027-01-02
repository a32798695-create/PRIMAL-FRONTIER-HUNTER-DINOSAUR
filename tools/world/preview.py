#!/usr/bin/env python3
"""Pictures of the land for the map maker: preview.py <step> <out.png> [x0 z0 x1 z1] [sun azimuth]"""
import os
import sys

import numpy as np
from PIL import Image

import layout as L

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/world")


def shade(H, step, az=315.0, alt=40.0, exag=1.3):
    gz, gx = np.gradient(H, step)
    nx, ny, nz = -gx * exag, np.ones_like(H), -gz * exag
    l = np.sqrt(nx * nx + 1 + nz * nz)
    a, e = np.radians(az), np.radians(alt)
    sx, sy, sz = np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)
    return np.clip((nx * sx + ny * sy + nz * sz) / l, 0, 1)


def colours(H):
    stops = np.array([-10, 4, 12, 30, 60, 100, 150, 220, 330], np.float32)
    cols = np.array([[70, 90, 90], [150, 150, 110], [140, 155, 95], [125, 145, 85], [120, 130, 85], [140, 130, 95], [150, 135, 115], [165, 155, 145], [225, 225, 225]], np.float32)
    return np.stack([np.interp(H, stops, cols[:, k]) for k in range(3)], -1)


def main():
    step = float(sys.argv[1])
    d = np.load(os.path.join(OUT, "land_%g.npz" % step))
    H, water = d["H"], d["water"]
    s = shade(H, step)
    img = colours(H) * (0.25 + 0.95 * s[..., None])
    wet = ~np.isnan(water) & (water > H)
    depth = np.where(wet, water - H, 0)
    blue = np.array([40, 92, 110], np.float32) * (0.75 + 0.35 * np.exp(-depth * 0.8))[..., None]
    img = np.where(wet[..., None], blue, img)
    road = d["mask_road"] if "mask_road" in d else 0
    img = img * (1 - 0.6 * road[..., None]) + np.array([190, 150, 95]) * 0.6 * road[..., None]
    if len(sys.argv) >= 7:
        x0, z0, x1, z1 = [float(v) for v in sys.argv[3:7]]
        i0, i1 = int((z0 + L.HALF) / step), int((z1 + L.HALF) / step)
        j0, j1 = int((x0 + L.HALF) / step), int((x1 + L.HALF) / step)
        img = img[i0:i1, j0:j1]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    if max(im.size) < 900:
        k = 1000 / max(im.size)
        im = im.resize((int(im.width * k), int(im.height * k)), Image.BICUBIC)
    im.save(sys.argv[2])


if __name__ == "__main__":
    main()
