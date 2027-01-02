"""What the painters of all species work with: a context with body coordinates per point, and the common region maps."""
import numpy as np

from .curves import normalize, smoothstep
from .noise import fbm, perlin, ridged
from .rig import Chain, axial_chain

GROUPS = {
    "head": ("head", "eyelid"), "jaw": ("jaw",), "neck": ("neck_", "throat"), "trunk": ("spine_", "pelvis", "breath"), "tail": ("tail_",),
    "thigh": ("thigh",), "shin": ("shin",), "meta": ("metatarsal",), "foot": ("foot", "toes"),
    "shoulder": ("clavicle",), "upperarm": ("upperarm",), "forearm": ("forearm",), "hand": ("hand", "fingers")}


def groups(rig, W):
    """Region masks per vertex from the skin weights."""
    out = {}
    for g, keys in GROUPS.items():
        cols = [i for i, n in enumerate(rig.names) if n.startswith(keys)]
        out[g] = W[:, cols].sum(1) if cols else np.zeros(len(W))
    return out


class Coords:
    """Curves of one animal that turn a point into (along, around) coordinates."""

    def __init__(self, sc, rig, spec):
        self.sc, self.spec = sc, spec
        self.axial, _, _ = axial_chain(rig)
        ix = rig.index
        g, a = spec["leg"], spec["arm"]
        self.leg = Chain([g[k] for k in ("hip", "knee", "ankle", "ball", "toe", "tip")], up=(1, 0, 0), straight=True)
        self.arm = Chain([a[k] for k in ("shoulder", "elbow", "wrist", "knuckle", "tip")], up=(1, 0, 0), straight=True)
        # Landmarks along the axis, in metres from the tail tip.
        names = ["pelvis", "spine_01", "neck_01", "head"]
        self.at = {n: float(self.axial.coords(rig.head[ix[n]][None])[0][0]) for n in names}
        self.size = float(spec["leg"]["hip"][1])


class Ctx:
    def __init__(self, co: Coords, p, n, g):
        self.co, self.p, self.n, self.g = co, p, n, g
        self.sc = co.sc
        self.size = co.size                                   # hip height, a handy measure of scale
        self.along, self.ang, self.rad, t0, r0 = co.axial.coords(p, True)
        self.leg_s, self.leg_a, self.leg_r, t1, r1 = co.leg.coords(p, True)
        self.arm_s, self.arm_a, self.arm_r, t2, r2 = co.arm.coords(p, True)
        self.leg = np.clip(g["thigh"] + g["shin"] + g["meta"] + g["foot"], 0, 1)
        self.arm = np.clip(g["upperarm"] + g["forearm"] + g["hand"], 0, 1)
        ax = np.clip(1 - self.leg - self.arm, 0, 1)
        self.axial = ax
        around = r0 * ax[:, None] + r1 * (self.leg * smoothstep(.1, .8, g["shin"] + g["meta"] + g["foot"] + .6 * g["thigh"]))[:, None] + r2 * self.arm[:, None]
        self.around = normalize(around - (around * n).sum(1, keepdims=True) * n)
        self.tangent = normalize(np.cross(n, self.around))
        # 0 on the spine, 1 on the belly; on the limbs 0 outside and 1 inside.
        a = np.abs(self.ang) / np.pi
        under = smoothstep(.15, -.75, n[:, 1])
        self.belly = ax * np.clip(.72 * a + .28 * under, 0, 1) + self.leg * np.clip(.42 - .42 * n[:, 2] + .1 * under, 0, 1) \
            + self.arm * np.clip(.42 - .42 * n[:, 2] + .1 * under, 0, 1)
        fr = self.sc.marks.get("head_frame")
        self.hp = fr.inverse_points(p) if fr is not None else p
        self.head = np.clip(g["head"] + g["jaw"], 0, 1)
        self.edge = None
        self.rnd = None

    # --- helpers for painters -------------------------------------------------------------------------------------
    def noise(self, freq, octaves=3, seed=0):
        """Noise in body space; freq in features per metre (one number or three)."""
        return fbm(self.p * np.asarray(freq, float), octaves, seed)

    def near(self, mark, r0, r1):
        """1 within r0 of a named point, 0 beyond r1."""
        q = self.sc.marks[mark] if isinstance(mark, str) else np.asarray(mark, float)
        return 1.0 - smoothstep(r0, r1, np.linalg.norm(self.p - q, axis=1))

    def ring_noise(self, along, around, octaves=2, seed=0, kind=ridged):
        """Noise stretched around the body or limb: along, around in features per metre."""
        out = np.zeros(len(self.p), np.float32)
        for s, a, r, w in ((self.along, self.ang, self.rad, self.axial), (self.leg_s, self.leg_a, self.leg_r, self.leg),
                           (self.arm_s, self.arm_a, self.arm_r, self.arm)):
            on = w > 0.01
            if not on.any():
                continue
            rr = np.maximum(r[on], 0.02)
            q = np.stack([s[on] * along, np.cos(a[on]) * rr * around, np.sin(a[on]) * rr * around], 1)
            out[on] += w[on] * kind(q, octaves, seed)
        return out


