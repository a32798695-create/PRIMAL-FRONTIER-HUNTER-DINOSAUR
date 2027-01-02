#!/usr/bin/env python3
"""Quick look at clips without the engine: python3 tools/dinosaurs/pose.py <species> walk run eat@three death:6 ...
name[@view][:count]; views side, left, front, three, rear, top. Needs the stages geo, tex and anim of build.py."""
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import numpy as np
from PIL import Image

from dinolib import model, view

name = sys.argv[1]
sc, g, rig, m = pickle.load(open(f"{HERE}/out/{name}.pkl", "rb"))
clips = pickle.load(open(f"{HERE}/out/{name}_clips.pkl", "rb")).clips
mesh = model.assemble(m, rig)
tex_file = f"{ROOT}/assets/textures/dinosaurs/{name}/{name}_albedo.webp"
tex = np.asarray(Image.open(tex_file).convert("RGB").resize((1024, 1024)), float) / 255 if os.path.exists(tex_file) else np.full((8, 8, 3), .7)
length = np.ptp(mesh["v"][:, 0])
rows = []
for a in sys.argv[2:]:
    a, _, count = a.partition(":")
    clip, _, v = a.partition("@")
    c = clips[clip]
    n = int(count or 8)
    last = c.rot.shape[0] - 1
    fr = np.round(np.linspace(0, last, n + 1)[:-1] if c.info["loop"] else np.linspace(0, last, n)).astype(int)
    p = view.strip(f"{HERE}/out/_{name}_{clip}_{v}.png", rig, mesh, tex, c, fr, v or "side", length, mark=[f"{clip} {f / 30:.2f}" for f in fr])
    rows.append(Image.open(p))
w = max(r.width for r in rows)
sheet = Image.new("RGB", (w, sum(r.height for r in rows)))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height
out = f"{HERE}/out/{name}_poses.png"
sheet.save(out)
print(out, sheet.size)
