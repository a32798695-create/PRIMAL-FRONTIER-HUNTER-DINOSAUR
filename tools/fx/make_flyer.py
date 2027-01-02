#!/usr/bin/env python3
"""The pterosaur that glides over the forest. It is only seen from afar, so the mesh is small; wing beat and bank come from the shader.
Metres, Y up, head towards -Z, wings spread along X (half span 2.9 m). Vertex colour: rgb = skin, UV.x = share of the span (0 body .. 1 tip),
UV.y = 1 on the membrane. Writes assets/models/fx/pterosaur.obj.  Usage: python3 tools/fx/make_flyer.py"""
import os

import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "models", "fx")
os.makedirs(OUT, exist_ok=True)
V, C, T, F = [], [], [], []

BACK = np.array((0.23, 0.19, 0.16))
BELLY = np.array((0.62, 0.57, 0.48))
SKIN = np.array((0.40, 0.29, 0.22))
BEAK = np.array((0.55, 0.42, 0.24))
CREST = np.array((0.66, 0.24, 0.12))


def add(points, colors, uvs, faces):
    base = len(V)
    V.extend(points)
    C.extend(colors)
    T.extend(uvs)
    F.extend([[i + base for i in f] for f in faces])


def tube(path, radii, color, sides=8, flat=1.0, share=0.0, belly=None, side_scale=1.0):
    """Round body along a path; radii per point. flat squeezes the height, belly colours the lower half."""
    path = np.array(path, float)
    n = len(path)
    pts, cols, uvs, faces = [], [], [], []
    for i in range(n):
        d = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.9 else np.array((0, 0, 1.0))
        side = np.cross(d, up)
        side /= np.linalg.norm(side)
        up = np.cross(side, d)
        for k in range(sides):
            a = 2 * np.pi * k / sides
            o = side * np.cos(a) * side_scale + up * np.sin(a) * flat
            pts.append(path[i] + o * radii[i])
            low = np.clip(-np.sin(a) * 1.2 + 0.2, 0, 1)
            col = color[i] if np.ndim(color) > 1 else color
            cols.append(col * (1 - low) + belly * low if belly is not None else col)
            uvs.append((share if np.ndim(share) == 0 else share[i], 0.0))
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces += [(a, b, b + sides), (a, b + sides, a + sides)]
    for end, order in ((0, 1), (n - 1, -1)):
        c = len(pts)
        pts.append(path[end])
        cols.append(cols[end * sides])
        uvs.append(uvs[end * sides])
        for k in range(sides):
            tri = (c, end * sides + (k + 1) % sides, end * sides + k)
            faces.append(tri if order == 1 else tri[::-1])
    add(pts, cols, uvs, faces)


def curve(points, n):
    p = np.array(points, float)
    t = np.linspace(0, len(p) - 1, n)
    out = []
    for x in t:
        i = min(int(x), len(p) - 2)
        f = x - i
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3))
    return np.array(out)


# body, neck and head
tube(curve([(0, -0.02, 0.62), (0, 0.0, 0.40), (0, 0.02, 0.0), (0, 0.03, -0.28), (0, 0.06, -0.46)], 9),
     [0.03, 0.09, 0.16, 0.20, 0.21, 0.20, 0.17, 0.12, 0.085], BACK, 10, 0.9, belly=BELLY)
tube(curve([(0, 0.05, -0.42), (0, 0.11, -0.62), (0, 0.15, -0.84), (0, 0.14, -1.02)], 6), [0.095, 0.075, 0.062, 0.058, 0.062, 0.07], BACK, 8, belly=BELLY)
tube([(0, 0.14, -0.98), (0, 0.15, -1.08), (0, 0.13, -1.20), (0, 0.10, -1.42), (0, 0.075, -1.66), (0, 0.06, -1.86)],
     [0.065, 0.085, 0.072, 0.046, 0.026, 0.006], np.array([BACK, BACK, SKIN, BEAK, BEAK, BEAK * 0.7]), 8, 1.1, belly=BEAK, side_scale=0.72)
# crest: a thin blade that leans back from the skull
crest = [(0, 0.20, -1.22), (0, 0.27, -1.10), (0, 0.37, -0.92), (0, 0.46, -0.68), (0, 0.33, -0.84), (0, 0.19, -0.99)]
for s in (1, -1):
    pts = [np.array(p) + np.array((0.012 * s * (1 - abs(i - 2.5) / 3), 0, 0)) for i, p in enumerate(crest)]
    fan = [(0, 1, 5), (1, 4, 5), (1, 2, 4), (2, 3, 4)]
    add(pts, [CREST * (0.75 + 0.1 * i) for i in range(6)], [(0, 0)] * 6, fan if s == 1 else [f[::-1] for f in fan])
