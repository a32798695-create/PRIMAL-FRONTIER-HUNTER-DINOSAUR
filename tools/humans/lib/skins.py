"""Painters per kind of surface. Every painter gets the texels of its parts (see person.bake) and returns Layers."""
import numpy as np

from .paint import Layers, canvas, dirt, leather, seam, segments_distance
from .noise import fbm, perlin, ridged, worley
from .texlib import mix, smoothstep


def sub(c, m):
    """View of the bake restricted to a mask."""
    from types import SimpleNamespace

    return SimpleNamespace(p=c.p[m], n=c.n[m], ao=c.ao[m], curv=c.curv[m], uv=c.uv_m[m], texel=c.texel[m], dist=c.dist[m], arc=c.arc[m], edge=c.edge[m],
                           low=c.low_p[m])


def wear_edges(l, q, color, amount=0.5, lo=18.0, hi=90.0):
    k = smoothstep(lo, hi, q.curv) * np.clip(0.55 + 1.2 * fbm(q.p / 0.02, 3, seed=91), 0, 1)
    l.tint(color, amount * k)


def cloth(q, color, rough=0.86, grain=0.0024, stitch=(0.62, 0.55, 0.40), hem=0.014, soil=0.35, soil_color=(0.24, 0.19, 0.13), seed=1, mottling=0.10, pattern=None, seams=True,
          ground=None):
    """Heavy cotton: weave grain, stitched hems and seams along the UV borders, wear on ridges, dust in the low parts."""
    n = len(q.p)
    l = Layers(n, color, rough)
    x, y = q.uv[:, 0], q.uv[:, 1]
    if pattern == "plaid":
        plaid(l, x, y)
    # yarn level noise, stretched along both thread directions
    a = perlin(np.stack([x / grain * 0.35, y / grain * 1.6, np.full(n, seed * 3.1)], 1), seed)
    b = perlin(np.stack([x / grain * 1.6, y / grain * 0.35, np.full(n, seed * 5.7)], 1), seed + 1)
    weave = a * 0.5 + b * 0.5
    l.h += 0.00022 * weave
    l.scale(1 + 0.16 * weave)
    f = fbm(q.p / 0.05, 5, seed=seed + 2)
    l.scale(1 + mottling * 1.6 * f)
    # small crumples the simulation is too coarse for
    warp = q.p + 0.02 * np.stack([fbm(q.p / 0.06 + k * 11, 2, seed=seed + 20 + k) for k in range(3)], 1)
    cr = ridged(warp / np.array([0.040, 0.030, 0.040]), 3, seed + 3)
    cr = np.clip(cr - 0.62, 0, 1) * 2.4
    l.h += 0.0011 * cr * np.clip(0.4 + f, 0, 1)
    if seams:
        near = q.dist < 0.03
        d, arc = q.dist, q.arc
        isseam = (q.edge == 1) & near
        ishem = (q.edge == 0) & near
        # open edge: folded hem with one stitch row; cut line between panels: flat felled seam with a raised band
        band = smoothstep(0.0085, 0.0070, d) * isseam
        l.h += 0.0007 * band
        seam(l, np.abs(d - 0.0066), arc, mask=isseam.astype(np.float32), width=0.0011, depth=0.0002, pitch=0.0042, length=0.0029, double=False, thread=stitch, thick=0.00062)
        g = np.exp(-((d / 0.0011) ** 2)) * isseam
        l.h -= 0.0006 * g
        l.ao *= 1 - 0.4 * g
        l.scale(1 - 0.35 * g)
        hb = smoothstep(hem + 0.002, hem, d) * ishem
        l.h += 0.0006 * hb
        seam(l, np.abs(d - hem), arc, mask=ishem.astype(np.float32), width=0.0012, depth=0.00025, pitch=0.0042, length=0.0029, double=False, thread=stitch, thick=0.00062)
        pucker = np.sin(arc / 0.0085 * 2 * np.pi + 2 * fbm(q.p / 0.02, 2, seed=seed + 9)) * np.exp(-(((d - hem) / 0.006) ** 2)) * ishem
        pucker += np.sin(arc / 0.0095 * 2 * np.pi + 2 * fbm(q.p / 0.02, 2, seed=seed + 8)) * np.exp(-(((d - 0.0066) / 0.007) ** 2)) * isseam
        l.h += 0.00022 * pucker
        edge = smoothstep(0.0022, 0.0004, d) * ishem
        l.tint(np.clip(np.asarray(color) * 1.9 + 0.05, 0, 1), 0.55 * edge * (0.4 + 0.6 * np.clip(fbm(q.p / 0.01, 3, seed=seed + 5) + 0.5, 0, 1)))
    light = np.clip(np.asarray(color) * 1.45 + 0.035, 0, 1)
    wear_edges(l, q, light, 0.55)
    l.scale(1 - 0.22 * smoothstep(-20, -110, q.curv))
    sun = np.clip(q.n[:, 1] * 0.5 + 0.3, 0, 1)
    l.tint(np.clip(np.asarray(color) * 1.18 + 0.02, 0, 1), 0.35 * sun)
    if soil:
        low = 0.25 * np.ones(n)
        if ground is not None:
            low += 0.95 * smoothstep(ground + 0.62, ground + 0.10, q.p[:, 1])
        dirt(l, q.p, soil * low * (1 + 0.6 * np.clip(-q.n[:, 1], 0, 1)), color=soil_color, scale=0.045, seed=seed + 30)
        spots = smoothstep(0.34, 0.5, fbm(q.p / 0.028, 4, seed=seed + 33))
        l.scale(1 - 0.16 * spots)
    return l


