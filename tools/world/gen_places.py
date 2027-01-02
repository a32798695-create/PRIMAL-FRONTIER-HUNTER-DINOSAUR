#!/usr/bin/env python3
"""Builds the places out of props: gen_places.py [place names] -> .scratch/places/<piece>_<lod>.npz and places.json.
Props of a place are merged by 14 m squares; every square is one draw call, with a coarse twin for the distance."""
import json
import os
import sys

import wnoise  # noqa: F401
import numpy as np

import camps
import layout as L
from places import Land
from plantmesh import SCRATCH
from propkit import Prop, rot

SRC = os.path.join(SCRATCH, "props")
OUT = os.path.join(SCRATCH, "places")
CELL = 14.0
SLOPED = {"fence"}


def lamp_cable(a, b, lod, seed):
    """Cable with bulbs between two lantern posts (positions relative to a)."""
    from propkit import WHITE
    p = Prop(seed, lod)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    length = np.linalg.norm(d)
    sag = 0.05 * length
    p.pole(a, b, 0.008, None, 4, "rope", (0.25, 0.22, 0.2), False, bend=sag, rings=p.pick(18, 9))
    n = max(int(length / 0.9), 3)
    for i in range(1, n):
        t = i / n
        q = a + d * t
        q[1] -= sag * 4 * t * (1 - t)
        p.lathe([(0.0, -0.13), (0.026, -0.115), (0.036, -0.085), (0.026, -0.055), (0.014, -0.045)], 7, "paper", (1.0, 0.74, 0.40), tuple(q), glow=1.0)
        p.lathe([(0.016, -0.05), (0.018, -0.02), (0.0, 0.0)], 6, "steel", (0.4, 0.36, 0.3), tuple(q))
        if i % 3 == 1:
            p.lights.append((*q, "bulb"))
    return p


