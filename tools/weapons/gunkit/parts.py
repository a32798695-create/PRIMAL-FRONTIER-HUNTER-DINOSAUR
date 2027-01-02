"""Gun parts shared by all weapons: barrels, sights, guards, screws, rails, magazines, ammunition."""
import math

import numpy as np

from .curves import Track1D, arc, fillet, spline2, spline3, superellipse
from .mesh import Shape, aim_y_to, box, circle, lathe, loft, plate, rounded_rect, sweep, tube


# ------------------------------------------------------------------------------------------------ barrels
def barrel(profile, bore=0.0042, seg=32, mat="steel_blued", crown=0.0012, depth=0.03, phase=None):
    """profile: (y, r) from breech to muzzle. Adds a recessed crown and a dark bore. seg=8 makes an octagonal barrel."""
    y1, r1 = profile[-1]
    pts = [(profile[0][0], 0.0)] + list(profile[:-1])
    rb = min(0.0012, r1 * 0.2)
    pts += [(y1 - rb, r1), (y1 - rb * 0.3, r1 - rb * 0.3), (y1, r1 - rb)]
    pts += [(y1, bore + crown * 2.2), (y1 - crown, bore + crown * 0.4), (y1 - crown * 1.4, bore), (y1 - depth, bore), (y1 - depth, 0.0)]
    mats = [mat] * (len(pts) - 1)
    mats[-1] = mats[-2] = "bore"
    ph = phase if phase is not None else (math.pi / seg if seg == 8 else 0.0)
    return lathe(pts, seg, mat, ph, mats)


def fluted_barrel(y0, y1, r, flutes=6, depth=0.0022, run_in=0.03, f0=None, f1=None, seg_per=8, mat="steel_blued", taper=1.0):
    """Barrel section with longitudinal flutes between f0 and f1 that fade out softly at both ends."""
    f0 = y0 + 0.05 if f0 is None else f0
    f1 = y1 - 0.06 if f1 is None else f1
    n = flutes * seg_per
    ys = [y0, f0]
    ys += list(np.linspace(f0, f0 + run_in, 6)[1:])
    ys += list(np.linspace(f1 - run_in, f1, 6))
    ys += [y1]
    rings = []
    for y in ys:
        k = np.clip(min((y - f0) / run_in, (f1 - y) / run_in), 0, 1)
        k = math.sin(k * math.pi / 2)
        rr = r * (1.0 + (taper - 1.0) * (y - y0) / (y1 - y0))
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            w = 0.5 + 0.5 * math.cos(a * flutes)
            groove = max(0.0, (w - 0.45) / 0.55) ** 0.6
            q = rr - depth * k * groove
            ring.append((q * math.cos(a), y, q * math.sin(a)))
        rings.append(ring)
    return loft(rings, mat)


def muzzle_brake(y0, r, length=0.055, slots=3, bore=0.006, mat="steel_blued", slot_w=0.0055, seg=32, angled=True):
    """Cylinder brake with side ports."""
    b = lathe([(y0, 0), (y0, r - 0.0012), (y0 + 0.0012, r), (y0 + length - 0.0015, r), (y0 + length, r - 0.0015),
               (y0 + length, bore), (y0 + length - 0.02, bore), (y0 + length - 0.02, 0)], seg, mat)
    step = (length - 0.018) / slots
    for i in range(slots):
        y = y0 + 0.011 + step * (i + 0.35)
        c = box(0, y, 0, r * 3, slot_w, r * 1.15, mat)
        if angled:
            c.rot("Z", 0)
        b.cut(c)
    return b


# ------------------------------------------------------------------------------------------------ small hardware
def screw(pos, direction, r=0.0035, head=0.0012, kind="slot", mat="steel_blued", angle=20.0, seg=14):
    """Screw head whose axis points along direction. kind: slot, hex, torx, plain, pin."""
    if kind == "pin":
        s = lathe([(-0.002, 0), (-0.002, r), (head * 0.4, r), (head * 0.7, r * 0.75), (head * 0.7, 0)], seg, mat)
    elif kind == "hex":
        s = lathe([(-0.002, 0), (-0.002, r), (head * 1.6, r), (head * 2.0, r * 0.88), (head * 2.0, r * 0.58),
                   (head * 0.5, r * 0.5), (head * 0.5, 0)], 12, mat, mats=[mat] * 4 + ["grime", "grime"])
    else:
        s = lathe([(-0.002, 0), (-0.002, r), (head * 0.35, r), (head * 0.8, r * 0.8), (head, r * 0.35), (head, 0)], seg, mat)
        if kind == "slot":
            s.cut(box(0, head, 0, r * 2.4, head * 1.5, r * 0.26, "grime"))
    s.rot("Y", angle)
    return aim_y_to(s, pos, direction)


