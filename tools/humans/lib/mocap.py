"""CMU motion capture (free to use, mocap.cs.cmu.edu) carried over to the game rig.

Everything is computed in MakeHuman space (metres, Y up, facing +Z, +X = person's left) as global rotations
`delta * rest`. CMU_DIR points to a git clone of the BVH conversion; single clips are read with `git show`.
"""
import os
import subprocess
from functools import lru_cache

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Rot

from . import mh

CMU = os.environ.get("CMU_DIR", "/home/user/ext/cmu")
FPS = 30

SOURCE = {"hips": "Hips", "spine_01": "LowerBack", "spine_02": "Spine", "spine_03": "Spine1", "neck": "Neck", "head": "Head"}
for _s, _n in (("L", "Left"), ("R", "Right")):
    SOURCE.update({f"clavicle.{_s}": f"{_n}Shoulder", f"upperarm.{_s}": f"{_n}Arm", f"forearm.{_s}": f"{_n}ForeArm", f"hand.{_s}": f"{_n}Hand",
                   f"thigh.{_s}": f"{_n}UpLeg", f"shin.{_s}": f"{_n}Leg", f"foot.{_s}": f"{_n}Foot", f"toes.{_s}": f"{_n}ToeBase"})


WEAPON = "weapon"  # child of the right hand; its axes are those of a weapon's GripR marker
GRIP_IN_HAND = np.array([0.0, 0.088, -0.034])  # bar centre in hand bone space, same as in the first-person solver
GRIP_AXES = np.array([[0.0, -1, 0], [0, 0, -1], [1, 0, 0]])  # marker X = back of the hand, Y = thumb side, Z = towards the wrist


class Bvh:
    def __init__(self, text):
        self.names, self.parents, off = [], [], []
        stack, motion, chan, self.channels = [], False, 0, []
        lines = text.split("\n")
        k = 0
        while k < len(lines):
            p = lines[k].split()
            k += 1
            if not p:
                continue
            if p[0] in ("ROOT", "JOINT"):
                self.names.append(p[1])
                self.parents.append(stack[-1] if stack else -1)
                off.append(None)
                stack.append(len(self.names) - 1)
            elif p[0] == "End":
                stack.append(-2)
            elif p[0] == "OFFSET" and stack[-1] >= 0:
                off[stack[-1]] = [float(x) for x in p[1:4]]
            elif p[0] == "CHANNELS":
                n = int(p[1])
                self.channels.append((chan, p[2: 2 + n]))
                chan += n
            elif p[0] == "}":
                stack.pop()
            elif p[0] == "Frames:":
                frames = int(p[1])
            elif p[0] == "Frame":
                self.dt = float(p[2])
                break
        data = np.array([np.array(ln.split(), dtype=float) for ln in lines[k: k + frames] if ln.strip()])
        self.offsets = np.array(off)
        self.ix = {n: i for i, n in enumerate(self.names)}
        self.root = data[:, :3]
        t, j = len(data), len(self.names)
        g = np.zeros((t, j, 3, 3))
        for i in range(j):
            at, ch = self.channels[i]
            rot = [(at + q, c[0]) for q, c in enumerate(ch) if c.endswith("rotation")]
            r = Rot.from_euler("".join(c for _q, c in rot), data[:, [q for q, _c in rot]], degrees=True).as_matrix()
            g[:, i] = r if self.parents[i] < 0 else g[:, self.parents[i]] @ r
        self.g = g
        pos = np.zeros((t, j, 3))
        for i in range(j):
            pa = self.parents[i]
            pos[:, i] = self.root if pa < 0 else pos[:, pa] + g[:, pa] @ self.offsets[i]
        self.pos = pos


@lru_cache(maxsize=64)
def load(clip):
    s = int(clip.split("_")[0])
    txt = subprocess.run(["git", "-C", CMU, "show", f"HEAD:data/{s:03d}/{clip}.bvh"], check=True, capture_output=True, text=True, timeout=120).stdout
    return Bvh(txt)


