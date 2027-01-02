"""Walk, run and turn cycles from a handful of numbers per species.

A planted foot moves back exactly as fast as the animal goes forward, which is what keeps it from sliding in the game. Its
heel rises at the end of the stance while the toe joint stays where it is."""
from dataclasses import dataclass, field

import numpy as np

from .anim import FPS, Feet, keys
from .curves import smoothstep


@dataclass
class Gait:
    speed: float                    # metres per second
    stride: float                   # metres per full cycle
    duty: float = 0.62              # share of the cycle a foot is on the ground
    lift: float = 0.10              # height of the swinging foot, hip heights
    heel: float = 42.0              # heel lift when the foot leaves the ground
    heel_swing: float = 60.0
    toe_up: float = 12.0
    curl: float = 24.0              # toes close while the foot is in the air
    push: float = 0.34              # share of the stance in which the heel rises
    bob: float = 0.012              # vertical movement of the pelvis, hip heights
    vault: float = 1.0              # 1 highest over the standing leg (walk), -1 lowest there (run)
    sway: float = 0.025
    roll: float = 2.5
    yaw: float = 4.0
    pitch: float = 0.8              # nodding twice per cycle
    lean: float = 0.0               # constant body pitch
    crouch: float = -0.012
    narrow: float = 0.35            # how far the feet swing in under the body
    shift: float = 0.02             # middle of the step relative to the standing pose, hip heights
    spine_yaw: float = 1.0          # counter rotation of the chest relative to pelvis yaw
    neck: float = 0.0
    curve: float = 0.0
    nod: float = 1.5                # head movement twice per cycle
    gaze: float = 0.0               # constant head pitch
    level: float = 0.85
    tail: float = 8.0               # sideways wave of the tail, degrees in total
    tail_lag: float = 0.055         # delay from joint to joint in cycles
    tail_lift: float = 0.0
    tail_bounce: float = 2.0
    jaw: float = 0.0
    arm: float = 6.0
    arm_rest: tuple = (0.0, 0.0)    # constant (upper arm, elbow) angles
    phases: dict = field(default_factory=dict)      # leg -> phase; default: biped
    fore: dict = field(default_factory=dict)        # overrides for the forelegs of quadrupeds
    fore_sway: float = 0.0
    breath: float = 1.0
    clav: float = 7.0
    carry: dict = None                              # quadruped on its hind legs: f, h, swing of the carried forefeet (hip heights), heel, toes
    gallop: float = 0.0                             # degrees of rocking once per stride


def foot_cycle(t, phase, duty, g, stride, H):
    """Forward offset (m), height (m), heel, toes, contact for phase array t (cycles)."""
    x = np.mod(t - phase, 1.0)
    on = x < duty
    S = stride * duty
    u = np.clip((x - duty) / (1 - duty), 0, 1)
    m = -stride * (1 - duty)
    h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
    h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    f = np.where(on, S * (.5 - x / duty), h00 * -S / 2 + h10 * m + h01 * S / 2 + h11 * m)
    h = np.where(on, 0.0, np.sin(np.pi * u ** .86) ** 1.45) * g["lift"] * H
    sw = 1 - duty
    heel = keys(x, [(0, 0), (duty * (1 - g["push"]), 0), (duty, g["heel"]), (duty + .24 * sw, g["heel_swing"]), (duty + .80 * sw, -g["toe_up"]), (1, 0)])
    toes = keys(x, [(0, 0), (duty, 0), (duty + .30 * sw, -g["curl"] - .25 * g["heel_swing"]), (duty + .80 * sw, g["toe_up"]), (1, 0)])
    return f, h, heel, toes, on


