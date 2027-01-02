"""Hard and semi-hard pieces of an outfit: collars, pockets, belts, pouches, boots, hats, packs. MakeHuman space, metres."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree



class Surface:
    """Ray and nearest queries against a worn mesh, and skin weights picked up from it."""

    def __init__(self, *meshes):
        v = np.vstack([m.v for m in meshes])
        o, f = 0, []
        for m in meshes:
            f.append(m.f + o)
            o += len(m.v)
        self.v, self.f = v, np.vstack(f)
        self.w = np.vstack([m.w for m in meshes])
        self.tree = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(int(i) for i in q) for q in self.f])

    def ray(self, origin, direction, reach=1.0):
        h = self.tree.ray_cast(Vector(origin), Vector(direction), reach)
        return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)

    def from_outside(self, centre, direction, reach=0.6):
        """Outermost hit when looking from `centre` along direction."""
        d = np.asarray(direction, dtype=float)
        d = d / np.linalg.norm(d)
        p, n = self.ray(np.asarray(centre) + d * reach, -d, reach)
        if p is None:
            return None, None
        return p, n if n @ d > 0 else -n

    def nearest(self, p):
        h = self.tree.find_nearest(Vector(p))
        return np.array(h[0]), np.array(h[1])

    def weights(self, pts, k=5):
        out = np.zeros((len(pts), self.w.shape[1]))
        for i, p in enumerate(pts):
            d = ((self.v - p) ** 2).sum(1)
            j = np.argpartition(d, k)[:k]
            g = 1 / (d[j] + 1e-5)
            out[i] = (self.w[j] * g[:, None]).sum(0) / g.sum()
        return out


def clear(v, f, surface, gap, mask=None, rounds=3, reach=0.07):
    """Keeps vertices at least `gap` outside of a surface (negative: at least that deep inside); the correction is spread smoothly."""
    from . import quads

    v = v.copy()
    on = np.ones(len(v), dtype=bool) if mask is None else mask
    for k in range(rounds):
        d = np.zeros_like(v)
        for i in np.nonzero(on)[0]:
            h = surface.tree.find_nearest(Vector(v[i]), reach)
            if h[0] is None:
                continue
            n = np.array(h[1])
            s = (v[i] - np.array(h[0])) @ n
            if (gap > 0 and s < gap) or (gap < 0 and s > gap):
                d[i] = n * (gap - s)
        if k < rounds - 1:
            soft = quads.laplacian(d, f, 3, 0.5)
            big = (soft * d).sum(1) < (d * d).sum(1)
            d = np.where(big[:, None], d, soft)
            soft = quads.laplacian(d, f, 2, 0.5)
            d = np.where(np.linalg.norm(d, axis=1, keepdims=True) > 1e-7, d, soft)
        v += d
    return v


class Shell:
    """Vertices, quads and corner UVs in metres."""

    def __init__(self, v, f, uv):
        self.v, self.f, self.uv = np.asarray(v, dtype=float), np.asarray(f, dtype=int), np.asarray(uv, dtype=float)

    def flip(self):
        self.f, self.uv = self.f[:, ::-1], self.uv[:, ::-1]
        return self

    def outward(self):
        """Flips a closed shell whose volume is negative."""
        p = self.v[self.f]
        c = self.v.mean(0)
        vol = 0.0
        for a, b, d in ((0, 1, 2), (0, 2, 3)):
            vol += np.einsum("ij,ij->i", p[:, a] - c, np.cross(p[:, b] - c, p[:, d] - c)).sum()
        return self if vol > 0 else self.flip()

    def face(self, index, direction):
        """Flips everything unless face `index` looks along direction."""
        q = self.v[self.f[index]]
        return self if np.cross(q[1] - q[0], q[3] - q[0]) @ np.asarray(direction) > 0 else self.flip()

    def moved(self, m=None, t=None):
        v = self.v if m is None else self.v @ np.asarray(m).T
        return Shell(v if t is None else v + np.asarray(t), self.f, self.uv)

    @staticmethod
    def join(shells):
        o, v, f, uv, shift = 0, [], [], [], 0.0
        for s in shells:
            v.append(s.v)
            f.append(s.f + o)
            u = s.uv.copy()
            lo = u.reshape(-1, 2).min(0)
            u += np.array([shift, 0]) - lo
            shift = u[..., 0].max() + 0.01
            uv.append(u)
            o += len(s.v)
        return Shell(np.vstack(v), np.vstack(f), np.concatenate(uv))


def grid(points, closed_u=False, closed_v=False):
    """Quads over an (R,C,3) grid, UVs by mean arc length along rows and columns."""
    r, c = points.shape[:2]
    du = np.linalg.norm(np.roll(points, -1, 0) - points, axis=2).mean(1)
    dv = np.linalg.norm(np.roll(points, -1, 1) - points, axis=2).mean(0)
    cu, cv = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
    f, uv = [], []
    for i in range(r if closed_u else r - 1):
        for k in range(c if closed_v else c - 1):
            a, b = i * c + k, i * c + (k + 1) % c
            d, e = ((i + 1) % r) * c + k, ((i + 1) % r) * c + (k + 1) % c
            f.append((a, b, e, d))
            uv.append(((cv[k], cu[i]), (cv[k + 1], cu[i]), (cv[k + 1], cu[i + 1]), (cv[k], cu[i + 1])))
    return Shell(points.reshape(-1, 3), np.array(f), np.array(uv))


def fan(shell, ring, apex, reverse=False):
    """Closes a ring of vertex ids with quads around an apex; planar UVs beside the rest."""
    v = np.vstack([shell.v, [apex]])
    c = len(v) - 1
    p = v[list(ring)] - apex
    n = np.zeros(3)
    for a, b in zip(p, np.roll(p, -1, 0)):
        n += np.cross(a, b)
    n /= max(np.linalg.norm(n), 1e-12)
    x = p[0] - (p[0] @ n) * n
    x /= max(np.linalg.norm(x), 1e-12)
    y = np.cross(n, x)
    o = np.array([shell.uv[..., 0].max() + 0.01 + np.linalg.norm(p, axis=1).max(), np.linalg.norm(p, axis=1).max()])
    pu = {c: o}
    for i, q in zip(ring, p):
        pu[i] = o + np.array([q @ x, q @ y])
    f, uv = [], []
    m = len(ring)
    for k in range(0, m, 2):
        q = [c, ring[k], ring[(k + 1) % m], ring[(k + 2) % m]]
        if reverse:
            q = q[::-1]
        f.append(q)
        uv.append([pu[i] for i in q])
    return Shell(v, np.vstack([shell.f, f]), np.concatenate([shell.uv, np.array(uv)]))


def rounded_box(size, radius=0.01, seg=2, bulge=0.0, sag=0.0):
    """Box with rounded edges, centred; size (x,y,z). bulge pushes the faces out like a filled bag."""
    sx, sy, sz = (s / 2 for s in size)
    n = seg + 2
    v, f, uv = [], [], []
    lin = np.linspace(-1, 1, n + 2)
    half = np.array([sx, sy, sz])
    shift = 0.0
    for axis in range(3):
        for s in (-1, 1):
            o = len(v)
            for a in lin:
                for b in lin:
                    p = np.zeros(3)
                    p[axis] = s
                    p[(axis + 1) % 3] = a
                    p[(axis + 2) % 3] = b
                    v.append(p)
            m = len(lin)
            ha, hb = half[(axis + 1) % 3], half[(axis + 2) % 3]
            for i in range(m - 1):
                for k in range(m - 1):
                    q = [o + i * m + k, o + (i + 1) * m + k, o + (i + 1) * m + k + 1, o + i * m + k + 1]
                    t = [(shift + ha * (1 + lin[a]), hb * (1 + lin[b])) for a, b in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
                    f.append(q if s > 0 else q[::-1])
                    uv.append(t if s > 0 else t[::-1])
            shift += 2 * ha + 0.01
    v = np.array(v)
    inner = np.maximum(half - radius, 1e-4)
    cube = v * half
    core = np.clip(cube, -inner, inner)
    d = cube - core
    ln = np.linalg.norm(d, axis=1, keepdims=True)
    p = core + np.divide(d, ln, out=np.zeros_like(d), where=ln > 1e-9) * radius
    if bulge:
        k = (1 - v[:, [1]] ** 2) * (1 - v[:, [2]] ** 2), (1 - v[:, [0]] ** 2) * (1 - v[:, [2]] ** 2), (1 - v[:, [0]] ** 2) * (1 - v[:, [1]] ** 2)
        for axis in range(3):
            p[:, axis] += np.sign(v[:, axis]) * (np.abs(v[:, axis]) > 0.99) * k[axis][:, 0] * bulge
    if sag:
        p[:, 2] += sag * np.clip(-p[:, 1] / sy, 0, 1) ** 1.5 * np.sign(p[:, 2]).clip(0, 1)
    return weld(p, np.array(f), np.array(uv))


def weld(v, f, uv, tol=1e-5):
    key = np.round(v / tol).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return Shell(v[first], inv.ravel()[f], uv)


def tube(path, radius, sides=8, closed=False, up=(0, 1, 0), flat=1.0, caps=True):
    """Round bar along a polyline; radius scalar or per point; flat squeezes along the second axis."""
    p = np.asarray(path, dtype=float)
    n = len(p)
    r = np.broadcast_to(radius, (n,))
    t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    up = np.asarray(up, dtype=float)
    x = np.cross(t, up)
    bad = np.linalg.norm(x, axis=1) < 1e-3
    x[bad] = np.cross(t[bad], (1.0, 0.1, 0.2))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(x, t)
    a = np.arange(sides) / sides * 2 * np.pi
    g = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * x[:, None] + flat * np.sin(a)[None, :, None] * y[:, None])
    sh = grid(g, closed_u=closed, closed_v=True).flip()
    if caps and not closed:
        for ring, rev in ((0, False), (n - 1, True)):
            sh = fan(sh, [ring * sides + k for k in range(sides)], p[ring], rev)
    return sh.outward()


def ring_on(surface, centre, normal, start, count=40, offset=0.003, span=(0.0, 1.0)):
    """Closed curve where a plane through `centre` cuts the surface; returns points and outward normals."""
    normal = np.asarray(normal, dtype=float)
    normal /= np.linalg.norm(normal)
    x = np.asarray(start, dtype=float)
    x = x - (x @ normal) * normal
    x /= np.linalg.norm(x)
    y = np.cross(normal, x)
    pts, nrm = [], []
    closed = span == (0.0, 1.0)
    for k in range(count):
        t = span[0] + (span[1] - span[0]) * (k / count if closed else k / (count - 1))
        a = t * 2 * np.pi
        d = np.cos(a) * x + np.sin(a) * y
        p, n = surface.from_outside(centre, d)
        if p is None:
            p, n = np.asarray(centre) + d * 0.1, d
        n = n - (n @ normal) * normal * 0.7
        n /= np.linalg.norm(n)
        pts.append(p + n * offset)
        nrm.append(n)
    return np.array(pts), np.array(nrm), closed


def smooth_ring(pts, it=3, closed=True):
    p = pts.copy()
    for _ in range(it):
        q = (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * 0.25 + p * 0.5
        if not closed:
            q[0], q[-1] = p[0], p[-1]
        p = q
    return p


def ribbon(pts, nrm, width, thick=0.0025, closed=True, zone=0, side=None):
    """Strap with rounded edges along a curve that lies on a surface."""
    n = len(pts)
    t = (np.roll(pts, -1, 0) - np.roll(pts, 1, 0)) if closed else np.gradient(pts, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    b = np.cross(nrm, t) if side is None else np.asarray(side)
    b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
    h = np.broadcast_to(width, (n,))[:, None] / 2
    prof = [(-1.0, 0.0), (-0.93, 1.0), (0.0, 1.12), (0.93, 1.0), (1.0, 0.0)]
    g = np.stack([pts + b * h * a + nrm * thick * c for a, c in prof], 1)
    sh = grid(g, closed_u=closed)
    row = (len(sh.f) // 2) // (len(prof) - 1)
    return sh.face(row * (len(prof) - 1) + 1, nrm[min(row, n - 1)])


def buckle(centre, x, y, out, w=0.05, h=0.055, bar=0.0035):
    """Square frame buckle with prong; x along the strap, y across."""
    path = []
    cr = min(w, h) * 0.18
    for cx, cy, s in ((w / 2 - cr, h / 2 - cr, 0), (-(w / 2 - cr), h / 2 - cr, 1), (-(w / 2 - cr), -(h / 2 - cr), 2), (w / 2 - cr, -(h / 2 - cr), 3)):
        for q in range(3):
            a = (s + q / 2) * np.pi / 2
            path.append(centre + x * (cx + cr * np.cos(a)) + y * (cy + cr * np.sin(a)) + out * bar)
    a = tube(np.array(path), bar, 6, closed=True, up=out)
    b = tube(np.array([centre - x * w * 0.45 + out * bar * 1.6, centre + x * w * 0.52 + out * bar * 1.9]), bar * 0.75, 6, up=out)
    return Shell.join([a, b])


def pocket(surface, centre, right, up, w, h, depth=0.011, flap=0.38, inset=0.008, rows=5, cols=5, tilt=0.0):
    """Patch pocket with a flap, laid onto the garment. Returns a list of shells."""
    right, up = np.asarray(right, dtype=float), np.asarray(up, dtype=float)
    out = np.cross(right, up)
    out /= np.linalg.norm(out)
    if tilt:
        c, s = np.cos(tilt), np.sin(tilt)
        right, up = c * right + s * up, -s * right + c * up

    def plate(x0, x1, y0, y1, d, base):
        xs, ys = np.linspace(x0, x1, cols), np.linspace(y0, y1, rows)
        g = np.zeros((rows, cols, 3))
        nn = np.zeros((rows, cols, 3))
        for i, yy in enumerate(ys):
            for k, xx in enumerate(xs):
                p0 = centre + right * xx + up * yy
                p, n = surface.ray(p0 + out * 0.12, -out, 0.3)
                if p is None:
                    p, n = p0, out
                g[i, k], nn[i, k] = p, n if n @ out > 0 else -n
        nm = nn.mean((0, 1))
        nm /= np.linalg.norm(nm)
        # even out the folds below
        from scipy.ndimage import uniform_filter

        g = np.stack([uniform_filter(g[..., a], 3, mode="nearest") * 0.6 + g[..., a] * 0.4 for a in range(3)], -1)
        top = np.zeros((rows + 2, cols + 2, 3))
        inner = g + nm * (base + d)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for i, yy in enumerate(ys):
            for k, xx in enumerate(xs):
                shrink = np.array([cx - xx, cy - yy])
                q = shrink / np.maximum(np.abs([x1 - x0, y1 - y0]), 1e-6) * 2
                inner[i, k] += right * q[0] * inset * 0.5 + up * q[1] * inset * 0.5
        top[1:-1, 1:-1] = inner
        low = g + nm * (base - 0.002)
        top[0, 1:-1], top[-1, 1:-1], top[1:-1, 0], top[1:-1, -1] = low[0], low[-1], low[:, 0], low[:, -1]
        for a, b in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
            top[a, b] = low[a, b]
        sh = grid(top)
        return sh.face(len(sh.f) // 2, nm)

    plates = [plate(-w / 2, w / 2, -h / 2, h / 2, depth, 0.0)]
    if flap:
        plates.append(plate(-w / 2 - 0.003, w / 2 + 0.003, h / 2 - h * flap, h / 2 + 0.006, 0.0035, depth * 0.95))
    return plates


def collar(neck_loop, centre, stand=0.030, fall=0.050, gap=0.20, spread=0.016, point=0.016):
    """Shirt collar from a closed neck loop (M,3). gap: half opening at the throat in radians."""
    c = np.asarray(centre)
    rel = neck_loop - c
    ang = np.arctan2(rel[:, 0], rel[:, 2])  # 0 = front
    order = np.argsort(ang)
    a, r, y = ang[order], np.hypot(rel[order, 0], rel[order, 2]), neck_loop[order, 1]
    n = 30
    t = np.linspace(gap, 2 * np.pi - gap, n)
    tw = np.where(t > np.pi, t - 2 * np.pi, t)
    R = np.interp(tw, a, r, period=2 * np.pi)
    Y = np.interp(tw, a, y, period=2 * np.pi)
    from scipy.ndimage import gaussian_filter1d

    R, Y = gaussian_filter1d(R, 1.2, mode="nearest"), gaussian_filter1d(Y, 1.2, mode="nearest")
    front = np.exp(-((np.minimum(t - gap, 2 * np.pi - gap - t) / 0.42) ** 2))
    d = np.stack([np.sin(tw), np.zeros(n), np.cos(tw)], 1)
    rings = []
    s = stand * (1 - 0.45 * front)
    for rr, yy in ((R + 0.001, Y - 0.006), (R - 0.004, Y + s * 0.5), (R - 0.006, Y + s), (R - 0.0025, Y + s + 0.0035), (R + 0.004, Y + s + 0.001),
                   (R + spread * 0.75, Y + s - fall * 0.5), (R + spread * (1.0 + 0.7 * front), Y + s - fall - point * front), (R + spread * (1.0 + 0.7 * front) - 0.003, Y + s - fall - point * front + 0.001),
                   (R + spread * 0.45, Y + s - fall * 0.5), (R + 0.0005, Y + s - 0.004)):
        rings.append(np.stack([c[0] + d[:, 0] * rr, yy, c[2] + d[:, 2] * rr], 1))
    return grid(np.array(rings)).face(5 * (n - 1) + n // 2, d[n // 2])


def hat_outback(centre, a, b, crown=0.108, brim=0.078, curl=0.024, droop=0.012, seg=32, crease=0.022):
    """Wide-brimmed felt hat. centre: middle of the head at the sweat band; a, b: half sizes (front-back z, side x)."""
    th = np.arange(seg) / seg * 2 * np.pi  # 0 = front
    dx, dz = np.sin(th), np.cos(th)
    c = np.asarray(centre)

    def ring(sx, sz, y):
        return np.stack([c[0] + dx * sx, c[1] + np.broadcast_to(y, (seg,)), c[2] + dz * sz], 1)

    top = []
    for k, (h, s) in enumerate(((0.0, 1.0), (0.018, 0.995), (0.045, 0.965), (0.072, 0.925), (0.092, 0.865), (0.103, 0.77), (0.105, 0.62), (0.100, 0.42), (0.094, 0.2))):
        hh = h / 0.105 * crown
        r = ring(b * s, a * s, hh)
        x, z = r[:, 0] - c[0], r[:, 2] - c[2]
        inner = np.clip((h - 0.06) / 0.045, 0, 1)
        r[:, 1] -= crease * np.exp(-((x / 0.026) ** 2)) * inner * (0.75 + 0.25 * np.clip(z / a, -1, 1))
        pinch = np.exp(-(((np.abs(th - np.pi) - np.pi + 0.62) / 0.32) ** 2)) * inner
        pinch2 = np.exp(-(((th - 0.62) / 0.32) ** 2)) * inner + np.exp(-(((th - 2 * np.pi + 0.62) / 0.32) ** 2)) * inner
        _ = pinch
        r[:, 0] -= dx * 0.016 * pinch2
        r[:, 2] -= dz * 0.010 * pinch2
        r[:, 1] += 0.010 * np.clip(z / a, 0, 1) * inner
        top.append(r)
    walls = grid(np.array(top[:6]), closed_v=True)
    q = walls.v[walls.f[seg * 2]].mean(0) - c
    q[1] = 0
    walls.face(seg * 2, q)
    lid = grid(np.array(top[5:]), closed_v=True)
    for k in range(len(lid.uv)):
        lid.uv[k] = lid.v[lid.f[k]][:, [0, 2]]
    lid = fan(lid, [(len(top) - 6) * seg + k for k in range(seg)], top[-1].mean(0))
    for k in range(len(lid.f)):
        lid.uv[k] = lid.v[lid.f[k]][:, [0, 2]]
        cell = lid.v[lid.f[k]]
        if np.cross(cell[2] - cell[0], cell[3] - cell[1])[1] < 0:
            lid.f[k], lid.uv[k] = lid.f[k][::-1].copy(), lid.uv[k][::-1].copy()
    side = np.abs(dx) ** 1.6

    def brim_ring(t, thick):
        w = brim * t
        yy = curl * side * t**2.2 - droop * (np.abs(dz) ** 1.5) * t**1.5 - 0.004 * t + thick
        return ring(b + w, a + w * 1.05, yy)

    upper = [brim_ring(t, 0.0018) for t in (0.0, 0.18, 0.42, 0.68, 0.9, 1.0)]
    edge = [brim_ring(1.015, 0.0)]
    lower = [brim_ring(t, -0.0018) for t in (1.0, 0.9, 0.68, 0.42, 0.18, 0.0)]
    inside = [ring(b * 0.985, a * 0.985, 0.004), ring(b * 0.965, a * 0.965, 0.03)]
    sheets = []
    for rings, up in ((upper + edge, 1), (edge + lower + inside, -1)):
        sh = grid(np.array(rings), closed_v=True).face(seg * 2, (0, up, 0))
        flat = sh.v[sh.f][:, :, [0, 2]]
        keep = len(sh.f) if up > 0 else seg * 6
        sh.uv[:keep] = flat[:keep]
        if up < 0:
            sh.uv[keep:, :, 0] += b + brim + 0.05 + c[0]
        sheets.append(sh)
    band_pts = ring(b * 0.999 + 0.0012, a * 0.999 + 0.0012, 0.0125)
    nrm = np.stack([dx / b, np.zeros(seg), dz / a], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    band = ribbon(band_pts, nrm, 0.021, 0.0016, True, side=np.repeat(np.array([[0, 1.0, 0]]), seg, 0))
    return Shell.join([walls, lid]), Shell.join(sheets), band


def _crown(rings, seg):
    """Side walls and lid of a hat from rings (top last); the lid gets planar UVs."""
    top = np.array(rings)
    k = len(top) // 2
    walls = grid(top[: k + 1], closed_v=True)
    q = walls.v[walls.f[seg]].mean(0) - top.reshape(-1, 3).mean(0)
    q[1] = 0
    walls.face(seg, q)
    lid = grid(top[k:], closed_v=True)
    lid = fan(lid, [(len(top) - k - 1) * seg + i for i in range(seg)], top[-1].mean(0) + np.array([0, 0.0015, 0]))
    for i in range(len(lid.f)):
        lid.uv[i] = lid.v[lid.f[i]][:, [0, 2]]
        cell = lid.v[lid.f[i]]
        if np.cross(cell[2] - cell[0], cell[3] - cell[1])[1] < 0:
            lid.f[i], lid.uv[i] = lid.f[i][::-1].copy(), lid.uv[i][::-1].copy()
    return Shell.join([walls, lid])


def cap(centre, a, b, height=0.092, peak=0.078, seg=28):
    """Field cap with a curved peak. Returns crown, peak, button."""
    th = np.arange(seg) / seg * 2 * np.pi
    dx, dz = np.sin(th), np.cos(th)
    c = np.asarray(centre)
    rings = []
    for h, s in ((-0.012, 1.0), (0.008, 1.012), (0.034, 1.01), (0.058, 0.95), (0.076, 0.82), (0.087, 0.60), (0.092, 0.32)):
        y = h / 0.092 * height
        r = np.stack([c[0] + dx * b * s, np.full(seg, c[1] + y), c[2] + dz * a * s - 0.006 * (1 - s)], 1)
        r[:, 1] += 0.010 * np.clip(dz, 0, 1) * np.clip(h / 0.05, 0, 1) * (s > 0.5)
        rings.append(r)
    crown = _crown(rings, seg)
    n = 13
    t = np.linspace(-0.98, 0.98, n)
    rows = []
    for k, u in enumerate((0.0, 0.25, 0.5, 0.75, 0.94, 1.0)):
        x = np.sin(t) * (b + 0.002) * (1 + 0.02 * u)
        z0 = np.cos(t) * (a + 0.002)
        reach = peak * u * np.sqrt(np.clip(1 - (np.abs(t) / 1.02) ** 2.6, 0, 1))
        y = -0.006 - 0.10 * reach - 1.9 * x**2 * (0.25 + 0.75 * u) * 1.6 + 0.0 * k
        rows.append(np.stack([c[0] + x, c[1] + y, c[2] + z0 + reach], 1))
    up = np.array(rows)
    low = up[::-1] - np.array([0, 0.0042, 0])
    low[0] = up[-1] - np.array([0, 0.0042, 0.0015])
    up_s, low_s = grid(up), grid(low)
    mid = (n - 1) * 2 + n // 2
    sheets = [up_s.face(mid, (0, 1, 0)), low_s.face(mid, (0, -1, 0)), grid(np.stack([up[-1], low[0]]))]
    sheets[2].face(n // 2, (0, 0, 1))
    btn = rounded_box((0.012, 0.005, 0.012), 0.0024, 1)
    btn.v += c + np.array([0, height + 0.003, -0.004])
    return crown, Shell.join(sheets), btn


def hat_boonie(centre, a, b, height=0.088, brim=0.064, seg=32):
    """Soft jungle hat with a wavy brim. Returns crown, brim, band."""
    th = np.arange(seg) / seg * 2 * np.pi
    dx, dz = np.sin(th), np.cos(th)
    c = np.asarray(centre)
    ring = lambda sx, sz, y: np.stack([c[0] + dx * sx, c[1] + np.broadcast_to(y, (seg,)), c[2] + dz * sz], 1)
    rings = []
    for h, s in ((0.0, 1.0), (0.028, 1.0), (0.056, 0.985), (0.076, 0.95), (0.084, 0.90), (0.088, 0.70), (0.088, 0.38)):
        y = h / 0.088 * height + 0.0025 * np.sin(th * 5 + h * 60) * (h > 0.05)
        rings.append(ring(b * s, a * s, y))
    crown = _crown(rings, seg)
    wave = 0.010 * np.sin(th * 3 + 0.8) + 0.006 * np.sin(th * 5 + 2.0)

    def br(t, d):
        return ring(b + brim * t, a + brim * t, -(0.34 * brim * t + 0.20 * brim * t**2) + wave * t**1.5 + d)

    up = [br(t, 0.0012) for t in (0.0, 0.2, 0.45, 0.7, 0.92, 1.0)]
    low = [br(1.008, -0.0006)] + [br(t, -0.0016) for t in (0.92, 0.7, 0.45, 0.2, 0.0)] + [ring(b * 0.98, a * 0.98, 0.012), ring(b * 0.95, a * 0.95, 0.035)]
    sheets = []
    for rr, side in ((up + low[:1], 1), (low, -1)):
        sh = grid(np.array(rr), closed_v=True).face(seg * 2, (0, side, 0))
        keep = len(sh.f) if side > 0 else seg * 5
        sh.uv[:keep] = sh.v[sh.f][:, :, [0, 2]][:keep]
        if side < 0:
            sh.uv[keep:, :, 0] += b + brim + 0.05 + c[0]
        sheets.append(sh)
    nrm = np.stack([dx / b, np.zeros(seg), dz / a], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    band = ribbon(ring(b + 0.0008, a + 0.0008, 0.017), nrm, 0.022, 0.0022, True, side=np.repeat(np.array([[0, 1.0, 0]]), seg, 0))
    return crown, Shell.join(sheets), band


def hard_hat(centre, a, b, height=0.112, seg=32):
    """Site helmet with ridges. Returns shell, brim, head band."""
    th = np.arange(seg) / seg * 2 * np.pi
    dx, dz = np.sin(th), np.cos(th)
    c = np.asarray(centre)
    a, b = a + 0.016, b + 0.016
    ring = lambda sx, sz, y: np.stack([c[0] + dx * sx, c[1] + np.broadcast_to(y, (seg,)), c[2] + dz * sz], 1)
    rings = []
    for u in (0.0, 0.16, 0.36, 0.56, 0.74, 0.88, 0.96):
        s, h = np.cos(u * np.pi / 2) ** 0.72, np.sin(u * np.pi / 2)
        r = ring(b * s, a * s, h * height)
        x = np.abs(r[:, 0] - c[0])
        r[:, 1] += 0.007 * np.exp(-((x / 0.011) ** 2)) * np.clip(h * 1.5, 0, 1) + 0.0045 * np.exp(-(((x - 0.036) / 0.008) ** 2)) * np.clip(h * 1.5 - 0.3, 0, 1)
        rings.append(r)
    crown = _crown(rings, seg)
    w = 0.012 + 0.034 * np.clip(dz, 0, 1) ** 1.5
    up = [ring(b + w * t, a + w * t, -0.010 * t - 0.012 * np.clip(dz, 0, 1) * t) for t in (0.0, 0.5, 1.0)]
    low = [q - np.array([0, 0.0035, 0]) for q in up[::-1]] + [ring(b * 0.96, a * 0.96, 0.004)]
    sheets = []
    for rr, side in ((up + low[:1], 1), (low, -1)):
        sh = grid(np.array(rr), closed_v=True).face(seg, (0, side, 0))
        sh.uv = sh.v[sh.f][:, :, [0, 2]].copy()
        sheets.append(sh)
    nrm = np.stack([dx, np.zeros(seg), dz], 1)
    band = ribbon(ring(b * 0.90, a * 0.90, -0.006), nrm, 0.024, 0.002, True, side=np.repeat(np.array([[0, 1.0, 0]]), seg, 0))
    return crown, Shell.join(sheets), band


def sole(boot_v, ground, height=0.024, grow=0.005, seg=28, heel=0.010):
    """Rubber sole below a boot: outline of its lowest part, pulled a little outwards."""
    from scipy.spatial import ConvexHull

    low = boot_v[boot_v[:, 1] < ground + 0.030][:, [0, 2]]
    h = low[ConvexHull(low).vertices]
    c = h.mean(0)
    ang = np.arctan2(h[:, 0] - c[0], h[:, 1] - c[1])
    o = np.argsort(ang)
    h, ang = h[o], ang[o]
    poly = np.vstack([h, h[:1]])
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))])
    u = np.arange(seg) / seg * ln[-1]
    p = np.stack([np.interp(u, ln, poly[:, 0]), np.interp(u, ln, poly[:, 1])], 1)
    p = smooth_ring(p, 2)
    d = p - c
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    z = (p[:, 1] - p[:, 1].min()) / np.ptp(p[:, 1])
    arch = np.exp(-(((z - 0.36) / 0.10) ** 2))

    def ring(g, y):
        q = p + d * np.broadcast_to(g, (seg,))[:, None]
        return np.stack([q[:, 0], np.broadcast_to(y, (seg,)), q[:, 1]], 1)

    rings = [ring(-0.006, ground + 0.016), ring(grow * 0.7, ground + 0.015), ring(grow, ground + 0.010), ring(grow, ground - height * 0.45),
             ring(grow * 0.9 - 0.003 * arch, ground - height + heel * arch), ring(-0.004 - 0.004 * arch, ground - height + heel * arch)]
    sh = grid(np.array(rings), closed_v=True)
    last = 5 * seg
    f, uv = [], []
    o = np.array([sh.uv[..., 0].max() + 0.08, 0.0])
    for k in range(seg // 2 - 1):
        q = [last + k, last + k + 1, last + seg - k - 2, last + seg - k - 1]
        f.append(q)
        uv.append(sh.v[q][:, [0, 2]] - sh.v[:, [0, 2]].min(0) + o)
    return Shell(sh.v, np.vstack([sh.f, f]), np.concatenate([sh.uv, np.array(uv)])).outward()


def capsule_roll(a, b, radius, sides=14, rings=5):
    """Bedroll: cylinder with softly rounded ends."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    d = b - a
    t = np.array([0.0, 0.004, 0.03, 0.2, 0.35, 0.5, 0.65, 0.8, 0.97, 0.996, 1.0])
    r = radius * np.array([0.02, 0.62, 0.95, 1.0, 0.985, 1.0, 0.985, 1.0, 0.95, 0.62, 0.02])
    _ = rings
    return tube(a + d * t[:, None], r, sides, caps=False)
