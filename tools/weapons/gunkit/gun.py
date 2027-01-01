"""Gun: named moving parts, markers, animations and paint features of one weapon."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .mesh import Shape, material


class Part:
    def __init__(self, name, shape, pivot, texel, hidden):
        self.name, self.shape, self.pivot, self.texel, self.hidden = name, shape, np.array(pivot, float), texel, hidden
        self.v = self.tri = self.cn = self.tri_mat = self.uv = None


class Gun:
    """Collects everything that build.py turns into files.

    markers   name -> (position, rotation matrix 3x3 whose columns are X right, Y forward, Z up of the marker)
    features  list of paint features, see paint.py
    view      numbers for the first-person view model (hip offset and so on), copied into the scene
    """

    def __init__(self, gun_id):
        self.id = gun_id
        self.parts = {}
        self.markers = {}
        self.features = []
        self.paint = {}
        self.view = {}
        self.anims = {}
        self.points = {}

    def part(self, name, *shapes, pivot=(0, 0, 0), texel=1.0, hidden=False):
        """Adds shapes as one node. pivot is its origin in gun space. hidden parts start invisible (hand-held rounds)."""
        first = shapes[0]
        if len(shapes) > 1:
            first.join(*shapes[1:])
        if name in self.parts:
            self.parts[name].shape.join(first)
        else:
            self.parts[name] = Part(name, first, pivot, texel, hidden)
        return first

    def marker(self, name, pos, forward=(0, 1, 0), up=(0, 0, 1)):
        f = Vector(forward).normalized()
        x = f.cross(Vector(up)).normalized()
        u = x.cross(f)
        self.markers[name] = (np.array(pos, float), np.array([x, f, u]).T)

    def tri_count(self):
        return sum(p.shape.tris() for p in self.parts.values())

    def finalize(self, sharp_deg=38.0):
        """Triangulates every part, computes weighted corner normals and stores plain arrays."""
        for p in self.parts.values():
            ob = p.shape.obj
            me = ob.data
            me.validate()
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(sharp_deg))
            w = ob.modifiers.new("w", "WEIGHTED_NORMAL")
            w.mode = "FACE_AREA_WITH_ANGLE"
            w.weight = 60
            w.keep_sharp = True
            t = ob.modifiers.new("t", "TRIANGULATE")
            t.min_vertices = 4
            t.keep_custom_normals = True
            dg = bpy.context.evaluated_depsgraph_get()
            dg.update()
            new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
            ob.modifiers.clear()
            ob.data = new
            me = new
            nt = len(me.polygons)
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            li = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", li)
            cn = np.empty(len(me.loops) * 3, np.float32)
            me.corner_normals.foreach_get("vector", cn)
            mi = np.empty(nt, np.int32)
            me.polygons.foreach_get("material_index", mi)
            names = [m.name for m in me.materials]
            assert len(me.loops) == nt * 3, p.name
            p.v = v.reshape(-1, 3)
            p.tri = li.reshape(-1, 3)
            p.cn = cn.reshape(-1, 3, 3)
            p.tri_mat = np.array([names[i] for i in mi]) if nt else np.array([])
        return self

    def report(self):
        lo = np.min([p.v.min(0) for p in self.parts.values()], 0)
        hi = np.max([p.v.max(0) for p in self.parts.values()], 0)
        print("%s: %d triangles in %d parts, size %.3f x %.3f x %.3f" % (
            self.id, sum(len(p.tri) for p in self.parts.values()), len(self.parts), *(hi - lo)))
        for p in self.parts.values():
            print("   %-12s %6d tris  %s" % (p.name, len(p.tri), ",".join(sorted(set(p.tri_mat)))))
