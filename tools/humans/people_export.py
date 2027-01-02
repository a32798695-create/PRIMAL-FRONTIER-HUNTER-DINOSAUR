"""Skinned GLB of a person. Every person has the same bone names and rest directions, so all share one animation library."""
import json
import os

import bpy
import numpy as np

import people
from lib import mh, mocap, rig
from people_specs import PEOPLE

MODEL = os.path.join(people.ROOT, "assets", "models", "humans")


def game_rig(name):
    """Rig of one person with the bone directions of the hunter."""
    base = mocap.Rig(mh.body(PEOPLE["hunter"]["body"]), sole=PEOPLE["hunter"]["boots"]["sole"])
    if name == "hunter":
        return base
    s = PEOPLE[name]
    return mocap.Rig(mh.body(s["body"]), directions=base.rest, sole=s["boots"].get("sole", 0.024))


def export_person(name):
    parts, mesh, _info = people.load(name)
    r = game_rig(name)
    bones = []
    for i, n in enumerate(r.names):
        h = r.head[i]
        ln = 0.2 if n == "root" else max(r.length[n], 0.01)
        bones.append((n, None if r.parent[i] < 0 else r.names[r.parent[i]], rig.to_blender(h), rig.to_blender(h + r.rest[i][:, 1] * ln), rig.to_blender(r.rest[i][:, 2])))
    arm = rig.armature("Rig", bones)
    # the rest matrices must be exactly what the animations were computed with
    t = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
    err = max(np.abs(np.array(arm.data.bones[n].matrix_local.to_3x3()) - t @ r.rest[i]).max() for i, n in enumerate(r.names))
    if err > 2e-4:
        raise RuntimeError(f"bone axes differ by {err}")
    mat = rig.material(name)
    v = rig.to_blender(mesh["v"] + r.shift)
    ob = rig.skinned_mesh("Body", v, mesh["t"], mesh["uv"], mesh["w"], list(mh.RIG), arm, [0] * len(mesh["t"]), [mat], sharp=1.0)
    os.makedirs(MODEL, exist_ok=True)
    path = f"{MODEL}/{name}.glb"
    rig.export(path, [arm, ob], animations=False)
    hips = float(r.head[r.ix["hips"]][1])
    base = game_rig("hunter") if name != "hunter" else r
    meta = {"name": name, "motion_scale": hips / float(base.head[base.ix["hips"]][1]), "height": float(mesh["v"][:, 1].max() + r.shift[1]), "eye": float(mh.joint(mh.body(PEOPLE[name]["body"]), "eye.L____head")[1] + r.shift[1])}
    os.makedirs(f"{people.ROOT}/.scratch", exist_ok=True)
    json.dump(meta, open(f"{people.ROOT}/.scratch/person_{name}.json", "w"))
    people.log(name, "exported", os.path.getsize(path) // 1024, "KB", meta)
