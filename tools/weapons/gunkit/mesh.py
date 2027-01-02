"""Shape: a thin, chainable wrapper around one Blender mesh object, plus the primitive builders."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .curves import fillet

_count = [0]


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _count[0] = 0


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


class Shape:
    """One mesh. Operations change it in place and return self, so calls can be chained."""

    def __init__(self, obj):
        self.obj = obj

    # --- construction -----------------------------------------------------------------------------
    @staticmethod
    def build(verts, faces, mat="steel_blued", face_mats=None):
        _count[0] += 1
        me = bpy.data.meshes.new("s%d" % _count[0])
        me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
        me.validate(clean_customdata=False)
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        s = Shape(ob)
        if face_mats is None:
            s.mat(mat)
        else:
            names = list(dict.fromkeys(face_mats))
            for n in names:
                me.materials.append(material(n))
            for p, n in zip(me.polygons, face_mats):
                p.material_index = names.index(n)
        return s

    def copy(self):
        me = self.obj.data.copy()
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return Shape(ob)

    def free(self):
        me = self.obj.data
        bpy.data.objects.remove(self.obj, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)

    # --- data access ------------------------------------------------------------------------------
    def verts(self):
        me = self.obj.data
        a = np.empty(len(me.vertices) * 3, np.float64)
        me.vertices.foreach_get("co", a)
        return a.reshape(-1, 3)

    def set_verts(self, v):
        self.obj.data.vertices.foreach_set("co", np.asarray(v, np.float64).ravel())
        self.obj.data.update()
        return self

    def bounds(self):
        v = self.verts()
        return v.min(0), v.max(0)

    def tris(self):
        return sum(len(p.vertices) - 2 for p in self.obj.data.polygons)

    # --- transforms -------------------------------------------------------------------------------
    def xform(self, m):
        m = Matrix(m)
        self.obj.data.transform(m)
        if m.determinant() < 0:
            self.obj.data.flip_normals()
        self.obj.data.update()
        return self

    def move(self, x=0.0, y=0.0, z=0.0):
        return self.xform(Matrix.Translation((x, y, z)))

    def rot(self, axis, deg, pivot=(0, 0, 0)):
        p = Vector(pivot)
        return self.xform(Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p))

    def scale(self, x=1.0, y=1.0, z=1.0, pivot=(0, 0, 0)):
        p = Vector(pivot)
        return self.xform(Matrix.Translation(p) @ Matrix.Diagonal((x, y, z, 1)) @ Matrix.Translation(-p))

    def mirrored(self, axis="X"):
        s = [1, 1, 1]
        s["XYZ".index(axis)] = -1
        return self.copy().scale(*s)

    def warp(self, fn):
        """fn(Nx3 array) -> Nx3 array"""
        return self.set_verts(fn(self.verts()))

    # --- materials --------------------------------------------------------------------------------
    def mat(self, name):
        me = self.obj.data
        me.materials.clear()
        me.materials.append(material(name))
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
        return self

    def mat_where(self, name, fn):
        """Gives faces another material. fn(center, normal) -> bool"""
        me = self.obj.data
        names = [m.name for m in me.materials]
        if name not in names:
            me.materials.append(material(name))
            names.append(name)
        i = names.index(name)
        for p in me.polygons:
            if fn(p.center, p.normal):
                p.material_index = i
        return self

    # --- modifiers --------------------------------------------------------------------------------
    def _apply(self, setup):
        mod = setup(self.obj)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        new = bpy.data.meshes.new_from_object(self.obj.evaluated_get(dg), depsgraph=dg)
        old = self.obj.data
        self.obj.modifiers.remove(mod)
        self.obj.data = new
        if old.users == 0:
            bpy.data.meshes.remove(old)
        return self

    def _boolean(self, other, op, keep, solver):
        other = other if isinstance(other, Shape) else Shape(other)

        def setup(ob):
            m = ob.modifiers.new("b", "BOOLEAN")
            m.operation = op
            m.object = other.obj
            m.solver = solver
            if solver == "EXACT":
                m.material_mode = "TRANSFER"
            return m
        self._apply(setup)
        if not keep:
            other.free()
        return self

    def cut(self, *others, keep=False, solver="EXACT"):
        for o in others:
            self._boolean(o, "DIFFERENCE", keep, solver)
        return self

    def add(self, *others, keep=False, solver="EXACT"):
        for o in others:
            self._boolean(o, "UNION", keep, solver)
        return self

    def common(self, other, keep=False, solver="EXACT"):
        return self._boolean(other, "INTERSECT", keep, solver)

    def clean(self, dist=2e-6, planar_deg=0.6):
        """Welds doubles and dissolves the flat leftovers of booleans, so that bevels have room."""
        bm = bmesh.new()
        bm.from_mesh(self.obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=dist)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(planar_deg), verts=bm.verts, edges=bm.edges,
                                 delimit={"MATERIAL"})
        bm.to_mesh(self.obj.data)
        bm.free()
        return self

    def bevel(self, width=0.0006, segments=2, angle=32.0, profile=0.5, clean=True):
        if clean:
            self.clean()

        def setup(ob):
            m = ob.modifiers.new("v", "BEVEL")
            m.width = width
            m.segments = segments
            m.limit_method = "ANGLE"
            m.angle_limit = math.radians(angle)
            m.profile = profile
            m.use_clamp_overlap = True
            m.miter_outer = "MITER_ARC"
            m.harden_normals = False
            m.material = -1
            return m
        return self._apply(setup)

    def subdivide_y(self, stations):
        """Cuts edge loops across the mesh at the given y positions, so that it can be bent afterwards."""
        bm = bmesh.new()
        bm.from_mesh(self.obj.data)
        for y in stations:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, y, 0), plane_no=(0, 1, 0))
        bm.to_mesh(self.obj.data)
        bm.free()
        return self

    def join(self, *others):
        """Puts meshes into one object without a boolean (overlapping shells are fine)."""
        bm = bmesh.new()
        names = []
        for s in (self,) + others:
            me = s.obj.data
            remap = []
            for m in me.materials:
                if m.name not in names:
                    names.append(m.name)
                remap.append(names.index(m.name))
            n0 = len(bm.faces)
            bm.from_mesh(me)
            bm.faces.ensure_lookup_table()
            for f in bm.faces[n0:]:
                f.material_index = remap[f.material_index] if remap else 0
        me = self.obj.data
        me.materials.clear()  # resets face indices, therefore before to_mesh
        for n in names:
            me.materials.append(material(n))
        bm.to_mesh(me)
        bm.free()
        for s in others:
            s.free()
        return self


# --------------------------------------------------------------------------------------------- primitives
def lathe(pts, seg=32, mat="steel_blued", phase=0.0, mats=None):
    """Turns (y, r) points around the bore axis. Radius 0 closes the end. mats: one material per profile segment."""
    verts, rings = [], []
    for y, r in pts:
        if r <= 1e-7:
            verts.append((0.0, y, 0.0))
            rings.append([len(verts) - 1])
        else:
            ring = []
            for i in range(seg):
                a = phase + 2 * math.pi * i / seg
                verts.append((r * math.cos(a), y, r * math.sin(a)))
                ring.append(len(verts) - 1)
            rings.append(ring)
    faces, fm = [], []
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        m = mats[k] if mats else mat
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                f = (a[0], b[i], b[j])
            elif len(b) == 1:
                f = (a[i], b[0], a[j])
            else:
                f = (a[i], b[i], b[j], a[j])
            faces.append(f)
            fm.append(m)
    if len(rings[0]) > 1:
        faces.append(tuple(rings[0]))
        fm.append(mats[0] if mats else mat)
    if len(rings[-1]) > 1:
        faces.append(tuple(reversed(rings[-1])))
        fm.append(mats[-1] if mats else mat)
    return Shape.build(verts, faces, face_mats=fm)


def tube(y0, y1, r, r_in=0.0, seg=32, mat="steel_blued", chamfer=0.0, depth=None, mat_in=None):
    """Straight tube or rod along Y, with an optional bore of a given depth at the front (y1) end."""
    c = chamfer
    pts = [(y0, 0.0), (y0, r - c), (y0 + c, r), (y1 - c, r), (y1, r - c)] if c > 0 else [(y0, 0.0), (y0, r), (y1, r)]
    if r_in > 0:
        d = depth if depth is not None else (y1 - y0) * 0.5
        pts += [(y1, r_in), (y1 - d, r_in), (y1 - d, 0.0)]
        mats = [mat] * (len(pts) - 1)
        mats[-1] = mats[-2] = mat_in or mat
        return lathe(pts, seg, mat, mats=mats)
    return lathe(pts + [(y1, 0.0)], seg, mat)


def loft(rings, mat="wood", cap=True, closed=True):
    """Skins equally sized 3D rings. Rings run counter-clockwise seen against the loft direction."""
    n = len(rings[0])
    verts = [tuple(p) for r in rings for p in r]
    faces = []
    span = n if closed else n - 1
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(span):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    if cap and closed:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    s = Shape.build(verts, faces, mat)
    return s.fix_normals()


def _fix_normals(self):
    bm = bmesh.new()
    bm.from_mesh(self.obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(self.obj.data)
    bm.free()
    return self


Shape.fix_normals = _fix_normals


def plate(points, half_width, mat="steel_blued", x=0.0, r=0.0, seg=5, axis="X"):
    """Extrudes a side-view polygon (y, z[, corner radius]) by +-half_width along X (or a top-view (x, y) one along Z)."""
    poly = fillet(points, r, seg)
    area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    if area < 0:
        poly = poly[::-1]
    n = len(poly)
    if axis == "X":
        verts = [(x - half_width, p[0], p[1]) for p in poly] + [(x + half_width, p[0], p[1]) for p in poly]
    elif axis == "Z":
        verts = [(p[0], p[1], x - half_width) for p in poly] + [(p[0], p[1], x + half_width) for p in poly]
    else:
        verts = [(p[0], x - half_width, p[1]) for p in poly] + [(p[0], x + half_width, p[1]) for p in poly]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return Shape.build(verts, faces, mat).fix_normals()


def box(cx, cy, cz, sx, sy, sz, mat="steel_blued"):
    """Box by centre and full size."""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [(cx + a * hx, cy + b * hy, cz + c * hz) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return Shape.build(v, f, mat).fix_normals()


def sweep(path, section, mat="steel_blued", up=(0, 0, 1), closed=False, scale=None, twist=None):
    """Moves a 2D section (u sideways, v up) along a 3D path with parallel-transported frames."""
    p = np.asarray(path, float)
    n = len(p)
    if closed:
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t[0], np.asarray(up, float))
    if np.linalg.norm(u) < 1e-4:
        u = np.cross(t[0], (1.0, 0, 0))
    u /= np.linalg.norm(u)
    rings = []
    for i in range(n):
        u = u - t[i] * np.dot(u, t[i])
        u /= np.linalg.norm(u)
        v = np.cross(u, t[i])
        k = 1.0 if scale is None else scale[i]
        a = 0.0 if twist is None else twist[i]
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for s in section:
            su, sv = s[0] * k, s[1] * k
            ring.append(p[i] + u * (su * ca - sv * sa) + v * (su * sa + sv * ca))
        rings.append(ring)
    if closed:
        rings.append(rings[0])
        return loft(rings, mat, cap=False)
    return loft(rings, mat)


def circle(r, n=12, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * i / n), r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def rounded_rect(w, h, r, seg=3):
    """Section (u, v) of a strap or bar."""
    return fillet([(-w / 2, -h / 2, r), (w / 2, -h / 2, r), (w / 2, h / 2, r), (-w / 2, h / 2, r)], seg=seg)


def aim_y_to(shape, origin, direction, roll_up=(0, 0, 1)):
    """Turns a shape built along +Y so that it points along direction and sits at origin."""
    d = Vector(direction).normalized()
    up = Vector(roll_up)
    x = d.cross(up)
    if x.length < 1e-5:
        x = d.cross(Vector((1, 0, 0)))
    x.normalize()
    z = x.cross(d)
    m = Matrix((x, d, z)).transposed().to_4x4()
    return shape.xform(Matrix.Translation(Vector(origin)) @ m)
