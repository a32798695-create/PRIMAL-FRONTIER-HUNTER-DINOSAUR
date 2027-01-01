"""Quick Cycles previews of meshes, used while building. Not shipped."""
import math
import os

import bpy
import numpy as np


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 3
    return sc


def add_mesh(name, verts, faces, color=(0.6, 0.6, 0.6), smooth=True, rough=0.6):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in np.asarray(verts)], [], [tuple(int(i) for i in f) for f in faces])
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new(name)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    me.materials.append(mat)
    return ob


def lights(strength=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55 * strength
    l = bpy.data.lights.new("sun", "SUN")
    l.energy = 3.2 * strength
    l.angle = 0.06
    l.color = (1.0, 0.93, 0.82)
    o = bpy.data.objects.new("sun", l)
    o.rotation_euler = (math.radians(50), math.radians(8), math.radians(35))
    bpy.context.scene.collection.objects.link(o)


def shoot(path, center, distance, views, size=(480, 480), lens=60, samples=12, up="Y"):
    """views: list of (azimuth, elevation) in degrees; writes one contact sheet."""
    from PIL import Image

    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    cam.data.clip_start = 0.005
    sc.collection.objects.link(cam)
    sc.camera = cam
    from mathutils import Vector

    tiles = []
    for i, (az, el) in enumerate(views):
        a, e = math.radians(az), math.radians(el)
        if up == "Y":
            d = Vector((math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)))
            cam.location = Vector(center) + d * distance
            z = d
            x = Vector((0, 1, 0)).cross(z).normalized()
            y = z.cross(x)
        else:
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            cam.location = Vector(center) + d * distance
            z = d
            x = Vector((0, 0, 1)).cross(z).normalized()
            y = z.cross(x)
        from mathutils import Matrix

        m = Matrix((x, y, z)).transposed().to_4x4()
        m.translation = cam.location
        cam.matrix_world = m
        f = f"{path}.{i}.png"
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        tiles.append(Image.open(f).convert("RGB"))
    w, h = size
    cols = min(4, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * w, (i // cols) * h))
    sheet.save(path)
    for i in range(len(tiles)):
        os.remove(f"{path}.{i}.png")
