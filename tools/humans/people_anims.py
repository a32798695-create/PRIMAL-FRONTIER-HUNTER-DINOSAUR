"""Shared animations of all people: python people_anims.py [clip ...] -> .scratch/people_anims.json for make_people.gd"""
import json
import os
import sys
import time

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_export  # noqa: E402
from lib import mocap as M  # noqa: E402

ROOT = people_export.people.ROOT
RELAXED = {"thumb": (4, 10, 14, 0, 0), "index": (18, 24, 12, 0), "middle": (26, 32, 16, 0), "ring": (32, 36, 18, 0), "pinky": (36, 36, 18, 2)}
FIST = {"thumb": (16, 22, 30, 8, 18), "index": (58, 74, 38, -4), "middle": (64, 80, 42, 0), "ring": (68, 82, 44, -2), "pinky": (72, 80, 44, -6)}
HOLD = {"thumb": (-6, 10, 18, 14, 10), "index": (34, 42, 22, 2), "middle": (38, 46, 24, 0), "ring": (40, 48, 24, 0), "pinky": (42, 48, 24, 0)}
FLAT = {"thumb": (-6, 2, 4, -4, 0), "index": (8, 10, 6, -3), "middle": (9, 11, 6, 0), "ring": (11, 13, 7, -3), "pinky": (13, 14, 8, -6)}


def loco(clip, lo=0.85, hi=1.5, fingers=RELAXED, **k):
    def f(r):
        m = M.locomotion(r, clip, lo=lo, hi=hi, **k)
        return M.set_fingers(m, fingers)
    return f


def stand(clip, a, b, fade=20, fingers=RELAXED, loop=True, heading="mean", straight=True, **k):
    def f(r):
        m = M.retarget(r, clip, a, b, heading=heading, **k)
        m.smooth(1.0)
        if straight:
            M.flat_feet(m)
            M.upright(m)
            M.flat_feet(m)
        M.plant(m)
        M.still(m)
        if loop:
            m = M.crossloop(m, fade)
        return M.set_fingers(m, fingers)
    return f


GRIP_IN_HAND = M.GRIP_IN_HAND
C = np.diag([-1.0, 1.0, -1.0])  # Godot scene space <-> MakeHuman space


def marker(rows, origin):
    return C @ np.array(rows, dtype=float).reshape(3, 3), C @ np.array(origin, dtype=float)


# markers of basic_hunting_rifle.tscn; all rifles are held like this one
GRIP_R = marker((0.9876476, -0.100180484, -0.12048271, 0.14132184, 0.9016244, 0.4087806, 0.0676783, -0.42075804, 0.90464485), (0.004469119, -0.049646694, 0.0781692))
GRIP_L = marker((0.1824311, -0.4228855, -0.88762987, 0.9795259, 0, 0.2013182, -0.085134536, -0.9061832, 0.41422725), (-0.0008209398, -0.018407866, -0.2616169))
SIGHT = C @ np.array([0, 0.0335, 0.335])
TRIGGER = dict(HOLD, index=(14, 40, 22, 4))


def hand_frame(mk, side):
    x, y, z = mk[0].T
    return np.stack([-y, -z, x], 1) if side == "R" else np.stack([y, -z, -x], 1)


def keep_weapon(m, origin, gun):
    """The rifle stays where it is although the right hand lets go."""
    m.weapon = (origin + gun @ GRIP_R[1], gun @ GRIP_R[0])
    return m


def look(d, up=(0, 1, 0)):
    """Rotation whose +Z points along d: the barrel direction."""
    d = np.asarray(d, dtype=float)
    d = d / np.linalg.norm(d)
    x = np.cross(up, d)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


def euler(x=0.0, y=0.0, z=0.0):
    """Pitch (nose down +), yaw (to the person's left +), roll (top to the person's left -) in degrees."""
    return M.Rot.from_euler("yxz", [y, x, z], degrees=True).as_matrix()


def turn(m, bones, q, t=1.0):
    """Rotates bones and everything above them by q given in world axes."""
    r = m.rig
    kids = set()
    for i, _n in enumerate(r.names):
        if r.names[i] in bones or r.parent[i] in kids:
            kids.add(i)
    k = sorted(kids)
    q = np.broadcast_to(q, (len(m), 3, 3))
    if np.ndim(t) or t != 1.0:
        q = M.blend(np.broadcast_to(np.eye(3), q.shape), q, t)
    m.delta[:, k] = q[:, None] @ m.delta[:, k]
    return m


