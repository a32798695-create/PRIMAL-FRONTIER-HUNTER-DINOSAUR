"""All clips of an animal: cycles from gait.py and actions written as channel keys. Species files override numbers in their
ANIM table and may add clips of their own (function clips(k) returning {name: Baked})."""
from types import SimpleNamespace

import numpy as np

from .anim import FPS, Body, Feet, follow, keys
from .curves import smoothstep
from .gait import Gait, cycle


class Kit:
    """Short hand for writing clips of one animal. Times in keys are multiples of `tau`, which grows with the size."""

    def __init__(self, body, anim):
        self.b, self.a = body, anim
        self.tau = anim.get("tau", (body.H / 1.5) ** .5)
        self.H = body.H
        h = body.ix
        w = body.sw
        col = lambda names: w[:, [h[n] for n in names if n in h]].sum(1)
        self.head_sel = col(["head", "jaw"]) > .5
        self.trunk_sel = col(["pelvis", "breath", "throat"] + body.spine + body.neck[:1] + body.tail[:2]) > .6
        self.body_sel = col(["head", "jaw", "pelvis", "breath", "throat"] + body.spine + body.neck + body.tail) > .5
        self.cache = {}

    def make(self, length, ch, feet=None, loop=False, tail_lag=.10, ground=None, stretch=1.0, **info):
        """ch: channel -> number, [(t, v)...] or array. tail_lag: seconds per joint of soft tail follow-through."""
        n = max(int(round(length * stretch * self.tau * FPS)), 6)
        t = np.linspace(0, length, n + 1)
        c = {}
        for k, v in ch.items():
            if isinstance(v, np.ndarray) and len(v) != n + 1:
                v = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(v)), v)
            c[k] = np.asarray(v, float) if isinstance(v, np.ndarray) else keys(t, v, length if loop and not np.isscalar(v) and self._cyclic(v, length) else None)
        m = len(self.b.tail)
        if tail_lag:
            # The tail answers body movement late: every joint follows the one before it.
            base_y = c.pop("tl_yaw", np.zeros(n + 1)) + 0.0
            base_p = c.pop("tl_pitch", np.zeros(n + 1)) + 0.0
            drive_y = base_y + .55 * (c.get("yaw", 0) + .5 * c.get("sp_yaw", 0)) * np.ones(n + 1)
            drive_p = base_p + .45 * c.get("pitch", 0) * np.ones(n + 1)
            ys, ps = [], []
            for j in range(m):
                drive_y = follow(drive_y, tail_lag * self.tau * (.5 + .12 * j), loop=loop)
                drive_p = follow(drive_p, tail_lag * self.tau * (.5 + .12 * j), loop=loop)
                k = np.interp(j, [0, m - 1], [.8, 1.25]) / m
                ys.append(drive_y * k)
                ps.append(drive_p * k)
            c["tl_yaw_j"] = np.stack(ys, 1) + c.get("tl_yaw_j", 0)
            c["tl_pitch_j"] = np.stack(ps, 1) + c.get("tl_pitch_j", 0)
        ft = self.b.rest_feet(n + 1)
        for k, fn in (feet or {}).items():
            for leg in ([k] if k in ft else [q for q in ft if q.startswith(k)]):
                for prop, v in fn.items():
                    val = keys(t, v)
                    f = ft[leg]
                    if prop[-1] in "fhs" and len(prop.lstrip("d")) == 1:
                        # f, h, s (or df, dh, ds): forward, up, outwards from the standing place in hip heights
                        i = "fhs".index(prop[-1])
                        f.pos[:, i] += val * self.H * (f_sign(leg) if i == 2 else 1.0)
                    else:
                        setattr(f, prop, val)
        out = self.b.solve(n + 1, c, ft, loop=loop)
        if ground is not None:
            # Keep a lying or falling body on the ground: lift or lower the pelvis by what its lowest point is off.
            on = keys(t, ground)
            for _ in range(3):
                low = self.b.lowest(out, self.body_sel)
                fix = np.where(on > 0, np.maximum(-low, -np.maximum(low, 0) * smoothstep(.5, 1, on)), np.maximum(-low, 0))
                c["h"] = c.get("h", 0) * np.ones(n + 1) + fix / self.H
                out = self.b.solve(n + 1, c, ft, loop=loop)
        elif "level" in c:
            # Muzzle and jaw never dip into the ground: the neck gives way.
            arm = np.linalg.norm(self.b.rig.head[self.b.ix["jaw"]] - self.b.rig.head[self.b.ix[self.b.neck[0]]]) * 1.15
            for _ in range(5):
                low = self.b.lowest(out, self.head_sel)
                if low.min() > -.004 * self.H:
                    break
                up = np.degrees(np.maximum(-low + .002 * self.H, 0) / arm) * 1.15
                up = np.maximum(up, np.convolve(np.pad(up, 2, mode="wrap" if loop else "edge"), np.ones(5) / 5, "valid"))
                c["nk_pitch"] = c.get("nk_pitch", 0) * np.ones(n + 1) + up
                out = self.b.solve(n + 1, c, ft, loop=loop)
        out.info.update(loop=loop, length=n / FPS, **info)
        if "hit" in out.info:
            out.info["hit"] = float(out.info["hit"] * self.tau * stretch)
        if "events" in out.info:
            out.info["events"] = [float(x * self.tau * stretch) for x in out.info["events"]]
        return out

    @staticmethod
    def _cyclic(v, length):
        v = sorted(v)
        return v[0][0] > 1e-6 or v[-1][0] < length - 1e-6 or abs(v[0][1] - v[-1][1]) < 1e-9

    def search(self, ch, name, lo, hi, goal, sel, steps=14):
        """Value of channel `name` in lo..hi for which the lowest point of the selected part is at height goal (metres).
        ch may hold functions of that value."""
        f = lambda x: self.b.lowest(self.b.solve(1, {k: (v(x) if callable(v) else v) for k, v in {**ch, name: x}.items()}), sel)[0] - goal
        a, b = lo, hi
        fa = f(a)
        for _ in range(steps):
            m = .5 * (a + b)
            fm = f(m)
            if (fm > 0) == (fa > 0):
                a, fa = m, fm
            else:
                b = m
        return .5 * (a + b)

    def breathe(self, length, amp=1.0, rate=1.0):
        t = np.linspace(0, 1, max(int(round(length * self.tau * FPS)), 6) + 1)
        x = np.sin(2 * np.pi * np.round(length * rate * .5 + .01) * t) if length * rate * .5 > .75 else np.sin(2 * np.pi * t)
        return amp * (x - .25 * np.cos(2 * np.arcsin(np.clip(x, -1, 1))))


