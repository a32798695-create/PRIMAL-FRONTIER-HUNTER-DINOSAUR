"""Runtime description of an animal: DinoRig resource (clip facts, hit zones, mouth, feet) and its scene file."""
import os

import numpy as np

from .gltf import rest_matrices, to_engine
from .model import assemble

ZONE_GROUPS = [  # zone, carrying bone, bones whose skin it covers, shape
    ("head", "head", ("head", "jaw", "eyelid"), "box"),
    ("body", "neck", ("neck_", "throat"), "capsule"),
    ("body", "chest", ("spine_", "breath", "clavicle"), "capsule"),
    ("body", "pelvis", ("pelvis", "tail_01"), "capsule"),
    ("limb", "tail_a", ("tail_02", "tail_03", "tail_04"), "capsule"),
    ("limb", "tail_b", ("tail_05", "tail_06", "tail_07", "tail_08", "tail_09"), "capsule"),
    ("limb", "thigh", ("thigh",), "capsule"), ("limb", "shin", ("shin",), "capsule"), ("limb", "metatarsal", ("metatarsal", "foot"), "capsule"),
    ("limb", "upperarm", ("upperarm",), "capsule"), ("limb", "forearm", ("forearm", "hand"), "capsule")]


def _num(x):
    return f"{float(x):.4f}".rstrip("0").rstrip(".") if abs(float(x)) > 5e-5 else "0.0"


def _v3(v):
    return "Vector3(" + ", ".join(_num(x) for x in v) + ")"


