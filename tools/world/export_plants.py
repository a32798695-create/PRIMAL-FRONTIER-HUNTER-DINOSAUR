#!/usr/bin/env python3
"""Plant meshes as one binary blob for pack_plants.gd: .scratch/plants/all.bin and all.json"""
import json
import os

import numpy as np

from plantmesh import SCRATCH

D = os.path.join(SCRATCH, "plants")
info = json.load(open(os.path.join(D, "plants.json")))
blob, index, at = [], [], 0
for name, p in info.items():
    for v in range(len(p["variants"])):
        for lod in range(3):
            z = np.load(os.path.join(D, "%s_%d_%d.npz" % (name, v, lod)))
            e = dict(name="%s_%d_%d" % (name, v, lod), role=p["role"], parts={})
            for k in ("v", "n", "t", "uv", "c", "l", "i"):
                b = z[k].astype("<i4" if k == "i" else "<f4").tobytes()
                e["parts"][k] = [at, len(b)]
                blob.append(b)
                at += len(b)
            index.append(e)
open(os.path.join(D, "all.bin"), "wb").write(b"".join(blob))
json.dump(dict(meshes=index, plants=info), open(os.path.join(D, "all.json"), "w"))
print(len(index), "meshes", at // 1000000, "MB raw")