def shoulders(m, p=None):
    r = m.rig
    p = m.positions() if p is None else p
    return (p[:, r.ix["upperarm.L"]] + p[:, r.ix["upperarm.R"]]) / 2


def arm_to(m, side, pos, rot, w=None, pole=None):
    """Brings a hand to a wrist position and rotation (bone frame); elbows hang down and out."""
    r = m.rig
    a, b, c = (r.ix[f"{n}.{side}"] for n in ("upperarm", "forearm", "hand"))
    sx = 1.0 if side == "L" else -1.0
    pole = np.array([0.55 * sx, -1.0, -0.15]) if pole is None else np.asarray(pole, dtype=float)
    chest = m.delta[:, r.ix["spine_03"]]
    pv = np.einsum("tij,j->ti", chest, pole)
    p = m.positions()
    M.solve(m, a, b, c, p, pos, r.head[b] - r.head[a], r.head[c] - r.head[b], w, pv)
    h = rot @ r.rest[c].T
    m.delta[:, c] = h if w is None else M.blend(m.delta[:, c], h, w)
    return m


def hold(m, origin, gun, left=1.0, right=1.0, pole_r=None, pole_l=None):
    """Both hands on a rifle whose trigger is at origin (T,3) with rotation gun (T,3,3)."""
    for s, mk, w, pole in (("R", GRIP_R, right, pole_r), ("L", GRIP_L, left, pole_l)):
        rot = gun @ hand_frame(mk, s)
        pos = origin + gun @ mk[1] - rot @ GRIP_IN_HAND
        arm_to(m, s, pos, rot, None if np.ndim(w) == 0 and w == 1.0 else w, pole)
    M.finish_chain(m)
    M.set_fingers(m, TRIGGER, "R")
    return M.set_fingers(m, HOLD, "L")


def carried(m, place, direction, up=(0, 1, 0), follow=0.75, sway=0.0, level=False, **k):
    """Rifle carried in front of the chest: place = position of the right palm from the middle of the shoulders."""
    r = m.rig
    chest = m.delta[:, r.ix["spine_03"]]
    mean = np.broadcast_to(M.from_quats(M.quats(chest).mean(0)), chest.shape)
    if level:  # independent of how far the body leans forward
        chest, mean = chest @ np.swapaxes(mean, 1, 2), np.broadcast_to(np.eye(3), chest.shape)
    q = M.rotvec_smooth(M.blend(mean, chest, follow), 1.2)
    if m.loop:
        q[-1] = q[0]
    gun = q @ look(direction, up)
    o = shoulders(m) + np.einsum("tij,j->ti", q, np.asarray(place, dtype=float)) - gun @ GRIP_R[1]
    if sway:
        t = np.arange(len(m)) / max(len(m) - 1, 1) * 2 * np.pi
        o[:, 1] += sway * np.sin(t)
    return hold(m, o, gun, **k)


PATROL = dict(place=(-0.155, -0.285, 0.175), direction=(0.74, -0.27, 0.60), up=(0.0, 1.0, 0.25))
PORT = dict(place=(-0.165, -0.370, 0.190), direction=(0.60, 0.58, 0.50), up=(-0.2, 0.6, -0.5))
READY = dict(place=(-0.110, -0.205, 0.235), direction=(0.10, -0.20, 1.0))
CREEP = dict(place=(-0.105, -0.225, 0.250), direction=(0.16, -0.16, 1.0), level=True, follow=0.5)


def armed(base, pose, **k):
    def f(r):
        m = base(r)
        turn(m, ["clavicle.R"], euler(y=8.0))
        turn(m, ["clavicle.L"], euler(y=-10.0))
        return carried(m, **dict(pose, **k))
    return f


