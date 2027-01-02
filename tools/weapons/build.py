#!/usr/bin/env python3
"""Builds one weapon: python3 tools/weapons/build.py <gun id> [--size 2048] [--no-paint] [--draft]

Writes assets/models/weapons/<id>.glb, assets/textures/weapons/<id>_{albedo,normal,orm}.webp and tools/weapons/out/<id>.json
(markers and animations). Afterwards tools/weapons/scenes.sh creates the Godot scene.
"""
import argparse
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from gunkit import export, godot_files, paint  # noqa: E402
from gunkit.mesh import reset_scene  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gun")
    ap.add_argument("--size", type=int, default=2048)
    ap.add_argument("--draft", action="store_true", help="1024 textures, little sampling")
    ap.add_argument("--no-paint", action="store_true", help="keep the textures (only when the geometry did not change)")
    ap.add_argument("--meta", action="store_true", help="only markers, hand holds and animations")
    a = ap.parse_args()
    t = time.time()
    reset_scene()
    gun = importlib.import_module("guns." + a.gun).build()
    if a.meta:
        export.meta(gun, os.path.join(HERE, "out", gun.id + ".json"))
        return
    gun.finalize()
    gun.report()
    # small things declare their own texture size
    size = getattr(gun, "texture_size", 1024 if a.draft else a.size)
    if a.no_paint:
        from gunkit import unwrap
        unwrap.pack(gun, size, padding=max(3, size // 400))
    else:
        paint.run(gun, os.path.join(ROOT, "assets/textures/weapons"), size, ao_size=size // 2, ao_samples=12 if a.draft else 32)
    export.glb(gun, os.path.join(ROOT, "assets/models/weapons", gun.id + ".glb"))
    export.meta(gun, os.path.join(HERE, "out", gun.id + ".json"))
    godot_files.write_all(ROOT, gun)
    print("built %s in %.1f s" % (gun.id, time.time() - t))


main()
