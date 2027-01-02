"""Stocks, fore-ends and grips as lofted cross-sections."""
import math

import numpy as np

from .curves import Track1D
from .mesh import Shape, loft


def _adaptive(ys, rows, tol):
    """Keeps only the stations that matter (Douglas-Peucker over all section parameters at once)."""
    keep = {0, len(ys) - 1}
    stack = [(0, len(ys) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        t = ((ys[a + 1:b] - ys[a]) / (ys[b] - ys[a]))[:, None]
        err = np.abs(rows[a + 1:b] - (rows[a] * (1 - t) + rows[b] * t)).max(1)
        k = int(err.argmax())
        if err[k] > tol:
            m = a + 1 + k
            keep.add(m)
            stack += [(a, m), (m, b)]
    return sorted(keep)


class StockForm:
    """Describes a stock by curves over Y. All are lists of (y, value) pairs, metres.

    top, bottom   upper and lower outline in side view
    width         full width
    mid           0..1, height of the widest point between bottom and top
    n_top, n_bot  section exponents: 2 = round, 3-4 = boxy
    cast          sideways offset of the whole section
    """

    def __init__(self, top, bottom, width, mid=0.55, n_top=2.3, n_bot=2.2, cast=0.0):
        self.top, self.bottom, self.width = (self._t(v) for v in (top, bottom, width))
        self.mid, self.n_top, self.n_bot, self.cast = (self._t(v) for v in (mid, n_top, n_bot, cast))

    @staticmethod
    def _t(v):
        return Track1D(v) if isinstance(v, (list, tuple)) else Track1D([(0.0, v), (1e-3, v)])

    def ring(self, y, count=32, grow=0.0):
        zt, zb, hw = float(self.top(y)) + grow, float(self.bottom(y)) - grow, float(self.width(y)) / 2 + grow
        zc = zb + (zt - zb) * float(self.mid(y))
        nt, nb, cx = float(self.n_top(y)), float(self.n_bot(y)), float(self.cast(y))
        out = []
        for i in range(count):
            a = 2 * math.pi * (i + 0.5) / count
            c, s = math.cos(a), math.sin(a)
            n, h = (nt, zt - zc) if s >= 0 else (nb, zc - zb)
            x = math.copysign(abs(c) ** (2.0 / n), c) * hw
            z = math.copysign(abs(s) ** (2.0 / n), s) * h
            out.append((cx + x, y, zc + z))
        return out

    def mesh(self, y0, y1, mat="walnut", count=32, tol=0.00035, samples=220, round_front=0.0, round_rear=0.0):
        """Lofts between two stations. round_front / round_rear close the ends with a soft radius."""
        ys = np.linspace(y0, y1, samples)
        rows = np.stack([self.top(ys), self.bottom(ys), self.width(ys) * 0.5, self.mid(ys) * 0.02, self.n_top(ys) * 0.002,
                         self.n_bot(ys) * 0.002, self.cast(ys)], axis=1)
        keep = _adaptive(ys, rows, tol)
        rings = [self.ring(float(ys[i]), count) for i in keep]
        if round_front > 0:
            rings = rings[:-1] + self._round(rings[-1], round_front, 1)
        if round_rear > 0:
            rings = self._round(rings[0], round_rear, -1)[::-1] + rings[1:]
        return loft(rings, mat)

    @staticmethod
    def _round(ring, r, sign):
        p = np.array(ring)
        c = p.mean(0)
        out = []
        ext = np.abs(p - c).max(0)
        for a in np.linspace(0, math.pi / 2, 6):
            inset = r * (1 - math.cos(a))
            k = np.array([max(0.05, 1 - inset / max(ext[0], 1e-6)), 1.0, max(0.05, 1 - inset / max(ext[2], 1e-6))])
            q = c + (p - c) * k
            q[:, 1] += sign * (r * math.sin(a) - r)
            out.append([tuple(x) for x in q])
        return out


def butt_cut(shape, y_mid, z_mid, slope=0.06, curve=0.0, height=0.13):
    """Tilts and hollows the rear face: y += slope * dz + curve * dz^2 near the butt."""
    def fn(v):
        k = np.clip((y_mid + 0.05 - v[:, 1]) / 0.05, 0, 1)
        dz = (v[:, 2] - z_mid)
        v[:, 1] += k * (slope * dz + curve * (dz / height * 2) ** 2)
        return v
    return shape.warp(fn)


def pad(form, y, thickness, mat="rubber", grow=0.0006, count=32, bulge=0.0, grooves=0, spacer=None, spacer_t=0.0018):
    """Recoil pad or butt plate continuing the stock outline behind station y."""
    rings = []
    shapes = []
    y0 = y
    if spacer:
        a, b = form.ring(y, count, 0.0002), form.ring(y, count, 0.0002)
        b = [(p[0], p[1] - spacer_t, p[2]) for p in b]
        shapes.append(loft([a, b], spacer))
        y0 = y - spacer_t
    base = np.array(form.ring(y, count, grow))
    base[:, 1] = y0
    c = base.mean(0)
    levels = [(0.0, 0.0), (thickness * 0.12, 0.0)]
    for g in range(grooves):
        t = 0.25 + 0.45 * g / max(grooves - 1, 1)
        levels += [(thickness * t, 0.0), (thickness * (t + 0.02), 0.0011), (thickness * (t + 0.06), 0.0011), (thickness * (t + 0.08), 0.0)]
    levels += [(thickness * 0.82, 0.0002), (thickness * 0.94, 0.0016), (thickness, 0.0048)]
    for d, inset in levels:
        ext = np.abs(base - c).max(0)
        k = np.array([1 - inset / ext[0], 1.0, 1 - inset / ext[2]])
        q = c + (base - c) * k
        q[:, 1] = y0 - d - bulge * (1 - ((q[:, 2] - c[2]) / ext[2]) ** 2) * (d / thickness)
        rings.append([tuple(p) for p in q])
    body = loft(rings, mat)
    return body.join(*shapes) if shapes else body


def sleeve(form, y0, y1, mat, grow=0.0010, count=32, edge=0.0008, close=0.0, steps=2):
    """Band, ferrule or tip that follows a stock form from y0 to y1. close > 0 rounds the front end over this length."""
    rings = []
    for y, g in [(y0, 0.0001), (y0 + edge, grow)] + [(y0 + edge + (y1 - y0 - 2 * edge) * i / steps, grow) for i in range(1, steps)] + [(y1 - edge, grow)]:
        rings.append(form.ring(y, count, g))
    if close <= 0:
        rings.append(form.ring(y1, count, 0.0001))
        return loft(rings, mat)
    last = np.array(form.ring(y1 - edge, count, grow))
    c = last.mean(0)
    ext = np.abs(last - c).max(0)
    for a in np.linspace(0, math.pi / 2, 7)[1:]:
        inset = min(close * 1.5, ext[0] * 0.92) * (1 - math.cos(a))
        k = np.array([1 - inset / ext[0], 1.0, 1 - min(inset, ext[2] * 0.92) / ext[2]])
        q = c + (last - c) * k
        q[:, 1] = y1 - edge + close * math.sin(a)
        rings.append([tuple(v) for v in q])
    return loft(rings, mat)


def bump(shape, center, radii, height, side=-1, sharp=1.0):
    """Raises a soft swelling (cheek piece, palm swell) on one side. center/radii in (y, z)."""
    cy, cz = center
    ry, rz = radii

    def fn(v):
        m = (v[:, 0] * side) > 0.002
        d = ((v[:, 1] - cy) / ry) ** 2 + ((v[:, 2] - cz) / rz) ** 2
        k = np.clip(1 - d, 0, 1)
        k = k * k * (3 - 2 * k)
        v[m, 0] += side * height * (k[m] ** sharp)
        return v
    return shape.warp(fn)


def pistol_grip(top, bottom, w_top=0.030, w_bot=0.032, d_top=0.045, d_bot=0.050, mat="polymer", n=3.0, count=28, rows=14, swell=0.003,
                finger=0.0, cap=0.004):
    """Free-standing pistol grip. top/bottom: (y, z) of the axis ends. d is the depth along Y."""
    t0, t1 = np.array(top, float), np.array(bottom, float)
    ax = (t1 - t0) / np.linalg.norm(t1 - t0)
    fwd = np.array([-ax[1], ax[0]])
    if fwd[0] < 0:
        fwd = -fwd
    rings = []
    ts = list(np.linspace(0, 1, rows))
    for t in ts + [1.0 + cap * 0.4 / np.linalg.norm(t1 - t0), 1.0 + cap / np.linalg.norm(t1 - t0)]:
        over = max(0.0, t - 1.0) * np.linalg.norm(t1 - t0)
        tt = min(t, 1.0)
        c = t0 + (t1 - t0) * t
        hw = (w_top + (w_bot - w_top) * tt) / 2 + swell * math.sin(tt * math.pi) * 0.5
        hd = (d_top + (d_bot - d_top) * tt) / 2 + swell * math.sin(tt * math.pi * 0.9) * 0.4
        shrink = 0.0 if over == 0 else (0.0012 if over < cap * 0.7 else 0.0045)
        hw, hd = hw - shrink, hd - shrink
        ring = []
        for i in range(count):
            a = 2 * math.pi * (i + 0.5) / count
            cc, s = math.cos(a), math.sin(a)
            x = math.copysign(abs(cc) ** (2.0 / n), cc) * hw
            d = math.copysign(abs(s) ** (2.0 / n), s) * hd
            if finger > 0 and s > 0.2:
                d -= finger * (0.5 + 0.5 * math.cos(tt * math.pi * 6.0)) * s
            ring.append((x, c[0] + fwd[0] * d, c[1] + fwd[1] * d))
        rings.append(ring)
    return loft(rings, mat)