def breathe(r, seconds, amount=1.0):
    """Standing body that only breathes and sways: base of the poses made by hand."""
    n = int(seconds * M.FPS) + 1
    m = M.Motion(r, np.tile(np.eye(3), (n, len(r.names), 1, 1)), np.tile(r.head[r.ix["hips"]], (n, 1)))
    t = np.linspace(0, 2 * np.pi, n)
    for b, a in (("spine_01", 0.5), ("spine_02", 0.8), ("spine_03", 0.9)):
        q = np.array([euler(x=-a * amount * (0.5 - 0.5 * np.cos(t[i])), z=0.25 * amount * np.sin(t[i])) for i in range(n)])
        turn(m, [b], q)
    for s, sx in (("L", 1), ("R", -1)):
        q = np.array([euler(z=sx * 1.2 * amount * (0.5 - 0.5 * np.cos(t[i]))) for i in range(n)])
        turn(m, [f"clavicle.{s}"], q)
    m.hips[:, 0] += 0.004 * amount * np.sin(t)
    m.loop = True
    return m


def stance(m, feet, drop, yaw=0.0):
    """Feet: {side: (x, z, yaw)}; lowers the hips and puts both soles flat on the ground."""
    r = m.rig
    m.hips[:, 1] -= drop
    turn(m, ["hips"], euler(y=yaw))
    for s, (x, z, a) in feet.items():
        f = r.ix[f"foot.{s}"]
        q = np.broadcast_to(euler(y=a), (len(m), 3, 3)).copy()
        M.leg_ik(m, s, np.tile([x, r.head[f][1], z], (len(m), 1)), foot=q)
        m.delta[:, r.ix[f"toes.{s}"]] = q
    return m


def eye(m, p=None):
    r = m.rig
    p = m.positions() if p is None else p
    h = r.ix["head"]
    o = np.array([-abs(r.eye[0]), r.eye[1], r.eye[2]])
    return p[:, h] + m.delta[:, h] @ (o - r.head[h])


def aim_body(r, seconds=3.0, amount=1.0):
    m = breathe(r, seconds, amount)
    stance(m, {"L": (0.085, 0.17, 12), "R": (-0.115, -0.17, -48)}, 0.055, yaw=-34)
    turn(m, ["spine_01"], euler(x=4, y=8))
    turn(m, ["spine_02"], euler(x=6, y=8))
    turn(m, ["spine_03"], euler(x=4, y=5))
    turn(m, ["clavicle.R"], euler(y=16, z=-4))
    turn(m, ["clavicle.L"], euler(y=-14, z=2))
    turn(m, ["neck"], euler(x=3, y=6, z=5))
    h = r.ix["head"]
    m.delta[:, h] = np.broadcast_to(euler(x=5, y=0, z=13), (len(m), 3, 3))
    return m


def at_eye(m, gun, back=0.0):
    """Gun origin that puts the sights in front of the right eye."""
    return eye(m) - gun @ (SIGHT + np.array([0, 0, back]))


POLE_R = (-1.0, -0.45, -0.1)
POLE_L = (0.35, -1.0, 0.0)


def rifle_aim(r):
    m = aim_body(r)
    t = np.linspace(0, 2 * np.pi, len(m))
    gun = np.array([euler(x=0.25 * np.sin(a), y=0.2 * np.sin(a + 1)) for a in t])
    return hold(m, at_eye(m, gun, -0.045), gun, pole_r=POLE_R, pole_l=POLE_L)


def curve(t, keys):
    """Smooth curve through (time, value) keys."""
    from scipy.interpolate import PchipInterpolator

    k = np.array([[a, *np.atleast_1d(b)] for a, b in keys], dtype=float)
    out = PchipInterpolator(k[:, 0], k[:, 1:], axis=0)(np.clip(t, k[0, 0], k[-1, 0]))
    return out[:, 0] if out.shape[1] == 1 else out


