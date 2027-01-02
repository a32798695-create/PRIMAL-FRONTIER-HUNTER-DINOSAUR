"""A clothed person as a list of parts that share one atlas: layout, high to low baking in UV space, final triangles."""
from types import SimpleNamespace

import bpy
import numpy as np
from scipy.spatial import cKDTree

from . import quads, texlib
from .quads import QuadMesh


class Part:
    """low: quads that own the UV layout; hi_v: positions of subdivide(subdivide(low)) when a simulation shaped it."""

    def __init__(self, name, kind, low, hi_v=None, density=1.0, uv="seams", budget=None, smooth=True, mirror_of=None, data=None):
        self.name, self.kind, self.low, self.hi_v = name, kind, low, hi_v
        self.density, self.uv, self.budget, self.smooth, self.mirror_of = density, uv, budget, smooth, mirror_of
        self.data = data or {}

    def high(self):
        a = quads.subdivide(self.low, self.smooth)
        b = quads.subdivide(a, self.smooth)
        if self.hi_v is not None:
            b.v = self.hi_v
        return b

    def mid(self):
        a = quads.subdivide(self.low, self.smooth)
        if self.hi_v is not None:
            b = quads.subdivide(a, False)
            b.v = quads.laplacian(self.hi_v, b.f, 2, 0.5)
            a.v = b.v[: len(a.v)]
        return a


def mirrored(part, name):
    """The same part on the other side of the body, sharing texels with the original."""
    low = part.low.copy()
    low.v = low.v * np.array([-1.0, 1, 1])
    low.f = low.f[:, ::-1].copy()
    low.uv = low.uv[:, ::-1].copy()
    low.w = low.w[:, part.data["swap"]]
    hi = None if part.hi_v is None else part.hi_v * np.array([-1.0, 1, 1])
    return Part(name, part.kind, low, hi, part.density, part.uv, part.budget, part.smooth, part, part.data)


def swap_columns(names):
    ix = {n: i for i, n in enumerate(names)}
    return np.array([ix[n[:-1] + ("R" if n.endswith(".L") else "L")] if n[-2:] in (".L", ".R") else i for n, i in ix.items()])


def layout(parts, size, margin_px=5):
    own = [p for p in parts if p.mirror_of is None]
    m, rng = quads.merge([p.low for p in own])
    dens = np.concatenate([np.broadcast_to(p.density, (len(p.low.f),)) for p in own])
    mode = np.concatenate([np.full(len(p.low.f), {"seams": 0, "smart": 1, "keep": 2}[p.uv]) for p in own])
    quads.unwrap(m, margin=margin_px / size, scale=dens, mode=mode)
    for p, (a, b, _c, _d) in zip(own, rng):
        p.low.uv = m.uv[a:b]
    for p in parts:
        if p.mirror_of is not None:
            p.low.uv = p.mirror_of.low.uv[:, ::-1].copy()
    return m


def tri_quads(f):
    """Two triangles per quad and the corner picks."""
    t = np.stack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]], 1).reshape(-1, 3)
    return t


def tri_corners(c):
    return np.stack([c[:, [0, 1, 2]], c[:, [0, 2, 3]]], 1).reshape(-1, 3, c.shape[-1])


def decimate(v, f, uv, tris):
    """Blender collapse decimation that respects UV borders. Returns (v, triangles, corner uv)."""
    me = bpy.data.meshes.new("dec")
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f])
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.asarray(uv, dtype=np.float32).ravel())
    ob = bpy.data.objects.new("dec", me)
    bpy.context.scene.collection.objects.link(ob)
    n = sum(len(q) - 2 for q in f)
    if tris and tris < n:
        mod = ob.modifiers.new("d", "DECIMATE")
        mod.ratio = tris / n
        mod.use_collapse_triangulate = True
    tm = ob.modifiers.new("t", "TRIANGULATE")
    tm.min_vertices = 4
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    ov = np.empty(len(m.vertices) * 3, dtype=np.float32)
    m.vertices.foreach_get("co", ov)
    lt = np.empty(len(m.loops), dtype=np.int32)
    m.loops.foreach_get("vertex_index", lt)
    lu = np.empty(len(m.loops) * 2, dtype=np.float32)
    m.uv_layers[0].data.foreach_get("uv", lu)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    return ov.reshape(-1, 3).astype(float), lt.reshape(-1, 3), lu.reshape(-1, 3, 2).astype(float)