def f_sign(leg):
    return 1.0 if leg.endswith("R") else -1.0


def blink(*times):
    """Blink channel keys for closing at the given times."""
    out = [(0, 0)]
    for t in times:
        out += [(t - .06, 0), (t, 1), (t + .05, 1), (t + .16, 0)]
    return out


def build(sp, sc, rig, model):
    a = sp.ANIM
    body = Body(rig, sp.RIG, model, a.get("quadruped", False), sc)
    k = Kit(body, a)
    out = {}
    walk, run = Gait(**a["walk"]), Gait(**a["run"])
    out["walk"] = cycle(body, walk)
    out["run"] = cycle(body, run)
    for name, s in (("turn_right", 1), ("turn_left", -1)):
        g = Gait(**{**a["walk"], "stride": 0.0001, "sway": walk.sway * .7, **a.get("turn", {})})
        g.speed = g.stride / a.get("turn_time", walk.stride / walk.speed)
        out[name] = cycle(body, g, turn=s * a.get("turn_angle", 50.0))
    acts = (quadruped if body.quad else biped)(k, a)
    out.update(acts)
    if a.get("mark"):
        out["mark"] = marking(k, a)
    if a.get("jump"):
        out["jump"] = jumping(k, a)
    if hasattr(sp, "clips"):
        out.update(sp.clips(k))
    report(body, k, out)
    return SimpleNamespace(clips=out, body_H=body.H)


def report(body, k, clips):
    """Numbers to look at after every build: what goes below the ground and by how much, sliding of planted feet, stretched legs."""
    for n, c in clips.items():
        y = body.points(c)[..., 1]
        f, i = np.unravel_index(y.argmin(), y.shape)
        d = c.info.get("drift")
        part = body.rig.names[int(body.sw[i].argmax())]
        flag = " <<<" if y.min() < -.022 * body.H or c.info["reach"] > 1.0 or (d or 0) > .006 * body.H else ""
        print(f"  {n:12s}{c.rot.shape[0] / FPS:5.2f} s  lowest {y.min():+.3f} {part:10s} reach {c.info['reach']:.3f}"
              + (f"  drift {d * 100:.2f} cm  speed {c.info['speed']:.2f}" if d is not None else "") + flag)


# --- postures shared by all animals ---------------------------------------------------------------------------------------------
def postures(k, a):
    """Finds the body positions for lying down and for reaching the ground with the muzzle."""
    p = a.get("rest_pose", {})
    lie = dict(pitch=p.get("pitch", 0.0), level=.9, hd_pitch=p.get("head", 0.0), nk_pitch=p.get("neck", -6.0), nk_curl=p.get("curl", 0.0), tl_pitch=p.get("tail", 0.0))
    b = k.b
    F = 1
    ft = b.rest_feet(F)
    for name, f in ft.items():
        f.fold[:] = p.get("fold_fore" if name[0] == "F" else "fold", 74.0)
    def low(h):
        return b.lowest(b.solve(1, {**lie, "h": h}, ft), k.trunk_sel)[0]
    lo, hi = -.95, 0.0
    for _ in range(14):
        m = .5 * (lo + hi)
        lo, hi = (lo, m) if low(m) > (p.get("rise", 0.0) - .012) * k.H else (m, hi)
    lie["h"] = .5 * (lo + hi)
    if not b.quad:
        lie["arm_pitch"], lie["elbow"] = p.get("arm", 48), p.get("elbow", 30)
    e = a.get("reach", {})
    shape = lambda x: dict(pitch=-e.get("pitch", 24) * x, h=-e.get("crouch", .10) * x, sp_pitch=-e.get("spine", 16) * x, nk_pitch=-e.get("neck", 62) * x,
                           nk_curl=e.get("curl", 0) * x, level=1.0, hd_pitch=-e.get("head", 46) * min(x, 1.0), tl_pitch=e.get("tail", 10) * x, f=e.get("f", -.05) * x)
    def touch(goal):
        lo_, hi_ = 0.0, 1.6
        for _ in range(14):
            m = .5 * (lo_ + hi_)
            if b.lowest(b.solve(1, shape(m)), k.head_sel)[0] > goal:
                lo_ = m
            else:
                hi_ = m
        return shape(.5 * (lo_ + hi_))
    return lie, touch


