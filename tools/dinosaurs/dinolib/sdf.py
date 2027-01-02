"""Anatomical signed distance programs, evaluated by numba.

A sculpture is a flat list of operations on a few registers; sculpt.py builds the arrays. Each operation computes a
distance for the query point and combines it with its register (smooth union, subtraction, intersection) or displaces
the register (ridges and bumps). Author space is right-handed (forward, up, right) in metres; only the right half of an
animal exists, the left half is its mirror image.

Loft:      generalised cylinder along a curve; the cross-section is a polar radius table, so any star-shaped section works
Ellipsoid: rotated ellipsoid
Sheet:     thin curved plate given by tables (offset, half thickness, distance to the outline), for sails, frills, webs
Ridge:     displacement around a polyline with per-point radius and height; negative height carves a groove
Bump:      displacement inside an ellipsoid
Merge:     combines one register with another
Plane:     half space, for flat soles
"""
from collections import namedtuple

import numpy as np
from numba import get_thread_id, njit, prange

N_THETA = 64
N_REGS = 12
FAR = 1.0e3

LOFT, ELLIPSOID, SHEET, RIDGE, BUMP, MERGE, PLANE = range(7)
UNION, SUBTRACT, INTERSECT = range(3)

# opi: kind, register, mode, start, count, source register
# opf: bound centre xyz, bound radius, blend radius, crease depth, crease width, and two values that depend on the
#      kind: cap length factors (loft), edge rounding (sheet), height (bump); last the reach: how far away from its own
#      surface the operation can still influence the final one through blending
Program = namedtuple("Program", "opi opf ctr tan up side seg rad rp eb sh_hdr sh_dim sh_tab")


@njit(inline="always", fastmath=True)
def _cr(t):
    t2 = t * t
    t3 = t2 * t
    return -0.5 * t3 + t2 - 0.5 * t, 1.5 * t3 - 2.5 * t2 + 1.0, -1.5 * t3 + 2.0 * t2 + 0.5 * t, 0.5 * t3 - 0.5 * t2


@njit(inline="always", fastmath=True)
def _crd(t):
    t2 = t * t
    return -1.5 * t2 + 2.0 * t - 0.5, 4.5 * t2 - 5.0 * t, -4.5 * t2 + 4.0 * t + 0.5, 1.5 * t2 - t


@njit(inline="always", fastmath=True)
def _station_weights(seg, start, n, s):
    """Cubic Hermite weights (and derivative weights) of four unevenly spaced stations around s."""
    i = min(int(s), n - 2)
    t = s - i
    lb = seg[start + i]
    la = seg[start + i - 1] if i > 0 else lb
    lc = seg[start + i + 1] if i < n - 2 else lb
    a0, c0 = -lb / (la * (la + lb)), la / (lb * (la + lb))
    b0 = -a0 - c0
    a1, c1 = -lc / (lb * (lb + lc)), lb / (lc * (lb + lc))
    b1 = -a1 - c1
    t2 = t * t
    t3 = t2 * t
    h00, h10, h01, h11 = 2 * t3 - 3 * t2 + 1, (t3 - 2 * t2 + t) * lb, -2 * t3 + 3 * t2, (t3 - t2) * lb
    d00, d10, d01, d11 = 6 * t2 - 6 * t, (3 * t2 - 4 * t + 1) * lb, -6 * t2 + 6 * t, (3 * t2 - 2 * t) * lb
    w = (h10 * a0, h00 + h10 * b0 + h11 * a1, h01 + h10 * c0 + h11 * b1, h11 * c1)
    d = (d10 * a0, d00 + d10 * b0 + d11 * a1, d01 + d10 * c0 + d11 * b1, d11 * c1)
    return i, w, d


