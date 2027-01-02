"""Compact Shotgun: a short pump gun with a ribbed fore-end, ghost-ring sights and four spare shells on the receiver."""
import math

import numpy as np

from gunkit import actions
from gunkit.gun import Gun
from gunkit.mesh import aim_y_to, box, circle, lathe, plate, sweep, tube
from gunkit.optics import _ribbed
from gunkit.paint import Lettering, Mask
from gunkit.parts import barrel, screw, shotshell, swivel, trigger, trigger_guard
from gunkit.stocks import StockForm, butt_cut, pad

SIGHT_Z = 0.0350
TUBE_Z = -0.0292
TRAVEL = 0.082


def stock_form():
    return StockForm(
        top=[(-0.345, -0.0430), (-0.28, -0.0395), (-0.20, -0.0360), (-0.152, -0.0365), (-0.122, -0.0320), (-0.095, -0.0200), (-0.070, -0.0060),
             (-0.052, 0.0050), (-0.036, 0.0105)],
        bottom=[(-0.345, -0.1690), (-0.30, -0.1530), (-0.22, -0.1230), (-0.185, -0.1105), (-0.168, -0.1085), (-0.154, -0.1165), (-0.140, -0.1240),
                (-0.122, -0.1225), (-0.108, -0.1115), (-0.090, -0.0850), (-0.070, -0.0610), (-0.052, -0.0465), (-0.036, -0.0430)],
        width=[(-0.345, 0.0410), (-0.22, 0.0370), (-0.165, 0.0320), (-0.13, 0.0335), (-0.10, 0.0320), (-0.07, 0.0300), (-0.036, 0.0315)],
        mid=[(-0.345, 0.55), (-0.15, 0.55), (-0.036, 0.60)],
        n_top=[(-0.345, 2.6), (-0.12, 2.4), (-0.036, 3.4)],
        n_bot=[(-0.345, 2.6), (-0.14, 2.3), (-0.09, 2.4), (-0.036, 5.0)])


def animate(g):
    actions.common(g, weight=1.1)
    actions.fire(g, 0.19)
    c = g.clip("action", 0.72)
    back = (0, -TRAVEL, 0)
    c.part(["Pump", "Bolt"], 0.0).part(["Pump", "Bolt"], 0.05).part(["Pump", "Bolt"], 0.20, back, ease="slam")
    c.part(["Pump", "Bolt"], 0.255, back).part(["Pump", "Bolt"], 0.415, ease="slam")
    c.cue(0.06, "action").cue(0.19, "eject").cue(0.37, "close")
    c.kick(0.20, (0, -0.006, 0.001), (1.3, -0.5, 0.8), 7, 11).kick(0.415, (0, 0.007, 0), (-1.5, 0.4, -0.6), 7, 11)
    c.body(0.0).body(0.13, (-0.002, -0.006, -0.004), (2.2, 2.0, 3.0)).body(0.26, (-0.003, -0.012, -0.006), (3.4, 2.6, 4.2))
    c.body(0.42, (0, 0.004, -0.004), (0.4, 1.0, 1.2)).body(0.56, (0, 0.001, 0.001), (-0.3, -0.4, 0)).body(0.72)

    tilt = ((-0.060, -0.020, 0.050), (13, 74, 22))   # pitch, roll, yaw
    c = g.clip("reload_start", 0.42)
    c.body(0.0).body(0.20, (-0.022, -0.008, 0.016), (6, 24, 9)).body(0.42, *tilt)
    c.hand("L", 0.0, "forend").hand("L", 0.10, "forend").hand("L", 0.42, "fetch", arc=(-0.03, -0.02, -0.03))
    c.part("Shell", 0.0, (-0.10, -0.03, -0.16), (0, 0, 20))

    c = g.clip("reload_round", 0.60)
    c.body(0.0, *tilt).body(0.24, (-0.059, -0.018, 0.053), (14, 76, 22)).body(0.36, (-0.059, -0.011, 0.050), (12, 73, 21)).body(0.60, *tilt)
    c.kick(0.36, (0, 0.003, 0.002), (-1.2, 0.3, 0.8), 9, 13)
    c.show("Shell", 0.0, True).show("Shell", 0.375, False)
    c.part("Shell", 0.0, (-0.10, -0.03, -0.16), (0, 0, 20)).part("Shell", 0.20, (-0.004, -0.030, -0.026), (16, 0, 0), "io")
    c.part("Shell", 0.25, (0, -0.018, -0.010), (7, 0, 0)).part("Shell", 0.37, (0, 0.050, 0.0), ease="in")
    c.hand("L", 0.0, "shell").hand("L", 0.35, "shell").hand("L", 0.40, "port", ease="lin").hand("L", 0.60, "fetch", arc=(-0.02, -0.01, -0.02))
    c.cue(0.355, "insert")

    c = g.clip("reload_end", 0.46)
    c.body(0.0, *tilt).body(0.24, (-0.014, -0.004, 0.008), (4, 16, 5)).body(0.40, (0, 0.002, -0.001), (-0.7, -0.8, -1.0)).body(0.46)
    c.hand("L", 0.0, "fetch").hand("L", 0.34, "forend", arc=(-0.03, 0.0, -0.02))
    c.kick(0.34, (0, 0.002, 0.001), (-0.5, 0, 0), 9, 13)