def lying(k, a):
    lie, _ = k.cache.setdefault("post", postures(k, a))
    p = a.get("rest_pose", {})
    T = a.get("lie_time", 2.4)
    fold, ffold = p.get("fold", 74.0), p.get("fold_fore", 74.0)
    out = {}
    path = lambda v, s=.0, e=1.0: [(0, 0), (T * (.10 + s), 0), (T * .55, v * .62), (T * .92, v), (T, v)]
    down = {c: path(v) for c, v in lie.items() if c not in ("level",)}
    down["level"] = .9
    down["h"] = [(0, 0), (T * .08, .004), (T * .50, lie["h"] * .55), (T * .84, lie["h"] * 1.0), (T * .92, lie["h"] * .975), (T, lie["h"])]
    dip = -9 if k.b.quad else 5
    down["pitch"] = [(0, 0), (T * .40, lie["pitch"] + dip), (T * .85, lie["pitch"] + dip * .1), (T, lie["pitch"])]
    down["s"] = [(0, 0), (T * .35, .03), (T * .75, -.01), (T, 0)]
    down["blink"] = blink(T * .5)
    feet = {"H": dict(fold=[(0, 0), (T * .25, 2), (T * .85, fold), (T, fold)])}
    if k.b.quad:
        feet["F"] = dict(fold=[(0, 0), (T * .12, 2), (T * .60, ffold), (T, ffold)])
    out["rest_down"] = k.make(T, down, feet)
    L = 5.0
    hold = {c: v for c, v in lie.items()}
    ff = {"H": dict(fold=fold)}
    if k.b.quad:
        ff["F"] = dict(fold=ffold)
    out["rest"] = k.make(L, {**hold, "breath": k.breathe(L, 1.3), "h": lie["h"] + .003 * k.breathe(L), "nk_yaw": [(0, 0), (1.4, 7), (2.7, 4), (4.0, -6), (L, 0)],
                             "hd_yaw": [(0, 0), (1.2, 5), (2.5, 8), (3.8, -7), (L, 0)], "tl_yaw": [(0, 0), (1.7, 6), (3.6, -6), (L, 0)], "blink": blink(1.1, 3.3)}, ff, loop=True)
    up = {c: [(0, v), (T * .18, v), (T * .62, v * .35), (T * .95, 0), (T, 0)] for c, v in lie.items() if c != "level"}
    up["level"] = .9
    up["h"] = [(0, lie["h"]), (T * .10, lie["h"] * .98), (T * .48, lie["h"] * .55), (T * .86, .012), (T, 0)]
    up["pitch"] = [(0, lie["pitch"]), (T * .22, lie["pitch"] + 6), (T * .5, lie["pitch"] - (8 if k.b.quad else 5)), (T * .9, 0), (T, 0)]
    up["s"] = [(0, 0), (T * .4, -.03), (T * .75, .015), (T, 0)]
    uf = {"H": dict(fold=[(0, fold), (T * .25, fold * .8), (T * .75, 2), (T, 0)])}
    if k.b.quad:
        uf["F"] = dict(fold=[(0, ffold), (T * .45, ffold * .8), (T * .9, 2), (T, 0)])
    out["rest_up"] = k.make(T, up, uf)
    # Sleeping: head on the ground.
    L = 6.0
    base = {**hold}
    x = [1.0]
    def sl(v):
        return {**base, "nk_pitch": lie["nk_pitch"] - v, "nk_yaw": a.get("sleep_yaw", 26), "level": .8, "gaze_yaw": a.get("sleep_yaw", 26) * 1.2, "hd_pitch": -4}
    lo, hi = 0.0, 150.0
    ft = k.b.rest_feet(1)
    for n, f in ft.items():
        f.fold[:] = ffold if n[0] == "F" else fold
    for _ in range(13):
        m = .5 * (lo + hi)
        if k.b.lowest(k.b.solve(1, sl(m), ft), k.head_sel)[0] > .004 * k.H:
            lo = m
        else:
            hi = m
    s = sl(.5 * (lo + hi))
    out["sleep"] = k.make(L, {**s, "h": lie["h"] + .003 * k.breathe(L, 1, .7), "breath": k.breathe(L, 1.6, .7), "blink": 1.0, "tl_yaw": a.get("sleep_tail", 34)}, ff, loop=True)
    return out


def dying(k, a):
    """Stagger, legs give way, the body drops on its right side; neck, head and tail arrive later."""
    d = a.get("death", {})
    T = d.get("time", 2.7)
    side = d.get("roll", 82.0)
    b = k.b
    # Neck and tail bend until they touch the ground.
    def bend(channel, sel, lo, hi, base):
        f = lambda x: {**base, channel: x}
        for _ in range(12):
            m = .5 * (lo + hi)
            c = b.solve(1, f(m), _dead_feet(k, 1, d))
            base_low = b.lowest(c, k.trunk_sel)[0]
            if b.lowest(c, sel)[0] - base_low > .01 * k.H:
                lo = m
            else:
                hi = m
        return .5 * (lo + hi)
    h = k.b.ix
    tail_sel = b.sw[:, [h[n] for n in b.tail[3:]]].sum(1) > .5
    base = dict(roll=side, h=-.5, nk_pitch=d.get("neck", -8), level=0.0)
    ny = bend("nk_yaw", k.head_sel, -40, 75, base)
    ty = bend("tl_yaw", tail_sel, -40, 70, base)
    t0 = d.get("fall", 1.0)
    ch = dict(
        roll=[(0, 0), (.25, -5), (.55, 4), (t0, 14), (t0 + .55, side * .86), (t0 + .72, side * 1.04), (t0 + .95, side * .985), (T, side)],
        h=[(0, 0), (.20, .01), (.55, -.10), (t0, -.26), (t0 + .55, -.60), (T, -.62)],
        pitch=[(0, 0), (.22, 6), (.60, -7), (t0 + .2, -4), (t0 + .7, 0), (T, 0)], yaw=[(0, 0), (.5, -4), (t0 + .6, 7), (T, 7)],
        nk_pitch=[(0, 0), (.20, 24), (.62, -16), (t0 + .2, 10), (t0 + .9, d.get("neck", -8)), (T, d.get("neck", -8))],
        nk_yaw=[(0, 0), (.3, -12), (.8, 8), (t0 + .45, -18), (t0 + .88, ny * 1.05), (t0 + 1.08, ny * .93), (t0 + 1.25, ny), (T, ny)],
        hd_pitch=[(0, 0), (.22, 16), (.7, -10), (t0 + .9, 0), (T, 0)], level=[(0, .7), (t0, .3), (t0 + .5, 0), (T, 0)],
        tl_yaw=[(0, 0), (.4, 12), (t0 + .3, -14), (t0 + 1.0, ty * 1.05), (t0 + 1.3, ty), (T, ty)], tl_pitch=[(0, 0), (.3, 14), (1.0, -6), (T, 0)],
        jaw=[(0, 0), (.16, 30), (.6, 12), (t0 + .5, 24), (t0 + 1.1, 9), (T, 8)], blink=[(0, 0), (t0 + .5, .15), (t0 + 1.2, .7), (T, .82)],
        arm_pitch=[(0, 0), (.3, -18), (t0 + .6, 22), (T, 14)], breath=[(0, .5), (.3, 1.4), (t0, -.3), (T, -.8)])
    n = max(int(round(T * k.tau * FPS)), 6)
    t = np.linspace(0, T, n + 1)
    df = _dead_feet(k, n + 1, d)
    feet = {}
    for leg, f in df.items():
        late = .10 if leg.endswith("L") else 0.0
        fr = keys(t, [(0, 0), (t0 - .05 + late, 0), (t0 + .42 + late, 1), (T, 1)])
        rest = b.legs[leg].toe
        pos = np.tile(rest, (n + 1, 1)) * (1 - fr)[:, None] + f.pos * fr[:, None]
        heel = keys(t, [(0, 0), (t0 - .1, 0), (t0 + .5, f.heel[0]), (T, f.heel[0])])
        toes = keys(t, [(0, 0), (t0, 0), (t0 + .5, f.toes[0]), (T, f.toes[0])])
        feet[leg] = Feet(pos, heel, np.zeros(n + 1), toes, np.zeros(n + 1), fr)
    c = {x: keys(t, v) for x, v in ch.items()}
    m = len(b.tail)
    c["tl_yaw_j"] = np.stack([follow(c["tl_yaw"], .05 * k.tau * (1 + .4 * j)) * np.interp(j, [0, m - 1], [.8, 1.25]) / m for j in range(m)], 1)
    c.pop("tl_yaw")
    out = b.solve(n + 1, c, feet)
    for _ in range(4):
        low = b.lowest(out)
        w = smoothstep(t0 - .25, t0 + .35, t)
        c["h"] = c["h"] + np.where(low < 0, -low, -low * w) / k.H
        out = b.solve(n + 1, c, feet)
    out.info.update(loop=False, length=n / FPS, fall=float((t0 + .58) * k.tau))
    return {"death": out}


