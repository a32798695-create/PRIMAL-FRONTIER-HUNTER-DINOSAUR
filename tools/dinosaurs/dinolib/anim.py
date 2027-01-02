"""Poses over time. A clip is described by named channels (pelvis, spine, neck, tail, jaw ...) and by targets for the feet;
solve() turns them into bone rotations with inverse kinematics, so whatever the body does, planted feet stay planted.

Angles are degrees in author space: pitch lifts the nose, yaw turns to the right, roll leans to the right. Lengths are in hip
heights (H), so clips can be shared between animals of any size."""
from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from .curves import normalize, smoothstep
from .gltf import C, quat

FPS = 30


def rot(pitch=0.0, yaw=0.0, roll=0.0):
    """Rotation matrices (F, 3, 3): roll first, then pitch, then yaw."""
    p, y, r = np.broadcast_arrays(*[np.radians(np.atleast_1d(np.asarray(a, float))) for a in (pitch, yaw, roll)])
    o, z = np.ones_like(p), np.zeros_like(p)
    cp, sp, cy, sy, cr, sr = np.cos(p), np.sin(p), np.cos(y), np.sin(y), np.cos(r), np.sin(r)
    m = lambda *a: np.stack([np.stack(a[:3], -1), np.stack(a[3:6], -1), np.stack(a[6:], -1)], -2)
    return m(cy, z, -sy, z, o, z, sy, z, cy) @ m(cp, -sp, z, sp, cp, z, z, z, o) @ m(o, z, z, z, cr, -sr, z, sr, cr)


def rotvec(R):
    """Rotation vector (axis times angle, radians) of matrices (F, 3, 3)."""
    q = quat(R)
    q = np.where(q[:, 3:] < 0, -q, q)
    s = np.linalg.norm(q[:, :3], axis=1)
    a = 2 * np.arctan2(s, q[:, 3])
    return q[:, :3] * np.where(s > 1e-9, a / np.maximum(s, 1e-9), 2.0)[:, None]


def from_rotvec(v):
    a = np.linalg.norm(v, axis=1)
    k = v / np.maximum(a, 1e-9)[:, None]
    x, y, z = k.T
    o = np.zeros_like(x)
    K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2)
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


def blend_rot(A, B, t):
    """Rotation A moved by the share t towards B."""
    return A @ from_rotvec(rotvec(np.swapaxes(A, 1, 2) @ B) * np.broadcast_to(t, len(A))[:, None])


def mul(M, v):
    return np.einsum("...ij,...j->...i", M, v)


def keys(t, pts, loop=None):
    """Smooth curve through (time, value) pairs without overshoot; loop: length of a cycle."""
    if np.isscalar(pts):
        return np.full(len(t), float(pts))
    a = np.array(pts, float)
    if loop:
        a = a[np.argsort(a[:, 0])]
        a = np.concatenate([a - (loop, 0), a, a + (loop, 0)])
        a = a[np.append(True, np.diff(a[:, 0]) > 1e-6)]
    if len(a) == 1:
        return np.full(len(t), a[0, 1])
    return PchipInterpolator(a[:, 0], a[:, 1], extrapolate=False)(np.clip(t, a[0, 0], a[-1, 0]))


def follow(x, lag, fps=FPS, loop=False, damping=0.55):
    """Spring that follows x with delay and slight overshoot (x: (F,) in any unit, lag in seconds)."""
    x = np.asarray(x, float)
    w = 1.0 / max(lag, 1e-3)
    y, v = x[0], 0.0
    n, sub, dt = len(x), 8, 1.0 / fps / 8
    out = np.zeros(n)
    for _ in range(4 if loop else 1):
        m = n - 1 if loop else n
        for i in range(m):
            target0, target1 = x[i], x[min(i + 1, n - 1)]
            out[i] = y
            if i == n - 1:
                break
            for s in range(sub):
                xt = target0 + (target1 - target0) * (s / sub)
                v += dt * (w * w * (xt - y) - 2 * damping * w * v)
                y += dt * v
    if loop:
        out[-1] = out[0]
    return out


@dataclass
class Limb:
    """Rest geometry of a leg: root joint, middle joint, ankle, ball, pivot (front edge that stays on the ground last)."""
    root: np.ndarray
    knee: np.ndarray
    ankle: np.ndarray
    ball: np.ndarray
    toe: np.ndarray
    bones: tuple
    sign: float
    tip: float = 0.0        # how far the claws reach beyond the pivot