def frame(d, z):
    """Orthonormal matrix with columns X, Y = d, Z as close as possible to z (Blender's bone convention)."""
    y = d / np.linalg.norm(d)
    z = z - (z @ y) * y
    z = z / np.linalg.norm(z)
    return np.stack([np.cross(y, z), y, z], 1)


class Rig:
    """Rest pose of the game rig for one body; bone directions are the same for everybody."""

    def __init__(self, verts, directions=None, sole=0.026):
        j = mh.joints(verts)
        self.names = list(mh.RIG) + [WEAPON]
        self.ix = {n: i for i, n in enumerate(self.names)}
        self.parent = np.array([-1 if mh.RIG[n][0] is None else self.ix[mh.RIG[n][0]] for n in mh.RIG] + [self.ix["hand.R"]])
        ground = verts[np.unique(mh.base()["faces"][mh.base()["groups"] == "body"])][:, 1].min() - sole
        shift = np.array([0, -ground, 0])
        self.shift = shift
        head = {n: j[n][0] + shift for n in mh.RIG}
        head["root"] = np.zeros(3)
        self.length = {n: float(np.linalg.norm(j[n][1] - j[n][0])) for n in mh.RIG}
        self.length[WEAPON] = 0.1
        if directions is None:
            directions = self._directions(verts, j)
            h = directions[self.ix["hand.R"]]
            directions = np.concatenate([directions, (h @ GRIP_AXES)[None]])
        self.rest = directions
        head[WEAPON] = head["hand.R"] + self.rest[self.ix["hand.R"]] @ GRIP_IN_HAND
        self.head = np.array([head[n] for n in self.names])
        self.eye = mh.joint(verts, "eye.L____head") + shift
        self.leg = float(np.linalg.norm(head["thigh.L"] - head["shin.L"]) + np.linalg.norm(head["shin.L"] - head["foot.L"]))

    def _directions(self, verts, j):
        from . import hand

        out = {}
        e, s, w = j["forearm.L"][0], j["upperarm.L"][0], j["hand.L"][0]
        bend = (e - s) / np.linalg.norm(e - s) - (w - e) / np.linalg.norm(w - e)
        bend /= np.linalg.norm(bend)
        mid = j["middle_01.L"][0]
        side = j["index_01.L"][0] - j["pinky_01.L"][0]
        back = np.cross(mid - w, side)
        palm = np.mean([j[f"{f}_02.L"][1] for f in mh.FINGERS[1:]], 0) - mid
        back = -back if back @ palm > 0 else back
        back /= np.linalg.norm(back)
        self.palm_point = (w + mid) * 0.5 - back * 0.045
        axes = finger_axes(j, back, self.palm_point)
        _ = hand
        zs = {"root": (0, 0, -1), "hips": (0, 0, -1), "spine": (0, 0, -1), "neck": (0, 0, -1), "head": (0, 0, -1), "clavicle": (0, 0, -1), "upperarm": bend, "forearm": bend, "hand": back,
              "thigh": (0, 0, 1), "shin": (0, 0, 1), "foot": (0, 1, 0), "toes": (0, 1, 0)}
        flip = np.array([-1.0, 1, 1])
        for n in mh.RIG:
            stem, sd = (n[:-2], n[-1]) if n[-2:] in (".L", ".R") else (n, "")
            nl = stem + ".L" if sd else n
            d = j[nl][1] - j[nl][0]
            if stem == "root":
                d = np.array([0, 1.0, 0])
            if stem == "hand":
                d = mid - w
            if stem == "forearm_twist":
                d = w - e
            if stem[:-3] in mh.FINGERS:
                k = int(stem[-1])
                d = (j[f"{stem[:-1]}{k+1}.L"][0] if k < 3 else j[nl][1]) - j[nl][0]
                z = axes[nl]
            else:
                z = np.array(zs[stem.split("_")[0]], dtype=float)
            if sd == "R":
                d, z = d * flip, z * flip
            out[n] = frame(d, z)
        return np.array([out[n] for n in mh.RIG])

    def dir(self, n):
        return self.rest[self.ix[n]][:, 1]


