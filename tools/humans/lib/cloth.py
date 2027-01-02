"""Garment tubes: wrap a dense grid around a limb and let Blender's cloth solver buckle it into natural folds."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def smooth_path(points, n, sigma):
    """Polyline -> n evenly spaced, rounded points and unit tangents."""
    from scipy.ndimage import gaussian_filter1d

    pts = np.asarray(points, dtype=float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    u = np.linspace(0, s[-1], n)
    p = np.stack([np.interp(u, s, pts[:, k]) for k in range(3)], 1)
    step = s[-1] / (n - 1)
    ext0 = p[0] - (p[1] - p[0]) * np.arange(60, 0, -1)[:, None]
    ext1 = p[-1] + (p[-1] - p[-2]) * np.arange(1, 61)[:, None]
    q = gaussian_filter1d(np.vstack([ext0, p, ext1]), sigma / step, axis=0)[60:-60]
    t = np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    return q, t


def frames(t, ref):
    """Right-handed frames (x = ref side, y) around the tangents."""
    ref = np.asarray(ref, dtype=float)
    x = ref - (t @ ref)[:, None] * t
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(t, x)
    return x, y


def wrap(verts, faces, path, x, y, n_theta, reach=0.16):
    """Distance from the path to the body surface for every (ring, angle)."""
    tree = BVHTree.FromPolygons([tuple(v) for v in verts], [tuple(int(i) for i in f) for f in faces])
    th = np.linspace(0, 2 * np.pi, n_theta, endpoint=False)
    r = np.zeros((len(path), n_theta))
    for i, c in enumerate(path):
        for k, a in enumerate(th):
            d = np.cos(a) * x[i] + np.sin(a) * y[i]
            hit = tree.ray_cast(Vector(c), Vector(d), reach)
            r[i, k] = hit[3] if hit[0] is not None else np.nan
    for i in range(len(path)):
        bad = np.isnan(r[i])
        if bad.all():
            r[i] = r[i - 1] if i else 0.05
        elif bad.any():
            r[i, bad] = np.interp(th[bad], th[~bad], r[i, ~bad], period=2 * np.pi)
    return r, th


def grid_faces(rows, cols, closed=True):
    f = []
    c_end = cols if closed else cols - 1
    for i in range(rows - 1):
        for k in range(c_end):
            a = i * cols + k
            b = i * cols + (k + 1) % cols
            f.append((a, b, b + cols, a + cols))
    return f


def simulate(name, start, rest, faces, body_verts, body_faces, pin, frames_n=40, gravity=(0, -2.0, 0), mass=0.25, tension=25.0,
             bending=0.25, self_collision=False, friction=8.0, thickness=0.0015, quality=6, damping=8.0):
    """start/rest: (N,3); pin: weight per vertex 0..1. Returns the settled vertices."""
    sc = bpy.context.scene
    sc.gravity = gravity
    me = bpy.data.meshes.new(name + "_body")
    me.from_pydata([tuple(v) for v in body_verts], [], [tuple(int(i) for i in f) for f in body_faces])
    body = bpy.data.objects.new(name + "_body", me)
    sc.collection.objects.link(body)
    col = body.modifiers.new("col", "COLLISION")
    body.collision.thickness_outer = thickness
    body.collision.thickness_inner = 0.02
    body.collision.cloth_friction = friction

    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in start], [], [tuple(int(i) for i in f) for f in faces])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name="pin")
    for i in np.nonzero(pin > 0)[0]:
        vg.add([int(i)], float(pin[i]), "REPLACE")
    ob.shape_key_add(name="Basis")
    key = ob.shape_key_add(name="rest")
    key.data.foreach_set("co", np.asarray(rest, dtype=np.float32).ravel())
    key.value = 0.0
    mod = ob.modifiers.new("cloth", "CLOTH")
    st = mod.settings
    st.quality = quality
    st.mass = mass
    st.tension_stiffness = tension
    st.compression_stiffness = tension
    st.shear_stiffness = tension * 0.4
    st.bending_stiffness = bending
    st.tension_damping = damping
    st.compression_damping = damping
    st.shear_damping = damping
    st.air_damping = 2.0
    st.vertex_group_mass = "pin"
    st.pin_stiffness = 1.0
    st.rest_shape_key = key
    cs = mod.collision_settings
    cs.use_collision = True
    cs.distance_min = thickness
    cs.collision_quality = 3
    cs.use_self_collision = self_collision
    cs.self_distance_min = 0.002
    mod.point_cache.frame_start = 1
    mod.point_cache.frame_end = frames_n
    for f in range(1, frames_n + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    m = ev.to_mesh()
    out = np.empty(len(m.vertices) * 3, dtype=np.float32)
    m.vertices.foreach_get("co", out)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(body)
    return out.reshape(-1, 3).astype(float)


def drape(mesh, collider, pins, slack=0.08, frames_n=30, gravity=(0, -6.0, 0), mass=0.3, tension=18.0, bending=0.25, quality=5, thickness=0.002,
          friction=12.0, slack_weight=None, self_collision=False, damping=6.0):
    """Settles a quad garment (QuadMesh) over collider = list of (verts, faces). pins: weights 0..1.

    slack > 0 makes the cloth larger than the garment it starts from, which buckles into folds.
    """
    sc = bpy.context.scene
    sc.gravity = gravity
    sc.use_gravity = True
    obs = []
    for cv, cf in collider:
        me = bpy.data.meshes.new("col")
        me.from_pydata([tuple(v) for v in cv], [], [tuple(int(i) for i in f) for f in cf])
        ob = bpy.data.objects.new("col", me)
        sc.collection.objects.link(ob)
        ob.modifiers.new("c", "COLLISION")
        ob.collision.thickness_outer = thickness
        ob.collision.thickness_inner = 0.03
        ob.collision.cloth_friction = friction
        obs.append(ob)
    me = bpy.data.meshes.new("cloth")
    me.from_pydata([tuple(v) for v in mesh.v], [], [tuple(int(i) for i in f) for f in mesh.f])
    ob = bpy.data.objects.new("cloth", me)
    sc.collection.objects.link(ob)
    vg = ob.vertex_groups.new(name="pin")
    for i in np.nonzero(pins > 0)[0]:
        vg.add([int(i)], float(pins[i]), "REPLACE")
    mod = ob.modifiers.new("cloth", "CLOTH")
    st = mod.settings
    st.quality = quality
    st.mass = mass
    st.tension_stiffness = st.compression_stiffness = tension
    st.shear_stiffness = tension * 0.35
    st.bending_stiffness = bending
    st.tension_damping = st.compression_damping = st.shear_damping = damping
    st.air_damping = 2.0
    st.vertex_group_mass = "pin"
    st.pin_stiffness = 1.0
    if slack_weight is None:
        st.shrink_min = -slack
    else:
        sg = ob.vertex_groups.new(name="slack")
        for i, x in enumerate(slack_weight):
            sg.add([int(i)], float(x), "REPLACE")
        st.vertex_group_shrink = "slack"
        st.shrink_min = 0.0
        st.shrink_max = -slack
    cs = mod.collision_settings
    cs.use_collision = True
    cs.distance_min = thickness
    cs.collision_quality = 3
    cs.use_self_collision = self_collision
    cs.self_distance_min = 0.002
    mod.point_cache.frame_end = frames_n
    for f in range(1, frames_n + 1):
        sc.frame_set(f)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    out = np.empty(len(m.vertices) * 3, dtype=np.float32)
    m.vertices.foreach_get("co", out)
    ev.to_mesh_clear()
    for o in obs + [ob]:
        bpy.data.objects.remove(o)
    return out.reshape(-1, 3).astype(float)
