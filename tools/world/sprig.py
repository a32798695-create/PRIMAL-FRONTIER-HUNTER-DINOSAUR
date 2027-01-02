"""Draws twigs, needles, leaves and fronds onto a transparent picture that keeps a height per pixel, so that overlapping parts hide and
shade each other. Positions in metres, x to the right, w upwards from the lower edge (the lower edge is where a card is attached)."""
import wnoise  # noqa: F401  sets the thread count before numba starts
import numpy as np
from numba import njit

from splat import downsample, hexes, horizon_ao, normal_xy, srgb, wrap_blur
from wnoise import perlin

DEEP = -1.0


@njit(cache=True)
def _leaves(h, c, r, m, px, clip, x, w, yaw, L_, W_, z_, tilt, curl, cup, kind, c1, c2, rough, thick, seed):
    res = h.shape[0]
    for n in range(len(x)):
        L, W = L_[n], W_[n]
        ca, sa = np.cos(yaw[n]), np.sin(yaw[n])
        cx, cy = x[n] + ca * L * 0.5, w[n] + sa * L * 0.5
        rad = 0.5 * np.sqrt(L * L + W * W) + px
        x0, x1 = max(int((cx - rad) / px), int(clip[n, 0])), min(int((cx + rad) / px) + 1, int(clip[n, 2]))
        y0, y1 = max(int((cy - rad) / px), int(clip[n, 1])), min(int((cy + rad) / px) + 1, int(clip[n, 3]))
        k = kind[n]
        # a leaf that would be cut off by the edge of the card is left out: straight cuts give cards away
        tx, ty = x[n] + ca * L, w[n] + sa * L
        wx, wy = abs(sa) * W * 0.4, abs(ca) * W * 0.4
        if max(cx + wx, tx) > clip[n, 2] * px or min(cx - wx, tx) < clip[n, 0] * px or max(cy + wy, ty) > clip[n, 3] * px:
            continue
        for iy in range(y0, y1):
            for ix in range(x0, x1):
                dx, dy = (ix + 0.5) * px - cx, (iy + 0.5) * px - cy
                u = (dx * ca + dy * sa) / L + 0.5
                v = (-dx * sa + dy * ca) / W * 2.0
                if u < 0.0 or u > 1.0 or abs(v) > 1.0:
                    continue
                av = abs(v)
                if k == 0:            # lance
                    wd = np.sin(np.pi * u ** 0.75) ** 0.8
                    vein = abs(np.sin((u * 9.0 - av * 1.6) * np.pi))
                elif k == 1:          # oval with a tip
                    wd = np.sin(np.pi * u ** 0.62) ** 0.62 * (1.0 - 0.25 * u ** 6)
                    vein = abs(np.sin((u * 8.0 - av * 1.9) * np.pi))
                elif k == 2:          # oak-like lobes
                    wd = np.sin(np.pi * min(u * 1.02, 1.0) ** 0.6) ** 0.6 * (0.62 + 0.38 * abs(np.sin(u * 3.0 * np.pi + 0.5)) ** 0.7)
                    vein = abs(np.sin((u * 6.0 - av * 1.5) * np.pi))
                elif k == 3:          # ginkgo fan on a stalk
                    if u < 0.30:
                        if av * W * 0.5 > 0.0011 + 0.02 * W:
                            continue
                        wd = 1.0
                        vein = 1.0
                    else:
                        q0, q1 = (u - 0.28) * L, v * W * 0.5
                        a = np.arctan2(q1, max(q0, 1e-6))
                        rr = np.sqrt(q0 * q0 + q1 * q1) / (0.72 * L)
                        edge = 0.97 - 0.05 * abs(np.sin(a * 8.0 + n)) - 0.38 * np.exp(-(a * 7.5) ** 2)
                        if rr > edge or abs(a) > 1.15:
                            continue
                        wd = 1.0
                        vein = abs(np.sin(a * 30.0))
                elif k == 4:          # palm-like star
                    a = np.arctan2(v, (u - 0.42) * 2.0)
                    rr = np.sqrt(v * v + ((u - 0.42) * 2.0) ** 2)
                    edge = 0.42 + 0.60 * abs(np.cos(a * 2.5)) ** 1.6
                    if u < 0.3 and av < 0.05:
                        edge = 2.0
                    if rr > edge:
                        continue
                    wd = 1.0
                    vein = abs(np.sin(rr * 12.0 + abs(np.sin(a * 2.5)) * 3.0))
                elif k == 5:          # strap: grass, reed, cycad leaflet
                    wd = min(u * 9.0 + 0.45, 1.0) * (1.0 - max(u - 0.35, 0.0) / 0.65) ** 0.7
                    vein = abs(np.sin(v * 9.0))
                elif k == 6:          # heart
                    wd = (1.0 - u) ** 0.65 * min((u * 7.0) ** 0.5, 1.0) * 1.05
                    vein = abs(np.sin((u * 6.5 - av * 2.6) * np.pi))
                elif k == 7:          # round lobe (clover, petals)
                    wd = np.sqrt(max(1.0 - (u * 2.0 - 1.1) ** 2 / 1.21, 0.0)) * (1.0 - 0.18 * np.exp(-((u - 1.0) / 0.1) ** 2))
                    vein = abs(np.sin((u * 5.0 - av * 1.2) * np.pi))
                else:                 # fern pinna: toothed on both sides, broad foot
                    saw = 1.0 - abs(((u * 11.0 + 0.3 * av) % 1.0) * 2.0 - 1.0)
                    wd = (1.0 - u) ** 0.55 * min(0.75 + u * 3.0, 1.0) * (0.72 + 0.28 * saw)
                    vein = abs(np.sin((u * 11.0 - av * 0.9) * np.pi))
                if av > wd:
                    if not (u < 0.14 and av * W < 0.0028 and k != 5):
                        continue
                e = av / max(wd, 0.05)
                mid = np.exp(-(v * W * 0.5 / (0.02 * W + 0.0005)) ** 2)
                z = z_[n] + tilt[n] * u * L + curl[n] * u * u * L + cup[n] * v * v * W * 0.5 + 0.025 * W * np.sin(u * 15.0 + n) * av
                if z <= h[iy, ix]:
                    continue
                grain = perlin(u * 8.0 + n * 7.3, v * 3.0 + n * 3.1, seed)
                spot = perlin(u * 2.6 + n * 1.3, v * 1.7 - n * 2.1, seed + 5)
                mc = min(max(0.5 + 1.0 * spot, 0.0), 1.0)
                f = (0.90 + 0.16 * grain) * (0.86 + 0.14 * (1.0 - (1.0 - vein) ** 5)) * (1.0 - 0.14 * e ** 4) + 0.20 * mid
                for q in range(3):
                    c[iy, ix, q] = (c1[n, q] * (1.0 - mc) + c2[n, q] * mc) * f
                h[iy, ix] = z + 0.0004 * mid - 0.0002 * (1.0 - vein) ** 4
                r[iy, ix] = rough[n]
                m[iy, ix] = thick[n]


