"""Skeleton from a few anatomical points and skin weights from the same distance field that made the surface.

Right half only: every limb bone exists twice (.R at side > 0 and the mirrored .L); weights are computed for the right half."""
import numpy as np
from numba import njit, prange
from scipy.sparse import coo_matrix, diags

from . import sdf
from .curves import normalize, smoothstep, spline_points

MIRROR = np.array([1.0, 1.0, -1.0])


class Rig:
    def __init__(self):
        self.names, self.parent, self.head, self.tail, self.x = [], [], [], [], []
        self.index = {}

    def add(self, name, parent, head, tail, x=(0, 0, 1)):
        self.index[name] = len(self.names)
        self.names.append(name)
        self.parent.append(self.index[parent] if parent else -1)
        self.head.append(np.asarray(head, float))
        self.tail.append(np.asarray(tail, float))
        self.x.append(np.asarray(x, float))

    def pair(self, name, parent, head, tail, x=(0, 0, 1)):
        """Right and left bone. parent without side suffix is looked up on the same side first."""
        for suffix, m in ((".R", np.ones(3)), (".L", MIRROR)):
            p = parent + suffix if parent + suffix in self.index else parent
            # The lateral axis keeps pointing to the animal's right on both sides, so that pitch has one sign.
            ax = np.asarray(x, float)
            ax = ax if suffix == ".R" else ax * MIRROR * -1.0
            self.add(name + suffix, p, np.asarray(head) * m, np.asarray(tail) * m, ax)

    def finish(self):
        self.head = np.array(self.head)
        self.tail = np.array(self.tail)
        self.parent = np.array(self.parent)
        y = normalize(self.tail - self.head)
        x = np.array(self.x)
        x = normalize(x - (x * y).sum(1, keepdims=True) * y)
        # (f, h, s) is right-handed like (x, y, z) in the engine, so cross products carry over.
        z = np.cross(x, y)
        self.basis = np.stack([x, y, z], 2)
        self.length = np.linalg.norm(self.tail - self.head, axis=1)
        return self

    def mirror_of(self, i):
        n = self.names[i]
        if n.endswith(".R"):
            return self.index[n[:-2] + ".L"]
        if n.endswith(".L"):
            return self.index[n[:-2] + ".R"]
        return i


def centre(loft, f, lift=0.0):
    """Point on the centre line of a loft at forward position f, raised by a share of the extent above it."""
    s = float(loft.station(f=f))
    c = np.array([np.interp(s, np.arange(loft.n), loft.ctr[:, k]) for k in range(3)])
    top = loft.surface(s, 90.0)[0]
    return c + (top - c) * lift