@njit(fastmath=True, cache=True)
def loft_param(px, py, pz, ctr, tan, start, n):
    """Fractional station whose section plane contains the point, excess beyond an end, local station spacing."""
    best = 1e30
    bs = 0.0
    bw = 0.0
    bl = 1.0
    i = start
    dx = px - ctr[i, 0]
    dy = py - ctr[i, 1]
    dz = pz - ctr[i, 2]
    a0 = dx * tan[i, 0] + dy * tan[i, 1] + dz * tan[i, 2]
    if a0 < 0.0:
        best = dx * dx + dy * dy + dz * dz
        bw = a0
        k = start + 1
        bl = abs((ctr[k, 0] - ctr[i, 0]) * tan[i, 0] + (ctr[k, 1] - ctr[i, 1]) * tan[i, 1] + (ctr[k, 2] - ctr[i, 2]) * tan[i, 2]) + 1e-9
    for j in range(n - 1):
        i = start + j + 1
        dx = px - ctr[i, 0]
        dy = py - ctr[i, 1]
        dz = pz - ctr[i, 2]
        a1 = dx * tan[i, 0] + dy * tan[i, 1] + dz * tan[i, 2]
        if a0 >= 0.0 and a1 < 0.0:
            l = a0 - a1
            t = a0 / l
            cx = px - (ctr[i - 1, 0] + (ctr[i, 0] - ctr[i - 1, 0]) * t)
            cy = py - (ctr[i - 1, 1] + (ctr[i, 1] - ctr[i - 1, 1]) * t)
            cz = pz - (ctr[i - 1, 2] + (ctr[i, 2] - ctr[i - 1, 2]) * t)
            d2 = cx * cx + cy * cy + cz * cz
            if d2 < best:
                best = d2
                bs = j + t
                bw = 0.0
                bl = l
        a0 = a1
    if a0 >= 0.0:
        d2 = dx * dx + dy * dy + dz * dz
        if d2 < best:
            bs = n - 1.0
            bw = a0
            k = i - 1
            bl = abs((ctr[k, 0] - ctr[i, 0]) * tan[i, 0] + (ctr[k, 1] - ctr[i, 1]) * tan[i, 1] + (ctr[k, 2] - ctr[i, 2]) * tan[i, 2]) + 1e-9
    return bs, bw, bl


@njit(fastmath=True, cache=True)
def loft_local(px, py, pz, ctr, up, side, seg, start, n, s):
    """Coordinates (side, up) of a point in the smoothly interpolated section frame at station s."""
    i, w, _ = _station_weights(seg, start, n, s)
    cx = cy = cz = ux = uy = uz = vx = vy = vz = 0.0
    for a in range(4):
        k = start + min(max(i - 1 + a, 0), n - 1)
        q = w[a]
        cx += q * ctr[k, 0]
        cy += q * ctr[k, 1]
        cz += q * ctr[k, 2]
        ux += q * side[k, 0]
        uy += q * side[k, 1]
        uz += q * side[k, 2]
        vx += q * up[k, 0]
        vy += q * up[k, 1]
        vz += q * up[k, 2]
    cx = px - cx
    cy = py - cy
    cz = pz - cz
    return cx * ux + cy * uy + cz * uz, cx * vx + cy * vy + cz * vz


@njit(fastmath=True, cache=True)
def loft_distance(px, py, pz, ctr, tan, up, side, seg, rad, start, n, cap_start, cap_end):
    s, over, spacing = loft_param(px, py, pz, ctr, tan, start, n)
    u, v = loft_local(px, py, pz, ctr, up, side, seg, start, n, s)
    r = np.sqrt(u * u + v * v) + 1e-9
    th = np.arctan2(v, u) * (N_THETA / (2.0 * np.pi))
    if th < 0.0:
        th += N_THETA
    j = int(th)
    wt = _cr(th - j)
    dt = _crd(th - j)
    i, ws, ds = _station_weights(seg, start, n, s)
    R = Rt = Rs = 0.0
    for a in range(4):
        k = start + min(max(i - 1 + a, 0), n - 1)
        rowv = rowd = 0.0
        for b in range(4):
            q = rad[k, (j - 1 + b) % N_THETA]
            rowv += wt[b] * q
            rowd += dt[b] * q
        R += ws[a] * rowv
        Rt += ws[a] * rowd
        Rs += ds[a] * rowv
    Rt *= N_THETA / (2.0 * np.pi)
    turn = (Rt / max(r, 0.35 * R)) ** 2
    if over == 0.0:
        slope = Rs / spacing
        return (r - R) / np.sqrt(1.0 + turn + min(slope * slope, 9.0))
    # Rounded end: a quadric that continues the taper of the loft, so that blends over the end stay smooth. With no
    # taper it is half an ellipsoid as long as the thinnest radius of the last section times cap_*.
    k = start if over < 0.0 else start + n - 1
    cap = rad[k, 0]
    for b in range(0, N_THETA, 4):
        cap = min(cap, rad[k, b])
    cap *= cap_start if over < 0.0 else cap_end
    a = (Rs if over < 0.0 else -Rs) / (spacing * R)
    a = min(max(a, -0.3 / cap), 3.0 / R)
    o = abs(over)
    k0 = np.sqrt((r / R) ** 2 + 2.0 * a * o + (o / cap) ** 2)
    k1 = np.sqrt((r / (R * R)) ** 2 + (a * max(r / R, 1.0) + o / (cap * cap)) ** 2)
    lateral = (r / R) ** 2 / (k0 * k0 + 1e-12)
    return k0 * (k0 - 1.0) / k1 / np.sqrt(1.0 + turn * lateral)


