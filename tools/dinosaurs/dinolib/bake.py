"""Texture bake: every texel is carried to the sculpted surface, gets scales, wrinkles and occlusion there and is painted in
rest-pose space. Nothing is projected from pictures, so there are no seams and no stretched texels."""
import numpy as np
from numba import njit, prange
from scipy.interpolate import RegularGridInterpolator

from . import cells as cells_mod
from . import sdf
from .curves import normalize, smoothstep
from .noise import fbm, perlin
from .skin import Ctx, mix, ramp
from .tex import Sheet, save


@njit(cache=True, inline="always")
def _tri(vol, x, y, z):
    nx, ny, nz = vol.shape
    x, y, z = min(max(x, 0.0), nx - 1.001), min(max(y, 0.0), ny - 1.001), min(max(z, 0.0), nz - 1.001)
    i, j, k = int(x), int(y), int(z)
    a, b, c = x - i, y - j, z - k
    return ((vol[i, j, k] * (1 - c) + vol[i, j, k + 1] * c) * (1 - b) + (vol[i, j + 1, k] * (1 - c) + vol[i, j + 1, k + 1] * c) * b) * (1 - a) \
        + ((vol[i + 1, j, k] * (1 - c) + vol[i + 1, j, k + 1] * c) * (1 - b) + (vol[i + 1, j + 1, k] * (1 - c) + vol[i + 1, j + 1, k + 1] * c) * b) * a


@njit(cache=True, parallel=True)
def _occlusion(p, n, vol, lo, h, reach, dirs, bend):
    """Distance field occlusion (0 dark .. 1 open) and convexity (positive on ridges) at scale `bend`."""
    m = p.shape[0]
    ao, cv = np.empty(m, np.float32), np.empty(m, np.float32)
    for i in prange(m):
        nx, ny, nz = n[i, 0], n[i, 1], n[i, 2]
        ax, ay, az = (0.0, 1.0, 0.0) if abs(ny) < 0.8 else (1.0, 0.0, 0.0)
        tx, ty, tz = ay * nz - az * ny, az * nx - ax * nz, ax * ny - ay * nx
        l = 1.0 / np.sqrt(tx * tx + ty * ty + tz * tz)
        tx, ty, tz = tx * l, ty * l, tz * l
        bx, by, bz = ny * tz - nz * ty, nz * tx - nx * tz, nx * ty - ny * tx
        s, w = 0.0, 0.0
        for d in range(dirs.shape[0]):
            a, b, c = dirs[d, 0], dirs[d, 1], dirs[d, 2]
            x, y, z = tx * a + bx * b + nx * c, ty * a + by * b + ny * c, tz * a + bz * b + nz * c
            vis = 1.0
            for q in range(5):
                t = reach * (0.06, 0.17, 0.36, 0.64, 1.0)[q]
                e = _tri(vol, (p[i, 0] + x * t - lo[0]) / h, (p[i, 1] + y * t - lo[1]) / h, (abs(p[i, 2] + z * t) - lo[2]) / h)
                vis = min(vis, max(e / (t * 0.55) + 0.12, 0.0))
            s += min(vis, 1.0) * c
            w += c
        ao[i] = s / w
        e = 0.0
        for q in range(6):
            a = q * np.pi / 3.0
            u, v = np.cos(a) * bend, np.sin(a) * bend
            e += _tri(vol, (p[i, 0] + tx * u + bx * v - lo[0]) / h, (p[i, 1] + ty * u + by * v - lo[1]) / h,
                      (abs(p[i, 2] + tz * u + bz * v) - lo[2]) / h)
        cv[i] = (e / 6.0 - _tri(vol, (p[i, 0] - lo[0]) / h, (p[i, 1] - lo[1]) / h, (abs(p[i, 2]) - lo[2]) / h)) / bend
    return ao, cv