def rifle_fire(r):
    """Recoil, then the bolt is worked while the rifle stays near the shoulder."""
    m = aim_body(r, 1.5, 0.4)
    t = np.arange(len(m)) / M.FPS
    kick = curve(t, [(0, 0), (0.05, 1), (0.16, 0.45), (0.40, 0.0), (1.5, 0)])
    low = curve(t, [(0, 0), (0.34, 0), (0.55, 1), (1.05, 1), (1.35, 0), (1.5, 0)])
    body = np.array([euler(x=-4.5 * a) for a in kick])
    turn(m, ["spine_01"], body)
    turn(m, ["head"], np.array([euler(x=2.5 * a) for a in kick]))
    gun = np.array([euler(x=-7.0 * a + 7 * b, y=2.0 * a + 5 * b, z=-9 * b) for a, b in zip(kick, low)])
    o = at_eye(m, gun, -0.045) + np.stack([-0.012 * low, -0.045 * low + 0.006 * kick, -0.042 * kick], 1)
    hold(m, o, gun, pole_r=POLE_R, pole_l=POLE_L)
    # the right hand leaves the grip, turns the bolt up, pulls it back and closes it again
    w = curve(t, [(0, 0), (0.36, 0), (0.50, 1), (1.02, 1), (1.18, 0), (1.5, 0)])
    bolt = curve(t, [(0, (0.060, -0.012, -0.055)), (0.50, (0.060, -0.012, -0.055)), (0.60, (0.046, 0.052, -0.050)), (0.74, (0.046, 0.055, -0.150)), (0.82, (0.046, 0.055, -0.150)), (0.94, (0.046, 0.052, -0.050)),
                     (1.02, (0.060, -0.012, -0.055)), (1.5, (0.060, -0.012, -0.055))])
    rot = gun @ hand_frame(GRIP_R, "R") @ euler(0, 0, 0)
    tilt = gun @ M.Rot.from_euler("y", 38, degrees=True).as_matrix() @ np.swapaxes(gun, 1, 2)
    pos = o + np.einsum("tij,tj->ti", gun, bolt * np.array([-1, 1, 1]))
    rot2 = tilt @ rot
    arm_to(m, "R", pos - rot2 @ (GRIP_IN_HAND + np.array([0, 0.035, 0.004])), rot2, w, POLE_R)
    M.finish_chain(m)
    M.set_fingers(m, TRIGGER, "R")
    M.set_fingers(m, HOLD, "L")
    m.events = {"shot": 0.0}
    m.loop = False
    return keep_weapon(m, o, gun)


def rifle_reload(r):
    """Rifle down at the chest, muzzle up, three rounds from the belt, bolt closed, back to the ready position."""
    m = breathe(r, 3.4, 0.6)
    m.loop = False
    stance(m, {"L": (0.105, 0.08, 10), "R": (-0.115, -0.08, -26)}, 0.02, yaw=-10)
    t = np.arange(len(m)) / M.FPS
    near = curve(t, [(0, 0), (0.35, 1), (2.9, 1), (3.4, 0)])
    bob = curve(t, [(0, 0), (0.6, 0.0), (0.8, 1), (1.0, 0), (1.35, 0), (1.5, 1), (1.7, 0), (2.05, 0), (2.2, 1), (2.4, 0), (2.7, 1), (2.9, 0), (3.4, 0)])
    look_down = near * 1.0
    turn(m, ["spine_02"], np.array([euler(x=5 * a) for a in look_down]))
    turn(m, ["neck"], np.array([euler(x=12 * a, y=-4 * a) for a in look_down]))
    turn(m, ["head"], np.array([euler(x=14 * a, y=-5 * a) for a in look_down]))
    a, b = look(READY["direction"]), look((0.34, 0.50, 0.80), (-0.35, 1, 0))
    gun = M.blend(np.broadcast_to(a, (len(m), 3, 3)), np.broadcast_to(b, (len(m), 3, 3)), near)
    place = np.array(READY["place"]) * (1 - near)[:, None] + np.array([-0.115, -0.265, 0.235]) * near[:, None] - np.array([0, 0.006, 0]) * bob[:, None]
    o = shoulders(m) + place - gun @ GRIP_R[1]
    hold(m, o, gun)
    w = curve(t, [(0, 0), (0.30, 0), (0.48, 1), (2.78, 1), (2.98, 0), (3.4, 0)])
    belt = np.array([-0.135, r.head[r.ix["hips"]][1] + 0.085, 0.145])
    port = o + np.einsum("tij,j->ti", gun, np.array([-0.022, 0.052, 0.028]))
    at = curve(t, [(0, 1), (0.42, 1), (0.62, 0.0), (0.72, 0.0), (0.98, 1), (1.12, 1), (1.36, 0.0), (1.46, 0.0), (1.72, 1), (1.86, 1), (2.10, 0.0), (2.20, 0.0), (2.46, 1), (3.4, 1)])
    arc = np.sin(np.clip(at, 0, 1) * np.pi)
    pos = port * at[:, None] + belt * (1 - at)[:, None] + np.stack([-0.05 * arc, 0 * arc, 0.05 * arc], 1)
    inwards = np.broadcast_to(M.frame(np.array([0.55, 0.35, 0.60]), np.array([-0.75, 0.60, 0.1])), (len(m), 3, 3))
    down = np.broadcast_to(M.frame(np.array([0.45, -0.75, 0.35]), np.array([-0.70, 0.05, 0.60])), (len(m), 3, 3))
    rot = M.blend(down, inwards, at)
    arm_to(m, "R", pos - rot @ np.array([0, 0.155, -0.02]), rot, w, (-1.0, -0.6, -0.2))
    M.finish_chain(m)
    M.set_fingers(m, TRIGGER, "R")
    M.set_fingers(m, HOLD, "L")
    pinch = {"thumb": (6, 26, 24, 10, 22), "index": (44, 46, 26, 0), "middle": (48, 50, 28, 0), "ring": (56, 60, 32, 0), "pinky": (60, 62, 32, 2)}
    keep = m.delta.copy()
    M.set_fingers(m, pinch, "R")
    for fn in M.mh.FINGERS:
        for k in (1, 2, 3):
            i = r.ix[f"{fn}_0{k}.R"]
            m.delta[:, i] = M.blend(keep[:, i], m.delta[:, i], w)
    m.events = {"insert": [0.98, 1.72, 2.46]}
    return keep_weapon(m, o, gun)


