"""Heavy Hunting Rifle: a big-bore safari bolt gun. Thick walnut with cheek piece, ebony tip, quarter rib with express leaves, a leather cuff with spare rounds on the butt."""
import math

import numpy as np

from gunkit import actions, bolts
from gunkit.gun import Gun
from gunkit.mesh import box, circle, lathe, plate, sweep, tube
from gunkit.paint import Checkering, Lettering, Mask
from gunkit.parts import barrel, cartridge, notch_leaf, screw, strap, swivel, trigger, trigger_guard
from gunkit.stocks import StockForm, bump, butt_cut, pad, sleeve

SIGHT_Z = 0.0385
TRAVEL = 0.100
LIFT = -80.0


def stock_form():
    return StockForm(
        top=[(-0.345, -0.0490), (-0.28, -0.0415), (-0.205, -0.0345), (-0.178, -0.0325), (-0.155, -0.0375), (-0.130, -0.0415), (-0.105, -0.0345), (-0.080, -0.0215),
             (-0.056, -0.0110), (-0.036, -0.0060), (0.0, -0.0045), (0.16, -0.0035), (0.40, 0.0005)],
        bottom=[(-0.345, -0.1810), (-0.30, -0.1640), (-0.22, -0.1330), (-0.190, -0.1215), (-0.174, -0.1185), (-0.160, -0.1235), (-0.146, -0.1330), (-0.126, -0.1320), (-0.112, -0.1185),
                (-0.095, -0.0950), (-0.075, -0.0735), (-0.055, -0.0610), (-0.036, -0.0560), (0.0, -0.0550), (0.13, -0.0545), (0.18, -0.0500), (0.26, -0.0440), (0.40, -0.0350)],
        width=[(-0.345, 0.0470), (-0.25, 0.0455), (-0.18, 0.0400), (-0.140, 0.0380), (-0.105, 0.0385), (-0.075, 0.0430), (-0.040, 0.0500), (0.0, 0.0520), (0.12, 0.0520), (0.18, 0.0500),
               (0.26, 0.0470), (0.40, 0.0400)],
        mid=[(-0.345, 0.55), (-0.13, 0.52), (-0.05, 0.62), (0.0, 0.70), (0.40, 0.70)],
        n_top=[(-0.345, 2.4), (-0.13, 2.15), (-0.06, 2.6), (-0.03, 4.4), (0.15, 4.4), (0.40, 3.2)],
        n_bot=[(-0.345, 2.5), (-0.15, 2.2), (-0.04, 2.6), (0.05, 3.1), (0.18, 2.6), (0.40, 2.3)])


