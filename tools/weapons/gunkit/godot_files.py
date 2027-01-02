"""Import settings and material resources that go with an exported weapon."""
import os

from .paint import SPECIAL

TEX = {
    "albedo": {"compress/mode": 2, "compress/high_quality": "true", "compress/normal_map": 2, "roughness/mode": 1},
    "normal": {"compress/mode": 2, "compress/high_quality": "false", "compress/normal_map": 1, "roughness/mode": 1},
    "sprite": {"compress/mode": 2, "compress/high_quality": "true", "compress/normal_map": 2, "roughness/mode": 1, "process/fix_alpha_border": "true"},
    "orm": {"compress/mode": 2, "compress/high_quality": "false", "compress/normal_map": 2, "roughness/mode": 1},
}


def texture_import(path, tag):
    """Writes <file>.import once; Godot adds the generated half on the next import."""
    dst = path + ".import"
    if os.path.exists(dst):
        return
    p = {"mipmaps/generate": "true", "process/fix_alpha_border": "false", "process/size_limit": 0, "detect_3d/compress_to": 0, **TEX[tag]}
    with open(dst, "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n')
        for k, v in p.items():
            f.write("%s=%s\n" % (k, v))


def model_import(path, gun_id, specials):
    """GLB import: materials come from assets/materials/weapons, LODs on, no animations."""
    dst = path + ".import"
    mats = {gun_id: gun_id, **{s: s for s in specials}}
    sub = ",\n".join('"%s": {\n"use_external/enabled": true,\n"use_external/path": "res://assets/materials/weapons/%s.tres"\n}' % kv for kv in mats.items())
    with open(dst, "w") as f:
        f.write('[remap]\n\nimporter="scene"\nimporter_version=1\ntype="PackedScene"\n\n[params]\n\n')
        f.write('nodes/root_type=""\nnodes/root_name="%s"\nmeshes/ensure_tangents=true\nmeshes/generate_lods=true\n' % gun_id)
        f.write('meshes/create_shadow_meshes=true\nmeshes/light_baking=0\nanimation/import=false\n')
        f.write('_subresources={\n"materials": {\n%s\n}\n}\n' % sub)


def material(root, gun_id, normal_scale=1.0):
    path = os.path.join(root, "assets/materials/weapons", gun_id + ".tres")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        return
    t = "res://assets/textures/weapons/" + gun_id
    with open(path, "w") as f:
        f.write("""[gd_resource type="ORMMaterial3D" load_steps=4 format=3]

[ext_resource type="Texture2D" path="%s_albedo.webp" id="1"]
[ext_resource type="Texture2D" path="%s_normal.webp" id="2"]
[ext_resource type="Texture2D" path="%s_orm.webp" id="3"]

[resource]
resource_name = "%s"
albedo_texture = ExtResource("1")
orm_texture = ExtResource("3")
normal_enabled = true
normal_scale = %s
normal_texture = ExtResource("2")
ao_enabled = true
ao_light_affect = 0.35
texture_filter = 5
""" % (t, t, t, gun_id, normal_scale))


def write_all(root, gun):
    for tag in TEX:
        p = os.path.join(root, "assets/textures/weapons", "%s_%s.webp" % (gun.id, tag))
        if os.path.exists(p):
            texture_import(p, tag)
    used = sorted({m for p in gun.parts.values() for m in p.tri_mat if m in SPECIAL})
    model_import(os.path.join(root, "assets/models/weapons", gun.id + ".glb"), gun.id, used)
    material(root, gun.id)