def carry_box(base):
    """Both forearms under a crate in front of the belly."""
    def f(r):
        m = base(r)
        q = M.rotvec_smooth(m.delta[:, r.ix["spine_03"]], 1.5)
        q = M.blend(np.broadcast_to(np.eye(3), q.shape), q, 0.6)
        if m.loop:
            q[-1] = q[0]
        turn(m, ["spine_02"], euler(x=-4))
        s = shoulders(m)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            rot = q @ M.frame(np.array([-0.10 * sx, 0.18, 1.0]), np.array([0.92 * sx, -0.35, 0.0]))
            pos = s + np.einsum("tij,j->ti", q, np.array([0.235 * sx, -0.385, 0.24]))
            arm_to(m, side, pos, rot, None, (0.75 * sx, -0.7, -0.5))
        M.finish_chain(m)
        return M.set_fingers(m, dict(FLAT, index=(26, 30, 16, 0), middle=(28, 32, 16, 0), ring=(30, 32, 16, 0), pinky=(32, 32, 16, 0)))
    return f


def piece(clip, a, b, fingers=RELAXED, heading="start", centre=None, speed=1.0, reverse=False, straight=True, **k):
    """One-shot action, in place."""
    def f(r):
        m = M.retarget(r, clip, a, b, heading=heading, **k)
        m.smooth(0.7)
        if straight:
            M.flat_feet(m)
            M.upright(m)
            M.flat_feet(m)
        M.plant(m)
        if reverse:
            m.delta, m.hips = m.delta[::-1].copy(), m.hips[::-1].copy()
        if speed != 1.0:
            m = retime(m, speed)
        if centre is not None:
            m.hips[:, [0, 2]] -= m.hips[centre][[0, 2]]
        return M.set_fingers(m, fingers)
    return f


def until(action, low, rising=False):
    """Cuts a sitting motion where the hips pass the height of a seat."""
    def f(r):
        m = action(r)
        y = m.hips[:, 1]
        k = int(np.argmax(y > low)) if rising else int(np.argmax(y < low))
        out = m.slice(k, len(m)) if rising else m.slice(0, k + 1)
        out.hips[:, [0, 2]] -= out.hips[0 if rising else -1][[0, 2]]
        return out
    return f


def retime(m, speed):
    n = max(int(round((len(m) - 1) / speed)) + 1, 2)
    t = np.linspace(0, len(m) - 1, n)
    i = np.minimum(t.astype(int), len(m) - 2)
    out = M.Motion(m.rig, M.blend(m.delta[i], m.delta[i + 1], (t - i)[:, None]), m.hips[i] + (m.hips[i + 1] - m.hips[i]) * (t - i)[:, None], m.fps)
    out.loop, out.events = m.loop, m.events
    return out


WALK, SLOW, RUN, SNEAK = loco("35_01"), loco("07_04"), loco("09_01", 0.55, 1.1, fingers=FIST), loco("136_09", 0.9, 1.9, start=2.2, stop=9.0)
CALM = stand("113_21", 0.8, 10.6, 30)

