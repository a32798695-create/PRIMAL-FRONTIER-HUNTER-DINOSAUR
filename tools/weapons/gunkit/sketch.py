"""Quick Cycles pictures of the bare geometry, for judging shapes before any texture exists."""
import math

import bpy
import numpy as np
from mathutils import Vector

COLORS = {
    "walnut": (0.23, 0.10, 0.045, 0.0, 0.42), "wood": (0.25, 0.12, 0.05, 0, 0.45), "steel_blued": (0.05, 0.055, 0.07, 1, 0.32),
    "steel_bare": (0.55, 0.54, 0.52, 1, 0.3), "steel_park": (0.08, 0.085, 0.085, 1, 0.55), "brass": (0.7, 0.48, 0.18, 1, 0.3),
    "copper": (0.7, 0.35, 0.2, 1, 0.35), "rubber": (0.03, 0.02, 0.018, 0, 0.8), "anodised": (0.03, 0.03, 0.035, 1, 0.45),
    "polymer": (0.04, 0.042, 0.04, 0, 0.6), "leather": (0.18, 0.08, 0.035, 0, 0.6), "canvas": (0.25, 0.22, 0.13, 0, 0.9),
    "lens": (0.02, 0.01, 0.04, 0, 0.05), "gold": (0.9, 0.62, 0.2, 1, 0.25), "bore": (0.005, 0.005, 0.005, 0, 0.9), "grime": (0.01, 0.01, 0.01, 0, 0.9),
    "case_hard": (0.3, 0.28, 0.3, 1, 0.35), "shell_red": (0.35, 0.03, 0.02, 0, 0.4), "glow": (0.1, 0.8, 0.9, 0, 0.4),
}


def _mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    c = COLORS.get(name) or next((v for k, v in COLORS.items() if name.startswith(k)), (0.3, 0.3, 0.3, 0, 0.5))
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*c[:3], 1)
    b.inputs["Metallic"].default_value = c[3]
    b.inputs["Roughness"].default_value = c[4]
    return m


def setup(samples=24):
    bpy.ops.preferences.addon_enable(module="cycles")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 3
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.35, 0.38, 0.42, 1)
    bg.inputs[1].default_value = 0.7
    for loc, size, power in (((-1.2, 0.4, 1.6), 1.2, 45), ((1.5, -0.6, 1.0), 0.8, 30), ((0, 0.3, -1.4), 1.5, 8)):
        ld = bpy.data.lights.new("a", "AREA")
        ld.size, ld.energy = size, power
        lo = bpy.data.objects.new("a", ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0.15, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)


def shoot(gun, out, views, size=(1280, 560)):
    """views: list of (name, camera position, target, focal mm)."""
    for p in gun.parts.values():
        p.shape.obj.hide_render = p.hidden
        for m in p.shape.obj.data.materials:
            _mat(m.name)
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("c")
    cam = bpy.data.objects.new("c", cd)
    cd.clip_start = 0.005
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    files = []
    for name, pos, target, mm in views:
        cam.location = pos
        cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        cd.lens = mm
        sc.render.filepath = "%s_%s.png" % (out, name)
        bpy.ops.render.render(write_still=True)
        files.append(sc.render.filepath)
    return files


def sheet(files, out, cols=1):
    from PIL import Image
    ims = [Image.open(f).convert("RGB") for f in files]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (w * cols, h * rows))
    for i, im in enumerate(ims):
        s.paste(im, ((i % cols) * w, (i // cols) * h))
    s.save(out)


def standard_views(gun):
    lo = np.min([p.shape.bounds()[0] for p in gun.parts.values() if not p.hidden], 0)
    hi = np.max([p.shape.bounds()[1] for p in gun.parts.values() if not p.hidden], 0)
    cy, cz = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
    d = (hi[1] - lo[1]) * 1.02
    return [("left", (-d * 1.45, cy, cz + 0.02), (0, cy, cz), 50), ("right", (d * 1.45, cy, cz + 0.02), (0, cy, cz), 50),
            ("q", (-0.55, -0.42, 0.34), (0.0, 0.10, -0.03), 42), ("rear", (0.42, -0.30, 0.22), (0.0, 0.06, -0.02), 42)]
