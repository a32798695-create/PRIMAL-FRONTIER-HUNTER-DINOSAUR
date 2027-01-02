"""Curves, moving frames and cross-sections used by the sculpting, rigging and detail code."""
import numpy as np
from scipy.interpolate import Akima1DInterpolator, CubicSpline

from .sdf import N_THETA

ANGLES = np.arange(N_THETA) * (2.0 * np.pi / N_THETA)


def normalize(v, axis=-1):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def interp_rows(t, rows, tq):
    """Interpolates rows (n, ...) given at t to tq without the overshoot of a plain cubic spline."""
    rows = np.asarray(rows, float)
    if len(t) == 2:
        k = ((tq - t[0]) / (t[1] - t[0])).reshape((-1,) + (1,) * (rows.ndim - 1))
        return rows[0] + (rows[1] - rows[0]) * k
    return Akima1DInterpolator(t, rows, method="makima")(np.clip(tq, t[0], t[-1]))


def spline_points(pts, n, closed=False):
    """n points on a smooth curve through pts, evenly spaced along its length."""
    pts = np.asarray(pts, float)
    if len(pts) == 2 and not closed:
        return pts[0] + (pts[1] - pts[0]) * np.linspace(0, 1, n)[:, None]
    if closed:
        pts = np.vstack([pts, pts[:1]])
    chord = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    t = np.concatenate([[0], np.cumsum(np.maximum(chord, 1e-9) ** 0.5)])
    cs = CubicSpline(t, pts, bc_type="periodic" if closed else "natural")
    dense = cs(np.linspace(0, t[-1], max(600, n * 8)))
    s = arc_length(dense)
    sq = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(sq, s, dense[:, k]) for k in range(pts.shape[1])], 1)


def arc_length(pts):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])


def superellipse_radii(w, up, dn, v0, nu, nd):
    """Polar radius tables of egg-shaped sections. v0 is the height of the widest level relative to the centre."""
    w, up, dn, v0, nu, nd = (np.asarray(a, float)[:, None] for a in (w, up, dn, v0, nu, nd))
    c = np.abs(np.cos(ANGLES))[None]
    s = np.sin(ANGLES)[None]
    lo = np.zeros((w.shape[0], N_THETA))
    hi = np.broadcast_to(1.5 * np.maximum(np.maximum(w, up), dn), lo.shape).copy()
    for _ in range(44):
        r = 0.5 * (lo + hi)
        v = r * s - v0
        above = v >= 0.0
        b = np.where(above, up - v0, dn + v0)
        n = np.where(above, nu, nd)
        f = (r * c / w) ** n + (np.abs(v) / b) ** n
        inside = f < 1.0
        lo = np.where(inside, r, lo)
        hi = np.where(inside, hi, r)
    return 0.5 * (lo + hi)


def polygon_radii(half, centre_h):
    """Polar radii of a closed smooth curve through half-section points [(side, height)...] from top to bottom."""
    half = np.asarray(half, float)
    left = half[::-1].copy()
    left[:, 0] *= -1.0
    keep_top = half[0, 0] > 1e-6
    keep_bottom = half[-1, 0] > 1e-6
    ring = np.vstack([half, left[0 if keep_bottom else 1: len(left) if keep_top else len(left) - 1]])
    c = spline_points(ring, 480, closed=True)
    c[:, 1] -= centre_h
    ang = np.unwrap(np.arctan2(c[:, 1], c[:, 0]))
    rad = np.hypot(c[:, 0], c[:, 1])
    if ang[-1] < ang[0]:
        ang, rad = ang[::-1], rad[::-1]
    order = np.argsort(ang, kind="stable")
    ang, rad = ang[order], rad[order]
    ang = np.concatenate([ang - 2 * np.pi, ang, ang + 2 * np.pi])
    rad = np.tile(rad, 3)
    return np.interp(ANGLES, ang, rad) if ang[0] <= 0 <= ang[-1] else np.interp(ANGLES + 2 * np.pi, ang, rad)


class Frame:
    """Similarity transform: local author coordinates -> parent coordinates. Angles in degrees: pitch lifts the nose,
    yaw turns to the right (+side), roll leans to the right."""

    def __init__(self, origin=(0, 0, 0), pitch=0.0, yaw=0.0, roll=0.0, scale=1.0, pivot=(0, 0, 0)):
        p, y, r = np.radians([pitch, yaw, roll])
        cp, sp, cy, sy, cr, sr = np.cos(p), np.sin(p), np.cos(y), np.sin(y), np.cos(r), np.sin(r)
        rp = np.array([[cp, -sp, 0], [sp, cp, 0], [0, 0, 1]])
        ry = np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
        rr = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        self.rot = ry @ rp @ rr
        self.scale = float(scale)
        self.pivot = np.asarray(pivot, float)
        self.origin = np.asarray(origin, float)

    def points(self, p):
        return (np.asarray(p, float) - self.pivot) @ self.rot.T * self.scale + self.origin

    def vectors(self, v):
        return np.asarray(v, float) @ self.rot.T

    def inverse_points(self, p):
        return (np.asarray(p, float) - self.origin) / self.scale @ self.rot + self.pivot


def rotation(pitch=0.0, yaw=0.0, roll=0.0):
    return Frame(pitch=pitch, yaw=yaw, roll=roll).rot
