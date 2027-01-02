"""Painting in texture space: rasterise a UV layout, evaluate things per texel in rest-pose space, write maps."""
import numpy as np
from numba import njit, prange
from PIL import Image
from scipy import ndimage


@njit(cache=True)
def _raster(uv, size, tri_id, bary):
    """uv: (T,3,2) in texel units (x right, y down)."""
    for t in range(uv.shape[0]):
        x0, y0 = uv[t, 0]
        x1, y1 = uv[t, 1]
        x2, y2 = uv[t, 2]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-12:
            continue
        xmin = max(int(np.floor(min(x0, x1, x2) - 0.5)), 0)
        xmax = min(int(np.ceil(max(x0, x1, x2) + 0.5)), size - 1)
        ymin = max(int(np.floor(min(y0, y1, y2) - 0.5)), 0)
        ymax = min(int(np.ceil(max(y0, y1, y2) + 0.5)), size - 1)
        for y in range(ymin, ymax + 1):
            for x in range(xmin, xmax + 1):
                px, py = x + 0.5, y + 0.5
                b = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                c = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                a = 1.0 - b - c
                if a >= -1e-4 and b >= -1e-4 and c >= -1e-4:
                    tri_id[y, x] = t
                    bary[y, x, 0] = a
                    bary[y, x, 1] = b
                    bary[y, x, 2] = c


class Sheet:
    """A texture sheet for one triangle mesh with UVs (v up, as in glTF/Blender before flipping)."""

    def __init__(self, tri_uv, size):
        self.size = size
        uv = np.asarray(tri_uv, dtype=np.float64).copy()
        uv[..., 0] *= size
        uv[..., 1] = (1.0 - uv[..., 1]) * size
        self.px = uv
        self.tri = np.full((size, size), -1, dtype=np.int32)
        bary = np.zeros((size, size, 3), dtype=np.float32)
        _raster(uv, size, self.tri, bary)
        self.mask = self.tri >= 0
        self.t = self.tri[self.mask]
        self.b = bary[self.mask]

    def sample(self, corner_values):
        """corner_values (T,3[,C]) -> value per covered texel."""
        c = np.asarray(corner_values)[self.t]
        if c.ndim == 2:
            return (c * self.b).sum(1)
        return (c * self.b[..., None]).sum(1)

    def image(self, values, fill=0.0):
        v = np.asarray(values)
        shape = (self.size, self.size) + v.shape[1:]
        out = np.full(shape, fill, dtype=np.float32)
        out[self.mask] = v
        return out

    def frames(self, tri_pos):
        """Per triangle metres-per-texel vectors along +x (right) and +y (down) of the sheet."""
        p = np.asarray(tri_pos, dtype=np.float64)
        e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        d1, d2 = self.px[:, 1] - self.px[:, 0], self.px[:, 2] - self.px[:, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        dx = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]
        dy = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
        return dx, dy

    def normal_from_height(self, height, tri_pos):
        """height per covered texel in metres -> tangent space normals (OpenGL, +Y up), per covered texel."""
        dx, dy = self.frames(tri_pos)
        lx = np.linalg.norm(dx, axis=1)[self.t]
        ly = np.linalg.norm(dy, axis=1)[self.t]
        h = self.image(height)
        h = pad(h[..., None], self.mask, 6)[..., 0]
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
        gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
        nx = -gx[self.mask] / np.maximum(lx, 1e-9)
        ny = gy[self.mask] / np.maximum(ly, 1e-9)
        n = np.stack([nx, ny, np.ones_like(nx)], 1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)


def pad(img, mask, steps=16):
    """Extends colours over the island borders (nearest covered texel within `steps`)."""
    dist, idx = ndimage.distance_transform_edt(~mask, return_indices=True)
    take = dist <= steps
    out = img.copy()
    out[take] = img[idx[0][take], idx[1][take]]
    return out


def blend_normals(a, b):
    """Reoriented-ish (UDN) blend of tangent space normals."""
    n = np.stack([a[:, 0] + b[:, 0] * a[:, 2], a[:, 1] + b[:, 1] * a[:, 2], a[:, 2] * b[:, 2]], 1)
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def to_linear(x):
    x = np.asarray(x, dtype=np.float32)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def save_rgb(path, sheet, values, srgb_in=True, padding=16, quality=92, fill=(0.5, 0.5, 0.5)):
    img = sheet.image(values)
    img = pad(img, sheet.mask, padding)
    far = ndimage.distance_transform_edt(~sheet.mask) > padding
    img[far] = np.asarray(fill, dtype=np.float32)
    if not srgb_in:
        img = to_srgb(img)
    im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
    if path.endswith(".webp"):
        im.save(path, lossless=quality >= 100, quality=min(quality, 100), method=5)
    elif path.endswith(".jpg"):
        im.save(path, quality=quality, subsampling=0)
    else:
        im.save(path)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    if t.ndim == 1:
        t = t[:, None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t
