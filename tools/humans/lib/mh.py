"""MakeHuman base mesh (CC0): loading, morph targets, joints, and weights reduced to the game rig.

The source data is not part of the repository. Point MH_DATA to `makehuman/data` of
https://github.com/makehumancommunity/makehuman (assets are CC0, see LICENSE.ASSETS.md there).
Coordinates: metres, Y up, the person faces +Z, +X is the person's LEFT side (MakeHuman convention).
"""
import json
import os
from functools import lru_cache

import numpy as np

DATA = os.environ.get("MH_DATA", "/home/user/ext/mh/makehuman/data")
SCALE = 0.1  # decimetres -> metres

FINGERS = ["thumb", "index", "middle", "ring", "pinky"]

# Game rig: name -> (parent, MakeHuman joint of the head, MakeHuman joint of the tail)
def _rig():
    rig = {
        "root": (None, None, None),
        "hips": ("root", "spine05____head", "spine04____head"),
        "spine_01": ("hips", "spine04____head", "spine03____head"),
        "spine_02": ("spine_01", "spine03____head", "spine02____head"),
        "spine_03": ("spine_02", "spine02____head", "neck01____head"),
        "neck": ("spine_03", "neck01____head", "head____head"),
        "head": ("neck", "head____head", "head____tail"),
    }
    for s in "LR":
        rig[f"clavicle.{s}"] = ("spine_03", f"clavicle.{s}____head", f"upperarm01.{s}____head")
        rig[f"upperarm.{s}"] = (f"clavicle.{s}", f"upperarm01.{s}____head", f"lowerarm01.{s}____head")
        rig[f"forearm.{s}"] = (f"upperarm.{s}", f"lowerarm01.{s}____head", f"wrist.{s}____head")
        rig[f"forearm_twist.{s}"] = (f"forearm.{s}", f"lowerarm02.{s}____head", f"wrist.{s}____head")
        rig[f"hand.{s}"] = (f"forearm.{s}", f"wrist.{s}____head", f"finger3-1.{s}____head")
        for i, f in enumerate(FINGERS):
            for k in range(1, 4):
                parent = f"hand.{s}" if k == 1 else f"{f}_0{k-1}.{s}"
                rig[f"{f}_0{k}.{s}"] = (parent, f"finger{i+1}-{k}.{s}____head", f"finger{i+1}-{k}.{s}____tail")
        rig[f"thigh.{s}"] = ("hips", f"upperleg01.{s}____head", f"lowerleg01.{s}____head")
        rig[f"shin.{s}"] = (f"thigh.{s}", f"lowerleg01.{s}____head", f"foot.{s}____head")
        rig[f"foot.{s}"] = (f"shin.{s}", f"foot.{s}____head", f"toe2-1.{s}____head")
        rig[f"toes.{s}"] = (f"foot.{s}", f"toe2-1.{s}____head", f"toe2-3.{s}____tail")
    return rig


RIG = _rig()


def _bone_map(name):
    """MakeHuman bone -> {game bone: share}"""
    side = name[-2:] if name[-2:] in (".L", ".R") else ""
    b = name[: -2] if side else name
    if b in ("root", "spine05", "pelvis"):
        return {"hips": 1.0}
    if b == "spine04":
        return {"spine_01": 1.0}
    if b == "spine03":
        return {"spine_02": 1.0}
    if b in ("spine02", "spine01", "breast"):
        return {"spine_03": 1.0}
    if b in ("neck01", "neck02"):
        return {"neck": 1.0}
    if b == "neck03":
        return {"neck": 0.5, "head": 0.5}
    if b == "clavicle":
        return {f"clavicle{side}": 1.0}
    if b == "shoulder01":
        return {f"clavicle{side}": 0.55, f"upperarm{side}": 0.45}
    if b.startswith("upperarm"):
        return {f"upperarm{side}": 1.0}
    if b == "lowerarm01":
        return {f"forearm{side}": 1.0}
    if b == "lowerarm02":
        return {f"forearm_twist{side}": 1.0}
    if b == "wrist" or b.startswith("metacarpal"):
        return {f"hand{side}": 1.0}
    if b.startswith("finger"):
        i, k = b[6:].split("-")
        return {f"{FINGERS[int(i)-1]}_0{k}{side}": 1.0}
    if b.startswith("upperleg"):
        return {f"thigh{side}": 1.0}
    if b.startswith("lowerleg"):
        return {f"shin{side}": 1.0}
    if b == "foot":
        return {f"foot{side}": 1.0}
    if b.startswith("toe"):
        return {f"toes{side}": 1.0}
    return {"head": 1.0}  # every face bone


