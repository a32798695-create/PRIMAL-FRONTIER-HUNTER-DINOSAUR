"""Writes the GLB, the meta file for the Godot scene builder and import settings."""
import json
import math
import os

import bpy
import numpy as np

from .motion import bake_all
from .paint import SPECIAL

GODOT = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # Blender axes -> Godot axes


def to_godot(v):
    return (GODOT @ np.asarray(v, float)).tolist()


def basis_to_godot(m):
    """Marker basis (columns right, forward, up) -> Godot basis columns (x right, y up, z back)."""
    m = np.asarray(m, float)
    x, y, z = GODOT @ m[:, 0], GODOT @ m[:, 2], -(GODOT @ m[:, 1])
    return np.array([x, y, z]).T


def quat(m):
    """Rotation matrix -> quaternion (x, y, z, w)"""
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
        q = [0, 0, 0, (m[k, j] - m[j, k]) / s]
        q[i] = s / 4
        q[j] = (m[j, i] + m[i, j]) / s
        q[k] = (m[k, i] + m[i, k]) / s
    return q


def glb(gun, path):
    """One object per part with its pivot as origin; the atlas material is called like the gun."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    for p in gun.parts.values():
        names = [m if m in SPECIAL else gun.id for m in p.tri_mat]
        slots = sorted(set(names), key=lambda m: (m in SPECIAL, m))
        v = p.v - p.pivot[None]
        # split vertices only where normal or uv differ
        key = np.round(np.hstack([np.repeat(np.arange(len(p.tri) * 3), 1)[:, None] * 0 + p.tri.reshape(-1, 1)]))
        me = bpy.data.meshes.new(p.name)
        me.from_pydata(v.tolist(), [], p.tri.tolist())
        lay = me.uv_layers.new(name="UVMap")
        lay.data.foreach_set("uv", p.uv.reshape(-1))
        for s in slots:
            me.materials.append(bpy.data.materials.get("out_" + s) or bpy.data.materials.new("out_" + s))
        me.polygons.foreach_set("material_index", np.array([slots.index(m) for m in names], np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(p.tri), bool))
        me.normals_split_custom_set(p.cn.reshape(-1, 3).tolist())
        me.update()
        ob = bpy.data.objects.new(p.name, me)
        ob.location = p.pivot
        sc.collection.objects.link(ob)
    for m in list(bpy.data.materials):
        if m.name.startswith("out_"):
            # the modelling stage owns a material of the same name; Blender would export "lens.001" and Godot would not find it
            old = bpy.data.materials.get(m.name[4:])
            if old is not None:
                bpy.data.materials.remove(old)
            m.name = m.name[4:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_normals=True,
                              export_tangents=False, export_materials="EXPORT", export_animations=False, export_texcoords=True,
                              export_cameras=False, export_lights=False, export_extras=False)
    print("  %s %.2f MB" % (os.path.basename(path), os.path.getsize(path) / 1e6))


def meta(gun, path):
    """Markers, pivots, view numbers and baked animations for tools/weapons/build_scenes.gd"""
    view = dict(gun.view)
    hip = view.pop("hip", {"pos": (0.115, 0.285, -0.128), "rot": (0, 0, 0)})
    view["hip_pos"] = to_godot(hip["pos"])
    view["hip_rot"] = [hip["rot"][0], hip["rot"][2], -hip["rot"][1]]  # Godot euler: x pitch, y yaw, z roll
    d = {"id": gun.id, "parts": {}, "markers": {}, "view": view, "anims": bake_all(gun)}
    for p in gun.parts.values():
        d["parts"][p.name] = {"hidden": p.hidden, "pivot": to_godot(p.pivot)}
    for k, (pos, m) in gun.markers.items():
        d["markers"][k] = {"pos": to_godot(pos), "rot": quat(basis_to_godot(m))}
    for side, name in gun.rest_holds.items():
        h = gun.holds.get(name)
        if h:
            d["markers"]["Grip" + side] = {"pos": to_godot(h["pos"]), "rot": quat(basis_to_godot(h["rot"]))}
            d["hands"] = {**d.get("hands", {}), side: {"pose": h["pose"], "spread": h["spread"]}}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(d, f, separators=(",", ":"), default=float)
    print("  %s %.2f MB" % (os.path.basename(path), os.path.getsize(path) / 1e6))
