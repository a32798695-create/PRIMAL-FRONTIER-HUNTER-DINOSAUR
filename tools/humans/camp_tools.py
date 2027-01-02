"""Tools and crate for the hands of the camp people: python camp_tools.py -> assets/models/humans/camp_tools.glb and textures.

Modelled in the grip space of a hand (Godot axes): +Y along the handle on the thumb side, -Z from the wrist to the knuckles, origin in the fist.
"""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("PF_SIZE", "1024")
import people  # noqa: E402
from lib import person, props, quads, rig, skins, texlib  # noqa: E402
from lib.noise import fbm  # noqa: E402
from lib.paint import Layers, dirt  # noqa: E402
from lib.texlib import smoothstep  # noqa: E402

SIZE = 1024
C = np.array([-1.0, 1, -1])
TEX = os.path.join(people.ROOT, "assets", "textures", "humans")
PARTS = []


def add(tool, name, kind, sh, axis=1, density=1.0):
    i = list(dict.fromkeys(p.data["tool"] for p in PARTS)).index(tool) if any(p.data["tool"] == tool for p in PARTS) else len({p.data["tool"] for p in PARTS})
    at = np.array([2.0 * i, 0, 0])
    v = sh.v * C
    PARTS.append(person.Part(f"{tool}_{name}", kind, quads.QuadMesh(v + at, sh.f, np.ones((len(v), 1)), sh.uv), density=density, uv="keep",
                             data=dict(tool=tool, axis=axis, at=at, centre=v.mean(0) + at, half=np.ptp(v, axis=0) / 2)))


def bar(tool, name, kind, pts, r, sides=10, flat=1.0, up=(1, 0, 0), density=1.0, axis=1, closed=False):
    add(tool, name, kind, props.tube(np.array(pts, dtype=float), np.array(r) if np.ndim(r) else r, sides, closed=closed, up=up, flat=flat), axis, density)


def plate(points, thick):
    """Closed thin plate from a grid of points (rows, cols, 3) whose normal is about +X."""
    p = np.asarray(points, dtype=float)
    d = np.array([thick / 2, 0, 0])
    a = props.grid(p + d).face(0, (1, 0, 0))
    b = props.grid(p - d).face(0, (-1, 0, 0))
    rim = np.concatenate([p[0], p[1:, -1], p[-1, ::-1][1:], p[::-1, 0][1:-1]])
    e = props.grid(np.stack([rim + d, rim - d]), closed_v=True)
    return props.Shell.join([a, b, e.outward()])


def hammer():
    y = np.array([-0.105, -0.098, -0.06, 0.0, 0.07, 0.14, 0.20, 0.235])
    bar("Hammer", "grip", "handle", [(0, t, 0.004 * np.sin(t * 14)) for t in y], [0.008, 0.0150, 0.0160, 0.0150, 0.0135, 0.0120, 0.0115, 0.0110], 10, 0.78)
    bar("Hammer", "head", "steel", [(0, 0.226, z) for z in (-0.066, -0.064, -0.050, -0.047, -0.034, -0.016, 0.016, 0.020)], [0.011, 0.0140, 0.0140, 0.0098, 0.0098, 0.0150, 0.0150, 0.010], 12, axis=2)
    for s in (1, -1):
        t = np.linspace(0, 1, 6)
        bar("Hammer", f"claw{s}", "steel", np.stack([s * (0.006 + 0.006 * t), 0.228 - 0.030 * t**2, 0.012 + 0.066 * t], 1), [0.0095, 0.0088, 0.0078, 0.0066, 0.0048, 0.0018], 6, 0.7, axis=2)


def saw():
    a = np.arange(18) / 18 * 2 * np.pi
    loop = np.stack([np.zeros(18), 0.052 * np.sin(a) * (1 + 0.12 * np.cos(a)), -0.030 + 0.031 * np.cos(a)], 1)
    bar("Saw", "grip", "handle", loop, 0.0115, 8, 0.85, closed=True)
    add("Saw", "cheek", "handle", props.rounded_box((0.017, 0.085, 0.040), 0.007, 0).moved(None, np.array([0, 0.004, -0.076])))
    n = 47
    z = np.linspace(-0.078, -0.56, n)
    top = 0.050 - 0.040 * np.linspace(0, 1, n) ** 1.2
    low = -0.056 + np.where(np.arange(n) % 2 == 0, 0.0, 0.0052)
    add("Saw", "blade", "steel", plate(np.stack([np.stack([np.zeros(n), low, z], 1), np.stack([np.zeros(n), low * 0 - 0.046, z], 1), np.stack([np.zeros(n), top, z], 1)]), 0.0016), 2)