def animate(g):
    actions.common(g, raise_len=0.70, lower_len=0.38, weight=1.35)
    actions.fire(g, 0.24)
    actions.bolt_action(g, 1.24, speed=0.82, travel=TRAVEL, lift=LIFT)

    # two rounds at a time out of the cuff on the butt, twice
    c = g.clip("reload", 3.2)
    back = (0, -TRAVEL, 0)
    c.hand("R", 0.0, "grip").hand("R", 0.20, "knob", arc=(0.022, -0.012, 0.004))
    c.part("Bolt", 0.20).part("Bolt", 0.33, rot=(0, LIFT, 0)).part("Bolt", 0.50, back, (0, LIFT, 0), "slam").part("Shroud", 0.33).part("Shroud", 0.50, back, ease="slam")
    c.show("TopRound", 0.0, False).cue(0.27, "action").cue(0.50, "eject").kick(0.50, (0, -0.005, 0), (1.1, 0.6, 0), 7, 11)
    c.hand("R", 0.56, "knob")
    seat = np.array([0.0, 0.0, 0.0])
    cuff = (0.070, -0.285, -0.150)
    for t, last in ((0.56, False), (1.56, True)):
        c.part("Rounds", t, cuff, (35, 25, 0)).part("Rounds", t + 0.34, cuff, (35, 25, 0)).show("Rounds", t + 0.30, True)
        c.hand("R", t + 0.34, "rounds", arc=(0.03, -0.02, -0.02))
        c.part("Rounds", t + 0.68, tuple(seat + (0.004, -0.008, 0.040)), (9, 5, 0)).part("Rounds", t + 0.77, tuple(seat + (0.0, 0.0, 0.016)), ease="in")
        c.hand("R", t + 0.77, "rounds").hand("R", t + 0.80, "press", ease="lin").hand("R", t + 0.93, "press_low", ease="in")
        c.part("Rounds", t + 0.80, tuple(seat + (0.0, 0.0, 0.016))).part("Rounds", t + 0.93, tuple(seat + (0.0, 0.0, -0.030)), ease="in").show("Rounds", t + 0.945, False)
        c.cue(t + 0.90, "insert").kick(t + 0.93, (0, 0, -0.0045), (-0.9, 0, 0), 9, 12)
        c.part("Rounds", t + 0.96, tuple(seat + (0.0, 0.0, -0.030)))
    c.hand("R", 2.54, "press_low").hand("R", 2.74, "knob", arc=(0.03, -0.03, 0.02))
    c.part("Bolt", 2.74, back, (0, LIFT, 0)).part("Bolt", 2.88, (0, 0, 0), (0, LIFT, 0), "slam").part("Bolt", 2.98)
    c.part("Shroud", 2.74, back).part("Shroud", 2.88, ease="slam").cue(2.82, "close").kick(2.88, (0, 0.005, 0), (-1.0, 0, 0), 7, 11)
    c.hand("R", 2.99, "knob").hand("R", 3.16, "grip", arc=(0.014, 0, 0.004))
    c.body(0.0).body(0.38, (-0.012, -0.014, 0.004), (4, 9, 3)).body(0.70, (-0.030, -0.024, 0.014), (10, 17, 8)).body(1.30, (-0.034, -0.024, 0.016), (9.5, 18, 9))
    c.body(1.75, (-0.033, -0.026, 0.018), (11, 17, 9)).body(2.35, (-0.034, -0.024, 0.014), (9, 18, 9)).body(2.85, (-0.012, -0.006, 0.0), (2.5, 7, 3)).body(3.08, (0, 0.002, -0.002), (-0.7, -0.8, 0)).body(3.2)