class Volume:
    """Uniform copy of the distance grid for cheap look-ups."""

    def __init__(self, grid, h):
        self.h = h
        self.lo = np.array([grid.xs[0], grid.ys[0], 0.0])
        ax = [np.arange(a[0], a[-1], h) for a in (grid.xs, grid.ys, grid.zs)]
        f = RegularGridInterpolator((grid.xs, grid.ys, grid.zs), grid.vol)
        out = np.empty([len(a) for a in ax], np.float32)
        yy, zz = np.meshgrid(ax[1], ax[2], indexing="ij")
        for i, x in enumerate(ax[0]):
            out[i] = f(np.stack([np.full(yy.size, x), yy.ravel(), zz.ravel()], 1)).reshape(yy.shape)
        self.vol = out

    def occlusion(self, p, n, reach, bend):
        k = 14
        i = np.arange(k) + 0.5
        r, a = np.sqrt(i / k * 0.96), i * 2.399963
        dirs = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)
        return _occlusion(np.asarray(p, float), np.asarray(n, float), self.vol, self.lo, self.h, reach, dirs, bend)


def area_samples(v, f, count, rng):
    ar = 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    cum = np.cumsum(ar)
    t = np.minimum(np.searchsorted(cum, (np.arange(count) + rng.random(count)) / count * cum[-1]), len(f) - 1)
    a, b = rng.random(count), rng.random(count)
    s = np.sqrt(a)
    return t, np.stack([1 - s, s * (1 - b), s * b], 1), cum[-1] / count


