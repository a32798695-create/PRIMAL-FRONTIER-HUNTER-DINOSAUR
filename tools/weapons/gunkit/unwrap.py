"""UV atlas (xatlas), texel rasteriser, ambient occlusion and edge maps."""
import math

import bpy
import numba as nb
import numpy as np
import xatlas
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree


def pack(gun, size=2048, padding=5):
    """One atlas for all parts. Larger part.texel = more texels. Stores uv (v up) per corner."""
    def attempt(tpu):
        atlas = xatlas.Atlas()
        for p in gun.parts.values():
            pos = p.v[p.tri].reshape(-1, 3) * p.texel
            # weld by position and normal so that charts can grow over smooth edges
            key = np.round(np.hstack([pos * 1e5, p.cn.reshape(-1, 3) * 50])).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            atlas.add_mesh(pos[first].astype(np.float32), inv.reshape(-1, 3).astype(np.uint32), p.cn.reshape(-1, 3)[first].astype(np.float32))
        co = xatlas.ChartOptions()
        co.max_iterations = 3
        co.normal_deviation_weight = 2.0
        co.roundness_weight = 0.01
        co.straightness_weight = 6.0
        co.normal_seam_weight = 1.0
        co.max_cost = 2.4
        po = xatlas.PackOptions()
        po.padding = padding
        po.resolution = size
        po.texels_per_unit = tpu
        po.bilinear = True
        po.bruteForce = False
        po.rotate_charts = True
        atlas.generate(co, po)
        return atlas

    lo, hi, best = 120.0, 12000.0, None
    for _ in range(12):
        mid = math.sqrt(lo * hi)
        a = attempt(mid)
        if a.atlas_count == 1:
            best, lo = (a, mid), mid
        else:
            hi = mid
        if hi / lo < 1.02:
            break
    atlas, tpu = best
    for k, p in enumerate(gun.parts.values()):
        vmap, idx, uv = atlas[k]
        assert len(idx) == len(p.tri), "xatlas dropped triangles of " + p.name
        w = np.array([size, size], np.float32)
        q = uv * np.array([atlas.width, atlas.height], np.float32) / w
        q[:, 1] = 1.0 - q[:, 1]
        p.uv = q[idx].astype(np.float32)
    print("atlas: %d charts, %.0f texels per metre, fill %.0f %%" % (atlas.chart_count, tpu, 100 * atlas.utilization))
    return tpu


@nb.njit
def _raster(uv, size, tri_id, bary, pad):
    for t in range(uv.shape[0]):
        x0, y0 = uv[t, 0, 0] * size - 0.5, (1 - uv[t, 0, 1]) * size - 0.5
        x1, y1 = uv[t, 1, 0] * size - 0.5, (1 - uv[t, 1, 1]) * size - 0.5
        x2, y2 = uv[t, 2, 0] * size - 0.5, (1 - uv[t, 2, 1]) * size - 0.5
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        xa, xb = max(0, int(math.floor(min(x0, x1, x2) - pad))), min(size - 1, int(math.ceil(max(x0, x1, x2) + pad)))
        ya, yb = max(0, int(math.floor(min(y0, y1, y2) - pad))), min(size - 1, int(math.ceil(max(y0, y1, y2) + pad)))
        # tolerance in barycentric units for a border of `pad` pixels
        l0, l1, l2 = math.hypot(x2 - x1, y2 - y1), math.hypot(x0 - x2, y0 - y2), math.hypot(x1 - x0, y1 - y0)
        aa = abs(area)
        e0, e1, e2 = pad * l0 / aa, pad * l1 / aa, pad * l2 / aa
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                w0 = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) / area
                w1 = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) / area
                w2 = 1.0 - w0 - w1
                inside = w0 >= 0 and w1 >= 0 and w2 >= 0
                if inside or (tri_id[y, x] < 0 and w0 >= -e0 and w1 >= -e1 and w2 >= -e2):
                    if pad > 0 and not inside and tri_id[y, x] >= 0:
                        continue
                    tri_id[y, x] = t
                    bary[y, x, 0], bary[y, x, 1] = w0, w1


