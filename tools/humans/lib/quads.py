"""Small quad mesh toolkit: sub meshes, Catmull-Clark with UVs and weights, seams along edge paths, unwrapping."""
import heapq
from collections import defaultdict

import numpy as np


class QuadMesh:
    """v (N,3) positions, f (M,4) quads, w (N,B) weights, uv (M,4,2), zone (M,) small ints, seams: set of edges."""

    def __init__(self, v, f, w, uv=None, zone=None):
        self.v = np.asarray(v, dtype=float)
        self.f = np.asarray(f, dtype=int).reshape(-1, 4)
        self.w = np.asarray(w, dtype=float)
        self.uv = np.zeros((len(self.f), 4, 2)) if uv is None else np.asarray(uv, dtype=float)
        self.zone = np.zeros(len(self.f), dtype=int) if zone is None else np.asarray(zone, dtype=int)
        self.seams = set()
        self.plain = set()  # cuts that are not seams of the garment
        self.src = np.arange(len(self.v))

    def copy(self):
        m = QuadMesh(self.v.copy(), self.f.copy(), self.w.copy(), self.uv.copy(), self.zone.copy())
        m.seams = set(self.seams)
        m.plain = set(self.plain)
        m.src = self.src.copy()
        return m


def extract(verts, faces, weights, zone=0):
    """Compacts the vertices used by faces; .src keeps the original ids."""
    faces = np.asarray(faces)
    ids, inv = np.unique(faces, return_inverse=True)
    m = QuadMesh(verts[ids], inv.reshape(faces.shape), weights[ids], zone=np.full(len(faces), zone))
    m.src = ids
    return m


def normals(v, f):
    a, b, c, d = (v[f[:, k]] for k in range(4))
    fn = np.cross(c - a, d - b)
    n = np.zeros_like(v)
    for k in range(4):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def edges(f):
    """Unique edges (E,2), face->edge index (M,4), count of faces per edge."""
    e = np.stack([f, np.roll(f, -1, 1)], -1).reshape(-1, 2)
    e = np.sort(e, 1)
    u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    return u, inv.reshape(-1, 4), cnt


def neighbours(f):
    adj = defaultdict(set)
    u, _i, _c = edges(f)
    for a, b in u:
        adj[a].add(b)
        adj[b].add(a)
    return adj


def boundary_vertices(f):
    u, _i, c = edges(f)
    return np.unique(u[c == 1])


def loops(f):
    """Ordered boundary loops as vertex id lists."""
    nxt = {}
    count = defaultdict(int)
    for q in f:
        for k in range(4):
            count[tuple(sorted((q[k], q[(k + 1) % 4])))] += 1
    for q in f:
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]
            if count[tuple(sorted((a, b)))] == 1:
                nxt[a] = b
    out, seen = [], set()
    for s in nxt:
        if s in seen:
            continue
        loop, x = [], s
        while x in nxt and x not in seen:
            seen.add(x)
            loop.append(x)
            x = nxt[x]
        out.append(loop)
    return out


def subdivide(m, smooth=True):
    """One Catmull-Clark level. Old vertices keep their indices; UVs and weights are interpolated linearly."""
    v, f = m.v, m.f
    n, k = len(v), len(f)
    u, fe, cnt = edges(f)
    ne = len(u)
    fp = v[f].mean(1)
    wfp = m.w[f].mean(1)
    mid = v[u].mean(1)
    wmid = m.w[u].mean(1)
    inner = cnt == 2
    if smooth:
        fsum = np.zeros((ne, 3))
        for c in range(4):
            np.add.at(fsum, fe[:, c], fp)
        ep = mid.copy()
        ep[inner] = (mid[inner] * 2 + fsum[inner]) / 4
        val = np.zeros(n)
        np.add.at(val, u.ravel(), 1)
        fcount = np.zeros(n)
        F = np.zeros((n, 3))
        for c in range(4):
            np.add.at(F, f[:, c], fp)
            np.add.at(fcount, f[:, c], 1)
        F /= np.maximum(fcount, 1)[:, None]
        R = np.zeros((n, 3))
        np.add.at(R, u[:, 0], mid)
        np.add.at(R, u[:, 1], mid)
        R /= np.maximum(val, 1)[:, None]
        nv = (F + 2 * R + (val - 3)[:, None] * v) / np.maximum(val, 1)[:, None]
        bd = u[~inner]
        if len(bd):
            bs = np.zeros((n, 3))
            bc = np.zeros(n)
            for a, b in ((0, 1), (1, 0)):
                np.add.at(bs, bd[:, a], v[bd[:, b]])
                np.add.at(bc, bd[:, a], 1)
            on = bc >= 2
            nv[on] = 0.75 * v[on] + 0.25 * bs[on] / bc[on][:, None]
            nv[(bc > 0) & (bc < 2)] = v[(bc > 0) & (bc < 2)]
    else:
        ep, nv = mid, v.copy()
    V = np.vstack([nv, ep, fp])
    W = np.vstack([m.w, wmid, wfp])
    e_id = n + fe
    c_id = n + ne + np.arange(k)
    uvm = (m.uv + np.roll(m.uv, -1, 1)) / 2
    uvc = m.uv.mean(1)
    fs, us, zs = [], [], []
    for c in range(4):
        prev = (c - 1) % 4
        fs.append(np.stack([f[:, c], e_id[:, c], c_id, e_id[:, prev]], 1))
        us.append(np.stack([m.uv[:, c], uvm[:, c], uvc, uvm[:, prev]], 1))
        zs.append(m.zone)
    order = np.arange(4 * k).reshape(4, k).T.ravel()
    out = QuadMesh(V, np.concatenate(fs)[order], W, np.concatenate(us)[order], np.concatenate(zs)[order])
    return out


