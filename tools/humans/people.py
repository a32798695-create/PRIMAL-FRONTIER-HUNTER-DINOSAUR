"""Clothed third-person people of the game.

  python people.py NAME sim|build|paint|view|export ...   (several steps may follow each other)

sim:   garments settled by the cloth solver (cached in PF_OUT/NAME)
build: accessories, atlas layout, final triangles
paint: textures into assets/textures/humans/NAME_{albedo,normal,orm}.webp
view:  contact sheet for a look at the result
Environment: MH_DATA (base.obj data of MakeHuman), PF_OUT (scratch folder), PF_SIZE (texture size).
"""
import hashlib
import os
import pickle
import sys
import time

import bpy  # noqa: F401  (mathutils needs it first)
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import cloth, hand, mh, outfit, person, props, quads, skins, texlib  # noqa: E402
from lib.person import Part, mirrored  # noqa: E402
from lib.texlib import mix, smoothstep  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.environ.get("PF_OUT", "/tmp/pf_people")
SIZE = int(os.environ.get("PF_SIZE", 2048))

from people_specs import PEOPLE  # noqa: E402


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


def cached(name, key, fn):
    """Results of slow steps, stored under a hash of their parameters."""
    h = hashlib.md5(repr(key).encode()).hexdigest()[:10]
    path = f"{OUT}/{name}_{h}.pkl"
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    t = time.time()
    r = fn()
    pickle.dump(r, open(path, "wb"))
    log(name, "simulated in", round(time.time() - t, 1), "s")
    return r


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")


