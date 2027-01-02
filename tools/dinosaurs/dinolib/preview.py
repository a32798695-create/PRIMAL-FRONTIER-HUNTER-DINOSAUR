"""Fast clay pictures of a distance grid: numba ray marching, used for shape work before any mesh exists."""
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw

from .sdf import eval_gradient

LUT = 2048


def _lut(a):
    """Cell index at evenly spaced positions, a starting point for the search of the cell of a coordinate."""
    q = np.linspace(a[0], a[-1], LUT)
    return np.clip(np.searchsorted(a, q, side="right") - 1, 0, len(a) - 2).astype(np.int32)


@njit(inline="always", fastmath=True)
def _cell(x, a, lut):
    n = a.shape[0]
    if x <= a[0]:
        return 0, 0.0
    if x >= a[n - 1]:
        return n - 2, 1.0
    i = lut[int((x - a[0]) / (a[n - 1] - a[0]) * (LUT - 1))]
    while a[i + 1] < x:
        i += 1
    while a[i] > x:
        i -= 1
    return i, (x - a[i]) / (a[i + 1] - a[i])


@njit(fastmath=True, cache=True)
def sample(x, y, z, xs, ys, zs, lx, ly, lz, vol):
    z = abs(z)
    i, a = _cell(x, xs, lx)
    j, b = _cell(y, ys, ly)
    k, c = _cell(z, zs, lz)
    a1, b1, c1 = 1 - a, 1 - b, 1 - c
    d = (vol[i, j, k] * a1 * b1 * c1 + vol[i + 1, j, k] * a * b1 * c1 + vol[i, j + 1, k] * a1 * b * c1
         + vol[i + 1, j + 1, k] * a * b * c1 + vol[i, j, k + 1] * a1 * b1 * c + vol[i + 1, j, k + 1] * a * b1 * c
         + vol[i, j + 1, k + 1] * a1 * b * c + vol[i + 1, j + 1, k + 1] * a * b * c)
    ox = max(xs[0] - x, x - xs[-1], 0.0)
    oy = max(ys[0] - y, y - ys[-1], 0.0)
    oz = max(z - zs[-1], 0.0)
    o = np.sqrt(ox * ox + oy * oy + oz * oz)
    return max(d, 0.0) + o if o > 0.0 else d


@njit(parallel=True, fastmath=True, cache=True)
def _march(org, dirs, right, upv, w, h, sx, sy, persp, xs, ys, zs, lx, ly, lz, vol, eps, far):
    """First hit of every pixel: position, ray direction and hit flag."""
    pos = np.zeros((h, w, 3))
    ray = np.zeros((h, w, 3))
    hit = np.zeros((h, w), np.bool_)
    for py in prange(h):
        for px in range(w):
            u = ((px + 0.5) / w - 0.5) * sx
            v = (0.5 - (py + 0.5) / h) * sy
            ox, oy, oz = org[0], org[1], org[2]
            dx, dy, dz = dirs[0], dirs[1], dirs[2]
            if persp:
                dx += right[0] * u + upv[0] * v
                dy += right[1] * u + upv[1] * v
                dz += right[2] * u + upv[2] * v
                l = np.sqrt(dx * dx + dy * dy + dz * dz)
                dx, dy, dz = dx / l, dy / l, dz / l
            else:
                ox += right[0] * u + upv[0] * v
                oy += right[1] * u + upv[1] * v
                oz += right[2] * u + upv[2] * v
            t = 0.0
            for _ in range(260):
                d = sample(ox + dx * t, oy + dy * t, oz + dz * t, xs, ys, zs, lx, ly, lz, vol)
                if d < eps * 0.25:
                    hit[py, px] = True
                    break
                t += max(d * 0.75, eps * 0.25)
                if t > far:
                    break
            if not hit[py, px]:
                t = 0.0
            pos[py, px, 0], pos[py, px, 1], pos[py, px, 2] = ox + dx * t, oy + dy * t, oz + dz * t
            ray[py, px, 0], ray[py, px, 1], ray[py, px, 2] = dx, dy, dz
    return pos, ray, hit


@njit(parallel=True, fastmath=True, cache=True)
def _shade(pos, ray, hit, nrm, xs, ys, zs, lx, ly, lz, vol, eps, key, ground, far):
    h, w = hit.shape
    img = np.zeros((h, w, 3), np.float32)
    for py in prange(h):
        for px in range(w):
            x, y, z = pos[py, px]
            dx, dy, dz = ray[py, px]
            if not hit[py, px]:
                if dy < -1e-4:
                    tg = (ground - y) / dy
                    gx, gz = x + dx * tg, z + dz * tg
                    occ = 1.0
                    for q in range(1, 7):
                        s = 0.0012 * far * q * q
                        d = sample(gx, ground + s, gz, xs, ys, zs, lx, ly, lz, vol)
                        occ -= max(s - d, 0.0) / s * 0.16
                    g = 0.24 * max(occ, 0.1)
                else:
                    g = 0.20 + 0.10 * (py / h)
                img[py, px, 0] = g
                img[py, px, 1] = g
                img[py, px, 2] = g * 1.06
                continue
            nx, ny, nz = nrm[py, px]
            occ = 0.0
            for q in range(1, 7):
                s = eps * 1.6 * q * q
                d = sample(x + nx * s, y + ny * s, z + nz * s, xs, ys, zs, lx, ly, lz, vol)
                occ += max(s - d, 0.0) / s * 0.22
            occ = max(1.0 - occ, 0.05)
            sh = 1.0
            tt = eps * 5
            for _ in range(60):
                d = sample(x + nx * eps * 2 + key[0] * tt, y + ny * eps * 2 + key[1] * tt, z + nz * eps * 2 + key[2] * tt,
                           xs, ys, zs, lx, ly, lz, vol)
                sh = min(sh, 12.0 * d / tt)
                tt += max(d, eps)
                if sh < 0.01 or tt > far * 0.4:
                    break
            sh = max(sh, 0.0)
            ndl = max(nx * key[0] + ny * key[1] + nz * key[2], 0.0) * sh
            hx, hy, hz = key[0] - dx, key[1] - dy, key[2] - dz
            l = np.sqrt(hx * hx + hy * hy + hz * hz)
            ndh = max((nx * hx + ny * hy + nz * hz) / l, 0.0)
            spec = ndh ** 24 * 0.20 * sh
            sky = 0.5 + 0.5 * ny
            rim = (1.0 - max(-(nx * dx + ny * dy + nz * dz), 0.0)) ** 4
            for c in range(3):
                tint = (0.60, 0.53, 0.46)[c]
                warm = (1.0, 0.95, 0.86)[c]
                cool = (0.72, 0.86, 1.0)[c]
                img[py, px, c] = (tint * (1.35 * ndl * warm + (0.05 + 0.20 * sky) * cool * occ) + spec
                                  + rim * 0.12 * cool * occ)
    return img


