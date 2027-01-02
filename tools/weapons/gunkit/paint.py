"""Turns a finished Gun into texture maps: materials per surface, then features (checkering, lettering, engraving) on top."""
import os
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

from . import unwrap
from .materials import REGISTRY, Out, lin
from .noise import fbm, mix, smooth

FONTS = {
    "serif": "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "sans": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf",
    "stencil": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "italic": "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf",
}
# Materials that keep their own Godot material instead of the baked atlas.
SPECIAL = ("lens", "reflex_glass", "glow_red", "glow_coil", "glow_cell", "glow_screen", "glow_dose")


class Surface:
    """The points one material (or feature) is evaluated on."""

    def __init__(self, fields, sel=None, part=None, mat=None):
        for k, v in fields.items():
            setattr(self, k, v if sel is None else v[sel])
        self.part, self.mat = part, mat


def project(p, side):
    """Plane coordinates as the viewer reads them: (right, up) for 'left', 'right', 'top', 'bottom' views of the weapon."""
    if side == "left":
        return -p[:, 1], p[:, 2]
    if side == "right":
        return p[:, 1], p[:, 2]
    if side == "top":
        return -p[:, 1], -p[:, 0]
    if side == "bottom":
        return -p[:, 1], p[:, 0]
    if side == "rear":
        return p[:, 0], p[:, 2]
    raise ValueError(side)


def facing(n, side, limit=0.35):
    v = {"left": -n[:, 0], "right": n[:, 0], "top": n[:, 2], "bottom": -n[:, 2], "rear": -n[:, 1]}[side]
    return v > limit


def polygon_distance(x, y, poly):
    """Signed distance to a polygon, negative inside."""
    poly = np.asarray(poly, np.float32)
    d = np.full(len(x), 1e9, np.float32)
    inside = np.zeros(len(x), bool)
    for i in range(len(poly)):
        ax, ay = poly[i - 1]
        bx, by = poly[i]
        ex, ey = bx - ax, by - ay
        wx, wy = x - ax, y - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(wx - ex * t, wy - ey * t))
        cross = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax)
        inside ^= cross
    return np.where(inside, -d, d)


# ------------------------------------------------------------------------------------------------ features
class Checkering:
    """Cut diamond pattern inside an outline given in (y, z) for the sides or (y, x) for bottom/top."""

    def __init__(self, poly, sides=("left", "right"), mats=("walnut",), spacing=0.00155, depth=0.00030, angle=28.0, border=0.0011, dark=0.55,
                 parts=None):
        self.__dict__.update(locals())

    def apply(self, s, o):
        for side in self.sides:
            sel = np.flatnonzero(facing(s.n, side, 0.12) & np.isin(s.mat, self.mats))
            if not len(sel):
                continue
            p = s.p[sel]
            y, z = p[:, 1], (p[:, 2] if side in ("left", "right") else p[:, 0])
            d = polygon_distance(y, z, self.poly)
            near = d < 0.002
            sel, y, z, d = sel[near], y[near], z[near], d[near]
            ca, sa = np.cos(np.radians(self.angle)), np.sin(np.radians(self.angle))
            a = np.abs(2 * np.mod((y * sa + z * ca) / self.spacing, 1) - 1)
            b = np.abs(2 * np.mod((y * sa - z * ca) / self.spacing, 1) - 1)
            inside = smooth(-self.border * 0.9, -self.border * 1.3, d)
            tip = np.minimum(a, b)
            flat = smooth(0.80, 1.0, tip) * 0.35
            h = -self.depth * (1 - np.minimum(tip, 0.86) / 0.86) * inside
            groove = smooth(self.border * 0.55, self.border * 0.1, np.abs(d + self.border * 0.55))
            o.h[sel] += h - groove * self.depth * 0.9
            k = ((1 - tip) * self.dark * inside + groove * 0.6)
            o.c[sel] = mix(o.c[sel], lin("#1a0e08"), np.clip(k, 0, 0.9))
            o.c[sel] = o.c[sel] * (1 + (flat * inside)[:, None])
            o.r[sel] = np.clip(o.r[sel] + 0.18 * inside * (1 - tip) - 0.05 * flat, 0.1, 1)


