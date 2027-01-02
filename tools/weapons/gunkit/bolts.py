"""Turn-bolt actions: receiver, bolt with handle, shroud with safety. Every rifle passes its own measures, so that none looks like the other."""
import math

import numpy as np

from .curves import spline3
from .mesh import aim_y_to, box, circle, lathe, plate, sweep, tube
from .paint import Mask
from .parts import knob


def receiver(y0, y1, r, port, well, mat="steel_blued", ring_from=None, bolt_r=0.0098, seg=32, ring_grow=0.0012, thumb=None, port_low=0.0):
    """Round receiver with a loading port on top. port and well: (y0, y1[, width of the well]). ring_from: start of the thicker front ring."""
    a = ring_from if ring_from is not None else port[1] + 0.003
    rec = lathe([(y0, 0), (y0, r - 0.0010), (y0 + 0.0015, r), (a, r), (a + 0.002, r + ring_grow), (y1 - 0.002, r + ring_grow), (y1, r), (y1, 0)], seg, mat)
    rec.cut(box(0, (port[0] + port[1]) / 2, port_low + 0.014, 0.06, port[1] - port[0], 0.028, mat))
    rec.cut(tube(y0 - 0.03, y1 - 0.012, bolt_r + 0.0004, seg=22, mat="steel_bare"))
    rec.cut(box(0, (well[0] + well[1]) / 2, -0.014, well[2], well[1] - well[0], 0.036, "bore"))
    if thumb:
        rec.cut(plate([(thumb[0], 0.002), (thumb[1], 0.002), (thumb[1] - 0.006, -0.0100, 0.006), (thumb[0] + 0.006, -0.0100, 0.006)], 0.02, mat, x=-r - 0.004))
    return rec.bevel(0.0007, 1)


def flats(y0, y1, half, z_bottom, well, mat="steel_blued", z_top=-0.006):
    """Square lower half of a receiver, bedded into the stock."""
    s = plate([(y0, z_top), (y1, z_top), (y1, z_bottom), (y0, z_bottom)], half, mat).bevel(0.001, 1)
    return s.cut(box(0, (well[0] + well[1]) / 2, (z_bottom + z_top) / 2, well[2], well[1] - well[0], 0.06, "bore"))


def handle(root_y, reach=0.044, drop=0.039, back=0.005, r=0.0050, start=0.006, mat="steel_bare", knob_r=0.0096, knob_kind="ball", knob_mat=None, lean=(0.42, -0.20, -0.86),
           end=0.82, knob_len=None):
    """Swept bolt handle with its knob. Returns (shape, centre of the knob)."""
    k, d, b = reach, drop, back
    path = spline3([(start, root_y, -0.0015), (k * 0.45, root_y, -d * 0.14), (k * 0.68, root_y - b * 0.1, -d * 0.36), (k * 0.875, root_y - b * 0.5, -d * 0.705), (k, root_y - b, -d)], 14)
    sc = np.interp(np.linspace(0, 1, 14), [0, 0.3, 0.75, 1.0], [1.25, 1.08, 0.9, end])
    shank = sweep(path, circle(r, 12), mat, scale=list(sc))
    kn = aim_y_to(knob(knob_r, knob_mat or mat, knob_kind, knob_len), (k - 0.0002, root_y - b + 0.0001, -d + 0.0005), lean)
    v = np.array(lean, float) / np.linalg.norm(lean)
    c = np.array([k, root_y - b, -d]) + v * knob_r
    return shank.join(kn), c


def bolt_body(y0, y1, r, mat="steel_bare", claw=True, flutes=0, seg=28, root=(-0.034, -0.012), claw_mat=None):
    """Cylinder with optional spiral-free flutes, extractor claw and the collar that carries the handle."""
    b = lathe([(y0, 0), (y0, r), (y1 - 0.001, r), (y1, r - 0.0006), (y1, 0)], seg, mat)
    for i in range(flutes):
        b.cut(tube(y0 + 0.030, y1 - 0.026, 0.0021, seg=10, mat="grime").rot("Y", 0).move(0, 0, r + 0.0006).rot("Y", 360 / flutes * i + 20))
    out = [b]
    if claw:
        out.append(plate([(y0 + 0.056, r - 0.0018), (y1 - 0.008, r - 0.0018), (y1 - 0.008, r + 0.0008, 0.001), (y0 + 0.058, r + 0.0008, 0.001)], 0.0036, claw_mat or mat)
                   .bevel(0.0004, 1).rot("Y", 62))
    out.append(lathe([(root[0], 0), (root[0], r + 0.0013), (root[0] + 0.0015, r + 0.0023), (root[1] - 0.0015, r + 0.0023), (root[1], r + 0.0013), (root[1], 0)], seg, mat))
    return out[0].join(*out[1:])


