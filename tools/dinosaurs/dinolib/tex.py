"""Texture sheets: rasterises the atlas, pads islands, writes files."""
import numpy as np
from numba import njit
from PIL import Image
from scipy import ndimage


@njit(cache=True)
def _raster(uv, size, tri_id, bary):
    for t in range(uv.shape[0]):
        x0, y0, x1, y1, x2, y2 = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-12:
            continue
        for y in range(max(int(min(y0, y1, y2) - 1.0), 0), min(int(max(y0, y1, y2) + 1.0), size - 1) + 1):
            for x in range(max(int(min(x0, x1, x2) - 1.0), 0), min(int(max(x0, x1, x2) + 1.0), size - 1) + 1):
                px, py = x + 0.5, y + 0.5
                b = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / det
                c = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / det
                a = 1.0 - b - c
                if a >= -1e-4 and b >= -1e-4 and c >= -1e-4:
                    tri_id[y, x] = t
                    bary[y, x, 0], bary[y, x, 1], bary[y, x, 2] = a, b, c


class Sheet:
    """uv: (triangles, 3, 2) in 0..1 with v pointing down."""

    def __init__(self, uv, size):
        self.size = size
        tri = np.full((size, size), -1, np.int32)
        bary = np.zeros((size, size, 3), np.float32)
        _raster(np.asarray(uv, float) * size, size, tri, bary)
        self.mask = tri >= 0
        self.tri = tri[self.mask]
        self.bary = bary[self.mask]
        dist, self.near = ndimage.distance_transform_edt(~self.mask, return_indices=True)
        self.far = dist > size / 64

    def sample(self, corners):
        """corners (T, 3[, C]) -> one value per covered texel."""
        c = np.asarray(corners)[self.tri]
        return (c * (self.bary if c.ndim == 2 else self.bary[..., None])).sum(1)

    def image(self, values, fill):
        v = np.asarray(values, np.float32)
        out = np.empty((self.size, self.size) + v.shape[1:], np.float32)
        out[self.mask] = v
        out = out[self.near[0], self.near[1]]
        out[self.far] = fill
        return out


def save(path, img, size=None, quality=92):
    im = Image.fromarray((np.clip(img, 0, 1) * 255.0 + 0.5).astype(np.uint8))
    if size and size != im.size[0]:
        im = im.resize((size, size), Image.Resampling.BOX)
    im.save(path, quality=quality, method=6, exact=True) if path.endswith(".webp") else im.save(path)