class Lettering:
    """Engraved, stamped or stencilled text. at = (y, z) of the text centre for sides, (y, x) for top and bottom, (x, z) for the rear."""

    def __init__(self, text, at, height, side="left", font="serif", depth=6e-5, color="#0c0b0a", rough=0.7, alpha=0.85, mats=None, metal=None,
                 worn=0.0, rotate=0.0, spacing=0.0):
        self.__dict__.update(locals())

    def _mask(self):
        px = 96
        f = ImageFont.truetype(FONTS[self.font], px)
        lines = self.text.split("\n")
        boxes = [f.getbbox(t) for t in lines]
        w = max(b[2] for b in boxes) + int(self.spacing * px * max(len(t) for t in lines)) + 20
        im = Image.new("L", (w, int(px * 1.25) * len(lines) + 10), 0)
        dr = ImageDraw.Draw(im)
        for i, t in enumerate(lines):
            x = (w - boxes[i][2] - self.spacing * px * len(t)) / 2
            if self.spacing:
                for ch in t:
                    dr.text((x, i * px * 1.25), ch, 255, f)
                    x += f.getlength(ch) + self.spacing * px
            else:
                dr.text((x, i * px * 1.25), t, 255, f)
        if self.rotate:
            im = im.rotate(self.rotate, expand=True, resample=Image.BICUBIC)
        return np.asarray(im, np.float32) / 255.0, self.height / (px * 0.72)

    def apply(self, s, o):
        mask, m_per_px = self._mask()
        sel = facing(s.n, self.side, 0.25)
        if self.mats:
            sel &= np.isin(s.mat, self.mats)
        sel = np.flatnonzero(sel)
        if not len(sel):
            return
        u, v = project(s.p[sel], self.side)
        a, b = self.at
        c = np.array([{"left": (0.0, a, b), "right": (0.0, a, b), "rear": (a, 0.0, b)}.get(self.side, (b, a, 0.0))], np.float32)
        cu, cv = project(c, self.side)
        h, w = mask.shape
        x, y = (u - cu[0]) / m_per_px + w / 2, h / 2 - (v - cv[0]) / m_per_px
        ok = (x > 1) & (x < w - 2) & (y > 1) & (y < h - 2)
        sel, x, y = sel[ok], x[ok], y[ok]
        if not len(sel):
            return
        k = map_coordinates(mask, [y, x], order=1)
        if self.worn > 0:
            n = fbm(s.p[sel], 260, 4, seed=77)
            k = k * smooth(-0.1, 0.35, n + 0.75 - self.worn * 1.2)
        o.h[sel] -= k * self.depth
        o.c[sel] = mix(o.c[sel], lin(self.color), k * self.alpha)
        o.r[sel] = mix(o.r[sel], self.rough, k * self.alpha)
        if self.metal is not None:
            o.m[sel] = mix(o.m[sel], self.metal, k * self.alpha)


class Artwork:
    """Engraving or inlay from a mask image function draw(size_px) -> dict(cut=, inlay=) covering a rectangle on one side."""

    def __init__(self, rect, side, draw, mats, depth=9e-5, cut_color="#0d0b0a", inlay_color="#e3ad45", px_per_m=14000, parts=None, limit=0.3, inlay_metal=1.0,
                 inlay_rough=0.25):
        self.__dict__.update(locals())

    def apply(self, s, o):
        sel = np.flatnonzero(facing(s.n, self.side, self.limit) & np.isin(s.mat, self.mats))
        if not len(sel):
            return
        y0, z0, y1, z1 = self.rect
        p = s.p[sel]
        b = p[:, 2] if self.side in ("left", "right") else p[:, 0]
        ok = (p[:, 1] > y0) & (p[:, 1] < y1) & (b > z0) & (b < z1)
        sel, p, b = sel[ok], p[ok], b[ok]
        if not len(sel):
            return
        w, h = int((y1 - y0) * self.px_per_m), int((z1 - z0) * self.px_per_m)
        art = self.draw(w, h)
        x, y = (p[:, 1] - y0) * self.px_per_m, (z1 - b) * self.px_per_m
        get = lambda im: map_coordinates(im, [np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)], order=1)
        if "ground" in art:
            k = get(art["ground"])
            o.h[sel] -= k * self.depth * 0.5
            o.c[sel] = mix(o.c[sel], lin(self.cut_color) * 1.6, k * 0.55)
            o.r[sel] = mix(o.r[sel], 0.6, k * 0.6)
        if "inlay" in art:
            k = get(art["inlay"])
            o.c[sel] = mix(o.c[sel], lin(self.inlay_color), k)
            o.r[sel] = mix(o.r[sel], self.inlay_rough, k)
            o.m[sel] = mix(o.m[sel], self.inlay_metal, k)
            o.h[sel] += k * self.depth * 0.35
        if "cut" in art:
            k = get(art["cut"])
            o.h[sel] -= k * self.depth
            o.c[sel] = mix(o.c[sel], lin(self.cut_color), k * 0.85)
            o.r[sel] = mix(o.r[sel], 0.65, k * 0.8)