def plaid(l, x, y, colors=((0.33, 0.055, 0.045), (0.06, 0.05, 0.05), (0.50, 0.42, 0.32)), size=0.052):
    """Woven lumberjack check."""
    base, dark, line = (np.asarray(c, dtype=np.float32) for c in colors)
    u, v = np.mod(x / size, 1.0), np.mod(y / size, 1.0)
    bu, bv = smoothstep(0.50, 0.52, u) * smoothstep(1.0, 0.98, u), smoothstep(0.50, 0.52, v) * smoothstep(1.0, 0.98, v)
    l.c[:] = base
    l.tint(dark, 0.55 * bu)
    l.tint(dark, 0.55 * bv)
    for w in (u, v):
        l.tint(line, 0.55 * smoothstep(0.035, 0.022, np.abs(w - 0.25)))
        l.tint(line, 0.25 * smoothstep(0.03, 0.02, np.abs(w - 0.75)))


def placket(l, q, x0=0.0, top=0.9, bottom=-0.1, width=0.034, button=0.0062, spacing=0.088, color=(0.16, 0.11, 0.07), first=None, stitch=(0.62, 0.55, 0.40), side=1):
    """Front opening with buttons, on texels that look forward."""
    f = smoothstep(0.15, 0.4, q.n[:, 2]) * (q.p[:, 2] > 0)
    x, y = q.p[:, 0] - x0, q.p[:, 1]
    on = f * smoothstep(bottom - 0.002, bottom + 0.002, y) * smoothstep(top + 0.002, top - 0.002, y)
    edge = x * side + width / 2
    l.h += on * 0.0012 * smoothstep(-0.0008, 0.0008, edge)
    g = np.exp(-((edge / 0.0016) ** 2)) * on
    l.ao *= 1 - 0.55 * g
    l.scale(1 - 0.45 * g)
    for o in (0.0045, width - 0.0035):
        seam(l, np.abs(edge - o), y, mask=on, width=0.0011, depth=0.0002, double=False, pitch=0.0042, length=0.0029, thread=stitch, thick=0.0006)
    first = top - 0.04 if first is None else first
    k = np.round((first - y) / spacing)
    cy = first - np.clip(k, 0, max(int((first - bottom - 0.03) / spacing), 0)) * spacing
    r = np.sqrt(x**2 + (y - cy) ** 2)
    disc = smoothstep(button + 0.0006, button - 0.0006, r) * on
    l.tint(color, disc)
    l.r += (0.35 - l.r) * disc
    l.h += disc * (0.0018 - 0.0007 * smoothstep(button * 0.72, button * 0.5, r))
    ring = np.exp(-(((r - button - 0.0006) / 0.0011) ** 2)) * on
    l.ao *= 1 - 0.45 * ring
    l.scale(1 - 0.3 * ring)
    holes = np.zeros(len(x))
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes = np.maximum(holes, smoothstep(0.0011, 0.0006, np.hypot(x - sx * 0.0017, y - cy - sy * 0.0017)))
    l.scale(1 - 0.75 * holes * on)