class Texels:
    """Every covered texel with its surface point. Arrays are compressed to the covered ones; idx maps back."""

    def __init__(self, gun, size):
        parts = list(gun.parts.values())
        self.size = size
        v = np.concatenate([p.v[p.tri] for p in parts])
        cn = np.concatenate([p.cn for p in parts])
        uv = np.concatenate([p.uv for p in parts])
        self.mat_names = sorted(set(m for p in parts for m in p.tri_mat))
        tm = np.concatenate([[self.mat_names.index(m) for m in p.tri_mat] for p in parts]).astype(np.int16)
        tp = np.concatenate([np.full(len(p.tri), i) for i, p in enumerate(parts)]).astype(np.int16)
        self.part_names = [p.name for p in parts]
        tri_id = np.full((size, size), -1, np.int32)
        bary = np.zeros((size, size, 2), np.float32)
        _raster(uv.astype(np.float64), size, tri_id, bary, 0.0)
        _raster(uv.astype(np.float64), size, tri_id, bary, 1.2)
        mask = tri_id >= 0
        self.mask = mask
        self.idx = np.flatnonzero(mask)
        t = tri_id[mask]
        b = bary[mask]
        w = np.stack([b[:, 0], b[:, 1], 1 - b[:, 0] - b[:, 1]], 1)[:, :, None]
        self.tri = t
        self.p = (v[t] * w).sum(1).astype(np.float32)
        n = (cn[t] * w).sum(1)
        self.n = (n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]).astype(np.float32)
        self.mat = tm[t]
        self.part = tp[t]
        # size of one texel in metres along u and v (v up), for turning heights into normals
        e1, e2 = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
        d1, d2 = (uv[:, 1] - uv[:, 0]) * size, (uv[:, 2] - uv[:, 0]) * size
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        du = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]
        dv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
        self.du = np.linalg.norm(du, axis=1)[t].astype(np.float32)
        self.dv = np.linalg.norm(dv, axis=1)[t].astype(np.float32)
        self.gun = gun
        self._near = None

    def image(self, values, fill=0.0, bleed=True):
        """Scatters per-texel values into an image and grows them over the gaps."""
        values = np.asarray(values, np.float32)
        shape = (self.size, self.size) + values.shape[1:]
        im = np.full(shape, fill, np.float32)
        im.reshape((-1,) + values.shape[1:])[self.idx] = values
        if bleed:
            if self._near is None:
                self._near = distance_transform_edt(~self.mask, return_distances=False, return_indices=True)
            im = im[self._near[0], self._near[1]]
        return im

    def sample(self, im):
        return im.reshape((-1,) + im.shape[2:])[self.idx]


def _edges(p):
    """Mesh edges of a part: end points, bend in radians, convex flag and the two adjacent triangles."""
    q = np.round(p.v * 2e5).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    tri = inv.ravel()[p.tri]
    fn = np.cross(p.v[p.tri[:, 1]] - p.v[p.tri[:, 0]], p.v[p.tri[:, 2]] - p.v[p.tri[:, 0]])
    ln = np.linalg.norm(fn, axis=1)
    fn = fn / np.maximum(ln, 1e-14)[:, None]
    cen = p.v[p.tri].mean(1)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    ev = np.concatenate([p.tri[:, [0, 1]], p.tri[:, [1, 2]], p.tri[:, [2, 0]]])
    f = np.tile(np.arange(len(tri)), 3)
    key = np.sort(e, 1)
    order = np.lexsort((key[:, 1], key[:, 0]))
    k = key[order]
    same = np.flatnonzero((k[1:] == k[:-1]).all(1))
    a, b = order[same], order[same + 1]
    fa, fb = f[a], f[b]
    ok = (ln[fa] > 1e-12) & (ln[fb] > 1e-12)
    a, fa, fb = a[ok], fa[ok], fb[ok]
    bend = np.arccos(np.clip((fn[fa] * fn[fb]).sum(1), -1, 1))
    convex = ((cen[fb] - cen[fa]) * fn[fa]).sum(1) < 0
    return p.v[ev[a, 0]], p.v[ev[a, 1]], bend, convex, fa, fb


def edge_maps(gun, tx, radius=0.0016, min_deg=11.0, spacing=0.0004):
    """Convex and concave edge strength at each texel, 0..~1.5: the bend of nearby mesh edges of the same material."""
    bins = {}
    for p in gun.parts.values():
        p0, p1, bend, convex, fa, fb = _edges(p)
        mats = np.array([tx.mat_names.index(m) for m in p.tri_mat])
        for i in np.flatnonzero(bend > math.radians(min_deg)):
            length = float(np.linalg.norm(p1[i] - p0[i]))
            m = max(1, int(length / spacing))
            t = (np.arange(m) + 0.5) / m
            q = p0[i] + (p1[i] - p0[i]) * t[:, None]
            w = np.full(m, bend[i] * length / m)
            for mat in {mats[fa[i]], mats[fb[i]]}:
                bins.setdefault((bool(convex[i]), mat), []).append((q, w))
    out = [np.zeros(len(tx.p), np.float32), np.zeros(len(tx.p), np.float32)]
    for (convex, mat), items in bins.items():
        q, w = np.concatenate([i[0] for i in items]), np.concatenate([i[1] for i in items])
        sel = np.flatnonzero(tx.mat == mat)
        d, i = cKDTree(q).query(tx.p[sel], k=10, distance_upper_bound=radius, workers=3)
        kd = np.clip(1 - (d / radius) ** 2, 0, 1) ** 2
        kd[~np.isfinite(d)] = 0
        i = np.where(i >= len(w), 0, i)
        out[0 if convex else 1][sel] = (kd * w[i]).sum(1) / (radius * 1.07)
    return out