@lru_cache(maxsize=1)
def base():
    """Returns dict: verts (N,3) metres, faces (list of quads), uvs, face_uvs, groups."""
    verts, uvs, faces, fuvs, groups = [], [], [], [], []
    group = None
    with open(f"{DATA}/3dobjs/base.obj") as fh:
        for line in fh:
            p = line.split()
            if not p:
                continue
            if p[0] == "v":
                verts.append([float(x) for x in p[1:4]])
            elif p[0] == "vt":
                uvs.append([float(x) for x in p[1:3]])
            elif p[0] == "g":
                group = p[1]
            elif p[0] == "f":
                c = [q.split("/") for q in p[1:]]
                faces.append([int(x[0]) - 1 for x in c])
                fuvs.append([int(x[1]) - 1 for x in c])
                groups.append(group)
    return {
        "verts": np.array(verts) * SCALE,
        "uvs": np.array(uvs),
        "faces": np.array(faces),
        "face_uvs": np.array(fuvs),
        "groups": np.array(groups),
    }


@lru_cache(maxsize=256)
def target(path):
    idx, off = [], []
    with open(f"{DATA}/targets/{path}.target") as fh:
        for line in fh:
            if line.startswith("#"):
                continue
            p = line.split()
            if len(p) == 4:
                idx.append(int(p[0]))
                off.append([float(x) for x in p[1:]])
    return np.array(idx, dtype=int), np.array(off).reshape(-1, 3) * SCALE


def body(targets):
    """Morphed vertices for {target path: weight}."""
    v = base()["verts"].copy()
    for path, w in targets.items():
        if abs(w) < 1e-4:
            continue
        i, o = target(path)
        v[i] += o * w
    return v


@lru_cache(maxsize=1)
def _skeleton_file():
    with open(f"{DATA}/rigs/default.mhskel") as fh:
        return json.load(fh)


def joint(verts, name):
    ids = _skeleton_file()["joints"][name]
    return verts[ids].mean(0)


def joints(verts):
    """{bone: (head, tail)} of the game rig in metres."""
    out = {}
    ground = verts[base()["faces"][base()["groups"] == "joint-ground"].ravel()].mean(0)
    for bone, (_parent, h, t) in RIG.items():
        if h is None:
            out[bone] = (np.array([0.0, ground[1], 0.0]), np.array([0.0, ground[1] + 0.2, 0.0]))
        else:
            out[bone] = (joint(verts, h), joint(verts, t))
    return out


@lru_cache(maxsize=1)
def weights():
    """(N, B) weight matrix for every vertex of the base mesh and the bone order."""
    with open(f"{DATA}/rigs/default_weights.mhw") as fh:
        raw = json.load(fh)["weights"]
    names = list(RIG)
    index = {n: i for i, n in enumerate(names)}
    w = np.zeros((len(base()["verts"]), len(names)))
    for mh_bone, pairs in raw.items():
        a = np.array(pairs)
        ids = a[:, 0].astype(int)
        for game, share in _bone_map(mh_bone).items():
            np.add.at(w[:, index[game]], ids, a[:, 1] * share)
    s = w.sum(1, keepdims=True)
    w = np.divide(w, s, out=np.zeros_like(w), where=s > 0)
    return w, names
