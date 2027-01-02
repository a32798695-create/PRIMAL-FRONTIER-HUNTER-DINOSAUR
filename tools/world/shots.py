#!/usr/bin/env python3
"""Pictures of the bookmarks in tests/world/bookmarks.json:
shots.py [--size 960x540] [--preset 2] [--time 9] [--weather rain] [--sheet name.png] [--frames 3] names...   ("all" for every one)
Single pictures and one contact sheet land in .scratch/shots/."""
import argparse
import json
import os
import subprocess

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
OUT = os.path.join(ROOT, ".scratch/shots")
ap = argparse.ArgumentParser()
ap.add_argument("names", nargs="+")
ap.add_argument("--size", default="960x540")
ap.add_argument("--preset", type=int, default=2)
ap.add_argument("--time", type=float)
ap.add_argument("--weather")
ap.add_argument("--sheet", default="sheet.png")
ap.add_argument("--frames", type=int, default=2)
ap.add_argument("--wait", type=float, default=0.6)
ap.add_argument("--width", type=int, default=1600)
a = ap.parse_args()
marks = json.load(open(os.path.join(ROOT, "tests/world/bookmarks.json")))
names = list(marks) if a.names == ["all"] else a.names
shots = []
for n in names:
    b = marks[n]
    s = dict(out=os.path.join(OUT, "b_%s.png" % n), cam=b["cam"], look=b["look"], ground=b.get("ground", True), fov=b.get("fov", 65), time=a.time if a.time is not None else b["time"], wait=a.wait, frames=a.frames)
    w = a.weather or b.get("weather")
    if w:
        s["weather"] = w
    shots.append(s)
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "bookmarks_run.json")
c = shots[0]["cam"]
json.dump(dict(scene="res://scenes/world/world.tscn", preset=a.preset, focus=[c[0], 0, c[2]], shots=shots), open(path, "w"))
r = subprocess.run([os.path.join(ROOT, "tools/common/shot.sh"), path, a.size], capture_output=True, text=True)
for line in r.stdout.splitlines():
    if "save_manager" in line or "json.cpp" in line or "Parse JSON" in line or "backtrace" in line:
        continue
    print(line.replace(OUT + "/", "")[:200])
pics = [Image.open(s["out"]).convert("RGB") for s in shots if os.path.exists(s["out"])]
cols = 1 if len(pics) == 1 else 2
w = a.width // cols
h = int(w * pics[0].height / pics[0].width)
sheet = Image.new("RGB", (w * cols, h * ((len(pics) + cols - 1) // cols)))
for i, p in enumerate(pics):
    sheet.paste(p.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
sheet.save(os.path.join(OUT, a.sheet))
