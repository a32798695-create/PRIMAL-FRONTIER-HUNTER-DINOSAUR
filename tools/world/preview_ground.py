#!/usr/bin/env python3
"""Lights the ground sets with a low sun to judge them: preview_ground.py out.png name [name...] (each tile shown 1.5 x 1.5)"""
import os
import sys

import numpy as np
from PIL import Image

from splat import linear, srgb

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/ground")


def lit(name, rep=1.5, size=700):
    a = np.asarray(Image.open(os.path.join(DIR, name + "_a.png")), np.float32) / 255
    b = np.asarray(Image.open(os.path.join(DIR, name + "_b.png")), np.float32) / 255
    col = linear(a[..., :3])
    nx, nz = b[..., 0] * 2 - 1, b[..., 1] * 2 - 1
    ny = np.sqrt(np.clip(1 - nx * nx - nz * nz, 0.02, 1))
    s = np.array([0.62, 0.55, -0.56])
    s /= np.linalg.norm(s)
    d = np.clip(nx * s[0] + ny * s[1] + nz * s[2], 0, 1)
    h = s + np.array([0, 1, 0])
    h /= np.linalg.norm(h)
    r = b[..., 2]
    nh = np.clip(nx * h[0] + ny * h[1] + nz * h[2], 0, 1)
    a2 = np.clip(r, 0.05, 1) ** 4
    sp = a2 / (np.pi * (nh * nh * (a2 - 1) + 1) ** 2) * 0.04 * 0.6
    ao = b[..., 3]
    sky = np.array([0.55, 0.68, 0.85]) * 0.65
    sun = np.array([1.0, 0.9, 0.72]) * 2.7
    c = col * (d[..., None] * sun * (0.35 + 0.65 * ao[..., None]) + ao[..., None] * sky) + sp[..., None] * sun * d[..., None]
    c = 1 - np.exp(-c * 1.35)
    n = int(rep * a.shape[0])
    c = np.tile(c, (2, 2, 1))[:n, :n]
    return Image.fromarray((srgb(c) * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)


names = sys.argv[2:]
cols = min(len(names), 3)
rows = (len(names) + cols - 1) // cols
size = 700 if len(names) > 1 else 1100
sheet = Image.new("RGB", (cols * size, rows * size))
for i, n in enumerate(names):
    sheet.paste(lit(n, 1.5 if len(names) > 1 else 1.0, size), ((i % cols) * size, (i // cols) * size))
sheet.save(sys.argv[1])
