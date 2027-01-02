"""Textures of the people: one painter per kind of part, written as albedo, normal and ORM sheets."""
import os

import bpy
import numpy as np
from PIL import Image

import people
from lib import hand, mh, person, skins, texlib
from lib.noise import fbm, perlin
from lib.paint import Layers, dirt, seam, segments_distance
from lib.texlib import mix, smoothstep

TEX = os.path.join(people.ROOT, "assets", "textures", "humans")


class Painter:
    def __init__(self, name):
        self.name, self.spec = name, people.PEOPLE[name]
        self.parts, self.mesh, self.info = people.load(name)
        self.p = people.outfit.Wearer(self.spec["body"])
        self.f = skins.Face(self.p)
        self.c = person.bake(self.parts, self.mesh, people.SIZE)
        n = len(self.c.p)
        self.l = Layers(n, (0.5, 0.5, 0.5), 0.7)
        self.k = self.spec["paint"]
        kinds = np.array([p.kind for p in self.parts])
        self.kind = kinds[self.c.part]

    def put(self, m, s):
        for a in ("c", "h", "r", "m", "ao"):
            getattr(self.l, a)[m] = getattr(s, a)

    def run(self):
        for kind in sorted({p.kind for p in self.parts if p.mirror_of is None}):
            m = self.kind == kind
            if m.any():
                self.put(m, getattr(self, "on_" + kind)(skins.sub(self.c, m), m))
        return self.l

    # -- cloth --------------------------------------------------------------------------------------------------------
    def on_jacket(self, q, m):
        k, info = self.k["jacket"], self.info["jacket_info"]
        l = skins.cloth(q, ground=None, **k)
        name = np.array([p.name for p in self.parts])[self.c.part[m]]
        body = name == "jacket"
        torso = body & (self.sleeve_weight(q.p) < 0.5)
        neck = self.p.up("neck")
        if k.get("pattern") != "none" and self.spec["jacket"].get("open") is None:
            t = Layers(len(q.p), (0, 0, 0), 0)
            for a in ("c", "h", "r", "m", "ao"):
                setattr(t, a, getattr(l, a).copy())
            skins.placket(t, q, top=neck - 0.008, bottom=self.spec["jacket"]["hem"] - self.spec["jacket"]["tail"] + 0.004, color=self.k["button"], first=self.info["belt_y"] + 0.055 + 3 * 0.088, stitch=k["stitch"])
            # no button under the belt
            for a in ("c", "h", "r", "m", "ao"):
                v, w = getattr(l, a), getattr(t, a)
                v[torso] = w[torso]
        # arm holes: one clean seam per side, drawn in the plane of the cut
        for o, nn in info.get("armhole", []):
            sx = np.sign(o[0])
            d = (q.p - o) @ nn * np.sign(nn[0] * sx)
            on = (body & (q.p[:, 0] * sx > 0.06) & (q.p[:, 1] > o[1] - 0.03) & (np.abs(d) < 0.03)).astype(np.float32)
            r = q.p - o - np.array([0, 0.09, 0])
            arc = np.arctan2(r[:, 2], r[:, 1]) * 0.10
            g = np.exp(-((d / 0.0012) ** 2)) * on
            l.h -= 0.0007 * g
            l.ao *= 1 - 0.4 * g
            l.scale(1 - 0.35 * g)
            l.h += 0.0008 * smoothstep(-0.0005, 0.0005, d) * smoothstep(0.0095, 0.008, d) * on
            seam(l, np.abs(d - 0.0065), arc, mask=on, width=0.0011, depth=0.0002, pitch=0.0042, length=0.0029, double=False, thread=k["stitch"], thick=0.00062)
            l.h += 0.00025 * np.sin(arc / 0.0095 * 2 * np.pi) * np.exp(-((d / 0.008) ** 2)) * on
        # yoke seam over chest and back
        y = self.p.up("upperarm.L") - 0.055 - 0.018 * np.cos(np.clip(np.abs(q.p[:, 0]) / 0.16, 0, 1) * np.pi)
        seam(l, np.abs(q.p[:, 1] - y), q.p[:, 0], mask=torso.astype(np.float32) * 1.0, width=0.0013, depth=0.0005, offset=0.0055, pitch=0.0042, length=0.0029, thread=k["stitch"], thick=0.0006)
        if self.k.get("patch") is not None:
            el, wr = info["elbow"], info["wrist"]
            d = (wr - el) / np.linalg.norm(wr - el)
            sh = self.p.j["upperarm.L"][0]
            dd = (el - sh) / np.linalg.norm(el - sh)
            out = -(d - dd)
            out /= np.linalg.norm(out)
            ax = d + dd
            ax /= np.linalg.norm(ax)
            side = np.cross(out, ax)
            r = q.p * np.array([1.0, 1, 1])
            r[:, 0] = np.abs(r[:, 0])
            r = r - el
            a, b = (r @ ax) / 0.078, (r @ side) / 0.046
            e = (np.abs(a) ** 2.6 + np.abs(b) ** 2.6) ** (1 / 2.6)
            on = (r @ out > 0.005) & body
            dist = (e - 1.0) * 0.055
            inside = smoothstep(0.0008, -0.0008, dist) * on
            lt = Layers(len(q.p), self.k["patch"], 0.72)
            skins.leather(lt, q.p, scale=0.0032, depth=0.00018, seed=33)
            l.c = mix(l.c, lt.c, inside).astype(np.float32)
            l.h += inside * (0.0013 + lt.h)
            l.r += (lt.r - l.r) * inside
            ang = np.arctan2(b, a)
            seam(l, np.abs(dist + 0.0045), ang * 0.06, mask=on.astype(np.float32), width=0.0012, depth=0.0003, double=False, pitch=0.0048, length=0.0033, thread=k["stitch"], thick=0.0007)
            g = np.exp(-((dist / 0.0016) ** 2)) * on
            l.ao *= 1 - 0.4 * g
            l.scale(1 - 0.3 * g)
        # sweat and dust on the shoulders, grime on cuffs
        cuff = np.clip(1 - np.minimum(q.dist, 0.06) / 0.05, 0, 1) * (q.edge == 0) * body
        dirt(l, q.p, 0.4 * cuff, color=(0.16, 0.125, 0.085), scale=0.02, seed=61)
        return l

    def sleeve_weight(self, p):
        """1 on the sleeves, 0 on the torso (texels come from the jacket mesh labels)."""
        from scipy.spatial import cKDTree

        j = next(x for x in self.parts if x.name == "jacket").high()
        z = np.zeros(len(j.v))
        np.maximum.at(z, j.f.ravel(), np.repeat((j.zone != 0).astype(float), 4))
        return z[cKDTree(j.v).query(p, workers=3)[1]]

    def on_trousers(self, q, m):
        k = self.k["trousers"]
        l = skins.cloth(q, ground=self.p.ground, **k)
        knee = self.p.j["shin.L"][0]
        r = q.p.copy()
        r[:, 0] = np.abs(r[:, 0])
        r = r - knee
        kn = np.exp(-(((r[:, 0]) / 0.060) ** 2) - ((r[:, 1] - 0.01) / 0.075) ** 2) * smoothstep(0.1, 0.6, q.n[:, 2])
        n = np.clip(0.45 + 1.1 * fbm(q.p / 0.022, 4, seed=71), 0, 1)
        dirt(l, q.p, 0.75 * kn, color=(0.20, 0.155, 0.10), scale=0.03, seed=72)
        l.tint(np.clip(np.asarray(k["color"]) * 1.4 + 0.02, 0, 1), 0.30 * kn * n)
        # fly
        x, y = q.p[:, 0], q.p[:, 1]
        fr = (q.p[:, 2] > 0.03) & (y > self.p.up("thigh.L") - 0.05)
        d = np.abs(np.abs(x - 0.0) - 0.028 * smoothstep(self.p.up("thigh.L") - 0.06, self.p.up("thigh.L") + 0.02, y))
        seam(l, d, y, mask=(fr & (x > 0)).astype(np.float32), width=0.0011, depth=0.0002, double=False, pitch=0.0042, length=0.0029, thread=k["stitch"], thick=0.0006)
        return l

    def cloth_of(self, q, color, seed, **kw):
        a = dict(stitch=tuple(np.clip(np.asarray(color) * 1.6 + 0.06, 0, 1)), seed=seed, soil=0.35)
        a.update(kw)
        return skins.cloth(q, color, **a)

    def on_scarf(self, q, m):
        col = self.k["scarf"]
        l = self.cloth_of(q, col, 23, hem=0.004, rough=0.82, soil=0.25, seams=False)
        x, y = q.uv[:, 0], q.uv[:, 1]
        # twisted folds
        name = np.array([p.name for p in self.parts])[self.c.part[m]]
        ring = name == "scarf"
        a = np.arctan2(q.p[:, 0], q.p[:, 2])
        f = np.sin(a * 9 + 5.0 * q.n[:, 1] + 2.5 * fbm(q.p / 0.05, 2, seed=5)) * ring
        l.h += 0.0032 * np.abs(f) ** 0.7 * np.sign(f) * 0.6
        l.scale(1 - 0.30 * smoothstep(-0.2, -1.0, f))
        g = np.minimum(np.abs(np.mod(x / 0.0125, 1) - 0.5), np.abs(np.mod(y / 0.0125, 1) - 0.5))
        dot = smoothstep(0.17, 0.12, np.hypot(np.mod(x / 0.0125, 1) - 0.5, np.mod(y / 0.0125, 1) - 0.5))
        _ = g
        l.tint(np.clip(np.asarray(col) * 1.2 + 0.36, 0, 1), 0.72 * dot)
        return l

    def on_pack(self, q, m):
        l = self.cloth_of(q, self.k["pack"], 27, hem=0.006, rough=0.88, soil=0.55, mottling=0.16, ground=None)
        # waxed canvas: leather corners at the bottom
        low = np.zeros(len(q.p))
        name = np.array([p.name for p in self.parts])[self.c.part[m]]
        body = name == "pack"
        if body.any():
            y0 = q.p[body][:, 1].min()
            low = smoothstep(y0 + 0.088, y0 + 0.084, q.p[:, 1] + 0.015 * np.cos(q.p[:, 0] / 0.05)) * body
            lt = Layers(len(q.p), self.k["leather"], 0.62)
            skins.leather(lt, q.p, scale=0.0032, depth=0.0002, seed=35)
            l.c = mix(l.c, lt.c, low).astype(np.float32)
            l.h += low * (0.0012 + lt.h)
            l.r += (lt.r - l.r) * low
        return l

    def on_vest(self, q, m):
        k = self.k["vest"]
        l = skins.cloth(q, hem=k.get("hem", 0.011), **{a: b for a, b in k.items() if a != "hem"})
        y = self.p.up("upperarm.L") - 0.04
        name = np.array([p.name for p in self.parts])[self.c.part[m]]
        seam(l, np.abs(q.p[:, 1] - y), q.p[:, 0], mask=(name == "vest").astype(np.float32), width=0.0013, depth=0.0005, offset=0.0055, pitch=0.0042, length=0.0029, thread=k["stitch"], thick=0.0006)
        return l

    def on_hair(self, q, m):
        """Pony tail: strands along the tube."""
        col = np.asarray(self.spec["look"]["hair"])
        l = Layers(len(q.p), col, 0.48)
        st = skins.strands(q.p, q.uv[:, 1] * 1.0, q.uv[:, 0], 0.0021, 0.06, 77)
        l.c = np.clip(col * np.clip(0.8 + 0.85 * st[:, None], 0.15, 2.2), 0, 1).astype(np.float32)
        l.h += 0.0018 * st
        l.ao *= 1 - 0.4 * smoothstep(0.1, -0.5, st)
        return l

    def on_frame(self, q, m):
        l = Layers(len(q.p), self.k.get("glasses", (0.055, 0.045, 0.040)), 0.25)
        return l

    def on_packstrap(self, q, m):
        l = self.cloth_of(q, np.asarray(self.k["pack"]) * 0.82, 29, hem=0.005, rough=0.85, soil=0.3)
        quilt = np.exp(-((np.mod(q.arc / 0.028, 1.0) - 0.5) / 0.08) ** 2)
        l.h -= 0.0007 * quilt
        l.ao *= 1 - 0.25 * quilt
        return l

    def on_strapcloth(self, q, m):
        l = Layers(len(q.p), self.k.get("webbing", (0.10, 0.095, 0.075)), 0.85)
        w = np.sin(q.uv[:, 0] / 0.0016 * np.pi) * np.sin(q.uv[:, 1] / 0.0016 * np.pi)
        l.h += 0.0002 * w
        l.scale(1 + 0.15 * w)
        dirt(l, q.p, np.full(len(q.p), 0.2), seed=44)
        return l

    def on_roll(self, q, m):
        col = self.k["roll"]
        l = self.cloth_of(q, col, 31, hem=0.004, rough=0.94, soil=0.4, mottling=0.14, seams=False)
        ax = np.array([1.0, 0, 0])
        c = q.p.mean(0)
        r = q.p - c
        rad = np.linalg.norm(r - (r @ ax)[:, None] * ax, axis=1)
        end = smoothstep(0.75, 0.9, np.abs(q.n[:, 0]))
        sp = np.mod(rad / 0.0105 + np.arctan2(r[:, 1], r[:, 2]) / (2 * np.pi), 1.0)
        g = np.exp(-(((sp - 0.5) / 0.16) ** 2)) * end
        l.h -= 0.004 * g
        l.scale(1 - 0.55 * g)
        l.ao *= 1 - 0.5 * g
        stripe = smoothstep(0.008, 0.007, np.abs(np.abs(r[:, 0]) - 0.150)) * (1 - end)
        l.tint((0.50, 0.43, 0.30), 0.8 * stripe)
        fuzz = perlin(q.p / 0.0017, 77)
        l.h += 0.00018 * fuzz
        l.scale(1 + 0.10 * fuzz)
        wr = np.sin((r[:, 0] + 0.01 * fbm(q.p / 0.04, 2, seed=8)) / 0.030 * 2 * np.pi) * np.exp(-(((np.abs(r[:, 0]) - 0.10) / 0.045) ** 2)) * (1 - end)
        l.h += 0.0012 * wr
        return l

    # -- hard and leather things ----------------------------------------------------------------------------------------
    def on_leather(self, q, m):
        return skins.strap(q, self.k["leather"])

    def on_boot(self, q, m):
        d = next(p for p in self.parts if p.name == "boot_l").data
        l = skins.boot(q, self.p.ground, self.k["boot"], toe_z=d["toe_z"])
        j0, j1 = self.p.j["foot.L"][0], self.p.j["shin.L"][0]
        top = d["top"]
        y = q.p[:, 1]
        t = np.clip((y - j0[1]) / (j1[1] - j0[1]), -0.3, 1)
        cx = j0[0] + (j1[0] - j0[0]) * t
        x = q.p[:, 0] - cx
        front = smoothstep(0.05, 0.35, q.n[:, 2] + 0.35 * q.n[:, 1] * (y < j0[1] + 0.02)) * (q.p[:, 2] > j0[2])
        s = y + 0.0 * x
        y0, rows = self.p.ground + 0.088, 9
        dy = (top - 0.018 - y0) / (rows - 1)
        # tongue and facings
        half = 0.0125
        dd = np.abs(x) - half
        g = np.exp(-((dd / 0.0016) ** 2)) * front * (s > y0 - 0.012)
        l.h -= 0.0016 * smoothstep(0.001, -0.001, dd) * front * (s > y0 - 0.012)
        l.scale(1 - 0.45 * g)
        l.ao *= 1 - 0.4 * g
        seam(l, np.abs(np.abs(x) - half - 0.0045), s, mask=front * (s > y0 - 0.01), width=0.0010, depth=0.0002, double=False, pitch=0.0050, length=0.0034, thread=(0.58, 0.47, 0.31), thick=0.0007)
        best = np.full(len(q.p), 1.0)
        pts = np.stack([x, s], 1)
        arc = np.zeros(len(q.p))
        near = np.abs(x) < 0.03
        for r in range(rows - 1):
            for sg in (-1, 1):
                a, b = np.array([-sg * 0.0195, y0 + r * dy]), np.array([sg * 0.0195, y0 + (r + 1) * dy])
                d2, aa = segments_distance(pts[near], [a, b])
                u = np.full(len(q.p), 1.0)
                u[near] = d2
                k = u < best
                best[k] = u[k]
                arc[near] = np.where(d2 <= best[near] + 1e-9, aa, arc[near])
        lace = smoothstep(0.0026, 0.0019, best) * front
        l.h += 0.0026 * np.sqrt(np.clip(1 - (best / 0.0026) ** 2, 0, 1)) * front
        tw = 0.5 + 0.5 * np.sin(arc / 0.0022 * 2 * np.pi)
        l.c = mix(l.c, np.array([0.33, 0.265, 0.175]) * (0.75 + 0.35 * tw[:, None]), lace).astype(np.float32)
        l.r += (0.88 - l.r) * lace
        sh = np.exp(-(((best - 0.0032) / 0.0016) ** 2)) * front * (1 - lace)
        l.ao *= 1 - 0.45 * sh
        l.scale(1 - 0.30 * sh)
        k = np.round((s - y0) / dy)
        ry = y0 + np.clip(k, 0, rows - 1) * dy
        r = np.hypot(np.abs(x) - 0.0205, s - ry)
        ey = smoothstep(0.0042, 0.0034, r) * front
        l.tint((0.50, 0.40, 0.24), ey)
        l.m = np.maximum(l.m, ey)
        l.r += (0.4 - l.r) * ey
        hole = smoothstep(0.0019, 0.0013, r) * front
        l.scale(1 - 0.85 * hole)
        return l

    def on_sole(self, q, m):
        return skins.rubber(q, ground=self.p.ground)

    def on_felt(self, q, m):
        idx = self.c.part[m]
        y = np.array([p.data.get("band", 0.0) for p in self.parts])[idx]
        return skins.felt(q, self.k["felt"], band_y=y)

    def on_metal(self, q, m):
        return skins.metal(q, self.k.get("metal", (0.50, 0.41, 0.26)))

    def on_brass(self, q, m):
        l = skins.metal(q, (0.72, 0.53, 0.25), rough=0.28, tarnish=0.35)
        top = np.array([p.data.get("top", 9.0) for p in self.parts])[self.c.part[m]]
        b = smoothstep(top + 0.0005, top + 0.0015, q.p[:, 1])
        l.tint((0.62, 0.33, 0.20), b)
        return l

    def on_wood(self, q, m):
        l = Layers(len(q.p), (0.30, 0.17, 0.085), 0.42)
        g = fbm(np.stack([q.uv[:, 0] / 0.003, q.uv[:, 1] / 0.05, np.zeros(len(q.p))], 1), 4, seed=3)
        l.scale(1 + 0.6 * g)
        skins.wear_edges(l, q, (0.45, 0.29, 0.16), 0.5, 40, 200)
        return l

    def on_button(self, q, m):
        l = Layers(len(q.p), self.k["button"], 0.35)
        skins.wear_edges(l, q, np.clip(np.asarray(self.k["button"]) * 2.2, 0, 1), 0.5, 60, 300)
        return l

    def on_gear(self, q, m):
        l = Layers(len(q.p), (0.052, 0.054, 0.050), 0.52)
        n = fbm(q.p / 0.0016, 3, seed=6)
        l.h += 0.00012 * n
        l.r += 0.08 * n
        skins.wear_edges(l, q, (0.20, 0.19, 0.17), 0.5, 60, 300)
        glass = smoothstep(0.90, 0.97, np.abs(q.n @ np.array([0, -0.970, 0.2425])))
        l.tint((0.05, 0.035, 0.055), glass)
        l.r += (0.06 - l.r) * glass
        dirt(l, q.p, np.full(len(q.p), 0.16) * (1 - glass), seed=45)
        return l

    def on_capcloth(self, q, m):
        k = self.k["cap"]
        l = self.cloth_of(q, k["color"], 51, hem=0.005, rough=0.88, soil=0.3, mottling=0.12)
        return l

    def on_plastic(self, q, m):
        col = self.k["helmet"]
        l = Layers(len(q.p), col, 0.36)
        n = np.clip(fbm(q.p / 0.02, 4, seed=52) * 2, 0, 1)
        l.scale(1 - 0.18 * n)
        l.r += 0.2 * n
        scr = np.clip(skins.ridged(q.p / np.array([0.05, 0.006, 0.05]), 3, 53) - 0.80, 0, 1) * 4
        l.tint(np.clip(np.asarray(col) * 1.3 + 0.1, 0, 1), 0.3 * scr)
        skins.wear_edges(l, q, (0.5, 0.46, 0.38), 0.5, 25, 120)
        dirt(l, q.p, 0.35 * np.clip(0.3 + q.n[:, 1], 0, 1), seed=54)
        return l

    # -- skin -----------------------------------------------------------------------------------------------------------
    def texel_mask(self, field, part):
        """Samples a per base-vertex field on the texels of a part that still has the original topology."""
        h = part.low
        ids = h.src
        q = person.quads.QuadMesh(h.v, h.f, field[ids][:, None], h.uv)
        s = person.quads.subdivide(person.quads.subdivide(q, False), False)
        t = person.tri_quads(s.f)
        sh = texlib.Sheet(person.tri_corners(s.uv), people.SIZE)
        img = texlib.pad(sh.image(sh.sample(s.w[t][..., 0]))[..., None], sh.mask, 8)[..., 0]
        return img[self.c.sheet.mask]

    def on_face(self, q, m):
        part = next(p for p in self.parts if p.name == "head")
        f, s, look = self.f, self.spec, self.spec["look"]
        fields = dict(
            cheek=f.mask("cheek/l-cheek-volume-incr", "cheek/r-cheek-volume-incr"), nose=f.mask("nose/nose-point-width-incr", "nose/nose-volume-incr"), ear=f.mask("ears/l-ear-scale-incr", "ears/r-ear-scale-incr"),
            lips=np.maximum(f.mask("mouth/mouth-upperlip-volume-incr"), f.mask("mouth/mouth-lowerlip-volume-incr")))
        masks = {k: np.clip(self.texel_mask(v, part)[m], 0, 1) for k, v in fields.items()}
        # lashes: skin that touches the lash strips of the base mesh
        b = mh.base()
        from scipy.spatial import cKDTree

        pts = []
        for g, w in (("helper-l-eyelashes-2", 1.0), ("helper-r-eyelashes-2", 1.0), ("helper-l-eyelashes-1", 1.0), ("helper-r-eyelashes-1", 1.0)):
            fq = b["faces"][b["groups"] == g]
            e = self.p.verts[np.unique(fq)]
            ec = f.eye * (np.array([-1, 1, 1]) if "-r-" in g else np.array([1, 1, 1]))
            d = np.linalg.norm(e - ec, axis=1)
            pts.append(e[d < np.percentile(d, 45)])
        pts = np.vstack(pts)
        d, _k = cKDTree(pts).query(q.p, distance_upper_bound=0.02, workers=3)
        d[~np.isfinite(d)] = 1
        masks["lash"] = smoothstep(0.0026, 0.0009, d)
        hair = dict(s["hair"]) if s.get("hair") else None
        beard = s.get("beard")
        l = skins.face(q, f, masks, tone=look["tone"], red=look.get("red", (0.60, 0.27, 0.21)), lips=look.get("lips", (0.50, 0.265, 0.22)), age=look.get("age", 0.3), stubble=look.get("stubble", 0), hair=hair,
                       beard=beard, hair_color=look["hair"], brow=look.get("brow", 1.0), freckles=look.get("freckles", 0), make_up=look.get("make_up", 0), tan=look.get("tan", 0.3), seed=look.get("seed", 41))
        # undershirt in the open collar
        sh = self.k.get("shirt")
        if sh is not None:
            y = self.p.up("neck") - 0.036 + 0.018 * np.clip(np.abs(q.p[:, 0]) / 0.06, 0, 1) ** 2 + 0.03 * (q.p[:, 2] < self.p.up("neck") * 0)
            dd = y - q.p[:, 1]
            on = smoothstep(-0.0005, 0.0005, dd)
            c = self.cloth_of(q, sh, 37, seams=False, rough=0.9, soil=0.2)
            for a in ("c", "h", "r", "ao"):
                v, w = getattr(l, a), getattr(c, a)
                setattr(l, a, mix(v, w, on).astype(np.float32) if v.ndim == 2 else (v + (w - v) * on).astype(np.float32))
            l.h += 0.0016 * on
            g = np.exp(-(((dd + 0.0012) / 0.0018) ** 2))
            l.ao *= 1 - 0.5 * g
            l.scale(1 - 0.30 * g)
            seam(l, np.abs(dd - 0.011), q.p[:, 0], mask=on, width=0.0010, depth=0.0002, double=False, pitch=0.0036, length=0.0024, thread=tuple(np.clip(np.asarray(sh) * 1.3, 0, 1)), thick=0.0005)
        return l

    def on_eye(self, q, m):
        return skins.eye(q, self.info["eye_c"], self.info["eye_ax"], self.spec["look"]["iris"])

    def on_hand(self, q, m):
        look, j = self.spec["look"], self.p.j
        joints = [j[f"{f}_0{k}.L"][0] for f in mh.FINGERS for k in (1, 2, 3)]
        l = skins.hand_skin(q, np.asarray(look["tone"]) * np.array([0.98, 0.95, 0.93]), look.get("red", (0.60, 0.27, 0.21)), joints, grime=look.get("grime", 0.3))
        wrist = j["hand.L"][0]
        w, names = mh.weights()
        part = next(p for p in self.parts if p.name == "hand_l")
        fw = np.stack([self.texel_mask(w[:, [names.index(f"{f}_0{k}.L") for k in (1, 2, 3)]].sum(1), part)[m] for f in mh.FINGERS], 1)
        finger, on = np.argmax(fw, 1), fw.max(1)
        t = np.zeros(len(q.p))
        for i, f in enumerate(mh.FINGERS):
            s = finger == i
            if s.any():
                t[s] = hand.finger_coords(q.p[s], j, f)[0]
        # nails
        mid = np.mean([j[f"{f}_01.L"][0] for f in mh.FINGERS[1:]], 0)
        fwd = (mid - wrist) / np.linalg.norm(mid - wrist)
        side = j["index_01.L"][0] - j["pinky_01.L"][0]
        back = np.cross(side, fwd)
        back /= np.linalg.norm(back)
        palm = j["middle_02.L"][0] - j["middle_01.L"][0]
        back = back if back @ palm < 0 or back[1] > 0 else -back
        gl = self.k.get("gloves")
        if gl is not None:
            full = self.k.get("gloves_full", False)
            cuts = np.array([hand.CUTS[f] for f in mh.FINGERS])[finger]
            g = Layers(len(q.p), gl, 0.58)
            skins.leather(g, q.p, scale=0.0030, depth=0.0002, seed=3)
            wear = np.clip(fbm(q.p / 0.012, 5, seed=17) * 1.8 + 0.1, 0, 1)
            g.tint(np.clip(np.asarray(gl) * 1.35, 0, 1), 0.3 * wear)
            dirt(g, q.p, np.full(len(q.p), 0.35), color=(0.30, 0.245, 0.17), scale=0.018, seed=25)
            on_glove = np.ones(len(q.p)) if full else np.where(on > 0.5, smoothstep(0.03, -0.03, t - cuts), 1.0)
            for a in ("c", "h", "r", "ao"):
                v, w2 = getattr(l, a), getattr(g, a)
                setattr(l, a, mix(v, w2, on_glove).astype(np.float32) if v.ndim == 2 else (v + (w2 - v) * on_glove).astype(np.float32))
            l.h += 0.0012 * on_glove
            if not full:
                e = np.exp(-(((t - cuts) / 0.045) ** 2)) * (on > 0.5)
                l.scale(1 - 0.35 * e)
                l.ao *= 1 - 0.35 * e
            kn = np.zeros(len(q.p))
            for f in mh.FINGERS[1:]:
                kn = np.maximum(kn, np.exp(-((np.linalg.norm(q.p - j[f"{f}_01.L"][0], axis=1) / 0.017) ** 2)))
            l.scale(1 - 0.18 * kn * (q.n @ back > 0.2))
        return l