def finger_axes(j, back, palm_point):
    """Dorsal direction per finger bone, perpendicular to it (same rule as the first-person hand)."""
    out = {}
    wrist = j["hand.L"][0]
    for fn in mh.FINGERS:
        if fn == "thumb":
            tip, knee = j["thumb_03.L"][1], j["thumb_02.L"][1]
            hinge = np.cross(tip - wrist, knee - wrist)
        else:
            d = j[f"{fn}_03.L"][1] - j[f"{fn}_01.L"][0]
            hinge = np.cross(d / np.linalg.norm(d), back)
        hinge /= np.linalg.norm(hinge)
        for k in (1, 2, 3):
            a, b = j[f"{fn}_0{k}.L"]
            d = (b - a) / np.linalg.norm(b - a)
            z = np.cross(hinge, d)
            z /= np.linalg.norm(z)
            if np.linalg.norm(a + z * 0.02 - palm_point) < np.linalg.norm(a - z * 0.02 - palm_point):
                z = -z
            out[f"{fn}_0{k}.L"] = z
    return out


class Motion:
    """delta (T,B,3,3): global rotation from rest pose, hips (T,3): position of the hips joint."""

    def __init__(self, rig, delta, hips, fps=FPS):
        self.rig, self.delta, self.hips, self.fps = rig, delta, hips, fps
        self.speed, self.loop, self.events = 0.0, False, {}
        self.weapon = None  # (positions, rotations) of the grip marker when the rifle leaves the right hand

    def __len__(self):
        return len(self.delta)

    def copy(self):
        m = Motion(self.rig, self.delta.copy(), self.hips.copy(), self.fps)
        m.speed, m.loop, m.events = self.speed, self.loop, dict(self.events)
        return m

    def positions(self):
        r = self.rig
        p = np.zeros((len(self), len(r.names), 3))
        for i, n in enumerate(r.names):
            pa = r.parent[i]
            if n == "root":
                continue
            if n == "hips":
                p[:, i] = self.hips
            else:
                p[:, i] = p[:, pa] + self.delta[:, pa] @ (r.head[i] - r.head[pa])
        return p

    def slice(self, a, b):
        m = Motion(self.rig, self.delta[a:b].copy(), self.hips[a:b].copy(), self.fps)
        m.speed, m.loop = self.speed, self.loop
        return m

    def yaw(self, angle):
        q = Rot.from_euler("y", angle).as_matrix()
        self.delta = q @ self.delta
        self.hips = self.hips @ q.T
        return self

    def smooth(self, sigma=1.0, bones=None):
        q = rotvec_smooth(self.delta if bones is None else self.delta[:, bones], sigma)
        if bones is None:
            self.delta = q
            self.hips = gaussian_filter1d(self.hips, sigma, axis=0, mode="nearest")
        else:
            self.delta[:, bones] = q
        return self

    def local(self):
        """Rotations relative to the parent, rest included: what an engine stores per bone."""
        g = self.delta @ self.rig.rest[None]
        out = np.zeros_like(g)
        for i, pa in enumerate(self.rig.parent):
            out[:, i] = g[:, i] if pa < 0 else np.swapaxes(g[:, pa], 1, 2) @ g[:, i]
        return out


def unroll(q):
    """Continuous sign along time."""
    d = (q[1:] * q[:-1]).sum(-1)
    s = np.cumprod(np.where(d < 0, -1, 1), axis=0)
    q = q.copy()
    q[1:] *= s[..., None]
    return q


def quats(m):
    sh = m.shape[:-2]
    return unroll(Rot.from_matrix(m.reshape(-1, 3, 3)).as_quat().reshape(*sh, 4))