def stitched(l, d, arc, mask, offset=0.0045, thread=(0.60, 0.50, 0.34), pitch=0.0050, length=0.0034, thick=0.0008):
    seam(l, np.abs(d - offset), arc, mask=mask, width=0.0014, depth=0.0003, double=False, pitch=pitch, length=length, thread=thread, thick=thick)


def strap(q, color=(0.20, 0.125, 0.075), rough=0.50, stitch=(0.58, 0.47, 0.31), seed=3, holes=None):
    l = Layers(len(q.p), color, rough)
    leather(l, q.p, scale=0.0030, depth=0.00020, seed=seed)
    e = smoothstep(0.0042, 0.0012, q.dist)
    l.tint(np.asarray(color) * 0.45, 0.7 * e)
    l.h -= 0.0006 * e
    near = (q.dist < 0.02).astype(np.float32)
    stitched(l, q.dist, q.arc, near, 0.0062, stitch)
    wear_edges(l, q, np.clip(np.asarray(color) * 1.9 + 0.03, 0, 1), 0.5, 30, 200)
    w = np.clip(fbm(q.p / 0.016, 4, seed=seed + 2) * 2, 0, 1)
    l.tint(np.clip(np.asarray(color) * 1.6 + 0.02, 0, 1), 0.35 * w)
    dirt(l, q.p, np.full(len(q.p), 0.16), seed=seed + 4)
    return l


def metal(q, color=(0.56, 0.46, 0.29), rough=0.36, seed=5, tarnish=0.5):
    l = Layers(len(q.p), color, rough)
    l.m[:] = 1.0
    t = np.clip(fbm(q.p / 0.006, 4, seed=seed) * 1.8 + 0.2, 0, 1)
    l.tint(np.asarray(color) * 0.42, tarnish * t)
    l.r += 0.3 * t
    wear_edges(l, q, np.clip(np.asarray(color) * 1.35, 0, 1), 0.5, 60, 400)
    return l


def rubber(q, color=(0.085, 0.074, 0.064), seed=7, ground=0.0, soil=(0.25, 0.20, 0.14)):
    l = Layers(len(q.p), color, 0.82)
    side = smoothstep(0.5, 0.2, np.abs(q.n[:, 1]))
    groove = np.exp(-((np.mod(q.arc / 0.012, 1.0) - 0.5) / 0.16) ** 2) * side
    l.h -= 0.0009 * groove * smoothstep(0.010, 0.006, q.dist)
    dirt(l, q.p, 0.75 * np.clip(0.55 + fbm(q.p / 0.03, 3, seed=seed), 0, 1), color=soil, seed=seed + 1, scale=0.02)
    return l


def boot(q, ground, color=(0.235, 0.145, 0.082), seed=11, soil=(0.27, 0.215, 0.15), lace=None, toe_z=None):
    """Oiled leather boot: grain, flex creases over the instep, mud near the sole."""
    l = Layers(len(q.p), color, 0.52)
    leather(l, q.p, scale=0.0034, depth=0.00022, seed=seed)
    x, y, z = q.p[:, 0], q.p[:, 1] - ground, q.p[:, 2]
    near = ((q.dist < 0.02)).astype(np.float32)
    stitched(l, q.dist, q.arc, near * (q.edge == 1), 0.005)
    flex = np.exp(-(((y - 0.095) / 0.030) ** 2)) * np.clip(q.n[:, 2] * 1.3, 0, 1) + 0.7 * np.exp(-(((y - 0.15) / 0.05) ** 2))
    cr = ridged(np.stack([x / 0.06, (y + z * 0.5) / 0.0125, z / 0.06], 1), 3, seed + 3)
    c = np.clip(cr - 0.5, 0, 1) * 2 * flex
    l.h -= 0.0011 * c
    l.scale(1 - 0.30 * c)
    l.ao *= 1 - 0.3 * c
    if toe_z is not None:
        d = z - (toe_z - 0.055) + 2.2 * (x - np.median(x)) ** 2
        cap = smoothstep(-0.001, 0.001, d)
        l.h += 0.0010 * cap
        g = np.exp(-((d / 0.0016) ** 2))
        l.scale(1 - 0.35 * g)
        l.ao *= 1 - 0.3 * g
        for o in (0.0035, 0.0068):
            seam(l, np.abs(d - o), x * 1.0, width=0.0010, depth=0.0002, double=False, pitch=0.0050, length=0.0034, thread=(0.58, 0.47, 0.31), thick=0.0007)
        l.tint(np.asarray(color) * 1.55, 0.35 * cap * np.clip(0.5 + 1.5 * fbm(q.p / 0.02, 4, seed=seed + 5), 0, 1))
    wear_edges(l, q, np.clip(np.asarray(color) * 1.9 + 0.03, 0, 1), 0.55, 20, 120)
    dust = 0.15 + 0.75 * smoothstep(0.085, 0.01, y + 0.02 * fbm(q.p / 0.02, 3, seed=seed + 6))
    dirt(l, q.p, dust, color=soil, scale=0.022, seed=seed + 7, rough=0.3)
    return l


