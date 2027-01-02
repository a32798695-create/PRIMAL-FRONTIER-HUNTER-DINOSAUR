"""Choreography of weapon animations. A Clip moves the whole gun, its parts and both hands and is baked to sparse linear keys.

All numbers are in gun space (metres, X right, Y muzzle, Z up), angles in degrees about these axes:
rot = (pitch: + muzzle up, roll: + top leans right, yaw: + muzzle left).
Hands always rest on a *hold* (Gun.hold). A hold may belong to a moving part; then the hand travels with the part.
"""
import math

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as R

FPS = 60
GODOT = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)

EASE = {
    "lin": lambda u: u,
    "io": lambda u: u * u * u * (10 - 15 * u + 6 * u * u),
    "out": lambda u: 1 - (1 - u) ** 3,
    "in": lambda u: u * u * u,
    # fast start, stops with a small overshoot: springy parts
    "snap": lambda u: 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2,
    # accelerates into a hard stop
    "slam": lambda u: u ** 2.4,
}


def _rot(e):
    return R.from_euler("YXZ", [e[1], e[0], e[2]], degrees=True)


class Clip:
    def __init__(self, gun, name, length, loop=False):
        self.gun, self.name, self.length, self.loop = gun, name, length, loop
        self._body, self._kicks, self._parts, self._hands = [], [], {}, {"R": [], "L": []}
        self._show, self._cues, self._squeeze = {}, [], []
        gun.clips[name] = self

    # --- authoring --------------------------------------------------------------------------------
    def body(self, t, pos=(0, 0, 0), rot=(0, 0, 0)):
        """Pose of the whole gun relative to its carrying position; a smooth curve runs through all keys."""
        self._body.append((t, *pos, *rot))
        return self

    def kick(self, t, pos=(0, 0, 0), rot=(0, 0, 0), freq=8.0, damp=11.0):
        """Damped shake after an impact (bolt stop, magazine seated)."""
        self._kicks.append((t, np.array([*pos, *rot], float), freq, damp))
        return self

    def part(self, name, t, pos=(0, 0, 0), rot=(0, 0, 0), ease="io"):
        """Key of one or several parts (list). ease describes the way from the previous key to this one."""
        for n in [name] if isinstance(name, str) else name:
            assert n in self.gun.parts, n
            self._parts.setdefault(n, []).append((t, np.array(pos, float), np.array(rot, float), ease))
        return self

    def hand(self, side, t, hold, ease="io", arc=(0, 0, 0), pose=None, spread=None):
        """The hand arrives at the hold at time t. arc bulges the way there."""
        h = self.gun.holds[hold]
        self._hands[side].append((t, hold, ease, np.array(arc, float), pose or h["pose"], h["spread"] if spread is None else spread))
        return self

    def show(self, part, t, on):
        for n in [part] if isinstance(part, str) else part:
            self._show.setdefault(n, []).append((t, bool(on)))
        return self

    def cue(self, t, name):
        self._cues.append((t, name))
        return self

    def squeeze(self, t, v):
        """Index finger on the trigger, 0..1"""
        self._squeeze.append((t, v))
        return self

    # --- evaluation -------------------------------------------------------------------------------
    def _part_pose(self, name, t):
        """Translation and rotation of a part at time t, relative to its rest."""
        keys = self._parts.get(name)
        if not keys:
            return np.zeros(3), R.identity()
        keys = sorted(keys, key=lambda k: k[0])
        if t <= keys[0][0]:
            k = keys[0]
            return k[1], _rot(k[2])
        for a, b in zip(keys, keys[1:]):
            if t <= b[0]:
                u = EASE[b[3]](np.clip((t - a[0]) / max(b[0] - a[0], 1e-6), 0, 1))
                return a[1] + (b[1] - a[1]) * u, _rot(a[2] + (b[2] - a[2]) * u)
        return keys[-1][1], _rot(keys[-1][2])

    def _hold_pose(self, hold, t):
        h = self.gun.holds[hold]
        pos, rot = h["pos"], R.from_matrix(h["rot"])
        if h["part"]:
            d, q = self._part_pose(h["part"], t)
            piv = self.gun.parts[h["part"]].pivot
            pos, rot = piv + d + q.apply(pos - piv), q * rot
        return pos, rot

    def _hand_pose(self, side, t):
        keys = self._hands[side]
        if t <= keys[0][0]:
            return self._hold_pose(keys[0][1], t)
        for a, b in zip(keys, keys[1:]):
            if t <= b[0]:
                u = EASE[b[2]](np.clip((t - a[0]) / max(b[0] - a[0], 1e-6), 0, 1))
                p0, r0 = self._hold_pose(a[1], t)
                p1, r1 = self._hold_pose(b[1], t)
                step = (r0.inv() * r1).as_rotvec() * u
                return p0 + (p1 - p0) * u + b[3] * math.sin(math.pi * u), r0 * R.from_rotvec(step)
        return self._hold_pose(keys[-1][1], t)

    def bake(self, parts_used):
        """Dictionary for the JSON file. parts_used: every part that moves in any clip, so that each clip defines its full state."""
        n = max(2, int(round(self.length * FPS)) + 1)
        ts = np.linspace(0, self.length, n)
        tracks = {}
        # whole gun
        b = np.zeros((n, 6))
        if self._body:
            keys = np.array(sorted(self._body), float)
            if keys[0][0] > 0:
                keys = np.vstack([[0] * 7, keys])
            if keys[-1][0] < self.length:
                keys = np.vstack([keys, [self.length, *([0] * 6)]])
            pad0, pad1 = keys[0].copy(), keys[-1].copy()
            pad0[0] -= 1.0
            pad1[0] += 1.0
            keys = np.vstack([pad0, keys, pad1])
            b = PchipInterpolator(keys[:, 0], keys[:, 1:])(ts)
            b = gaussian_filter1d(b, 1.1, axis=0, mode="nearest")
        for t0, amp, f, d in self._kicks:
            dt = np.maximum(ts - t0, 0)
            b += amp[None] * (np.exp(-d * dt) * np.sin(2 * math.pi * f * dt))[:, None]
        # a shake that is still running at the end must not pop
        if self._kicks:
            fade = np.clip((self.length - ts) / 0.08, 0, 1)
            rest = b[-1].copy() if not self._body else np.array(sorted(self._body)[-1][1:], float) * (sorted(self._body)[-1][0] >= self.length - 1e-6)
            b = rest + (b - rest) * fade[:, None]
        tracks["ViewPose"] = self._pack(ts, b[:, :3], [_rot(r) for r in b[:, 3:]], 1.2e-4, 0.05)
        for name in parts_used:
            poses = [self._part_pose(name, t) for t in ts]
            piv = self.gun.parts[name].pivot
            tracks["Model/" + name] = self._pack(ts, np.array([p[0] + piv for p in poses]), [p[1] for p in poses], 1.5e-4, 0.15)
        for side in "RL":
            if not self._hands[side]:
                self._hands[side].append((0.0, self.gun.rest_holds[side], "io", np.zeros(3), self.gun.holds[self.gun.rest_holds[side]]["pose"], 0.0))
            self._hands[side].sort(key=lambda k: k[0])
            poses = [self._hand_pose(side, t) for t in ts]
            p = gaussian_filter1d(np.array([q[0] for q in poses]), 0.8, axis=0, mode="nearest")
            tracks["Hand" + side] = self._pack(ts, p, [q[1] for q in poses], 2.5e-4, 0.25)
        d = {"len": self.length, "loop": self.loop, "tracks": tracks, "cues": sorted(self._cues),
             "show": {p: sorted(k) for p, k in self._show.items()}, "squeeze": sorted(self._squeeze), "pose": {}}
        for side in "RL":
            # fingers close shortly before the hand arrives and open right after it leaves
            out, prev = [], None
            for i, (t, hold, _e, _a, pose, spread) in enumerate(self._hands[side]):
                t0 = self._hands[side][i - 1][0] if i else 0.0
                at = t0 + (t - t0) * 0.55
                if prev != (pose, spread):
                    out.append([max(0.0, at), pose, spread])
                    prev = (pose, spread)
            if out:
                out[0][0] = 0.0
            d["pose"][side] = out
        return d

    @staticmethod
    def _pack(ts, pos, rots, tol_p, tol_r):
        q = np.array([r.as_quat() for r in rots])
        for i in range(1, len(q)):
            if np.dot(q[i], q[i - 1]) < 0:
                q[i] = -q[i]
        kp = _reduce(ts, pos, tol_p)
        kr = _reduce(ts, q, math.radians(tol_r) * 0.5)
        gp = pos @ GODOT.T
        gq = np.hstack([q[:, :3] @ GODOT.T, q[:, 3:]])
        rnd = lambda a, d: [round(float(v), d) for v in a]
        return {"pos": [[round(float(ts[i]), 4)] + rnd(gp[i], 5) for i in kp], "rot": [[round(float(ts[i]), 4)] + rnd(gq[i], 5) for i in kr]}


def _reduce(ts, v, tol):
    """Douglas-Peucker on a sampled curve: indices of the keys that are needed for linear interpolation."""
    keep = {0, len(ts) - 1}
    stack = [(0, len(ts) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        u = ((ts[a + 1:b] - ts[a]) / (ts[b] - ts[a]))[:, None]
        err = np.linalg.norm(v[a + 1:b] - (v[a] * (1 - u) + v[b] * u), axis=1)
        k = int(err.argmax())
        if err[k] > tol:
            m = a + 1 + k
            keep.add(m)
            stack += [(a, m), (m, b)]
    k = sorted(keep)
    if len(k) == 2 and np.linalg.norm(v[k[0]] - v[k[1]]) < 1e-7:
        return k[:1]
    return k


def bake_all(gun):
    used = sorted({p for c in gun.clips.values() for p in c._parts})
    shown = sorted({p for c in gun.clips.values() for p in c._show})
    out = {}
    for name, c in gun.clips.items():
        d = c.bake(used)
        for p in shown:
            first = not gun.parts[p].hidden
            d["show"].setdefault(p, [(0.0, first)])
            if d["show"][p][0][0] > 0:
                d["show"][p].insert(0, (0.0, first))
        out[name] = d
    return out
