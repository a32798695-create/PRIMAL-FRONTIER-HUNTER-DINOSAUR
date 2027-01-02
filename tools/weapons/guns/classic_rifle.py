"""Classic Rifle: a brass-framed lever gun with an octagonal barrel, a full-length tube magazine, a big loop lever and a crescent butt plate."""
import math

import numpy as np

from gunkit import actions
from gunkit.curves import spline3
from gunkit.engraving import panel
from gunkit.gun import Gun
from gunkit.mesh import box, circle, lathe, plate, rounded_rect, sweep, tube
from gunkit.paint import Artwork, Lettering
from gunkit.parts import barrel, cartridge, front_blade, screw, trigger
from gunkit.stocks import StockForm, butt_cut, pad, sleeve

SIGHT_Z = 0.0272
TUBE_Z = -0.0205
PIVOT = (0, 0.040, -0.0430)
HAMMER = (0, -0.0400, -0.0200)
BOLT_TRAVEL = 0.066


def stock_form():
    return StockForm(
        top=[(-0.362, -0.0620), (-0.30, -0.0525), (-0.225, -0.0405), (-0.190, -0.0348), (-0.165, -0.0290), (-0.13, -0.0205), (-0.090, -0.0130), (-0.050, -0.0085)],
        bottom=[(-0.362, -0.1820), (-0.30, -0.1540), (-0.22, -0.1135), (-0.165, -0.0850), (-0.125, -0.0680), (-0.090, -0.0560), (-0.050, -0.0450)],
        width=[(-0.362, 0.0405), (-0.25, 0.0385), (-0.18, 0.0340), (-0.12, 0.0305), (-0.050, 0.0290)],
        mid=[(-0.362, 0.55), (-0.15, 0.52), (-0.050, 0.52)],
        n_top=[(-0.362, 2.3), (-0.15, 2.1), (-0.090, 2.4), (-0.050, 3.6)],
        n_bot=[(-0.362, 2.3), (-0.15, 2.1), (-0.090, 2.4), (-0.050, 3.6)])


def fore_form():
    return StockForm(top=[(0.126, 0.0045), (0.335, 0.0030)], bottom=[(0.126, -0.0360), (0.165, -0.0378), (0.23, -0.0382), (0.335, -0.0335)],
                     width=[(0.126, 0.0320), (0.16, 0.0365), (0.23, 0.0375), (0.335, 0.0325)], mid=0.62, n_top=3.6, n_bot=2.4)