def build(sc, spec):
    """Standard skeleton of all species; see species files for the format of spec."""
    ax = sc.lofts[spec.get("axial", "axial")]
    lift = spec.get("lift", 0.22)
    on = lambda f: centre(ax, f, lift)
    r = Rig()
    hip = np.asarray(spec["leg"]["hip"], float)
    spine, neck, tail = [on(f) for f in spec["spine"]], [on(f) for f in spec["neck"]], [on(f) for f in spec["tail"]]
    head = sc.joints["head"][0]
    jaw = sc.joints["jaw"][0]
    snout = sc.marks["snout"]
    pel = np.array([hip[0], on(hip[0])[1], 0.0])
    r.add("root", "", (0, 0, 0), (1, 0, 0))
    r.add("pelvis", "root", pel, spine[0])
    chain = spine + neck + [head]
    names = [f"spine_{i + 1:02d}" for i in range(len(spine))] + [f"neck_{i + 1:02d}" for i in range(len(neck))]
    for i, n in enumerate(names):
        r.add(n, names[i - 1] if i else "pelvis", chain[i], chain[i + 1])
    r.add("head", names[-1], head, head + (snout - head) * 0.9)
    r.add("jaw", "head", jaw, sc.marks["jaw_tip"])
    tip = [centre(ax, spec["tail_tip"])]
    for i, p in enumerate(tail):
        r.add(f"tail_{i + 1:02d}", f"tail_{i:02d}" if i else "pelvis", p, (tail + tip)[i + 1])
    if "breath" in spec:
        b = np.asarray(spec["breath"]["at"], float)
        r.add("breath", names[spec["breath"].get("bone", 1)], b, b + (0.3, 0, 0))
    if "throat" in spec:
        t = np.asarray(spec["throat"]["at"], float)
        r.add("throat", names[-1], t, t + (0, -0.2, 0))
    g = spec["leg"]
    r.pair("thigh", "pelvis", g["hip"], g["knee"])
    r.pair("shin", "thigh", g["knee"], g["ankle"])
    r.pair("metatarsal", "shin", g["ankle"], g["ball"])
    r.pair("foot", "metatarsal", g["ball"], g["toe"])
    r.pair("toes", "foot", g["toe"], g["tip"])
    a = spec["arm"]
    chest = names[len(spine) - 1]
    r.pair("clavicle", chest, a["scapula"], a["shoulder"])
    r.pair("upperarm", "clavicle", a["shoulder"], a["elbow"])
    r.pair("forearm", "upperarm", a["elbow"], a["wrist"])
    r.pair("hand", "forearm", a["wrist"], a["knuckle"])
    r.pair("fingers", "hand", a["knuckle"], a["tip"])
    if "eyelid" in sc.joints:
        e = sc.joints["eyelid"][0]
        r.pair("eyelid", "head", e, e + sc.marks["eye_axis"] * sc.marks["eye_radius"], sc.marks["lid_axis"])
    for name, parent, h, t, both in spec.get("extra", []):
        (r.pair if both else r.add)(name, parent, h, t)
    assert len(r.names) <= 64, len(r.names)
    return r.finish()


@njit(cache=True, parallel=True)
def nearest_on(p, line, s):
    """Arc length of the closest point on a polyline, distance and segment direction blend index."""
    n, m = p.shape[0], line.shape[0]
    along, dist = np.empty(n), np.empty(n)
    for i in prange(n):
        best, ba = 1e30, 0.0
        for j in range(m - 1):
            ax, ay, az = line[j]
            dx, dy, dz = line[j + 1, 0] - ax, line[j + 1, 1] - ay, line[j + 1, 2] - az
            px, py, pz = p[i, 0] - ax, p[i, 1] - ay, p[i, 2] - az
            l2 = dx * dx + dy * dy + dz * dz
            t = (px * dx + py * dy + pz * dz) / l2
            lo = -1e9 if j == 0 else 0.0
            hi = 1e9 if j == m - 2 else 1.0
            t = min(max(t, lo), hi)
            d = (px - t * dx) ** 2 + (py - t * dy) ** 2 + (pz - t * dz) ** 2
            if d < best:
                best, ba = d, s[j] + t * (s[j + 1] - s[j])
        along[i], dist[i] = ba, np.sqrt(best)
    return along, dist


class Chain:
    """Smooth curve through joints with arc length coordinates."""

    def __init__(self, joints, up=(0, 1, 0), n=90, straight=False):
        j = np.asarray(joints, float)
        if straight:
            q = np.linspace(0, len(j) - 1, n)
            self.line = np.stack([np.interp(q, np.arange(len(j)), j[:, k]) for k in range(3)], 1)
        else:
            self.line = spline_points(j, n)
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.line, axis=0), axis=1))])
        self.at, _ = nearest_on(j, self.line, self.s)
        self.up = np.asarray(up, float)

    def coords(self, p, frame=False):
        """(arc length, angle from `up` towards the right side, radius) and with frame=True the unit vectors along the chain
        and around it."""
        a, d = nearest_on(p, self.line, self.s)
        c = np.stack([np.interp(a, self.s, self.line[:, k]) for k in range(3)], 1)
        t = normalize(np.gradient(self.line, axis=0))
        t = normalize(np.stack([np.interp(a, self.s, t[:, k]) for k in range(3)], 1))
        u = normalize(self.up - (t @ self.up)[:, None] * t)
        s = np.cross(t, u)
        q = p - c
        ang = np.arctan2((q * s).sum(1), (q * u).sum(1))
        if not frame:
            return a, ang, d
        return a, ang, d, t, s * np.cos(ang)[:, None] - u * np.sin(ang)[:, None]