def _dead_feet(k, F, d):
    """Feet of an animal on its side, in body space: half bent, the lower leg a little further forward."""
    out = k.b.rest_feet(F)
    for leg, f in out.items():
        l = k.b.legs[leg]
        up = d.get("legs", .22) * k.H
        fwd = (d.get("legs_f", .16) if leg[0] == "H" else d.get("fore_f", -.12)) * k.H
        f.pos[:] = l.toe + np.array([fwd * (1.25 if leg.endswith("R") else .5), up * (1.0 if leg.endswith("R") else .8), 0]) * 1.0
        f.pos[:, 2] *= .72 if leg.endswith("R") else .55
        f.heel[:] = d.get("heel", 34)
        f.toes[:] = -d.get("toes", 46)
        f.free[:] = 1.0
    return out


def marking(k, a):
    """Scent marking: cheek and neck are rubbed along a post, then one hind foot scrapes the ground twice."""
    m = a["mark"] if isinstance(a["mark"], dict) else {}
    T = m.get("time", 3.0)
    yaw, low = m.get("yaw", 30), m.get("low", -16)
    rub = [(.30 + .30 * i, yaw + (9 if i % 2 else -9)) for i in range(6)]
    roll = [(.30 + .30 * i, 16 if i % 2 else -12) for i in range(6)]
    f0 = m.get("scrape", .24)
    foot = dict(df=[(0, 0), (1.95, 0), (2.10, f0 * .7), (2.28, -f0), (2.42, f0 * .6), (2.62, -f0), (2.80, 0), (T, 0)],
                dh=[(0, 0), (1.95, 0), (2.03, .10), (2.10, .01), (2.28, .0), (2.35, .10), (2.42, .01), (2.62, .0), (2.71, .08), (2.80, 0), (T, 0)],
                heel=[(0, 0), (1.95, 0), (2.06, 24), (2.12, 2), (2.28, 30), (2.36, 30), (2.44, 2), (2.62, 30), (2.80, 0), (T, 0)], toes=[(0, 0), (2.02, 0), (2.10, -16), (2.28, -20), (2.62, -20), (2.80, 0), (T, 0)])
    ch = dict(nk_yaw=[(0, 0)] + rub + [(2.15, 6), (T, 0)], nk_pitch=[(0, 0), (.3, low), (.9, low - 9), (1.5, low + 4), (2.1, 4), (T, 0)], hd_roll=[(0, 0)] + roll + [(2.2, 0), (T, 0)],
              hd_yaw=[(0, 0)] + [(t, v * .35) for t, v in rub] + [(2.1, 0), (T, 0)], level=.7, sp_yaw=[(0, 0), (.4, 7), (1.7, 5), (2.2, 0), (T, 0)], s=[(0, 0), (.4, .03), (1.7, .03), (2.0, -.05), (2.7, -.05), (T, 0)],
              h=[(0, 0), (.5, -.035), (1.7, -.03), (2.1, .0), (T, 0)], pitch=[(0, 0), (.5, -5), (1.7, -4), (2.1, 3), (2.7, 3), (T, 0)], tl_yaw=[(0, 0), (.6, -12), (1.3, 10), (2.2, -14), (2.5, 12), (T, 0)],
              blink=[(0, 0), (.4, .75), (1.7, .7), (1.95, 0), (T, 0)], breath=[(0, 0), (.5, 1), (1.1, -.6), (1.7, 1), (T, 0)])
    return k.make(T, ch, {"HR": foot}, hit=.9, events=[2.28, 2.62])