def felt(q, color=(0.245, 0.165, 0.098), seed=13, band_y=None, soil=(0.33, 0.27, 0.19)):
    l = Layers(len(q.p), color, 0.90)
    a = fbm(q.p / 0.0032, 3, seed=seed)
    l.h += 0.00022 * a
    l.scale(1 + 0.12 * a)
    big = fbm(q.p / 0.045, 4, seed=seed + 1)
    l.scale(1 + 0.22 * big)
    wear_edges(l, q, np.clip(np.asarray(color) * 1.7 + 0.03, 0, 1), 0.5, 15, 90)
    near = (q.dist < 0.015).astype(np.float32) * (q.edge == 1)
    stitched(l, q.dist, q.arc, near, 0.0050, thread=(0.14, 0.095, 0.06))
    dirt(l, q.p, 0.28 * np.clip(0.4 + q.n[:, 1], 0, 1), color=soil, scale=0.04, seed=seed + 2)
    if band_y is not None:
        sweat = np.exp(-(((q.p[:, 1] - band_y - 0.026) / 0.010) ** 2)) * np.clip(0.3 + 1.4 * fbm(q.p / 0.02, 3, seed=seed + 3), 0, 1)
        l.scale(1 - 0.40 * sweat)
    return l


def strands(p, flow, across, width=0.0022, length=0.035, seed=1):
    """Hair streaks: noise stretched along the flow coordinate."""
    a = perlin(np.stack([across / width, flow / length, np.full(len(p), seed * 1.7)], 1), seed)
    b = perlin(np.stack([across / (width * 0.45), flow / (length * 0.7), np.full(len(p), seed * 2.9)], 1), seed + 1)
    c = perlin(np.stack([across / (width * 3.1), flow / (length * 1.5), np.full(len(p), seed * 4.3)], 1), seed + 2)
    return a * 0.5 + b * 0.35 + c * 0.45


def eye(q, centre, axis, iris=(0.20, 0.115, 0.05), seed=17, radius=0.0146):
    """Wet eyeball: iris, pupil, limbus and faint veins."""
    l = Layers(len(q.p), (0.80, 0.765, 0.73), 0.10)
    d = q.p - centre
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    a = np.arccos(np.clip(d @ axis, -1, 1)) * radius
    x = np.cross(axis, (0, 1, 0))
    x /= np.linalg.norm(x)
    y = np.cross(x, axis)
    phi = np.arctan2(d @ y, d @ x)
    veins = np.clip(ridged(np.stack([phi * 3.0, a / 0.004, np.zeros_like(a)], 1), 3, seed) - 0.72, 0, 1) * 3 * smoothstep(0.0065, 0.013, a)
    l.tint((0.72, 0.30, 0.25), 0.35 * veins)
    l.tint((0.74, 0.55, 0.49), 0.5 * smoothstep(0.009, 0.018, a))
    ir = smoothstep(0.0064, 0.0058, a)
    f = fbm(np.stack([phi * 5.0, a / 0.0025, np.ones_like(a)], 1), 3, seed=seed + 1)
    col = np.asarray(iris) * (1.0 + 0.9 * f[:, None]) * (0.55 + 0.9 * smoothstep(0.0062, 0.0030, a))[:, None]
    l.c = mix(l.c, np.clip(col, 0, 1), ir).astype(np.float32)
    l.tint(np.asarray(iris) * 0.16, 0.85 * np.exp(-(((a - 0.0060) / 0.00075) ** 2)))
    l.tint((0.006, 0.006, 0.007), smoothstep(0.0027, 0.0022, a))
    up = smoothstep(-0.2, 0.9, d @ y)
    l.scale(1 - 0.38 * up)
    l.r[:] = 0.07
    return l