@njit(cache=True)
def _rods(h, c, r, m, px, clip, xa, wa, xb, wb, ra_, rb_, za, zb, bend, colour, rough, seed):
    for n in range(len(xa)):
        L = np.sqrt((xb[n] - xa[n]) ** 2 + (wb[n] - wa[n]) ** 2) + 1e-9
        ca, sa = (xb[n] - xa[n]) / L, (wb[n] - wa[n]) / L
        seg = min(max(int(abs(bend[n]) * 40) + 1, 1), 24)
        for s in range(seg):
            ta, tb = s / seg, (s + 1) / seg
            oa, ob = bend[n] * L * 4 * ta * (1 - ta), bend[n] * L * 4 * tb * (1 - tb)
            pax, pay = xa[n] + ca * L * ta - sa * oa, wa[n] + sa * L * ta + ca * oa
            pbx, pby = xa[n] + ca * L * tb - sa * ob, wa[n] + sa * L * tb + ca * ob
            r0, r1 = ra_[n] + (rb_[n] - ra_[n]) * ta, ra_[n] + (rb_[n] - ra_[n]) * tb
            rm = max(r0, r1, px)
            x0, x1 = max(int((min(pax, pbx) - rm) / px), int(clip[n, 0])), min(int((max(pax, pbx) + rm) / px) + 1, int(clip[n, 2]))
            y0, y1 = max(int((min(pay, pby) - rm) / px), int(clip[n, 1])), min(int((max(pay, pby) + rm) / px) + 1, int(clip[n, 3]))
            ex, ey = pbx - pax, pby - pay
            l2 = ex * ex + ey * ey + 1e-14
            for iy in range(y0, y1):
                for ix in range(x0, x1):
                    dx, dy = (ix + 0.5) * px - pax, (iy + 0.5) * px - pay
                    t = min(max((dx * ex + dy * ey) / l2, 0.0), 1.0)
                    qx, qy = dx - t * ex, dy - t * ey
                    d = np.sqrt(qx * qx + qy * qy)
                    rad = max(r0 + (r1 - r0) * t, px * 0.62)
                    if d > rad:
                        continue
                    o = np.sqrt(max(1.0 - (d / rad) ** 2, 0.0))
                    tt = ta + (tb - ta) * t
                    z = za[n] + (zb[n] - za[n]) * tt + rad * o
                    if z <= h[iy, ix]:
                        continue
                    fib = perlin(tt * L / max(rad, 0.0005) * 0.3 + n * 3.7, d / rad * 1.5 + n * 1.9, seed)
                    f = 0.84 + 0.26 * fib + 0.14 * o
                    for q in range(3):
                        c[iy, ix, q] = colour[n, q] * f
                    h[iy, ix] = z
                    r[iy, ix] = rough[n]
                    m[iy, ix] = 0.25