def mix(a, b, t):
    t = np.asarray(t)
    return np.asarray(a, np.float32) * (1 - t[:, None]) + np.asarray(b, np.float32) * t[:, None]


def ramp(t, stops):
    """Colour ramp: stops = [(t, (r, g, b))...]"""
    ts = [s[0] for s in stops]
    c = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(t, ts, c[:, k]) for k in range(3)], 1).astype(np.float32)


def scale_map(c, base, back=1.5, belly=1.25, face=0.55, limb=0.9, hand=0.62, throat=0.6, tail=0.9):
    """Cell radius in metres by region, starting from the size on the flank."""
    g = c.g
    b = c.belly
    r = np.full(len(c.p), 1.0)
    r = r * (1 + (back - 1) * smoothstep(.34, .05, b) * (1 - c.leg) * (1 - c.arm))
    r = r * (1 + (belly - 1) * smoothstep(.72, .95, b) * (1 - c.leg) * (1 - c.arm) * (1 - c.head))
    lower = np.clip(g["shin"] * .4 + g["meta"] + g["foot"], 0, 1)
    r = r * (1 + (limb - 1) * np.clip(g["shin"] + g["thigh"], 0, 1)) * (1 + (hand - 1) * np.clip(lower + g["hand"] + .7 * g["forearm"], 0, 1))
    r = r * (1 + (throat - 1) * g["neck"] * smoothstep(.55, .85, b))
    r = r * (1 + (face - 1) * smoothstep(.25, .75, c.head))
    r = r * (1 + (tail - 1) * g["tail"] * smoothstep(.0, 1., 1 - c.along / c.co.at["pelvis"]))
    r = r * (1 - .45 * c.near("eye", 1.1 * c.sc.marks["eye_radius"], 2.6 * c.sc.marks["eye_radius"]))
    return base * r


def aspect_map(c, belly=2.4, toes=2.2):
    """Scales are stretched across the belly and across the top of the toes and the front of the shank (scutes)."""
    g = c.g
    b = c.belly
    a = 1.12 + (belly - 1.12) * smoothstep(.80, .95, b) * np.clip(g["trunk"] + .7 * g["tail"] + .8 * g["neck"], 0, 1) * (1 - c.leg) * (1 - c.arm)
    front = np.cos(c.leg_a)
    top = np.clip(g["foot"] * smoothstep(.15, .7, c.n[:, 1]) + g["meta"] * smoothstep(.3, .85, front), 0, 1)
    return a + (toes - 1.12) * top


def wrinkles(c, amp, fine=26.0, seed=11):
    """Small creases around neck, joints and inner limbs. Returns height in metres (negative inside the creases)."""
    g = c.g
    joint = np.zeros(len(c.p))
    at = c.co.leg.at
    for k, w in ((1, .30), (2, .22)):
        joint += c.leg * np.exp(-((c.leg_s - at[k]) / (w * (at[k] - at[k - 1]))) ** 2)
    joint += c.arm * .8 + g["neck"] * .55 + g["shoulder"] * .5 + .35 * g["thigh"]
    joint += .25 * g["trunk"] + .35 * g["tail"]
    joint = np.clip(joint, 0, 1.2)
    k = 1.0 / c.size
    r = c.ring_noise(fine * k * 1.0, fine * k * .22, 2, seed) * .6 + c.ring_noise(fine * k * 2.3, fine * k * .55, 2, seed + 7) * .4
    return -amp * joint * np.clip(r, 0, 1) ** 2