def build():
    g = Gun("compact_shotgun")
    form = stock_form()
    body = StockForm(top=[(-0.040, 0.0135), (-0.026, 0.0185), (-0.012, 0.0198), (0.165, 0.0198)], bottom=[(-0.040, -0.0445), (0.165, -0.0445)],
                     width=0.0335, mid=0.56, n_top=3.0, n_bot=9.0)

    # --- furniture
    stock = form.mesh(-0.345, -0.036, "polymer", tol=0.0005)
    butt_cut(stock, -0.345, -0.106, slope=0.08, curve=0.004)
    butt = pad(form, -0.345, 0.018, "rubber", grow=0.0006, bulge=0.002, grooves=4)
    butt_cut(butt, -0.345, -0.106, slope=0.08, curve=0.004)

    # --- receiver
    rec = body.mesh(-0.040, 0.165, "steel_park", count=40, tol=0.0003)
    rec.cut(tube(-0.020, 0.158, 0.0128, seg=24, mat="steel_bare"))
    rec.cut(box(0.0170, 0.094, 0.0055, 0.016, 0.080, 0.0215, "steel_park"))
    rec.cut(box(0, 0.088, -0.046, 0.0225, 0.090, 0.034, "bore"))
    rec.bevel(0.0009, 2)
    lifter = plate([(0.046, -0.0375), (0.130, -0.0340), (0.130, -0.0320), (0.046, -0.0355)], 0.0098, "steel_bare").bevel(0.0004, 1)
    rib = plate([(-0.004, 0.0190), (0.160, 0.0190), (0.160, 0.0212, 0.0006), (-0.004, 0.0212, 0.0006)], 0.0042, "steel_park").bevel(0.0004, 1)

    bar = barrel([(0.160, 0.0150), (0.178, 0.0150), (0.181, 0.0138), (0.200, 0.0126), (0.495, 0.0113), (0.506, 0.0113)], bore=0.0093, seg=26,
                 mat="steel_park")
    mag = tube(0.160, 0.402, 0.0124, seg=22, mat="steel_park").move(z=TUBE_Z)
    cap = _ribbed(0.402, 0.424, 0.0142, 22, 0.0009, "steel_park").move(z=TUBE_Z)
    nose = lathe([(0.423, 0.0140), (0.4265, 0.0120), (0.4280, 0.0060), (0.4280, 0)], 26, "steel_park").move(z=TUBE_Z)
    clamp = tube(0.379, 0.394, 0.0152, seg=26, mat="steel_park", chamfer=0.0008)
    clamp.join(tube(0.379, 0.394, 0.0148, seg=26, mat="steel_park", chamfer=0.0008).move(z=TUBE_Z),
               box(0, 0.3865, TUBE_Z / 2, 0.0150, 0.0140, 0.014, "steel_park").bevel(0.0008, 1))
    clamp.join(screw((0.0078, 0.3865, TUBE_Z / 2), (1, 0, 0), 0.0036, 0.0016, "hex", "steel_bare", 10))

    # --- sights: aperture between two ears, white-lined post
    base = plate([(-0.030, 0.0165), (0.006, 0.0190), (0.006, 0.0232, 0.002), (-0.004, 0.0255, 0.002), (-0.030, 0.0255, 0.002)], 0.0088, "anodised")
    base.bevel(0.0007, 2)
    ring_path = np.array([(0.0078 * math.cos(a), -0.016, SIGHT_Z + 0.0078 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]])
    aperture = sweep(ring_path, circle(0.0015, 8), "anodised", up=(0, 1, 0), closed=True)
    stem = box(0, -0.016, 0.0262, 0.0070, 0.0034, 0.0040, "anodised")
    ears = [plate([(-0.027, 0.0235), (-0.004, 0.0235), (-0.007, 0.0400, 0.004), (-0.022, 0.0430, 0.004)], 0.0011, "anodised", x=s * 0.0112).bevel(0.0005, 1)
            for s in (-1, 1)]
    ramp = plate([(0.452, 0.0095), (0.500, 0.0095), (0.500, 0.0185, 0.002), (0.492, 0.0215, 0.002), (0.480, 0.0205, 0.004)], 0.0050, "anodised").bevel(0.0008, 2)
    post = plate([(0.4860, 0.018), (0.4965, 0.018), (0.4950, SIGHT_Z - 0.003, 0.002), (0.4868, SIGHT_Z, 0.0004)], 0.0016, "anodised").bevel(0.0003, 1)
    dot = aim_y_to(lathe([(0, 0), (0, 0.0013), (0.0005, 0.0012), (0.0005, 0)], 12, "bone"), (0, 0.4866, SIGHT_Z - 0.0022), (0, -1, 0))
    wings = [plate([(0.481, 0.018), (0.499, 0.018), (0.498, 0.0345, 0.004), (0.486, 0.0355, 0.004)], 0.0009, "anodised").rot("Y", s * -9, (0, 0, 0.018))
             .move(x=s * 0.0052).bevel(0.0004, 1) for s in (-1, 1)]

    # --- trigger group
    bow = trigger_guard(0.037, -0.034, -0.0440, 0.0345, 0.0135, 0.0032, "anodised", tang=0.024)
    safety = screw((0.0168, -0.028, -0.0350), (1, 0, 0), 0.0044, 0.0024, "plain", "steel_bare", 0, seg=18)
    pins = [screw((s * 0.0167, y, z), (s, 0, 0), 0.0026, 0.0005, "plain", "steel_bare", 0) for s in (-1, 1) for y, z in ((0.018, -0.0345), (0.146, -0.0300))]

    # --- spare shells on the left side
    plate_l = plate([(0.008, -0.036, 0.003), (0.132, -0.036, 0.003), (0.132, 0.006, 0.003), (0.008, 0.006, 0.003)], 0.0012, "anodised", x=-0.0180).bevel(0.0004, 1)
    holder = box(-0.0245, 0.070, -0.0125, 0.0120, 0.1180, 0.0240, "polymer")
    shells = []
    for i in range(4):
        y = 0.0265 + i * 0.0290
        holder.cut(tube(-0.06, 0.06, 0.0104, seg=18, mat="polymer").rot("X", 90).move(-0.0285, y, -0.0125))
        s = shotshell(seg=14).rot("X", 90).rot("Z", 30 + 47 * i)   # brass up: +Y becomes +Z, so turn it over
        shells.append(s.rot("X", 180).move(-0.0285, y, 0.0235 - 0.0008 * (i % 2)))
    holder.bevel(0.0008, 1)
    tabs = [screw((-0.0190, y, 0.0015), (-1, 0, 0), 0.0030, 0.0010, "torx", "steel_bare", 15) for y in (0.0135, 0.1275)]

    g.part("Body", stock, butt, rec, lifter, rib, bar, mag, cap, nose, clamp, base, aperture, stem, *ears, ramp, post, dot, *wings, bow, safety, *pins, plate_l,
           holder, *shells, *tabs, swivel(-0.285, float(form.bottom(-0.285)) + 0.001, mat="steel_park"))
    g.part("Trigger", trigger(0.004, -0.031, 0.030, 0.0060, "steel_bare"), pivot=(0, 0.004, -0.031))

    # --- pump: ribbed sleeve, action bars; bolt moves with it
    prof = [(0.206, 0.0), (0.206, 0.0205), (0.2085, 0.0222)]
    for i in range(10):
        y = 0.2130 + i * 0.0122
        prof += [(y, 0.0222), (y + 0.0026, 0.0203), (y + 0.0062, 0.0222)]
    prof += [(0.3400, 0.0222), (0.3440, 0.0205), (0.3440, 0.0)]
    sleeve = lathe(prof, 26, "polymer").scale(1.03, 1, 1.0).move(z=TUBE_Z - 0.0012)
    sleeve.cut(tube(0.19, 0.36, 0.0146, seg=28, mat="polymer"), tube(0.19, 0.36, 0.0128, seg=24, mat="polymer").move(z=TUBE_Z))
    bars = [box(s * 0.0139, 0.158, TUBE_Z + 0.0040, 0.0022, 0.110, 0.0085, "steel_bare").bevel(0.0004, 1) for s in (-1, 1)]
    g.part("Pump", sleeve, *bars)
    bolt = lathe([(0.046, 0), (0.046, 0.0112), (0.048, 0.0122), (0.132, 0.0122), (0.134, 0.0112), (0.134, 0)], 26, "steel_bare")
    bolt.cut(box(0.0125, 0.112, 0.0050, 0.006, 0.050, 0.0050, "steel_bare"))
    claw = box(0.0108, 0.114, 0.0050, 0.0036, 0.044, 0.0040, "steel_satin").bevel(0.0005, 1)
    g.part("Bolt", bolt.bevel(0.0004, 1), claw)
    g.part("Shell", shotshell().move(0, 0.058, TUBE_Z), pivot=(0, 0.090, TUBE_Z), hidden=True, texel=0.9)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.507, 0))
    g.marker("Eject", (0.018, 0.094, 0.006), (1, -0.25, 0.35))
    g.marker("Sight", (0, -0.330, SIGHT_Z))
    g.hold("grip", "R", center=(0.001, -0.106, -0.070), axis=(-0.06, 0.55, 0.83), palm=(-0.95, 0.0, -0.28), radius=0.0190, pose="pose_trigger")
    g.hold("forend", "L", part="Pump", center=(0, 0.276, TUBE_Z + 0.001), axis=(-0.34, 0.94, 0.0), palm=(0.30, 0.0, 0.95), radius=0.0235, pose="pose_forend")
    g.hold("shell", "L", part="Shell", center=(0, 0.082, TUBE_Z), axis=(0.10, 0.35, 0.93), palm=(0.85, 0.50, 0.10), radius=0.0110, pose="pose_pinch")
    g.hold("port", "L", center=(0, 0.086, TUBE_Z - 0.010), axis=(0.10, 0.35, 0.93), palm=(0.85, 0.50, 0.10), radius=0.0110, pose="pose_pinch")
    g.hold("fetch", "L", center=(-0.10, 0.052, TUBE_Z - 0.160), axis=(0.10, 0.45, 0.88), palm=(0.85, 0.45, 0.10), radius=0.0110, pose="pose_pinch")

    # --- surface
    g.paint = {
        "polymer": {"color": "#2b2c2c", "rough": 0.60, "stipple": 0.55, "wear": 0.45},
        "steel_park": {"wear": 0.50, "rough": 0.52, "scratches": 0.6},
        "anodised": {"wear": 0.40},
        "damage": {"fine": 800, "deep": 100, "dents": 40},
    }
    g.features += [
        Lettering("KESTREL WORKS", (0.0480, -0.0235), 0.0046, "right", "sans", mats=("steel_park",), color="#b9b6ac", alpha=0.75, spacing=0.14),
        Lettering("K-12 COMPACT   12 GA  3 IN", (0.0480, -0.0300), 0.0029, "right", "sans", mats=("steel_park",), color="#a7a499", alpha=0.7, spacing=0.08),
        Lettering("KW 08815", (0.0060, -0.0395), 0.0030, "left", "mono", mats=("steel_park",), color="#a7a499", alpha=0.7),
        Mask(lambda s: ((np.hypot(s.p[:, 1] + 0.028, s.p[:, 2] + 0.035) < 0.0062) & (s.p[:, 0] > 0.0155)).astype(np.float32), ("steel_park",), "#9a1c14", 0.45, 0.0),
    ]
    # cross grooves on the sighting rib, against glare
    g.features.append(Mask(lambda s: ((s.n[:, 2] > 0.8) & (np.abs(s.p[:, 0]) < 0.0040) & (s.p[:, 2] > 0.0205) & (s.p[:, 2] < 0.022) & (s.p[:, 1] > 0.002)
                                      & (np.mod(s.p[:, 1], 0.0045) < 0.0016)).astype(np.float32), ("steel_park",), "#1d1d1c", 0.75, None, -0.0003))
    animate(g)
    g.view = {"hip": {"pos": (0.130, 0.270, -0.118), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 30.0}
    return g