class Sheet:
    """One square atlas layer. Cards are rectangles in 0..1 of the finished picture, v measured from the top like in the game."""

    def __init__(self, seed, res=1024, sup=2, base="#4c5a2c"):
        self.n = res * sup
        self.sup = sup
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.h = np.full((self.n, self.n), DEEP, np.float32)
        self.c = np.zeros((self.n, self.n, 3), np.float32) + hexes(base)[0]
        self.r = np.full((self.n, self.n), 0.7, np.float32)
        self.m = np.zeros((self.n, self.n), np.float32)
        self.cards = {}

    def card(self, name, rect, width_m):
        """Opens a card; following parts use its own metres: x from -width/2 to width/2, w from 0 (foot) upwards."""
        self.flush()
        u0, v0, u1, v1 = rect
        self.px = width_m / ((u1 - u0) * self.n)
        self.ox, self.oy = (u0 + u1) * 0.5 * self.n * self.px, (1.0 - v1) * self.n * self.px
        pad = 3 * self.sup
        self.clip = [u0 * self.n + pad, (1 - v1) * self.n + 1, u1 * self.n - pad, (1 - v0) * self.n - pad]
        self.height = (v1 - v0) * self.n * self.px
        self.cards[name] = dict(rect=list(rect), width=width_m, height=self.height)
        self.L, self.R = [], []
        return self

    def leaf(self, x, w, yaw, length, width, z=0.0, tilt=0.0, curl=0.0, cup=0.0, kind=1, c1=None, c2=None, rough=0.55, thick=1.0):
        self.L.append((x + self.ox, w + self.oy, yaw, length, width, z, tilt, curl, cup, kind, c1, c1 if c2 is None else c2, rough, thick))

    def rod(self, xa, wa, xb, wb, ra, rb, za=0.0, zb=0.0, bend=0.0, colour=None, rough=0.85):
        self.R.append((xa + self.ox, wa + self.oy, xb + self.ox, wb + self.oy, ra, rb, za, zb, bend, colour, rough))

    def flush(self):
        if getattr(self, "L", None):
            f = list(zip(*self.L))
            a = [np.asarray(v, np.float64) for v in f]
            cl = np.tile(np.asarray(self.clip, np.float64), (len(a[0]), 1))
            _leaves(self.h, self.c, self.r, self.m, self.px, cl, *a[:9], a[9].astype(np.int64), a[10], a[11], a[12], a[13], self.seed)
        if getattr(self, "R", None):
            f = list(zip(*self.R))
            a = [np.asarray(v, np.float64) for v in f]
            cl = np.tile(np.asarray(self.clip, np.float64), (len(a[0]), 1))
            _rods(self.h, self.c, self.r, self.m, self.px, cl, *a, self.seed + 9)
        self.L, self.R = [], []

    def finish(self, ao_radius=0.05, ao_power=0.9, relief=1.0):
        """-> albedo + coverage, normal xy + roughness + light that shines through"""
        self.flush()
        k = self.sup
        solid = self.h > DEEP * 0.5
        h = np.where(solid, self.h, -0.02)
        flip = h[::-1]
        ao = horizon_ao(wrap_blur(flip, 0.8).astype(np.float32), self.px, ao_radius)[::-1]
        ao = np.clip(ao, 0, 1) ** ao_power
        col = self.c * (0.42 + 0.58 * ao)[..., None]
        # colour and height run on under the transparent rim, otherwise mip levels get a dark seam
        from scipy import ndimage
        idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
        col = col[idx[0], idx[1]]
        hh = np.where(solid, self.h, self.h[idx[0], idx[1]])
        nrm = normal_xy(wrap_blur(hh, 0.9), self.px, relief, 1.3)
        nrm[..., 1] *= -1                                  # w runs up, the picture down
        a = np.concatenate([srgb(downsample(col, k)), downsample(solid.astype(np.float32), k)[..., None]], -1)[::-1]
        b = np.concatenate([downsample(nrm, k) * 0.5 + 0.5, downsample(self.r[idx[0], idx[1]], k)[..., None], downsample(self.m[idx[0], idx[1]] * (0.35 + 0.65 * ao), k)[..., None]], -1)[::-1]
        return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), (np.clip(b, 0, 1) * 255 + 0.5).astype(np.uint8)
