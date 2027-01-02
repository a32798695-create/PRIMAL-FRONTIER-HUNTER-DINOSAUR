"""Composes the picture sheets of shoot.sh: views of one animal are rendered by tools/common/shot.sh and joined."""
import importlib
import json
import os
import subprocess
import sys

from PIL import Image

root, species = sys.argv[1], sys.argv[2]
views = [a for a in sys.argv[3:] if "x" not in a or not a.replace("x", "").isdigit()] or ["turn"]
size = next((a for a in sys.argv[3:] if "x" in a and a.replace("x", "").isdigit()), "900x506")
sys.path.insert(0, os.path.join(root, "tools/dinosaurs"))
sp = importlib.import_module("species." + species)
(cf, ch), length = sp.VIEW_BODY
(hf, hh), hl = sp.VIEW_HEAD
scratch = os.path.join(root, ".scratch")


def run(tag, dinos, cams, cols, size=size, time=10.0, scene="res://tests/sandbox/flat_world.tscn"):
    shots, files = [], []
    for i, (cam, look, fov) in enumerate(cams):
        files.append(f"{scratch}/_{species}_{tag}_{i}.png")
        shots.append({"out": files[-1], "cam": cam, "look": look, "fov": fov, "wait": 0.1, "frames": 2, "time": time})
    cfg = f"{scratch}/_{species}_{tag}.json"
    json.dump({"scene": scene, "preset": 2, "script": "res://tests/dinosaurs/setup_view.gd", "dinos": dinos, "shots": shots}, open(cfg, "w"))
    r = subprocess.run([f"{root}/tools/common/shot.sh", cfg, size], capture_output=True, text=True)
    bad = [l for l in r.stdout.splitlines() if "ERROR" in l or "WARN" in l]
    if bad:
        print("\n".join(bad[:6]))
    ims = [Image.open(f).convert("RGB") for f in files]
    w, h = ims[0].size
    sheet = Image.new("RGB", (w * cols, h * ((len(ims) + cols - 1) // cols)))
    for i, m in enumerate(ims):
        sheet.paste(m, (w * (i % cols), h * (i // cols)))
        os.remove(files[i])
    out = f"{scratch}/{species}_{tag}.png"
    sheet.save(out)
    print(out, sheet.size)


L = length
for view in views:
    kind, *arg = view.split(":")
    if kind == "turn":
        clip = {"clip": arg[0], "phase": float(arg[1]) if len(arg) > 1 else 0.0} if arg else {}
        d = [{"id": species, **clip}]
        run("turn", d, [([L * 1.02, ch * 1.15, -cf], [0, ch * .92, -cf], 42), ([L * .55, ch * 1.1, -cf - L * .80], [0, ch * .95, -cf * .6], 42),
                        ([L * .06, ch * 1.0, -cf - L * 1.05], [0, ch * .95, -cf], 36), ([L * .62, ch * 1.9, -cf + L * .75], [0, ch * .9, -cf * .6], 42)], 2)
    elif kind == "head":
        run("head", [{"id": species}], [([hl * 1.15, hh + .08 * hl, -hf], [0, hh, -hf], 42), ([hl * .72, hh + .12 * hl, -hf - hl * .92], [0, hh, -hf + .08 * hl], 42),
                                        ([.02, hh + .1 * hl, -hf - hl * 1.3], [0, hh, -hf], 36), ([hl * .8, hh + hl * .8, -hf - hl * .3], [0, hh, -hf + .1 * hl], 42)], 2)
    elif kind == "close":
        f, h, s, r = (float(x) for x in arg[:4])
        run("close", [{"id": species}], [([s + r * 1.2, h + r * .25, -f - r * .5], [s, h, -f], 42)], 1)
    elif kind == "strip":
        n, gap = 8, L * 1.02
        d = [{"id": species, "clip": arg[0], "phase": i / n, "pos": [0, 0, -gap * (i - (n - 1) / 2)]} for i in range(n)]
        cams = [([L * 1.6, ch * 1.0, -gap * (i - (n - 1) / 2) - cf], [0, ch * .78, -gap * (i - (n - 1) / 2) - cf], 30) for i in range(n)]
        run("strip_" + arg[0], d, cams, 2, "800x360")
    elif kind == "pose":
        ts = [float(x) for x in arg[1].split(",")]
        gap = L * 1.02
        d = [{"id": species, "clip": arg[0], "t": t, "pos": [0, 0, -gap * i]} for i, t in enumerate(ts)]
        side = len(arg) < 3
        cams = [([L * 1.3, ch * 1.1, -gap * i - cf] if side else [L * .75, ch * 1.3, -gap * i - cf - L * .72], [0, ch * .8, -gap * i - cf * (1 if side else .5)], 36 if side else 40)
                for i in range(len(ts))]
        run("pose_" + arg[0], d, cams, 2, "800x420")
    elif kind == "far":
        run("far", [{"id": species, "pos": [0, 0, 0], "yaw": 20}, {"id": species, "pos": [30, 0, 30], "yaw": 110, "alpha": 1}, {"id": species, "pos": [-28, 0, 20], "yaw": -70, "albino": 1}],
            [([6, 3, 75], [0, 3, 0], 50)], 1)
    elif kind == "variants":
        run("variants", [{"id": species, "pos": [0, 0, 0], "yaw": -62, "alpha": 1}, {"id": species, "pos": [L * .7, 0, L * .25], "yaw": -62, "albino": 1}],
            [([-L * .15, ch * 1.3, -L * 1.25], [L * .2, ch * .8, 0], 50)], 1)