def text(v):
    """Godot text form of plain Python values; numpy vectors of three become Vector3."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'&"{v}"'
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        s = _num(v)
        return s if "." in s or "e" in s else s + ".0"
    if isinstance(v, np.ndarray) and v.shape == (3,):
        return _v3(v)
    if isinstance(v, dict):
        return "{" + ", ".join(f"{text(k)}: {text(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(text(x) for x in v) + "]"
    raise TypeError(type(v))


def hit_zones(sp, sc, rig, mesh):
    rest = rest_matrices(rig)
    p = to_engine(mesh["v"])
    top = mesh["weights"].argmax(1)
    names = np.array(rig.names)
    out = []
    mid = lambda pre: [n for n in rig.names if n.startswith(pre)]
    alias = {"neck": mid("neck_")[len(mid("neck_")) // 2], "chest": mid("spine_")[1], "tail_a": "tail_03", "tail_b": mid("tail_")[5] if len(mid("tail_")) > 6 else mid("tail_")[-2]}
    quad = sp.ANIM.get("quadruped", False)
    for zone, bone, cover, shape in ZONE_GROUPS:
        if bone in ("upperarm", "forearm") and not quad and sp.RIG.get("arm_zone", 0) == 0:
            continue
        sides = [".R", ".L"] if bone + ".R" in rig.index else [""]
        for s in sides:
            b = alias.get(bone, bone) + s
            sel = np.isin(top, [i for i, n in enumerate(rig.names) if n.startswith(cover) and (not s or n.endswith(s))])
            if sel.sum() < 8:
                continue
            m = rest[rig.index[b]]
            q = (p[sel] - m[:3, 3]) @ m[:3, :3]
            lo, hi = np.percentile(q, 2.5, axis=0), np.percentile(q, 97.5, axis=0)
            c, e = (lo + hi) / 2, hi - lo
            z = {"zone": zone, "bone": b, "centre": c}
            if shape == "box":
                z["box"] = e
            else:
                z["radius"], z["height"] = float((e[0] + e[2]) / 4 * .96), float(max(e[1], (e[0] + e[2]) / 2 + .01))
            out.append(z)
    # The heart is a slab across the chest just behind the foreleg, a little wider than the body, so that a shot from the
    # side meets it before the chest itself.
    a = sp.RIG["arm"]
    H = float(sp.RIG["leg"]["hip"][1])
    heart = np.asarray(sp.RIG.get("heart", (a["shoulder"][0] - .10 * H, a["shoulder"][1] + .01 * H, 0)), float)
    b = alias["chest"]
    m = rest[rig.index[b]]
    near = (np.abs(mesh["v"][:, 0] - heart[0]) < .12 * H) & (np.abs(mesh["v"][:, 1] - heart[1]) < .12 * H)
    width = 2 * np.percentile(np.abs(mesh["v"][near][:, 2]), 92) * 1.06
    size = float(sp.RIG.get("heart_size", .25)) * H
    out.append({"zone": "heart", "bone": b, "centre": (to_engine(heart) - m[:3, 3]) @ m[:3, :3], "box": np.abs(m[:3, :3].T @ np.array([width, size, size]))})
    for bone, centre, size in getattr(sp, "ARMOR", []):
        m = rest[rig.index[bone]]
        out.append({"zone": "armor", "bone": bone, "centre": (to_engine(centre) - m[:3, 3]) @ m[:3, :3],
                    "box": np.abs(m[:3, :3].T @ np.array([size[2], size[1], size[0]], float))})
    return out


def write(root, sp, sc, rig, m, clips):
    name = sc.name
    mesh = assemble(m, rig)
    p = to_engine(mesh["v"])
    rest = rest_matrices(rig)
    spec = sp.RIG
    H = float(spec["leg"]["hip"][1])
    info = {}
    for n, c in clips.items():
        i = c.info
        d = {"length": float(i.get("length", c.rot.shape[0] / 30.0)), "loop": bool(i["loop"])}
        for k in ("speed", "stride", "turn", "hit", "fall"):
            if k in i and i[k] is not None:
                d[k] = float(i[k])
        if "steps" in i:
            d["steps"] = {k: float(v) for k, v in i["steps"].items()}
        if "events" in i:
            d["events"] = [float(x) for x in i["events"]]
        info[n] = d
    head = rest[rig.index["head"]]
    local = lambda bone, q: (to_engine(q) - rest[rig.index[bone]][:3, 3]) @ rest[rig.index[bone]][:3, :3]
    mouth = .5 * (sc.marks["snout"] + sc.marks["jaw_tip"]) if "mouth_point" not in sc.marks else sc.marks["mouth_point"]
    feet = {"HR": "foot.R", "HL": "foot.L"}
    if sp.ANIM.get("quadruped", False):
        feet.update(FR="fingers.R", FL="fingers.L")
    f = {
        "id": name, "hip_height": H, "quadruped": bool(sp.ANIM.get("quadruped", False)),
        "length": float(np.ptp(p[:, 2])), "height": float(p[:, 1].max()), "width": float(np.ptp(p[:, 0])),
        "front": float(-p[:, 2].min()), "back": float(p[:, 2].max()),
        "clips": info, "zones": hit_zones(sp, sc, rig, mesh),
        "mouth": local("head", mouth), "eye": local("head", sc.marks["eye"]),
        "foot_bones": feet, "stance": {k: to_engine(np.asarray(spec["leg" if k[0] == "H" else "arm"]["ball" if k[0] == "H" else "knuckle"], float) * (1, 1, 1 if k[1] == "R" else -1)) for k in feet},
        "attack_kind": sp.ANIM.get("attack_kind", "bite"), "attack_radius": float(sp.ANIM.get("attack_radius", .17)) * H,
        "tail_bone": [n for n in rig.names if n.startswith("tail_")][-2],
        "swim_depth": float(getattr(sp, "SWIM_DEPTH", .74)) * H, "look_limits": {k: float(v) for k, v in getattr(sp, "LOOK", {"yaw": 62, "up": 34, "down": 30}).items()}}
    folder = f"{root}/assets/models/dinosaurs"
    mats = [f"{name}.tres"] + [f"{name}_{i + 1}.tres" for i in range(1 if hasattr(sp, "feathers") else 0)]
    with open(f"{folder}/{name}_rig.tres", "w") as o:
        o.write(f'[gd_resource type="Resource" script_class="DinoRig" load_steps={3 + len(mats)} format=3]\n\n'
                f'[ext_resource type="Script" path="res://scripts/dinosaurs/dino_rig.gd" id="1"]\n'
                f'[ext_resource type="PackedScene" path="res://assets/models/dinosaurs/{name}.glb" id="2"]\n')
        for i, x in enumerate(mats):
            o.write(f'[ext_resource type="Material" path="res://assets/materials/dinosaurs/{x}" id="{i + 3}"]\n')
        o.write('\n[resource]\nscript = ExtResource("1")\nmodel = ExtResource("2")\n')
        o.write("materials = Array[Material]([" + ", ".join(f'ExtResource("{i + 3}")' for i in range(len(mats))) + "])\n")
        for k, v in f.items():
            o.write(f"{k} = {text(v)}\n")
    scene = f"{root}/scenes/dinosaurs/{name}.tscn"
    os.makedirs(os.path.dirname(scene), exist_ok=True)
    with open(scene, "w") as o:
        o.write(f'''[gd_scene load_steps=6 format=3]

[ext_resource type="Script" path="res://scripts/dinosaurs/dinosaur.gd" id="1"]
[ext_resource type="Resource" path="res://data/dinosaurs/{name}.tres" id="2"]
[ext_resource type="Resource" path="res://assets/models/dinosaurs/{name}_rig.tres" id="3"]
[ext_resource type="Script" path="res://scripts/core/interactable.gd" id="4"]

[sub_resource type="SphereShape3D" id="1"]
radius = {_num(max(f["length"] * .3, 1.0))}

[node name="{"".join(w.capitalize() for w in name.split("_"))}" type="CharacterBody3D"]
script = ExtResource("1")
data = ExtResource("2")
rig = ExtResource("3")

[node name="Trophy" type="Area3D" parent="."]
script = ExtResource("4")
prompt = "Claim trophy"
icon = &"trophy"
hold_time = 1.2
max_distance = {_num(max(2.6 + .1 * f["length"], 3.0))}
mode = &"hunter"
enabled = false

[node name="Shape" type="CollisionShape3D" parent="Trophy"]
shape = SubResource("1")
''')