class Clay:
    def __init__(self, grid, ground=0.0, program=None, reg=0):
        """With a program the normals come from the exact distance function instead of the grid."""
        self.g = grid
        self.program, self.reg = program, reg
        self.ground = ground
        self.l = (_lut(grid.xs), _lut(grid.ys), _lut(grid.zs))

    def view(self, direction, target, width, size=(900, 520), persp=0.0, key=(-0.35, 0.75, 0.55), eps=None, up=(0, 1, 0)):
        """direction: where the camera looks to. width: metres across the picture at the target. persp: field of view in
        degrees, 0 = orthographic. key is given in view space (right, up, towards the viewer)."""
        d = np.asarray(direction, float)
        d /= np.linalg.norm(d)
        up = np.asarray(up, float)
        r = np.cross(d, up)
        r /= np.linalg.norm(r)
        u = np.cross(r, d)
        k = key[0] * r + key[1] * u - key[2] * d
        k /= np.linalg.norm(k)
        w, h = size
        g = self.g
        reach = 2.0 * max(g.xs[-1] - g.xs[0], g.ys[-1] - g.ys[0])
        if persp:
            sx = 2 * np.tan(np.radians(persp) / 2)
            dist = width / sx
            org = np.asarray(target, float) - d * dist
            sy = sx * h / w
            far = dist + reach
        else:
            sx, sy = width, width * h / w
            org = np.asarray(target, float) - d * reach * 0.6
            far = reach * 1.5
        eps = eps or width / w
        pos, ray, hit = _march(org, d, r, u, w, h, sx, sy, bool(persp), g.xs, g.ys, g.zs, *self.l, g.vol, eps, far)
        nrm = np.zeros_like(pos)
        pts = pos[hit]
        nrm[hit] = eval_gradient(self.program, pts, self.reg, np.full(len(pts), max(eps * 0.7, 0.0008)))[0]
        img = _shade(pos, ray, hit, nrm, g.xs, g.ys, g.zs, *self.l, g.vol, eps, k, self.ground, far)
        rgb = np.clip(img, 0, 4)
        rgb = rgb / (1 + 0.25 * rgb) * 1.15
        return Image.fromarray((np.clip(rgb, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


def sheet(images, cols, path, labels=None):
    w, h = images[0].size
    rows = (len(images) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, h * rows), (40, 40, 42))
    for i, im in enumerate(images):
        out.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
        if labels:
            ImageDraw.Draw(out).text(((i % cols) * w + 8, (i // cols) * h + 6), labels[i], fill=(240, 220, 160))
    out.save(path)


SIDE, FRONT, TOP, BACK = (0, 0, -1), (-1, 0, 0), (0, -1, 0), (1, 0, 0)


def body_sheet(grid, program, reg, path, centre, width, size=(900, 480)):
    """Side, front, top and two perspective views of the whole animal."""
    c = Clay(grid, 0.0, program, reg)
    f, h = centre
    ims = [c.view(SIDE, (f, h, 0), width, size),
           c.view((-0.72, -0.16, -0.62), (f, h, 0), width * 0.95, size, persp=32),
           c.view((-1, -0.03, -0.0001), (f, h, 0), width * 0.80, size),
           c.view((0.7, -0.22, -0.66), (f, h, 0), width * 0.9, size, persp=32),
           c.view((0, -1, 0), (f, h, 0), width, size, up=(0, 0, -1), key=(-0.3, 0.5, 0.8)),
           c.view((-0.5, 0.18, -0.8), (f, h, 0), width * 0.92, size, persp=32)]
    sheet(ims, 2, path, ["side", "three quarter", "front", "rear", "top", "low"])


def head_sheet(grid, program, reg, path, centre, width, size=(900, 560)):
    c = Clay(grid, -50.0, program, reg)
    f, h = centre
    ims = [c.view(SIDE, (f, h, 0), width, size),
           c.view((-0.75, -0.12, -0.62), (f, h, 0), width * 0.95, size, persp=30),
           c.view((-1, 0, -0.0001), (f, h, 0), width * 0.9, size),
           c.view((0, -1, 0), (f, h, 0), width, size, up=(0, 0, -1), key=(-0.3, 0.5, 0.8)),
           c.view((-0.45, 0.35, -0.8), (f, h, 0), width * 0.95, size, persp=30),
           c.view((-0.55, -0.55, -0.62), (f, h, 0), width * 0.95, size, persp=30)]
    sheet(ims, 2, path, ["side", "three quarter", "front", "top", "below", "above"])