class Baker:
    def __init__(self, sc, program, grid, model, coords, species, size):
        self.sc, self.program, self.model, self.co, self.sp, self.size = sc, program, model, coords, species, size
        self.reg = sc.regs["body"]
        sc.program = program
        self.unit = coords.size
        self.vol = Volume(grid, max(0.0085 * coords.size, 0.004))

    def _project(self, p, rounds=2):
        for _ in range(rounds):
            g, d = sdf.eval_gradient(self.program, p, self.reg, np.full(len(p), 0.0009 * self.unit))
            p = p - np.clip(d, -0.02 * self.unit, 0.02 * self.unit)[:, None] * g
        return p, g

    def _context(self, tri, bary, chunk=400000):
        m = self.model
        take = lambda arr: (arr[m.f[tri]] * (bary if arr.ndim == 1 else bary[..., None])).sum(1)
        p = take(m.v)
        ps, ns = [], []
        for i in range(0, len(p), chunk):
            a, b = self._project(p[i:i + chunk])
            ps.append(a)
            ns.append(b)
        g = {k: take(w).astype(np.float32) for k, w in m.groups.items()}
        return Ctx(self.co, np.concatenate(ps), np.concatenate(ns), g)

    def scales(self, count=900000, seed=1):
        """Places the scales of the whole right half."""
        rng = np.random.default_rng(seed)
        t, b, area = area_samples(self.model.v, self.model.f, count, rng)
        c = self._context(t, b)
        s = self.sp.skin(c)
        fixed = self.sp.feature_scales(self.sc) if hasattr(self.sp, "feature_scales") else None
        self.cells, self.fixed = cells_mod.scatter(c.p, s["size"], c.around, s["aspect"], area, fixed)
        return len(self.cells.c)

    def run(self):
        m = self.model
        faces = [m.uv[m.f]] + [p.uvp[p.f] for p in m.patches]
        start = np.cumsum([0] + [len(x) for x in faces])
        sheet = self.sheet = Sheet(np.concatenate(faces), self.size)
        n_tex = len(sheet.tri)
        albedo, normal = np.zeros((n_tex, 3), np.float32), np.zeros((n_tex, 3), np.float32)
        orm = np.zeros((n_tex, 3), np.float32)
        on = np.flatnonzero(sheet.tri < start[1])
        self._skin(sheet.tri[on], sheet.bary[on], on, albedo, normal, orm)
        for k, part in enumerate(m.patches):
            on = np.flatnonzero((sheet.tri >= start[k + 1]) & (sheet.tri < start[k + 2]))
            if len(on):
                self._part(part, sheet.tri[on] - start[k + 1], sheet.bary[on], on, albedo, normal, orm)
        return dict(albedo=sheet.image(albedo, (.35, .32, .28)), normal=sheet.image(normal, (.5, .5, 1)), orm=sheet.image(orm, (1, .8, 0)))

    def _skin(self, tri, bary, on, albedo, normal, orm):
        m = self.model
        c = self._context(tri, bary)
        s = self.sp.skin(c)
        h, grad, edge, who, f1 = cells_mod.relief(self.cells, c.p, s["depth"])
        c.edge, c.who, c.f1 = edge, who, f1
        c.rnd = self.cells.rnd[who]
        c.feature = who < self.fixed
        # Free-form height (wrinkles, pores) by differences along two tangents.
        eps = 0.6 / (self.size * m.scale)
        base = self.sp.height(c)
        t1 = c.around
        t2 = normalize(np.cross(c.n, t1))
        g = np.zeros_like(c.p)
        for t in (t1, t2):
            q = Ctx(self.co, c.p + t * eps, c.n, c.g)
            q.around = c.around
            g += t * ((self.sp.height(q) - base) / eps)[:, None]
        c.wrinkle = base
        mouth = self._mouth(c)
        keep = (1 - mouth)[:, None]
        grad = (grad + g) * keep
        grad -= (grad * c.n).sum(1, keepdims=True) * c.n
        nn = normalize(c.n - grad)
        ao, convex = self.vol.occlusion(c.p + c.n * 0.004 * self.unit, c.n, 0.16 * self.unit, 0.020 * self.unit)
        c.ao, c.convex = ao, convex
        col, rough, scar = self.sp.paint(c)
        col, rough = self._paint_mouth(c, mouth, col, rough)
        crease = 1 - (1 - smoothstep(0, .75, edge)) * .34 * (1 - mouth)
        albedo[on] = col * (0.80 + 0.20 * crease)[:, None]
        orm[on] = np.stack([np.clip(ao, .08, 1) * (.55 + .45 * crease), np.clip(rough, .04, 1), scar], 1)
        # Into the tangent frame exactly as the renderer builds it: interpolated tangent and bitangent, unit normal.
        f = m.f[tri]
        b3 = bary[..., None]
        T, N = (m.t[f] * b3).sum(1), normalize((m.n[f] * b3).sum(1))
        B = (m.b[f] * b3).sum(1)
        M = np.stack([T, B, N], 2)
        x = normalize(np.linalg.solve(M, nn[..., None])[..., 0])
        x[:, 2] = np.maximum(x[:, 2], 0.05)
        normal[on] = normalize(x) * .5 + .5

    def _mouth(self, c):
        """Mask of the mouth cavity from the register `mouth` (a volume between the jaws), empty for closed beaks."""
        if "mouth" not in self.sc.regs:
            return np.zeros(len(c.p), np.float32)
        d = sdf.eval_points(self.program, c.p, self.sc.regs["mouth"])
        e = 0.006 * self.sc.marks["head_scale"]
        return (smoothstep(e, -e, d) * smoothstep(.3, .7, c.head)).astype(np.float32)

    def _paint_mouth(self, c, mouth, col, rough):
        if not mouth.any():
            return col, rough
        deep = smoothstep(.75, .15, c.ao)
        wet = c.noise(60 / self.unit, 3, 5)
        pal = getattr(self.sp, "MOUTH", ((.62, .33, .30), (.24, .08, .08)))
        flesh = mix(np.broadcast_to(pal[0], col.shape), np.broadcast_to(pal[1], col.shape), np.clip(deep + .12 * wet, 0, 1))
        return mix(col, flesh, mouth), rough * (1 - mouth) + mouth * (.44 + .10 * wet)

    # --- hard parts ------------------------------------------------------------------------------------------------------
    def _part(self, part, tri, bary, on, albedo, normal, orm):
        f = part.f[tri]
        b3 = bary[..., None]
        st = (part.st[f] * b3).sum(1)
        uv = (part.uv[f] * b3).sum(1)
        p = (part.v[f] * b3).sum(1)
        n = normalize((part.n[f] * b3).sum(1))
        fn = PAINTERS[part.kind]
        eps = 0.6 / (self.size * self.model.scale * part.density)
        col, rough, h, ao = fn(self, part, st, uv, p, n)
        hu = fn(self, part, st + self._dst(part, tri, 0, eps), uv + (eps, 0), p, n)[2]
        hv = fn(self, part, st + self._dst(part, tri, 1, eps), uv + (0, eps), p, n)[2]
        x = np.stack([-(hu - h) / eps, (hv - h) / eps, np.ones(len(h))], 1)
        albedo[on], normal[on] = col, normalize(x) * .5 + .5
        orm[on] = np.stack([ao, rough, np.zeros(len(h))], 1)

    def _dst(self, part, tri, axis, eps):
        """Change of the painter coordinates st for a step eps along u or v."""
        u, s = part.uv[part.f[tri]], part.st[part.f[tri]]
        e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        det = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]
        det = np.where(np.abs(det) < 1e-14, 1e-14, det)
        a = (e2[:, 1] if axis == 0 else -e2[:, 0]) / det
        b = (-e1[:, 1] if axis == 0 else e1[:, 0]) / det
        return ((s[:, 1] - s[:, 0]) * a[:, None] + (s[:, 2] - s[:, 0]) * b[:, None]) * eps