@njit(fastmath=True, cache=True)
def ellipsoid_distance(px, py, pz, e):
    dx = px - e[0]
    dy = py - e[1]
    dz = pz - e[2]
    a = dx * e[3] + dy * e[4] + dz * e[5]
    b = dx * e[6] + dy * e[7] + dz * e[8]
    c = dx * e[9] + dy * e[10] + dz * e[11]
    rx, ry, rz = e[12], e[13], e[14]
    k0 = np.sqrt((a / rx) ** 2 + (b / ry) ** 2 + (c / rz) ** 2)
    k1 = np.sqrt((a / (rx * rx)) ** 2 + (b / (ry * ry)) ** 2 + (c / (rz * rz)) ** 2)
    if k1 < 1e-9:
        return -min(rx, min(ry, rz))
    return k0 * (k0 - 1.0) / k1


@njit(fastmath=True, cache=True)
def sheet_distance(px, py, pz, hdr, dim, tab, rounding):
    """hdr: origin, U, V, N, umin, du, vmin, dv. dim: nu, nv, table start. tab columns: offset, half thickness, outline."""
    dx = px - hdr[0]
    dy = py - hdr[1]
    dz = pz - hdr[2]
    u = (dx * hdr[3] + dy * hdr[4] + dz * hdr[5] - hdr[12]) / hdr[13]
    v = (dx * hdr[6] + dy * hdr[7] + dz * hdr[8] - hdr[14]) / hdr[15]
    w = dx * hdr[9] + dy * hdr[10] + dz * hdr[11]
    nu, nv, st = dim[0], dim[1], dim[2]
    uc = min(max(u, 0.0), nu - 1.0)
    vc = min(max(v, 0.0), nv - 1.0)
    ou = (u - uc) * hdr[13]
    ov = (v - vc) * hdr[15]
    iu = min(int(uc), nu - 2)
    iv = min(int(vc), nv - 2)
    wu = _cr(uc - iu)
    wv = _cr(vc - iv)
    f0 = f1 = f2 = 0.0
    for a in range(4):
        ka = min(max(iu - 1 + a, 0), nu - 1)
        for b in range(4):
            kb = min(max(iv - 1 + b, 0), nv - 1)
            q = wu[a] * wv[b]
            row = st + ka * nv + kb
            f0 += q * tab[row, 0]
            f1 += q * tab[row, 1]
            f2 += q * tab[row, 2]
    d_face = (abs(w - f0) - f1) * 0.9
    d_edge = f2 + np.sqrt(ou * ou + ov * ov)
    return smax(d_face, d_edge, rounding)


@njit(inline="always", fastmath=True)
def smin(a, b, k):
    if k <= 0.0:
        return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


@njit(inline="always", fastmath=True)
def smax(a, b, k):
    return -smin(-a, -b, k)


@njit(fastmath=True, cache=True)
def _combine(a, d, mode, k, cd, cw):
    if mode == UNION:
        out = smin(a, d, k)
        if cd != 0.0:
            q = (a - d) / cw
            if q * q < 9.0:
                out += cd * np.exp(-q * q)
        return out
    if mode == SUBTRACT:
        return smax(a, -d, k)
    return smax(a, d, k)


@njit(fastmath=True, cache=True)
def _segment_kernel(px, py, pz, rp, start, n):
    """Displacement of a stroke: rows x y z radius height tangent. The curve between rows is a cubic, and the position
    along it comes from the planes through the rows, which keeps the result free of facets."""
    best = 0.0
    qx, qy, qz = px - rp[start, 0], py - rp[start, 1], pz - rp[start, 2]
    a0 = qx * rp[start, 5] + qy * rp[start, 6] + qz * rp[start, 7]
    if a0 < 0.0:
        x = (qx * qx + qy * qy + qz * qz) / rp[start, 3] ** 2
        if x < 1.0:
            best = rp[start, 4] * (1.0 - x) ** 2
    for i in range(start, start + n - 1):
        j = i + 1
        qx, qy, qz = px - rp[j, 0], py - rp[j, 1], pz - rp[j, 2]
        a1 = qx * rp[j, 5] + qy * rp[j, 6] + qz * rp[j, 7]
        if a0 >= 0.0 and a1 < 0.0:
            l = a0 - a1
            t = a0 / l
            t2 = t * t
            t3 = t2 * t
            h0, h1, h2, h3 = 2 * t3 - 3 * t2 + 1, (t3 - 2 * t2 + t) * l, -2 * t3 + 3 * t2, (t3 - t2) * l
            x = 0.0
            for k in range(3):
                c = h0 * rp[i, k] + h1 * rp[i, 5 + k] + h2 * rp[j, k] + h3 * rp[j, 5 + k]
                q = (px, py, pz)[k] - c
                x += q * q
            r = rp[i, 3] + (rp[j, 3] - rp[i, 3]) * t
            x /= r * r
            if x < 1.0:
                v = (rp[i, 4] + (rp[j, 4] - rp[i, 4]) * t) * (1.0 - x) ** 2
                if abs(v) > abs(best):
                    best = v
        a0 = a1
    if a0 >= 0.0:
        x = (qx * qx + qy * qy + qz * qz) / rp[start + n - 1, 3] ** 2
        if x < 1.0:
            v = rp[start + n - 1, 4] * (1.0 - x) ** 2
            if abs(v) > abs(best):
                best = v
    return best