def animate(g):
    actions.common(g, raise_len=0.50, weight=0.95)
    c = actions.fire(g, 0.18)
    c.part("Hammer", 0.0).part("Hammer", 0.020, rot=(-42, 0, 0), ease="in").part("Hammer", 0.18, rot=(-42, 0, 0))

    c = g.clip("action", 0.56)
    down, back = (57, 0, 0), (0, -BOLT_TRAVEL, 0)
    c.hand("R", 0.0, "grip").hand("R", 0.035, "lever").hand("R", 0.425, "lever").hand("R", 0.52, "grip")
    c.part("Lever", 0.0).part("Lever", 0.035).part("Lever", 0.195, rot=down, ease="io").part("Lever", 0.235, rot=down).part("Lever", 0.420, ease="slam")
    c.part("Bolt", 0.0).part("Bolt", 0.060).part("Bolt", 0.195, back, ease="io").part("Bolt", 0.240, back).part("Bolt", 0.405, ease="slam")
    c.part("Hammer", 0.0, rot=(-42, 0, 0)).part("Hammer", 0.065, rot=(-42, 0, 0)).part("Hammer", 0.165, rot=(24, 0, 0), ease="out")
    c.part("Hammer", 0.36, rot=(24, 0, 0)).part("Hammer", 0.44)
    c.cue(0.045, "action").cue(0.185, "eject").cue(0.375, "close")
    c.kick(0.195, (0, -0.003, 0), (1.0, -0.6, 0), 9, 12).kick(0.415, (0, 0.004, 0.001), (-1.3, 0.5, 0), 9, 12)
    c.body(0.0).body(0.19, (-0.006, -0.012, -0.004), (5.2, -7.0, 3.4)).body(0.25, (-0.006, -0.012, -0.004), (5.0, -6.6, 3.2))
    c.body(0.42, (0.001, 0.003, -0.003), (-0.6, 1.6, -0.4)).body(0.56)

    # the frame lies on its left side in the left hand, so that the gate looks at the player; the right hand pushes round after round through it
    tilt = ((-0.125, -0.010, 0.020), (14, -88, -24))
    away = ((-0.055, -0.085, -0.155), (0, 0, 20))
    c = g.clip("reload_start", 0.44)
    c.body(0.0).body(0.20, (-0.050, -0.006, 0.014), (5, -36, -8)).body(0.44, *tilt)
    c.hand("R", 0.0, "grip").hand("R", 0.05, "grip").hand("R", 0.40, "fetch", arc=(0.01, -0.02, -0.03))
    c.hand("L", 0.0, "forend").hand("L", 0.06, "forend").hand("L", 0.36, "cradle")
    c.part("Round", 0.0, *away)
    c = g.clip("reload_round", 0.55)
    c.body(0.0, *tilt).body(0.20, (-0.124, -0.010, 0.022), (14.6, -89, -24.5)).body(0.34, (-0.122, -0.003, 0.018), (13, -86.5, -23)).body(0.55, *tilt)
    c.kick(0.33, (0, 0.002, 0.001), (-0.9, -0.4, 0.5), 10, 14)
    c.show("Round", 0.0, True).show("Round", 0.345, False)
    c.part("Round", 0.0, *away).part("Round", 0.175, (0.0130, -0.050, 0.0), (0, 0, 12), "io").part("Round", 0.22, (0.0085, -0.040, 0), (0, 0, 9))
    c.part("Round", 0.34, (0.0, 0.016, 0.0), (0, 0, 2), "in")
    c.part("Gate", 0.0).part("Gate", 0.215).part("Gate", 0.27, rot=(0, 0, 21)).part("Gate", 0.36, rot=(0, 0, 21)).part("Gate", 0.415, ease="slam")
    c.hand("L", 0.0, "cradle").hand("R", 0.0, "round").hand("R", 0.325, "round").hand("R", 0.37, "port", ease="lin").hand("R", 0.55, "fetch", arc=(0.03, -0.01, -0.02))
    c.cue(0.315, "insert")
    c = g.clip("reload_end", 0.44)
    c.body(0.0, *tilt).body(0.22, (-0.040, -0.004, 0.012), (4, -28, -6)).body(0.38, (0, 0.002, -0.001), (-0.6, 1.2, -0.6)).body(0.44)
    c.hand("R", 0.0, "fetch").hand("R", 0.34, "grip", arc=(0.02, -0.01, -0.02)).kick(0.34, (0, 0.001, 0), (-0.4, 0, 0), 9, 13)
    c.hand("L", 0.0, "cradle").hand("L", 0.05, "cradle").hand("L", 0.34, "forend")


