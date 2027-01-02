"""Telescopic and reflex sights."""
import math

import numpy as np

from .mesh import Shape, box, circle, lathe, loft, plate, rounded_rect, sweep, tube
from .parts import screw


def _ribbed(y0, y1, r, ribs, depth, mat, seg=None):
    """Ring with lengthwise ribs, like a power ring or turret cap."""
    n = ribs * 4
    rings = []
    for y, k in ((y0, 0.0), (y0 + 0.0012, 1.0), (y1 - 0.0012, 1.0), (y1, 0.0)):
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            q = r - (1 - k) * 0.0012 - (depth if (i % 4) in (0, 3) else 0.0) * (1 if k > 0 else 0.5)
            ring.append((q * math.cos(a), y, q * math.sin(a)))
        rings.append(ring)
    return loft(rings, mat)


def turret(r=0.0125, h=0.017, mat="anodised", cap=True, ribs=18):
    """Adjustment turret along +Y from the tube axis surface."""
    base = lathe([(-0.004, 0), (-0.004, r * 1.08), (0.0035, r * 1.08), (0.0042, r * 0.96), (0.0042, 0)], 24, mat)
    top = _ribbed(0.0046, h, r, ribs, 0.0007, mat)
    lid = lathe([(h - 0.0002, 0), (h - 0.0002, r * 0.84), (h + 0.0006, r * 0.78), (h + 0.0006, 0)], 20, mat)
    return base.join(top, lid)


def scope(y_rear, length, z, tube_r=0.0127, obj_r=0.022, oc_r=0.0195, mat="anodised", obj_len=0.075, oc_len=0.055, turret_y=None, shade=0.0,
          ring_y=None, trim=None, side_focus=False, turret_h=0.017, turret_r=0.0125, lens_mat="lens", seg=40, ring_mat=None, ring_z=None,
          ribs=16):
    """Complete telescopic sight with its tube axis at height z. Returns (shape, lens_shape)."""
    y0, y1 = y_rear, y_rear + length
    t = tube_r
    ty = turret_y if turret_y is not None else y0 + length * 0.48
    o = obj_r
    # ocular bell, tube, objective bell: outside, then the recess behind each rim
    pts = [(y0 + 0.007, 0), (y0 + 0.007, oc_r - 0.0030), (y0 + 0.0008, oc_r - 0.0022), (y0, oc_r - 0.0014), (y0 + 0.0006, oc_r - 0.0004),
           (y0 + 0.0018, oc_r), (y0 + oc_len * 0.30, oc_r), (y0 + oc_len * 0.32, oc_r - 0.0007), (y0 + oc_len * 0.36, oc_r - 0.0007),
           (y0 + oc_len * 0.38, oc_r), (y0 + oc_len * 0.66, oc_r * 0.985), (y0 + oc_len * 0.93, t * 1.16), (y0 + oc_len, t * 1.16),
           (y0 + oc_len + 0.001, t), (y1 - obj_len - shade, t), (y1 - obj_len * 0.97 - shade, t * 1.02), (y1 - obj_len * 0.52 - shade, o * 0.95),
           (y1 - obj_len * 0.46 - shade, o), (y1 - 0.012 - shade, o), (y1 - 0.011 - shade, o + 0.0006), (y1 - 0.0016, o + 0.0006), (y1, o - 0.0010),
           (y1 - 0.0006, o - 0.0026), (y1 - 0.009 - shade * 0.9, o - 0.0032), (y1 - 0.009 - shade * 0.9, 0)]
    body = lathe(pts, seg, mat)
    lens_r = lathe([(y0 + 0.0074, 0), (y0 + 0.0066, (oc_r - 0.003) * 0.5), (y0 + 0.0052, oc_r - 0.0031), (y0 + 0.009, oc_r - 0.0031), (y0 + 0.009, 0)], 28,
                   lens_mat)
    yl = y1 - 0.0085 - shade * 0.9
    lens_f = lathe([(yl - 0.003, 0), (yl - 0.003, o - 0.0033), (yl, o - 0.0033), (yl + 0.0018, (o - 0.003) * 0.55), (yl + 0.0024, 0)], 32, lens_mat)
    lens = lens_r.join(lens_f)
    extra = [_ribbed(y0 + oc_len * 1.06, y0 + oc_len * 1.06 + 0.012, t * 1.24, ribs, 0.0008, mat)]
    extra.append(lathe([(ty - 0.018, 0), (ty - 0.018, t), (ty - 0.0155, t * 1.2), (ty + 0.0155, t * 1.2), (ty + 0.018, t), (ty + 0.018, 0)], seg, mat))
    up = turret(turret_r, turret_h, mat).rot("X", 90).move(0, ty, t * 1.05)
    side = turret(turret_r * 0.95, turret_h * 0.9, mat).rot("Z", -90).move(t * 1.05, ty, 0)
    extra += [up, side]
    if side_focus:
        extra.append(turret(turret_r * 1.2, turret_h * 0.7, mat).rot("Z", 90).move(-t * 1.05, ty, 0))
    if trim:
        extra.append(lathe([(y1 - 0.0135 - shade, 0), (y1 - 0.0135 - shade, o + 0.0004), (y1 - 0.0120 - shade, o + 0.0004), (y1 - 0.0120 - shade, 0)],
                           seg, trim))
        extra.append(lathe([(y0 + oc_len * 0.325, 0), (y0 + oc_len * 0.325, oc_r - 0.0002), (y0 + oc_len * 0.355, oc_r - 0.0002),
                            (y0 + oc_len * 0.355, 0)], seg, trim))
    body.join(*extra).move(0, 0, z)
    lens.move(0, 0, z)
    for ry in (ring_y or []):
        body.join(scope_ring(ry, z, t, ring_z if ring_z is not None else z - 0.03, ring_mat or mat))
    return body, lens