class Place:
    def __init__(self, name, ox, oz, land):
        self.name, self.o, self.land = name, (ox, oz), land
        self.cells = {}
        self.solids, self.blocks, self.lights = [], [], []
        self.info = json.load(open(os.path.join(SRC, "props.json")))
        self.cache = {}

    def mesh(self, name, lod):
        k = (name, lod)
        if k not in self.cache:
            self.cache[k] = dict(np.load(os.path.join(SRC, "%s_%d.npz" % k)))
        return self.cache[k]

    def put_mesh(self, arrays, R, t, tint=1.0):
        """arrays: one per LOD. t = world position."""
        cell = (int(np.floor(t[0] / CELL)), int(np.floor(t[2] / CELL)))
        slot = self.cells.setdefault(cell, [[], []])
        for lod, a in enumerate(arrays):
            b = dict(a)
            b["v"] = a["v"] @ R.T + t
            b["n"] = a["n"] @ R.T
            b["t"] = np.concatenate([a["t"][:, :3] @ R.T, a["t"][:, 3:]], -1)
            if tint != 1.0:
                b["c"] = a["c"] * np.array([tint, tint, tint, 1.0])
            slot[lod].append(b)

    def put(self, name, x, z, yaw=0.0, tint=1.0, lift=0.0, pitch=0.0, roll=0.0):
        wx, wz = self.o[0] + x, self.o[1] + z
        y = self.land.height(wx, wz) + lift
        R = rot(yaw, pitch, roll)
        if name in SLOPED:                       # long things follow the ground
            ax = R @ np.array([1.0, 0, 0])
            dy = self.land.height(wx + ax[0] * 1.5, wz + ax[2] * 1.5) - self.land.height(wx - ax[0] * 1.5, wz - ax[2] * 1.5)
            R = R @ rot(0, 0, np.degrees(np.arctan2(dy, 3.0)))
        t = np.array([wx, y, wz])
        self.put_mesh([self.mesh(name, 0), self.mesh(name, 1)], R, t, tint)
        d = self.info[name]
        for s in d["solids"]:
            if s[0] == "box":
                p = R @ np.array(s[1:4]) + t
                self.solids.append([0, *p, *s[4:7], np.radians(yaw + s[7])])
            elif s[0] == "ramp":                   # board that leans back by s[7] degrees
                p = R @ np.array(s[1:4]) + t
                self.solids.append([2, *p, *s[4:7], np.radians(yaw), np.radians(s[7])])
            else:
                p = R @ np.array([s[1], (s[4] + s[5]) / 2, s[2]]) + t
                self.solids.append([1, *p, s[3], s[5] - s[4], s[3], 0.0])
        for bx, bz, r in d["blocks"]:
            p = R @ np.array([bx, 0, bz]) + t
            self.blocks.append([p[0], p[2], r])
        for lx, ly, lz, kind in d["lights"]:
            self.lights.append([*(R @ np.array([lx, ly, lz]) + t), kind])

    def cable(self, x0, z0, x1, z1, h=2.42):
        a = np.array([self.o[0] + x0, 0, self.o[1] + z0])
        b = np.array([self.o[0] + x1, 0, self.o[1] + z1])
        a[1], b[1] = self.land.height(a[0], a[2]) + h, self.land.height(b[0], b[2]) + h
        mid = (a + b) / 2
        made = [lamp_cable(a - mid, b - mid, lod, 5) for lod in range(2)]
        self.put_mesh([p.arrays() for p in made], np.eye(3), mid)
        for x, y, z, kind in made[0].lights:
            self.lights.append([x + mid[0], y + mid[1], z + mid[2], kind])

    def save(self):
        os.makedirs(OUT, exist_ok=True)
        out = []
        for i, (cell, lods) in enumerate(sorted(self.cells.items())):
            pos = np.concatenate([a["v"] for a in lods[0]])
            centre = np.round((pos.min(0) + pos.max(0)) / 2, 2)
            tri = []
            for lod, parts in enumerate(lods):
                merged = {k: np.concatenate([a[k] for a in parts]) for k in ("v", "n", "t", "uv", "c", "l")}
                merged["v"] = (merged["v"] - centre).astype(np.float32)
                off = np.cumsum([0] + [len(a["v"]) for a in parts[:-1]])
                merged["i"] = np.concatenate([a["i"] + o for a, o in zip(parts, off)])
                tri.append(len(merged["i"]) // 3)
                np.savez(os.path.join(OUT, "%s_%02d_%d.npz" % (self.name, i, lod)), **merged)
            out.append(dict(mesh="%s_%02d" % (self.name, i), at=centre.tolist(), size=float(np.linalg.norm(pos.max(0) - pos.min(0)) / 2), triangles=tri))
        print("  %-14s %2d pieces  %6d / %6d triangles, %d solids, %d circles, %d lights" % (self.name, len(out), sum(p["triangles"][0] for p in out), sum(p["triangles"][1] for p in out), len(self.solids), len(self.blocks), len(self.lights)))
        return dict(pieces=out, solids=self.solids, blocks=self.blocks, lights=self.lights)


def camp(cid, land):
    c = camps.CAMPS[cid]
    _n, cx, cz, *_ = camps.PAD[c["origin"]]
    p = Place(cid, cx, cz, land)
    for q in c["props"]:
        name, x, z, yaw = q[:4]
        if name == "string_lights":
            p.cable(x, z, *q[4]["to"])
        elif name + "_0.npz" in os.listdir(SRC):
            p.put(name, x, z, yaw)
        else:
            print("  no prop", name)
    d = p.save()
    d["use"] = [dict(action=a, text=t, position=[cx + x, land.height(cx + x, cz + z), cz + z], yaw=float(np.radians(yaw)), poi=cid) for a, x, z, yaw, t in c.get("use", [])]
    return d


def blob(folder, names, out):
    """All meshes as one binary file for the pack_*.gd scripts."""
    data, index, at = [], [], 0
    for name in names:
        z = np.load(os.path.join(folder, name + ".npz"))
        e = dict(name=name, parts={})
        for k in ("v", "n", "t", "uv", "c", "l", "i"):
            b = z[k].astype("<i4" if k == "i" else "<f4").tobytes()
            e["parts"][k] = [at, len(b)]
            data.append(b)
            at += len(b)
        index.append(e)
    open(os.path.join(folder, out + ".bin"), "wb").write(b"".join(data))
    return index


def main():
    land = Land()
    path = os.path.join(OUT, "places.json")
    os.makedirs(OUT, exist_ok=True)
    info = json.load(open(path)) if os.path.exists(path) else {}
    for name in sys.argv[1:] or list(camps.CAMPS):
        info[name] = camp(name, land)
    json.dump(info, open(path, "w"))
    names = ["%s_%d" % (q["mesh"], lod) for d in info.values() for q in d["pieces"] for lod in range(2)]
    json.dump(dict(meshes=blob(OUT, names, "all"), places=info), open(os.path.join(OUT, "all.json"), "w"))
    props = sorted(n[:-4] for n in os.listdir(SRC) if n.endswith(".npz"))
    json.dump(dict(meshes=blob(SRC, props, "all"), props=json.load(open(os.path.join(SRC, "props.json")))), open(os.path.join(SRC, "all.json"), "w"))


if __name__ == "__main__":
    main()