def shovel():
    bar("Shovel", "shaft", "handle", [(0, t, 0.0) for t in (-0.10, -0.095, 0.1, 0.4, 0.66, 0.74)], [0.010, 0.0150, 0.0155, 0.0165, 0.0160, 0.0150], 9)
    t = np.linspace(-1, 1, 7)
    bar("Shovel", "cross", "handle", np.stack([0.056 * t, -0.105 - 0.006 * (1 - t**2), 0 * t], 1), [0.009, 0.0140, 0.0150, 0.0155, 0.0150, 0.0140, 0.009], 8, axis=0, up=(0, 1, 0))
    bar("Shovel", "socket", "steel", [(0, y, z) for y, z in ((0.66, 0), (0.70, 0), (0.78, 0), (0.84, 0.004))], [0.0195, 0.0195, 0.0190, 0.0120], 9)
    u, v = np.linspace(-1, 1, 9), np.linspace(0, 1, 9)
    g = np.zeros((9, 9, 3))
    for i, b in enumerate(v):
        w = 0.110 * np.sqrt(np.clip(1 - np.clip((b - 0.45) / 0.55, 0, 1) ** 2.4, 0.0, 1)) + 0.002
        g[i] = np.stack([u * w, np.full(9, 0.785 + 0.30 * b) + 0.006 * (1 - u**2), 0.020 - 0.030 * (1 - u**2) * (1 - 0.6 * b) - 0.02 * b], 1)
    d = np.array([0, 0, 0.0013])
    a = props.grid(g - d).face(36, (0, 0, -1))
    c = props.grid(g + d).face(36, (0, 0, 1))
    rim = np.concatenate([g[0], g[1:, -1], g[-1, ::-1][1:], g[::-1, 0][1:-1]])
    add("Shovel", "blade", "steel", props.Shell.join([a, c, props.grid(np.stack([rim - d, rim + d]), closed_v=True).outward()]), 1)


def axe():
    y = np.array([-0.53, -0.50, -0.38, -0.2, 0.0, 0.16, 0.24, 0.285, 0.30])
    bar("Axe", "handle", "handle", np.stack([0 * y, y, 0.016 * np.sin((y + 0.5) * 7.5) + np.where(y > 0.2, (y - 0.2) * -0.18, 0)], 1), [0.011, 0.0155, 0.0155, 0.0150, 0.0155, 0.0160, 0.0185, 0.0175, 0.010], 10, 0.72, up=(1, 0, 0))
    cols = []
    for z, th, hgt, sh in ((0.046, 0.0125, 0.030, 0.0), (0.040, 0.0145, 0.032, 0.0), (0.0, 0.0165, 0.033, 0.0), (-0.034, 0.0125, 0.033, 0.003), (-0.080, 0.0065, 0.043, 0.010), (-0.118, 0.0024, 0.061, 0.016), (-0.130, 0.0004, 0.064, 0.016)):
        o = np.array([0, -0.49 + sh, z])
        cols.append(o + np.array([(sx * th, sy * hgt - 0.016 * (1 - abs(sy)) * 0, 0) for sx, sy in ((1, -1), (1, -0.4), (1, 0.4), (1, 1), (-1, 1), (-1, 0.4), (-1, -0.4), (-1, -1))]))
    g = props.grid(np.array(cols), closed_v=True)
    g = props.fan(g, list(range(8)), np.array(cols[0]).mean(0))
    add("Axe", "head", "steel", g.outward(), 2)


