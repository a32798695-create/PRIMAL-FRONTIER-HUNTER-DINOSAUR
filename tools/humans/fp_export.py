"""Rig, finger poses, export and Cycles preview of the first-person arms. Used by fp_arms.py."""
import math
import os

import bpy
import numpy as np
from mathutils import Quaternion, Vector

import fp_hand
from fp_arms import BODY, MODEL, TEX, sleeve_mesh
from lib import mh, preview, rig

OUT = os.environ.get("PF_OUT", "/tmp")

# degrees: flexion of the three joints, spread of the first joint (positive = away from the middle finger)
F = ["index", "middle", "ring", "pinky"]
POSES = {
    "pose_relaxed": {"thumb": (4, 10, 14, 0, 0), "index": (18, 24, 12, 0), "middle": (26, 32, 16, 0), "ring": (32, 36, 18, 0), "pinky": (36, 36, 18, 2)},
    "pose_grip": {"thumb": (16, 22, 30, 8, 18), "index": (58, 74, 38, -4), "middle": (64, 80, 42, 0), "ring": (68, 82, 44, -2), "pinky": (72, 80, 44, -6)},
    "pose_trigger": {"thumb": (16, 24, 32, 8, 18), "index": (16, 34, 14, 2), "middle": (64, 80, 42, 0), "ring": (68, 82, 44, -2), "pinky": (72, 80, 44, -6)},
    "pose_forend": {"thumb": (-6, 10, 18, 14, 10), "index": (34, 42, 22, 2), "middle": (38, 46, 24, 0), "ring": (40, 48, 24, 0), "pinky": (42, 48, 24, 0)},
    "pose_pinch": {"thumb": (22, 22, 26, 4, 26), "index": (44, 50, 22, -2), "middle": (50, 58, 28, 0), "ring": (56, 62, 30, 0), "pinky": (58, 60, 30, 0)},
    "pose_flat": {"thumb": (-6, 2, 4, -4, 0), "index": (4, 5, 3, -3), "middle": (4, 5, 3, 0), "ring": (5, 6, 3, -3), "pinky": (6, 6, 3, -6)},
}


def quat(finger, k, spec, side):
    flex = math.radians(spec[k - 1])
    q = Quaternion((1, 0, 0), -flex)
    if k == 1:
        spread = math.radians(spec[3]) * (1 if side == "L" else -1)
        sign = {"thumb": -1, "index": -1, "middle": 0, "ring": 1, "pinky": 1}[finger]
        q = Quaternion((0, 0, 1), spread * sign) @ q
        if finger == "thumb":
            q = Quaternion((0, 1, 0), math.radians(spec[4]) * (1 if side == "L" else -1)) @ q
    return q


def bones(info, eye):
    """Bone list for both arms, in Blender space, eye at the origin."""
    j, axes = info["joints"], info["axes"]
    s, e, w = j["upperarm.L"][0], j["forearm.L"][0], j["hand.L"][0]
    bend = (e - s) / np.linalg.norm(e - s) - (w - e) / np.linalg.norm(w - e)
    bend /= np.linalg.norm(bend)
    back = info["back"]
    spec = [
        ("upperarm.L", "root", s, e, bend),
        ("forearm.L", "upperarm.L", e, w, bend),
        ("forearm_twist.L", "forearm.L", e + (w - e) * 0.5, w, bend),
        ("hand.L", "forearm.L", w, j["middle_01.L"][0], back),
    ]
    for f in mh.FINGERS:
        for k in (1, 2, 3):
            n = f"{f}_0{k}.L"
            a = j[n][0]
            b = j[f"{f}_0{k+1}.L"][0] if k < 3 else j[n][1]
            spec.append((n, "hand.L" if k == 1 else f"{f}_0{k-1}.L", a, b, axes[n]))
    out = [("root", None, (0, 0, 0), (0, 0.2, 0), (0, 0, 1))]
    m = np.array([-1.0, 1, 1])
    for side in "LR":
        flip = np.ones(3) if side == "L" else m
        for n, parent, a, b, z in spec:
            pn = parent if parent == "root" else parent[:-1] + side
            out.append((n[:-1] + side, pn, rig.to_blender((a - eye) * flip), rig.to_blender((b - eye) * flip), rig.to_blender(z * flip)))
    return out