def build():
    g = Gun("heavy_hunting_rifle")
    form = stock_form()
    well = (-0.004, 0.110, 0.0190)

    # --- wood
    stock = form.mesh(-0.345, 0.352, "walnut", tol=0.0006)
    bump(stock, (-0.235, -0.078), (0.085, 0.036), 0.0065, side=-1)
    butt_cut(stock, -0.345, -0.115, slope=0.07, curve=0.004)
    stock.cut(box(0, 0.050, 0.006, 0.030, 0.230, 0.044, "walnut_dark"))
    tip = sleeve(form, 0.3520, 0.3960, "wood_ebony", 0.0001, close=0.012, edge=0.0004)
    line = sleeve(form, 0.3505, 0.3530, "bone", 0.0004, edge=0.0003)
    butt = pad(form, -0.345, 0.023, "rubber", grow=0.0004, bulge=0.002, spacer="polymer", spacer_t=0.0025)
    butt_cut(butt, -0.345, -0.115, slope=0.07, curve=0.004)
    cap = lathe([(-0.004, 0), (-0.004, 0.0165), (0.0015, 0.0172), (0.0045, 0.0158), (0.0062, 0.0100), (0.0066, 0)], 28, "wood_ebony").scale(1.0, 1, 1.12)
    cap.join(screw((0, 0.0062, 0), (0, 1, 0), 0.0034, 0.0012, "slot", "steel_blued", 20)).rot("X", -101).move(0, -0.1370, -0.1310)

    # --- metal
    bar = barrel([(0.148, 0.0172), (0.188, 0.0168), (0.206, 0.0150), (0.32, 0.0132), (0.575, 0.0112)], bore=0.0062, seg=30)
    rec = bolts.receiver(-0.032, 0.156, 0.0178, (0.014, 0.110), well, bolt_r=0.0106)
    low = bolts.flats(-0.032, 0.154, 0.0168, -0.034, well)
    bridge_r, bridge_f = bolts.square_bridge(-0.0095, 0.0195, 0.0228, 0.0250), bolts.square_bridge(0.1330, 0.0205, 0.0228, 0.0250)
    bridge_r.cut(tube(-0.04, 0.02, 0.0110, seg=22, mat="steel_bare"), box(0.010, -0.0200, 0.000, 0.040, 0.0230, 0.0160, "steel_bare"))
    tang = plate([(-0.0120, -0.030), (0.0120, -0.030), (0.0075, -0.058, 0.006), (0.0050, -0.080, 0.0048), (-0.0050, -0.080, 0.0048), (-0.0075, -0.058, 0.006)], 0.0022, "steel_blued", axis="Z")
    tang.subdivide_y([-0.045, -0.055, -0.068]).bevel(0.0005, 1)
    tang.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] + form.top(v[:, 1]) - 22.0 * v[:, 0] ** 2], 1))

    # quarter rib with one standing and two folded leaves
    rib = plate([(0.153, 0.008), (0.306, 0.006), (0.306, 0.0160, 0.003), (0.292, 0.0238, 0.006), (0.153, 0.0250, 0.001)], 0.0066, "steel_blued").bevel(0.0008, 2)
    rib.cut(box(0, 0.256, 0.0262, 0.016, 0.060, 0.0050, "steel_blued"))
    stand = notch_leaf(0.2885, 0.0215, SIGHT_Z - 0.0215 + 0.0010, 0.0155, 0.0021, 0.0026, shape="V")
    line_v = box(0, 0.2873, (SIGHT_Z + 0.0235) / 2 - 0.0016, 0.0009, 0.0004, SIGHT_Z - 0.0285, "bone")
    folded = []
    for i, y in enumerate((0.262, 0.238)):
        folded.append(plate([(-0.0072, y - 0.0010), (0.0072, y - 0.0010), (0.0072, y + 0.0165, 0.002), (0.0022, y + 0.0170), (0, y + 0.0135), (-0.0022, y + 0.0170), (-0.0072, y + 0.0165, 0.002)], 0.0008,
                            "steel_blued", axis="Z").move(0, 0, 0.0244).bevel(0.0003, 1))
        folded.append(tube(-0.0078, 0.0078, 0.0015, seg=10, mat="steel_bare").rot("Z", 90).move(0, y, 0.0242))
    # hooded front sight
    ramp = plate([(0.494, 0.008), (0.568, 0.008), (0.566, 0.0280, 0.002), (0.545, 0.0290, 0.004), (0.512, 0.0195, 0.02)], 0.0052, "steel_blued").bevel(0.0008, 2)
    post = plate([(0.5480, 0.024), (0.5600, 0.024), (0.5570, SIGHT_Z - 0.003, 0.002), (0.5510, SIGHT_Z - 0.0012, 0.0006), (0.5492, SIGHT_Z - 0.0012, 0.0004)], 0.0011, "steel_blued").bevel(0.0002, 1)
    bead = lathe([(0, 0), (0, 0.0016), (0.0016, 0.0016), (0.003, 0.0008), (0.003, 0)], 14, "bone").rot("X", 0).move(0, 0.5482, SIGHT_Z - 0.0012)
    hood = tube(0.5430, 0.5640, 0.0106, seg=28, mat="steel_blued", chamfer=0.0004)
    hood.cut(tube(0.53, 0.58, 0.0096, seg=28, mat="steel_blued")).move(z=SIGHT_Z - 0.0022)
    hood.cut(box(0, 0.5535, SIGHT_Z - 0.0140, 0.0100, 0.03, 0.0080, "steel_blued"))

    # barrel band with sling stud, guard, screws
    band = lathe([(0.436, 0.0120), (0.436, 0.0150), (0.437, 0.0158), (0.449, 0.0158), (0.450, 0.0150), (0.450, 0.0120), (0.436, 0.0120)], 30, "steel_blued")
    stud = swivel(0.443, -0.0150, mat="steel_blued")
    rear = swivel(-0.318, float(form.bottom(-0.318)) + 0.001)
    bow = trigger_guard(0.037, -0.038, -0.0545, 0.0345, 0.0140, 0.0032, "steel_blued", tang=0.040)
    floor = plate([(0.030, -0.0535), (0.136, -0.0530), (0.136, -0.0570, 0.001), (0.128, -0.0605, 0.004), (0.040, -0.0615, 0.004), (0.030, -0.0580, 0.001)], 0.0130, "steel_blued").bevel(0.0010, 2)
    cross = [screw((s * 0.0257, y, -0.0245), (s, 0, 0), 0.0058, 0.0012, "slot", "steel_blued", 20 * s + 30 * i) for s in (-1, 1) for i, y in enumerate((0.136, -0.004))]
    hw = [screw((0, 0.146, -0.0535), (0, 0, -1), 0.0046, 0.0012, "slot", "steel_blued", 12), screw((0, -0.064, -0.0660), (0, -0.45, -1), 0.0044, 0.0012, "slot", "steel_blued", 55)]
    oval = lathe([(0, 0), (0, 0.0085), (0.0008, 0.0080), (0.0008, 0)], 24, "gold").scale(1, 1, 0.62).rot("X", -90).move(0, -0.250, float(form.bottom(-0.250)) + 0.0004)

    # leather cuff with five rounds on the right side
    cuff = sleeve(form, -0.3060, -0.2080, "leather", 0.0024, edge=0.0012, steps=4)
    rims = [sleeve(form, y - 0.0022, y + 0.0022, "leather", 0.0033, edge=0.0007) for y in (-0.3030, -0.2110)]
    loops, spare = [], []
    for i in range(5):
        y = -0.2905 + 0.0168 * i
        zt = float(form.top(y))
        x = float(form.width(y)) / 2 + 0.0078
        z = zt - 0.058
        loops.append(lathe([(-0.016, 0.0070), (-0.016, 0.0092), (0.016, 0.0092), (0.016, 0.0070), (-0.016, 0.0070)], 16, "leather").rot("X", -96).move(x, y, z))
        spare.append(cartridge(0.064, 0.0072, 0.0063, 0.019, shoulder=0.9, seg=12).move(0, -0.040, 0).rot("X", -96).move(x, y, z))

    g.part("Body", stock, tip, line, butt, cap, bar, rec, low, bridge_r, bridge_f, tang, rib, stand, line_v, *folded, ramp, post, bead, hood, band, stud, rear, bow, floor, *cross, *hw, oval, cuff,
           *rims, *loops, *spare)
    g.part("Trigger", trigger(0.004, -0.0360, 0.0345, 0.0066, "steel_bare"), pivot=(0, 0.004, -0.0360))

    # --- bolt
    body = bolts.bolt_body(-0.040, 0.132, 0.0104, root=(-0.037, -0.013))
    arm, ball = bolts.handle(-0.0250, reach=0.0475, drop=0.0420, back=0.006, r=0.0056, knob_r=0.0108)
    g.part("Bolt", body, arm)
    g.part("Shroud", bolts.shroud(-0.0395, 0.040, 0.0140, wing=-50))
    pair = [cartridge(0.064, 0.0072, 0.0063, 0.019, shoulder=0.9, seg=14).move(0, 0.017, z) for z in (-0.012, 0.0035)]
    g.part("Rounds", *pair, pivot=(0, 0.050, 0), hidden=True, texel=0.8)
    g.part("TopRound", cartridge(0.064, 0.0072, 0.0063, 0.019, shoulder=0.9, seg=12).move(0.0032, 0.016, -0.0180), texel=0.7)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.577, 0))
    g.marker("Eject", (0.014, 0.060, 0.012), (1, -0.2, 0.55))
    g.marker("Sight", (0, -0.335, SIGHT_Z))
    g.hold("grip", "R", center=(0.002, -0.101, -0.0720), axis=(-0.08, 0.50, 0.86), palm=(-0.95, 0.0, -0.28), radius=0.0210, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.262, -0.0215), axis=(-0.40, 0.91, 0.0), palm=(0.24, 0.0, 0.97), radius=0.0250, pose="pose_forend")
    g.hold("knob", "R", part="Bolt", center=tuple(ball + (0.001, -0.001, -0.002)), axis=(0.25, 0.25, 0.93), palm=(-0.55, 0.80, 0.10), radius=0.0112, pose="pose_pinch")
    g.hold("rounds", "R", part="Rounds", center=(0.0070, 0.036, 0.0085), axis=(0.22, 0.10, 0.97), palm=(-0.72, 0.68, 0.10), radius=0.0120, pose="pose_pinch")
    g.hold("press", "R", center=(0.0100, 0.040, 0.0420), axis=(-0.89, -0.37, 0.25), palm=(0.0, -0.55, -0.83), radius=0.012, pose="pose_pinch")
    g.hold("press_low", "R", center=(0.0090, 0.044, 0.0140), axis=(-0.89, -0.37, 0.25), palm=(0.0, -0.55, -0.83), radius=0.012, pose="pose_pinch")

    # --- surface
    g.paint = {
        "walnut": {"light": "#9a5f34", "mid": "#653418", "dark": "#22100a", "wear": 0.32, "dents": 0.35, "scratches": 0.35, "rough": 0.33, "grime": 0.35, "figure": 0.35},
        "wood_ebony": {"rough": 0.26},
        "rubber": {"color": "#54231a"},
        "leather": {"color": "#74401f", "wear": 0.5},
        "steel_blued": {"wear": 0.34, "rough": 0.30, "scratches": 0.35, "color": "#4c4f57"},
        "damage": {"fine": 500, "deep": 50, "dents": 28},
    }
    grip = [(-0.070, -0.030), (-0.058, -0.050), (-0.086, -0.074), (-0.108, -0.106), (-0.142, -0.116), (-0.146, -0.090), (-0.124, -0.060), (-0.098, -0.040)]
    hand = [(0.172, -0.0120), (0.318, -0.0085), (0.335, -0.0190), (0.318, -0.0310), (0.172, -0.0400), (0.156, -0.0260)]
    g.features += [
        Checkering(grip, spacing=0.0019, depth=0.00034), Checkering(hand, spacing=0.0019, depth=0.00034), Checkering([(0.172, -0.017), (0.318, -0.013), (0.318, 0.013), (0.172, 0.017)], ("bottom",), spacing=0.0019),
        bolts.jewelled("Bolt", r=0.0104), bolts.matte_lines(0.0215, 0.0240, 0.0120, -0.03, 0.16), bolts.matte_lines(0.0236, 0.0256, 0.0062, 0.153, 0.226),
        Lettering("DUNMORE", (0.354 - 0.170, 0.0035), 0.0052, "left", "serif", mats=("steel_blued",), color="#c9b27a", alpha=0.85, spacing=0.16),
        Lettering(".500 MAGNUM SAFARI", (0.420, 0.001), 0.0036, "left", "serif", mats=("steel_blued",), color="#b7ae9b", alpha=0.7, spacing=0.08),
        Lettering("DUNMORE  No. 118", (0.066, -0.0120), 0.0036, "right", "serif", mats=("steel_blued",), color="#b7ae9b", alpha=0.7, spacing=0.08),
        Lettering("100", (0.2780, -0.0004), 0.0030, "top", "serif", mats=("steel_blued",), color="#e0bd62", alpha=0.9), Lettering("200", (0.2540, -0.0004), 0.0030, "top", "serif", mats=("steel_blued",), color="#e0bd62", alpha=0.9),
        # lacing of the cuff along the underside
        Mask(lambda s: ((s.n[:, 2] < -0.5) & (np.abs(s.p[:, 1] + 0.257) < 0.044) & (np.abs(np.abs(s.p[:, 0]) - 0.0042) < 0.0012) & (np.mod(s.p[:, 1], 0.011) < 0.0030)).astype(np.float32), ("leather",), "#1b0f08", 0.8, None, -0.0006),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.134, 0.285, -0.122), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 28.0}
    return g