def _pal(self, name, default):
    return getattr(self.sp, name, default)


def _tooth(self, part, st, uv, p, n):
    t, a = st[:, 0], st[:, 1] * 2 * np.pi
    q = np.stack([np.cos(a) * 2.2, np.sin(a) * 2.2, t * 1.4], 1)
    s = fbm(q * (2, 2, 1.0), 3, 4)
    col = ramp(np.clip(t + .08 * s, 0, 1), [(0, (.33, .20, .13)), (.16, (.52, .41, .27)), (.40, (.74, .66, .50)), (1, (.87, .82, .70))])
    return np.clip(col + s[:, None] * .035, 0, 1), .30 + .12 * (1 - t) + .05 * s, s * .0004, np.clip(.45 + 1.6 * t, 0, 1)


def _claw(self, part, st, uv, p, n):
    t, a = st[:, 0], st[:, 1] * 2 * np.pi
    q = np.stack([np.cos(a) * 1.6, np.sin(a) * 1.6, t * 1.2], 1)
    s, fine = fbm(q * (3, 3, 1.0), 3, 7), fbm(q * (9, 9, 1.6), 2, 9)
    dark, light = _pal(self, "CLAW", ((.085, .072, .062), (.34, .28, .21)))
    col = mix(np.broadcast_to(light, (len(t), 3)), np.broadcast_to(dark, (len(t), 3)), np.clip(smoothstep(.05, .55, t) + .35 * s, 0, 1))
    col = col * (1 + .16 * fine[:, None])
    return np.clip(col, 0, 1), np.clip(.46 - .12 * t + .12 * s, .2, .9), (fine * .5 + s) * .0009 * self.unit / 3, np.clip(.5 + 1.3 * t, 0, 1)


def _horn(self, part, st, uv, p, n):
    t, a = st[:, 0], st[:, 1] * 2 * np.pi
    q = np.stack([np.cos(a), np.sin(a), t * 1.0], 1)
    s, fine = fbm(q * (2.4, 2.4, 5), 3, 17), fbm(q * (11, 11, 2.0), 3, 19)
    rings = np.sin((t ** 1.15 * 30 + s * 1.3) * 2 * np.pi * .5) * smoothstep(.62, .1, t)
    dark, light = _pal(self, "HORN", ((.16, .125, .10), (.60, .52, .40)))
    col = mix(np.broadcast_to(light, (len(t), 3)), np.broadcast_to(dark, (len(t), 3)), np.clip(smoothstep(.28, .95, t) + .30 * s - .05, 0, 1))
    col = col * (1 + .11 * fine + .07 * rings)[:, None]
    return np.clip(col, 0, 1), np.clip(.50 - .16 * t + .1 * fine, .2, .9), (rings * .5 + fine * .9) * .0013 * self.unit / 2, np.clip(.55 + 1.6 * t, 0, 1)


