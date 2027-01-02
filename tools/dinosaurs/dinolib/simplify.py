"""Quadric edge collapse with a detail weight per vertex, written for half animals: vertices on the symmetry plane stay on it.

Follows the threshold scheme of S. Forstmann's "Fast Quadric Mesh Simplification" (no heap, several passes)."""
import numpy as np
from numba import njit


@njit(cache=True, fastmath=True)
def _q_add_plane(q, n0, n1, n2, d, w):
    q[0] += w * n0 * n0
    q[1] += w * n0 * n1
    q[2] += w * n0 * n2
    q[3] += w * n0 * d
    q[4] += w * n1 * n1
    q[5] += w * n1 * n2
    q[6] += w * n1 * d
    q[7] += w * n2 * n2
    q[8] += w * n2 * d
    q[9] += w * d * d


@njit(cache=True, fastmath=True)
def _q_err(q, x, y, z):
    return (q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z
            + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9])


@njit(cache=True, fastmath=True)
def _edge_error(vp, vq, border, w, a, b, even, out):
    """Error of collapsing edge a-b, best position in out."""
    q = vq[a] + vq[b]
    mid = 0.5 * (vp[a] + vp[b])
    plane = border[a] and border[b]
    done = False
    if plane:
        # Solve inside the symmetry plane (third coordinate fixed at 0).
        det = q[0] * q[4] - q[1] * q[1]
        if abs(det) > 1e-12 * (q[0] + q[4]) ** 2 + 1e-30:
            out[0] = (-q[3] * q[4] + q[6] * q[1]) / det
            out[1] = (-q[0] * q[6] + q[1] * q[3]) / det
            out[2] = 0.0
            done = True
    else:
        det = (q[0] * (q[4] * q[7] - q[5] * q[5]) - q[1] * (q[1] * q[7] - q[5] * q[2]) + q[2] * (q[1] * q[5] - q[4] * q[2]))
        tr = q[0] + q[4] + q[7]
        if abs(det) > 1e-7 * tr * tr * tr + 1e-30:
            b0, b1, b2 = -q[3], -q[6], -q[8]
            out[0] = (b0 * (q[4] * q[7] - q[5] * q[5]) - q[1] * (b1 * q[7] - q[5] * b2) + q[2] * (b1 * q[5] - q[4] * b2)) / det
            out[1] = (q[0] * (b1 * q[7] - q[5] * b2) - b0 * (q[1] * q[7] - q[5] * q[2]) + q[2] * (q[1] * b2 - b1 * q[2])) / det
            out[2] = (q[0] * (q[4] * b2 - b1 * q[5]) - q[1] * (q[1] * b2 - b1 * q[2]) + b0 * (q[1] * q[5] - q[4] * q[2])) / det
            done = True
    l2 = ((vp[a] - vp[b]) ** 2).sum()
    if done and ((out[0] - mid[0]) ** 2 + (out[1] - mid[1]) ** 2 + (out[2] - mid[2]) ** 2) > 1.2 * l2:
        done = False
    if not done:
        out[0], out[1], out[2] = mid[0], mid[1], (0.0 if plane else mid[2])
    ww = 0.5 * (w[a] + w[b])
    return max(_q_err(q, out[0], out[1], out[2]), 0.0) + even * l2 * ww * ww


@njit(cache=True, fastmath=True)
def _flipped(p, i0, i1, tri, tdel, tn, vp, tstart, tcount, ref_t, ref_v, deleted):
    for k in range(tcount[i0]):
        r = tstart[i0] + k
        t = ref_t[r]
        if tdel[t]:
            continue
        s = ref_v[r]
        id1 = tri[t, (s + 1) % 3]
        id2 = tri[t, (s + 2) % 3]
        if id1 == i1 or id2 == i1:
            deleted[k] = True
            continue
        d1 = vp[id1] - p
        d2 = vp[id2] - p
        d1 = d1 / (np.sqrt((d1 * d1).sum()) + 1e-20)
        d2 = d2 / (np.sqrt((d2 * d2).sum()) + 1e-20)
        if abs((d1 * d2).sum()) > 0.998:
            return True
        n = np.cross(d1, d2)
        n = n / (np.sqrt((n * n).sum()) + 1e-20)
        deleted[k] = False
        if (n * tn[t]).sum() < 0.35:
            return True
    return False


@njit(cache=True)
def _refs(tri, tdel, nv, tstart, tcount, ref_t, ref_v):
    tcount[:] = 0
    for t in range(tri.shape[0]):
        if not tdel[t]:
            for j in range(3):
                tcount[tri[t, j]] += 1
    c = 0
    for v in range(nv):
        tstart[v] = c
        c += tcount[v]
        tcount[v] = 0
    for t in range(tri.shape[0]):
        if not tdel[t]:
            for j in range(3):
                v = tri[t, j]
                ref_t[tstart[v] + tcount[v]] = t
                ref_v[tstart[v] + tcount[v]] = j
                tcount[v] += 1
    return c