def laplacian(v, f, it=3, lam=0.5, keep=None):
    u, _i, _c = edges(f)
    x = v.copy()
    deg = np.zeros(len(v))
    np.add.at(deg, u.ravel(), 1)
    for _ in range(it):
        s = np.zeros_like(x)
        np.add.at(s, u[:, 0], x[u[:, 1]])
        np.add.at(s, u[:, 1], x[u[:, 0]])
        y = x + lam * (s / np.maximum(deg, 1)[:, None] - x)
        if keep is not None:
            y[keep] = x[keep]
        x = y
    return x


def taubin(v, f, it=5, keep=None):
    x = v
    for _ in range(it):
        x = laplacian(x, f, 1, 0.5, keep)
        x = laplacian(x, f, 1, -0.53, keep)
    return x


def path(m, start, end, bias=None):
    """Cheapest edge path between two vertices; bias(midpoints) -> extra cost factor."""
    u, _i, _c = edges(m.f)
    ln = np.linalg.norm(m.v[u[:, 0]] - m.v[u[:, 1]], axis=1)
    if bias is not None:
        ln = ln * (1 + bias(m.v[u].mean(1)))
    g = defaultdict(list)
    for (a, b), c in zip(u, ln):
        g[a].append((b, c))
        g[b].append((a, c))
    dist, prev = {start: 0.0}, {}
    heap = [(0.0, start)]
    while heap:
        d, x = heapq.heappop(heap)
        if x == end:
            break
        if d > dist.get(x, 1e9):
            continue
        for y, c in g[x]:
            nd = d + c
            if nd < dist.get(y, 1e9):
                dist[y] = nd
                prev[y] = x
                heapq.heappush(heap, (nd, y))
    out = [end]
    while out[-1] != start:
        if out[-1] not in prev:
            return []
        out.append(prev[out[-1]])
    return out[::-1]


def add_seam(m, ids):
    for a, b in zip(ids[:-1], ids[1:]):
        m.seams.add((min(a, b), max(a, b)))


def merge(parts):
    """Concatenates meshes; returns (mesh, face ranges)."""
    v, f, w, uv, z, ranges, seams = [], [], [], [], [], [], set()
    o = fo = 0
    for p in parts:
        v.append(p.v)
        f.append(p.f + o)
        w.append(p.w)
        uv.append(p.uv)
        z.append(p.zone)
        seams |= {(a + o, b + o) for a, b in p.seams}
        ranges.append((fo, fo + len(p.f), o, o + len(p.v)))
        o += len(p.v)
        fo += len(p.f)
    m = QuadMesh(np.vstack(v), np.vstack(f), np.vstack(w), np.concatenate(uv), np.concatenate(z))
    m.seams = seams
    return m, ranges


def unwrap(m, margin=0.004, scale=None, mode=None, rotate=True):
    """Equal texel density (times `scale` per face), packed into the unit square.

    mode per face: 0 angle based unwrap along the seams, 1 automatic projection, 2 keep the UVs that are there.
    """
    import bpy

    me = bpy.data.meshes.new("uv")
    me.from_pydata([tuple(p) for p in m.v], [], [tuple(int(i) for i in q) for q in m.f])
    me.update()
    ob = bpy.data.objects.new("uv", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    me.uv_layers.new(name="UVMap")
    me.uv_layers[0].data.foreach_set("uv", m.uv.astype(np.float32).ravel())
    if m.seams:
        for e in me.edges:
            a, b = e.vertices
            if (min(a, b), max(a, b)) in m.seams:
                e.use_seam = True
    mode = np.zeros(len(m.f), dtype=int) if mode is None else np.asarray(mode)

    def choose(mask):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_mode(type="FACE")
        bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.object.mode_set(mode="OBJECT")
        me.polygons.foreach_set("select", mask)
        me.update()
        bpy.ops.object.mode_set(mode="EDIT")

    if (mode == 0).any():
        choose(mode == 0)
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT")
    if (mode == 1).any():
        choose(mode == 1)
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT")
    buf = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers[0].data.foreach_get("uv", buf)
    uv = buf.reshape(-1, 4, 2).astype(float)
    # same number of texels per metre everywhere, times the wanted density; islands are spread out so packing sees them apart
    p = m.v[m.f]
    a3 = np.linalg.norm(np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]), axis=1) / 2
    d1, d2 = uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1]
    a2 = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
    x = 0.0
    for ids in uv_islands(m.f, uv):
        s = np.sqrt(a3[ids].sum() / max(a2[ids].sum(), 1e-12)) * (1.0 if scale is None else float(np.median(np.asarray(scale)[ids])))
        q = uv[ids] * s
        lo, hi = q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0)
        uv[ids] = q - lo + np.array([x, 0.0])
        x += hi[0] - lo[0] + 0.01
    me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=rotate, rotate_method="CARDINAL", margin=margin, margin_method="FRACTION", shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    buf = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers[0].data.foreach_get("uv", buf)
    m.uv = buf.reshape(-1, 4, 2).astype(float)
    bpy.data.objects.remove(ob)
    return m


def uv_islands(f, uv):
    """Lists of faces connected in UV space."""
    key = {}
    parent = list(range(len(f)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in range(len(f)):
        for k in range(4):
            kk = (int(f[i, k]), round(float(uv[i, k, 0]), 5), round(float(uv[i, k, 1]), 5))
            if kk in key:
                parent[find(i)] = find(key[kk])
            else:
                key[kk] = i
    groups = defaultdict(list)
    for i in range(len(f)):
        groups[find(i)].append(i)
    return [np.array(g) for g in groups.values()]
