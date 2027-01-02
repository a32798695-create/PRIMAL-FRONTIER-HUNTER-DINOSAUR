"""First-person arms of the hunter: half-finger leather gloves, canvas jacket sleeves, finger rig and poses.

Steps (each can run alone):  python3 tools/humans/fp_arms.py sim paint export preview
Output: assets/models/humans/fp_arms.glb, assets/textures/humans/fp_hand_*.webp, fp_sleeve_*.webp
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(f"{HERE}/../..")
sys.path.insert(0, HERE)
from lib import cloth, hand, mh, texlib  # noqa: E402
from lib.paint import *  # noqa: E402,F403

CACHE = f"{HERE}/cache"
TEX = f"{ROOT}/assets/textures/humans"
MODEL = f"{ROOT}/assets/models/humans"
BODY = {
    "macrodetails/caucasian-male-young": 1.0,
    "macrodetails/universal-male-young-averagemuscle-averageweight": 0.45,
    "macrodetails/universal-male-young-maxmuscle-averageweight": 0.55,
}
HAND_RECT = (0.035, 0.185, 0.83, 0.98)
CUFF_RECT = (0.01, 0.012, 0.60, 0.13)
STRAP_RECT = (0.62, 0.012, 0.99, 0.075)
METAL_RECT = (0.62, 0.09, 0.80, 0.14)
NR, NT = 200, 116           # simulated sleeve grid
SLEEVE_END = 0.030          # the jacket cuff ends this far above the wrist
GLOVE_CUFF = 0.070
LOW_COLS = 24


def smooth_wrap(a, sr, st):
    from scipy.ndimage import gaussian_filter

    return gaussian_filter(a, (sr, st), mode=("nearest", "wrap"))


def sleeve_frame(j):
    s, e, w = j["upperarm.L"][0], j["forearm.L"][0], j["hand.L"][0]
    up = (e - w) / np.linalg.norm(e - w)
    path, t = cloth.smooth_path([s + (e - s) * 0.10, e, w + up * SLEEVE_END], NR, 0.03)
    x, y = cloth.frames(t, (0, 1, 0))
    return path, t, x, y


def step_sim():
    os.makedirs(CACHE, exist_ok=True)
    import bpy  # noqa: F401
    from lib import preview

    preview.reset()
    v = mh.body(BODY)
    b = mh.base()
    f = b["faces"][b["groups"] == "body"]
    j = mh.joints(v)
    path, t, x, y = sleeve_frame(j)
    r, th = cloth.wrap(v, f, path, x, y, NT)
    u = np.linspace(0, 1, NR)
    loose = np.interp(u, [0, 0.2, 0.45, 0.6, 0.85, 0.925, 1.0], [0.014, 0.016, 0.019, 0.019, 0.015, 0.0085, 0.0085])
    rr = smooth_wrap(np.minimum(r, 0.085), 6, 5) + loose[:, None]
    radial = np.cos(th)[None, :, None] * x[:, None] + np.sin(th)[None, :, None] * y[:, None]
    p = path[:, None] + rr[..., None] * radial
    rng = np.random.default_rng(3)
    n = smooth_wrap(rng.normal(size=(NR, NT)), 7, 9)
    n /= np.abs(n).max()
    phase = smooth_wrap(rng.normal(size=(NR, NT)), 22, 16)
    phase /= np.abs(phase).max()
    length = 0.52
    fold = np.sin(2 * np.pi * (u[:, None] * length / 0.032 + 1.6 * phase + 0.5 * np.sin(th)[None]))
    amp = np.interp(u, [0, 0.05, 0.25, 0.42, 0.6, 0.9, 0.925, 1.0], [0, 0.2, 0.6, 1.1, 0.7, 1.1, 0, 0])[:, None] * (0.6 + 0.8 * n)
    start = p + 0.0018 * (n * 0.6 + fold * amp * 1.7)[..., None] * radial
    stretch = np.vstack([path[:1], path[0] + np.cumsum(np.diff(path, axis=0) * 1.42, 0)])
    rest = stretch[:, None] + (rr * 1.05)[..., None] * radial
    pin = np.zeros((NR, NT))
    pin[:3] = 1
    pin[u > 0.925] = 1
    q = cloth.simulate("sleeve", start.reshape(-1, 3), rest.reshape(-1, 3), cloth.grid_faces(NR, NT), v, f, pin.ravel(), frames_n=40,
                       bending=0.3, tension=28.0, gravity=(0, -1.0, 0))
    np.savez_compressed(f"{CACHE}/fp_sleeve.npz", q=q.reshape(NR, NT, 3), smooth=p, path=path, t=t, x=x, y=y, u=u, th=th)
    print("sleeve simulated")


def low_rows():
    """Row parameters of the game mesh, denser at elbow and cuff."""
    return np.concatenate([np.linspace(0, 0.34, 9)[:-1], np.linspace(0.34, 0.60, 13)[:-1], np.linspace(0.60, 0.925, 14)[:-1], [0.925, 0.932, 1.0]])


def grid_sample(g, u, th):
    """Bilinear lookup in a (NR, NT, C) grid; th in radians, periodic."""
    a = np.clip(np.asarray(u) * (NR - 1), 0, NR - 1.001)
    b = np.mod(np.asarray(th) / (2 * np.pi), 1.0) * NT
    i, k = a.astype(int), b.astype(int) % NT
    fa, fb = (a - i)[..., None], (b - np.floor(b))[..., None]
    k2 = (k + 1) % NT
    return (g[i, k] * (1 - fb) + g[i, k2] * fb) * (1 - fa) + (g[i + 1, k] * (1 - fb) + g[i + 1, k2] * fb) * fa


def sleeve_mesh():
    """Game mesh of the left sleeve: verts, quads, corner uv, param (u, theta) per vertex."""
    d = np.load(f"{CACHE}/fp_sleeve.npz")
    q = d["q"]
    mid = np.stack([smooth_wrap(q[..., k], 1.6, 1.6) for k in range(3)], -1)
    us = low_rows()
    cols = LOW_COLS
    ths = np.arange(cols + 1) / cols * 2 * np.pi
    seam_at = np.pi  # underside
    U, TH = np.meshgrid(us, ths + seam_at, indexing="ij")
    v = grid_sample(mid, U, TH)
    bump = np.where(us >= 0.925, 0.0012, 0.0)
    rad = np.cos(TH)[..., None] * grid_sample(np.repeat(d["x"][:, None], NT, 1), U, TH) + np.sin(TH)[..., None] * grid_sample(np.repeat(d["y"][:, None], NT, 1), U, TH)
    v = v + rad * bump[:, None, None]
    rows = len(us)
    uv = np.stack([np.broadcast_to(ths / (2 * np.pi), (rows, cols + 1)), np.broadcast_to(1 - us[:, None], (rows, cols + 1))], -1)
    uv = np.stack([0.012 + uv[..., 0] * 0.976, 0.02 + uv[..., 1] * 0.968], -1)
    faces, cuv = [], []
    idx = np.arange(rows * (cols + 1)).reshape(rows, cols + 1)
    idx[:, cols] = idx[:, 0]  # weld the seam, UVs stay separate
    for i in range(rows - 1):
        for k in range(cols):
            faces.append((idx[i, k], idx[i, k + 1], idx[i + 1, k + 1], idx[i + 1, k]))
            cuv.append([tuple(uv[i, k]), tuple(uv[i, k + 1]), tuple(uv[i + 1, k + 1]), tuple(uv[i + 1, k])])
    # inner side of the cuff opening
    base = rows * (cols + 1)
    inner = v[-1] - rad[-1] * 0.0022 + d["t"][-1] * 0.0004
    deep = grid_sample(mid, np.full(cols + 1, 0.955), TH[-1]) - rad[-1] * 0.0035
    verts = np.vstack([v.reshape(-1, 3), inner, deep])
    a0, b0 = np.arange(cols + 1) + base, np.arange(cols + 1) + base + cols + 1
    a0[cols], b0[cols] = a0[0], b0[0]
    for k in range(cols):
        lo = 0.02
        faces.append((idx[-1, k], idx[-1, k + 1], a0[k + 1], a0[k]))
        uu = [uv[-1, k, 0], uv[-1, k + 1, 0]]
        cuv.append([(uu[0], lo), (uu[1], lo), (uu[1], lo - 0.006), (uu[0], lo - 0.006)])
        faces.append((a0[k], a0[k + 1], b0[k + 1], b0[k]))
        cuv.append([(uu[0], lo - 0.006), (uu[1], lo - 0.006), (uu[1], lo - 0.016), (uu[0], lo - 0.016)])
    param = np.concatenate([U.ravel(), np.ones(2 * (cols + 1))])
    return verts, faces, cuv, param, d


def triangulate(faces, *corner):
    """Quads -> triangles; returns triangle vertex ids and per corner arrays."""
    tri, outs = [], [[] for _ in corner]
    src = []
    for fi, q in enumerate(faces):
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            tri.append((q[a], q[b], q[c]))
            src.append(fi)
            for o, arr in zip(outs, corner):
                o.append((arr[fi][a], arr[fi][b], arr[fi][c]))
    return np.array(tri), np.array(src), [np.array(o) for o in outs]


def vertex_frame(verts, tri, uv):
    """Smooth vertex normals and (per corner) tangents like the importer builds them."""
    p = verts[tri]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n = np.zeros_like(verts)
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    det = np.where(np.abs(det) < 1e-14, 1e-14, det)
    tan = ((p[:, 1] - p[:, 0]) * d2[:, 1:2] - (p[:, 2] - p[:, 0]) * d1[:, 1:2]) / det[:, None]
    key = {}
    acc = []
    ids = np.zeros(tri.shape, dtype=int)
    for t in range(len(tri)):
        for k in range(3):
            kk = (tri[t, k], round(uv[t, k, 0], 5), round(uv[t, k, 1], 5))
            i = key.setdefault(kk, len(acc))
            if i == len(acc):
                acc.append(np.zeros(3))
            acc[i] += tan[t] / max(np.linalg.norm(tan[t]), 1e-12)
            ids[t, k] = i
    acc = np.array(acc)
    nt = n[tri]
    tt = acc[ids]
    tt = tt - (tt * nt).sum(-1, keepdims=True) * nt
    tt /= np.maximum(np.linalg.norm(tt, axis=-1, keepdims=True), 1e-12)
    return nt, tt, np.sign(det)


def write_maps(prefix, sheet, layers, normal, quality=90):
    os.makedirs(TEX, exist_ok=True)
    orm = np.stack([layers.ao, np.clip(layers.r, 0.05, 1), np.clip(layers.m, 0, 1)], 1)
    texlib.save_rgb(f"{TEX}/{prefix}_albedo.webp", sheet, np.clip(layers.c, 0, 1), quality=quality + 4, fill=(0.3, 0.25, 0.2))
    texlib.save_rgb(f"{TEX}/{prefix}_normal.webp", sheet, normal * 0.5 + 0.5, quality=100, fill=(0.5, 0.5, 1.0))
    texlib.save_rgb(f"{TEX}/{prefix}_orm.webp", sheet, orm, quality=quality, fill=(1.0, 0.7, 0.0))


def paint_sleeve(size=2048):
    verts, faces, cuv, _param, d = sleeve_mesh()
    tri, _src, (uv,) = triangulate(faces, cuv)
    uv2 = uv.copy()
    sheet = texlib.Sheet(uv2, size)
    q = d["q"]
    # fine normals, slope and curvature of the simulated cloth
    gu = np.gradient(q, axis=0)
    gt = (np.roll(q, -1, 1) - np.roll(q, 1, 1)) * 0.5
    n = np.cross(gt, gu)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if (n[100, 0] @ d["y"][100] * 0 + (n * (q - d["path"][:, None])).sum(-1)).mean() < 0:
        n = -n
    smooth = np.stack([smooth_wrap(q[..., k], 7, 7) for k in range(3)], -1)
    relief = ((q - smooth) * n).sum(-1)
    fine = np.stack([smooth_wrap(q[..., k], 2.2, 2.2) for k in range(3)], -1)
    edge = ((q - fine) * n).sum(-1)
    u_t = sheet.sample(uv[..., 0])
    v_t = sheet.sample(uv[..., 1])
    th = (u_t - 0.012) / 0.976 * 2 * np.pi + np.pi
    u = 1 - (v_t - 0.02) / 0.968
    inside = u > 1.0
    uc = np.clip(u, 0, 1)
    hi_n = grid_sample(n, uc, th)
    rel = grid_sample(relief[..., None], uc, th)[:, 0]
    edg = grid_sample(edge[..., None], uc, th)[:, 0]
    pos = grid_sample(q, uc, th)
    nt, tt, sgn = vertex_frame(verts, tri, uv)
    N = sheet.sample(nt)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    T = sheet.sample(tt)
    T -= (T * N).sum(1, keepdims=True) * N
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    B = np.cross(N, T) * sgn[sheet.t][:, None]
    strength = 1.35
    base = np.stack([(hi_n * T).sum(1) * strength, (hi_n * B).sum(1) * strength, np.maximum((hi_n * N).sum(1), 0.25)], 1)
    cuff = uc > 0.9255
    base[inside] = (0, 0, 1)
    base /= np.linalg.norm(base, axis=1, keepdims=True)

    length = 0.50
    s_m = uc * length
    radius = 0.050 - 0.012 * uc
    a_m = (th - np.pi) * radius
    l = Layers(len(u), (0.405, 0.385, 0.265), 0.86)
    canvas(l, a_m, s_m, pitch=0.00125, depth=0.00009)
    p64 = pos.astype(np.float64)
    l.scale(1 + 0.20 * fbm(p64 / 0.06, 4, seed=3) + 0.08 * fbm(p64 / 0.008, 3, seed=4))
    # waxed cloth: ridges rubbed pale, valleys dark and greasy
    ridge = np.clip(rel / 0.0035, -1, 1)
    fineedge = np.clip(edg / 0.0006, -1, 1)
    rub = np.clip(0.55 * np.clip(ridge, 0, 1) + 0.8 * np.clip(fineedge, 0, 1), 0, 1)
    l.tint((0.56, 0.52, 0.38), 0.55 * rub * (0.55 + 0.9 * np.clip(fbm(p64 / 0.012, 3, seed=8) + 0.4, 0, 1)))
    hollow = np.clip(-0.6 * ridge - 0.5 * fineedge, 0, 1)
    l.scale(1 - 0.38 * hollow)
    l.ao *= 1 - 0.55 * hollow
    l.r += 0.05 * rub - 0.16 * hollow
    # elbow patch
    d2 = np.load(f"{CACHE}/fp_sleeve.npz")
    j = mh.joints(mh.body(BODY))
    e, s, w = j["forearm.L"][0], j["upperarm.L"][0], j["hand.L"][0]
    back = (e - s) / np.linalg.norm(e - s) - (w - e) / np.linalg.norm(w - e)
    back /= np.linalg.norm(back)
    c_back = e + back * 0.05
    fore = (w - s) / np.linalg.norm(w - s)
    sidev = np.cross(back, fore)
    rx, ry = (pos - c_back) @ fore, (pos - c_back) @ sidev
    facing = (pos - e) @ back
    ell = np.sqrt((rx / 0.085) ** 2 + (ry / 0.047) ** 2)
    patch = smoothstep(1.02, 0.99, ell) * (facing > 0.0)
    l.h += 0.0009 * patch
    l.tint((0.27, 0.19, 0.125), patch)
    lp = Layers(len(u), (1, 1, 1), 0.0)
    leather(lp, p64, scale=0.0013, depth=0.00008, seed=12)
    l.h += lp.h * patch
    l.c *= np.where(patch[:, None] > 0.5, lp.c, 1.0)
    l.r += (0.70 - l.r) * patch
    ang = np.arctan2(ry / 0.047, rx / 0.085)
    seam(l, np.abs(ell - 0.93) * 0.055, ang * 0.066, mask=(facing > 0).astype(np.float32), depth=0.0003, double=False, thread=(0.60, 0.50, 0.34))
    edge_sh = np.exp(-(((ell - 1.03) / 0.03) ** 2)) * (facing > 0)
    l.ao *= 1 - 0.4 * edge_sh
    l.scale(1 - 0.35 * edge_sh)
    # felled seam along the back of the arm
    th_back = np.mod(th, 2 * np.pi)
    for centre, dbl in ((np.pi * 1.42, True),):
        dist = np.abs(np.mod(th_back - centre + np.pi, 2 * np.pi) - np.pi) * radius
        m = ((patch < 0.5) & ~cuff & ~inside).astype(np.float32)
        seam(l, dist, s_m, mask=m, width=0.0011, depth=0.00055, offset=0.0042, pitch=0.0036, length=0.0025, double=dbl, thread=(0.47, 0.43, 0.30))
        l.h += 0.00035 * smoothstep(0.0065, 0.0052, dist) * m
    # cuff band with double stitching, tab and button
    cu = (uc - 0.9255) / (1 - 0.9255)
    cm = cu * length * (1 - 0.9255)
    clen = length * (1 - 0.9255)
    l.h += 0.0010 * smoothstep(0.0, 0.02, cu) * cuff
    for at in (0.0035, clen - 0.0035, clen - 0.0075):
        seam(l, np.abs(cm - at), a_m, mask=cuff.astype(np.float32), width=0.0008, depth=0.00018, double=False, pitch=0.0034, length=0.0024, thread=(0.50, 0.45, 0.31))
    line = np.exp(-((cm / 0.0009) ** 2)) * (uc > 0.915)
    l.ao *= 1 - 0.6 * line
    l.scale(1 - 0.5 * line)
    btn_th = np.pi * 2.0 - 0.15
    da = (np.mod(th_back - btn_th + np.pi, 2 * np.pi) - np.pi) * radius
    tab = smoothstep(0.0012, 0.0, np.maximum(np.abs(cm - clen * 0.52) - 0.011, np.maximum(da - 0.014, -da - 0.050)))
    tab_edge = np.exp(-((np.maximum(np.abs(cm - clen * 0.52) - 0.011, np.maximum(da - 0.014, -da - 0.050)) / 0.0011) ** 2))
    l.h += 0.0011 * tab * cuff
    l.ao *= 1 - 0.35 * tab_edge * (1 - tab) * cuff
    l.scale(1 - 0.35 * tab_edge * (1 - tab) * cuff)
    rb = np.sqrt((cm - clen * 0.52) ** 2 + (da + 0.002) ** 2)
    button = smoothstep(0.0062, 0.0056, rb) * cuff
    l.h += button * (0.0022 - 0.0009 * smoothstep(0.0045, 0.0035, rb))
    for hx, hy in ((0.0012, 0.0012), (-0.0012, 0.0012), (0.0012, -0.0012), (-0.0012, -0.0012)):
        hole = np.exp(-(((cm - clen * 0.52 - hx) ** 2 + (da + 0.002 - hy) ** 2) / 0.0006**2))
        l.h -= 0.0010 * hole * button
        l.scale(1 - 0.6 * hole * button)
    l.tint((0.24, 0.17, 0.11), button * 0.95)
    l.r += (0.42 - l.r) * button
    ring = np.exp(-(((rb - 0.0068) / 0.0008) ** 2)) * cuff
    l.ao *= 1 - 0.5 * ring
    l.scale(1 - 0.4 * ring)
    # wear: dust towards the cuff, wax stains, a mended spot
    dirt(l, p64, 0.35 + 0.55 * smoothstep(0.55, 1.0, uc), color=(0.36, 0.31, 0.22), scale=0.045, seed=30)
    dirt(l, p64, 0.28 * np.ones_like(uc), color=(0.16, 0.14, 0.10), scale=0.02, seed=34, rough=-0.1)
    l.c[inside] *= 0.35
    l.ao[inside] = 0.35
    nrm = texlib.blend_normals(base, sheet.normal_from_height(l.h, verts[tri]))
    write_maps("fp_sleeve", sheet, l, nrm)
    _ = d2
    print("sleeve painted")


if __name__ == "__main__":
    steps = sys.argv[1:] or ["sim", "paint", "export"]
    from importlib import import_module

    if "sim" in steps:
        step_sim()
    if "paint" in steps or "sleeve" in steps:
        paint_sleeve()
    if "paint" in steps or "hand" in steps:
        import_module("fp_hand").paint()
    if "export" in steps or "preview" in steps:
        import_module("fp_export").run(steps)