def scope_ring(y, z, r, z_base, mat="steel_blued", width=0.011, wall=0.0032, screws=True):
    """Two-piece ring around the tube with a foot down to z_base."""
    ro = r + wall
    ring = lathe([(y - width / 2, r * 0.97), (y - width / 2, ro - 0.0008), (y - width / 2 + 0.0008, ro), (y + width / 2 - 0.0008, ro),
                  (y + width / 2, ro - 0.0008), (y + width / 2, r * 0.97), (y - width / 2, r * 0.97)], 36, mat)
    ring.move(0, 0, z)
    foot = plate([(-0.0105, z_base), (0.0105, z_base), (0.0105, z_base + 0.005, 0.001), (0.0072, z - r * 0.72, 0.003), (-0.0072, z - r * 0.72, 0.003),
                  (-0.0105, z_base + 0.005, 0.001)], width / 2, mat, x=y, axis="Y").bevel(0.0006, 1)
    parts = [foot]
    for s in (-1, 1):
        ear = box(s * (ro + 0.0018), y, z, 0.0065, width * 0.94, 0.0095, mat).bevel(0.0008, 1)
        parts.append(ear)
        if screws:
            parts.append(screw((s * (ro + 0.0022), y, z + 0.0047), (0, 0, 1), 0.0019, 0.0011, "hex", mat, seg=10))
    return ring.join(*parts)


def reflex(y, z_base, w=0.030, h=0.030, length=0.034, mat="anodised"):
    """Open reflex sight: base with emitter and a window frame. Returns (shape, glass, window_centre_z)."""
    base = plate([(y - length / 2, z_base), (y + length / 2, z_base), (y + length / 2, z_base + 0.008, 0.002), (y + 0.004, z_base + 0.010, 0.002),
                  (y - length / 2 + 0.002, z_base + 0.008, 0.002), (y - length / 2, z_base + 0.006, 0.001)], w / 2, mat).bevel(0.0009, 2)
    fy = y + length / 2 - 0.006
    zc = z_base + 0.007 + h / 2
    outer = [(x, zz) for x, zz in rounded_rect(w, h, 0.006, 4)]
    inner = [(x, zz) for x, zz in rounded_rect(w - 0.005, h - 0.006, 0.0045, 4)]
    frame = plate(outer, 0.0045, mat, x=fy, axis="Y").move(0, 0, zc)
    frame.cut(plate(inner, 0.02, mat, x=fy, axis="Y").move(0, 0, zc)).bevel(0.0007, 2)
    wings = []
    for s in (-1, 1):
        wings.append(plate([(y - length * 0.1, z_base + 0.006), (fy + 0.003, z_base + 0.006), (fy + 0.003, zc + h * 0.28, 0.003), (fy - 0.006, zc + h * 0.28, 0.006)],
                           0.0014, mat, x=s * (w / 2 - 0.0014)).bevel(0.0005, 1))
    knob = _ribbed(0, 0.006, 0.0055, 10, 0.0006, mat).rot("Z", -90).move(w / 2, y - 0.006, z_base + 0.005)
    em = box(0, y - length * 0.28, z_base + 0.0105, 0.009, 0.007, 0.004, "glow_red").bevel(0.0008, 1)
    glass = plate(inner, 0.0008, "reflex_glass", x=fy, axis="Y").move(0, 0, zc)
    return base.join(frame, knob, em, *wings), glass, zc