def jumping(k, a):
    """Leap of a light animal: a short crouch, push off (hit), legs gathered, feet first to the ground."""
    T = 1.0
    leg = lambda d: dict(f=[(0, 0), (.16, 0), (.25, -.24), (.44, .00 + d), (.66, .24 + d), (.78, .02), (T, 0)], h=[(0, 0), (.16, 0), (.25, .03), (.44, .22), (.64, .12), (.76, 0), (T, 0)],
                         heel=[(0, 0), (.10, 20), (.22, 68), (.44, 60), (.66, 8), (.76, 0), (T, 0)], toes=[(0, 0), (.2, -6), (.30, -38), (.60, 10), (.76, 0), (T, 0)], free=[(0, 0), (.18, 0), (.25, 1), (.72, 1), (.77, 0), (T, 0)])
    ch = dict(h=[(0, 0), (.11, -.17), (.24, .06), (.45, .05), (.68, .0), (.82, -.19), (T, 0)], pitch=[(0, 0), (.11, -9), (.26, 15), (.5, 3), (.7, -7), (.84, -9), (T, 0)], nk_pitch=[(0, 0), (.12, -10), (.3, 10), (.7, 6), (.84, -14), (T, 0)],
              level=.95, tl_pitch=[(0, 0), (.14, 12), (.34, -20), (.62, 14), (.84, 10), (T, 0)], arm_pitch=[(0, 0), (.14, -20), (.36, 34), (.7, 12), (T, 0)], arm_out=[(0, 0), (.4, 22), (.75, 6), (T, 0)], jaw=[(0, 0), (.3, 12), (.8, 4), (T, 0)])
    return k.make(T, ch, {"HR": leg(.04), "HL": leg(-.06)}, hit=.17)