@njit(cache=True, fastmath=True)
def _run(vp, tri, border, w, target, even, agg):
    nv, nt = vp.shape[0], tri.shape[0]
    vq = np.zeros((nv, 10))
    tdel = np.zeros(nt, np.bool_)
    tn = np.zeros((nt, 3))
    terr = np.zeros((nt, 4))
    dirty = np.zeros(nt, np.bool_)
    tstart = np.zeros(nv, np.int64)
    tcount = np.zeros(nv, np.int64)
    cap = nt * 9 + 1024
    ref_t = np.zeros(cap, np.int64)
    ref_v = np.zeros(cap, np.int64)
    used = _refs(tri, tdel, nv, tstart, tcount, ref_t, ref_v)
    p = np.zeros(3)
    for t in range(nt):
        a, b, c = tri[t]
        n = np.cross(vp[b] - vp[a], vp[c] - vp[a])
        n = n / (np.sqrt((n * n).sum()) + 1e-20)
        tn[t] = n
        d = -(n * vp[a]).sum()
        for v in (a, b, c):
            _q_add_plane(vq[v], n[0], n[1], n[2], d, w[v] * w[v])
    for t in range(nt):
        for j in range(3):
            terr[t, j] = _edge_error(vp, vq, border, w, tri[t, j], tri[t, (j + 1) % 3], even, p)
        terr[t, 3] = min(terr[t, 0], terr[t, 1], terr[t, 2])
    left = nt
    scale = np.median(terr[:, 3]) + 1e-16
    del0 = np.zeros(4096, np.bool_)
    del1 = np.zeros(4096, np.bool_)
    for it in range(220):
        if left <= target:
            break
        if it % 4 == 0 or used > cap - nt:
            used = _refs(tri, tdel, nv, tstart, tcount, ref_t, ref_v)
        dirty[:] = False
        thr = scale * 0.5 * (it + 2) ** agg
        for t in range(nt):
            if tdel[t] or dirty[t] or terr[t, 3] > thr:
                continue
            for j in range(3):
                if terr[t, j] > thr:
                    continue
                i0 = tri[t, j]
                i1 = tri[t, (j + 1) % 3]
                if border[i0] != border[i1]:
                    continue
                if tcount[i0] > 4000 or tcount[i1] > 4000 or used + tcount[i0] + tcount[i1] >= cap:
                    continue
                # A border edge may only collapse along the border itself, never across the sheet.
                if border[i0]:
                    shared = 0
                    for k in range(tcount[i0]):
                        q = ref_t[tstart[i0] + k]
                        if not tdel[q] and (tri[q, 0] == i1 or tri[q, 1] == i1 or tri[q, 2] == i1):
                            shared += 1
                    if shared != 1:
                        continue
                _edge_error(vp, vq, border, w, i0, i1, even, p)
                if not border[i0]:
                    p[2] = max(p[2], 1e-5)
                if _flipped(p, i0, i1, tri, tdel, tn, vp, tstart, tcount, ref_t, ref_v, del0):
                    continue
                if _flipped(p, i1, i0, tri, tdel, tn, vp, tstart, tcount, ref_t, ref_v, del1):
                    continue
                vp[i0] = p
                vq[i0] += vq[i1]
                w[i0] = max(w[i0], w[i1])
                new_start = used
                for which in range(2):
                    v = i0 if which == 0 else i1
                    dl = del0 if which == 0 else del1
                    for k in range(tcount[v]):
                        r = tstart[v] + k
                        q = ref_t[r]
                        if tdel[q]:
                            continue
                        if dl[k]:
                            tdel[q] = True
                            left -= 1
                            continue
                        tri[q, ref_v[r]] = i0
                        dirty[q] = True
                        a, b, c = tri[q]
                        n = np.cross(vp[b] - vp[a], vp[c] - vp[a])
                        tn[q] = n / (np.sqrt((n * n).sum()) + 1e-20)
                        ref_t[used] = q
                        ref_v[used] = ref_v[r]
                        used += 1
                tstart[i0] = new_start
                tcount[i0] = used - new_start
                tcount[i1] = 0
                e = np.zeros(3)
                for k in range(tcount[i0]):
                    q = ref_t[new_start + k]
                    for m in range(3):
                        terr[q, m] = _edge_error(vp, vq, border, w, tri[q, m], tri[q, (m + 1) % 3], even, e)
                    terr[q, 3] = min(terr[q, 0], terr[q, 1], terr[q, 2])
                break
            if left <= target:
                break
    return tdel


def simplify(v, f, target, weight, even=2e-4, agg=2.2):
    """weight: detail factor per vertex (1 = normal, 3 = errors count three times as much). even: how strongly triangles
    of similar size are preferred over the smallest possible error."""
    v = np.array(v, np.float64)
    border = np.abs(v[:, 2]) < 1e-9
    f = np.array(f, np.int64)
    dele = _run(v, f, border, np.array(weight, np.float64), int(target), even, agg)
    f = f[~dele]
    used = np.unique(f)
    remap = np.full(len(v), -1, np.int64)
    remap[used] = np.arange(len(used))
    return v[used], remap[f].astype(np.int32)