def crate():
    w, h, d, t = 0.46, 0.34, 0.34, 0.016
    k = 0
    for s in (1, -1):
        for i in range(3):
            y = (i - 1) * 0.108
            add("Crate", f"long{k}", "plank", props.rounded_box((w, 0.102, t), 0.0035, 0).moved(None, np.array([0, y, s * (d / 2 - t / 2)])), 0, 0.72)
            add("Crate", f"short{k}", "plank", props.rounded_box((t, 0.102, d - 2 * t - 0.002), 0.0035, 0).moved(None, np.array([s * (w / 2 - t / 2 - 0.004), y, 0])), 2, 0.72)
            k += 1
        for x in (1, -1):
            add("Crate", f"post{s}{x}", "plank", props.rounded_box((0.046, h - 0.004, 0.013), 0.0035, 0).moved(None, np.array([x * (w / 2 - 0.026), 0, s * (d / 2 + 0.0062)])), 1, 0.72)
        t_ = np.linspace(0, 1, 9)
        bar("Crate", f"rope{s}", "rope", np.stack([s * (w / 2 + 0.002 + 0.024 * np.sin(t_ * np.pi)), 0.055 - 0.052 * np.sin(t_ * np.pi), (t_ - 0.5) * 0.15], 1), 0.0078, 6, up=(0, 1, 0), axis=2)
    for i in range(3):
        add("Crate", f"lid{i}", "plank", props.rounded_box((w + 0.006, 0.014, 0.110), 0.0035, 0).moved(None, np.array([0, h / 2 - 0.006, (i - 1) * 0.1135])), 0, 0.72)
    add("Crate", "bottom", "plank", props.rounded_box((w - 0.03, 0.012, d - 0.03), 0.003, 0).moved(None, np.array([0, -h / 2 + 0.012, 0])), 0, 0.3)


def paint(c, kinds):
    out = Layers(len(c.p), (0.5, 0.5, 0.5), 0.7)
    for i, part in enumerate(PARTS):
        m = c.part == i
        if not m.any():
            continue
        q = skins.sub(c, m)
        ax = part.data["axis"]
        r = (q.p - part.data["centre"])
        g = r.copy() + i * 3.7
        other = [k for k in range(3) if k != ax]
        if part.kind in ("plank", "handle"):
            fine = part.kind == "handle"
            base = np.array((0.455, 0.285, 0.150) if fine else (0.430, 0.315, 0.195)) * (0.88 + 0.24 * ((i * 0.618) % 1))
            l = Layers(len(q.p), base, 0.50 if fine else 0.82)
            s = np.zeros_like(g)
            s[:, ax] = g[:, ax] / (0.16 if fine else 0.10)
            bend = fbm(g / 0.09, 2, seed=i + 3) * 0.006
            for k in other:
                s[:, k] = (g[:, k] + bend) / (0.0045 if fine else 0.0060)
            grain = fbm(s, 4, seed=5)
            pores = fbm(s * np.array([1 if k == ax else 3.5 for k in range(3)]), 2, seed=8)
            l.scale(1 + 0.50 * grain + 0.18 * pores)
            l.h += (0.00006 if fine else 0.00028) * grain - (0.00003 if fine else 0.00012) * np.clip(-pores, 0, 1)
            l.r = np.clip(l.r + 0.10 * grain, 0.2, 1)
            skins.wear_edges(l, q, np.clip(base * 1.5, 0, 1), 0.5, 30, 180)
            if not fine:
                wide = other[int(np.argmax(part.data["half"][other]))]
                for e in (1, -1):
                    for f in (1, -1):
                        a = r[:, ax] - e * (part.data["half"][ax] - 0.022)
                        b = r[:, wide] - f * part.data["half"][wide] * 0.55
                        dd = np.hypot(a, b)
                        nail = smoothstep(0.0036, 0.0028, dd)
                        stain = smoothstep(0.012, 0.003, dd) * 0.35
                        l.scale(1 - stain)
                        l.c = l.c * (1 - nail[:, None]) + np.array((0.16, 0.13, 0.11)) * nail[:, None]
                        l.m = np.maximum(l.m, nail * 0.8)
                        l.r = l.r * (1 - nail) + 0.5 * nail
                        l.h -= 0.0005 * smoothstep(0.0045, 0.003, dd)
                l = dirt(l, q.p, 0.35, color=(0.17, 0.13, 0.09), scale=0.05, seed=i) or l
        elif part.kind == "steel":
            l = Layers(len(q.p), (0.36, 0.355, 0.345), 0.42)
            l.m[:] = 0.92
            s = g.copy()
            s[:, ax] /= 0.05
            for k in other:
                s[:, k] /= 0.0016
            brushed = fbm(s, 3, seed=11)
            rust = smoothstep(0.10, 0.45, fbm(g / 0.022, 4, seed=13 + i))
            l.scale(1 + 0.25 * brushed)
            l.c = l.c * (1 - 0.75 * rust[:, None]) + np.array((0.235, 0.120, 0.060)) * 0.75 * rust[:, None]
            l.r = np.clip(0.38 + 0.12 * brushed + 0.38 * rust, 0.15, 1)
            l.m -= 0.65 * rust
            l.h += 0.00003 * brushed
            skins.wear_edges(l, q, (0.66, 0.65, 0.63), 0.8, 40, 240)
        else:
            l = Layers(len(q.p), (0.48, 0.38, 0.24), 0.92)
            tw = np.sin((q.uv[:, 1] / 0.011 + q.uv[:, 0] / 0.049) * 2 * np.pi)
            l.h += 0.0009 * tw
            l.scale(0.85 + 0.25 * tw + 0.2 * fbm(g / 0.003, 2, seed=2))
            l.ao *= 0.8 + 0.2 * tw
        for a in ("c", "h", "r", "m", "ao"):
            getattr(out, a)[m] = getattr(l, a)
    return out