@njit(fastmath=True, cache=True)
def evaluate(px, py, pz, P, act, n_act, regs, margin):
    """Runs the operations listed in act[:n_act]; the result of register r is left in regs[r]."""
    opi, opf = P.opi, P.opf
    for r in range(N_REGS):
        regs[r] = FAR
    for q in range(n_act):
        o = act[q]
        kind = opi[o, 0]
        reg = opi[o, 1]
        if kind == MERGE:
            regs[reg] = _combine(regs[reg], regs[opi[o, 5]], opi[o, 2], opf[o, 4], opf[o, 5], opf[o, 6])
            continue
        dx = px - opf[o, 0]
        dy = py - opf[o, 1]
        dz = pz - opf[o, 2]
        if kind == PLANE:
            d = dx * P.eb[opi[o, 3], 3] + dy * P.eb[opi[o, 3], 4] + dz * P.eb[opi[o, 3], 5]
            regs[reg] = _combine(regs[reg], d, opi[o, 2], opf[o, 4], opf[o, 5], opf[o, 6])
            continue
        bd = np.sqrt(dx * dx + dy * dy + dz * dz) - opf[o, 3]
        if kind == RIDGE:
            if bd < 0.0:
                regs[reg] -= _segment_kernel(px, py, pz, P.rp, opi[o, 3], opi[o, 4])
            continue
        if kind == BUMP:
            if bd < 0.0:
                e = P.eb[opi[o, 3]]
                a = (dx * e[3] + dy * e[4] + dz * e[5]) / e[12]
                b = (dx * e[6] + dy * e[7] + dz * e[8]) / e[13]
                c = (dx * e[9] + dy * e[10] + dz * e[11]) / e[14]
                x = a * a + b * b + c * c
                if x < 1.0:
                    regs[reg] -= opf[o, 7] * (1.0 - x) ** 2
            continue
        if bd > margin + opf[o, 9]:
            d = bd
        elif kind == LOFT:
            d = loft_distance(px, py, pz, P.ctr, P.tan, P.up, P.side, P.seg, P.rad, opi[o, 3], opi[o, 4], opf[o, 7],
                              opf[o, 8])
        elif kind == ELLIPSOID:
            d = ellipsoid_distance(px, py, pz, P.eb[opi[o, 3]])
        else:
            s = opi[o, 3]
            d = sheet_distance(px, py, pz, P.sh_hdr[s], P.sh_dim[s], P.sh_tab, opf[o, 7])
        regs[reg] = _combine(regs[reg], d, opi[o, 2], opf[o, 4], opf[o, 5], opf[o, 6])


@njit(parallel=True, fastmath=True, cache=True)
def eval_points(P, pts, reg):
    """Distance of register reg at every row of pts."""
    n = pts.shape[0]
    out = np.empty(n)
    act = np.arange(P.opi.shape[0])
    chunks = (n + 1023) // 1024
    for c in prange(chunks):
        regs = np.empty(N_REGS)
        for i in range(c * 1024, min((c + 1) * 1024, n)):
            evaluate(pts[i, 0], pts[i, 1], abs(pts[i, 2]), P, act, act.shape[0], regs, 0.15)
            out[i] = regs[reg]
    return out


