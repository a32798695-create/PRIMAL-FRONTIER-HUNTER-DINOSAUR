"""Geometry and textures of the gloved hand (left side). Used by fp_arms.py."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from fp_arms import BODY, CUFF_RECT, GLOVE_CUFF, HAND_RECT, METAL_RECT, STRAP_RECT, triangulate, write_maps
from lib import hand, mh, texlib
from lib.paint import Layers, dirt, fbm, leather, mix, perlin, ridged, seam, segments_distance, smoothstep, worley

ZONES = {"glove": 0, "hem": 1, "skin": 2, "strap": 3, "metal": 4}
SIZE = 2048


def finger_axes(j, back, palm_point):
    """Hinge frame of each finger: dorsal direction per bone (perpendicular to it)."""
    out = {}
    wrist = j["hand.L"][0]
    for fn in mh.FINGERS:
        tip = j[f"{fn}_03.L"][1]
        knee = j[f"{fn}_02.L"][1] if fn == "thumb" else j[f"{fn}_01.L"][1]
        hinge = np.cross(tip - wrist, knee - wrist)
        hinge /= np.linalg.norm(hinge)
        if fn != "thumb":
            # fingers bend in planes that stand on the palm
            d = j[f"{fn}_03.L"][1] - j[f"{fn}_01.L"][0]
            d /= np.linalg.norm(d)
            h2 = np.cross(d, back)
            h2 /= np.linalg.norm(h2)
            hinge = h2 if hinge @ h2 > 0 else h2
        for k in (1, 2, 3):
            a, b = j[f"{fn}_0{k}.L"]
            d = (b - a) / np.linalg.norm(b - a)
            z = np.cross(hinge, d)
            z /= np.linalg.norm(z)
            if (a + z * 0.02 - palm_point) @ (a - z * 0.02 - palm_point) is None:
                pass
            if np.linalg.norm(a + z * 0.02 - palm_point) < np.linalg.norm(a - z * 0.02 - palm_point):
                z = -z
            out[f"{fn}_0{k}.L"] = z
    return out


def build():
    verts = mh.body(BODY)
    gl, sk, info = hand.build(verts, uv_rect=HAND_RECT, cuff=GLOVE_CUFF, cuff_rect=CUFF_RECT, hem_uv=0.0055)
    j, up, back, side = info["joints"], info["up_arm"], info["back"], info["side"]
    w, names = mh.weights()
    _strap(gl, verts, j["hand.L"][0], up, back, side, w)
    palm_point = (j["hand.L"][0] + j["middle_01.L"][0]) * 0.5 - back * 0.045
    info["axes"] = finger_axes(j, back, palm_point)
    gl.merge(sk)
    info["zone"] = np.array([ZONES[z] for z in gl.zone])
    return gl, info


def _strap(part, verts, wrist, up, back, side, w):
    """Leather strap around the wrist with a small brass buckle on the back of the hand."""
    b = mh.base()
    f = b["faces"][b["groups"] == "body"]
    tree = BVHTree.FromPolygons([tuple(v) for v in verts], [tuple(int(i) for i in q) for q in f])
    n = 30
    centre = wrist + up * 0.012
    prof = [(-0.0105, 0.0006), (-0.0098, 0.0024), (0.0098, 0.0024), (0.0105, 0.0006)]
    ring = []
    radii = []
    for k in range(n):
        a = k / n * 2 * np.pi
        d = np.cos(a) * back + np.sin(a) * side
        rr = []
        for along, _h in prof:
            hit = tree.ray_cast(Vector(centre + up * along), Vector(d), 0.09)
            rr.append(hit[3] if hit[0] is not None else 0.028)
        radii.append(rr)
    radii = np.array(radii)
    from scipy.ndimage import gaussian_filter1d

    radii = gaussian_filter1d(radii, 1.0, axis=0, mode="wrap")
    for k in range(n):
        a = k / n * 2 * np.pi
        d = np.cos(a) * back + np.sin(a) * side
        ids = []
        for (along, h), r in zip(prof, radii[k]):
            p = centre + up * along + d * (r + 0.0016 + h)
            i = int(np.argmin(((verts[:13380] - p) ** 2).sum(1)))
            ids.append(part.add_vert(p, w[i]))
        ring.append(ids)
    u0, v0, u1, v1 = STRAP_RECT
    vv = np.array([0.0, 0.1, 0.9, 1.0]) * (v1 - v0) + v0
    for k in range(n):
        k2 = (k + 1) % n
        ua, ub = u0 + (u1 - u0) * ((k / n + 0.5) % 1.0), u0 + (u1 - u0) * ((k / n + 0.5) % 1.0 + 1.0 / n)
        for m in range(3):
            part.add_face([ring[k][m + 1], ring[k2][m + 1], ring[k2][m], ring[k][m]], [(ua, vv[m + 1]), (ub, vv[m + 1]), (ub, vv[m]), (ua, vv[m])], "strap")
    # buckle: rounded rectangle swept with a hexagonal bar
    top = centre + back * (radii[0].mean() + 0.0016 + 0.0036)
    i = int(np.argmin(((verts[:13380] - top) ** 2).sum(1)))
    path = []
    hx, hy, cr, seg = 0.0125, 0.0100, 0.0045, 4
    for cx, cy, s in ((hx - cr, hy - cr, 0), (-(hx - cr), hy - cr, 1), (-(hx - cr), -(hy - cr), 2), (hx - cr, -(hy - cr), 3)):
        for q in range(seg):
            a = (s + q / (seg - 1)) * np.pi / 2
            path.append((cx + cr * np.cos(a), cy + cr * np.sin(a), np.cos(a), np.sin(a)))
    u0, v0, u1, v1 = METAL_RECT
    rings = []
    bar = 6
    for x, y, nx, ny in path:
        ids = []
        for q in range(bar):
            a = q / bar * 2 * np.pi
            off = np.cos(a) * 0.0016
            p = top + side * (x + nx * off) + up * (y + ny * off) + back * (np.sin(a) * 0.0013 - 1.9 * (x * x) * 1.0 / 0.06)
            ids.append(part.add_vert(p, w[i]))
        rings.append(ids)
    m = len(path)
    for a in range(m):
        b2 = (a + 1) % m
        for q in range(bar):
            q2 = (q + 1) % bar
            uu = [u0 + (u1 - u0) * a / m, u0 + (u1 - u0) * (a + 1) / m]
            vq = [v0 + (v1 - v0) * q / bar, v0 + (v1 - v0) * (q + 1) / bar]
            part.add_face([rings[a][q2], rings[b2][q2], rings[b2][q], rings[a][q]], [(uu[0], vq[1]), (uu[1], vq[1]), (uu[1], vq[0]), (uu[0], vq[0])], "metal")
    # prong
    ids = []
    for y in (-hy, hy * 0.96):
        for q in range(5):
            a = q / 5 * 2 * np.pi
            p = top + side * (np.cos(a) * 0.0011) + up * y + back * (np.sin(a) * 0.0010 + 0.0012)
            ids.append(part.add_vert(p, w[i]))
    for q in range(5):
        q2 = (q + 1) % 5
        part.add_face([ids[q], ids[q2], ids[5 + q2], ids[5 + q]], [(u0, v0), (u0 + 0.01, v0), (u0 + 0.01, v1), (u0, v1)], "metal")


def level_distance(sheet, field, level, tri_pos):
    """Approximate distance in metres to the line where a smooth per-texel field crosses a level."""
    dx, dy = sheet.frames(tri_pos)
    lx, ly = np.linalg.norm(dx, axis=1)[sheet.t], np.linalg.norm(dy, axis=1)[sheet.t]
    im = texlib.pad(sheet.image(field)[..., None], sheet.mask, 8)[..., 0]
    gx = ((np.roll(im, -3, 1) - np.roll(im, 3, 1)) / 6)[sheet.mask] / np.maximum(lx, 1e-7)
    gy = ((np.roll(im, -3, 0) - np.roll(im, 3, 0)) / 6)[sheet.mask] / np.maximum(ly, 1e-7)
    return np.abs(field - level) / np.maximum(np.sqrt(gx**2 + gy**2), 1.0)


def paint():
    part, info = build()
    verts = np.array(part.v)
    tri, src, (uv,) = triangulate(part.f, part.uv)
    sheet = texlib.Sheet(uv, SIZE)
    zone = info["zone"][src][sheet.t]
    pos = sheet.sample(verts[tri])
    j, up, back, side = info["joints"], info["up_arm"], info["back"], info["side"]
    wrist = j["hand.L"][0]
    fn = np.cross(verts[tri][:, 1] - verts[tri][:, 0], verts[tri][:, 2] - verts[tri][:, 0])
    vn = np.zeros_like(verts)
    for k in range(3):
        np.add.at(vn, tri[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    nrm = sheet.sample(vn[tri])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    fwd = -up
    hx, hy, hz = (pos - wrist) @ side, (pos - wrist) @ fwd, (pos - wrist) @ back
    nb = nrm @ back
    p64 = pos.astype(np.float64)
    n = len(pos)

    w, names = mh.weights()
    ix = {m: i for i, m in enumerate(names)}
    pw = np.array(part.w)
    fw = np.stack([pw[:, [ix[f"{f}_0{k}.L"] for k in (1, 2, 3)]].sum(1) for f in mh.FINGERS], 1)
    finger_w = sheet.sample(fw[tri])
    finger = np.argmax(finger_w, 1)
    on_finger = finger_w.max(1)
    t = np.zeros(n)
    arc = np.zeros(n)
    joint_arc = np.zeros((n, 2))
    nd = np.zeros(n)
    lat = np.zeros(n)
    for fi, f in enumerate(mh.FINGERS):
        m = finger == fi
        tt, _d, aa, ax = hand.finger_coords(pos[m], j, f)
        t[m], arc[m] = tt, aa
        pts = [j[f"{f}_0{k}.L"][0] for k in (1, 2, 3)] + [j[f"{f}_03.L"][1]]
        ln = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        joint_arc[m] = (ln[0], ln[0] + ln[1])
        z = np.stack([info["axes"][f"{f}_0{k}.L"] for k in (1, 2, 3)])
        zz = z[np.clip(tt.astype(int), 0, 2)]
        nd[m] = (nrm[m] * zz).sum(1)
        q = np.clip(tt, 0, 3)
        kk = np.clip(q.astype(int), 0, 2)
        P = np.array(pts)
        on = P[kk] + (P[kk + 1] - P[kk]) * (q - kk)[:, None]
        lat[m] = ((pos[m] - on) * np.cross(ax, zz)).sum(1)

    l = Layers(n, (0.5, 0.5, 0.5), 0.7)
    _paint_glove(l, zone, sheet, verts[tri], p64, hx, hy, hz, nb, t, arc, joint_arc, nd, on_finger, finger, j, up, side, back, wrist)
    _paint_skin(l, zone, p64, t, arc, joint_arc, nd, lat, finger)
    _paint_strap(l, zone, sheet, uv, p64)
    _paint_metal(l, zone, p64)
    normal = sheet.normal_from_height(l.h, verts[tri])
    write_maps("fp_hand", sheet, l, normal)
    print("hand painted", n)


def _apply(l, m, s):
    l.c[m], l.h[m], l.r[m], l.m[m], l.ao[m] = s.c, s.h, s.r, s.m, s.ao


def _paint_glove(l, zone, sheet, tp, p64, hx, hy, hz, nb, t, arc, ja, nd, on_finger, finger, j, up, side, back, wrist):
    m = (zone == 0) | (zone == 1)
    g = Layers(m.sum(), (0.385, 0.255, 0.160), 0.56)
    p = p64[m]
    dorsal = np.where(on_finger[m] > 0.5, nd[m], nb[m])
    palm = smoothstep(-0.05, -0.35, dorsal)
    leather(g, p, scale=0.00115, depth=0.00011, seed=3)
    # palm side: softer, paler suede reinforcement
    suede = 0.5 + 0.5 * fbm(p / 0.0006, 3, seed=40)
    g.c = mix(g.c, np.array([0.47, 0.345, 0.230]) * (0.78 + 0.34 * suede[:, None]), palm).astype(np.float32)
    g.h += palm * 0.00006 * (suede - 0.5)
    g.r += palm * 0.24
    # seam between back and palm
    f = np.where(on_finger > 0.5, nd, nb).astype(np.float32)
    d = level_distance(sheet, f, -0.2, tp)[m]
    along = np.where(on_finger[m] > 0.5, arc[m], hy[m])
    fade = smoothstep(0.03, 0.055, hy[m] + 0.045)
    seam(g, d, along, mask=fade * (np.abs(f[m] + 0.2) < 0.5), width=0.0012, depth=0.0005, offset=0.0021, thread=(0.60, 0.48, 0.31), double=True)
    # three darts on the back of the hand
    heads = [j[f"{q}_01.L"][0] for q in ("index", "middle", "ring", "pinky")]
    flat = p - ((p - wrist) @ back)[:, None] * back
    dors = smoothstep(0.15, 0.45, nb[m])
    for a, b, off in ((0, 1, 0.011), (1, 2, 0.0), (2, 3, -0.011)):
        mid = (heads[a] + heads[b]) / 2 - up * 0.004
        start = mid - up * -0.006
        end = wrist - up * 0.030 + side * off
        poly = [start, (start * 0.45 + end * 0.55) + side * off * 0.25, end]
        poly = [q - ((q - wrist) @ back) * back for q in poly]
        dd, aa = segments_distance(flat, poly)
        seam(g, dd, aa, mask=dors, width=0.0016, depth=0.0004, double=True, offset=0.0017, pitch=0.0034, length=0.0023, thread=(0.60, 0.48, 0.31))
        g.h += dors * 0.0006 * np.exp(-((dd / 0.0042) ** 2))
    # padded knuckle roll
    hmid = np.mean(heads, 0)
    kd = np.zeros(len(p))
    for h in heads:
        r = np.linalg.norm(flat - (h - ((h - wrist) @ back) * back), axis=1)
        kd = np.maximum(kd, np.exp(-((r / 0.0095) ** 2)))
    g.h += 0.0016 * kd * dors
    g.tint((0.46, 0.33, 0.215), 0.55 * kd * dors * (0.5 + 0.8 * np.clip(fbm(p / 0.004, 3, seed=9) + 0.35, 0, 1)))
    g.r -= 0.10 * kd * dors
    _ = hmid
    # bending creases across fingers and at the wrist
    cr = ridged(np.stack([hx[m] / 0.020, hy[m] / 0.0052, hz[m] / 0.02], 1), 3, seed=14)
    near = np.exp(-(((hy[m] - 0.082) / 0.012) ** 2)) + np.exp(-(((hy[m] + 0.004) / 0.018) ** 2)) + 0.45 * (on_finger[m] > 0.5)
    c = np.clip(cr - 0.60, 0, 1) * 2.2 * np.clip(near, 0, 1)
    g.h -= 0.00042 * c
    g.scale(1 - 0.30 * c)
    g.ao *= 1 - 0.35 * c
    # worn, oily and dusty places
    wear = np.clip(fbm(p / 0.010, 5, seed=17) * 1.8 + 0.12, 0, 1)
    g.tint((0.50, 0.37, 0.25), 0.30 * wear * (1 - palm))
    oil = np.clip(fbm(p / 0.016, 4, seed=19) * 2.0 - 0.15, 0, 1)
    g.scale(1 - 0.30 * oil)
    g.r -= 0.12 * oil
    dirt(g, p, 0.30 + 0.25 * palm, color=(0.33, 0.27, 0.19), scale=0.018, seed=25)
    hem = (zone == 1)[m]
    g.c[hem] = np.array([0.20, 0.135, 0.085]) * (0.85 + 0.3 * suede[hem, None])
    g.r[hem] = 0.8
    g.ao[hem] *= 0.8
    # stitched edge just before each finger opening
    ends = np.array([hand.CUTS[q] for q in mh.FINGERS])[finger[m]]
    seg_end = np.where(ends > 1.0, ja[m][:, 0] + (ends - 1.0) * (ja[m][:, 1] - ja[m][:, 0]), ends * ja[m][:, 0])
    de = np.abs(arc[m] - (seg_end - 0.0030))
    around = np.arctan2(nd[m], 0.5) * 0.02 + hx[m] + hz[m]
    seam(g, de, around, mask=((on_finger[m] > 0.55) & ~hem).astype(np.float32), width=0.0007, depth=0.00012, double=False, pitch=0.0030, length=0.0021,
         thread=(0.60, 0.48, 0.31), thick=0.00045)
    shade = np.exp(-((de / 0.006) ** 2))
    _ = shade
    _apply(l, m, g)


def _paint_skin(l, zone, p64, t, arc, ja, nd, lat, finger):
    m = zone == 2
    s = Layers(m.sum(), (0.735, 0.545, 0.440), 0.50)
    p = p64[m]
    d = smoothstep(-0.15, 0.55, nd[m])
    palmar = 1 - d
    s.tint((0.80, 0.585, 0.485), 0.65 * palmar)
    # blood and sun
    blotch = fbm(p / 0.007, 4, seed=51)
    s.c *= 1 + np.stack([0.05 * blotch, 0.13 * blotch, 0.15 * blotch], 1).astype(np.float32)
    f1, f2, _c = worley(p / 0.00075, 52)
    cell = np.clip((f2 - f1) * 1.8, 0, 1)
    s.h += 0.000030 * cell * (0.4 + 0.6 * d)
    s.scale(0.95 + 0.07 * cell)
    ridg = np.sin((arc[m] + 0.0025 * fbm(p / 0.004, 2, seed=53) + np.abs(lat[m]) * 0.9) / 0.00048 * 2 * np.pi)
    tip = smoothstep(2.1, 2.5, t[m]) * palmar
    s.h += 0.000018 * ridg * tip
    for k in (0, 1):
        da = arc[m] - ja[m][:, k]
        win = np.exp(-((da / 0.0052) ** 2))
        warp = 0.0006 * fbm(p / 0.0016, 2, seed=54 + k) + 0.10 * np.abs(lat[m])
        lines = np.zeros(len(p))
        for q in range(-3, 4):
            c = q * 0.00145
            lines = np.maximum(lines, np.exp(-(((da + warp * np.sign(c + 1e-9) - c) / 0.00030) ** 2)) * (1 - 0.11 * abs(q)))
        s.h += d * win * (0.00030 * (1 - (da / 0.0052) ** 2).clip(0, 1) - 0.00024 * lines)
        s.scale(1 - 0.30 * d * win * lines)
        s.c *= 1 - (d * win)[:, None] * np.array([0.03, 0.17, 0.19], dtype=np.float32)
        s.ao *= 1 - 0.25 * d * win * lines
        cr = np.maximum(np.exp(-(((da - 0.0004) / 0.00042) ** 2)), 0.7 * np.exp(-(((da + 0.0015) / 0.00036) ** 2)))
        s.h -= palmar * 0.00032 * cr
        s.c *= 1 - (palmar * cr)[:, None] * np.array([0.10, 0.27, 0.28], dtype=np.float32)
        s.ao *= 1 - 0.3 * palmar * cr
    # fine lengthwise and crossing lines between the joints
    fine = ridged(np.stack([arc[m] / 0.0016, lat[m] / 0.0042, nd[m] * 0.6], 1), 2, seed=57)
    s.h -= d * 0.00005 * np.clip(fine - 0.5, 0, 1) * 2
    # finger tips are pinker
    s.c *= 1 - (smoothstep(2.15, 2.9, t[m]) * 0.9)[:, None] * np.array([-0.02, 0.10, 0.09], dtype=np.float32)
    # nails
    half = np.array([0.0070, 0.0058, 0.0060, 0.0056, 0.0047])[finger[m]]
    x = np.abs(lat[m]) / half
    tn = t[m]
    nail = smoothstep(1.02, 0.94, x) * smoothstep(2.36, 2.42, tn) * (nd[m] > 0.25)
    s.tint((0.80, 0.585, 0.520), nail)
    s.r += (0.30 - s.r) * nail
    lunula = nail * smoothstep(2.53, 2.46, tn + 0.05 * x**2)
    s.tint((0.87, 0.74, 0.68), 0.6 * lunula)
    free = nail * smoothstep(2.90, 2.94, tn - 0.05 * x**2)
    s.tint((0.84, 0.78, 0.68), 0.8 * free)
    s.h += nail * 0.000012 * np.sin(lat[m] / 0.00055 * 2 * np.pi)
    border = np.exp(-(((x - 1.0) / 0.07) ** 2)) * smoothstep(2.34, 2.42, tn) * (nd[m] > 0.2)
    s.scale(1 - 0.25 * border)
    s.ao *= 1 - 0.3 * border
    # work dirt in the creases and under the nails
    grime = np.clip(fbm(p / 0.005, 4, seed=60) * 1.6 + 0.1, 0, 1)
    s.tint((0.36, 0.27, 0.20), 0.20 * grime + 0.35 * border * grime)
    s.r += 0.05 * fbm(p / 0.003, 3, seed=61) + 0.06 * d
    # shade where the finger leaves the glove
    ends = np.array([hand.CUTS[q] for q in mh.FINGERS])[finger[m]]
    near = np.exp(-(((tn - ends) / 0.10) ** 2))
    s.ao *= 1 - 0.55 * near
    s.scale(1 - 0.30 * near)
    _apply(l, m, s)


def _paint_strap(l, zone, sheet, uv, p64):
    m = zone == 3
    s = Layers(m.sum(), (0.29, 0.185, 0.115), 0.50)
    p = p64[m]
    leather(s, p, scale=0.0012, depth=0.00008, seed=71)
    u0, v0, u1, v1 = STRAP_RECT
    u = (sheet.sample(uv[..., 0])[m] - u0) / (u1 - u0)
    v = (sheet.sample(uv[..., 1])[m] - v0) / (v1 - v0)
    across = (v - 0.5) * 0.021
    around = u * 0.20
    for c in (-0.0078, 0.0078):
        seam(s, np.abs(across - c), around, width=0.0008, depth=0.00018, double=False, pitch=0.0034, length=0.0024, thread=(0.62, 0.50, 0.33))
    edge = smoothstep(0.0082, 0.0100, np.abs(across))
    s.tint((0.13, 0.085, 0.055), 0.8 * edge)
    for k in range(-3, 4):
        r = np.sqrt((around - 0.10 - 0.016 - k * 0.0065) ** 2 + across**2)
        s.scale(1 - 0.8 * smoothstep(0.0011, 0.0008, r))
        s.h -= 0.0008 * smoothstep(0.0012, 0.0009, r)
    wear = np.clip(fbm(p / 0.006, 4, seed=73) * 2, 0, 1)
    s.tint((0.42, 0.29, 0.185), 0.35 * wear)
    _apply(l, m, s)


def _paint_metal(l, zone, p64):
    m = zone == 4
    s = Layers(m.sum(), (0.66, 0.50, 0.27), 0.34)
    p = p64[m]
    s.m[:] = 1.0
    tarnish = np.clip(fbm(p / 0.0022, 4, seed=81) * 1.8 + 0.25, 0, 1)
    s.tint((0.30, 0.22, 0.13), 0.55 * tarnish)
    s.r += 0.28 * tarnish
    s.h += 0.00002 * perlin(p / 0.0006, 82)
    _apply(l, m, s)