def build():
    """Creates armature and meshes in the current Blender scene; returns (armature, objects)."""
    part, info = fp_hand.build()
    verts = mh.body(BODY)
    j = info["joints"]
    eye = mh.joint(verts, "eye.L____head")
    eye = np.array([0.0, eye[1], eye[2]])
    arm = rig.armature("FpArms", bones(info, eye))
    names = info["names"]
    mats = [rig.material("fp_hand", (0.4, 0.3, 0.2)), rig.material("fp_sleeve", (0.35, 0.33, 0.22))]
    sv, sf, suv, _param, _d = sleeve_mesh()
    w, _n = mh.weights()
    body = np.unique(mh.base()["faces"][mh.base()["groups"] == "body"])
    arm_bones = [i for i, n in enumerate(names) if n.endswith(".L") and n.split(".")[0] in ("upperarm", "forearm", "forearm_twist", "hand", "clavicle")]
    near = body[w[body][:, arm_bones].sum(1) > 0.4]
    sw = np.zeros((len(sv), len(names)))
    for i, p in enumerate(sv):
        d = np.linalg.norm(verts[near] - p, axis=1)
        k = np.argsort(d)[:6]
        g = 1 / (d[k] + 0.004) ** 2
        sw[i] = (w[near[k]] * g[:, None]).sum(0) / g.sum()
    ix = {n: i for i, n in enumerate(names)}
    sw[:, ix["upperarm.L"]] += sw[:, ix["clavicle.L"]] + sw[:, ix["spine_03"]]
    for n in names:
        if n.split(".")[0] not in ("upperarm", "forearm", "forearm_twist"):
            sw[:, ix[n]] = 0
    sw /= np.maximum(sw.sum(1, keepdims=True), 1e-9)
    objects = [arm]
    hv, hw = np.array(part.v), np.array(part.w)
    keep = [i for i, n in enumerate(names) if n in arm.data.bones]
    for side in "LR":
        flip = np.array([1.0, 1, 1]) if side == "L" else np.array([-1.0, 1, 1])
        sel = [names[i] if side == "L" else names[i][:-1] + "R" for i in keep]
        sel_ok = [(i, n) for i, n in zip(keep, sel) if names[i].endswith(".L")]
        cols, bn = [i for i, _ in sel_ok], [n for _, n in sel_ok]
        for nm, v, f, uv, ww, mat in (("Hand", hv, part.f, part.uv, hw, 0), ("Sleeve", sv, sf, suv, sw, 1)):
            vv = rig.to_blender((v - eye) * flip)
            ff = [tuple(q) for q in f]
            uu = [list(c) for c in uv]
            if side == "R":
                ff = [tuple(reversed(q)) for q in ff]
                uu = [list(reversed(c)) for c in uu]
            ob = rig.skinned_mesh(f"{nm}_{side}", vv, ff, uu, ww[:, cols], bn, arm, [0] * len(ff), [mats[mat]])
            objects.append(ob)
    return arm, objects, mats


def add_actions(arm):
    for name, spec in POSES.items():
        pose = {}
        for side in "LR":
            for f in mh.FINGERS:
                for k in (1, 2, 3):
                    pose[f"{f}_0{k}.{side}"] = (quat(f, k, spec[f], side), None)
        rig.action(arm, name, [(0.0, pose), (1 / 30, pose)])


def apply_pose(arm, spec, forearm_bend=0.0):
    rig.clear_pose(arm)
    for side in "LR":
        for f in mh.FINGERS:
            for k in (1, 2, 3):
                arm.pose.bones[f"{f}_0{k}.{side}"].rotation_quaternion = quat(f, k, spec[f], side)
        arm.pose.bones[f"forearm.{side}"].rotation_quaternion = Quaternion((1, 0, 0), math.radians(forearm_bend))


def run(steps):
    os.makedirs(MODEL, exist_ok=True)
    preview.reset()
    arm, objects, mats = build()
    tris = sum(len(p.vertices) - 2 for o in objects if o.type == "MESH" for p in o.data.polygons)
    print("triangles", tris)
    if "export" in steps:
        add_actions(arm)
        rig.export(f"{MODEL}/fp_arms.glb", objects)
        print("exported", os.path.getsize(f"{MODEL}/fp_arms.glb") // 1024, "KB")
    if "preview" in steps:
        for m, n in zip(mats, ("fp_hand", "fp_sleeve")):
            rig.set_textures(m, f"{TEX}/{n}_albedo.webp", f"{TEX}/{n}_normal.webp", f"{TEX}/{n}_orm.webp")
        preview.lights()
        hand_l = arm.data.bones["hand.L"]
        c = (hand_l.head_local + hand_l.tail_local) / 2
        which = [s for s in steps if s.startswith("pose_")] or ["pose_relaxed"]
        for s in which:
            apply_pose(arm, POSES[s])
            preview.shoot(f"{OUT}/fp_{s}.png", c, 0.40, [(-70, 40), (-20, 15), (-150, 25), (110, -35)], size=(int(os.environ.get("PF_SIZE", "560")),) * 2, samples=int(os.environ.get("PF_SAMPLES", "10")), up="Z", lens=62)
        if "arm" in steps:
            apply_pose(arm, POSES["pose_relaxed"])
            e = arm.data.bones["forearm.L"].head_local
            preview.shoot(f"{OUT}/fp_arm.png", e + (c - e) * 0.4, 0.95, [(-70, 30), (-10, 20), (-150, 35), (100, 10)], size=(int(os.environ.get("PF_SIZE", "560")),) * 2, samples=int(os.environ.get("PF_SAMPLES", "10")), up="Z", lens=62)