def cycle(body, g: Gait, turn=0.0):
    """turn: degrees the body rotates per cycle (to the right); then the feet walk on a circle around the middle of the body."""
    H = body.H
    n = max(int(round(g.stride / max(g.speed, 1e-6) * FPS)) if g.speed > 0 else 30, 9)
    t = np.linspace(0, 1, n + 1)
    period = n / FPS
    hind = dict(lift=g.lift, heel=g.heel, heel_swing=g.heel_swing, toe_up=g.toe_up, curl=g.curl, push=g.push, duty=g.duty, narrow=g.narrow, shift=g.shift)
    fore = {**hind, **g.fore}
    phases = g.phases or {"HR": 0.0, "HL": 0.5}
    feet, contacts = {}, {}
    centre = np.array([0.5 * (body.legs["FR"].toe[0] + body.legs["HR"].toe[0]) if body.quad else body.legs["HR"].ball[0] * .4, 0, 0])
    for k, l in body.legs.items():
        q = fore if k[0] == "F" else hind
        f, h, heel, toes, on = foot_cycle(t, phases[k], q["duty"], q, g.stride, H)
        pos = np.tile(l.toe, (n + 1, 1)).astype(float)
        yaw = np.zeros(n + 1)
        if turn:
            a, _, _, _, _ = foot_cycle(t, phases[k], q["duty"], q, turn, H)
            c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
            r = pos - centre
            pos = np.stack([c * r[:, 0] - s * r[:, 2], r[:, 1], s * r[:, 0] + c * r[:, 2]], 1) + centre
            yaw = a * l.sign
        else:
            pos[:, 2] *= 1 - q["narrow"]
        pos[:, 0] += f + q["shift"] * H
        pos[:, 1] += h
        if l.tip:
            # Toes only curl as far as the foot is off the ground, so the claws never cut through it.
            toes = np.maximum(toes, -np.degrees(np.arcsin(np.clip((h - .006 * H) / l.tip, 0, 1))))
        free = np.zeros(n + 1)
        if g.carry and k[0] == "F":
            b = g.carry
            a = 2 * np.pi * (t - (0.5 if k[1] == "R" else 0.0))
            pos = np.tile(l.toe, (n + 1, 1)).astype(float)
            pos[:, 0] += (b.get("f", 0) + b.get("swing", .05) * np.cos(a)) * H
            pos[:, 1] += (b.get("h", .2) + b.get("swing", .05) * .5 * np.sin(a)) * H
            heel, toes, free, on = np.full(n + 1, b.get("heel", 40.0)), np.full(n + 1, b.get("toes", -50.0)), np.ones(n + 1), np.zeros(n + 1, bool)
        feet[k] = Feet(pos, heel, yaw, toes, np.zeros(n + 1), free, on)
        if on.any():
            contacts[k] = float(np.mod(phases[k], 1.0) * period)
    w = 2 * np.pi
    mid = phases["HR"] + g.duty / 2                 # the right hind leg stands below the hip
    c1, c2 = np.cos(w * (t - mid)), np.cos(2 * w * (t - mid))
    ch = dict(h=g.crouch + g.vault * g.bob * (c2 + .22 * np.cos(4 * w * (t - mid) + .8)), s=g.sway * c1, roll=-g.roll * c1,
              yaw=-g.yaw * np.cos(w * (t - phases["HR"])), pitch=g.lean + g.pitch * np.sin(2 * w * (t - mid) + .6),
              f=.15 * g.bob * np.sin(2 * w * (t - mid)))
    if g.gallop:
        a = w * (t - phases["HR"] - .10)
        ch["pitch"] = ch["pitch"] + g.gallop * np.sin(a)
        ch["h"] = ch["h"] - .0035 * g.gallop * np.cos(2 * a + .6)
        ch["f"] = ch["f"] + .003 * g.gallop * np.cos(a)
    ch["sp_yaw"] = -ch["yaw"] * g.spine_yaw * 1.25
    ch["sp_roll"] = -ch["roll"] * .8 + g.fore_sway * np.cos(w * (t - mid) + 1.2)
    ch["sp_pitch"] = -.5 * g.pitch * np.sin(2 * w * (t - mid) + 1.3)
    if g.gallop:
        ch["sp_pitch"] = ch["sp_pitch"] - .7 * g.gallop * np.sin(w * (t - phases["HR"] - .22))
    ch["nk_pitch"] = g.neck + g.nod * np.sin(2 * w * (t - mid) - .5)
    ch["nk_curl"] = g.curve + .8 * g.nod * np.sin(2 * w * (t - mid) + .9)
    ch["nk_yaw"] = .25 * g.yaw * np.cos(w * (t - phases["HR"]) + .5)
    ch["level"], ch["hd_pitch"] = g.level, g.gaze + .45 * g.nod * np.sin(2 * w * (t - mid) - 1.4)
    ch["hd_roll"] = .25 * g.roll * c1
    k = np.arange(len(body.tail))
    amp = np.interp(k, [0, len(k) - 1], [.7, 1.35]) / len(k)
    ch["tl_yaw_j"] = g.tail * amp * np.cos(w * (t[:, None] - phases["HR"] - .10 - g.tail_lag * k))
    ch["tl_pitch_j"] = g.tail_bounce * amp * np.sin(2 * w * (t[:, None] - mid - g.tail_lag * 1.1 * k) + .4)
    ch["tl_pitch"] = g.tail_lift
    if turn:
        sgn = np.sign(turn)
        ch["nk_yaw"] = ch["nk_yaw"] + sgn * 14
        ch["sp_yaw"] = ch["sp_yaw"] + sgn * 7
        ch["gaze_yaw"] = sgn * 22.0
        ch["tl_yaw"] = sgn * 16.0
    ch["jaw"] = g.jaw + .12 * g.jaw * np.sin(2 * w * t)
    ch["breath"] = g.breath * np.sin(w * t - .5)
    for s, sg in (("R", 1.0), ("L", -1.0)):
        ch["arm_pitch." + s] = g.arm_rest[0] - sg * g.arm * np.cos(w * (t - phases["HR"]) - .5)
        ch["elbow." + s] = g.arm_rest[1] - .6 * sg * g.arm * np.cos(w * (t - phases["HR"]) - 1.1)
        if body.quad:
            x = (feet["F" + s].pos[:, 0] - body.legs["F" + s].toe[0]) * (0 if g.carry else 1)
            ch["clav." + s] = np.clip(x / (g.stride * g.duty * .5 + 1e-6), -1.3, 1.3) * g.clav
    b = body.solve(n + 1, ch, feet, loop=True)
    b.info.update(loop=True, length=period, speed=g.stride / period if not turn else 0.0, turn=turn / period, stride=g.stride, steps=contacts, period=period)
    if not turn:
        b.info["drift"] = drift(body, b, feet, g.stride / period)
    return b


