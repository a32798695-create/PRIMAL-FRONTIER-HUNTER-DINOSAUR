"""Authoring layer on top of sdf.py: species files describe anatomy with these calls.

Coordinates are (forward, up, right) in metres. Frames can be stacked (sc.local(frame)), so a head is authored in its own
space. Registers are named; the final shape is whatever ends up in the register "body".
"""
from contextlib import contextmanager

import numpy as np

from . import sdf
from .curves import (ANGLES, Frame, arc_length, interp_rows, normalize, polygon_radii, rotation, spline_points,
                     superellipse_radii)

COLUMN_DEFAULTS = {"s": 0.0, "v": 0.0, "nu": 2.0, "nd": 2.0, "c": 0.5, "tw": 0.0}


class Loft:
    """Evaluated generalised cylinder; keeps what strokes, rigging and painting need later."""

    def __init__(self, name, ctr, tan, up, side, rad, key_f=None):
        self.name = name
        self.ctr, self.tan, self.up, self.side, self.rad = ctr, tan, up, side, rad
        self.length = arc_length(ctr)
        self.n = len(ctr)
        step = np.diff(ctr, axis=0)
        seg = np.maximum(0.5 * ((step * tan[:-1]).sum(1) + (step * tan[1:]).sum(1)), 1e-6)
        self.seg = np.append(seg, seg[-1])

    def station(self, f=None, t=None):
        """Fractional station where the centre line passes forward coordinate f, or at fraction t of its length."""
        if t is not None:
            return np.interp(np.asarray(t, float) * self.length[-1], self.length, np.arange(self.n))
        x = self.ctr[:, 0]
        o = np.argsort(x)
        return np.interp(np.asarray(f, float), x[o], np.arange(self.n)[o])

    def surface(self, station, angle_deg, lift=0.0):
        """Point on the surface; angle 0 = right flank, 90 = back, -90 = belly."""
        s = np.atleast_1d(np.asarray(station, float))
        a = np.atleast_1d(np.asarray(angle_deg, float)) * np.pi / 180.0
        s, a = np.broadcast_arrays(s, a)
        idx = np.arange(self.n)
        lerp = lambda arr: np.stack([np.interp(s, idx, arr[:, k]) for k in range(3)], 1)
        i = np.clip(s.astype(int), 0, self.n - 2)
        t = s - i
        x = np.mod(a, 2 * np.pi) / (2 * np.pi) * sdf.N_THETA
        j = x.astype(int) % sdf.N_THETA
        q = x - np.floor(x)
        j2 = (j + 1) % sdf.N_THETA
        r0 = self.rad[i, j] * (1 - q) + self.rad[i, j2] * q
        r1 = self.rad[i + 1, j] * (1 - q) + self.rad[i + 1, j2] * q
        r = r0 * (1 - t) + r1 * t + lift
        return lerp(self.ctr) + (r * np.cos(a))[:, None] * lerp(self.side) + (r * np.sin(a))[:, None] * lerp(self.up)


