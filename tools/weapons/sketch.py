#!/usr/bin/env python3
"""Geometry preview: python3 tools/weapons/sketch.py <gun id> <out prefix> [views, comma separated] [WxH]"""
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from gunkit import sketch  # noqa: E402
from gunkit.mesh import reset_scene  # noqa: E402


def main():
    gun_id, out = sys.argv[1], sys.argv[2]
    only = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
    size = tuple(int(x) for x in sys.argv[4].split("x")) if len(sys.argv) > 4 else (1280, 560)
    t = time.time()
    reset_scene()
    gun = importlib.import_module("guns." + gun_id).build()
    gun.finalize()
    gun.report()
    gun.report_costs()
    print("built in %.1f s" % (time.time() - t))
    views = [v for v in sketch.standard_views(gun) if only is None or v[0] in only]
    sketch.setup(20)
    files = sketch.shoot(gun, out, views, size)
    sketch.sheet(files, out + ".png")
    print("done in %.1f s" % (time.time() - t))


main()