# --- two-legged animals ---------------------------------------------------------------------------------------------------------
def biped(k, a):
    lie, touch = k.cache.setdefault("post", postures(k, a))
    i = a.get("idle", {})
    L = 5.0
    sway, curious = i.get("sway", .010), i.get("look", 6.0)
    ar = a["walk"].get("arm_rest", (0, 0))
    arms = dict(arm_pitch=ar[0], elbow=ar[1])
    out = {}
    out["idle"] = k.make(L, {**arms, "breath": k.breathe(L), "s": [(0, 0), (1.3, sway), (2.6, sway * .3), (3.9, -sway), (L, 0)], "roll": [(0, 0), (1.3, -.9), (3.9, .9), (L, 0)],
                             "h": -.004 + .0022 * k.breathe(L), "nk_pitch": i.get("neck", 0) + .9 * k.breathe(L), "nk_yaw": [(0, 0), (.9, curious), (2.0, curious * .8), (3.0, -curious * .9), (4.3, -curious * .5), (L, 0)],
                             "level": .8, "hd_yaw": [(0, 0), (.8, curious * .9), (2.1, curious * .5), (2.8, -curious * .8), (4.3, -curious * .6), (L, 0)], "hd_pitch": [(0, 0), (1.6, -2), (3.4, 1.5), (L, 0)],
                             "tl_yaw": [(0, 0), (1.2, i.get("tail", 9)), (3.5, -i.get("tail", 9)), (L, 0)], "tl_pitch": .8 * k.breathe(L), "blink": blink(1.0, 3.1),
                             "jaw": i.get("jaw", 0.0) + .6 * k.breathe(L), "grip": [(0, 0), (1.9, 0), (2.2, 14), (2.6, 0), (L, 0)]}, loop=True, stretch=i.get("length", 5.0) / 5.0)
    T = 4.6
    q = i.get("turn", 32.0)
    out["idle_look"] = k.make(T, {**arms, "breath": k.breathe(T), "nk_pitch": [(0, 0), (.7, 9), (3.6, 7), (T, 0)], "nk_yaw": [(0, 0), (.55, q * .8), (1.7, q), (2.35, -q * .7), (3.5, -q), (T, 0)],
                                  "gaze_yaw": [(0, 0), (.45, q * 1.1), (1.7, q * 1.5), (2.25, -q * 1.1), (3.5, -q * 1.5), (T, 0)], "level": [(0, .8), (.5, 1), (4.0, 1), (T, .8)],
                                  "hd_pitch": [(0, 0), (.8, 6), (1.3, 1), (1.6, 5), (2.8, 4), (T, 0)], "hd_roll": [(0, 0), (1.0, 7), (2.7, -7), (T, 0)], "sp_yaw": [(0, 0), (1.4, 5), (3.3, -5), (T, 0)],
                                  "tl_yaw": [(0, 0), (1.3, -12), (3.2, 13), (T, 0)], "blink": blink(.5, 2.3), "jaw": [(0, 0), (1.1, 4), (1.6, 0), (T, 0)], "throat": [(0, 0), (1.2, .5), (1.6, 0), (T, 0)],
                                  "s": [(0, 0), (1.5, sway), (3.2, -sway), (T, 0)]})
    gr = touch(.0)
    up = {c: v for c, v in gr.items()}
    def scaled(f):
        return {c: (v * f if c not in ("level",) else v) for c, v in gr.items()}
    L = 3.6
    w = a.get("tug", 1.0)
    hi = .78
    move = lambda c, a1=1.0, a2=hi: [(0, gr[c] * a1), (.55, gr[c] * a1), (1.15, gr[c] * a2), (1.9, gr[c] * a2), (2.5, gr[c] * a1), (L, gr[c] * a1)]
    out["eat"] = k.make(L, {**arms, **{c: move(c) for c in ("pitch", "h", "sp_pitch", "nk_pitch", "nk_curl", "tl_pitch", "f")}, "level": 1.0,
                            "hd_pitch": [(0, gr["hd_pitch"]), (.5, gr["hd_pitch"] - 4), (1.15, gr["hd_pitch"] + 22 * w), (1.9, gr["hd_pitch"] + 26 * w), (2.5, gr["hd_pitch"]), (L, gr["hd_pitch"])],
                            "hd_yaw": [(0, 0), (.5, 0), (.75, 11 * w), (.98, -12 * w), (1.2, 7 * w), (1.5, 0), (L, 0)], "hd_roll": [(0, 0), (.5, 0), (.75, 13 * w), (.98, -13 * w), (1.25, 0), (L, 0)],
                            "nk_yaw": [(0, 0), (.5, 0), (.78, 7 * w), (1.0, -8 * w), (1.3, 0), (L, 0)], "jaw": [(0, 5), (.18, 24), (.40, 2), (1.15, 4), (1.32, 18), (1.48, 3), (1.66, 16), (1.82, 3), (2.2, 8), (2.75, 22), (3.0, 3), (3.3, 9), (L, 5)],
                            "throat": [(0, 0), (1.8, 0), (2.05, .9), (2.4, 0), (L, 0)], "tl_yaw": [(0, 0), (1.0, -8), (2.2, 8), (L, 0)], "breath": k.breathe(L), "blink": blink(1.5)}, loop=True, stretch=a.get("eat_time", 3.6) / 3.6)
    L = 4.2
    out["drink"] = k.make(L, {**arms, **{c: [(0, gr[c]), (1.9, gr[c]), (2.6, gr[c] * .62), (3.3, gr[c] * .62), (L, gr[c])] for c in ("pitch", "h", "sp_pitch", "nk_pitch", "nk_curl", "tl_pitch", "f")}, "level": 1.0,
                              "hd_pitch": [(0, gr["hd_pitch"] * .55), (1.9, gr["hd_pitch"] * .55), (2.6, 16), (3.3, 18), (L, gr["hd_pitch"] * .55)],
                              "jaw": [(0, 4), (.3, 9), (.6, 4), (.9, 9), (1.2, 4), (1.5, 9), (1.8, 5), (2.5, 3), (L, 4)], "throat": [(0, 0), (2.5, 0), (2.8, 1), (3.1, .1), (3.3, .8), (3.6, 0), (L, 0)],
                              "tl_yaw": [(0, 0), (1.2, 7), (3.0, -7), (L, 0)], "breath": k.breathe(L, .7), "blink": blink(2.7)}, loop=True)
    out.update(lying(k, a))
    L = 3.0
    al = a.get("alert", {})
    out["alert"] = k.make(L, {**arms, "pitch": al.get("pitch", 5), "h": .008 + .002 * k.breathe(L), "nk_pitch": al.get("neck", 14), "nk_curl": al.get("curl", -6), "level": 1.0, "hd_pitch": al.get("head", 2),
                              "gaze_yaw": [(0, 0), (.35, 12), (1.3, 13), (1.6, -11), (2.7, -12), (L, 0)], "nk_yaw": [(0, 0), (.45, 7), (1.3, 8), (1.8, -6), (2.7, -7), (L, 0)],
                              "tl_pitch": al.get("tail", 8), "tl_yaw": [(0, 0), (1.0, 5), (2.3, -5), (L, 0)], "breath": k.breathe(L, .8, 1.6), "blink": blink(1.45), "sp_pitch": 2, "jaw": al.get("jaw", 0)}, loop=True)
    r = a.get("roar", {})
    T, o = 2.9, r.get("open", 48)
    shake = [(1.02 + .11 * j, (1 if j % 2 else -1) * r.get("shake", 4.0) * (1 - j / 14)) for j in range(11)]
    out["roar"] = k.make(T, {**arms, "pitch": [(0, 0), (.55, 9), (.95, -7), (1.9, -5), (2.4, -1), (T, 0)], "h": [(0, 0), (.5, .012), (.95, -.045), (2.0, -.035), (T, 0)], "f": [(0, 0), (.5, -.06), (.95, .09), (2.0, .07), (T, 0)],
                             "nk_pitch": [(0, 0), (.5, r.get("rear", 22)), (.95, r.get("neck", -8)), (2.0, r.get("neck", -8) + 5), (T, 0)], "nk_curl": [(0, 0), (.5, 14), (1.0, -8), (T, 0)], "level": [(0, .8), (.5, .9), (2.2, .9), (T, .8)],
                             "hd_pitch": [(0, 0), (.5, -12), (.95, r.get("head", 15)), (1.5, r.get("head", 15) + 5), (2.1, r.get("head", 15)), (T, 0)], "hd_yaw": [(0, 0), (.95, 0)] + shake + [(2.4, 0), (T, 0)],
                             "nk_yaw": [(0, 0), (.9, -7), (1.5, 9), (2.0, -4), (T, 0)], "jaw": [(0, 0), (.5, 5), (.82, o * .9), (1.1, o), (1.9, o * .92), (2.25, 10), (T, 0)], "throat": [(0, 0), (.5, .6), (.9, -.3), (1.2, .7), (1.5, .2), (1.8, .7), (2.2, 0), (T, 0)],
                             "tl_pitch": [(0, 0), (.5, -8), (1.0, 15), (2.0, 11), (T, 0)], "tl_yaw": [(0, 0), (.9, 9), (1.6, -13), (2.2, 6), (T, 0)], "breath": [(0, 0), (.55, 2.2), (1.9, -1.6), (T, 0)], "blink": [(0, 0), (.8, 0), (1.0, .55), (1.9, .5), (2.2, 0), (T, 0)],
                             "arm_out": [(0, 0), (.9, 14), (2.0, 10), (T, 0)], "grip": [(0, 0), (.9, -18), (2.0, -14), (T, 0)]}, hit=.95, stretch=r.get("time", 2.9) / 2.9)
    b = a.get("bite", {})
    T = 1.25
    R = b.get("reach", .30)
    low = b.get("low", 1.0)
    out["attack"] = k.make(T, {**arms, "f": [(0, 0), (.26, -.09), (.50, R), (.66, R * .95), (T, 0)], "h": [(0, 0), (.24, -.03), (.50, -.07 * low), (.7, -.06 * low), (T, 0)], "pitch": [(0, 0), (.24, 6), (.50, -11 * low), (.7, -9 * low), (T, 0)],
                               "nk_pitch": [(0, 0), (.26, 20), (.48, -16 * low), (.7, -13 * low), (T, 0)], "nk_curl": [(0, 0), (.26, 26), (.48, -20), (.7, -14), (T, 0)], "level": .9, "hd_pitch": [(0, 0), (.26, -4), (.44, 13), (.54, -10), (.72, -4), (T, 0)],
                               "jaw": [(0, 0), (.22, 12), (.42, b.get("open", 50)), (.52, 2), (.80, 0), (T, 0)], "hd_roll": [(0, 0), (.46, 9), (.62, -11), (.78, 7), (T, 0)], "hd_yaw": [(0, 0), (.5, 0), (.62, 8), (.76, -7), (.95, 0), (T, 0)],
                               "tl_pitch": [(0, 0), (.26, -7), (.52, 12), (T, 0)], "breath": [(0, 0), (.3, 1), (.55, -1), (T, 0)], "blink": [(0, 0), (.40, 0), (.50, .9), (.66, 0), (T, 0)],
                               "arm_pitch": [(0, ar[0]), (.5, ar[0] + 14), (T, ar[0])]}, hit=.50, tail_lag=.07, stretch=b.get("time", 1.25) / 1.25)
    T = .85
    out["hurt"] = k.make(T, {**arms, "s": [(0, 0), (.12, -.045), (.4, -.02), (T, 0)], "h": [(0, 0), (.13, -.035), (.45, -.01), (T, 0)], "roll": [(0, 0), (.12, -6), (.42, 2), (T, 0)], "sp_yaw": [(0, 0), (.12, -9), (.45, 3), (T, 0)],
                             "nk_yaw": [(0, 0), (.10, 20), (.34, -12), (T, 0)], "nk_pitch": [(0, 0), (.12, 16), (.45, 3), (T, 0)], "hd_roll": [(0, 0), (.12, 12), (.4, -5), (T, 0)], "level": .6, "jaw": [(0, 0), (.12, 26), (.5, 7), (T, 0)],
                             "tl_yaw": [(0, 0), (.15, 20), (.5, -9), (T, 0)], "blink": [(0, 0), (.08, 1), (.25, 1), (.4, 0), (T, 0)]}, tail_lag=.06)
    out.update(dying(k, a))
    return out