def drift(body, baked, feet, speed):
    """Largest movement of a planted foot against the ground (m), measured on the baked bones also between the key frames."""
    worst = 0.0
    from .gltf import C
    n = baked.rot.shape[0]
    ts = np.arange(0, n - 1, .5)
    i = ts.astype(int)
    a = (ts - i)[:, None, None]
    q = baked.rot[i] * (1 - a) + baked.rot[i + 1] * a
    q = q / np.linalg.norm(q, axis=2, keepdims=True)
    p = baked.pos[i] * (1 - a) + baked.pos[i + 1] * a
    rig = body.rig
    R, T = np.zeros((len(ts), len(rig.names), 3, 3)), np.zeros((len(ts), len(rig.names), 3))
    x, y, z, w = np.moveaxis(q, 2, 0)
    m = np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                  np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                  np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)
    for b in range(len(rig.names)):
        k = rig.parent[b]
        if k < 0:
            R[:, b], T[:, b] = m[:, b], p[:, b]
        else:
            R[:, b] = R[:, k] @ m[:, b]
            T[:, b] = T[:, k] + np.einsum("fij,fj->fi", R[:, k], p[:, b])
    for k, l in body.legs.items():
        on = feet[k].contact
        b = body.ix[l.bones[-1]] if len(l.bones) > 4 else body.ix[l.bones[3]]
        pt = T[:, b] @ C
        if len(l.bones) <= 4:
            pt = pt + np.einsum("fij,j->fi", R[:, b], C @ rig.basis[b] @ np.zeros(3)) @ C
            pt = pt + (np.einsum("fij,j->fi", R[:, b], rig.basis[b].T @ (l.toe - l.ball))) @ C
        sel = on[i] & on[np.minimum(i + 1, n - 1)]
        # Groups of consecutive samples are one stance each.
        g = np.flatnonzero(sel)
        for run in np.split(g, np.flatnonzero(np.diff(g) > 1) + 1):
            if len(run) < 3:
                continue
            ground = pt[run, 0] + speed * ts[run] / FPS
            worst = max(worst, np.ptp(ground), np.ptp(pt[run, 1]), np.ptp(pt[run, 2]))
    return worst