def swivel(y, z, side=0.0, w=0.022, drop=0.016, mat="steel_blued", t=0.0016):
    """Sling loop hanging from a stud below the stock."""
    stud = lathe([(0, 0), (0, 0.0045), (0.003, 0.0045), (0.005, 0.003), (0.011, 0.003), (0.0125, 0.0018), (0.0125, 0)], 14, mat)
    stud.rot("X", -90).move(side, y, z + 0.002)
    path = [(-w / 2, 0, 0), (-w / 2, 0, -drop * 0.7), (-w / 2 + 0.003, 0, -drop), (w / 2 - 0.003, 0, -drop), (w / 2, 0, -drop * 0.7),
            (w / 2, 0, 0)]
    loop = sweep(np.array(path) + [side, y, z - 0.006], circle(t, 8), mat)
    bar = tube(-w / 2, w / 2, t, mat=mat, seg=8).rot("Z", -90).move(side, y, z - 0.006)
    return stud.join(loop, bar)


def trigger(y=0.0, z=-0.018, length=0.030, w=0.0045, mat="steel_blued", curve=0.007):
    """Curved trigger blade. Pivot for the pull is (0, y, z)."""
    front, back = [], []
    for i in range(9):
        t = i / 8
        zz = z - length * t
        yy = y + 0.006 - curve * math.sin(t * math.pi * 0.72) * 1.25 + 0.004 * t * t
        th = 0.0042 * (1 - 0.45 * t)
        front.append((yy + th, zz))
        back.append((yy - th, zz))
    poly = front + back[::-1]
    return plate([(p[0], p[1]) for p in poly], w / 2, mat).bevel(0.0009, 2, 35)


