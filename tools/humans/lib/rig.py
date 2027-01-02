"""Armature, skinning, poses and GLB export through Blender. Positions come in MakeHuman space (Y up, facing +Z)."""
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def to_blender(p):
    """MakeHuman space -> Blender space whose glTF export faces -Z in Godot."""
    p = np.asarray(p, dtype=float)
    return np.stack([-p[..., 0], p[..., 2], p[..., 1]], -1)


def armature(name, bones):
    """bones: list of (name, parent or None, head, tail, z_axis) in Blender space; z_axis = back side of the joint."""
    data = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, parent, head, tail, z in bones:
        eb = data.edit_bones.new(n)
        eb.head, eb.tail = Vector(head), Vector(tail)
        if parent:
            eb.parent = data.edit_bones[parent]
        eb.align_roll(Vector(z))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def skinned_mesh(name, verts, faces, corner_uv, weights, bone_names, arm, material_ids, materials, sharp=None, max_influences=4):
    """verts in Blender space; corner_uv: list per face of (u, v) tuples; weights (N,B)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    flat = np.array([c for f in corner_uv for c in f], dtype=np.float32)
    layer.data.foreach_set("uv", flat.ravel())
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.asarray(material_ids, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    if sharp is not None:
        me.set_sharp_from_angle(angle=sharp)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    w = np.asarray(weights, dtype=float).copy()
    if w.shape[1] > max_influences:
        cut = np.sort(w, 1)[:, -max_influences][:, None]
        w[w < cut] = 0
    w[w < 0.01] = 0
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    for bi, bn in enumerate(bone_names):
        ids = np.nonzero(w[:, bi] > 0)[0]
        if len(ids) == 0 or bn not in arm.data.bones:
            continue
        vg = ob.vertex_groups.new(name=bn)
        for i in ids:
            vg.add([int(i)], float(w[i, bi]), "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    return ob


def material(name, color=(0.5, 0.5, 0.5), rough=0.7, metal=0.0):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def set_textures(mat, albedo=None, normal=None, orm=None):
    """Image nodes for previews in Cycles; the shipped material is a Godot resource."""
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    if albedo:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(albedo)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(normal)
        t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if orm:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(orm)
        t.image.colorspace_settings.name = "Non-Color"
        sp = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t.outputs["Color"], sp.inputs["Color"])
        nt.links.new(sp.outputs["Green"], b.inputs["Roughness"])
        nt.links.new(sp.outputs["Blue"], b.inputs["Metallic"])


def clear_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
        pb.scale = Vector((1, 1, 1))


def action(arm, name, keys, fps=30, interpolation="LINEAR"):
    """keys: list of (time_s, {bone: (quaternion wxyz or None, location or None)}) in bone-local space."""
    act = bpy.data.actions.new(name)
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    for t, pose in keys:
        for bone, (q, loc) in pose.items():
            pb = arm.pose.bones[bone]
            if q is not None:
                pb.rotation_quaternion = Quaternion(q)
                pb.keyframe_insert("rotation_quaternion", frame=t * fps)
            if loc is not None:
                pb.location = Vector(loc)
                pb.keyframe_insert("location", frame=t * fps)
    act.use_fake_user = True
    arm.animation_data.action = None
    clear_pose(arm)
    return act


def export(path, objects, animations=True, fps=30):
    bpy.context.scene.render.fps = fps
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_animations=animations,
        export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
        export_materials="EXPORT", export_image_format="NONE", export_tangents=True, export_skins=True,
        export_def_bones=False, export_morph=False, export_extras=False, export_all_influences=False)