# --- four-legged animals --------------------------------------------------------------------------------------------------------
def quadruped(k, a):
    lie, touch = k.cache.setdefault("post", postures(k, a))
    i = a.get("idle", {})
    L = 5.0
    sway, curious = i.get("sway", .010), i.get("look", 6.0)
    out = {}
    out["idle"] = k.make(L, {"breath": k.breathe(L), "s": [(0, 0), (1.3, sway), (2.6, sway * .3), (3.9, -sway), (L, 0)], "roll": [(0, 0), (1.3, -.8), (3.9, .8), (L, 0)], "h": -.003 + .002 * k.breathe(L),
                             "nk_pitch": i.get("neck", 0) + .8 * k.breathe(L), "nk_yaw": [(0, 0), (1.0, curious), (2.1, curious * .7), (3.1, -curious), (4.3, -curious * .5), (L, 0)], "level": .7,
                             "hd_yaw": [(0, 0), (.9, curious), (2.1, curious * .5), (2.9, -curious), (4.3, -curious * .5), (L, 0)], "hd_pitch": [(0, 0), (1.6, -2.5), (3.4, 1.5), (L, 0)], "jaw": [(0, 0), (.4, 3), (.8, 0), (1.2, 3), (1.6, 0), (L, 0)],
                             "tl_yaw": [(0, 0), (1.0, i.get("tail", 12)), (2.1, -i.get("tail", 12) * .7), (3.4, i.get("tail", 12) * .8), (L, 0)], "blink": blink(1.0, 3.3)}, loop=True, stretch=i.get("length", 5.0) / 5.0)
    T, q = 4.6, i.get("turn", 26.0)
    out["idle_look"] = k.make(T, {"breath": k.breathe(T), "nk_pitch": [(0, 0), (.8, i.get("raise", 10)), (3.5, i.get("raise", 10) * .8), (T, 0)], "nk_yaw": [(0, 0), (.7, q * .8), (1.8, q), (2.6, -q * .7), (3.6, -q), (T, 0)],
                                  "gaze_yaw": [(0, 0), (.6, q), (1.8, q * 1.4), (2.5, -q), (3.6, -q * 1.4), (T, 0)], "level": [(0, .7), (.6, 1), (4.0, 1), (T, .7)], "hd_pitch": [(0, 0), (.9, 5), (2.8, 3), (T, 0)],
                                  "hd_roll": [(0, 0), (1.2, 5), (2.9, -5), (T, 0)], "sp_yaw": [(0, 0), (1.5, 4), (3.4, -4), (T, 0)], "tl_yaw": [(0, 0), (1.2, -14), (2.4, 12), (3.4, -8), (T, 0)], "blink": blink(.6, 2.5)})
    gr = touch(.0)
    chans = ("pitch", "h", "sp_pitch", "nk_pitch", "nk_curl", "tl_pitch", "f")
    L = 3.6
    out["eat"] = k.make(L, {**{c: [(0, gr[c]), (1.1, gr[c]), (1.6, gr[c] * .90), (2.4, gr[c] * .88), (3.0, gr[c]), (L, gr[c])] for c in chans}, "level": 1.0,
                            "hd_pitch": [(0, gr["hd_pitch"]), (.9, gr["hd_pitch"] - 3), (1.35, gr["hd_pitch"] + 13), (2.4, gr["hd_pitch"] + 11), (3.0, gr["hd_pitch"]), (L, gr["hd_pitch"])],
                            "hd_yaw": [(0, 0), (.7, 6), (1.15, -4), (1.35, 7), (2.6, -6), (L, 0)], "hd_roll": [(0, 0), (1.1, 0), (1.3, 7), (1.7, 0), (L, 0)], "nk_yaw": [(0, 0), (1.0, 5), (2.6, -6), (L, 0)],
                            "jaw": [(0, 3), (.25, 13), (.5, 1), (.75, 12), (1.0, 1), (1.4, 2), (1.6, 8), (1.8, 1), (2.0, 8), (2.2, 1), (2.45, 8), (2.7, 1), (L, 3)], "throat": [(0, 0), (2.5, 0), (2.8, .6), (3.1, 0), (L, 0)],
                            "tl_yaw": [(0, 0), (.9, 12), (2.0, -9), (3.0, 7), (L, 0)], "breath": k.breathe(L), "blink": blink(2.0)}, loop=True, stretch=a.get("eat_time", 3.6) / 3.6)
    L = 4.2
    out["drink"] = k.make(L, {**{c: [(0, gr[c]), (2.1, gr[c]), (2.8, gr[c] * .80), (3.4, gr[c] * .80), (L, gr[c])] for c in chans}, "level": 1.0,
                              "hd_pitch": [(0, gr["hd_pitch"] * .9), (2.1, gr["hd_pitch"] * .9), (2.8, gr["hd_pitch"] * .3 + 4), (3.4, gr["hd_pitch"] * .3 + 5), (L, gr["hd_pitch"] * .9)],
                              "jaw": [(0, 2), (.3, 6), (.6, 2), (.9, 6), (1.2, 2), (1.5, 6), (1.8, 2), (L, 2)], "throat": [(0, 0), (.45, .5), (.7, 0), (1.05, .5), (1.3, 0), (2.8, .8), (3.2, 0), (L, 0)],
                              "tl_yaw": [(0, 0), (1.2, 9), (3.0, -9), (L, 0)], "breath": k.breathe(L, .7), "blink": blink(2.9)}, loop=True)
    out.update(lying(k, a))
    L, al = 3.0, a.get("alert", {})
    out["alert"] = k.make(L, {"pitch": al.get("pitch", 2), "h": .004 + .002 * k.breathe(L), "nk_pitch": al.get("neck", 12), "nk_curl": al.get("curl", 0), "level": 1.0, "hd_pitch": al.get("head", 3),
                              "gaze_yaw": [(0, 0), (.35, 11), (1.3, 12), (1.6, -10), (2.7, -11), (L, 0)], "nk_yaw": [(0, 0), (.45, 6), (1.3, 7), (1.8, -5), (2.7, -6), (L, 0)], "tl_pitch": al.get("tail", 7),
                              "tl_yaw": [(0, 0), (1.0, 6), (2.3, -6), (L, 0)], "breath": k.breathe(L, .8, 1.6), "blink": blink(1.45)}, loop=True)
    r = a.get("roar", {})
    T, o = 2.6, r.get("open", 26)
    shake = [(1.02 + .12 * j, (1 if j % 2 else -1) * r.get("shake", 3.0) * (1 - j / 12)) for j in range(9)]
    out["roar"] = k.make(T, {"pitch": [(0, 0), (.5, -3), (.95, r.get("rear_up", 4)), (1.8, r.get("rear_up", 4) * .7), (T, 0)], "h": [(0, 0), (.5, -.02), (.95, .008), (T, 0)], "f": [(0, 0), (.5, -.03), (.95, .04), (1.9, .03), (T, 0)],
                             "nk_pitch": [(0, 0), (.5, -12), (.95, r.get("neck", 20)), (1.9, r.get("neck", 20) * .9), (T, 0)], "level": .9, "hd_pitch": [(0, 0), (.5, -8), (.95, r.get("head", 20)), (1.8, r.get("head", 20) * 1.1), (T, 0)],
                             "hd_yaw": [(0, 0), (.95, 0)] + shake + [(2.2, 0), (T, 0)], "jaw": [(0, 0), (.55, 3), (.9, o), (1.8, o * .9), (2.1, 4), (T, 0)], "throat": [(0, 0), (.9, .4), (1.2, 1), (1.5, .3), (1.8, .9), (T, 0)],
                             "tl_pitch": [(0, 0), (.9, 12), (1.9, 8), (T, 0)], "tl_yaw": [(0, 0), (.9, 12), (1.5, -14), (2.1, 6), (T, 0)], "breath": [(0, 0), (.5, 2), (1.8, -1.4), (T, 0)]}, hit=.95, stretch=r.get("time", 2.6) / 2.6)
    b = a.get("gore", {})
    T, R, dn = b.get("time", 1.35), b.get("reach", .22), b.get("down", 1.0)
    out["attack"] = k.make(T, {"f": [(0, 0), (.30, -.08), (.58, R), (.74, R * .9), (T, 0)], "h": [(0, 0), (.30, -.045), (.58, -.02), (T, 0)], "pitch": [(0, 0), (.30, -5), (.58, 2), (.76, 5), (T, 0)],
                               "nk_pitch": [(0, 0), (.32, -26 * dn), (.52, -18 * dn), (.72, 20), (T, 0)], "level": .85, "hd_pitch": [(0, 0), (.32, -24 * dn), (.52, -18 * dn), (.70, 24), (.9, 10), (T, 0)], "hd_roll": [(0, 0), (.5, 0), (.7, 10), (T, 0)],
                               "jaw": [(0, 0), (.5, 8), (.8, 3), (T, 0)], "tl_pitch": [(0, 0), (.3, -5), (.62, 12), (T, 0)], "tl_yaw": [(0, 0), (.6, 10), (T, 0)], "blink": [(0, 0), (.5, 0), (.6, .9), (.8, 0), (T, 0)], "breath": [(0, 0), (.3, 1), (.6, -1), (T, 0)]}, hit=.62, tail_lag=.07)
    T = .9
    out["hurt"] = k.make(T, {"s": [(0, 0), (.14, -.03), (.45, -.01), (T, 0)], "h": [(0, 0), (.14, -.03), (.5, -.01), (T, 0)], "roll": [(0, 0), (.14, -4), (.45, 1.5), (T, 0)], "sp_yaw": [(0, 0), (.14, -7), (.5, 2), (T, 0)],
                             "nk_yaw": [(0, 0), (.12, 16), (.4, -9), (T, 0)], "nk_pitch": [(0, 0), (.14, 12), (.5, 2), (T, 0)], "hd_roll": [(0, 0), (.14, 9), (.45, -4), (T, 0)], "level": .6, "jaw": [(0, 0), (.14, 15), (.5, 4), (T, 0)],
                             "tl_yaw": [(0, 0), (.18, 24), (.55, -10), (T, 0)], "blink": [(0, 0), (.08, 1), (.28, 1), (.45, 0), (T, 0)]}, tail_lag=.06)
    out.update(dying(k, a))
    return out