def shroud(y, length=0.036, r=0.0128, mat="steel_blued", tail=True, wing=-52, tail_mat="steel_bare"):
    """Bolt sleeve behind the action with cocking piece and wing safety; y is its front face."""
    L = length
    s = lathe([(y - L, 0), (y - L, r * 0.53), (y - L + 0.002, r * 0.64), (y - L * 0.56, r * 0.86), (y - L * 0.28, r), (y - 0.001, r), (y, r * 0.94), (y, 0)], 28, mat)
    out = [s]
    if tail:
        out.append(lathe([(y - L - 0.016, 0), (y - L - 0.016, r * 0.375), (y - L - 0.0145, r * 0.45), (y - L - 0.006, r * 0.45), (y - L - 0.005, r * 0.39), (y - L + 0.006, r * 0.39), (y - L + 0.006, 0)],
                         22, tail_mat))
    if wing is not None:
        f = plate([(y - L * 0.80, 0.006), (y - L * 0.40, 0.008), (y - L * 0.33, r + 0.0067, 0.003), (y - L * 0.52, r + 0.0107, 0.004), (y - L * 0.77, r + 0.0067, 0.003)], 0.0028, mat)
        out.append(f.rot("Y", wing).bevel(0.0008, 2))
    return out[0].join(*out[1:])


def square_bridge(y, half, z_top, width, mat="steel_blued", z0=0.002):
    """Raised flat-topped bridge over the round receiver."""
    return plate([(-width / 2 - 0.0012, z0), (width / 2 + 0.0012, z0), (width / 2, z_top, 0.0022), (-width / 2, z_top, 0.0022)], half, mat, x=y, axis="Y").bevel(0.0008, 2)


def jewelled(part, mats=("steel_bare",), pitch=0.0046, r=0.0105, strength=0.55):
    """Engine-turned swirls on a polished bolt body."""
    def fn(s):
        a = np.arctan2(s.p[:, 2], s.p[:, 0]) * r
        row = np.floor(s.p[:, 1] / (pitch * 0.72))
        u = np.mod(s.p[:, 1] / (pitch * 0.72), 1.0) - 0.5
        v = np.mod(a / pitch + 0.5 * np.mod(row, 2), 1.0) - 0.5
        d = np.hypot(u * 0.72, v)
        swirl = 0.5 + 0.5 * np.sin(np.arctan2(v, u * 0.72) * 2 + d * 9)
        rim = np.clip(1 - np.abs(d - 0.44) / 0.07, 0, 1)
        on = np.hypot(s.p[:, 0], s.p[:, 2]) < r * 1.06
        if s.part is not None and part is not None:
            pass
        return ((rim * 0.9 + swirl * 0.32 * (d < 0.44)) * strength * on).astype(np.float32)
    return Mask(fn, mats, "#3b3a38", 0.42, None, -2e-5)


def matte_lines(z0, z1, half, y0, y1, pitch=0.0042, mats=("steel_blued",), side="top", color="#17181a"):
    """Cross grooves that kill glare on ribs and bridges."""
    def fn(s):
        return ((s.n[:, 2] > 0.8) & (np.abs(s.p[:, 0]) < half) & (s.p[:, 2] > z0) & (s.p[:, 2] < z1) & (s.p[:, 1] > y0) & (s.p[:, 1] < y1)
                & (np.mod(s.p[:, 1], pitch) < pitch * 0.36)).astype(np.float32)
    return Mask(fn, mats, color, 0.72, None, -0.00025)
