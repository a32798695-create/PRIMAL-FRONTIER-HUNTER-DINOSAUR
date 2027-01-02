"""Small software renderer for checking poses without starting the engine: skinned, textured, lit, with a ground grid."""
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw

from .curves import normalize


@njit(cache=True)
def _fill(px, z, f, uv, nrm, tex, img, zb, sun):
    h, w = zb.shape
    th, tw = tex.shape[0], tex.shape[1]
    for t in range(f.shape[0]):
        a, b, c = f[t]
        if z[a] < 0.05 or z[b] < 0.05 or z[c] < 0.05:
            continue
        x0, y0, x1, y1, x2, y2 = px[a, 0], px[a, 1], px[b, 0], px[b, 1], px[c, 0], px[c, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if det >= -1e-9:
            continue
        for y in range(max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, h - 1) + 1):
            for x in range(max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, w - 1) + 1):
                u = ((x + .5 - x0) * (y2 - y0) - (x2 - x0) * (y + .5 - y0)) / det
                v = ((x1 - x0) * (y + .5 - y0) - (x + .5 - x0) * (y1 - y0)) / det
                if u < 0 or v < 0 or u + v > 1:
                    continue
                s = 1 - u - v
                iz = s / z[a] + u / z[b] + v / z[c]
                if iz <= zb[y, x]:
                    continue
                zb[y, x] = iz
                p, q, r = s / z[a] / iz, u / z[b] / iz, v / z[c] / iz
                nx = nrm[a, 0] * p + nrm[b, 0] * q + nrm[c, 0] * r
                ny = nrm[a, 1] * p + nrm[b, 1] * q + nrm[c, 1] * r
                nz = nrm[a, 2] * p + nrm[b, 2] * q + nrm[c, 2] * r
                l = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9)
                d = max((nx * sun[0] + ny * sun[1] + nz * sun[2]) * l, 0.0)
                lit = 0.34 + 0.20 * ny * l + 0.95 * d
                tx = min(max(int((uv[a, 0] * p + uv[b, 0] * q + uv[c, 0] * r) * tw), 0), tw - 1)
                ty = min(max(int((uv[a, 1] * p + uv[b, 1] * q + uv[c, 1] * r) * th), 0), th - 1)
                for k in range(3):
                    img[y, x, k] = tex[ty, tx, k] * lit


def camera(pos, look, fov, size):
    pos, look = np.asarray(pos, float), np.asarray(look, float)
    fwd = normalize(look - pos)
    right = normalize(np.cross(fwd, (0, 1.0, 0)))
    up = np.cross(right, fwd)
    k = size[1] * .5 / np.tan(np.radians(fov) / 2)
    return pos, right, up, fwd, k


def render(meshes, cam, size, sun=(.35, .8, .45)):
    """meshes: [(v, n, f, uv, tex)] in author space (the picture is mirrored back to what the engine shows)."""
    pos, right, up, fwd, k = cam
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = fwd + ((xx + .5 - w / 2) / k)[..., None] * right - ((yy + .5 - h / 2) / k)[..., None] * up
    img = np.empty((h, w, 3))
    img[:] = (.62, .70, .78)
    zb = np.zeros((h, w))
    below = d[..., 1] < -1e-3
    t = np.where(below, -pos[1] / np.minimum(d[..., 1], -1e-3), 0)
    g = pos + d * t[..., None]
    line = np.minimum(np.abs(g[..., 0] - np.round(g[..., 0])), np.abs(g[..., 2] - np.round(g[..., 2])))
    far = np.clip(t / 60, 0, 1)
    shade = np.where(line < .0011 * t + .004, .36, .47) * (1 - far) + .55 * far
    img[below] = (shade[..., None] * np.array([1.0, .96, .84]))[below]
    zb[below] = 1 / np.maximum(t[below], 1e-3) * .9995
    for v, n, f, uv, tex in meshes:
        q = v - pos
        z = q @ fwd
        px = np.stack([w / 2 + q @ right / np.maximum(z, 1e-3) * k, h / 2 - q @ up / np.maximum(z, 1e-3) * k], 1)
        _fill(px, z, f.astype(np.int64), uv, n, tex, img, zb, normalize(np.asarray(sun, float)))
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def skin(rig, mesh, baked, frame):
    D, P = baked.D[frame], baked.P[frame]
    off = P - np.einsum("nij,nj->ni", D, rig.head)
    A = np.einsum("kn,nij->kij", mesh["weights"], D)
    return np.einsum("kij,kj->ki", A, mesh["v"]) + mesh["weights"] @ off, normalize(np.einsum("kij,kj->ki", A, mesh["n"]))


def strip(path, rig, mesh, tex, baked, frames, view, length, size=(430, 250), cols=4, mark=None):
    """view: 'side', 'front', 'three', 'rear'. mark: text per picture."""
    ims = []
    H = rig.head[rig.index["pelvis"]][1]
    mid = .5 * (mesh["v"][:, 0].max() + mesh["v"][:, 0].min())
    for i, fr in enumerate(frames):
        v, n = skin(rig, mesh, baked, int(fr))
        r = length * 1.12
        c, look = {"side": ((mid, H * .85, r * 1.55), (mid, H * .72, 0)), "front": ((mid + r * 1.5, H * 1.0, 0), (mid, H * .8, 0)),
                   "three": ((mid + r * 1.05, H * 1.1, r * .95), (mid * .6, H * .75, 0)), "rear": ((mid - r * 1.0, H * 1.7, r * .9), (mid, H * .7, 0)),
                   "left": ((mid, H * .85, -r * 1.55), (mid, H * .72, 0)), "top": ((mid - .01, r * 1.7, 0), (mid, 0, 0))}[view]
        im = render([(v, n, mesh["f"], mesh["uv"], tex)], camera(c, look, 23 if view in ("side", "left") else 31, size), size)
        ImageDraw.Draw(im).text((6, 4), mark[i] if mark else str(fr), fill=(20, 20, 20))
        ims.append(im)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (size[0] * cols, size[1] * rows))
    for i, im in enumerate(ims):
        sheet.paste(im, (size[0] * (i % cols), size[1] * (i // cols)))
    sheet.save(path)
    return path