# short tail and legs that trail behind
tube([(0, -0.02, 0.58), (0, -0.03, 0.74), (0, -0.04, 0.88)], [0.035, 0.018, 0.004], BACK, 5)

HALF = 2.9
for s in (1, -1):
    shoulder, elbow, wrist = np.array((0.15 * s, 0.07, -0.26)), np.array((0.62 * s, 0.06, 0.02)), np.array((1.08 * s, 0.09, -0.34))
    tip = np.array((HALF * s, 0.02, 0.34))
    finger = curve([wrist, (1.72 * s, 0.11, -0.28), (2.34 * s, 0.07, -0.02), tip], 8)
    arm = np.vstack([curve([shoulder, elbow], 3), curve([elbow, wrist], 3)[1:], finger[1:]])
    share = np.abs(arm[:, 0]) / HALF
    radii = np.concatenate([[0.062, 0.055, 0.045], [0.040, 0.034], np.linspace(0.028, 0.006, 7)])
    tube(arm, radii, SKIN * 0.9, 6, share=share)
    # three small fingers at the wrist
    for k in range(3):
        d = np.array((0.02 * s * (k - 1), -0.03, -0.13))
        tube([wrist, wrist + d * 0.6, wrist + d + np.array((0, -0.03, 0))], [0.013, 0.010, 0.003], BEAK * 0.8, 4, share=abs(wrist[0]) / HALF)
    leg = curve([(0.09 * s, -0.04, 0.42), (0.20 * s, -0.05, 0.66), (0.17 * s, -0.08, 0.98), (0.18 * s, -0.10, 1.12)], 6)
    tube(leg, [0.05, 0.04, 0.030, 0.022, 0.018, 0.008], SKIN, 5, share=0.03)
    # membrane: from the arm back to a hollow trailing edge that ends at the knee
    spans, chords = 15, 5
    u = np.linspace(0, 1, spans)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(arm, axis=0), axis=1))])
    along /= along[-1]
    front = np.stack([np.interp(u, along, arm[:, k]) for k in range(3)], 1)
    knee = np.array((0.19 * s, -0.05, 0.72))
    rear = np.stack([np.interp(u, [0, 1], [knee[k], tip[k]]) for k in range(3)], 1)
    rear[:, 2] -= np.sin(np.pi * u) ** 0.8 * 0.27 * (1 - 0.2 * u)
    rear[:, 1] += np.sin(np.pi * u) * 0.05
    for side_up in (1, -1):
        pts, cols, uvs, faces = [], [], [], []
        for i in range(spans):
            for j in range(chords):
                v = j / (chords - 1)
                p = front[i] * (1 - v) + rear[i] * v
                p = p + np.array((0, np.sin(np.pi * v) * 0.085 * np.sin(np.pi * min(u[i] * 1.15 + 0.08, 1)) + 0.004 * side_up, 0))
                pts.append(p)
                thin = np.sin(np.pi * v) * (0.5 + 0.5 * u[i])
                streak = 0.92 + 0.08 * np.sin(i * 2.4)
                top = SKIN * 0.72 * streak + np.array((0.16, 0.07, 0.03)) * thin
                cols.append(top if side_up == 1 else top * 1.05 + 0.08)
                uvs.append((abs(p[0]) / HALF, 1.0))
        for i in range(spans - 1):
            for j in range(chords - 1):
                a, b, c, d = i * chords + j, (i + 1) * chords + j, (i + 1) * chords + j + 1, i * chords + j + 1
                quad = [(a, c, b), (a, d, c)] if s * side_up == 1 else [(a, b, c), (a, c, d)]
                faces += quad
        add(pts, cols, uvs, faces)

v, c, t, f = np.array(V), np.clip(np.array(C), 0, 1), np.array(T), np.array(F)
normals = np.zeros_like(v)
cross = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
for k in range(3):
    np.add.at(normals, f[:, k], cross)
normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
with open(os.path.join(OUT, "pterosaur.obj"), "w") as o:
    o.write("# made by tools/fx/make_flyer.py\no Pterosaur\n")
    for p, q in zip(v, c):
        o.write("v %.4f %.4f %.4f %.3f %.3f %.3f\n" % (*p, *q))
    for p in t:
        o.write("vt %.4f %.4f\n" % tuple(p))
    for p in normals:
        o.write("vn %.3f %.3f %.3f\n" % tuple(p))
    for a in f + 1:
        o.write("f %d/%d/%d %d/%d/%d %d/%d/%d\n" % (a[0], a[0], a[0], a[1], a[1], a[1], a[2], a[2], a[2]))
print("pterosaur: %d vertices, %d triangles, size %s" % (len(v), len(f), np.round(np.ptp(v, axis=0), 2)))