def hat(along, at, width):
    """Partition of unity along a chain: column j is the bone that starts at at[j]; transitions have the given half widths."""
    m = len(at)
    w = np.zeros((len(along), m))
    step = np.stack([smoothstep(at[j] - width[j], at[j] + width[j], along) for j in range(1, m)], 1) if m > 1 else np.zeros((len(along), 0))
    w[:, 0] = 1.0
    for j in range(1, m):
        w[:, j] = w[:, j - 1] * step[:, j - 1]
        w[:, j - 1] -= w[:, j]
    return w


def _smooth(w, v, f, free, rounds, lam=0.5):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    l = 1.0 / np.maximum(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1), 1e-4)
    a = coo_matrix((l, (e[:, 0], e[:, 1])), (len(v), len(v))).tocsr()
    a = diags(1.0 / np.maximum(np.asarray(a.sum(1)).ravel(), 1e-9)) @ a
    lam = (lam * free)[:, None]
    for _ in range(rounds):
        w = w * (1 - lam) + (a @ w) * lam
    return w


def axial_chain(rig):
    """Curve from the tail tip to the snout, the bones along it and where they begin."""
    ix = rig.index
    tails = [n for n in rig.names if n.startswith("tail_")]
    order = tails[::-1] + ["pelvis"] + [n for n in rig.names if n.startswith("spine_")] + [n for n in rig.names if n.startswith("neck_")]
    joints = [rig.tail[ix[tails[-1]]]] + [rig.head[ix[t]] for t in tails[::-1]] + [rig.head[ix[n]] for n in order[len(tails) + 1:]] \
        + [rig.head[ix["head"]], rig.tail[ix["head"]]]
    chain = Chain(joints, n=220)
    # Tail bones run backwards, so a tail bone ends at its own joint and the pelvis reaches from the tail base to the spine.
    return chain, order + ["head"], np.concatenate([[chain.at[0]], chain.at[1:len(tails) + 1], chain.at[len(tails) + 1:-1]])