def damage(tx, seed=1, fine=700, deep=90, dents=60):
    """Scratches that really run over the surface and a few dents. Returns (fine, deep, dent) masks 0..1."""
    rng = np.random.default_rng(seed)
    sub = np.arange(0, len(tx.p), max(1, len(tx.p) // 500000))
    p, n = tx.p[sub], tx.n[sub]
    tree = cKDTree(p)

    def lines(count, lmin, lmax, step):
        i = rng.integers(0, len(p), count)
        pos, nor = p[i].copy(), n[i].copy()
        # scratches prefer to run across or along the weapon, not in random circles
        d = rng.normal(size=(count, 3)) * np.array([1.0, 0.8, 1.0])
        length = lmin * (lmax / lmin) ** rng.random(count)
        bend = rng.normal(0, 0.05, count)
        pts, age = [], []
        for k in range(int(lmax / step)):
            d -= nor * (d * nor).sum(1)[:, None]
            d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
            d += np.cross(nor, d) * bend[:, None]
            live = k * step < length
            pts.append(pos[live])
            t = k * step / length[live]
            age.append(np.clip(np.minimum(t, 1 - t) * 6, 0, 1))
            # move freely and drop back onto the surface; snapping to texels would give right-angled zigzags
            q = pos + d * step
            j = tree.query(q, workers=3)[1]
            nor = n[j].copy()
            pos = q - nor * ((q - p[j]) * nor).sum(1)[:, None]
        return np.concatenate(pts), np.concatenate(age).astype(np.float32)

    def stamp(pts, weight, r):
        d, i = cKDTree(pts).query(tx.p, distance_upper_bound=r, workers=3)
        ok = np.isfinite(d)
        m = np.zeros(len(tx.p), np.float32)
        m[ok] = np.clip(1.3 - 1.3 * d[ok] / r, 0, 1) * weight[i[ok]]
        return m
    texel = float(np.median(tx.du))
    a, wa = lines(fine, 0.004, 0.028, 0.0007)
    b, wb = lines(deep, 0.008, 0.050, 0.0007)
    c = p[rng.integers(0, len(p), dents)]
    r = 0.0012 + 0.0030 * rng.random(dents) ** 2
    d, i = cKDTree(c).query(tx.p, distance_upper_bound=0.005, workers=3)
    dent = np.zeros(len(tx.p), np.float32)
    ok = np.isfinite(d)
    dent[ok] = np.clip(1 - d[ok] / r[i[ok]], 0, 1)
    return stamp(a, wa * rng.uniform(0.35, 1.0), max(0.00022, texel * 0.75)), stamp(b, wb, max(0.00042, texel * 1.1)), dent


def bake_ao(gun, size=1024, samples=24, distance=0.07):
    """Ambient occlusion of the assembled weapon with Cycles; hidden parts are baked alone."""
    bpy.ops.preferences.addon_enable(module="cycles")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 3
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = distance
    im = bpy.data.images.new("ao", size, size, float_buffer=True)
    mat = bpy.data.materials.new("bake")
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = im
    mat.node_tree.nodes.active = node
    objs = []
    offset = 0
    for p in gun.parts.values():
        me = bpy.data.meshes.new("bake_" + p.name)
        v = p.v.copy()
        if p.hidden:
            offset += 1
            v[:, 0] += 5.0 * offset
        me.from_pydata(v.tolist(), [], p.tri.tolist())
        lay = me.uv_layers.new(name="uv")
        lay.data.foreach_set("uv", p.uv.reshape(-1))
        me.normals_split_custom_set(p.cn.reshape(-1, 3).tolist())
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        sc.collection.objects.link(ob)
        objs.append(ob)
        p.shape.obj.hide_render = True
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="AO", margin=4, use_clear=True)
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    ao = a.reshape(size, size, 4)[::-1, :, 0].copy()
    for ob in objs:
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.images.remove(im)
    return ao