def _eye(self, part, st, uv, p, n):
    r, a = np.hypot(st[:, 0], st[:, 1]), np.arctan2(st[:, 1], st[:, 0])
    col1, col2 = _pal(self, "EYE", ((.78, .46, .10), (.36, .15, .03)))
    iris = float(_pal(self, "IRIS", .74))
    q = np.stack([np.cos(a) * 5.0, np.sin(a) * 5.0, r * 2.2], 1)
    fib, soft = fbm(q * (2.4, 2.4, 1), 3, 21), fbm(np.stack([st[:, 0], st[:, 1], st[:, 0] * 0], 1) * 7, 3, 23)
    x = np.clip(r / iris, 0, 1)
    col = ramp(np.clip(x + .16 * fib, 0, 1), [(0, col2), (.30, col2), (.52, col1), (.80, col1), (1, col2)]) * (1 + .22 * soft)[:, None]
    slit = part.data.get("slit", 0.0)
    if slit > 0:
        e = np.sqrt((st[:, 0] / (slit * iris * .62)) ** 2 + (st[:, 1] / (iris * .86)) ** 2)
    else:
        e = r / (iris * .46)
    pupil = smoothstep(1.10, .92, e)
    col = mix(col, np.broadcast_to((.012, .010, .010), col.shape), pupil)
    col = mix(col, np.broadcast_to((.055, .035, .025), col.shape), smoothstep(.90, 1.04, r / iris))
    return np.clip(col, 0, 1), np.full(len(r), .07), np.zeros(len(r)), np.clip(1.25 - .45 * (r / 1.0) ** 2, .35, 1)


def _lid(self, part, st, uv, p, n):
    t, a = st[:, 0], st[:, 1]
    col = np.broadcast_to(_pal(self, "LID", (.30, .24, .19)), (len(t), 3)).astype(np.float32)
    q = np.stack([a * 3, t * 14, t * 0], 1)
    w = fbm(q, 3, 31)
    peb = perlin(np.stack([a * 26, t * 20, t * 0], 1), 33)
    col = col * (1 + .18 * w + .10 * peb)[:, None] * (.75 + .25 * smoothstep(0, .12, t))[:, None]
    return np.clip(col, 0, 1), np.full(len(t), .5), (w * .9 + peb * .5) * .0007 * self.unit / 3, np.full(len(t), .9)


def _scute(self, part, st, uv, p, n):
    x, y = st[:, 0] - .5, st[:, 1] - .5
    r = np.hypot(x, y) * 2
    q = np.stack([uv[:, 0], uv[:, 1], uv[:, 0] * 0], 1) / max(np.ptp(part.uv[:, 1]), 1e-6)
    s, fine = fbm(q * 5, 4, 41), fbm(q * (16, 7, 1), 3, 43)
    dark, light = _pal(self, "SCUTE", ((.20, .16, .125), (.50, .43, .33)))
    col = mix(np.broadcast_to(dark, (len(r), 3)), np.broadcast_to(light, (len(r), 3)), np.clip(1.0 - r * 1.05 + .5 * s, 0, 1))
    return np.clip(col * (1 + .14 * fine)[:, None], 0, 1), np.clip(.60 - .1 * s, .3, .9), (s * .9 + fine * .6) * .0030 * self.unit / 2, np.clip(1.30 - .75 * r, .35, 1)


def _plate(self, part, st, uv, p, n):
    fn = getattr(self.sp, "plate", None)
    if fn:
        return fn(self, part, st, uv, p, n)
    return _scute(self, part, np.stack([st[:, 0] * .5 + .5, st[:, 1] + .5], 1), uv, p, n)


PAINTERS = {"tooth": _tooth, "claw": _claw, "horn": _horn, "eye": _eye, "lid": _lid, "scute": _scute, "plate": _plate}


def write(images, folder, name, size, normal_size=None):
    import os
    os.makedirs(folder, exist_ok=True)
    save(f"{folder}/{name}_albedo.webp", images["albedo"], size, 90)
    save(f"{folder}/{name}_normal.webp", images["normal"], normal_size or size, 94)
    save(f"{folder}/{name}_orm.webp", images["orm"], max(size // 2, 512), 88)