class Face:
    """Landmarks of one morphed head, used to place features in rest space."""

    def __init__(self, wearer):
        from . import mh

        v = wearer.verts
        self.w = wearer
        j = lambda n: mh.joint(v, n)
        self.eye = j("eye.L____head")
        self.brow = j("oculi01.L____head")
        self.nose = j("levator06.L____head") * np.array([0, 1, 1.0])
        self.lip_t, self.lip_b, self.mouth = j("oris04.L____head"), j("oris02____head"), j("oris01____tail")
        self.corner = j("oris03.L____tail")
        self.corner = np.array([0.0262, j("oris07.L____tail")[1] + 0.006, j("oris07.L____tail")[2]]) * np.array([self.eye[0] / 0.0293, 1, 1])
        self.chin = j("jaw____tail")
        self.top = j("head____tail")
        self.head = j("head____head")
        self.s = (self.top[1] - self.chin[1]) / 0.2352

    def mask(self, *targets):
        """0..1 per base vertex: where morph targets move the surface."""
        from . import mh

        m = np.zeros(len(self.w.verts))
        for t in targets:
            i, o = mh.target(t)
            d = np.linalg.norm(o, axis=1)
            m[i] = np.maximum(m[i], d / d.max())
        return m


def polar(p, f):
    """Azimuth around the head (0 front, pi back) and height."""
    return np.abs(np.arctan2(p[:, 0], p[:, 2] - f.head[2] - 0.004)), p[:, 1]


def hair_mask(p, f, style):
    """Signed distance like value in metres: positive inside the hair region."""
    az, y = polar(p, f)
    d = np.degrees(az)
    e = f.eye[1]
    line = np.interp(d, style["az"], np.asarray(style["y"]) * f.s + e)
    return y - line


def beard_mask(p, f, style):
    az, y = polar(p, f)
    d = np.degrees(az)
    e = f.eye[1]
    hi = np.interp(d, style["az"], np.asarray(style["hi"]) * f.s + e)
    lo = np.interp(d, style["az"], np.asarray(style["lo"]) * f.s + e)
    a = np.minimum(hi - y, y - lo)
    # lips stay free
    x = np.abs(p[:, 0])
    lx, ly = f.corner[0] * 1.02, f.mouth[1]
    r = np.sqrt((x / lx) ** 2 + ((y - ly) / (0.0125 * f.s)) ** 2)
    front = p[:, 2] > f.corner[2] - 0.02
    return np.where(front, np.minimum(a, (r - 1.0) * 0.011), a)


HAIR = {
    "short": dict(az=[0, 25, 45, 58, 68, 78, 88, 100, 112, 125, 140, 180], y=[0.077, 0.079, 0.083, 0.070, 0.030, -0.012, 0.004, 0.030, 0.026, -0.022, -0.070, -0.082]),
    "receding": dict(az=[0, 15, 30, 48, 60, 68, 78, 88, 100, 112, 125, 140, 180], y=[0.092, 0.097, 0.108, 0.108, 0.070, 0.030, -0.012, 0.004, 0.030, 0.026, -0.022, -0.065, -0.075]),
    "tied": dict(az=[0, 25, 45, 58, 68, 78, 88, 100, 112, 125, 140, 180], y=[0.076, 0.077, 0.078, 0.062, 0.030, 0.006, 0.020, 0.032, 0.026, -0.005, -0.030, -0.040]),
}
BEARD = dict(az=[0, 20, 40, 55, 70, 82, 95, 110], hi=[-0.0455, -0.046, -0.052, -0.050, -0.034, -0.010, -0.012, -0.05], lo=[-0.130, -0.128, -0.120, -0.108, -0.088, -0.066, -0.05, -0.05])