class Mask:
    """Free-form layer: fn(s) -> mask 0..1, then colour, roughness, metal and height where it applies."""

    def __init__(self, fn, mats=None, color=None, rough=None, metal=None, height=0.0):
        self.__dict__.update(locals())

    def apply(self, s, o):
        k = np.asarray(self.fn(s), np.float32)
        if self.mats:
            k = k * np.isin(s.mat, self.mats)
        o.blend(k, lin(self.color) if self.color is not None else None, self.rough, self.metal, self.height)


# ------------------------------------------------------------------------------------------------ composition
def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def run(gun, out_dir, size=2048, ao_size=1024, ao_samples=24, quality=92):
    t0 = time.time()
    unwrap.pack(gun, size, padding=max(3, size // 400))
    tx = unwrap.Texels(gun, size)
    print("raster %.1f s, %d texels" % (time.time() - t0, len(tx.p)))
    ao_im = unwrap.bake_ao(gun, ao_size, ao_samples)
    ao_im = gaussian_filter(ao_im, 0.8)
    ao = np.clip(tx.sample(zoom(ao_im, size / ao_size, order=1)), 0, 1)
    print("ao %.1f s" % (time.time() - t0))
    edge, cav = unwrap.edge_maps(gun, tx)
    fine, deep, dent = unwrap.damage(tx, **{"seed": sum(map(ord, gun.id)), **gun.paint.get("damage", {})})
    fields = {"p": tx.p, "n": tx.n, "ao": ao, "edge": np.clip(edge, 0, 1.5), "cav": np.clip(cav, 0, 1.5), "fine": fine, "deep": deep, "dent": dent}
    print("edges, scratches %.1f s" % (time.time() - t0))
    n = len(tx.p)
    names = np.array(tx.mat_names)

    o = Out(n, (0, 0, 0), 0.5, 0.0)
    for i, name in enumerate(tx.mat_names):
        sel = np.flatnonzero(tx.mat == i)
        if not len(sel):
            continue
        base = name.split(":")[0]
        fn = REGISTRY.get(base)
        if fn is None:
            fn = REGISTRY["lens"] if base in SPECIAL else None
        if fn is None:
            raise KeyError("no material " + name)
        s = Surface(fields, sel)
        r = fn(s, **{**gun.paint.get(base, {}), **gun.paint.get(name, {})})
        o.c[sel], o.r[sel], o.m[sel], o.h[sel] = r.c, r.r, r.m, r.h
    s = Surface(fields, None, tx.part, names[tx.mat])
    for f in gun.features:
        f.apply(s, o)
    print("paint %.1f s" % (time.time() - t0))

    # heights -> tangent space normals
    h = tx.image(o.h)
    hu = tx.sample((np.roll(h, -1, 1) - np.roll(h, 1, 1))) / (2 * tx.du)
    hv = tx.sample((np.roll(h, 1, 0) - np.roll(h, -1, 0))) / (2 * tx.dv)
    nn = np.stack([-hu, -hv, np.ones_like(hu)], 1)
    nn /= np.linalg.norm(nn, axis=1)[:, None]
    occl = np.clip(ao * 1.08, 0.12, 1) ** 1.15
    orm = np.stack([occl, np.clip(o.r, 0.05, 1), np.clip(o.m, 0, 1)], 1)
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(1)
    files = {}

    def save(tag, values, q, scale=1.0, lossless=False):
        im = tx.image(values)
        im = im * 255.0 + rng.random(im.shape, np.float32) * 0.9
        pic = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
        if scale != 1.0:
            pic = pic.resize((int(size * scale),) * 2, Image.LANCZOS)
        path = os.path.join(out_dir, "%s_%s.webp" % (gun.id, tag))
        pic.save(path, quality=q, method=5, lossless=lossless)
        files[tag] = path
        print("  %s %.2f MB" % (os.path.basename(path), os.path.getsize(path) / 1e6))
    save("albedo", to_srgb(o.c), quality)
    save("normal", nn * 0.5 + 0.5, 95)
    save("orm", orm, 90, 0.5)
    print("textures %.1f s" % (time.time() - t0))
    return files