def main():
    people.reset()
    for f in (hammer, saw, shovel, axe, crate):
        f()
    person.layout(PARTS, SIZE)
    mesh = person.final_mesh(PARTS)
    print("triangles", {t: int(np.isin(mesh["part"], [i for i, p in enumerate(PARTS) if p.data["tool"] == t]).sum()) for t in dict.fromkeys(p.data["tool"] for p in PARTS)})
    c = person.bake(PARTS, mesh, SIZE)
    l = paint(c, None)
    n = texlib.blend_normals(c.nt, c.sheet.normal_from_height(l.h, c.tri_pos))
    ao = np.clip(l.ao * (0.3 + 0.7 * np.clip(c.ao * 1.15, 0, 1)), 0, 1)
    col = np.clip(l.c * np.clip(0.55 + 0.45 * np.clip(c.ao * 1.2, 0, 1), 0, 1)[:, None], 0, 1)
    texlib.save_rgb(f"{TEX}/camp_tools_albedo.webp", c.sheet, col, quality=92)
    texlib.save_rgb(f"{TEX}/camp_tools_normal.webp", c.sheet, n * 0.5 + 0.5, quality=94, fill=(0.5, 0.5, 1.0))
    texlib.save_rgb(f"{TEX}/camp_tools_orm.webp", c.sheet, np.stack([ao, np.clip(l.r, 0.04, 1), np.clip(l.m, 0, 1)], 1), quality=88, fill=(1, 0.8, 0))
    people.reset()
    mat = rig.material("camp_tools")
    obs = []
    for tool in dict.fromkeys(p.data["tool"] for p in PARTS):
        ids = [i for i, p in enumerate(PARTS) if p.data["tool"] == tool]
        t = mesh["t"][np.isin(mesh["part"], ids)]
        uv = np.asarray(mesh["uv"])[np.isin(mesh["part"], ids)]
        used, inv = np.unique(t, return_inverse=True)
        v = rig.to_blender(mesh["v"][used] - PARTS[ids[0]].data["at"])
        me = bpy.data.meshes.new(tool)
        me.from_pydata([tuple(x) for x in v], [], [tuple(int(k) for k in f) for f in inv.reshape(t.shape)])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1, 2).astype(np.float32).ravel())
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", np.ones(len(t), dtype=bool))
        me.set_sharp_from_angle(angle=0.75)
        ob = bpy.data.objects.new(tool, me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    rig.export(f"{people.ROOT}/assets/models/humans/camp_tools.glb", obs, animations=False)
    print("done")


if __name__ == "__main__":
    main()
