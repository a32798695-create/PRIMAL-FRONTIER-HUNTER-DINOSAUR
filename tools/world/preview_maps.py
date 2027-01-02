#!/usr/bin/env python3
"""False-colour check of the painted maps: preview_maps.py <out.png>"""
import os
import sys

import numpy as np
from PIL import Image

from preview import OUT, shade

COL = np.array([[120, 82, 48], [88, 120, 48], [110, 150, 70], [200, 172, 96], [150, 116, 80], [92, 76, 60], [60, 66, 48], [150, 150, 145], [225, 205, 150], [120, 120, 122],
                [176, 92, 62], [132, 74, 44]], np.float32)
TER = np.array([[230, 180, 90], [90, 170, 210], [220, 200, 100], [50, 120, 60], [120, 200, 230], [110, 140, 120], [90, 110, 70], [170, 150, 190], [200, 110, 80], [70, 100, 200]], np.float32)

d = np.load(os.path.join(OUT, "land_1.npz"))
m = np.load(os.path.join(OUT, "maps.npz"))
k = 2
H = d["H"][::k, ::k]
s = shade(H, k)[..., None]
W = m["W"][:, ::k, ::k].astype(np.float32)
a = np.tensordot(W, COL, axes=(0, 0)) * (0.35 + 0.8 * s)
wet = m["depth"][::k, ::k] > 0
a[wet] = a[wet] * 0.35 + np.array([30, 80, 100]) * 0.65
F = m["forest"][::k, ::k, None]
b = TER[m["territory"][::k, ::k]] * (0.4 + 0.7 * s)
b = b * (1 - 0.6 * F) + np.array([10, 60, 20]) * 0.6 * F
b[wet] = [30, 80, 110]
g = np.stack([m["grass_tall"][::k, ::k], m["grass_short"][::k, ::k], m["low_green"][::k, ::k]], -1).astype(np.float32) * 255
img = np.concatenate([a, b], 1)
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(sys.argv[1])
Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(sys.argv[1].replace(".png", "_grass.png"))
