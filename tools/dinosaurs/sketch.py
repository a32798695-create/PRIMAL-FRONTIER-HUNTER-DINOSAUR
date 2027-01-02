"""Clay pictures of a species while its shape is being worked on.
   python3 sketch.py <species> [--head] [--coarse 2] [--out dir]"""
import argparse
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from dinolib import grid, preview  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("species")
ap.add_argument("--head", action="store_true")
ap.add_argument("--body", action="store_true")
ap.add_argument("--coarse", type=float, default=1.0)
ap.add_argument("--out", default=os.path.join(HERE, "out"))
a = ap.parse_args()

t0 = time.time()
sp = importlib.import_module("species." + a.species)
sc = sp.sculpt()
prog = sc.compile()
os.makedirs(a.out, exist_ok=True)
t1 = time.time()
g = grid.build(prog, sc.regs["body"], sp.GRID["bounds"], sp.GRID["knots"], a.coarse)
t2 = time.time()
if a.body or not a.head:
    preview.body_sheet(g, prog, sc.regs["body"], f"{a.out}/{a.species}_body.png", *sp.VIEW_BODY)
if a.head:
    preview.head_sheet(g, prog, sc.regs["body"], f"{a.out}/{a.species}_head.png", *sp.VIEW_HEAD)
print(f"grid {g.vol.shape} build {t1 - t0:.1f}s eval {t2 - t1:.1f}s pictures {time.time() - t2:.1f}s")
