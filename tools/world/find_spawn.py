#!/usr/bin/env python3
"""Where a hunter can start: inside the camp, with a free lane ahead and the fire in view. find_spawn.py [camp] [lane metres]"""
import json
import os
import sys

import wnoise  # noqa: F401
import numpy as np

import camps
from plantmesh import SCRATCH

name, lane = (sys.argv + ["main_camp", "46"])[1:3] if len(sys.argv) < 3 else sys.argv[1:3]
lane = float(lane)
c = camps.CAMPS[name]
_n, cx, cz, *_ = camps.PAD[c["origin"]]
places = json.load(open(os.path.join(SCRATCH, "places/places.json")))
tr = np.fromfile(os.path.join(SCRATCH, "world/pack/trunks.bin"), "<f4").reshape(-1, 3)
tr = tr[np.hypot(tr[:, 0] - cx, tr[:, 1] - cz) < 90]
ob = np.concatenate([np.array(places[name]["blocks"]), tr]) - [cx, cz, 0]
fx, fz = next((p[1], p[2]) for p in c["props"] if p[0] == "campfire")
best = []
for x in np.arange(-22, 23, 1.0):
    for z in np.arange(-22, 27, 1.0):
        d = np.hypot(ob[:, 0] - x, ob[:, 1] - z) - ob[:, 2]
        if d.min() < 1.1 or np.hypot(x - fx, z - fz) < 5:
            continue
        for yaw in range(0, 360, 5):
            a = np.radians(yaw)
            f = np.array([-np.sin(a), -np.cos(a)])
            rel = ob[:, :2] - [x, z]
            along, off = rel @ f, np.abs(rel @ [f[1], -f[0]])
            hit = (along > 0) & (along < lane) & (off < ob[:, 2] + 0.65)
            if hit.any():
                continue
            to = np.array([fx - x, fz - z])
            r = np.hypot(*to)
            ang = np.degrees(np.arccos(np.clip(to @ f / r, -1, 1)))
            near = ((along > 3) & (along < 30) & (off < along * 0.8)).sum()
            best.append((-abs(ang - 24) * 0.5 - abs(r - 11) * 0.6 + min(near, 90) * 0.12, x, z, yaw, round(ang), round(r, 1), int(near)))
best.sort(reverse=True)
for b in best[:8]:
    print(b)