class Sculpt:
    def __init__(self, name="animal"):
        self.name = name
        self.regs = {}
        self.ops = []
        self.frames = []
        self.lofts = {}
        self.joints = {}
        self.hard = []
        self.marks = {}
        self.curves = {}
        self._loft_rows = []
        self._loft_count = 0
        self._ridge_rows = []
        self._ridge_count = 0
        self._eb = []
        self._sheets = []
        self._reg = "body"

    # --- frames ----------------------------------------------------------------------------------------------------
    @contextmanager
    def local(self, frame: Frame):
        self.frames.append(frame)
        yield frame
        self.frames.pop()

    @contextmanager
    def into(self, reg):
        old, self._reg = self._reg, reg
        yield
        self._reg = old

    def _p(self, pts):
        pts = np.asarray(pts, float)
        for fr in reversed(self.frames):
            pts = fr.points(pts)
        return pts

    def _v(self, v):
        v = np.asarray(v, float)
        for fr in reversed(self.frames):
            v = fr.vectors(v)
        return v

    @property
    def _scale(self):
        return float(np.prod([fr.scale for fr in self.frames])) if self.frames else 1.0

    def _reg_id(self, name):
        if name not in self.regs:
            self.regs[name] = len(self.regs)
            assert len(self.regs) <= sdf.N_REGS, "too many registers"
        return self.regs[name]

    def _op(self, kind, reg, mode, start, count, source, centre, radius, k, crease, extra=0.0, extra2=0.0):
        cd, cw = crease if crease else (0.0, 1.0)
        s = self._scale if kind != sdf.MERGE else 1.0
        self.ops.append(([kind, self._reg_id(reg or self._reg), mode, start, count, source],
                         [*centre, radius, k * s, cd * s, max(cw * s, 1e-6), extra, extra2]))

    # --- named points ------------------------------------------------------------------------------------------------
    def joint(self, name, point, tail=None, roll_hint=None):
        """Bone head position for the rig (and optionally the tail of an end bone)."""
        self.joints[name] = (self._p(point), None if tail is None else self._p(tail))

    def mark(self, name, point):
        self.marks[name] = self._p(point)
        return self.marks[name]

    # --- solids ------------------------------------------------------------------------------------------------------
    def loft(self, name, columns, rows, n=72, up=(0, 1, 0), plane=None, k=0.1, mode=sdf.UNION, crease=None, reg=None,
             cap=1.0):
        """Table of stations. Columns: f h s position; w up dn half width and extents above and below the centre (r sets
        all three); top bottom (c) instead of h up dn; v height of the widest level as a fraction (-1..1) of dn/up;
        nu nd (n) exponents above and below it: 2 ellipse, 1.5 keeled, 3 boxy; tw twist in degrees.
        plane: fixed normal of all sections (otherwise they stand perpendicular on the centre line).
        cap: length of the rounded ends relative to the thinnest radius there (one number or start and end)."""
        cols = columns.split()
        data = {c: np.array([row[i] for row in rows], float) for i, c in enumerate(cols)}
        m = len(rows)
        for c, d in COLUMN_DEFAULTS.items():
            data.setdefault(c, np.full(m, d))
        if "n" in data:
            data["nu"] = data["nd"] = data["n"]
        if "top" in data:
            data["h"] = data["bottom"] + (data["top"] - data["bottom"]) * data["c"]
            data["up"] = data["top"] - data["h"]
            data["dn"] = data["h"] - data["bottom"]
        if "r" in data:
            for c in ("w", "up", "dn"):
                data.setdefault(c, data["r"])
        data.setdefault("dn", data["up"] if "up" in data else data["w"])
        data.setdefault("up", data["w"])
        ctr = np.stack([data["f"], data["h"], data["s"]], 1)
        t = arc_length(ctr)
        dense_t = np.linspace(0, t[-1], n * 6)
        # Chord-length cubic for the centre line: smoothest path, the radii keep the makima spline.
        dense = interp_rows(t, ctr, dense_t) if m < 4 else spline_points(ctr, n * 6)
        al = arc_length(dense)
        sq = np.linspace(0, al[-1], n)
        c = np.stack([np.interp(sq, al, dense[:, i]) for i in range(3)], 1)
        # Parameter of each new station in terms of the original rows.
        keys = np.array([al[np.argmin(np.linalg.norm(dense - p, axis=1))] for p in ctr])
        keys[0], keys[-1] = 0.0, al[-1]
        keys = np.maximum.accumulate(keys + np.arange(m) * 1e-9)
        sec = {q: interp_rows(keys, data[q], sq) for q in ("w", "up", "dn", "v", "nu", "nd", "tw")}
        v0 = np.where(sec["v"] >= 0, sec["v"] * sec["up"], sec["v"] * sec["dn"]) * 0.98
        rad = superellipse_radii(sec["w"], sec["up"], sec["dn"], v0, sec["nu"], sec["nd"])
        return self._add_loft(name, c, rad, up, plane, sec["tw"], k, mode, crease, reg, cap)

    def net(self, name, stations, n=72, centre=0.5, k=0.1, mode=sdf.UNION, crease=None, reg=None, plane=(1, 0, 0),
            up=(0, 1, 0), tip=None, back=None):
        """Loft from half-section control points: stations = [(f, [(side, height) top .. bottom])...], the same number of
        points everywhere. Sections stand in planes of constant f. tip / back = (f, height): the net closes round there."""
        fs = [float(s[0]) for s in stations]
        pts = [np.array(s[1], float) for s in stations]

        def closing(point, neighbour_f, neighbour):
            p = np.zeros_like(neighbour)
            p[:, 1] = point[1]
            ghost = 2.0 * p - neighbour
            return [(point[0], p), (neighbour_f, ghost)]

        lo = hi = 0
        if tip is not None:
            for f, q in closing(tip, fs[-1], pts[-1]):
                fs.append(f)
                pts.append(q)
            hi = 1
        if back is not None:
            for f, q in closing(back, fs[lo], pts[lo]):
                fs.insert(0, f)
                pts.insert(0, q)
            lo = 1
        fs, pts = np.array(fs), np.array(pts)
        step = np.sqrt(np.diff(fs) ** 2 + (np.diff(pts, axis=0) ** 2).sum(-1).mean(1))
        t = np.concatenate([[0], np.cumsum(step)])
        m = len(t)
        eps = 0.001 * (t[-1] - t[0])
        tq = np.linspace(t[lo] + (eps if lo else 0), t[m - 1 - hi] - (eps if hi else 0), n)
        fq = interp_rows(t, fs, tq)
        dense = interp_rows(t, pts, tq)
        fq = np.maximum.accumulate(fq + np.arange(n) * 1e-7)
        h = dense[:, -1, 1] + (dense[:, 0, 1] - dense[:, -1, 1]) * centre
        rad = np.stack([polygon_radii(dense[i], h[i]) for i in range(n)])
        c = np.stack([fq, h, np.zeros(n)], 1)
        return self._add_loft(name, c, rad, up, plane, np.zeros(n), k, mode, crease, reg, (0.3 if back else 1.0, 0.3 if tip else 1.0))

    def _add_loft(self, name, c, rad, up, plane, twist, k, mode, crease, reg, cap=1.0):
        cap = np.broadcast_to(cap, (2,))
        n = len(c)
        if plane is None:
            tan = normalize(np.gradient(c, axis=0))
        else:
            tan = np.tile(normalize(plane), (n, 1))
        hint = np.tile(np.asarray(up, float), (n, 1)) if np.ndim(up) == 1 else np.asarray(up, float)
        u = normalize(hint - (hint * tan).sum(1, keepdims=True) * tan)
        side = np.cross(tan, u)
        a = np.radians(twist)[:, None]
        u, side = u * np.cos(a) + side * np.sin(a), side * np.cos(a) - u * np.sin(a)
        scale = self._scale
        c, tan, u, side = self._p(c), self._v(tan), self._v(u), self._v(side)
        rad = rad * scale
        loft = Loft(name, c, tan, u, side, rad)
        self.lofts[name] = loft
        start = self._loft_count
        self._loft_rows.append(loft)
        self._loft_count += n
        lo, hi = c.min(0), c.max(0)
        mid = 0.5 * (lo + hi)
        rb = float((np.linalg.norm(c - mid, axis=1) + rad.max(1)).max())
        self._op(sdf.LOFT, reg, mode, start, n, 0, mid, rb, k, crease, cap[0], cap[1])
        return loft

    def ellipsoid(self, c, r, k=0.1, pitch=0.0, yaw=0.0, roll=0.0, mode=sdf.UNION, crease=None, reg=None):
        idx, ctr, rb = self._ellipsoid_row(c, r, pitch, yaw, roll)
        self._op(sdf.ELLIPSOID, reg, mode, idx, 1, 0, ctr, rb, k, crease)
        return ctr

    def bump(self, c, r, height, pitch=0.0, yaw=0.0, roll=0.0, reg=None):
        """Raises (or with negative height lowers) the skin inside an ellipsoid."""
        idx, ctr, rb = self._ellipsoid_row(c, r, pitch, yaw, roll)
        self._op(sdf.BUMP, reg, 0, idx, 1, 0, ctr, rb, 0.0, None, height * self._scale)

    def _ellipsoid_row(self, c, r, pitch, yaw, roll):
        r = np.broadcast_to(np.asarray(r, float), (3,)) * self._scale
        ctr = self._p(c)
        axes = self._v(rotation(pitch, yaw, roll).T)
        self._eb.append([*ctr, *axes.ravel(), *r])
        return len(self._eb) - 1, ctr, float(r.max())

    def ridge(self, pts, r, height, n=20, reg=None, smooth=True):
        """Stroke along pts; r and height may be single numbers or one value per point. Negative height = groove."""
        pts = np.atleast_2d(np.asarray(pts, float))
        m = len(pts)
        r = np.broadcast_to(np.asarray(r, float), (m,))
        height = np.broadcast_to(np.asarray(height, float), (m,))
        if m == 1:
            pts, r, height = np.vstack([pts, pts + 1e-5]), np.repeat(r, 2), np.repeat(height, 2)
        if smooth and m > 2:
            t = arc_length(pts)
            q = spline_points(pts, n)
            tq = np.linspace(0, t[-1], n)
            r, height, pts = interp_rows(t, r, tq), interp_rows(t, height, tq), q
        self._ridge(self._p(pts), r * self._scale, height * self._scale, reg)

    def _ridge(self, pts, r, height, reg):
        start = self._ridge_count
        self._ridge_rows.append(np.column_stack([pts, r, height, normalize(np.gradient(pts, axis=0))]))
        self._ridge_count += len(pts)
        mid = 0.5 * (pts.min(0) + pts.max(0))
        rb = float((np.linalg.norm(pts - mid, axis=1) + r).max())
        self._op(sdf.RIDGE, reg, 0, start, len(pts), 0, mid, rb, 0.0, None)

    def stroke(self, loft, path, r, height, n=20, reg=None, lift=0.0):
        """Ridge drawn on the surface of a loft: path = [(station, angle)...]; station from loft.station(...)."""
        path = np.asarray(path, float)
        t = np.linspace(0, 1, len(path))
        tq = np.linspace(0, 1, n)
        q = interp_rows(t, path, tq)
        along = lambda v: interp_rows(np.linspace(0, 1, np.size(v)), np.atleast_1d(v), tq) if np.size(v) > 1 else np.full(n, v)
        r, height = along(r), along(height)
        pts = loft.surface(q[:, 0], q[:, 1], lift)
        self._ridge(pts, r * self._scale, height * self._scale, reg)

    def sheet(self, name, origin, u, v, u_range, v_range, offset, half, outline, rounding=0.03, k=0.05, nu=96, nv=64,
              mode=sdf.UNION, crease=None, reg=None):
        """Curved plate in the plane (u, v): offset, half thickness and signed outline distance are functions of (U, V)."""
        uu = np.linspace(*u_range, nu)
        vv = np.linspace(*v_range, nv)
        U, V = np.meshgrid(uu, vv, indexing="ij")
        s = self._scale
        tab = np.stack([np.broadcast_to(np.asarray(f(U, V), float), U.shape) for f in (offset, half, outline)], -1) * s
        o = self._p(origin)
        ua, va = normalize(self._v(u)), normalize(self._v(v))
        na = np.cross(ua, va)
        hdr = [*o, *ua, *va, *na, u_range[0] * s, (uu[1] - uu[0]) * s, v_range[0] * s, (vv[1] - vv[0]) * s]
        inside = tab[..., 2] < 0.2 * s
        world = o + U[..., None] * s * ua + V[..., None] * s * va + tab[..., :1] * na
        pts = world[inside] if inside.any() else world.reshape(-1, 3)
        mid = 0.5 * (pts.min(0) + pts.max(0))
        rb = float(np.linalg.norm(pts - mid, axis=1).max() + tab[..., 1].max() + 0.02)
        self._sheets.append((hdr, tab))
        self._op(sdf.SHEET, reg, mode, len(self._sheets) - 1, 1, 0, mid, rb, k, crease, rounding * s)

    def plane(self, point, normal, k=0.03, mode=sdf.SUBTRACT, reg=None):
        """Removes the half space behind the plane (the side opposite to normal)."""
        ctr, nrm = self._p(point), normalize(self._v(normal))
        self._eb.append([*ctr, *nrm, *np.zeros(6), 1.0, 1.0, 1.0])
        self._op(sdf.PLANE, reg, mode, len(self._eb) - 1, 1, 0, ctr, 0.0, k, None)

    def merge(self, source, into="body", k=0.1, mode=sdf.UNION, crease=None):
        self._op(sdf.MERGE, into, mode, 0, 0, self._reg_id(source), (0, 0, 0), 0.0, k, crease)

    # --- result ------------------------------------------------------------------------------------------------------
    def compile(self):
        opi = np.array([o[0] for o in self.ops], np.int64)
        opf = np.array([o[1] + [0.0] for o in self.ops], float)
        own = opf[:, 4] + np.where(opf[:, 5] != 0.0, 3.0 * opf[:, 6], 0.0)
        onward = {}
        for i in range(len(opi) - 1, -1, -1):
            if opi[i, 0] == sdf.MERGE:
                onward[opi[i, 5]] = max(onward.get(opi[i, 5], 0.0), own[i] + onward.get(opi[i, 1], 0.0))
        opf[:, 9] = own + np.array([onward.get(r, 0.0) for r in opi[:, 1]])
        cat = lambda rows, w: np.concatenate(rows) if rows else np.zeros((1, w))
        lofts = self._loft_rows
        dims, tabs, start = [], [], 0
        for hdr, tab in self._sheets:
            dims.append([tab.shape[0], tab.shape[1], start])
            tabs.append(tab.reshape(-1, 3))
            start += tab.shape[0] * tab.shape[1]
        return sdf.Program(
            opi, opf, cat([l.ctr for l in lofts], 3), cat([l.tan for l in lofts], 3), cat([l.up for l in lofts], 3),
            cat([l.side for l in lofts], 3), np.concatenate([l.seg for l in lofts]), cat([l.rad for l in lofts], sdf.N_THETA), cat(self._ridge_rows, 8),
            np.array(self._eb, float) if self._eb else np.zeros((1, 15)),
            np.array([h for h, _ in self._sheets], float) if self._sheets else np.zeros((1, 16)),
            np.array(dims, np.int64) if dims else np.zeros((1, 3), np.int64), cat(tabs, 3))
