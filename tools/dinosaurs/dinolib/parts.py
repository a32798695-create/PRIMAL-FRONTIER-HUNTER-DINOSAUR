"""Hard and separate pieces of an animal: teeth, claws, horns, plates, eyeballs, eyelids. Small clean meshes with their own
texture patch; pieces with the same `share` key use the same patch. Right half only, unless a piece sits on the middle."""
from dataclasses import dataclass, field

import numpy as np

from .curves import normalize, spline_points
from .mesh import smooth_normals


@dataclass
class Part:
    kind: str
    v: np.ndarray
    f: np.ndarray
    n: np.ndarray
    uv: np.ndarray           # metres, v downwards
    st: np.ndarray           # along 0..1, around 0..1 (what the painter works with)
    bone: str = ""           # rigid bone; empty: moves like the skin at `anchor`
    anchor: np.ndarray = None
    share: str = ""
    density: float = 1.0
    middle: bool = False
    data: dict = field(default_factory=dict)


def _strip(rings, tip=None):
    """Faces of stacked closed rings of equal size plus an optional tip vertex. Returns faces on the closed index grid."""
    m, k = rings
    f = []
    for i in range(m - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            c, d = a + k, b + k
            f += [(a, b, d), (a, d, c)]
    if tip is not None:
        for j in range(k):
            f.append(((m - 1) * k + j, (m - 1) * k + (j + 1) % k, tip))
    return np.array(f)


def tube(points, ts, ra, rb, up, sides, tip=True, twist=0.0, squash=None):
    """Curved cone or horn. ts: ring positions 0..1 along the smooth axis through points; ra, rb: half axes of the rings
    across and along `up`. Returns v, f, n, uv, st with a duplicated seam column."""
    axis = spline_points(points, 65)
    length = np.linalg.norm(np.diff(axis, axis=0), axis=1).sum()
    at = lambda t: np.stack([np.interp(np.clip(t, 0, 1), np.linspace(0, 1, 65), axis[:, k]) for k in range(3)], 1)
    ts = np.asarray(ts, float)
    c = at(ts) + np.minimum(ts, 0)[:, None] * length * normalize(axis[1] - axis[0])
    d = normalize(at(ts + 0.02) - at(ts - 0.02))
    u = np.asarray(up, float)
    u = normalize(u - (d * u).sum(1, keepdims=True) * d)
    s = np.cross(d, u)
    ang = np.arange(sides) / sides * 2 * np.pi + twist
    ra, rb = np.broadcast_to(ra, ts.shape), np.broadcast_to(rb, ts.shape)
    ring = (c[:, None] + s[:, None] * (ra[:, None] * np.cos(ang))[..., None]
            + u[:, None] * (rb[:, None] * np.sin(ang))[..., None])
    v = ring.reshape(-1, 3)
    m = len(ts)
    if tip:
        v = np.vstack([v, at(np.array([1.0]))])
    f = _strip((m, sides), len(v) - 1 if tip else None)
    # Outward orientation: compare with the direction away from the axis.
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (fn[:sides] * (v[f[:sides, 0]] - c[0])).sum() < 0:
        f = f[:, ::-1]
    n = smooth_normals(v + 0.0, f) if not np.any(np.abs(v[:, 2]) < 1e-9) else _free_normals(v, f)
    girth = np.pi * (ra.max() + rb.max())
    # Open the ring for the texture: one extra column, one tip vertex per side.
    cols = sides + 1
    vv = [v[i * sides + (j % sides)] for i in range(m) for j in range(cols)]
    nn = [n[i * sides + (j % sides)] for i in range(m) for j in range(cols)]
    st = [(ts[i], j / sides) for i in range(m) for j in range(cols)]
    ff = []
    for a, b, c_ in f:
        tri = []
        js = [q % sides for q in (a, b, c_) if q < m * sides]
        wrap = max(js) - min(js) > sides // 2
        for q in (a, b, c_):
            if q >= m * sides:
                tri.append(-1)
            else:
                i, j = divmod(q, sides)
                tri.append(i * cols + (sides if wrap and j == 0 else j))
        if -1 in tri:
            k = tri.index(-1)
            o = [t for t in tri if t != -1]
            vv.append(v[-1])
            nn.append(n[-1])
            st.append((1.0, 0.5 * (st[o[0]][1] + st[o[1]][1])))
            tri[k] = len(vv) - 1
        ff.append(tri)
    st = np.array(st)
    uv = np.stack([st[:, 1] * girth, st[:, 0] * length], 1)
    return np.array(vv), np.array(ff), np.array(nn), uv, st


def _free_normals(v, f):
    w = v.copy()
    w[:, 2] += 7.0
    return smooth_normals(w, f)


def add(sc, kind, geo, bone="", anchor=None, share="", density=1.0, middle=False, **data):
    v, f, n, uv, st = geo
    sc.hard.append(Part(kind, v, f, n, uv, st, bone, np.asarray(anchor if anchor is not None else v.mean(0), float),
                        share or kind, density, middle, data))
    return sc.hard[-1]


def tooth(sc, base, direction, along, length, width=0.30, thick=0.22, curve=0.12, bone="head", sides=5, density=2.0, share="tooth"):
    """Conical tooth, flattened across the jaw and bent backwards. along: direction of the tooth row (towards the snout)."""
    b, d, a = sc._p(base), normalize(sc._v(direction)), normalize(sc._v(along))
    length = length * sc._scale
    pts = [b, b + d * length * 0.55 - a * length * curve * 0.35, b + d * length - a * length * curve * 1.5]
    ts = np.array([-0.18, 0.22, 0.62])
    r = np.array([1.0, 0.94, 0.58]) * length * 0.5
    add(sc, "tooth", tube(pts, ts, r * width * 1.0, r * width * 1.0 * (thick / width), np.cross(d, a), sides), bone, b, share, density)


def teeth(sc, path, count, length, bone, direction=(0, -1, 0), lean=0.0, splay=0.1, seed=1, skip=(), width=0.30, thick=0.22,
          curve=0.12, t0=0.0, t1=1.0, density=2.0, sides=5):
    """Row of teeth along path (points just inside the lip). length: [(t, length)...] profile along the row."""
    rng = np.random.default_rng(seed)
    p = spline_points(path, 200)
    lt, lv = np.array(length, float).T
    gap = (t1 - t0) / max(count, 1)
    for i in range(count):
        t = t0 + (i + 0.5) * gap + rng.uniform(-.12, .12) * gap
        if i in skip:
            continue
        k = int(np.clip(t * 199, 1, 198))
        a = normalize(p[k + 1] - p[k - 1])
        size = np.interp(t, lt, lv) * (1.0 + rng.uniform(-.16, .12) + (-.10 if i % 2 else .05))
        out = np.array([0, 0, 1.0]) * splay
        d = normalize(np.asarray(direction, float) + out - a * (lean + rng.uniform(-.04, .04)))
        tooth(sc, p[k], d, a, size, width, thick, curve, bone, sides, density)


def claw(sc, points, radius, bone, up=(0, 1, 0), flat=0.72, sides=7, density=1.6, share="claw", taper=0.62, kind="claw"):
    """Claw or spike along points (base, middle, tip). flat: width relative to height."""
    pts = sc._p(np.asarray(points, float))
    ts = np.array([-0.12, 0.10, 0.34, 0.58, 0.80])
    r = np.maximum(1.0 - np.maximum(ts, 0), 0.0) ** taper * radius * sc._scale
    return add(sc, kind, tube(pts, ts, r * flat, r, sc._v(up), sides), bone, pts[0], share, density)


def horn(sc, points, radii, bone, up=(0, 1, 0), flat=1.0, sides=10, rings=8, density=1.4, share="horn", kind="horn", middle=False,
         blunt=False):
    """Long horn through points with a radius at each of them (the last one is the tip)."""
    pts = sc._p(np.asarray(points, float))
    ts = np.linspace(-0.04, 0.93, rings)
    chord = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    r = np.interp(np.maximum(ts, 0), chord / chord[-1], np.asarray(radii, float) * sc._scale)
    if blunt:
        r = r * np.sqrt(np.clip(1.0 - np.maximum(ts, 0) ** 6, 0.05, 1))
    return add(sc, kind, tube(pts, ts, r * flat, r, sc._v(up), sides), bone, pts[0], share, density, middle)


def eyeball(sc, density=5.0, sides=12, pupil="round", slit=0.0):
    """Eye at the place that heads.eye() prepared. Patch: polar projection with the pupil in the middle."""
    c, a, r = sc.marks["eye"], normalize(sc.marks["eye_axis"]), sc.marks["eye_radius"]
    u = normalize(np.array([0, 1.0, 0]) - a[1] * a)
    s = np.cross(a, u)
    polar = np.radians([0, 20, 40, 62, 88, 112])
    v, uv, st = [c + a * r], [(0, 0)], [(0, 0)]
    for p in polar[1:]:
        for j in range(sides):
            q = j / sides * 2 * np.pi
            d = a * np.cos(p) + (s * np.cos(q) + u * np.sin(q)) * np.sin(p)
            v.append(c + d * r)
            uv.append((np.cos(q) * p * r, -np.sin(q) * p * r))
            st.append((np.cos(q) * p, np.sin(q) * p))
    f = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for i in range(len(polar) - 2):
        for j in range(sides):
            p, q = 1 + i * sides + j, 1 + i * sides + (j + 1) % sides
            f += [(p, p + sides, q + sides), (p, q + sides, q)]
    v, f = np.array(v), np.array(f)
    n = normalize(v - c)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where(((fn * n[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)
    add(sc, "eye", (v, f, n, np.array(uv, float), np.array(st, float)), "head", c, "eye", density, pupil=pupil, slit=slit)
    sc.joints["eyelid"] = (c, None)        # already in animal space
    sc.marks["lid_axis"] = s


def eyelid(sc, open_deg=42.0, close_deg=36.0, density=2.0):
    """Shell that rests inside the brow and turns over the eyeball when the bone eyelid.R rotates by sc.marks['blink']."""
    c, a, r = sc.marks["eye"], normalize(sc.marks["eye_axis"]), sc.marks["eye_radius"] * 1.045
    u = normalize(np.array([0, 1.0, 0]) - a[1] * a)
    s = np.cross(a, u)
    al, ph = np.radians(np.linspace(open_deg, open_deg + 92, 6)), np.radians(np.linspace(-78, 78, 8))
    v = [c + r * (np.cos(p) * (np.cos(x) * a + np.sin(x) * u) + np.sin(p) * s) for x in al for p in ph]
    st = [(i / 5, j / 7) for i in range(6) for j in range(8)]
    uv = [(j / 7 * 2.4 * r, i / 5 * 1.6 * r) for i in range(6) for j in range(8)]
    f = []
    for i in range(5):
        for j in range(7):
            p = i * 8 + j
            f += [(p, p + 1, p + 9), (p, p + 9, p + 8)]
    v, f = np.array(v), np.array(f)
    n = normalize(v - c)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where(((fn * n[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)
    add(sc, "lid", (v, f, n, np.array(uv, float), np.array(st, float)), "eyelid", c, "lid", density)
    sc.marks["blink"] = open_deg + close_deg


def scute(sc, point, normal, forward, length, width, height, keel=0.5, sides=8, density=1.0, share="scute", lean=0.25, kind="scute",
          bone="", sink=0.12):
    """Keeled bony plate lying in the skin: oval base, raised ridge that leans backwards."""
    p, n = sc._p(point), normalize(sc._v(normal))
    t = sc._v(forward)
    t = normalize(t - (t * n).sum() * n)
    b = np.cross(n, t)
    k = sc._scale
    length, width, height = length * k, width * k, height * k
    ang = np.arange(sides) / sides * 2 * np.pi
    ring = lambda q, h: [p + t * np.cos(x) * length * .5 * q + b * np.sin(x) * width * .5 * q + n * (h - 0.0) for x in ang]
    v = ring(1.0, -height * sink) + ring(0.80, height * 0.42)
    top = [p + t * length * (.5 * keel) + n * height * .80, p - t * length * lean * .35 + n * height,
           p - t * length * (.5 * keel + lean * .3) + n * height * .86]
    v = np.array(v + top)
    f = []
    for j in range(sides):
        a, c = j, (j + 1) % sides
        f += [(a, c, c + sides), (a, c + sides, a + sides)]
    apex = lambda x: 2 * sides + (0 if np.cos(x) > .45 else (2 if np.cos(x) < -.45 else 1))
    for j in range(sides):
        a, c = sides + j, sides + (j + 1) % sides
        pa, pc = apex(ang[j]), apex(ang[(j + 1) % sides])
        f.append((a, c, pc))
        if pa != pc:
            f.append((a, pc, pa))
    f = np.array(f)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (fn @ n).sum() < 0:
        f = f[:, ::-1]
    nn = _free_normals(v, f)
    q = v - p
    st = np.stack([(q @ t) / length + .5, (q @ b) / width + .5], 1)
    uv = np.stack([(q @ b) * 1.15, -(q @ t) * 1.1], 1)
    return add(sc, kind, (v, f, nn, uv, st), bone, p, share, density)


def blade(sc, outline, origin, u, w, thickness, bone="", kind="plate", share="plate", density=1.0, bulge=1.0, middle=True, inner=0.55):
    """Flat plate with a lens section: outline points (along u, along w), closed polygon around a middle point. Both faces use the
    same patch. thickness: full thickness in the middle."""
    o, u, w = sc._p(origin), normalize(sc._v(u)), normalize(sc._v(w))
    k = sc._scale
    side = np.cross(u, w)
    pts = np.asarray(outline, float) * k
    c = pts.mean(0)
    m = len(pts)
    rings = [(1.0, 0.06), (inner, bulge), (0.0, bulge * 1.05)]
    v, uv, st, f = [], [], [], []
    for sgn in (1, -1):
        base = len(v)
        for q, h in rings[:2]:
            for p in pts:
                x = c + (p - c) * q
                v.append(o + u * x[0] + w * x[1] + side * sgn * thickness * k * .5 * h)
                uv.append((x[0], -x[1]))
                st.append((1.0 - q, 0.0))
        v.append(o + u * c[0] + w * c[1] + side * sgn * thickness * k * .5 * rings[2][1])
        uv.append((c[0], -c[1]))
        st.append((1.0, 0.0))
        for j in range(m):
            a, b = base + j, base + (j + 1) % m
            tri = [(a, b, b + m), (a, b + m, a + m), (a + m, b + m, base + 2 * m)]
            f += [t if sgn > 0 else t[::-1] for t in tri]
    v, f = np.array(v), np.array(f)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    half = len(f) // 2
    if (fn[:half] @ side).sum() < 0:
        f = f[:, ::-1]
    n = np.concatenate([_free_normals(v[:len(v) // 2], f[:half]), _free_normals(v[len(v) // 2:], f[half:] - len(v) // 2)])
    rim = np.array([s[0] == 0.0 for s in st])
    out = v - (o + u * c[0] + w * c[1])
    n[rim] = normalize(n[rim] * 0.6 + normalize(out[rim]) * 0.8)
    return add(sc, kind, (v, f, n, np.array(uv, float), np.array(st, float)), bone, o, share, density, middle)