def final_mesh(parts, sharp=None):
    """Triangles of all parts: dict with v, t, uv, w, part (per triangle)."""
    V, T, U, W, P, o = [], [], [], [], [], 0
    for i, p in enumerate(parts):
        if p.budget:
            src = p.mid()
            v, t, uv = decimate(src.v, src.f, src.uv, p.budget)
            d, k = cKDTree(src.v).query(v, k=3)
            g = 1 / (d + 1e-5)
            w = (src.w[k] * g[..., None]).sum(1) / g.sum(1)[:, None]
        else:
            v, t, uv, w = p.low.v, tri_quads(p.low.f), tri_corners(p.low.uv), p.low.w
            if p.hi_v is not None:
                v = p.mid().v[: len(v)]
        V.append(v)
        T.append(t + o)
        U.append(uv)
        W.append(w)
        P.append(np.full(len(t), i))
        o += len(v)
    return dict(v=np.vstack(V), t=np.vstack(T), uv=np.concatenate(U), w=np.vstack(W), part=np.concatenate(P))


def corner_frames(mesh, sharp=1.0):
    """Blender's own loop normals, tangents and signs, so the baked map fits the exported mesh."""
    me = bpy.data.meshes.new("tan")
    me.from_pydata([tuple(p) for p in mesh["v"]], [], [tuple(int(i) for i in q) for q in mesh["t"]])
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", mesh["uv"].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(mesh["t"]), dtype=bool))
    if sharp:
        me.set_sharp_from_angle(angle=sharp)
    me.calc_tangents(uvmap="UVMap")
    n = len(me.loops)
    nn, tt, ss = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n, np.float32)
    me.loops.foreach_get("normal", nn)
    me.loops.foreach_get("tangent", tt)
    me.loops.foreach_get("bitangent_sign", ss)
    bpy.data.meshes.remove(me)
    return nn.reshape(-1, 3, 3), tt.reshape(-1, 3, 3), ss.reshape(-1, 3)


