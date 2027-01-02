"""From distance grid to game mesh: clean-up, simplification, UV atlas, normals and tangents (right half only)."""
import numpy as np
import xatlas
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from . import sdf
from .curves import normalize
from .pack import pack
from .simplify import simplify


def largest_parts(v, f, share=0.02):
    """Drops closed pockets and crumbs of the extraction."""
    n = len(v)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    total = np.bincount(lab[f[:, 0]], area)
    keep = total > share * total.max()
    f = f[keep[lab[f[:, 0]]]]
    used = np.unique(f)
    remap = np.full(n, -1)
    remap[used] = np.arange(len(used))
    return v[used], remap[f]


def reduce(v, f, program, reg, triangles, detail):
    """detail(points) -> factor per vertex. Vertices keep to the symmetry plane where they touch it."""
    for _ in range(2):
        g, d = sdf.eval_gradient(program, v, reg, np.full(len(v), 0.002))
        step = np.clip(d, -0.01, 0.01)[:, None] * g
        on_plane = np.abs(v[:, 2]) < 1e-9
        v = v - step
        v[on_plane, 2] = 0.0
    assert (face_normals(v, f) * g[f[:, 0]]).sum(1).mean() > 0.5, "triangles look inwards"
    v2, f2 = simplify(v, f, triangles, detail(v))
    return largest_parts(v2, f2)


def face_normals(v, f):
    return normalize(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))


def smooth_normals(v, f):
    """Angle weighted vertex normals; the symmetry plane keeps them inside the plane."""
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    fn = normalize(fn)
    out = np.zeros_like(v)
    for k in range(3):
        a = normalize(v[f[:, (k + 1) % 3]] - v[f[:, k]])
        b = normalize(v[f[:, (k + 2) % 3]] - v[f[:, k]])
        ang = np.arccos(np.clip((a * b).sum(1), -1, 1))
        np.add.at(out, f[:, k], fn * ang[:, None])
    out[np.abs(v[:, 2]) < 1e-9, 2] = 0.0
    return normalize(out)


def _charts(v, f, n):
    """Cuts one part into charts and flattens them. Returns vertex map, faces and uv in metres."""
    a = xatlas.Atlas()
    a.add_mesh(v.astype(np.float32), f.astype(np.uint32), n.astype(np.float32))
    co = xatlas.ChartOptions()
    co.max_cost = 7.0
    co.normal_deviation_weight = 1.1
    co.roundness_weight = 0.02
    co.straightness_weight = 3.0
    co.normal_seam_weight = 0.0
    co.max_iterations = 4
    po = xatlas.PackOptions()
    po.texels_per_unit = 64.0 / max(np.ptp(v, axis=0).max(), 1e-6)
    po.bruteForce = False
    a.generate(co, po)
    m, i, uv = a[0]
    i = i.reshape(-1, 3).astype(np.int64)
    uv = uv.astype(float) * (a.width, a.height)
    m = m.astype(np.int64)
    d1, d2 = uv[i[:, 1]] - uv[i[:, 0]], uv[i[:, 2]] - uv[i[:, 0]]
    world = np.linalg.norm(np.cross(v[m[i[:, 1]]] - v[m[i[:, 0]]], v[m[i[:, 2]]] - v[m[i[:, 0]]]), axis=1).sum()
    flat = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum()
    return m, i, uv * np.sqrt(world / flat)


def atlas(parts):
    """parts: list of (vertices, faces, normals, density, uv in metres or None). Parts without uv are cut into charts; all
    share one square sheet. Returns per part (vertex map, faces, uv with v pointing down like a picture), the scale (share of
    the sheet per metre) and the used share of the sheet."""
    done = [_charts(v, f, n) if u is None else (np.arange(len(v)), f.astype(np.int64), u) for v, f, n, _, u in parts]
    uv = np.concatenate([u * p[3] for (_, _, u), p in zip(done, parts)])
    start = np.cumsum([0] + [len(d[0]) for d in done])
    faces = np.concatenate([d[1] + s for d, s in zip(done, start)])
    packed, scale, used = pack(uv, faces)
    return [(d[0], d[1], packed[s:s + len(d[0])]) for d, s in zip(done, start)], scale, used


def tangents(v, n, uv, f):
    """Per vertex tangents (xyz) and handedness (w) for u to the right and v downwards, orthogonal to the normals."""
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    d1, d2 = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    sgn = np.where(det < 0, -1.0, 1.0)
    t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * sgn[:, None]
    b = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * sgn[:, None]
    tv, bv = np.zeros_like(v), np.zeros_like(v)
    for k in range(3):
        p = f[:, k]
        x = normalize(v[f[:, (k + 1) % 3]] - v[p])
        y = normalize(v[f[:, (k + 2) % 3]] - v[p])
        ang = np.arccos(np.clip((x * y).sum(1), -1, 1))[:, None]
        proj = lambda q: normalize(q - (q * n[p]).sum(1, keepdims=True) * n[p])
        np.add.at(tv, p, proj(t) * ang)
        np.add.at(bv, p, proj(b) * ang)
    tv = normalize(tv - (tv * n).sum(1, keepdims=True) * n)
    # The bitangent cross(n, t) * w points up in the picture (usual convention of normal maps), against v.
    w = np.where((np.cross(n, tv) * bv).sum(1) < 0, 1.0, -1.0)
    return tv, w