@njit(parallel=True, fastmath=True, cache=True)
def eval_points_all(P, pts):
    """All registers at every row of pts."""
    n = pts.shape[0]
    out = np.empty((n, N_REGS))
    act = np.arange(P.opi.shape[0])
    chunks = (n + 1023) // 1024
    for c in prange(chunks):
        regs = np.empty(N_REGS)
        for i in range(c * 1024, min((c + 1) * 1024, n)):
            evaluate(pts[i, 0], pts[i, 1], abs(pts[i, 2]), P, act, act.shape[0], regs, 50.0)
            out[i] = regs
    return out


@njit(parallel=True, fastmath=True, cache=True)
def eval_gradient(P, pts, reg, eps):
    """Unit gradient (outward normal) and distance by four tetrahedral samples; eps is an array of step sizes."""
    n = pts.shape[0]
    grad = np.empty((n, 3))
    dist = np.empty(n)
    act = np.arange(P.opi.shape[0])
    chunks = (n + 511) // 512
    for c in prange(chunks):
        regs = np.empty(N_REGS)
        for i in range(c * 512, min((c + 1) * 512, n)):
            e = eps[i]
            x, y, z = pts[i, 0], pts[i, 1], pts[i, 2]
            gx = gy = gz = tot = 0.0
            for sx, sy, sz in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)):
                evaluate(x + sx * e, y + sy * e, abs(z + sz * e), P, act, act.shape[0], regs, 0.15)
                d = regs[reg]
                gx += sx * d
                gy += sy * d
                gz += sz * d
                tot += d
            l = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
            grad[i, 0] = gx / l
            grad[i, 1] = gy / l
            grad[i, 2] = gz / l
            dist[i] = tot * 0.25
    return grad, dist


@njit(parallel=True, fastmath=True, cache=True)
def eval_grid(P, xs, ys, zs, reg, block, slack):
    """Distances on a rectilinear grid. Blocks that cannot contain the surface get one value; slack is the largest
    displacement of any stroke."""
    nx, ny, nz = xs.shape[0], ys.shape[0], zs.shape[0]
    vol = np.empty((nx, ny, nz), np.float32)
    bx = (nx + block - 1) // block
    by = (ny + block - 1) // block
    bz = (nz + block - 1) // block
    n_ops = P.opi.shape[0]
    total = bx * by
    for bi in prange(total):
        regs = np.empty(N_REGS)
        act = np.empty(n_ops, np.int64)
        allops = np.arange(n_ops)
        i0 = (bi // by) * block
        i1 = min(i0 + block, nx)
        j0 = (bi % by) * block
        j1 = min(j0 + block, ny)
        for k in range(bz):
            k0 = k * block
            k1 = min(k0 + block, nz)
            cx = 0.5 * (xs[i0] + xs[i1 - 1])
            cy = 0.5 * (ys[j0] + ys[j1 - 1])
            cz = 0.5 * (zs[k0] + zs[k1 - 1])
            hx = 0.5 * (xs[i1 - 1] - xs[i0])
            hy = 0.5 * (ys[j1 - 1] - ys[j0])
            hz = 0.5 * (zs[k1 - 1] - zs[k0])
            h = np.sqrt(hx * hx + hy * hy + hz * hz)
            evaluate(cx, cy, cz, P, allops, n_ops, regs, 2.5 * h)
            d = regs[reg]
            if abs(d) > 4.0 * h + slack:
                vol[i0:i1, j0:j1, k0:k1] = d
                continue
            near = abs(d)
            same = True
            for c in range(8):
                evaluate(cx + (hx if c & 1 else -hx), cy + (hy if c & 2 else -hy), cz + (hz if c & 4 else -hz), P, allops,
                         n_ops, regs, 2.5 * h)
                e = regs[reg]
                near = min(near, abs(e))
                same = same and (e > 0.0) == (d > 0.0)
            if same and near > 1.1 * h + slack:
                vol[i0:i1, j0:j1, k0:k1] = d
                continue
            m = 0
            for o in range(n_ops):
                if P.opi[o, 0] != MERGE and P.opi[o, 0] != PLANE:
                    dx = cx - P.opf[o, 0]
                    dy = cy - P.opf[o, 1]
                    dz = cz - P.opf[o, 2]
                    bd = np.sqrt(dx * dx + dy * dy + dz * dz) - P.opf[o, 3] - h
                    if P.opi[o, 0] in (RIDGE, BUMP):
                        if bd > 0.0:
                            continue
                    elif bd > P.opf[o, 9] + 2.0 * h + 0.02:
                        continue
                act[m] = o
                m += 1
            for i in range(i0, i1):
                for j in range(j0, j1):
                    for l in range(k0, k1):
                        evaluate(xs[i], ys[j], zs[l], P, act, m, regs, 0.15)
                        vol[i, j, l] = regs[reg]
    return vol