def vertex_ao(v, f, distance=0.16, samples=40):
    """Ambient occlusion per vertex through Cycles."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.render.threads_mode, sc.render.threads = "FIXED", 3
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = distance
    me = bpy.data.meshes.new("ao")
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f])
    me.update()
    me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool))
    me.materials.append(bpy.data.materials.new("ao"))
    at = me.color_attributes.new("ao", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = at
    ob = bpy.data.objects.new("ao", me)
    sc.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    c = np.empty(len(v) * 4, dtype=np.float32)
    at.data.foreach_get("color", c)
    bpy.data.objects.remove(ob)
    return c.reshape(-1, 4)[:, 0]


def curvature(v, f, n, smooth=1):
    """Signed bend per vertex in 1/m, positive on ridges."""
    u, _i, _c = quads.edges(f)
    s, deg, ln = np.zeros_like(v), np.zeros(len(v)), np.zeros(len(v))
    e = np.linalg.norm(v[u[:, 0]] - v[u[:, 1]], axis=1)
    for a, b in ((0, 1), (1, 0)):
        np.add.at(s, u[:, a], v[u[:, b]])
        np.add.at(deg, u[:, a], 1)
        np.add.at(ln, u[:, a], e)
    deg = np.maximum(deg, 1)
    c = ((v - s / deg[:, None]) * n).sum(1) / np.maximum(ln / deg, 1e-5) ** 2
    for _ in range(smooth):
        q = np.zeros(len(v))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(q, u[:, a], c[u[:, b]])
        c = 0.5 * c + 0.5 * q / deg
    return c


def uv_borders(low, size):
    """Border edges of the UV islands as densely sampled points: (px, py), arc length px, kind 0 open edge / 1 seam / 2 plain cut."""
    f, uv = low.f, low.uv
    owner = {}
    for i in range(len(f)):
        for k in range(4):
            a, b = int(f[i, k]), int(f[i, (k + 1) % 4])
            owner.setdefault((min(a, b), max(a, b)), []).append((i, k))
    nxt, kinds = {}, {}
    key = lambda p: (round(float(p[0]) * size * 8), round(float(p[1]) * size * 8))
    for lst in owner.values():
        border = []
        if len(lst) == 1:
            border = [(lst[0], 0)]
        else:
            (i, k), (j, l) = lst[0], lst[1]
            p = {key(uv[i, k]), key(uv[i, (k + 1) % 4])}
            q = {key(uv[j, l]), key(uv[j, (l + 1) % 4])}
            if p != q:
                a, b = sorted((int(f[i, k]), int(f[i, (k + 1) % 4])))
                kind = 2 if (a, b) in low.plain else 1
                border = [((i, k), kind), ((j, l), kind)]
        for (i, k), kind in border:
            a, b = uv[i, k], uv[i, (k + 1) % 4]
            nxt.setdefault(key(a), []).append((key(b), a, b, kind))
    pts, arcs, ks = [], [], []
    while nxt:
        start = next(iter(nxt))
        cur, s = start, 0.0
        while cur in nxt:
            lst = nxt[cur]
            to, a, b, kind = lst.pop()
            if not lst:
                del nxt[cur]
            d = np.linalg.norm(b - a) * size
            m = max(int(d / 0.7), 1)
            t = (np.arange(m) + 0.5) / m
            pts.append((a + (b - a) * t[:, None]) * size)
            arcs.append(s + t * d)
            ks.append(np.full(m, kind))
            s += d
            cur = to
    if not pts:
        return np.zeros((0, 2)), np.zeros(0), np.zeros(0, dtype=int)
    return np.vstack(pts), np.concatenate(arcs), np.concatenate(ks)


def bake(parts, mesh, size, ao_distance=0.16, reach_px=40):
    """Everything the painters need, per covered texel of the low mesh."""
    own = [p for p in parts if p.mirror_of is None]
    highs = [p.high() for p in parts]
    av = np.vstack([h.v for h in highs])
    off = np.cumsum([0] + [len(h.v) for h in highs])
    af = np.vstack([h.f + o for h, o in zip(highs, off)])
    ao = vertex_ao(av, af, ao_distance)
    keep = np.isin([id(p) for p in parts], [id(p) for p in own])
    idx = {id(p): i for i, p in enumerate(parts)}
    tv, tt, tu, tn, ta, tc, tp = [], [], [], [], [], [], []
    o = 0
    for p in own:
        i = idx[id(p)]
        h = highs[i]
        n = quads.normals(h.v, h.f)
        tv.append(h.v)
        tn.append(n)
        ta.append(ao[off[i]: off[i + 1]])
        tc.append(curvature(h.v, h.f, n))
        tt.append(tri_quads(h.f) + o)
        tu.append(tri_corners(h.uv))
        tp.append(np.full(len(h.f) * 2, i))
        o += len(h.v)
    _ = keep
    tv, tn, tt = np.vstack(tv), np.vstack(tn), np.vstack(tt)
    hs = texlib.Sheet(np.concatenate(tu), size)
    data = np.hstack([tv, tn, np.concatenate(ta)[:, None], np.concatenate(tc)[:, None]])
    himg = texlib.pad(hs.image(hs.sample(data[tt])), hs.mask, 10)

    owned = np.isin(mesh["part"], [idx[id(p)] for p in own])
    lt, lu, lp = mesh["t"][owned], mesh["uv"][owned], mesh["part"][owned]
    ls = texlib.Sheet(lu, size)
    nn, tg, sg = corner_frames(mesh)
    N, Tn, S = ls.sample(nn[owned]), ls.sample(tg[owned]), ls.sample(sg[owned])
    q = himg[ls.mask]
    c = SimpleNamespace()
    c.sheet = ls
    c.p = q[:, :3].astype(np.float64)
    c.n = q[:, 3:6]
    c.n = c.n / np.maximum(np.linalg.norm(c.n, axis=1, keepdims=True), 1e-9)
    c.ao = np.clip(q[:, 6], 0, 1)
    c.curv = q[:, 7]
    c.part = lp[ls.t]
    c.low_p = ls.sample(mesh["v"][lt])
    c.tri_pos = mesh["v"][lt]
    B = np.cross(N, Tn) * np.sign(S)[:, None]
    nt = np.stack([(c.n * Tn).sum(1), (c.n * B).sum(1), (c.n * N).sum(1)], 1)
    nt[:, 2] = np.maximum(nt[:, 2], 0.15)
    c.nt = nt / np.linalg.norm(nt, axis=1, keepdims=True)
    yy, xx = np.nonzero(ls.mask)
    px = np.stack([xx + 0.5, size - (yy + 0.5)], 1)
    n = len(px)
    c.uv_m = np.zeros((n, 2), dtype=np.float64)
    c.texel = np.zeros(n, dtype=np.float32)
    c.dist = np.full(n, 1.0, dtype=np.float32)
    c.arc = np.zeros(n, dtype=np.float32)
    c.edge = np.zeros(n, dtype=np.int8)
    for p in own:
        i = idx[id(p)]
        m = c.part == i
        if not m.any():
            continue
        tr, tu2 = p.low.v[tri_quads(p.low.f)], tri_corners(p.low.uv)
        a3 = np.linalg.norm(np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]), axis=1).sum()
        e1, e2 = tu2[:, 1] - tu2[:, 0], tu2[:, 2] - tu2[:, 0]
        a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum()
        mpt = float(np.sqrt(a3 / max(a2, 1e-12)) / size)
        c.texel[m] = mpt
        c.uv_m[m] = px[m] * mpt
        pts, arc, kind = uv_borders(p.low, size)
        if len(pts):
            d, k = cKDTree(pts).query(px[m], distance_upper_bound=reach_px, workers=3)
            hit = np.isfinite(d)
            dd, aa, kk = np.full(m.sum(), 1.0), np.zeros(m.sum()), np.zeros(m.sum(), dtype=np.int8)
            dd[hit], aa[hit], kk[hit] = d[hit] * mpt, arc[k[hit]] * mpt, kind[k[hit]]
            c.dist[m], c.arc[m], c.edge[m] = dd, aa, kk
    return c