def weights(sc, program, rig, spec, v, f):
    """Dense weights (vertices, bones) of the right half."""
    ix = rig.index
    W = np.zeros((len(v), len(rig.names)))
    dist = {k: sdf.eval_points(program, v, sc.regs[k]) for k in ("trunk", "leg", "arm", "head")}
    # Trunk, neck and tail: one long chain from the tail tip to the head.
    chain, names, at = axial_chain(rig)
    a, _, _ = chain.coords(v)
    gap = np.diff(np.append(at, chain.at[-1]))
    width = np.array([0.48 * min(gap[max(j - 1, 0)], gap[j]) for j in range(len(at))])
    axial = hat(a, at, width)
    for j, n in enumerate(names):
        W[:, ix[n]] += axial[:, j]

    # Head and jaw.
    hs = sc.marks["head_scale"]
    gh = smoothstep(-0.07 * hs, 0.07 * hs, dist["trunk"] - dist["head"])
    hinge = rig.head[ix["jaw"]]
    q = v - hinge
    rad = np.hypot(q[:, 0], q[:, 1])
    ang = np.degrees(np.arctan2(q[:, 1], q[:, 0]))
    split = spec.get("jaw_split", 0.5) * (sc.marks["jaw_open_from"] + sc.marks["jaw_open_to"]) if "jaw_split" in spec \
        else 0.5 * (sc.marks["jaw_open_from"] + sc.marks["jaw_open_to"])
    soft = 3.0 + 26.0 * np.exp(-rad / (0.16 * hs))
    wj = 1.0 - smoothstep(-1, 1, (ang - split) / soft)
    wj *= smoothstep(-178, -80, np.where(ang > 120, ang - 360, ang)) * smoothstep(0.02 * hs, 0.20 * hs, rad)
    head_part = gh * (1 - wj)
    jaw_part = gh * wj
    W *= (1 - gh)[:, None]
    W[:, ix["head"]] += head_part
    W[:, ix["jaw"]] += jaw_part

    # Limbs.
    def limb(reg, bones, points, soft_k, wide, top=(-0.35, 0.35)):
        d = soft_k
        g = smoothstep(-d, d, dist["trunk"] - dist[reg])
        ch = Chain(points, straight=True)
        al, _, _ = ch.coords(v)
        l0 = ch.at[1] - ch.at[0]
        g = g * smoothstep(top[0] * l0, top[1] * l0, al)
        # Both legs meet at the middle line, so their influence ends there; free toes near the line are not concerned.
        g = g * np.maximum(smoothstep(0.0, abs(points[1][2]) * 0.55, v[:, 2]), smoothstep(d, 3 * d, dist["trunk"]))
        g = np.where(dist[reg] > 3.0 * d, 0.0, g)
        gaps = np.diff(ch.at)
        wid = np.array([wide * min(gaps[max(j - 1, 0)], gaps[min(j, len(gaps) - 1)]) for j in range(len(bones))])
        h = hat(al, ch.at[:len(bones)], wid)
        W[:] = W * (1 - g)[:, None]
        for j, n in enumerate(bones):
            W[:, ix[n + ".R"]] += g * h[:, j]
        return g

    g, arm = spec["leg"], spec["arm"]
    limb("leg", ["thigh", "shin", "metatarsal", "foot", "toes"], [g[k] for k in ("hip", "knee", "ankle", "ball", "toe", "tip")],
         spec.get("leg_soft", 0.14), 0.34, spec.get("leg_top", (-0.35, 0.35)))
    limb("arm", ["upperarm", "forearm", "hand", "fingers"], [arm[k] for k in ("shoulder", "elbow", "wrist", "knuckle", "tip")],
         spec.get("arm_soft", 0.06), 0.36, spec.get("arm_top", (-0.35, 0.35)))
    # Shoulder blade: glides with the upper arm.
    sh = spec.get("shoulder", {})
    r0 = sh.get("radius", 0.3)
    _, ds = nearest_on(v, np.array([arm["scapula"], arm["shoulder"]], float), np.array([0.0, 1.0]))
    lo, hi = np.array(arm["scapula"], float), np.array(arm["shoulder"], float)
    t = np.clip(((v - lo) @ (hi - lo)) / ((hi - lo) @ (hi - lo)), 0, 1)
    ds = np.linalg.norm(v - (lo + t[:, None] * (hi - lo)), axis=1)
    gs = sh.get("amount", 0.55) * (1 - smoothstep(0.35 * r0, r0, ds)) * smoothstep(0, abs(hi[2]) * 0.6, v[:, 2])
    limb_sum = sum(W[:, ix[n + ".R"]] for n in ("upperarm", "forearm", "hand", "fingers"))
    gs = gs * (1 - limb_sum)
    W = W * (1 - gs)[:, None]
    W[:, ix["clavicle.R"]] += gs

    free = 1.0 - 0.85 * smoothstep(0.10 * hs, 0.35 * hs, rad) * gh
    W = _smooth(W, v, f, free, spec.get("smooth", 7))
    if "breath" in spec:
        b = spec["breath"]
        d = (v - np.asarray(b["at"], float)) / np.asarray(b["size"], float)
        g = b.get("amount", 0.8) * np.exp(-1.2 * (d * d).sum(1))
        parent = rig.parent[ix["breath"]]
        near = [parent, parent - 1, parent + 1]
        take = W[:, near].sum(1) * g
        W[:, near] *= (1 - g)[:, None]
        W[:, ix["breath"]] += take
    if "throat" in spec:
        b = spec["throat"]
        d = (v - np.asarray(b["at"], float)) / np.asarray(b["size"], float)
        g = b.get("amount", 0.7) * np.exp(-1.6 * (d * d).sum(1)) * (1 - gh * 0.8)
        W *= (1 - g)[:, None]
        W[:, ix["throat"]] += g
    return limit(W)


def limit(W, count=4):
    """Keeps the strongest bones per vertex and normalises."""
    cut = np.sort(W, axis=1)[:, -count][:, None]
    W = np.where(W >= np.maximum(cut, 1e-4), W, 0.0)
    return W / W.sum(1, keepdims=True)


def mirror_weights(rig, W):
    """Weights of the left half from those of the right half."""
    m = np.array([rig.mirror_of(i) for i in range(len(rig.names))])
    return W[:, m]