CLIPS = {
    "walk": WALK,
    "walk_slow": SLOW,
    "run": RUN,
    "sneak": SNEAK,
    "idle": CALM,
    "idle_shift": stand("111_28", 1.0, 9.0),
    "look_around": stand("137_28", 14.5, 23.5),
    "talk_a": stand("18_08", 4.5, 15.5, heading="start"),
    "talk_b": stand("18_08", 0.4, 9.4, heading="start"),
    "talk_c": stand("137_28", 0.8, 7.4, heading="start"),
    "point": piece("13_28", 4.6, 8.6, centre=0),
    "wave": piece("18_08", 9.8, 11.9, centre=0),
    "scared": stand("79_73", 1.1, 5.6, 14, fingers=FIST),
    "cower": stand("77_09", 5.45, 6.75, 8, fingers=FIST, straight=False),
    "duck": piece("77_09", 4.7, 5.9, fingers=FIST, centre=0, straight=False),
    "inspect": piece("77_07", 0.3, 4.0, centre=0, straight=False),
    "kneel_work": stand("77_07", 1.3, 2.75, 12, straight=False),
    "pick_up": piece("115_01", 0.3, 3.5, centre=0),
    "hammer": stand("62_07", 2.3, 6.9, 14, fingers=HOLD),
    "saw": stand("62_03", 3.2, 9.4, 14, fingers=HOLD),
    "dig": stand("80_05", 1.9, 9.0, 18, fingers=HOLD),
    "chop": stand("80_71", 0.9, 8.9, 18, fingers=HOLD),
    "sit_down": until(piece("75_17", 0.28, 1.25, speed=0.62, straight=False), 0.58),
    "sit": stand("18_12", 3.9, 9.6, 24, straight=False),
    "sit_up": until(piece("75_17", 1.9, 2.68, speed=0.62, straight=False), 0.52, True),
    "sit_talk": stand("18_12", 0.6, 9.2, 24, straight=False),
    "fall": piece("77_16", 0.55, 3.5, straight=False, reverse=True, speed=2.3, centre=0, fingers=FLAT),
    "down": stand("77_16", 0.2, 1.3, 6, fingers=FLAT, straight=False),
    "get_up": piece("77_16", 0.55, 4.6, straight=False, speed=1.35, centre=-1),
    "rifle_idle": armed(CALM, PATROL),
    "rifle_look": armed(stand("137_28", 14.5, 23.5), PATROL),
    "rifle_walk": armed(WALK, PATROL),
    "rifle_sneak": armed(SNEAK, CREEP),
    "rifle_run": armed(RUN, PORT),
    "rifle_aim": rifle_aim,
    "rifle_fire": rifle_fire,
    "rifle_reload": rifle_reload,
    "carry_idle": carry_box(CALM),
    "carry_walk": carry_box(SLOW),
}


def track(m, r):
    w, hand = r.ix[M.WEAPON], r.ix["hand.R"]
    spot = [(GRIP_IN_HAND).tolist()]
    if m.weapon is not None:
        p = m.positions()[:, hand]
        g = m.delta[:, hand] @ r.rest[hand]
        m.delta[:, w] = m.weapon[1] @ r.rest[w].T
        spot = np.round(np.einsum("tji,tj->ti", g, m.weapon[0] - p), 5).tolist()
    loc = M.quats(m.local())
    bones = {}
    for i, n in enumerate(r.names):
        if n == "root":
            continue
        q = loc[:, i]
        if np.abs(q - q[0]).max() < 2e-4:
            q = q[:1]
        bones[n] = np.round(q, 5).tolist()
    h = m.hips * np.array([-1.0, 1, -1])
    return dict(fps=m.fps, frames=len(m), loop=bool(m.loop), speed=round(m.speed, 3), bones=bones, hips=np.round(h, 5).tolist(), weapon=spot, events=m.events)


def main(names):
    r = people_export.game_rig("hunter")
    path = f"{ROOT}/.scratch/people_anims.json"
    out = json.load(open(path)) if names and os.path.exists(path) else {}
    for n in names or CLIPS:
        t = time.time()
        m = CLIPS[n](r)
        out[n] = track(m, r)
        s = M.sole_points(m)[..., 1]
        print(f"{n:16s} {len(m):4d} frames  hips {m.hips[0, 1]:.2f} {m.hips[-1, 1]:.2f}  speed {m.speed:.2f}  lowest sole {s.min():+.3f}  {time.time() - t:.1f} s", flush=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, "w"))


if __name__ == "__main__":
    main(sys.argv[1:])