def face(q, f, masks, tone=(0.66, 0.47, 0.365), red=(0.62, 0.27, 0.215), lips=(0.56, 0.30, 0.255), age=0.35, stubble=0.4, hair=None, beard=None, hair_color=(0.11, 0.072, 0.045),
         brow_color=None, brow=1.0, freckles=0.0, seed=41, make_up=0.0, tan=0.3):
    """Painted skin. masks: dict of per texel 0..1 fields sampled from morph targets."""
    n = len(q.p)
    p = q.p
    l = Layers(n, tone, 0.50)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    e, s = f.eye, f.s
    front = smoothstep(f.head[2] + 0.02, f.head[2] + 0.06, z)
    tone = np.asarray(tone)
    blotch = fbm(p / 0.016, 4, seed=seed)
    fine = fbm(p / 0.0035, 3, seed=seed + 1)
    redness = 0.55 * masks["cheek"] * front + 0.85 * masks["nose"] + 0.75 * masks["ear"] + 0.25 * np.exp(-((np.hypot(x / 0.03, (y - f.chin[1] - 0.012) / 0.014)) ** 2)) * front
    redness = np.clip(redness + 0.28 * blotch, 0, 1)
    l.tint(red, 0.42 * redness)
    # forehead is paler or sunburnt, temples and under the jaw cooler
    l.tint(tone * np.array([1.10, 1.02, 0.95]), tan * smoothstep(-0.1, 0.8, q.n[:, 1]))
    l.tint(tone * np.array([0.78, 0.80, 0.84]), 0.35 * smoothstep(0.1, -0.7, q.n[:, 1]))
    l.scale(1 + 0.07 * blotch + 0.05 * fine)
    l.tint(tone * np.array([0.72, 0.58, 0.55]), 0.55 * np.exp(-((np.hypot((x - e[0]) / 0.021, (y - e[1] + 0.003) / 0.013)) ** 4)) * front)
    # pores and fine skin lines
    f1, f2, _cid = worley(p / 0.00125, seed + 2)
    cell = np.clip((f2 - f1) * 1.7, 0, 1)
    pore = np.clip(1 - f1 * 2.4, 0, 1) * (0.35 + 0.65 * np.clip(masks["nose"] + masks["cheek"], 0, 1)) * front
    l.h += 0.000045 * cell - 0.00010 * pore
    l.scale(0.965 + 0.05 * cell - 0.10 * pore)
    l.r += 0.06 * fine - 0.13 * np.clip(masks["nose"] + np.exp(-((np.hypot(x / 0.04, (y - e[1] - 0.045) / 0.02)) ** 2)) * front, 0, 1)
    # wrinkles
    def line(points, width, depth, both=True, fade=0.25):
        pts = np.asarray(points, dtype=float)
        d, a = segments_distance(np.stack([x if both else p[:, 0], y], 1), pts)
        ln = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        t = a / ln
        k = np.exp(-((d / width) ** 2)) * smoothstep(0, fade, t) * smoothstep(1.0, 1 - fade, t) * front
        l.h[:] -= depth * k
        l.scale(1 - 0.22 * k * min(depth / 0.0006, 1.3))
        l.ao[:] *= 1 - 0.25 * k
        l.c[:] = mix(l.c, np.asarray(red) * 0.8, 0.14 * k).astype(np.float32)

    ex, ey = e[0], e[1]
    for k in range(4):
        yy = ey + (0.040 + 0.0098 * k) * s
        line([(0.0, yy + 0.0012), (0.012, yy), (0.028, yy + 0.0035), (0.042, yy + 0.001)], 0.0013, 0.00050 * age)
    for a0, l0 in ((0.25, 0.015), (-0.05, 0.018), (-0.35, 0.016), (-0.62, 0.012)):
        sx, sy = ex + 0.0205 * s, ey - 0.002
        line([(sx, sy + a0 * 0.006), (sx + l0 * np.cos(a0), sy + a0 * 0.006 + l0 * np.sin(a0))], 0.00085, 0.00045 * age, fade=0.4)
    line([(ex - 0.0115, ey - 0.0095), (ex, ey - 0.0150), (ex + 0.013, ey - 0.0125)], 0.0016, 0.00045 * (0.35 + age))
    line([(ex - 0.0095, ey - 0.0135), (ex + 0.002, ey - 0.0205), (ex + 0.016, ey - 0.0180)], 0.0020, 0.00040 * age)
    line([(0.0045, ey + 0.012), (0.0060, ey + 0.021), (0.0050, ey + 0.030)], 0.0011, 0.00060 * age)
    line([(0.0165 * s, f.nose[1] + 0.006), (0.0265 * s, f.nose[1] - 0.010), (f.corner[0] + 0.0075, f.corner[1] + 0.002)], 0.0019, 0.00060 * (0.25 + age), fade=0.3)
    line([(f.corner[0] + 0.0015, f.corner[1]), (f.corner[0] + 0.0045, f.corner[1] - 0.010)], 0.0016, 0.0005 * (0.2 + age), fade=0.35)
    line([(0.0, f.lip_b[1] - 0.0055), (0.012, f.lip_b[1] - 0.0045)], 0.0026, 0.0005, fade=0.5)
    # lips
    lm = smoothstep(0.30, 0.62, masks["lips"])
    l.tint(lips, 0.85 * lm)
    vert = ridged(np.stack([p[:, 0] / 0.0016, y / 0.012, z / 0.02], 1), 2, seed + 5)
    l.h -= 0.00014 * lm * np.clip(vert - 0.5, 0, 1) * 2
    l.scale(1 - 0.16 * lm * np.clip(vert - 0.55, 0, 1) * 2)
    l.r += (0.36 - l.r) * lm * 0.8
    gap = np.exp(-(((y - f.mouth[1] + 0.0008) / 0.0011) ** 2)) * smoothstep(f.corner[0] + 0.002, f.corner[0] - 0.003, x) * front * (masks["lips"] > 0.05)
    l.scale(1 - 0.62 * gap)
    # eye lids: dark lash line, moist rim
    rim = np.abs(np.linalg.norm(p - e * np.array([1, 1, 1]) * np.where(p[:, [0]] < 0, [-1, 1, 1], [1, 1, 1]), axis=1) - 0.0170)
    _ = rim
    lid = masks.get("lash", np.zeros(n))
    l.tint((0.035, 0.024, 0.018), 0.88 * lid)
    l.tint((0.05, 0.03, 0.03), make_up * 0.5 * np.exp(-((np.hypot((x - ex) / 0.018, (y - ey - 0.006) / 0.006)) ** 2)) * front)
    if freckles:
        g1, _g2, gid = worley(p / 0.0042, seed + 8)
        fr = smoothstep(0.30, 0.16, g1) * (gid > 0.45) * np.clip(masks["cheek"] + masks["nose"] + 0.25, 0, 1) * front
        l.tint(tone * np.array([0.62, 0.45, 0.36]), freckles * fr)
    # a few moles
    m1, _m2, mid = worley(p / 0.030, seed + 9)
    mole = smoothstep(0.050, 0.030, m1) * (mid > 0.72)
    l.tint(tone * np.array([0.36, 0.25, 0.20]), 0.8 * mole)
    l.h += 0.0004 * mole
    hc = np.asarray(hair_color)
    bc = hc if brow_color is None else np.asarray(brow_color)
    # eyebrows: strokes that lean outwards
    by = f.brow[1]
    pts = np.array([(0.0105, by - 0.0030), (0.020, by + 0.0015), (0.034, by + 0.0040), (0.046, by + 0.0020), (0.0575, by - 0.0055)]) * np.array([ex / 0.0293, 1])
    d, a = segments_distance(np.stack([x, y], 1), pts)
    ln = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    t = a / ln
    thick = np.interp(t, [0, 0.12, 0.55, 1.0], [0.0036, 0.0047, 0.0040, 0.0012]) * (0.75 + 0.35 * brow)
    st = strands(p, x * 0.8 + y * 0.6, y * 0.8 - x * 0.6, 0.00075, 0.006, seed + 11)
    b = smoothstep(1.25, 0.55, d / thick + 0.45 * st) * front * smoothstep(-0.01, 0.05, t) * brow
    b = np.clip(b * (0.75 + 0.7 * st), 0, 1)
    l.tint(bc * 0.85, 0.9 * b)
    l.h += 0.00025 * b * (1 + st)
    l.r += 0.15 * b
    dots = np.clip(1 - worley(p / 0.00115, seed + 13)[0] * 2.3, 0, 1)
    if stubble and beard is None:
        bm = smoothstep(-0.004, 0.010, beard_mask(p, f, BEARD) + 0.004 * fbm(p / 0.006, 3, seed=seed + 12))
        l.tint(tone * np.array([0.66, 0.66, 0.70]), 0.40 * stubble * bm)
        l.tint(hc * 0.8, stubble * bm * dots * 0.75)
        l.r += 0.08 * bm
    if beard is not None:
        bm0 = beard_mask(p, f, beard.get("shape", BEARD))
        flow = y + 0.35 * x
        st = strands(p, flow, p[:, 0] * 0.9 + z * 0.9, 0.0019, 0.022, seed + 14)
        bm = smoothstep(-0.0035, 0.0045, bm0 + 0.0045 * st)
        grey = np.clip(beard.get("grey", 0.0) + 0.6 * beard.get("grey", 0.0) * fbm(p / 0.018, 2, seed=seed + 15) * 2, 0, 1)
        col = mix(np.tile(np.asarray(beard.get("color", hc)), (n, 1)), np.array([0.46, 0.44, 0.41]), grey)
        l.tint(tone * 0.6, 0.5 * smoothstep(-0.010, 0.0, bm0))
        l.c = mix(l.c, col * (0.85 + 0.75 * st[:, None]), bm).astype(np.float32)
        l.h += bm * 0.0016 * st
        l.r += (0.62 - l.r) * bm
        l.ao *= 1 - 0.35 * bm * smoothstep(0.1, -0.5, st)
    if hair is not None:
        hm0 = hair_mask(p, f, HAIR[hair["style"]])
        if hair["style"] == "tied":
            flow = -z + 0.3 * y
            across = np.hypot(p[:, 0], y - e[1] - 0.02) * np.arctan2(y - e[1] + 0.03, np.abs(p[:, 0]) + 1e-4) * 1.0
        else:
            flow = y * 0.9 - 0.5 * z
            across = np.arctan2(p[:, 0], z - f.head[2]) * 0.085
        st = strands(p, flow, across, hair.get("width", 0.0021), 0.034, seed + 16)
        hm = smoothstep(-0.004, 0.006, hm0 + 0.006 * st + 0.003 * fbm(p / 0.008, 2, seed=seed + 17))
        grey = np.clip(hair.get("grey", 0.0) * (1 + 1.2 * st), 0, 1)
        col = mix(np.tile(hc, (n, 1)), np.array([0.44, 0.42, 0.40]), grey)
        l.c = mix(l.c, col * np.clip(0.80 + 0.85 * st[:, None], 0.15, 2.2), hm).astype(np.float32)
        l.h += hm * 0.0015 * st
        l.r += (0.50 - l.r) * hm
        l.ao *= 1 - 0.40 * hm * smoothstep(0.1, -0.5, st)
    return l


def hand_skin(q, tone, red, joints, seed=61, grime=0.3, hair=0.0):
    l = Layers(len(q.p), tone, 0.55)
    p = q.p * np.array([1.0, 1, 1])
    blotch = fbm(p / 0.012, 4, seed=seed)
    f1, f2, _c = worley(p / 0.0016, seed + 1)
    cell = np.clip((f2 - f1) * 1.7, 0, 1)
    l.h += 0.00006 * cell
    l.scale(0.95 + 0.06 * cell + 0.06 * blotch)
    for a in joints:
        r = np.linalg.norm(p - a, axis=1)
        k = np.exp(-((r / 0.0095) ** 2))
        l.tint(red, 0.30 * k)
        ln = np.abs(np.sin(r / 0.0016 * np.pi)) * k
        l.scale(1 - 0.12 * ln)
        l.h -= 0.00010 * ln
    dirt(l, p, np.full(len(p), grime), color=(0.30, 0.225, 0.165), scale=0.014, seed=seed + 2)
    return l