class Dresser:
    def __init__(self, name):
        self.name, self.spec = name, PEOPLE[name]
        self.p = outfit.Wearer(self.spec["body"])
        self.p.ease = self.spec.get("ease", 1.0)
        self.parts = []
        self.swap = person.swap_columns(self.p.names)
        self.ground = self.p.ground
        self.f = skins.Face(self.p)
        self.sole_h = self.spec.get("boots", {}).get("sole", 0.024)
        self.belt_y = self.p.up("hips") + 0.075

    # -- garments ---------------------------------------------------------------------------------------------------
    def garments(self):
        s, p = self.spec, self.p
        key = (s["body"], "v5")
        bottom = s["trousers"].get("bottom", -0.55)
        t = cached(f"{self.name}/trousers", (key, s["trousers"]), lambda: outfit.trousers(p, **{k: v for k, v in s["trousers"].items() if k in ("top", "bottom", "ease", "knee_ease", "slack")}))
        jk = {k: v for k, v in s["jacket"].items() if k in ("hem", "tail", "ease", "sleeve_ease", "waist_ease", "cuff", "slack", "sleeve_to", "body_slack")}
        belt = self.belt_y if s["jacket"].get("belted", True) else None
        j = cached(f"{self.name}/jacket", (key, s["trousers"], jk, belt), lambda: outfit.jacket(p, belt=belt, under=t[0], **jk))
        _ = bottom
        return t, j

    def add(self, part):
        part.data["swap"] = self.swap
        self.parts.append(part)
        return part

    def shell(self, name, kind, sh, on, density=1.0, uv="keep", smooth=True, **data):
        """on: bone name, {bone: share} or Surface whose skinning is copied."""
        if isinstance(on, str):
            on = {on: 1.0}
        if isinstance(on, dict):
            row = np.zeros(len(self.p.names))
            for b, x in on.items():
                row[self.p.ix[b]] = x
            w = np.repeat(row[None], len(sh.v), 0)
        else:
            w = on.weights(sh.v)
        m = quads.QuadMesh(sh.v, sh.f, w, sh.uv)
        return self.add(Part(name, kind, m, density=density, uv=uv, smooth=smooth, data=data))

    def dress(self):
        s, p = self.spec, self.p
        (tl, th, ti), (jl, jh, ji) = self.garments()
        self.jacket_info, self.trouser_info = ji, ti
        # the shirt tail hangs over the trousers without cutting through them
        jh = quads.QuadMesh(jh.v.copy(), jh.f, jh.w, zone=jh.zone)
        th = quads.QuadMesh(th.v.copy(), th.f, th.w, zone=th.zone)
        y = jh.v[:, 1]
        jh.v = props.clear(jh.v, jh.f, props.Surface(quads.QuadMesh(th.v, th.f, th.w)), 0.005, (y < self.belt_y - 0.025) & (jh.zone[0] >= 0))
        hem = np.percentile(jh.v[jh.v[:, 1] < self.belt_y][:, 1], 2)
        th.v = props.clear(th.v, th.f, props.Surface(quads.QuadMesh(jh.v, jh.f, jh.w)), -0.006, th.v[:, 1] > hem + 0.008)
        self.add(Part("trousers", "trousers", tl, th.v, density=0.95, budget=s["budget"]["trousers"]))
        self.add(Part("jacket", "jacket", jl, jh.v, density=1.0, budget=s["budget"]["jacket"]))
        torso = outfit.QuadKeep(jh_as_low(jl, jh), jh.zone == 0)
        self.torso = props.Surface(torso)
        self.coat_mesh = quads.QuadMesh(jh.v, jh.f, jh.w)
        self.pants = props.Surface(quads.QuadMesh(th.v, th.f, th.w))
        self.sleeves = props.Surface(quads.QuadMesh(jh.v, jh.f, jh.w))
        self.axis = lambda y: np.array([0.0, y, 0.5 * (self.torso.v[np.abs(self.torso.v[:, 1] - y) < 0.02][:, 2].max() + self.torso.v[np.abs(self.torso.v[:, 1] - y) < 0.02][:, 2].min())])
        self.skin()
        self.boots()
        for step in s["wear"]:
            getattr(self, "wear_" + step[0])(**(step[1] if len(step) > 1 else {}))

    # -- skin ---------------------------------------------------------------------------------------------------------
    def skin(self):
        p, s = self.p, self.spec
        f, v = p.skin_f, p.verts
        b = mh.base()
        sel = np.nonzero(b["groups"] == "body")[0]
        uv = b["uvs"][b["face_uvs"][sel]]
        c = v[f].mean(1)
        mouth = (uv[:, :, 0].min(1) > 0.755) & (uv[:, :, 1].max(1) < 0.14)
        neck_y = p.up("neck")
        head = (c[:, 1] > neck_y - s.get("neckline", 0.085)) & (p.arm[f].mean(1) < 0.25) & (np.abs(c[:, 0]) < 0.125) & ~mouth
        m = outfit.skin_part(p, head)
        hv = m.v.copy()
        nrm = quads.normals(m.v, m.f)
        hv += nrm * self.hair_lift(m.v, nrm)[:, None]
        m.v = hv
        self.add(Part("head", "face", m, density=s.get("face_density", 2.1), uv="keep", budget=s["budget"]["head"]))
        eb = b["groups"] == "helper-l-eye"
        e = quads.extract(v, b["faces"][eb], p.w)
        ec, et = mh.joint(v, "eye.L____head"), mh.joint(v, "eye.L____tail")
        ax = (et - ec) / np.linalg.norm(et - ec)
        ax = ax + np.array([0, 0.045, 0.0])
        ax /= np.linalg.norm(ax)
        self.eye_c, self.eye_ax = ec, ax
        rel = e.v - ec
        front = (rel[e.f].mean(1) @ ax) > 0.001
        e = outfit.QuadKeep(e, front)
        rel = e.v - ec
        x = np.cross((0, 1, 0), ax)
        x /= np.linalg.norm(x)
        y = np.cross(ax, x)
        q = np.stack([rel @ x, rel @ y], 1)
        r = np.linalg.norm(q, axis=1, keepdims=True)
        ang = np.arctan2(r[:, 0], rel @ ax)
        q = q / np.maximum(r, 1e-9) * (ang * 0.0146)[:, None]
        e.uv = q[e.f]
        e.w[:] = 0
        e.w[:, p.ix["head"]] = 1
        eye = self.add(Part("eye_l", "eye", e, density=2.6, uv="keep"))
        self.add(mirrored(eye, "eye_r"))
        # hands
        cuff = s.get("hand_to", s["jacket"].get("cuff", 0.03) + 0.028)
        w, el = p.j["hand.L"][0], p.j["forearm.L"][0]
        up = (el - w) / np.linalg.norm(el - w)
        al = (c - w) @ up
        hm = (c[:, 0] > 0) & (p.arm[f].mean(1) > 0.9) & (al < cuff)
        h = outfit.skin_part(p, hm)
        hp = self.add(Part("hand_l", "hand", h, density=1.35, uv="keep", budget=s["budget"]["hand"]))
        self.add(mirrored(hp, "hand_r"))

    def hair_lift(self, v, n):
        s, f = self.spec, self.f
        out = np.zeros(len(v))
        if s.get("hair"):
            h = s["hair"]
            d = skins.hair_mask(v, f, skins.HAIR[h["style"]])
            k = smoothstep(-0.002, 0.022, d) * h.get("volume", 0.006)
            if s.get("hat_y") is not None:
                over = smoothstep(f.eye[1] + s["hat_y"] + 0.02, f.eye[1] + s["hat_y"] - 0.02, v[:, 1])
                k *= 0.12 + 0.88 * over
            k *= 1 + 0.35 * skins.fbm(v / 0.02, 2, seed=5)
            out += k
        if s.get("beard"):
            d = skins.beard_mask(v, f, s["beard"].get("shape", skins.BEARD))
            k = smoothstep(-0.002, 0.014, d) * s["beard"].get("volume", 0.006)
            low = smoothstep(f.mouth[1], f.chin[1] - 0.01, v[:, 1])
            out += k * (0.55 + 1.1 * low * s["beard"].get("length", 1.0)) * (1 + 0.3 * skins.fbm(v / 0.012, 2, seed=8))
        return out

    # -- footwear -----------------------------------------------------------------------------------------------------
    def boots(self):
        b = self.spec["boots"]
        top = b.get("top", -0.535)
        m = outfit.boot(self.p, top=top, shaft=b.get("shaft", 0.020), flare=b.get("flare", 0.008), ease=b.get("ease", 0.006))
        self.toe_z = float(m.v[:, 2].max())
        k = dict(ground=self.ground, toe_z=self.toe_z, top=top)
        up = self.add(Part("boot_l", "boot", m, density=1.0, data=dict(k)))
        self.add(mirrored(up, "boot_r"))
        s = props.sole(m.v, self.ground, height=self.sole_h, grow=b.get("grow", 0.005))
        bones = {"foot.L": 0.5, "toes.L": 0.5}
        so = self.shell("sole_l", "sole", s, bones, density=0.8, smooth=False)
        t = smoothstep(self.p.j["toes.L"][0][2] - 0.02, self.p.j["toes.L"][0][2] + 0.02, s.v[:, 2])
        so.low.w[:] = 0
        so.low.w[:, self.p.ix["foot.L"]] = 1 - t
        so.low.w[:, self.p.ix["toes.L"]] = t
        self.add(mirrored(so, "sole_r"))
        rim = np.array(outfit.rim_ids(m, top))
        c = m.v[rim].mean(0)
        a = np.arctan2(m.v[rim, 0] - c[0], m.v[rim, 2] - c[2])
        ring = m.v[rim[np.argsort(a)]]
        roll = props.tube(ring + np.array([0, -0.002, 0]), b.get("rim", 0.0055), 6, closed=True, caps=False)
        rp = self.shell("rim_l", "leather", roll, props.Surface(m), density=0.9)
        self.add(mirrored(rp, "rim_r"))

    # -- accessories ----------------------------------------------------------------------------------------------------
    def wear_collar(self, kind="jacket", **k):
        loop = self.parts[1].mid().v[self.jacket_info["neck"]]
        c = loop.mean(0)
        n = self.parts[1].low.v[self.jacket_info["neck"]]
        n = n.copy()
        n[:, 1] = np.maximum(n[:, 1], 0)
        sh = props.collar(smooth_loop(loop), c, **k)
        self.shell("collar", kind, sh, self.torso, density=1.15, details="collar")

    def wear_belt(self, width=0.040, y=0.0, color=None, buckle=True, offset=0.0035, kind="leather"):
        by = self.belt_y + y
        pts, nrm, _c = props.ring_on(self.torso, self.axis(by), (0, 1, 0), (0, 0, 1), 44, 0.001)
        pts = props.smooth_ring(pts, 3)
        pts[:, 1] = by
        up = np.repeat(np.array([[0, 1.0, 0]]), len(pts), 0)
        rib = props.ribbon(pts + nrm * 0.002, nrm, width, offset, True, side=up)
        w = {"hips": 0.45, "spine_01": 0.55}
        self.shell("belt", kind, rib, w, density=1.0)
        self.belt_pts, self.belt_nrm, self.belt_w = pts, nrm, width
        if buckle:
            o = nrm[0] * np.array([1, 0, 1])
            o /= np.linalg.norm(o)
            x = np.cross((0, 1, 0), o)
            self.shell("buckle", "metal", props.buckle(pts[0] + nrm[0] * 0.0065, x, np.array([0, 1.0, 0]), o, 0.046, width + 0.014, 0.0030), w, density=1.2)

    def on_belt(self, deg, out=0.0, dy=0.0):
        """Point, outward and sideways direction on the belt at an angle (0 front, 90 left side of the person)."""
        a = np.degrees(np.arctan2(self.belt_pts[:, 0], self.belt_pts[:, 2] - self.belt_pts[:, 2].mean()))
        k = int(np.argmin(np.abs((a - deg + 180) % 360 - 180)))
        n = self.belt_nrm[k] * np.array([1, 0, 1])
        n /= np.linalg.norm(n)
        return self.belt_pts[k] + n * out + np.array([0, dy, 0]), n, np.cross((0, 1, 0), n)

    def wear_pouch(self, deg=60, size=(0.085, 0.105, 0.042), dy=-0.035, kind="leather", flap=True, name=None):
        c, n, x = self.on_belt(deg, size[2] / 2 + 0.006, dy)
        m = np.stack([x, (0, 1, 0), n], 1)
        w = {"hips": 0.75, "spine_01": 0.25}
        tag = name or f"pouch_{deg}"
        box = props.rounded_box(size, min(size) * 0.28, 1, 0.004)
        self.shell(tag, kind, box.moved(m, c), w, density=0.85)
        if flap:
            fl = flap_shell(size[0] + 0.005, size[2] + 0.005, size[1] * 0.5, 0.0035)
            self.shell(tag + "_flap", kind, fl.moved(m, c + np.array([0, size[1] / 2 + 0.0015, 0])), w, density=0.95)
            self.shell(tag + "_stud", "metal", stud(0.0062).moved(m, c + n * (size[2] / 2 + 0.0055) + np.array([0, size[1] / 2 - size[1] * 0.5 + 0.014, 0])), w, density=1.0)

    def wear_cartridges(self, start=12, stop=48, count=7, radius=0.0062, length=0.062):
        """Loops with rifle rounds on the belt."""
        w = {"hips": 0.45, "spine_01": 0.55}
        for k in range(count):
            c, n, x = self.on_belt_angle(start + (stop - start) * k / (count - 1), 0.0115)
            y = np.array([0, 1.0, 0])
            prof = [(-0.5, 1.0), (-0.44, 1.0), (-0.42, 0.92), (0.12, 0.92), (0.22, 0.62), (0.35, 0.56), (0.5, 0.06)]
            path = np.array([c + y * (length * a + 0.004) for a, _r in prof])
            self.shell(f"round_{k}", "brass", props.tube(path, np.array([r for _a, r in prof]) * radius, 7, caps=False), w, density=0.7, top=float(c[1] + 0.004 + length * 0.2))
            ring = props.ribbon(np.array([c + (x * np.sin(a) + n * np.cos(a)) * (radius + 0.0012) for a in np.linspace(-2.0, 2.0, 7)]),
                                np.array([x * np.sin(a) + n * np.cos(a) for a in np.linspace(-2.0, 2.0, 7)]), 0.020, 0.0012, False, side=np.repeat(y[None], 7, 0))
            self.shell(f"loop_{k}", "leather", ring, w, density=0.7)

    def on_belt_angle(self, deg, out):
        ang = np.degrees(np.unwrap(np.arctan2(self.belt_pts[:, 0], self.belt_pts[:, 2] - self.belt_pts[:, 2].mean())))
        p = np.array([np.interp(deg, ang, self.belt_pts[:, k], period=360) for k in range(3)])
        n = np.array([np.interp(deg, ang, self.belt_nrm[:, k], period=360) for k in range(3)]) * np.array([1, 0, 1])
        n /= np.linalg.norm(n)
        return p + n * out, n, np.cross((0, 1, 0), n)

    def wear_knife(self, deg=100, length=0.20):
        c, n, x = self.on_belt(deg, 0.016, -0.02)
        w = {"hips": 0.8, "thigh.L": 0.2} if deg > 0 else {"hips": 0.8, "thigh.R": 0.2}
        d = np.array([0, -1.0, 0]) + 0.10 * x
        d /= np.linalg.norm(d)
        t = np.linspace(0, 1, 7)
        r = np.array([0.021, 0.0225, 0.0215, 0.0205, 0.018, 0.012, 0.004])
        sheath = props.tube(c + d * (t * length)[:, None], r, 10, up=n, flat=0.36)
        self.shell("sheath", "leather", sheath, w, density=0.85)
        g = np.array([0.0125, 0.0115, 0.0130, 0.0120, 0.0135, 0.0095])
        grip = props.tube(c - d * np.linspace(0.004, 0.108, 6)[:, None], g, 8, up=n, flat=0.72)
        self.shell("grip", "wood", grip, w, density=0.9)
        guard = props.tube(np.array([c - d * 0.003 - x * 0.024, c - d * 0.003 + x * 0.024]), 0.0045, 6, up=n)
        self.shell("guard", "metal", guard, w, density=0.9)

    def wear_pocket(self, x=0.085, y=0.47, w=0.10, h=0.115, kind="jacket", flap=0.36, surface="torso", tilt=0.0, both=True, depth=0.010, side=None, button=True):
        srf = {"torso": self.torso, "pants": self.pants}[surface]
        y0 = y
        d = np.array([0, 0, 1.0]) if side is None else np.array([np.sin(np.radians(side)), 0, np.cos(np.radians(side))])
        for s in (1, -1) if both else (1,):
            dd = d * np.array([s, 1, 1])
            cx = np.array([x * s, y0, 0.0])
            if surface == "torso":
                cx[2] = self.axis(y0)[2]
            else:
                j0, j1 = self.p.j["thigh.L"][0], self.p.j["shin.L"][0]
                t = (y0 - j0[1]) / (j1[1] - j0[1])
                cx = (j0 + (j1 - j0) * t) * np.array([s, 1, 1])
                cx[1] = y0
            p0, n0 = srf.from_outside(cx, dd, 0.5)
            if p0 is None:
                continue
            right = np.cross((0, 1, 0), dd)
            for k, sh in enumerate(props.pocket(srf, p0, right, (0, 1, 0), w, h, flap=flap, tilt=tilt * s, depth=depth)):
                self.shell(f"pocket_{x}_{y}_{s}_{k}", kind, sh, srf, density=1.1, details="pocket")
            if button and flap:
                q = p0 + np.array([0, h / 2 - h * flap + 0.012, 0])
                hit, n1 = srf.ray(q + dd * 0.12, -dd, 0.3)
                if hit is not None:
                    o = n0 if n0 @ dd > 0 else -n0
                    zz = np.stack([np.cross((0, 1, 0), o), np.cross(o, np.cross((0, 1, 0), o)), o], 1)
                    self.shell(f"pbtn_{x}_{y}_{s}", "button", stud(0.0062, 0.0016).moved(zz, hit + o * (depth + 0.0052)), srf, density=1.0)

    def wear_hat(self, style="outback", y=0.056, grow=0.006, tilt=-4.0, **k):
        f = self.f
        v = self.parts_by("head").low.v
        cy = f.eye[1] + y * f.s
        ring = v[(np.abs(v[:, 1] - cy) < 0.008) & (v[:, 1] > f.eye[1] + 0.02)]
        a = (ring[:, 2].max() - ring[:, 2].min()) / 2 + grow
        b = ring[:, 0].max() + grow
        c = np.array([0, cy, (ring[:, 2].max() + ring[:, 2].min()) / 2])
        self.hat_c = c
        ca, sa = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        m = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
        place = lambda sh: sh.moved(m.T, None).moved(None, c)
        if style == "outback":
            crown, brim, band = props.hat_outback(np.zeros(3), a, b, **k)
            self.shell("crown", "felt", place(crown), "head", density=1.0, band=cy)
            self.shell("brim", "felt", place(brim), "head", density=1.0, band=cy - 1)
            self.shell("hatband", "leather", place(band), "head", density=1.0)
        elif style == "cap":
            crown, peak, btn = props.cap(np.zeros(3), a, b, **k)
            self.shell("crown", "capcloth", place(crown), "head", density=1.0, details="cap")
            self.shell("peak", "capcloth", place(peak), "head", density=1.1, details="peak")
            self.shell("capbutton", "capcloth", place(btn), "head", density=0.8)
        elif style == "boonie":
            crown, brim, band = props.hat_boonie(np.zeros(3), a, b, **k)
            self.shell("crown", "capcloth", place(crown), "head", density=1.0, details="cap")
            self.shell("brim", "capcloth", place(brim), "head", density=1.0, details="brim")
            self.shell("hatband", "strapcloth", place(band), "head", density=1.0)
        elif style == "helmet":
            crown, brim, band = props.hard_hat(np.zeros(3), a, b, **k)
            self.shell("crown", "plastic", place(crown), "head", density=0.9)
            self.shell("brim", "plastic", place(brim), "head", density=0.9)
            self.shell("hatband", "strapcloth", place(band), "head", density=0.8)

    def parts_by(self, name):
        return next(p for p in self.parts if p.name == name)

    def back_frame(self, y):
        """Point on the back at height y and the outward direction there."""
        p, _n = self.torso.from_outside(self.axis(y), (0, 0, -1), 0.5)
        q, _n = self.torso.from_outside(self.axis(y - 0.15), (0, 0, -1), 0.5)
        up = p - q
        up[0] = 0
        up /= np.linalg.norm(up)
        return p, up, np.cross((1.0, 0, 0), up)

    def wear_backpack(self, size=(0.30, 0.40, 0.155), y=0.40, kind="pack", roll=True, straps=True, side_pockets=True, tilt=0.3):
        p, up, out = self.back_frame(y + 0.08)
        out = out if out[2] < 0 else -out
        up = up * tilt + np.array([0, 1.0, 0]) * (1 - tilt)
        up /= np.linalg.norm(up)
        x = np.array([1.0, 0, 0])
        out = np.cross(up, x)
        out = out if out[2] < 0 else -out
        m = np.stack([np.cross(up, out), up, out], 1)
        sx, sy, sz = size
        c = np.array([0, y, p[2]]) + out * (sz / 2 + 0.004)
        w = {"spine_03": 0.72, "spine_02": 0.28}
        body = props.rounded_box(size, 0.045, 4, 0.014, sag=0.018)
        self.shell("pack", kind, body.moved(m, c), w, density=0.72)
        fl = flap_shell(sx + 0.016, sz + 0.012, sy * 0.46, 0.006, seg=5)
        self.shell("pack_lid", kind, fl.moved(m, c + up * (sy / 2 + 0.003) + out * 0.002), w, density=0.75)
        front = c + out * (sz / 2 + 0.014)
        pk = props.rounded_box((sx * 0.62, sy * 0.36, 0.052), 0.018, 3, 0.006)
        self.shell("pack_pocket", kind, pk.moved(m, front - up * sy * 0.235 + out * 0.012), w, density=0.75)
        pf = flap_shell(sx * 0.62 + 0.008, 0.052, sy * 0.13, 0.004)
        self.shell("pack_pocket_flap", kind, pf.moved(m, front - up * (sy * 0.235 - sy * 0.18 - 0.002) + out * 0.012), w, density=0.8)
        if side_pockets:
            for s in (1, -1):
                b = props.rounded_box((0.055, sy * 0.42, sz * 0.72), 0.022, 2, 0.004)
                self.shell(f"pack_side_{s}", kind, b.moved(m, c + x * s * (sx / 2 + 0.018) - up * sy * 0.20), w, density=0.7)
        for s in (1, -1):
            pts = []
            for t in np.linspace(0, 1, 9):
                pts.append(front + x * s * sx * 0.25 + up * (sy * 0.47 - t * sy * 0.50) + out * (0.016 - 0.010 * (t < 0.06) - 0.004 * t))
            pts = np.array(pts)
            self.shell(f"pack_strap_{s}", "leather", props.ribbon(pts, np.repeat(out[None], 9, 0), 0.024, 0.003, False, side=np.repeat(x[None], 9, 0)), w, density=0.9)
            self.shell(f"pack_buckle_{s}", "metal", props.buckle(pts[6] + out * 0.004, up, x, out, 0.030, 0.034, 0.0022), w, density=1.0)
        if roll:
            rc = c + up * (sy / 2 + 0.062) + out * 0.004
            r = props.capsule_roll(rc - x * 0.205, rc + x * 0.205, 0.060, 16)
            self.shell("roll", "roll", r, w, density=0.62)
            for s in (1, -1):
                ring = np.array([rc + x * s * 0.10 + (up * np.cos(a) + out * np.sin(a)) * 0.0605 for a in np.linspace(0, 2 * np.pi, 15)[:-1]])
                nn = np.array([up * np.cos(a) + out * np.sin(a) for a in np.linspace(0, 2 * np.pi, 15)[:-1]])
                self.shell(f"roll_strap_{s}", "leather", props.ribbon(ring, nn, 0.022, 0.003, True, side=np.repeat(x[None], 14, 0)), w, density=0.8)
        if straps:
            self.shoulder_straps(c, m, size)

    def shoulder_straps(self, c, m, size, width=0.046, kind="packstrap"):
        srf = self.torso
        arm_y = self.p.up("upperarm.L")
        for s in (1, -1):
            pts = []
            start = c + m[:, 1] * (size[1] / 2 - 0.03) + np.array([0.062 * s, 0, 0]) - m[:, 2] * (size[2] / 2 - 0.006)
            cx = np.array([0.098 * s, arm_y - 0.055, self.axis(arm_y - 0.05)[2]])
            for a in np.linspace(118, -22, 14):
                d = np.array([0.10 * s * np.clip(a / 90, 0, 1) * -1, np.sin(np.radians(a)), np.cos(np.radians(a))])
                q, _n = srf.from_outside(cx, d, 0.35)
                pts.append(q if q is not None else cx + d * 0.12)
            lowc = self.axis(arm_y - 0.16)
            for k, a in enumerate(np.linspace(40, 152, 9)):
                yy = arm_y - 0.125 - 0.125 * (k / 8) ** 0.8
                d = np.array([np.sin(np.radians(a)) * s, 0, np.cos(np.radians(a))])
                q, _n = srf.from_outside(np.array([0, yy, lowc[2]]), d, 0.35)
                pts.append(q if q is not None else np.array([0, yy, lowc[2]]) + d * 0.15)
            pts = np.vstack([[start], pts])
            pts = cloth.smooth_path(pts, 30, 0.025)[0]
            nn = np.array([srf.nearest(q)[1] for q in pts])
            ax = np.array([0.03 * s, 0, 0]) + np.array([self.axis(y) if y < arm_y + 0.02 else self.axis(arm_y) for y in pts[:, 1]])
            nn = np.where(((nn * (pts - ax)).sum(1) > 0)[:, None], nn, -nn)
            for _ in range(4):
                nn[1:-1] = nn[:-2] * 0.25 + nn[1:-1] * 0.5 + nn[2:] * 0.25
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            hit = np.array([srf.nearest(q)[0] for q in pts])
            lift = np.maximum(((pts - hit) * nn).sum(1), 0.0015)
            pts = hit + nn * (lift[:, None] + 0.0045)
            pts[0] = start
            t = np.linspace(0, 1, 30)
            wd = np.interp(t, [0, 0.1, 0.5, 0.60, 0.68, 1], [width * 0.8, width, width, width * 0.8, 0.026, 0.024])
            self.shell(f"strap_{s}", kind, props.ribbon(pts, nn, wd, 0.006, False), self.torso, density=0.9)
            k = 19
            tt = pts[k + 1] - pts[k - 1]
            tt /= np.linalg.norm(tt)
            yy = np.cross(nn[k], tt)
            self.shell(f"strap_buckle_{s}", "metal", props.buckle(pts[k] + nn[k] * 0.008, tt, yy, nn[k], 0.032, 0.042, 0.0024), self.torso, density=1.0)

    def wear_vest(self, **k):
        m = outfit.vest(self.p, self.parts_by("jacket").low, None, **k)
        h = quads.subdivide(quads.subdivide(m))
        h.v = props.clear(h.v, h.f, self.sleeves, 0.0065)
        h.v = quads.laplacian(h.v, h.f, 2, 0.4, keep=quads.boundary_vertices(h.f))
        h.v = props.clear(h.v, h.f, self.sleeves, 0.0055)
        self.add(Part("vest", "vest", m, h.v, density=1.0, budget=1500))
        self.torso = props.Surface(quads.QuadMesh(h.v, h.f, h.w), self.torso_mesh())

    def torso_mesh(self):
        h = self.parts_by("jacket").high()
        return outfit.QuadKeep(h, h.zone == 0)

    def wear_rolled(self, width=0.036):
        """Turned-up sleeve ends."""
        low = self.parts_by("jacket").mid()
        e, w = self.p.j["forearm.L"][0], self.p.j["hand.L"][0]
        ring = low.v[self.jacket_info["cuff_L"]]
        c = ring.mean(0)
        ax = (e - w) / np.linalg.norm(e - w)
        n = ring - c
        n -= (n @ ax)[:, None] * ax
        r = np.linalg.norm(n, axis=1, keepdims=True)
        n /= r
        o = np.argsort(np.arctan2(n @ np.cross(ax, (0, 0, 1.0)), n @ np.cross(ax, np.cross(ax, (0, 0, 1.0)))))
        pts = c + n[o] * (r.mean() * 0.5 + r[o] * 0.5 + 0.0015) + ax * width * 0.42
        t = np.linspace(0, 1, 23)[:-1]
        k = np.linspace(0, 1, len(pts) + 1)
        P = np.stack([np.interp(t, k, np.append(pts[:, i], pts[0, i])) for i in range(3)], 1)
        N = np.stack([np.interp(t, k, np.append(n[o][:, i], n[o][0, i])) for i in range(3)], 1)
        for lift, wd in ((0.0, width), (0.0035, width * 0.72)):
            rb = props.ribbon(P + N * lift, N, wd, 0.0045, True, side=np.repeat(ax[None], len(P), 0))
            a = self.shell(f"cuff_{wd:.3f}", "jacket", rb, self.sleeves, density=1.0)
            a.low.w = self.sleeves.weights(a.low.v)
            self.add(mirrored(a, f"cuffr_{wd:.3f}"))

    def wear_satchel(self, side=-1, size=(0.27, 0.20, 0.085), dy=-0.13, kind="pack"):
        y = self.belt_y + dy
        a = np.radians(96 * side)
        d = np.array([np.sin(a), 0, np.cos(a)])
        q, _n = self.pants.from_outside(np.array([0, y, 0.0]), d, 0.5)
        c = q + d * (size[2] / 2 + 0.028)
        x = np.cross((0, 1, 0), d)
        m = np.stack([x, (0, 1, 0), d], 1)
        leg = "L" if side > 0 else "R"
        w = {"hips": 0.8, f"thigh.{leg}": 0.2}
        self.shell("satchel", kind, props.rounded_box(size, 0.022, 3, 0.008).moved(m, c), w, density=0.8)
        fl = flap_shell(size[0] + 0.010, size[2] + 0.006, size[1] * 0.72, 0.005, seg=5)
        self.shell("satchel_lid", kind, fl.moved(m, c + np.array([0, size[1] / 2 + 0.002, 0])), w, density=0.85)
        for s in (1, -1):
            pts = np.array([c + x * s * size[0] * 0.28 + np.array([0, size[1] * (0.40 - t * 0.72), 0]) + d * (size[2] / 2 + 0.011) for t in np.linspace(0, 1, 5)])
            self.shell(f"satchel_strap_{s}", "leather", props.ribbon(pts, np.repeat(d[None], 5, 0), 0.022, 0.0028, False, side=np.repeat(x[None], 5, 0)), w, density=0.9)
            self.shell(f"satchel_buckle_{s}", "metal", props.buckle(pts[3] + d * 0.004, np.array([0, 1.0, 0]), x, d, 0.028, 0.031, 0.0021), w, density=1.0)
        # strap over the other shoulder
        sh = self.p.j["upperarm.L"][0] * np.array([-side, 1, 1])
        top = np.array([-side * 0.075, self.p.up("neck") - 0.035, sh[2]])
        mid = self.axis(0.38)
        across = top - (c + np.array([0, size[1] / 2, 0]))
        nrm = np.cross(across, (0, 0, 1.0))
        mid = top + across * ((mid[1] - top[1]) / across[1])
        pts, nn, _c = props.ring_on(self.torso, mid, nrm, (0, 0, 1.0), 56, 0.004)
        keep = pts[:, 1] > c[1] + size[1] * 0.35
        order = np.arange(len(pts))
        start = int(np.nonzero(keep & ~np.roll(keep, 1))[0][0]) if not keep.all() else 0
        order = np.roll(order, -start)[: keep.sum()]
        pts, nn = pts[order], nn[order]
        ends = [c + np.array([0, size[1] * 0.46, 0]) + x * s * size[0] * 0.49 for s in (1, -1)]
        if np.linalg.norm(ends[0] - pts[0]) + np.linalg.norm(ends[1] - pts[-1]) > np.linalg.norm(ends[1] - pts[0]) + np.linalg.norm(ends[0] - pts[-1]):
            ends = ends[::-1]
        pts = cloth.smooth_path(np.vstack([[ends[0]], pts, [ends[1]]]), 40, 0.018)[0]
        nn = np.array([nn[np.clip(np.argmin(((pts[i] - pts[1:-1]) ** 2).sum(1)) * len(nn) // 40, 0, len(nn) - 1)] for i in range(40)])
        for _ in range(5):
            nn[1:-1] = nn[:-2] * 0.25 + nn[1:-1] * 0.5 + nn[2:] * 0.25
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        self.shell("sling", "strapcloth", props.ribbon(pts + nn * 0.003, nn, 0.036, 0.003, False), self.torso, density=0.85)

    def wear_glasses(self, r=0.0205):
        e, s = self.eye_c, self.f.s
        w = "head"
        for sx in (1, -1):
            c = e * np.array([sx, 1, 1]) + np.array([0.0005 * sx, -0.003, 0.0285])
            a = np.arange(16) / 16 * 2 * np.pi
            ring = c + np.stack([np.cos(a) * r * 1.12, np.sin(a) * r * 0.90 - 0.002 * np.cos(a * 2), -0.0035 * (np.cos(a) * sx * 0.5 + 0.5)], 1)
            self.shell(f"rim_g{sx}", "frame", props.tube(ring, 0.0013, 5, closed=True, up=(0, 0, 1)), w, density=1.2)
            hinge = c + np.array([sx * r * 1.12, 0.004, -0.004])
            ear = self.p.verts[mh.target("ears/l-ear-scale-incr")[0]] * np.array([sx, 1, 1])
            tip = np.array([ear[:, 0].mean() * 1.0, ear[:, 1].max() - 0.010, ear[:, 2].mean()])
            pts = np.array([hinge, hinge * 0.5 + tip * 0.5 + np.array([0.004 * sx, 0.001, 0]), tip + np.array([0.001 * sx, 0, 0.006]), tip + np.array([0, -0.012, -0.012])])
            self.shell(f"temple{sx}", "frame", props.tube(pts, 0.0015, 5, up=(0, 1, 0.01)), w, density=1.0)
        y, z = e[1] - 0.001, e[2] + 0.0285
        x0 = e[0] - r * 1.10
        self.shell("bridge_g", "frame", props.tube(np.array([[-x0, y, z], [-x0 * 0.5, y + 0.003, z + 0.002], [0, y + 0.0045, z + 0.003], [x0 * 0.5, y + 0.003, z + 0.002], [x0, y, z]]), 0.0014, 5, up=(0, 0, 1)), w, density=1.2)
        _ = s

    def wear_ponytail(self, length=0.24, radius=0.021):
        f = self.f
        v = self.parts_by("head").low.v
        back = v[(np.abs(v[:, 0]) < 0.02) & (np.abs(v[:, 1] - f.eye[1] - 0.012) < 0.012)]
        o = np.array([0, f.eye[1] + 0.010, back[:, 2].min() + 0.006])
        t = np.linspace(0, 1, 11)
        path = o + np.stack([0.006 * np.sin(t * 5), 0.012 * np.sin(t * np.pi * 0.5) - length * t**1.35, -0.052 * np.sin(np.clip(t * 1.9, 0, 1) * np.pi / 2) + 0.012 * t], 1)
        r = radius * np.array([0.42, 0.62, 0.88, 1.0, 1.03, 1.0, 0.92, 0.80, 0.62, 0.38, 0.08])
        self.shell("ponytail", "hair", props.tube(path, r, 10, up=(0, 0, 1), flat=0.8), "head", density=1.1)
        a = np.arange(10) / 10 * 2 * np.pi
        c = path[1]
        d = (path[2] - path[0]) / np.linalg.norm(path[2] - path[0])
        u = np.cross(d, (1.0, 0, 0))
        ring = c + (np.cos(a)[:, None] * np.array([1.0, 0, 0]) + np.sin(a)[:, None] * u) * radius * 0.62
        self.shell("hairtie", "scarf", props.tube(ring, 0.0036, 6, closed=True, up=d), "head", density=1.0)

    def wear_radio(self, side=1, y=0.50):
        c, n = self.torso.from_outside(self.axis(y), (np.sin(np.radians(38)) * side, 0, np.cos(np.radians(38))), 0.5)
        o = n * np.array([1, 0, 1]) / np.linalg.norm(n * np.array([1, 0, 1]))
        x = np.cross((0, 1, 0), o)
        m = np.stack([x, (0, 1, 0), o], 1)
        w = {"spine_03": 1.0}
        self.shell("radio", "gear", props.rounded_box((0.050, 0.098, 0.030), 0.006, 1, 0.0).moved(m, c + o * 0.020), w, density=0.9)
        b = c + o * 0.020 + x * 0.016 * side + np.array([0, 0.048, 0])
        self.shell("antenna", "gear", props.tube(np.array([b, b + np.array([0, 0.012, 0]), b + np.array([0, 0.014, 0]), b + np.array([0, 0.115, 0])]), np.array([0.0055, 0.0055, 0.0036, 0.0030]), 6), w, density=0.8)

    def wear_tools(self):
        """Hammer in a loop and a screwdriver pouch."""
        w = {"hips": 0.7, "thigh.L": 0.3}
        c, n, x = self.on_belt(98, 0.030, -0.03)
        d = np.array([0, -1.0, 0]) + 0.06 * x
        d /= np.linalg.norm(d)
        t = np.linspace(-0.055, 0.235, 7)
        self.shell("hammer_grip", "wood", props.tube(c + d * t[:, None], np.array([0.0105, 0.0100, 0.0105, 0.0120, 0.0130, 0.0142, 0.0125]), 8, up=n, flat=0.75), w, density=0.9)
        h = c - d * 0.062
        self.shell("hammer_head", "metal", props.tube(np.array([h - x * 0.055, h - x * 0.030, h - x * 0.018, h + x * 0.016, h + x * 0.020, h + x * 0.044, h + x * 0.046, h + x * 0.056]), np.array([0.004, 0.010, 0.0125, 0.0125, 0.0100, 0.0100, 0.0135, 0.0130]), 8, up=n), w, density=0.9)
        ring = np.array([c + d * 0.01 + (x * np.sin(a) + n * np.cos(a)) * 0.018 for a in np.linspace(0, 2 * np.pi, 13)[:-1]])
        nn = np.array([(x * np.sin(a) + n * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]])
        self.shell("hammer_loop", "leather", props.ribbon(ring, nn, 0.022, 0.0025, True, side=np.repeat(d[None], 12, 0)), w, density=0.9)

    def wear_suspenders(self, width=0.030):
        """Straps over both shoulders, laid over the shirt and its pockets."""
        # the whole shirt: at the shoulder the straps run over cloth that belongs to the sleeves
        over = props.Surface(self.coat_mesh, *[p.low for p in self.parts if p.name.startswith("pocket_")])
        for s in (1, -1):
            # from the belt in front over the shoulder, outside of the collar, to the belt at the back
            plane = np.array([1.0, -0.13 * s, 0.10 * s])
            plane /= np.linalg.norm(plane)
            o = np.array([0.090 * s, 0.38, self.axis(0.38)[2]])
            ahead = np.array([0, 0, 1.0]) - plane[2] * plane
            ahead /= np.linalg.norm(ahead)
            up = np.cross(ahead, plane)
            up *= np.sign(up[1])
            pts, nn = [], []
            for a in np.linspace(np.radians(-62), np.radians(242), 72):
                q, n = over.from_outside(o, np.cos(a) * ahead + np.sin(a) * up)
                if q is not None and q[1] > self.belt_y:
                    n = n - (n @ plane) * plane * 0.7
                    pts.append(q + n * 0.004)
                    nn.append(n)
            p2, c2 = props.smooth_ring(np.array(pts), 3, False), props.smooth_ring(np.array(nn), 4, False)
            c2 /= np.linalg.norm(c2, axis=1, keepdims=True)
            rb = props.ribbon(p2, c2, width, 0.0028, False)
            rb.v = props.clear(rb.v, rb.f, over, 0.0035, rounds=4)
            self.shell(f"suspender_{s}", "leather", rb, self.sleeves, density=0.9)

    def wear_scarf(self, color=None, kind="scarf", radius=0.017, drop=0.02):
        """Neckerchief: a loosely twisted ring with a knot and two tails."""
        skin = props.Surface(quads.QuadMesh(self.p.verts, self.p.skin_f, self.p.w))
        n0, n1 = self.p.j["neck"]
        a = np.arange(26) / 26 * 2 * np.pi
        front = (a + np.pi) % (2 * np.pi) - np.pi
        ring = []
        for t, fr in zip(a, front):
            y = n0[1] + 0.034 - 0.016 * np.cos(t) - drop * np.exp(-((fr / 0.7) ** 2))
            c = n0 + (n1 - n0) * (y - n0[1]) / (n1[1] - n0[1])
            d = np.array([np.sin(t), 0, np.cos(t)])
            q, _n = skin.from_outside(c, d, 0.14)
            r0 = np.linalg.norm(q - c) if q is not None and np.linalg.norm(q - c) < 0.10 else 0.065
            ring.append(c + d * (min(r0, 0.082) + radius * 0.62 + 0.006 * np.exp(-((fr / 0.5) ** 2))))
        ring = props.smooth_ring(np.array(ring), 3)
        r = radius * (1 + 0.10 * np.sin(a * 5) + 0.07 * np.sin(a * 9 + 1))
        w = {"neck": 0.45, "spine_03": 0.55}
        self.shell("scarf", kind, props.tube(ring, r, 9, closed=True, flat=0.80), w, density=0.95, smooth=True)
        k = ring[0] + np.array([0, -0.005, 0.010])
        knot = props.rounded_box((0.036, 0.030, 0.026), 0.011, 2, 0.003)
        self.shell("scarf_knot", kind, knot.moved(None, k), w, density=1.0)
        for s in (1, -1):
            n = 7
            t = np.linspace(0, 1, n)
            pts = k + np.stack([s * (0.008 + 0.030 * t), -0.008 - 0.082 * t, 0.006 + 0.012 * np.sin(t * 2.6)], 1)
            nn = np.repeat(np.array([[0.12 * s, 0.1, 1.0]]), n, 0)
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            self.shell(f"scarf_tail_{s}", kind, props.ribbon(pts, nn, np.interp(t, [0, 0.5, 0.85, 1], [0.018, 0.040, 0.036, 0.006]), 0.004, False), w, density=1.0)

    def wear_binoculars(self, y=0.40):
        """Hanging on the chest from a neck strap."""
        c, n = self.torso.from_outside(self.axis(y), (0, 0, 1), 0.5)
        n = np.array([0, 0.0, 1.0])
        x = np.array([1.0, 0, 0])
        d = np.array([0, -1.0, 0.25])
        d /= np.linalg.norm(d)
        w = {"spine_02": 0.6, "spine_03": 0.4}
        o = c + n * 0.034
        for s in (1, -1):
            prof = [(0, 0.3), (0.001, 0.92), (0.012, 1.0), (0.020, 0.86), (0.050, 0.90), (0.058, 1.22), (0.100, 1.42), (0.120, 1.46), (0.1205, 1.2), (0.112, 0.2)]
            path = np.array([o + x * s * 0.030 - d * 0.06 + d * a for a, _r in prof])
            self.shell(f"bino_{s}", "gear", props.tube(path, np.array([r for _a, r in prof]) * 0.0165, 12, up=n, caps=False), w, density=0.85)
        br = props.tube(np.array([o - d * 0.030, o + d * 0.032]), 0.0085, 8, up=n)
        self.shell("bino_bridge", "gear", br, w, density=0.8)
        for k in (-0.022, 0.020):
            self.shell(f"bino_arm_{k}", "gear", props.tube(np.array([o + d * k - x * 0.030, o + d * k + x * 0.030]), 0.0062, 6, up=n), w, density=0.8)
        for s in (1, -1):
            pts = [o + x * s * 0.044 - d * 0.045]
            for t in np.linspace(0.12, 1, 10):
                yy = o[1] + 0.045 + t * (self.p.up("neck") + 0.01 - o[1] - 0.045)
                q, _m = self.torso.from_outside(np.array([0, yy, self.axis(min(yy, self.p.up("upperarm.L")))[2]]), (s * (0.20 + 0.52 * t), 0, 1.0 - 0.45 * t), 0.4)
                pts.append(q if q is not None else pts[-1] + np.array([0, 0.02, 0]))
            pts = resample(np.array(pts), 14)
            nn = np.array([self.torso.nearest(q)[1] for q in pts])
            nn = np.where((nn[:, 2] > -0.2)[:, None], nn, -nn)
            for _ in range(3):
                nn[1:-1] = nn[:-2] * 0.25 + nn[1:-1] * 0.5 + nn[2:] * 0.25
            nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            self.shell(f"bino_strap_{s}", "strapcloth", props.ribbon(pts + nn * 0.004, nn, 0.014, 0.002, False), self.torso, density=0.8)


def jh_as_low(low, hi):
    m = quads.QuadMesh(hi.v, hi.f, hi.w, zone=hi.zone)
    _ = low
    return m


def smooth_loop(loop):
    return props.smooth_ring(loop, 4)


def resample(pts, n):
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, pts[:, k]) for k in range(3)], 1)


def flap_shell(w, depth, drop, thick, seg=4):
    """Lid of a bag: lies on top (y = 0) and folds over the front (+z); local space of the box top centre."""
    xs = np.linspace(-w / 2, w / 2, seg + 1)
    r = min(0.016, depth * 0.35)
    prof = [(0.0, -depth / 2), (0.0015, -depth * 0.1), (0.001, depth / 2 - r)]
    prof += [(-r + r * np.cos(a), depth / 2 - r + r * np.sin(a)) for a in (0.5, 1.07, np.pi / 2)]
    prof += [(-r - (drop - r) * t, depth / 2 + 0.0012) for t in (0.4, 0.8, 1.0)]
    top = np.array([[(x, y + 0.002, z + 0.002 * (z > 0)) for x in xs] for y, z in prof])
    n = []
    for i in range(len(prof)):
        a, b = np.array(prof[max(i - 1, 0)]), np.array(prof[min(i + 1, len(prof) - 1)])
        t = (b - a) / np.linalg.norm(b - a)
        n.append((0.0, t[1], -t[0]))
    n = np.array(n)[:, None]
    low = top - n * thick
    rows, cols = top.shape[:2]
    g = np.zeros((rows + 2, cols + 2, 3))
    g[1:-1, 1:-1] = top
    g[0, 1:-1], g[-1, 1:-1], g[1:-1, 0], g[1:-1, -1] = low[0], low[-1], low[:, 0], low[:, -1]
    for a, b in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
        g[a, b] = low[a, b]
    sh = props.grid(g)
    return sh.face((1 * (cols + 1)) + 1, n[0, 0])


def stud(r, h=0.0030):
    """Round press stud looking along +z."""
    a = np.arange(8) / 8 * 2 * np.pi
    ring = lambda k, z: np.stack([np.cos(a) * r * k, np.sin(a) * r * k, np.full(8, z)], 1)
    g = props.grid(np.array([ring(1.0, 0.0), ring(0.95, h * 0.6), ring(0.62, h)]), closed_v=True)
    g = props.fan(g, [16 + k for k in range(8)], np.array([0, 0, h * 1.05]))
    for k in range(len(g.f)):
        g.uv[k] = g.v[g.f[k]][:, :2] * 1.15
        q = g.v[g.f[k]]
        if np.cross(q[2] - q[0], q[3] - q[1])[2] < 0:
            g.f[k], g.uv[k] = g.f[k][::-1].copy(), g.uv[k][::-1].copy()
    return g


# ---------------------------------------------------------------------------------------------------------------------
def build(name):
    reset()
    d = Dresser(name)
    d.dress()
    for p in d.parts:
        if len(p.low.w) != len(p.low.v):
            raise RuntimeError(p.name)
    reset()
    person.layout(d.parts, SIZE)
    mesh = person.final_mesh(d.parts)
    counts = {}
    for i, p in enumerate(d.parts):
        counts[p.kind] = counts.get(p.kind, 0) + int((mesh["part"] == i).sum())
    uv = mesh["uv"]
    own = np.isin(mesh["part"], [i for i, p in enumerate(d.parts) if p.mirror_of is None])
    e1, e2 = uv[own][:, 1] - uv[own][:, 0], uv[own][:, 2] - uv[own][:, 0]
    log(name, "parts", len(d.parts), "triangles", len(mesh["t"]), "verts", len(mesh["v"]), "atlas fill", round(float(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2), 3), counts)
    pickle.dump((d.parts, mesh, {k: getattr(d, k, None) for k in ("belt_y", "ground", "sole_h", "toe_z", "eye_c", "eye_ax", "jacket_info", "trouser_info")}), open(f"{OUT}/{name}/build.pkl", "wb"))
    return d


def load(name):
    return pickle.load(open(f"{OUT}/{name}/build.pkl", "rb"))


def main():
    from people_paint import paint, view

    name, steps = sys.argv[1], sys.argv[2:]
    os.makedirs(f"{OUT}/{name}", exist_ok=True)
    for s in steps:
        t = time.time()
        if s == "sim":
            reset()
            Dresser(name).garments()
        elif s == "build":
            build(name)
        elif s == "paint":
            reset()
            paint(name)
        elif s == "view":
            reset()
            view(name)
        elif s == "export":
            from people_export import export_person

            reset()
            export_person(name)
        log(name, s, round(time.time() - t, 1), "s")


if __name__ == "__main__":
    main()