def trigger_guard(y_front=0.040, y_rear=-0.040, z_top=-0.046, drop=0.036, w=0.012, t=0.0026, mat="steel_blued", tang=0.05,
                  front_tang=0.0, belly=0.0):
    """Guard bow as a flat strap. belly shifts the lowest point to the front (+) or rear (-)."""
    c = (y_front + y_rear) / 2 + belly
    pts = []
    if front_tang > 0:
        pts += [(y_front + front_tang, z_top), (y_front + 0.008, z_top)]
    else:
        pts += [(y_front + 0.001, z_top + 0.004)]
    pts += [(y_front - 0.001, z_top - drop * 0.30), (y_front - 0.008, z_top - drop * 0.80), (c + 0.006, z_top - drop),
            (c - 0.012, z_top - drop * 0.98), (y_rear + 0.010, z_top - drop * 0.68), (y_rear, z_top - drop * 0.22),
            (y_rear - 0.008, z_top - 0.001), (y_rear - 0.008 - tang, z_top + tang * 0.10)]
    path = spline3([(0, p[0], p[1]) for p in pts], 26)
    widths = Track1D([(0, 1.0), (0.25, 0.92), (0.5, 0.82), (0.75, 0.9), (1.0, 1.0)])
    rings = []
    tan = np.gradient(path, axis=0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    for i, p in enumerate(path):
        nrm = np.array([0, -tan[i][2], tan[i][1]])
        k = float(widths(i / (len(path) - 1)))
        ring = []
        for u, v in rounded_rect(w * k, t, t * 0.42, 1):
            ring.append(p + np.array([u, 0, 0]) + nrm * v)
        rings.append(ring)
    return loft(rings, mat)


def knob(r=0.0085, mat="steel_blued", kind="ball", length=None):
    """Bolt handle knob along +Y from the origin."""
    if kind == "ball":
        pts = [(0, 0), (0, r * 0.42)] + [(r * (1.02 - math.cos(a)), r * math.sin(a)) for a in np.linspace(0.55, math.pi - 0.35, 9)]
        pts += [(r * 1.97, 0)]
        return lathe(pts, 20, mat)
    length = length or r * 3.4
    pts = [(0, 0), (0, r * 0.5), (r * 0.3, r * 0.82), (length * 0.35, r), (length * 0.8, r * 1.06), (length * 0.95, r * 0.9),
           (length, r * 0.6), (length, 0)]
    return lathe(pts, 20, mat)


def rail(y0, y1, z, mat="steel_park", w=0.0212, slots=True, base_h=0.0035):
    """Accessory rail with cross slots; z is the underside."""
    prof = [(-w * 0.36, 0), (w * 0.36, 0), (w * 0.36, base_h * 0.6), (w * 0.5, base_h * 0.6 + 0.0022), (w * 0.5, base_h * 0.6 + 0.0036),
            (w * 0.38, base_h * 0.6 + 0.0058), (-w * 0.38, base_h * 0.6 + 0.0058), (-w * 0.5, base_h * 0.6 + 0.0036),
            (-w * 0.5, base_h * 0.6 + 0.0022), (-w * 0.36, base_h * 0.6)]
    low = base_h * 0.6 + 0.0026

    def piece(a, b, top):
        ring = [(x, min(h, top)) for x, h in prof]
        return loft([[(x, a, z + h) for x, h in ring], [(x, b, z + h) for x, h in ring]], mat)
    if not slots:
        return piece(y0, y1, 1.0)
    pitch, gap = 0.0100, 0.0052
    n = int((y1 - y0 + gap) / pitch)
    parts = [piece(y0, y1, low)]
    start = y0 + ((y1 - y0) - (n * pitch - gap)) / 2
    for i in range(n):
        a = start + i * pitch
        parts.append(piece(a, a + pitch - gap, 1.0))
    return parts[0].join(*parts[1:])


def front_blade(y, z_base, height, w=0.0018, length=0.012, base_len=0.022, base_w=0.011, mat="steel_blued", bead=None, r_barrel=0.008):
    """Ramp front sight on a saddle; returns shape and the height of its tip."""
    ramp = plate([(y - base_len / 2, z_base - 0.003), (y + base_len / 2, z_base - 0.003), (y + base_len / 2 - 0.002, z_base + height * 0.42, 0.002),
                  (y - base_len / 2 + 0.005, z_base + height * 0.42, 0.003)], base_w / 2, mat).bevel(0.0008, 2)
    blade = plate([(y - length / 2, z_base), (y + length / 2, z_base), (y + length / 2 - 0.002, z_base + height, 0.001),
                   (y - length / 2 + 0.002, z_base + height, 0.0006)], w / 2, mat).bevel(0.0002, 1)
    out = ramp.join(blade)
    if bead:
        b = lathe([(0, 0), (0, w * 0.75), (0.0012, w * 0.75), (0.002, w * 0.4), (0.002, 0)], 10, bead).rot("Z", 180)
        b.move(0, y - length / 2 + 0.0022, z_base + height - w * 0.75)
        out.join(b)
    return out


def notch_leaf(y, z_base, height, width=0.017, t=0.0022, notch=0.0022, mat="steel_blued", shape="U", fold=0.0):
    """Rear sight leaf standing across the barrel with a U or V notch in its top edge. Notch bottom is height-notch*1.3."""
    hw = width / 2
    top = z_base + height
    d = notch * 1.35
    pts = [(-hw, z_base), (hw, z_base), (hw, top - 0.003, 0.002), (hw - 0.002, top, 0.0015)]
    if shape == "V":
        pts += [(hw * 0.55, top), (0, top - d * 1.3), (-hw * 0.55, top)]
    else:
        pts += [(notch / 2 + 0.0004, top, 0.0003), (notch / 2, top - d, notch * 0.48, 4), (-notch / 2, top - d, notch * 0.48, 4),
                (-notch / 2 - 0.0004, top, 0.0003)]
    pts += [(-hw + 0.002, top, 0.0015), (-hw, top - 0.003, 0.002)]
    s = plate(pts, t / 2, mat, x=y, axis="Y").bevel(0.00025, 1)
    if fold:
        s.rot("X", fold, (0, y, z_base))
    return s


# ------------------------------------------------------------------------------------------------ magazines and ammunition
def box_magazine(y0, y1, z_top, depth, w=0.022, mat="steel_park", lean=0.0, ribs=3, floor=True, curve=0.0, floor_mat=None):
    """Detachable box magazine hanging below z_top. lean shifts the lower end forward; curve bends it."""
    n = 8
    rings = []
    for i in range(n + 1):
        t = i / n
        z = z_top - depth * t
        dy = lean * t + curve * t * t
        ring = []
        for u, v in rounded_rect(w, y1 - y0, 0.0035, 3):
            ring.append((u, (y0 + y1) / 2 + v + dy, z))
        rings.append(ring)
    body = loft(rings, mat)
    shapes = []
    for k in range(ribs):
        yy = y0 + (y1 - y0) * (k + 1) / (ribs + 1)
        for side in (-1, 1):
            path = []
            for i in range(7):
                t = 0.12 + 0.76 * i / 6
                path.append((side * w * 0.5, yy + lean * t + curve * t * t, z_top - depth * t))
            shapes.append(sweep(path, [(0.0016, 0.0), (0.0008, 0.0009), (-0.0008, 0.0009), (-0.0016, 0), (0, -0.001)], mat,
                                up=(side, 0, 0)))
    if floor:
        dy = lean + curve
        fl = []
        for dz, g in ((0.0, 0.0), (-0.001, 0.0012), (-0.0055, 0.0012), (-0.0068, 0.0)):
            fl.append([(u, (y0 + y1) / 2 + v + dy, z_top - depth + dz + 0.0005)
                       for u, v in rounded_rect(w + 2 * g, (y1 - y0) + 2 * g + 0.002, 0.004, 3)])
        shapes.append(loft(fl, floor_mat or mat))
    return body.join(*shapes)


def cartridge(case_len=0.051, case_r=0.0059, neck_r=0.0039, bullet_len=0.022, shoulder=0.76, rim=True, mat="brass", tip="copper", seg=16):
    """Bottleneck rifle round along +Y, base at the origin."""
    cl, r = case_len, case_r
    pts = [(0, 0), (0, r * 0.55), (0.0003, r * 0.55), (0.0003, r), (0.0011, r), (0.0015, r * 0.82), (0.0026, r * 0.82), (0.0034, r * 0.985),
           (cl * shoulder, r * 0.94), (cl * shoulder + (r - neck_r) * 1.5, neck_r), (cl, neck_r)]
    mats = [mat] * (len(pts) - 1)
    b = [(cl, neck_r * 0.93)]
    for i in range(1, 7):
        t = i / 6
        b.append((cl + bullet_len * t, neck_r * 0.93 * math.sqrt(max(0.0, 1 - t ** 2.1))))
    b[-1] = (cl + bullet_len, 0.0)
    pts += b
    mats += [tip] * len(b)
    return lathe(pts, seg, mat, mats=mats[:len(pts) - 1])


def shotshell(length=0.066, r=0.0101, mat="shell_red", brass="brass", seg=18):
    """Shotgun shell along +Y, base at the origin."""
    h = 0.016
    pts = [(0, 0), (0, r * 0.3), (-0.0002, r * 0.3), (-0.0002, r * 1.08), (0.0014, r * 1.08), (0.0018, r * 1.0), (h, r * 1.0), (h + 0.0004, r * 0.97),
           (length - 0.004, r * 0.97), (length - 0.001, r * 0.86), (length - 0.0025, r * 0.5), (length - 0.0035, 0)]
    mats = [brass] * 6 + [mat] * 5
    return lathe(pts, seg, mat, mats=mats)


def dart(length=0.085, r=0.0058, seg=14):
    """Tranquiliser dart along +Y: fluffy tail, clear barrel with fluid, collar, needle."""
    body = lathe([(0.022, 0), (0.022, r * 0.8), (0.024, r), (0.030, r), (0.031, r * 0.92), (0.058, r * 0.92), (0.059, r), (0.064, r), (0.068, r * 0.45),
                  (0.071, 0.0011), (length - 0.002, 0.0009), (length, 0)], seg, "steel_bare",
                 mats=["steel_bare", "steel_bare", "steel_bare", "fluid", "fluid", "fluid", "steel_bare", "steel_bare", "steel_bare", "steel_bare",
                       "steel_bare"])
    tail = lathe([(0.0, 0), (-0.001, r * 1.25), (0.006, r * 1.35), (0.016, r * 0.95), (0.023, r * 0.6), (0.023, 0)], seg, "tuft")
    return body.join(tail)


def strap(path, w=0.028, t=0.0028, mat="leather", up=(0, 0, 1), twist=None):
    """Flat band (sling, wrap) along a 3D path."""
    return sweep(path, rounded_rect(w, t, t * 0.4, 1), mat, up=up, twist=twist)


def sling(y_front, z_front, y_rear, z_rear, sag=0.06, side=0.0, w=0.026, mat="leather", n=36):
    """Loose sling hanging between two swivels."""
    pts = []
    for i in range(7):
        t = i / 6
        y = y_front + (y_rear - y_front) * t
        z = z_front + (z_rear - z_front) * t - sag * 4 * t * (1 - t) * (1.0 + 0.18 * (t - 0.5))
        pts.append((side + 0.004 * math.sin(t * 7.0), y, z))
    p = spline3(pts, n)
    return strap(p, w=w, mat=mat, up=(1, 0, 0), twist=[0.5 * math.pi] * n)