def build():
    g = Gun("classic_rifle")
    form, fore = stock_form(), fore_form()

    # --- wood with brass crescent plate, tang and fore-end cap
    stock = form.mesh(-0.362, -0.050, "walnut", tol=0.0005)
    butt_cut(stock, -0.362, -0.122, slope=0.05, curve=-0.0125, height=0.120)
    butt = pad(form, -0.362, 0.0060, "brass", grow=0.0005)
    butt_cut(butt, -0.362, -0.122, slope=0.05, curve=-0.0125, height=0.120)
    heel = plate([(-0.0120, -0.374, 0.002), (0.0120, -0.374, 0.002), (0.0090, -0.338, 0.008), (-0.0090, -0.338, 0.008)], 0.0013, "brass", axis="Z").subdivide_y([-0.36, -0.35])
    heel.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] + form.top(np.maximum(v[:, 1], -0.362)) + 0.0006 - 12.0 * v[:, 0] ** 2], 1)).bevel(0.0004, 1)
    wood = fore.mesh(0.126, 0.335, "walnut", tol=0.0004)
    cap = sleeve(fore, 0.3345, 0.3600, "brass", 0.0009, close=0.004)

    # --- frame
    frame = plate([(-0.066, -0.0130, 0.002), (-0.052, -0.0060, 0.010), (-0.030, 0.0120, 0.014), (-0.014, 0.0190, 0.008), (0.080, 0.0195, 0.03), (0.1285, 0.0178, 0.002),
                   (0.1285, -0.0395, 0.002), (0.060, -0.0455, 0.006), (-0.030, -0.0460, 0.006), (-0.066, -0.0460, 0.002)], 0.0152, "brass")
    frame.cut(box(0, 0.010, 0.016, 0.0150, 0.158, 0.034, "steel_bare"))
    frame.cut(box(0, -0.052, -0.004, 0.0100, 0.040, 0.040, "bore"))
    frame.cut(plate([(0.036, -0.0355, 0.006), (0.089, -0.0355, 0.008), (0.089, -0.0165, 0.008), (0.036, -0.0165, 0.006)], 0.006, "bore", x=0.0160))
    frame.bevel(0.0011, 2)
    carrier = plate([(-0.006, -0.0060), (0.074, -0.0045), (0.074, -0.0010, 0.002), (-0.006, -0.0025, 0.002)], 0.0070, "brass").bevel(0.0004, 1)
    gate = plate([(0.0380, -0.0345, 0.006), (0.0875, -0.0345, 0.007), (0.0875, -0.0175, 0.007), (0.0380, -0.0175, 0.006)], 0.0009, "steel_blued", x=0.0147).bevel(0.0004, 1)
    gate.warp(lambda v: np.stack([v[:, 0] - 0.0028 * np.clip((0.056 - v[:, 1]) / 0.02, 0, 1) ** 2, v[:, 1], v[:, 2]], 1))
    tang = plate([(-0.0065, -0.050), (0.0065, -0.050), (0.0060, -0.118, 0.0055), (-0.0060, -0.118, 0.0055)], 0.0020, "brass", axis="Z").subdivide_y([-0.065, -0.08, -0.095, -0.108])
    tang.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] + form.top(v[:, 1]) + 0.0002 - 26.0 * v[:, 0] ** 2], 1)).bevel(0.0005, 1)
    tang.join(screw((0, -0.104, float(form.top(-0.104)) + 0.0018), (0, -0.20, 1), 0.0042, 0.0011, "slot", "steel_blued", 25, seg=14))
    under = plate([(-0.0062, -0.045), (0.0062, -0.045), (0.0055, -0.150, 0.005), (-0.0055, -0.150, 0.005)], 0.0016, "brass", axis="Z").subdivide_y([-0.07, -0.09, -0.11, -0.13])
    under.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] + form.bottom(v[:, 1]) - 0.0004 + 24.0 * v[:, 0] ** 2], 1)).bevel(0.0005, 1)
    pins = []
    for y, z, r, ang in ((0.040, -0.0410, 0.0040, 20), (0.112, -0.0290, 0.0034, 65), (-0.018, -0.0330, 0.0032, 110), (-0.040, -0.0200, 0.0038, 150), (0.006, 0.0090, 0.0030, 40)):
        for s in (-1, 1):
            if s > 0 and 0.036 < y < 0.09 and z > -0.036:
                continue
            pins.append(screw((s * 0.0150, y, z), (s, 0, 0), r, 0.0009, "slot", "steel_blued", ang * s, seg=14))
    # saddle ring on the left side
    stud = lathe([(0, 0), (0, 0.0052), (0.0016, 0.0052), (0.0024, 0.0034), (0.0062, 0.0034), (0.0078, 0.0022), (0.0078, 0)], 16, "steel_blued").rot("Z", 90).move(-0.0150, -0.0300, -0.0060)
    ring_path = np.array([(-0.0212 - 0.0020 * math.cos(a), -0.0300 + 0.0135 * math.sin(a), -0.0195 + 0.0135 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 29)[:-1]])
    ring = sweep(ring_path, circle(0.0016, 8), "steel_blued", up=(1, 0, 0), closed=True)

    # --- barrel and magazine
    bar = barrel([(0.122, 0.0126), (0.150, 0.0125), (0.628, 0.0108)], bore=0.0058, seg=8, crown=0.0010)
    mag = tube(0.126, 0.586, 0.0088, seg=20, mat="steel_blued").move(z=TUBE_Z)
    nose = lathe([(0.585, 0), (0.585, 0.0092), (0.5935, 0.0092), (0.5955, 0.0078), (0.5955, 0)], 20, "brass").move(z=TUBE_Z)
    nose.join(screw((0, 0.5952, TUBE_Z), (0, 1, 0), 0.0036, 0.0011, "slot", "steel_blued", 30))
    band = plate([(-0.0112, TUBE_Z - 0.0104, 0.0095, 8), (0.0112, TUBE_Z - 0.0104, 0.0095, 8), (0.0128, 0.0118, 0.005), (-0.0128, 0.0118, 0.005)], 0.0055, "brass", x=0.545, axis="Y").bevel(0.0008, 2)
    band_pin = [screw((s * 0.0122, 0.545, -0.0085), (s, 0, 0), 0.0024, 0.0008, "slot", "steel_blued", 30) for s in (-1, 1)]

    # --- sights: semi-buckhorn on a stepped ramp, brass bead in front
    zb = 0.0110
    spring = plate([(0.172, zb - 0.0015), (0.262, zb - 0.0015), (0.262, zb + 0.0012, 0.001), (0.205, zb + 0.0036, 0.02), (0.172, zb + 0.0052, 0.001)], 0.0050, "steel_blued").bevel(0.0005, 1)
    ladder = plate([(0.178, zb + 0.002), (0.226, zb + 0.001), (0.226, zb + 0.0030), (0.214, zb + 0.0030), (0.214, zb + 0.0046), (0.202, zb + 0.0046), (0.202, zb + 0.0062), (0.190, zb + 0.0062),
                    (0.190, zb + 0.0076), (0.178, zb + 0.0076)], 0.0022, "steel_bare").bevel(0.0002, 1)
    top, n = SIGHT_Z, 0.0011
    horns = [(-0.0074, zb + 0.002), (0.0074, zb + 0.002), (0.0070, zb + 0.0075, 0.003), (0.0098, top + 0.0018, 0.004), (0.0092, top + 0.0062, 0.0016), (0.0066, top + 0.0066, 0.0012),
             (0.0070, top + 0.0026, 0.003), (0.0046, top + 0.0002, 0.003), (n + 0.0006, top + 0.0002, 0.0004), (n, top - 0.0022, 0.0009, 4)]
    horns = horns + [(-p[0], *p[1:]) for p in reversed(horns[2:])]
    leaf = plate(horns, 0.0011, "steel_blued", x=0.1735, axis="Y").bevel(0.00025, 1)
    front = front_blade(0.596, 0.0098, SIGHT_Z - 0.0098, w=0.0019, length=0.0135, base_len=0.024, base_w=0.0095, bead="brass")

    g.part("Body", stock, butt, heel, wood, cap, frame, carrier, tang, under, *pins, stud, ring, bar, mag, nose, band, *band_pin, spring, ladder, leaf, front)
    g.part("Gate", gate, pivot=(0.0147, 0.0870, -0.026))
    g.part("Trigger", trigger(0.004, -0.0400, 0.0285, 0.0056, "steel_blued"), pivot=(0, 0.004, -0.0400))

    # --- moving metal
    bolt = plate([(-0.006, 0.0005), (0.0795, 0.0005), (0.0795, 0.0168, 0.002), (-0.006, 0.0168, 0.003)], 0.0071, "steel_bare").bevel(0.0016, 2)
    ext = plate([(0.006, 0.0160), (0.078, 0.0160), (0.078, 0.0184, 0.0008), (0.008, 0.0180, 0.0008)], 0.0022, "steel_blued").bevel(0.0003, 1)
    pin = tube(-0.0085, 0.0, 0.0022, seg=12, mat="steel_bare").move(z=0.0085)
    g.part("Bolt", bolt, ext, pin)
    ham = plate([(-0.0465, -0.0245, 0.003), (-0.0335, -0.0245, 0.003), (-0.0285, -0.0030, 0.004), (-0.0240, 0.0060, 0.002), (-0.0255, 0.0135, 0.002), (-0.0370, 0.0140, 0.005), (-0.0520, 0.0205, 0.003),
                 (-0.0590, 0.0215, 0.0012), (-0.0600, 0.0190, 0.001), (-0.0470, 0.0080, 0.008), (-0.0425, -0.0040, 0.008)], 0.0040, "steel_blued").bevel(0.0008, 2)
    grooves = [box(0, -0.0575 + i * 0.0028, 0.0224 - 0.0012 * i, 0.0086, 0.0009, 0.0020, "steel_blued").rot("X", 18, (0, -0.0575 + i * 0.0028, 0.0224 - 0.0012 * i)) for i in range(4)]
    ham.cut(*grooves).rot("X", 42, HAMMER)
    g.part("Hammer", ham, pivot=HAMMER)
    bow = spline3([(0, 0.0460, -0.0430), (0, 0.0440, -0.0540), (0, 0.0330, -0.0735), (0, 0.0060, -0.0800), (0, -0.0200, -0.0745), (0, -0.0330, -0.0600), (0, -0.0400, -0.0505), (0, -0.0640, -0.0535)], 26)
    strap = sweep(bow, rounded_rect(0.0112, 0.0056, 0.0023, 2), "steel_blued")
    loop = spline3([(0, -0.0300, -0.0655), (0, -0.0415, -0.0905), (0, -0.0650, -0.1120), (0, -0.0980, -0.1230), (0, -0.1310, -0.1180), (0, -0.1530, -0.1000), (0, -0.1570, -0.0850), (0, -0.1400, -0.0770),
                    (0, -0.1080, -0.0655), (0, -0.0640, -0.0535)], 44)
    ring2 = sweep(loop, rounded_rect(0.0118, 0.0062, 0.0026, 2), "steel_blued")
    knuckle = lathe([(-0.0062, 0), (-0.0062, 0.0072), (-0.0052, 0.0082), (0.0052, 0.0082), (0.0062, 0.0072), (0.0062, 0)], 20, "steel_blued").rot("Z", 90).move(0, PIVOT[1], PIVOT[2] - 0.0010)
    g.part("Lever", strap, ring2, knuckle, pivot=PIVOT)
    g.part("Round", cartridge(0.046, 0.0062, 0.0055, 0.016, shoulder=0.72, seg=14, tip="copper").move(0.0105, 0.030, -0.0262), pivot=(0.0105, 0.052, -0.0262), hidden=True, texel=0.8)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.629, 0))
    g.marker("Eject", (0.002, 0.040, 0.020), (0.55, -0.35, 1))
    g.marker("Sight", (0, -0.330, SIGHT_Z))
    wrist = {"center": (0.002, -0.090, -0.0520), "axis": (-0.10, 0.31, 0.945), "palm": (-0.95, 0.0, -0.28), "radius": 0.0185}
    g.hold("grip", "R", pose="pose_trigger", **wrist)
    g.hold("lever", "R", part="Lever", pose="pose_grip", **wrist)
    g.hold("forend", "L", center=(0, 0.250, -0.0170), axis=(-0.38, 0.92, 0.0), palm=(0.26, 0.0, 0.96), radius=0.0215, pose="pose_forend")
    g.hold("cradle", "L", center=(0, 0.235, -0.0170), axis=(0.05, 0.93, 0.36), palm=(0.96, 0.0, -0.20), radius=0.0190, pose="pose_forend")
    pinch = {"axis": (0.95, 0.10, -0.25), "palm": (0.24, -0.46, 0.74), "radius": 0.0100, "pose": "pose_pinch"}
    g.hold("round", "R", part="Round", center=(0.0125, 0.024, -0.0262), **pinch)
    g.hold("port", "R", center=(0.0225, 0.036, -0.0262), **pinch)
    g.hold("fetch", "R", center=(-0.0435, -0.061, -0.1812), **pinch)

    # --- surface
    g.paint = {
        "walnut": {"light": "#a9673a", "mid": "#7a3d20", "dark": "#2c130b", "wear": 0.45, "dents": 0.5, "scratches": 0.5, "rough": 0.38, "grime": 0.5},
        "brass": {"color": "#d3a04a", "dark": "#6b431c", "rough": 0.27, "tarnish": 0.62, "wear": 0.6},
        "steel_blued": {"wear": 0.50, "rough": 0.32, "scratches": 0.5},
        "damage": {"fine": 700, "deep": 70, "dents": 40},
    }
    art = lambda w, h: panel(w, h, animal="triceratops", size=0.33, at=(0.36, 0.84), inlay="cut")
    g.features += [
        Artwork((-0.0470, -0.0445, 0.1270, 0.0160), "left", art, ("brass",), depth=1.3e-4, cut_color="#1d1206"),
        Artwork((-0.0470, -0.0445, 0.1270, 0.0160), "right", art, ("brass",), depth=1.3e-4, cut_color="#1d1206"),
        Lettering("IRONWOOD ARMS", (0.430, 0.0), 0.0046, "left", "serif", mats=("steel_blued",), color="#b7ae9b", alpha=0.75, spacing=0.14),
        Lettering("CAL .44 LONG", (0.345, 0.0), 0.0038, "right", "serif", mats=("steel_blued",), color="#b7ae9b", alpha=0.7, spacing=0.10),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.130, 0.280, -0.116), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 30.0}
    return g