def from_quats(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    return Rot.from_quat(q.reshape(-1, 4)).as_matrix().reshape(*q.shape[:-1], 3, 3)


def rotvec_smooth(m, sigma):
    return from_quats(gaussian_filter1d(quats(m), sigma, axis=0, mode="nearest"))


def blend(a, b, t):
    """Shortest-path interpolation of rotation matrices, t broadcast over the leading axes."""
    sh = np.broadcast_shapes(a.shape[:-2], b.shape[:-2])
    a, b = np.broadcast_to(a, (*sh, 3, 3)), np.broadcast_to(b, (*sh, 3, 3))
    d = Rot.from_matrix((b @ np.swapaxes(a, -1, -2)).reshape(-1, 3, 3)).as_rotvec().reshape(*sh, 3)
    d = d * np.broadcast_to(np.asarray(t, dtype=float), sh)[..., None]
    return Rot.from_rotvec(d.reshape(-1, 3)).as_matrix().reshape(*sh, 3, 3) @ a


def retarget(rig, clip, start=0.0, stop=None, arms=1.0, hands=0.6, head=1.0, clav=0.7, heading="mean"):
    """Seconds start..stop of a CMU clip on the game rig, feet on the ground, heading turned to +Z."""
    b = load(clip)
    step = int(round(1 / FPS / b.dt))
    a, e = max(int(start / b.dt), 1), len(b.g) if stop is None else min(int(stop / b.dt), len(b.g))
    src0, t0 = b.g[0], b.pos[0]
    use = {n: b.ix[s] for n, s in SOURCE.items()}
    n = len(range(a, e, step))
    delta = np.tile(np.eye(3), (n, len(rig.names), 1, 1))
    smooth = lambda m: rotvec_smooth(m, 0.35 * step)[::step]
    pos = lambda s: t0[b.ix[s]]
    align = {}
    for s, side, sx in (("L", "Left", 1.0), ("R", "Right", -1.0)):
        ua, fa, ha = pos(f"{side}Arm"), pos(f"{side}ForeArm"), pos(f"{side}Hand")
        hip, kn, an = pos(f"{side}UpLeg"), pos(f"{side}Leg"), pos(f"{side}Foot")
        for bone, d in ((f"upperarm.{s}", fa - ua), (f"forearm.{s}", ha - fa)):
            align[bone] = frame(d, np.array([0, 0, -1.0])) @ rig.rest[rig.ix[bone]].T
        align[f"hand.{s}"] = frame(ha - fa, np.array([0, 1.0, 0])) @ rig.rest[rig.ix[f"hand.{s}"]].T
        for bone, d in ((f"thigh.{s}", kn - hip), (f"shin.{s}", an - kn)):
            align[bone] = frame(d, np.array([0, 0, 1.0])) @ rig.rest[rig.ix[bone]].T
        _ = sx
    for name, k in use.items():
        d = smooth(b.g[a:e, k] @ src0[k].T)
        if name in align:
            d = d @ align[name]
        delta[:, rig.ix[name]] = d
    # the neck of the source has two joints
    k = b.ix["Neck1"]
    ne = smooth(b.g[a:e, k] @ src0[k].T)
    i = rig.ix["neck"]
    delta[:, i] = blend(delta[:, i], ne, 0.5)
    sp = rig.ix["spine_03"]
    for s in "LR":
        c = rig.ix[f"clavicle.{s}"]
        rel = np.swapaxes(delta[:, sp], 1, 2) @ delta[:, c]
        delta[:, c] = delta[:, sp] @ blend(np.broadcast_to(np.eye(3), rel.shape), rel, clav)
        f, h = rig.ix[f"forearm.{s}"], rig.ix[f"hand.{s}"]
        rel = np.swapaxes(delta[:, f], 1, 2) @ delta[:, h]
        # neutral wrist: hand in line with the forearm
        delta[:, h] = delta[:, f] @ blend(np.broadcast_to(np.eye(3), rel.shape), rel, hands)
    _ = arms, head
    scale = rig.leg / (np.linalg.norm(t0[b.ix["LeftUpLeg"]] - t0[b.ix["LeftLeg"]]) + np.linalg.norm(t0[b.ix["LeftLeg"]] - t0[b.ix["LeftFoot"]]))
    mid = (b.pos[:, b.ix["LeftUpLeg"]] + b.pos[:, b.ix["RightUpLeg"]]) / 2
    mid = gaussian_filter1d(mid[a:e], 0.35 * step, axis=0, mode="nearest")[::step] * scale
    hp = rig.ix["hips"]
    off = (rig.head[rig.ix["thigh.L"]] + rig.head[rig.ix["thigh.R"]]) / 2 - rig.head[hp]
    hips = mid - delta[:, hp] @ off
    hips[:, [0, 2]] -= hips[0, [0, 2]]
    m = Motion(rig, delta, hips)
    if heading is not None:
        f = m.delta[:, hp] @ np.array([0, 0, 1.0])
        if heading == "travel":
            v = m.hips[-1] - m.hips[0]
        elif heading == "start":
            v = f[:10].mean(0)
        else:
            v = f.mean(0)
        m.yaw(-np.arctan2(v[0], v[2]))
    finish_chain(m)
    drop_to_ground(m)
    return m


def finish_chain(m):
    """Fingers and the twist bone follow their parents; the twist takes a share of the wrist roll."""
    r = m.rig
    for s in "LR":
        f, h, t = (r.ix[f"{n}.{s}"] for n in ("forearm", "hand", "forearm_twist"))
        ax = r.rest[f][:, 1]
        rel = np.swapaxes(m.delta[:, f], 1, 2) @ m.delta[:, h]
        q = Rot.from_matrix(rel).as_quat()
        tw = np.concatenate([(q[:, :3] @ ax)[:, None] * ax, q[:, 3:]], 1)
        tw /= np.maximum(np.linalg.norm(tw, axis=1, keepdims=True), 1e-9)
        tw = Rot.from_rotvec(Rot.from_quat(tw).as_rotvec() * 0.55).as_matrix()
        m.delta[:, t] = m.delta[:, f] @ tw
        for fn in mh.FINGERS:
            for k in (1, 2, 3):
                i = r.ix[f"{fn}_0{k}.{s}"]
                m.delta[:, i] = m.delta[:, r.parent[i]]
    m.delta[:, r.ix["root"]] = np.eye(3)
    m.delta[:, r.ix[WEAPON]] = m.delta[:, r.ix["hand.R"]]
    return m


def sole_points(m, p=None):
    """World positions of heel and ball of both soles (T,2 feet,2 points,3)."""
    r = m.rig
    p = m.positions() if p is None else p
    out = np.zeros((len(m), 2, 2, 3))
    for i, s in enumerate("LR"):
        f, t = r.ix[f"foot.{s}"], r.ix[f"toes.{s}"]
        heel = np.array([r.head[f][0], 0.0, r.head[f][2] - 0.055])
        ball = np.array([r.head[t][0], 0.0, r.head[t][2] + 0.005])
        for k, q in enumerate((heel, ball)):
            out[:, i, k] = p[:, f] + m.delta[:, f] @ (q - r.head[f])
    return out


def drop_to_ground(m, q=8):
    s = sole_points(m)[..., 1].min((1, 2))
    m.hips[:, 1] -= np.percentile(s, q)
    return m


def leg_ik(m, side, target, foot=None, mask=None):
    """Moves the ankle of one leg to target (T,3); knee plane and optionally the foot rotation are kept."""
    r = m.rig
    th, sh, ft = (r.ix[f"{n}.{side}"] for n in ("thigh", "shin", "foot"))
    p = m.positions()
    solve(m, th, sh, ft, p, target, r.head[sh] - r.head[th], r.head[ft] - r.head[sh], mask)
    if foot is not None:
        m.delta[:, ft] = foot
    return m


def solve(m, a, b, c, p, target, la, lb, mask=None, pole=None):
    """Two-bone IK on global rotations for the chain a -> b with end joint c."""
    l1, l2 = np.linalg.norm(la), np.linalg.norm(lb)
    h, k, e = p[:, a], p[:, b], p[:, c]
    d = target - h
    ln = np.clip(np.linalg.norm(d, axis=1), abs(l1 - l2) + 1e-4, (l1 + l2) * 0.9985)
    dn = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    old = (e - h) / np.maximum(np.linalg.norm(e - h, axis=1, keepdims=True), 1e-9)
    bend = (k - h) - ((k - h) * old).sum(1, keepdims=True) * old
    swing = rot_between(old, dn)
    bend = np.einsum("tij,tj->ti", swing, bend) if pole is None else np.asarray(pole)
    bend = bend - (bend * dn).sum(1, keepdims=True) * dn
    bend /= np.maximum(np.linalg.norm(bend, axis=1, keepdims=True), 1e-9)
    ca = np.clip((l1**2 + ln**2 - l2**2) / (2 * l1 * ln), -1, 1)
    knee = h + dn * (l1 * ca)[:, None] + bend * (l1 * np.sqrt(1 - ca**2))[:, None]
    end = h + dn * ln[:, None]
    n_old = np.cross(k - h, e - k)
    n_new = np.cross(knee - h, end - knee)
    fa = frames(k - h, n_old)
    fb = frames(knee - h, n_new)
    ga = fb @ np.swapaxes(fa, 1, 2) @ m.delta[:, a]
    fa, fb = frames(e - k, n_old), frames(end - knee, n_new)
    gb = fb @ np.swapaxes(fa, 1, 2) @ m.delta[:, b]
    if mask is not None:
        ga, gb = blend(m.delta[:, a], ga, mask), blend(m.delta[:, b], gb, mask)
    m.delta[:, a], m.delta[:, b] = ga, gb


def frames(d, n):
    x = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    z = n - (n * x).sum(1, keepdims=True) * x
    bad = np.linalg.norm(z, axis=1) < 1e-6
    z[bad] = np.cross(x[bad], (0.3, 0.2, 1.0))
    z /= np.linalg.norm(z, axis=1, keepdims=True)
    return np.stack([x, np.cross(z, x), z], -1)


def rot_between(a, b):
    v, c = np.cross(a, b), np.clip((a * b).sum(1), -1, 1)
    s = np.linalg.norm(v, axis=1)
    ang = np.arctan2(s, c)
    return Rot.from_rotvec(v / np.maximum(s, 1e-9)[:, None] * ang[:, None]).as_matrix()


def contacts(m, height=0.030, speed=0.45, drift=None):
    """(T,2) bool: foot rests on the ground (slow in world space and low)."""
    s = sole_points(m)
    if drift is not None:
        s = s + np.asarray(drift)[:, None, None]
    v = np.gradient(s, axis=0) * m.fps
    slow = np.linalg.norm(v[..., [0, 2]], axis=-1)
    low = s[..., 1]
    c = ((low < height) & (slow < speed)).any(-1)
    from scipy.ndimage import binary_closing, binary_opening

    return np.stack([binary_opening(binary_closing(c[:, i], iterations=2), iterations=1) for i in (0, 1)], 1)


def plant(m, cyclic=False, ease=4, lift=True, **k):
    """Removes foot sliding: every contact keeps one world position, and soles never sink into the ground."""
    r = m.rig
    c = contacts(m, **k)
    for i, s in enumerate("LR"):
        f = r.ix[f"foot.{s}"]
        p = m.positions()
        tgt = p[:, f].copy()
        w = np.zeros(len(m))
        on = c[:, i]
        t = 0
        runs = []
        while t < len(on):
            if on[t]:
                e = t
                while e + 1 < len(on) and on[e + 1]:
                    e += 1
                runs.append((t, e))
                t = e
            t += 1
        offs = np.zeros((len(m), 3))
        weight = np.full(len(m), 1e-9)
        s0 = sole_points(m, p)[:, i]
        for a, e in runs:
            # the lower point of the sole is the one that holds
            seg = s0[a: e + 1]
            k0 = np.argmin(seg[..., 1].mean(0))
            hold = np.median(seg[:, k0], axis=0)
            d = np.zeros((e - a + 1, 3))
            d[:, [0, 2]] = (hold - seg[:, k0])[:, [0, 2]]
            for t in range(max(a - ease, 0), min(e + ease, len(m) - 1) + 1):
                g = 1.0 if a <= t <= e else 0.5 + 0.5 * np.cos(np.pi * (a - t if t < a else t - e) / (ease + 1))
                q = d[np.clip(t - a, 0, e - a)]
                offs[t] += q * g
                weight[t] = max(weight[t], g)
        tgt += offs
        if lift:
            low = s0[..., 1].min(1)
            tgt[:, 1] += np.maximum(0.0 - low, 0)
            near = np.clip(1 - np.maximum(low, 0) / 0.02, 0, 1) * on
            tgt[:, 1] -= near * np.maximum(low, 0)
        tgt = gaussian_filter1d(tgt - p[:, f], 0.7, axis=0, mode="nearest") + p[:, f]
        leg_ik(m, s, tgt, foot=m.delta[:, f].copy())
        _ = w, cyclic
    fix_toes(m)
    return m


def upright(m, limit=20.0):
    """Some actors were recorded tilted: turns the whole clip until the centre of mass is above the feet."""
    r = m.rig
    p = m.positions()
    com = 0.5 * p[:, r.ix["hips"]] + 0.35 * p[:, r.ix["spine_03"]] + 0.15 * p[:, r.ix["head"]]
    s = sole_points(m, p)
    low = s[..., 1].min(-1) < 0.06
    feet = s.mean(2)
    w = low[..., None].astype(float) + 1e-6
    base = (feet * w).sum(1) / w.sum(1)
    d = (com - base).mean(0)
    axis = np.cross(d / np.linalg.norm(d), (0, 1.0, 0))
    a = np.arcsin(np.clip(np.linalg.norm(axis), 0, 1))
    q = Rot.from_rotvec(axis / max(np.linalg.norm(axis), 1e-9) * min(a, np.radians(limit))).as_matrix()
    m.delta = q @ m.delta
    m.hips = m.hips @ q.T
    drop_to_ground(m)
    return float(np.degrees(a))


def flat_feet(m, height=0.05, most=40.0):
    """Standing feet lie flat on the ground; lifted or strongly rolled feet are left alone."""
    r = m.rig
    low = gaussian_filter1d((sole_points(m)[..., 1].min(-1) < height).astype(float), 2.0, axis=0, mode="nearest")
    for i, s in enumerate("LR"):
        f = r.ix[f"foot.{s}"]
        up = m.delta[:, f] @ np.array([0, 1.0, 0])
        t = np.broadcast_to(np.array([0, 1.0, 0]), up.shape)
        tilt = np.degrees(np.arccos(np.clip(up[:, 1], -1, 1)))
        w = low[:, i] * np.clip((most - tilt) / 12.0, 0, 1)
        m.delta[:, f] = blend(m.delta[:, f], rot_between(up, t) @ m.delta[:, f], gaussian_filter1d(w, 1.5, mode="nearest"))
    fix_toes(m)
    drop_to_ground(m)
    return m


def fix_toes(m):
    """Toes bend up when the heel lifts, they never point into the ground."""
    r = m.rig
    for s in "LR":
        f, t = r.ix[f"foot.{s}"], r.ix[f"toes.{s}"]
        fwd = m.delta[:, f] @ np.array([0, 0, 1.0])
        pitch = np.arcsin(np.clip(-fwd[:, 1], -1, 1))
        p = m.positions()[:, t, 1] - r.head[t][1]
        g = np.clip(pitch, 0, 0.9) * np.clip(1 - p / 0.06, 0, 1)
        side = np.cross((0, 1.0, 0), fwd)
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        g = gaussian_filter1d(g, 0.8, mode="nearest")
        m.delta[:, t] = Rot.from_rotvec(-side * g[:, None]).as_matrix() @ m.delta[:, f]


def find_cycle(m, lo=0.7, hi=1.6, settle=0.15):
    """(start, length) in frames of the best repeating piece, compared on rotations and their change."""
    use = [m.rig.ix[n] for n in SOURCE if not n.startswith("hand")]
    q = quats(m.delta[:, use]).reshape(len(m), -1)
    h = m.hips[:, [1]] * 4
    x = np.hstack([q, h])
    v = np.gradient(x, axis=0) * 3
    x = np.hstack([x, v])
    best = (1e9, 0, 0)
    s0 = int(settle * len(m))
    for ln in range(int(lo * m.fps), int(hi * m.fps) + 1):
        for a in range(s0, len(m) - ln - 1):
            d = np.linalg.norm(x[a] - x[a + ln]) + 0.002 * abs(a + ln / 2 - len(m) / 2) / m.fps
            if d < best[0]:
                best = (d, a, ln)
    return best[1], best[2], best[0]


def make_loop(m, start, length, fade=6, in_place=True):
    """Cuts [start, start+length] and closes it by blending the tail into the frames before the start."""
    n = length + 1
    a = m.slice(start, start + n)
    step = (m.hips[start + length] - m.hips[start])
    f = min(fade, start)
    for k in range(f + 1):
        t = k / max(f, 1)
        i = n - 1 - f + k
        j = start - f + k
        a.delta[i] = blend(a.delta[i], m.delta[j], t * t * (3 - 2 * t))
        a.hips[i] = a.hips[i] * (1 - t) + (m.hips[j] + step) * t
    a.delta[-1] = a.delta[0]
    travel = a.hips[-1] - a.hips[0]
    a.speed = float(np.hypot(travel[0], travel[2]) / (length / m.fps))
    a.loop = True
    if in_place:
        t = np.linspace(0, 1, n)[:, None]
        a.hips[:, [0, 2]] -= (travel * t)[:, [0, 2]]
        a.hips[:, [0, 2]] -= a.hips[:, [0, 2]].mean(0)
    a.hips[-1] = a.hips[0]
    a.drift = np.linspace(0, 1, n)[:, None] * travel * np.array([1, 0, 1.0])
    return a


def locomotion(rig, clip, start=0.0, stop=None, lo=0.7, hi=1.6, heading="travel", **k):
    m = retarget(rig, clip, start, stop, heading=heading, **k)
    plant(m)
    a, ln, err = find_cycle(m, lo, hi)
    out = make_loop(m, a, ln)
    out.info = (clip, a, ln, round(err, 3), round(out.speed, 2))
    return out


def still(m):
    """Keeps the character on its spot: removes slow drift of the hips."""
    d = gaussian_filter1d(m.hips[:, [0, 2]], 20, axis=0, mode="nearest")
    _ = d
    m.hips[:, [0, 2]] -= m.hips[:, [0, 2]].mean(0)
    return m


def crossloop(m, fade=20):
    """Turns a long standing clip into a loop: the last frames dissolve into the beginning."""
    n = len(m) - fade
    a = m.slice(0, n + 1)
    for k in range(fade + 1):
        t = k / fade
        t = t * t * (3 - 2 * t)
        # frames n-fade+k of the loop blend towards the lead-in before frame 0 of the shifted clip
        a.delta[k] = blend(m.delta[min(n + k, len(m) - 1)], m.delta[k], t)
        a.hips[k] = m.hips[min(n + k, len(m) - 1)] * (1 - t) + m.hips[k] * t
    a.delta[-1], a.hips[-1] = a.delta[0], a.hips[0]
    a.loop = True
    return a


def set_fingers(m, pose, sides="LR"):
    """pose: {finger: (flex1, flex2, flex3, spread[, roll])} in degrees, as in the first-person hand poses."""
    r = m.rig
    for s in sides:
        for fn in mh.FINGERS:
            for k in (1, 2, 3):
                i = r.ix[f"{fn}_0{k}.{s}"]
                pa = r.parent[i]
                loc = finger_quat(fn, k, pose[fn], s)
                rest = r.rest[i]
                m.delta[:, i] = m.delta[:, pa] @ (rest @ loc @ rest.T)
    return m


def finger_quat(finger, k, spec, side):
    sg = 1 if side == "L" else -1
    q = Rot.from_rotvec(np.array([1.0, 0, 0]) * -np.radians(spec[k - 1]))
    if k == 1:
        sign = {"thumb": -1, "index": -1, "middle": 0, "ring": 1, "pinky": 1}[finger]
        q = Rot.from_rotvec(np.array([0, 0, 1.0]) * np.radians(spec[3]) * sg * sign) * q
        if finger == "thumb":
            q = Rot.from_rotvec(np.array([0, 1.0, 0]) * np.radians(spec[4]) * sg) * q
    return q.as_matrix()
