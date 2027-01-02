"""2D and 3D curve helpers: filleted polygons, smooth interpolation, sweep paths."""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline


def arc(cx, cy, r, a0, a1, n=8):
    """Points on an arc, angles in degrees."""
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + r * np.cos(t), cy + r * np.sin(t)) for t in a]


def fillet(points, default_r=0.0, seg=5):
    """Rounds the corners of a closed polygon. points: (x, y) or (x, y, radius[, segments])."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else default_r, p[3] if len(p) > 3 else seg) for p in points]
    n = len(pts)
    out = []
    for i in range(n):
        p0 = np.array(pts[i - 1][:2], float)
        p1 = np.array(pts[i][:2], float)
        p2 = np.array(pts[(i + 1) % n][:2], float)
        r, s = pts[i][2], int(pts[i][3])
        if r <= 1e-7:
            out.append(tuple(p1))
            continue
        a, b = p0 - p1, p2 - p1
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        cosang = np.clip(np.dot(a, b), -1, 1)
        half = np.arccos(cosang) * 0.5
        if half > np.pi / 2 - 1e-3:
            out.append(tuple(p1))
            continue
        d = min(r / np.tan(half), la * 0.499, lb * 0.499)
        rr = d * np.tan(half)
        t0, t1 = p1 + a * d, p1 + b * d
        bis = a + b
        bis /= np.linalg.norm(bis)
        c = p1 + bis * (rr / np.sin(half))
        v0, v1 = t0 - c, t1 - c
        a0 = np.arctan2(v0[1], v0[0])
        da = np.arctan2(v0[0] * v1[1] - v0[1] * v1[0], np.dot(v0, v1))
        for k in range(s + 1):
            t = a0 + da * k / s
            out.append((c[0] + rr * np.cos(t), c[1] + rr * np.sin(t)))
    return out


def spline2(points, n=48, closed=False):
    """Smooth curve through 2D points, resampled evenly."""
    p = np.array(points, float)
    if closed:
        p = np.vstack([p, p[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    cs = CubicSpline(d, p, bc_type="periodic" if closed else "natural")
    t = np.linspace(0, d[-1], n + (1 if closed else 0))
    q = cs(t)
    return [tuple(x) for x in (q[:-1] if closed else q)]


def spline3(points, n=32):
    """Smooth 3D path through points, resampled evenly by arc length."""
    p = np.array(points, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    cs = CubicSpline(d, p, bc_type="natural")
    fine = cs(np.linspace(0, d[-1], n * 8))
    fd = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
    t = np.linspace(0, fd[-1], n)
    return np.stack([np.interp(t, fd, fine[:, k]) for k in range(3)], axis=1)


class Track1D:
    """Monotone (no overshoot) interpolation through (position, value) pairs."""

    def __init__(self, pairs):
        pairs = sorted(pairs)
        self.x = np.array([p[0] for p in pairs], float)
        self.y = np.array([p[1] for p in pairs], float)
        self.f = PchipInterpolator(self.x, self.y) if len(pairs) > 1 else None

    def __call__(self, x):
        if self.f is None:
            return np.full_like(np.asarray(x, float), self.y[0])
        return self.f(np.clip(x, self.x[0], self.x[-1]))


def superellipse(hw, hh, n_top=2.0, n_bot=2.0, count=28, start=0.0):
    """Cross-section ring (x, z), counter-clockwise seen from behind (+Y into the page). Exponent 2 = ellipse, 4+ = boxy."""
    out = []
    for i in range(count):
        a = start + 2 * np.pi * i / count
        c, s = np.cos(a), np.sin(a)
        n = n_top if s >= 0 else n_bot
        x = np.sign(c) * abs(c) ** (2.0 / n) * hw
        z = np.sign(s) * abs(s) ** (2.0 / n) * hh
        out.append((x, z))
    return out