def paint(name):
    pt = Painter(name)
    l, c = pt.run(), pt.c
    detail = c.sheet.normal_from_height(l.h, c.tri_pos)
    n = texlib.blend_normals(c.nt, detail)
    ao = np.clip(l.ao * (0.25 + 0.75 * np.clip(c.ao * 1.15, 0, 1)), 0, 1)
    dark = np.clip(0.62 + 0.38 * np.clip(c.ao * 1.2, 0, 1), 0, 1)
    eye = pt.kind == "eye"
    ao[eye] = 0.85
    dark[eye] = 1
    col = np.clip(l.c * dark[:, None], 0, 1)
    os.makedirs(TEX, exist_ok=True)
    texlib.save_rgb(f"{TEX}/{name}_albedo.webp", c.sheet, col, quality=93)
    texlib.save_rgb(f"{TEX}/{name}_normal.webp", c.sheet, n * 0.5 + 0.5, quality=94, fill=(0.5, 0.5, 1.0))
    orm = np.stack([ao, np.clip(l.r, 0.04, 1), np.clip(l.m, 0, 1)], 1)
    texlib.save_rgb(f"{TEX}/{name}_orm.webp", c.sheet, orm, quality=88, fill=(1, 0.8, 0))
    im = Image.open(f"{TEX}/{name}_orm.webp")
    im.resize((people.SIZE // 2, people.SIZE // 2), Image.LANCZOS).save(f"{TEX}/{name}_orm.webp", quality=88, method=5)
    people.log(name, "painted", len(c.p), "texels", [round(os.path.getsize(f"{TEX}/{name}_{k}.webp") / 1e6, 2) for k in ("albedo", "normal", "orm")], "MB")


def view(name, shots=None):
    from lib import preview, rig

    parts, mesh, info = people.load(name)
    preview.reset()
    preview.lights(1.15)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in mesh["v"]], [], [tuple(int(i) for i in q) for q in mesh["t"]])
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", mesh["uv"].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(mesh["t"]), dtype=bool))
    me.set_sharp_from_angle(angle=1.0)
    mat = rig.material(name)
    # Cycles reads PNG copies
    files = {}
    for k in ("albedo", "normal", "orm"):
        files[k] = f"{people.OUT}/{name}/{k}.png"
        Image.open(f"{TEX}/{name}_{k}.webp").save(files[k])
    rig.set_textures(mat, **files)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    which = os.environ.get("PF_VIEW", "all")
    eye = info["eye_c"][1]
    samples = int(os.environ.get("PF_SAMPLES", 10))
    if which in ("all", "body"):
        preview.shoot(f"{people.OUT}/{name}_body.png", (0, 0.05, 0.03), 3.35, [(25, 4), (115, 6), (205, 8)], size=(560, 900), samples=samples)
    if which in ("all", "face"):
        preview.shoot(f"{people.OUT}/{name}_face.png", (0, eye - 0.02, 0.07), 0.95, [(8, 0), (48, 3), (95, 3)], size=(560, 620), samples=samples, lens=70)
    if which in ("all", "torso"):
        preview.shoot(f"{people.OUT}/{name}_torso.png", (0, 0.33, 0.05), 1.55, [(15, 6), (70, 6), (195, 12)], size=(560, 620), samples=samples, lens=60)
    if which == "legs":
        preview.shoot(f"{people.OUT}/{name}_legs.png", (0, -0.45, 0.05), 1.6, [(20, 10), (90, 10), (200, 10)], size=(560, 620), samples=samples, lens=60)