@dataclass
class Feet:
    """Target of one foot: pivot position (F, 3) in metres, heel lift, yaw and toe angles in degrees. fold: preferred change of
    the metatarsal angle; free: 0 planted in the world .. 1 carried by the body (position given in body space)."""
    pos: np.ndarray
    heel: np.ndarray
    yaw: np.ndarray
    toes: np.ndarray
    fold: np.ndarray
    free: np.ndarray
    contact: np.ndarray = None


class _Info(dict):
    """Facts about a clip (length, natural speed, step times ...)."""


@dataclass
class Baked:
    rot: np.ndarray
    pos: np.ndarray
    move: np.ndarray
    scale: dict
    D: np.ndarray = None
    P: np.ndarray = None
    info: dict = field(default_factory=dict)


class Body:
    """One animal ready to be posed."""

    def __init__(self, rig, spec, model=None, quadruped=False, sc=None):
        self.rig, self.spec, self.quad, self.sc = rig, spec, quadruped, sc
        self.ix = rig.index
        self.H = float(spec["leg"]["hip"][1])
        pick = lambda p: [n for n in rig.names if n.startswith(p)]
        self.spine, self.neck, self.tail = pick("spine_"), pick("neck_"), pick("tail_")
        self.legs = {}
        g, a = spec["leg"], spec["arm"]
        for s, m in (("R", np.ones(3)), ("L", np.array([1, 1, -1.0]))):
            q = lambda d, k: np.asarray(d[k], float) * m
            self.legs["H" + s] = Limb(q(g, "hip"), q(g, "knee"), q(g, "ankle"), q(g, "ball"), q(g, "toe"),
                                      tuple(n + "." + s for n in ("thigh", "shin", "metatarsal", "foot", "toes")), m[2],
                                      float(np.linalg.norm(q(g, "tip") - q(g, "toe"))) * 1.3)
            if quadruped:
                self.legs["F" + s] = Limb(q(a, "shoulder"), q(a, "elbow"), q(a, "wrist"), q(a, "knuckle"), q(a, "tip"),
                                          tuple(n + "." + s for n in ("upperarm", "forearm", "hand", "fingers")), m[2])
        self.model = model
        if model is not None:
            rng = np.random.default_rng(0)
            v = np.concatenate([model.v] + [p.v for p in model.parts])
            w = np.concatenate([model.weights] + [p.weights for p in model.parts])
            k = rng.permutation(len(v))[:2600]
            from .rig import mirror_weights
            self.sv = np.concatenate([v[k], v[k] * (1, 1, -1)])
            self.sw = np.concatenate([w[k], mirror_weights(rig, w[k])])

    def rest_feet(self, F):
        out = {}
        for k, l in self.legs.items():
            z = np.zeros(F)
            out[k] = Feet(np.tile(l.toe, (F, 1)), z.copy(), z.copy(), z.copy(), z.copy(), z.copy())
        return out

    # --- solving --------------------------------------------------------------------------------------------------------------
    def solve(self, F, ch, feet=None, loop=False):
        """ch: channel name -> (F,) values. Returns Baked."""
        self.stretch = 0.0
        rig, ix, H = self.rig, self.ix, self.H
        n = len(rig.names)
        D = np.tile(np.eye(3), (F, n, 1, 1))
        P = np.zeros((F, n, 3))
        g = lambda k, d=0.0: np.broadcast_to(np.asarray(ch.get(k, d), float), (F,))
        rest = rig.head

        def child(name, E=None, offset=None):
            i = ix[name]
            p = rig.parent[i]
            P[:, i] = P[:, p] + mul(D[:, p], rest[i] - rest[p]) + (0 if offset is None else mul(D[:, p], offset))
            D[:, i] = D[:, p] if E is None else D[:, p] @ E
            return i

        ip = ix["pelvis"]
        P[:, ix["root"]] = 0
        P[:, ip] = rest[ip] + np.stack([g("f"), g("h"), g("s")], 1) * H
        D[:, ip] = rot(g("pitch"), g("yaw"), g("roll"))
        m = len(self.spine)
        for j, b in enumerate(self.spine):
            w = (1.0 / m)
            child(b, rot(g("sp_pitch") * w, g("sp_yaw") * w, g("sp_roll") * w))
        m = len(self.neck)
        base = np.linspace(1.25, .75, m) / m
        for j, b in enumerate(self.neck):
            u = j / max(m - 1, 1)
            curl = (1 - 2 * u) / max(m / 2, 1)
            lag = ch.get("nk_yaw_wave")
            yaw = g("nk_yaw") * base[j] + (0 if lag is None else lag[:, j])
            child(b, rot(g("nk_pitch") * base[j] + g("nk_curl") * curl, yaw, g("nk_roll") / m))
        ih = ix["head"]
        last = rig.parent[ih]
        child("head")
        level = g("level", 0.0)
        D[:, ih] = blend_rot(D[:, last], rot(np.zeros(F), g("gaze_yaw"), np.zeros(F)), level) @ rot(g("hd_pitch"), g("hd_yaw"), g("hd_roll"))
        closed = -(self.sc.marks["jaw_open_from"] - self.sc.marks["jaw_open_to"]) if self.sc else -16.0
        child("jaw", rot(-closed - g("jaw") if closed < 0 else -g("jaw")))
        tl = len(self.tail)
        for j, b in enumerate(self.tail):
            w = ch.get("tl_w", np.linspace(.8, 1.2, tl) / tl)[j]
            tp = ch["tl_pitch_j"][:, j] if "tl_pitch_j" in ch else 0.0
            ty = ch["tl_yaw_j"][:, j] if "tl_yaw_j" in ch else 0.0
            child(b, rot(-(g("tl_pitch") * w + tp), -(g("tl_yaw") * w + ty), g("tl_roll") * w))
        scale = {}
        if "breath" in ix:
            child("breath")
            b = g("breath")
            scale[ix["breath"]] = np.stack([1 + .055 * b, np.ones(F), 1 + .040 * b], 1)
        if "throat" in ix:
            t = g("throat")
            child("throat", offset=np.stack([0 * t, -t, 0 * t], 1) * .05 * H)
        arms = ("R", "L")
        for s in arms:
            sg = 1.0 if s == "R" else -1.0
            a = lambda k: g(k) + g(k + "." + s)
            child("clavicle." + s, rot(a("clav"), 0, 0))
            if not self.quad:
                child("upperarm." + s, rot(a("arm_pitch"), a("arm_yaw") * sg, a("arm_out") * -sg))
                child("forearm." + s, rot(a("elbow"), a("fore_yaw") * sg, 0))
                child("hand." + s, rot(a("wrist"), 0, 0))
                child("fingers." + s, rot(a("grip"), 0, 0))
        for name, l in self.legs.items():
            self._leg(l, feet[name] if feet else None, D, P, F, loop)
        for s in arms:
            if "eyelid." + s in ix:
                i = ix["eyelid." + s]
                ax = rig.basis[i][:, 0]
                ang = np.radians(self.sc.marks["blink"]) * np.clip(g("blink") + g("blink." + s), 0, 1)
                # The shell turns from the brow forward and down.
                probe = np.cross(ax, normalize(self.sc.marks["eye_axis"] * (1, 1, 1 if s == "R" else -1)))
                sgn = -1.0 if probe[1] > 0 else 1.0
                child("eyelid." + s, from_rotvec(ax[None] * (ang * sgn)[:, None]))
        for name, parent, *_ in self.spec.get("extra", []):
            for b in ([name] if name in ix else [name + ".R", name + ".L"]):
                sg = -1.0 if b.endswith(".L") else 1.0
                k = b.split(".")[0]
                child(b, rot(g(k + "_pitch"), g(k + "_yaw") * sg, g(k + "_roll") * sg))
        return self._bake(D, P, scale, ch)

    def _leg(self, l, ft, D, P, F, loop):
        rig, ix = self.rig, self.ix
        names = l.bones
        i0 = ix[names[0]]
        p = rig.parent[i0]
        root = P[:, p] + mul(D[:, p], rig.head[i0] - rig.head[p])
        if ft is None:
            ft = self.rest_feet(F)["HR"]
            ft.pos = np.tile(l.toe, (F, 1))
        Dp = D[:, ix["pelvis"]] if names[0].startswith("thigh") else D[:, p]
        free = ft.free[:, None]
        # World targets of the foot; the carried part follows the pelvis (or the chest).
        carried = root + mul(Dp, ft.pos - l.root)
        pos = ft.pos * (1 - free) + carried * free
        flat = rot(-ft.heel, ft.yaw * l.sign)
        Df = blend_rot(flat, Dp @ flat, ft.free)
        Dt = blend_rot(rot(ft.toes, ft.yaw * l.sign), Dp @ rot(ft.toes, ft.yaw * l.sign), ft.free)
        ball = pos - mul(Df, l.toe - l.ball)
        L1, L2 = np.linalg.norm(l.knee - l.root), np.linalg.norm(l.ankle - l.knee)
        a0 = normalize(np.cross(l.knee - l.root, l.ankle - l.knee))
        a0 = a0 * np.sign(a0[2] + 1e-9)
        up, fwd = np.array([0, 1.0, 0]), np.array([1.0, 0, 0])
        # Hinge axis turns half with the foot and half with the body.
        half = blend_rot(rot(np.zeros(F), ft.yaw * l.sign), Dp, .5 + .5 * ft.free)
        a = mul(half, a0)
        up_w = up * (1 - free) + mul(Dp, np.tile(up, (F, 1))) * free
        e_up = normalize(up_w - (up_w * a).sum(1, keepdims=True) * a)
        e_back = np.cross(e_up, a)
        e0_up = normalize(up - (up @ a0) * a0)
        e0_back = np.cross(e0_up, a0)
        if e0_back @ fwd > 0:
            e0_back, e_back = -e0_back, -e_back
        m0 = l.ankle - l.ball
        L3, th0, side = np.hypot(m0 @ e0_up, m0 @ e0_back), np.arctan2(m0 @ e0_back, m0 @ e0_up), m0 @ a0
        knee0 = np.arccos(np.clip((L1 ** 2 + L2 ** 2 - ((l.ankle - l.root) ** 2).sum()) / (2 * L1 * L2), -1, 1))
        u0 = normalize(l.ankle - l.root)
        k0 = l.knee - l.root
        bend = np.sign((k0 - (k0 @ u0) * u0) @ np.cross(a0, u0))
        v1, v2 = normalize(l.knee - l.ankle), normalize(l.ball - l.ankle)
        ank0 = np.arccos(np.clip(v1 @ v2, -1, 1))
        # Search the metatarsal angle that keeps knee and ankle closest to their relaxed angles.
        cand = np.radians(np.linspace(-78, 100, 179))
        A = ball[:, None] + L3 * (np.cos(cand)[None, :, None] * e_up[:, None] + np.sin(cand)[None, :, None] * e_back[:, None]) + side * a[:, None]
        r = A - root[:, None]
        d = np.linalg.norm(r, axis=2)
        dc = np.clip(d, abs(L1 - L2) * 1.02 + 1e-4, (L1 + L2) * 0.9995)
        knee = np.arccos(np.clip((L1 ** 2 + L2 ** 2 - dc ** 2) / (2 * L1 * L2), -1, 1))
        u = r / np.maximum(d, 1e-9)[..., None]
        ae = a[:, None] - (a[:, None] * u).sum(2, keepdims=True) * u
        ae = ae / np.linalg.norm(ae, axis=2, keepdims=True)
        c1 = np.clip((L1 ** 2 + dc ** 2 - L2 ** 2) / (2 * L1 * dc), -1, 1)
        K = root[:, None] + L1 * (c1[..., None] * u + (np.sqrt(1 - c1 ** 2) * bend)[..., None] * np.cross(ae, u))
        q1, q2 = normalize(K - A), normalize(ball[:, None] - A)
        ank = np.arccos(np.clip((q1 * q2).sum(2), -1, 1))
        want = th0 + np.radians(ft.fold)[:, None]
        over = np.maximum(d - (L1 + L2) * .985, 0) / (L1 + L2)
        cost = .8 * (knee - knee0) ** 2 + 1.0 * (ank - ank0) ** 2 + (.55 + 2.5 * (np.abs(ft.fold) > 1)[:, None]) * (cand[None] - want) ** 2 \
            + 4000 * over ** 2 + 60 * (A[:, :, 1] < l.ankle[1] * .10) * (1 - free)
        k = cost.argmin(1)
        kk = np.clip(k, 1, len(cand) - 2)
        fr = np.arange(F)
        y0, y1, y2 = cost[fr, kk - 1], cost[fr, kk], cost[fr, kk + 1]
        th = cand[kk] + (cand[1] - cand[0]) * np.clip(.5 * (y0 - y2) / np.maximum(y0 - 2 * y1 + y2, 1e-9), -1, 1)
        if F > 4:
            if loop:
                th = gaussian_filter1d(th[:-1], 1.1, mode="wrap")
                th = np.append(th, th[0])
            else:
                th = gaussian_filter1d(th, 1.1, mode="nearest")
        ankle = ball + L3 * (np.cos(th)[:, None] * e_up + np.sin(th)[:, None] * e_back) + side * a
        r = ankle - root
        d = np.linalg.norm(r, axis=1)
        self.stretch = max(getattr(self, "stretch", 0.0), float((d / (L1 + L2)).max()))
        u = r / d[:, None]
        dc = np.clip(d, abs(L1 - L2) * 1.02 + 1e-4, (L1 + L2) * .9995)
        ae = normalize(a - (a * u).sum(1, keepdims=True) * u)
        c1 = np.clip((L1 ** 2 + dc ** 2 - L2 ** 2) / (2 * L1 * dc), -1, 1)
        K = root + L1 * (c1[:, None] * u + (np.sqrt(1 - c1 ** 2) * bend)[:, None] * np.cross(ae, u))

        def turn(from_a, from_b, to_a, to_b):
            basis = lambda y, x: np.stack([y, x, np.cross(y, x)], -1)
            y0 = normalize(from_b - from_a)
            x0 = normalize(a0 - (a0 @ y0) * y0)
            y = normalize(to_b - to_a)
            x = normalize(ae - (ae * y).sum(1, keepdims=True) * y)
            return basis(y, x) @ basis(y0, x0).T

        put = lambda b, pos_, Db: (P.__setitem__((slice(None), ix[b]), pos_), D.__setitem__((slice(None), ix[b]), Db))
        put(names[0], root, turn(l.root, l.knee, root, K))
        put(names[1], K, turn(l.knee, l.ankle, K, ankle))
        put(names[2], ankle, turn(l.ankle, l.ball, ankle, ball))
        put(names[3], ball, Df)
        if len(names) > 4:
            put(names[4], pos, Dt)

    def _bake(self, D, P, scale, ch):
        rig = self.rig
        F, n = D.shape[:2]
        M = np.einsum("ij,fnjk,nkl->fnil", C, D, rig.basis)
        Pe = P @ C.T
        q, t = np.zeros((F, n, 4)), np.zeros((F, n, 3))
        for i in range(n):
            p = rig.parent[i]
            if p < 0:
                q[:, i], t[:, i] = quat(M[:, i]), Pe[:, i]
            else:
                R = np.swapaxes(M[:, p], 1, 2)
                q[:, i], t[:, i] = quat(R @ M[:, i]), mul(R, Pe[:, i] - Pe[:, p])
            s = np.cumprod(np.concatenate([[1.0], np.where((q[1:, i] * q[:-1, i]).sum(1) < 0, -1.0, 1.0)]))
            q[:, i] *= s[:, None]
        move = np.ptp(t, axis=0).max(1) > 2e-5
        rest_local = np.array([(rig.basis[rig.parent[i]].T @ (rig.head[i] - rig.head[rig.parent[i]])) if rig.parent[i] >= 0 else (C @ rig.head[i]) for i in range(n)])
        move |= np.abs(t[0] - rest_local).max(1) > 2e-5
        return Baked(q, t, move, scale, D, P, _Info(reach=self.stretch))

    def points(self, baked, frames=None, sel=None):
        """Skinned sample points (F, k, 3) in author space."""
        v, w = (self.sv, self.sw) if sel is None else (self.sv[sel], self.sw[sel])
        D, P = (baked.D, baked.P) if frames is None else (baked.D[frames], baked.P[frames])
        off = P - np.einsum("fnij,nj->fni", D, self.rig.head)
        A = np.einsum("kn,fnij->fkij", w, D)
        return np.einsum("fkij,kj->fki", A, v) + np.einsum("kn,fni->fki", w, off)

    def lowest(self, baked, sel=None):
        return self.points(baked, sel=sel)[..., 1].min(1)
