"""Basic Hunting Rifle: a tired bolt-action carbine with a cut-down military stock, a cloth repair and a leather sling."""
import math

import numpy as np

from gunkit import actions
from gunkit.curves import spline3
from gunkit.gun import Gun
from gunkit.mesh import aim_y_to, box, circle, lathe, loft, plate, rounded_rect, sweep, tube
from gunkit.paint import Lettering
from gunkit.parts import barrel, cartridge, knob, notch_leaf, screw, sling, trigger, trigger_guard
from gunkit.stocks import StockForm, butt_cut, pad

SIGHT_Z = 0.0335


def stock_form():
    return StockForm(
        top=[(-0.345, -0.0555), (-0.28, -0.0475), (-0.20, -0.0395), (-0.158, -0.0362), (-0.136, -0.0385), (-0.115, -0.0395), (-0.095, -0.0330),
             (-0.075, -0.0220), (-0.055, -0.0120), (-0.035, -0.0060), (0.0, -0.0040), (0.16, -0.0030), (0.43, -0.0005)],
        bottom=[(-0.345, -0.178), (-0.30, -0.1590), (-0.22, -0.1240), (-0.165, -0.1015), (-0.140, -0.0935), (-0.115, -0.0860), (-0.095, -0.0775),
                (-0.055, -0.0585), (-0.030, -0.0495), (0.0, -0.0480), (0.12, -0.0470), (0.17, -0.0410), (0.25, -0.0345), (0.43, -0.0255)],
        width=[(-0.345, 0.043), (-0.25, 0.041), (-0.17, 0.037), (-0.115, 0.0355), (-0.085, 0.0375), (-0.045, 0.0445), (0.0, 0.0475), (0.11, 0.0475),
               (0.17, 0.0450), (0.25, 0.0405), (0.43, 0.0325)],
        mid=[(-0.345, 0.55), (-0.12, 0.52), (-0.05, 0.62), (0.0, 0.72), (0.43, 0.74)],
        n_top=[(-0.345, 2.3), (-0.12, 2.15), (-0.06, 2.6), (-0.03, 4.6), (0.15, 4.6), (0.43, 3.4)],
        n_bot=[(-0.345, 2.4), (-0.12, 2.1), (-0.04, 2.5), (0.05, 3.0), (0.18, 2.5), (0.43, 2.2)])


def cloth_wrap(form, guard, y0, turns, pitch, w=0.021, t=0.0011, steps=20):
    """Helical cloth band around fore-end and hand guard."""
    n = int(turns * steps)
    rings = []
    for i in range(n + 1):
        a = 2 * math.pi * i / steps
        y = y0 + pitch * i / steps + 0.0016 * math.sin(a * 1.7)
        lo, hi = np.array(form.ring(y, 40)), np.array(guard.ring(y, 40))
        d = np.array([math.cos(a), math.sin(a)])
        r = max((lo[:, [0, 2]] @ d).max(), (hi[:, [0, 2]] @ d).max())
        # support function radius is a little too big at corners; pull in so that the cloth hugs the wood
        r = r * 0.985 + 0.0008 + 0.0004 * (i / n)
        c = np.array([d[0] * r, y, d[1] * r])
        nrm = np.array([d[0], 0, d[1]])
        b = np.array([0.0, 1.0, 0.0]) + 0.10 * np.array([-d[1], 0, d[0]])
        ring = [c + b * u * (w / 2) + nrm * v for u, v in ((-1, -0.0007), (1, -0.0007), (1.0, t * 0.5), (0.86, t), (-0.86, t), (-1.0, t * 0.5))]
        rings.append(ring)
    return loft(rings, "canvas")


def animate(g):
    actions.common(g)
    actions.fire(g)
    actions.bolt_action(g, 1.0)
    # reload: open the bolt, fetch a clip, press five rounds down with the thumb, flick the clip away, close
    c = g.clip("reload", 2.8)
    lift, back, seat = -78.0, (0, -0.088, 0), np.array([0, 0.0295, 0.0135])
    ammo = ["Clip", "Rounds"]
    c.hand("R", 0.0, "grip").hand("R", 0.20, "knob", arc=(0.022, -0.012, 0.004))
    c.part("Bolt", 0.20).part("Bolt", 0.31, rot=(0, lift, 0)).part("Bolt", 0.44, back, (0, lift, 0), "slam")
    c.part("Shroud", 0.31).part("Shroud", 0.44, back, ease="slam")
    c.show("TopRound", 0.0, False).cue(0.25, "action").cue(0.44, "eject").kick(0.44, (0, -0.004, 0), (0.9, 0.5, 0), 8, 12)
    # the clip waits below the picture, the hand fetches it there
    low = (0.16, -0.10, -0.26)
    c.part(ammo, 0.0, low, (20, 35, 0)).part(ammo, 0.88, low, (20, 35, 0)).show(ammo, 0.80, True)
    c.hand("R", 0.52, "knob").hand("R", 0.86, "clip", arc=(0.03, -0.02, -0.02))
    above = tuple(seat + (0.004, 0.0, 0.040))
    c.part(ammo, 1.24, above, (0, 6, 0)).part(ammo, 1.36, tuple(seat), ease="slam").cue(1.35, "insert").kick(1.36, (0, 0, -0.005), (-1.0, 0, 0), 9, 12)
    c.hand("R", 1.38, "clip").hand("R", 1.50, "push", ease="io")
    down = tuple(seat - (0, 0, 0.061))
    c.part("Rounds", 1.50, tuple(seat)).part("Rounds", 1.72, down, ease="in").show("Rounds", 1.74, False).kick(1.72, (0, 0, -0.004), (-0.8, 0, 0), 9, 12)
    c.hand("R", 1.72, "push_low", ease="in").hand("R", 1.90, "clip", arc=(0.01, 0, 0.02))
    c.part("Clip", 1.90, tuple(seat)).part("Clip", 2.06, tuple(seat + (0.14, -0.06, 0.05)), (0, 120, 60), "in").show("Clip", 2.05, False)
    c.hand("R", 1.915, "clip").hand("R", 2.12, "knob", arc=(0.045, -0.02, 0.01))
    c.part("Bolt", 2.13, back, (0, lift, 0)).part("Bolt", 2.27, (0, 0, 0), (0, lift, 0), "slam").part("Bolt", 2.37)
    c.part("Shroud", 2.13, back).part("Shroud", 2.27, ease="slam").cue(2.20, "close").kick(2.27, (0, 0.004, 0), (-0.8, 0, 0), 8, 12)
    c.hand("R", 2.38, "knob").hand("R", 2.64, "grip", arc=(0.018, 0, 0.004))
    c.body(0.0).body(0.34, (-0.012, -0.012, 0.004), (4, 8, 3)).body(0.60, (-0.030, -0.020, 0.012), (9, 15, 8))
    c.body(1.20, (-0.034, -0.022, 0.016), (10, 17, 9)).body(1.80, (-0.034, -0.022, 0.014), (9, 17, 9))
    c.body(2.30, (-0.014, -0.008, 0.002), (3, 7, 3)).body(2.62, (0, 0.002, -0.002), (-0.6, -0.8, 0)).body(2.8)


def build():
    g = Gun("basic_hunting_rifle")
    form = stock_form()
    guard = StockForm(top=[(0.222, 0.0182), (0.30, 0.0168), (0.43, 0.0148)], bottom=[(0.222, -0.0025), (0.43, -0.0015)],
                      width=[(0.222, 0.0365), (0.43, 0.0300)], mid=0.25, n_top=2.2, n_bot=6)

    # --- wood
    stock = form.mesh(-0.345, 0.43, "walnut", round_front=0.006, tol=0.0006)
    butt_cut(stock, -0.345, -0.118, slope=0.07, curve=0.005)
    stock.cut(box(0, 0.045, 0.006, 0.026, 0.215, 0.040, "walnut_dark"))
    wood_top = guard.mesh(0.222, 0.43, "walnut", count=22, round_front=0.005, round_rear=0.003)
    plate_butt = pad(form, -0.345, 0.0075, "steel_worn", grow=0.0006, bulge=0.0)
    butt_cut(plate_butt, -0.345, -0.118, slope=0.07, curve=0.005)

    # --- metal
    bar = barrel([(0.145, 0.0155), (0.185, 0.0150), (0.190, 0.0128), (0.222, 0.0120), (0.226, 0.0104), (0.44, 0.0090), (0.452, 0.0082), (0.605, 0.0078)], seg=26)
    rec = lathe([(-0.030, 0), (-0.030, 0.0158), (-0.028, 0.0168), (0.108, 0.0168), (0.111, 0.0180), (0.150, 0.0180), (0.152, 0.0168), (0.152, 0)], 32,
                "steel_blued")
    rec.cut(box(0, 0.068, 0.014, 0.05, 0.078, 0.028), tube(-0.06, 0.140, 0.0098, seg=20, mat="steel_bare"))
    rec.cut(box(0, 0.050, -0.012, 0.0165, 0.090, 0.034, "bore"))
    rec.cut(plate([(0.036, 0.0), (0.072, 0.0), (0.066, -0.0095, 0.006), (0.042, -0.0095, 0.006)], 0.02, "steel_blued", x=-0.022))
    rec.cut(box(0, 0.0275, 0.0175, 0.0118, 0.012, 0.010))
    rec.bevel(0.0007, 1)
    flat = plate([(-0.030, -0.006), (0.150, -0.006), (0.150, -0.030), (-0.030, -0.030)], 0.0155, "steel_blued").bevel(0.001, 1)
    flat.cut(box(0, 0.050, -0.012, 0.0165, 0.090, 0.050, "bore"))
    tang = plate([(-0.0150, -0.028), (0.0150, -0.028), (0.0100, -0.058, 0.006), (0.0055, -0.088, 0.0052), (-0.0055, -0.088, 0.0052), (-0.0100, -0.058, 0.006)],
                 0.0022, "steel_blued", axis="Z").subdivide_y([-0.040, -0.050, -0.060, -0.070, -0.080]).bevel(0.0006, 1)
    tang.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] + form.top(v[:, 1]) - 26.0 * v[:, 0] ** 2], 1))
    tang.join(screw((0, -0.074, float(form.top(-0.074)) + 0.0016), (0, -0.50, 1), 0.0040, 0.0010, "slot", "steel_blued", 70, seg=12))
    clip_guide = plate([(0.0215, 0.0155), (0.0335, 0.0155), (0.0335, 0.0215, 0.0015), (0.0215, 0.0225, 0.002)], 0.0125, "steel_blued")
    clip_guide.cut(box(0, 0.030, 0.0215, 0.0126, 0.0095, 0.0100)).bevel(0.0006, 2)

    # rear sight: sleeve, tangent ramp, leaf with slider
    base = plate([(0.186, 0.008), (0.262, 0.008), (0.262, 0.0155, 0.002), (0.250, 0.0200, 0.004), (0.222, 0.0235, 0.03), (0.190, 0.0200, 0.004),
                  (0.186, 0.0180, 0.001)], 0.0092, "steel_blued").bevel(0.0008, 2)
    leaf = plate([(0.187, 0.0222), (0.256, 0.0212), (0.256, 0.0236, 0.0008), (0.196, 0.0252, 0.001), (0.187, 0.0252, 0.001)], 0.0062, "steel_blued")
    leaf.bevel(0.0005, 1)
    slider = box(0, 0.229, 0.0236, 0.0165, 0.0095, 0.0062).bevel(0.0008, 2)
    notch = notch_leaf(0.1885, 0.0215, SIGHT_Z - 0.0215 + 0.0008, 0.0150, 0.0054, 0.0030, shape="U")
    # front sight with protecting ears
    fs = lathe([(0.574, 0), (0.574, 0.0108), (0.5755, 0.0114), (0.5945, 0.0114), (0.596, 0.0108), (0.596, 0)], 28, "steel_blued")
    block = plate([(0.5745, 0.006), (0.5955, 0.006), (0.5955, 0.0165, 0.001), (0.5745, 0.0165, 0.001)], 0.0062).bevel(0.0006, 1)
    ears = []
    for s in (-1, 1):
        e = plate([(0.5765, 0.010), (0.5935, 0.010), (0.5930, 0.0330, 0.0045), (0.5775, 0.0330, 0.0045)], 0.0010, x=0)
        e.rot("Y", s * -3.0, (0, 0, 0.012)).move(s * 0.0076, 0, 0).bevel(0.0005, 1)
        ears.append(e)
    blade = plate([(0.5785, 0.014), (0.5920, 0.014), (0.5900, SIGHT_Z - 0.0020, 0.002), (0.5810, SIGHT_Z, 0.0006), (0.5790, SIGHT_Z, 0.0004)], 0.00125)
    blade.bevel(0.0002, 1)

    # barrel band with swivel
    bands = []
    for y, w in ((0.366, 0.016), (0.4185, 0.009)):
        rings = []
        for dy, gr in ((-w / 2, 0.0003), (-w / 2 + 0.0008, 0.0013), (w / 2 - 0.0008, 0.0013), (w / 2, 0.0003)):
            lo, hi = np.array(form.ring(y, 48)), np.array(guard.ring(y, 48))
            ring = []
            for i in range(48):
                a = 2 * math.pi * (i + 0.5) / 48
                d = np.array([math.cos(a), math.sin(a)])
                r = max(np.max(lo[:, [0, 2]] @ d), np.max(hi[:, [0, 2]] @ d)) * 0.992 + gr
                ring.append((d[0] * r, y + dy, d[1] * r))
            rings.append(ring)
        bands.append(loft(rings, "steel_worn"))
    bands.append(screw((0.0172, 0.366, -0.010), (1, 0, 0), 0.0032, 0.0014, "slot", "steel_worn", 35))
    loop = sweep(np.array([(-0.014, 0.366, -0.0285), (-0.016, 0.366, -0.040), (-0.013, 0.366, -0.0455), (0.013, 0.366, -0.0455), (0.016, 0.366, -0.040),
                           (0.014, 0.366, -0.0285)]), circle(0.0015, 6), "steel_worn")
    lug = plate([(0.359, -0.024), (0.373, -0.024), (0.371, -0.032, 0.003), (0.361, -0.032, 0.003)], 0.0135, "steel_worn").bevel(0.0008, 1)
    toe = float(form.bottom(-0.272))
    rear_plate = plate([(-0.0135, -0.299, 0.004), (0.0135, -0.299, 0.004), (0.0135, -0.246, 0.004), (-0.0135, -0.246, 0.004)], 0.0016, "steel_worn", axis="Z")
    rear_plate.warp(lambda v: np.stack([v[:, 0], v[:, 1], v[:, 2] + form.bottom(v[:, 1]) + 0.0006 + 14.0 * v[:, 0] ** 2], 1)).bevel(0.0005, 1)
    rear_loop = sweep(np.array([(-0.014, -0.272, toe + 0.001), (-0.015, -0.272, toe - 0.010), (-0.012, -0.272, toe - 0.0145), (0.012, -0.272, toe - 0.0145),
                                (0.015, -0.272, toe - 0.010), (0.014, -0.272, toe + 0.001)]), circle(0.0015, 6), "steel_worn")

    # guard, floor plate, screws
    bow = trigger_guard(0.034, -0.036, -0.0475, 0.0335, 0.0125, 0.0028, "steel_blued", tang=0.042)
    floor = plate([(0.026, -0.0465), (0.128, -0.0455), (0.128, -0.0490, 0.001), (0.120, -0.0510, 0.004), (0.034, -0.0525, 0.004), (0.026, -0.0500, 0.001)],
                  0.0115, "steel_blued").bevel(0.0009, 2)
    lug_bolt = [screw((s * 0.0236, 0.128, -0.0215), (s, 0, 0), 0.0052, 0.0011, "slot", "steel_worn", 15 * s) for s in (-1, 1)]
    hw = [screw((0, 0.139, -0.0462), (0, 0, -1), 0.0046, 0.0012, "slot", "steel_blued", 12),
          screw((0, -0.062, -0.0615), (0, -0.55, -1), 0.0042, 0.0012, "slot", "steel_blued", 55)]
    disc = lathe([(0, 0), (0, 0.0105), (0.0008, 0.0100), (0.0008, 0.0045), (0.0002, 0.0040), (0.0002, 0)], 26, "brass")
    aim_y_to(disc, (0.0207, -0.262, -0.100), (1, 0, 0.02))

    g.part("Body", stock, wood_top, plate_butt, bar, rec, flat, tang, clip_guide, base, leaf, slider, notch, fs, block, blade, *ears, *bands, loop, lug,
           rear_loop, rear_plate, bow, floor, *lug_bolt, *hw, disc, cloth_wrap(form, guard, 0.2745, 3.0, 0.0150))
    g.part("Sling", sling(0.366, -0.0445, -0.272, toe - 0.0135, 0.055, w=0.026, n=26), texel=0.55)
    g.part("Trigger", trigger(0.004, -0.030, 0.034, 0.0062), pivot=(0, 0.004, -0.030))

    # --- bolt
    bolt = lathe([(-0.036, 0), (-0.036, 0.0092), (0.126, 0.0092), (0.127, 0.0086), (0.127, 0)], 28, "steel_bare")
    ext = plate([(0.020, 0.0074), (0.118, 0.0074), (0.118, 0.0100, 0.001), (0.022, 0.0100, 0.001)], 0.0034, "steel_bare").bevel(0.0004, 1).rot("Y", 62)
    root = lathe([(-0.034, 0), (-0.034, 0.0105), (-0.0325, 0.0115), (-0.0135, 0.0115), (-0.012, 0.0105), (-0.012, 0)], 28, "steel_bare")
    path = spline3([(0.006, -0.0235, -0.0015), (0.020, -0.0235, -0.0055), (0.030, -0.0240, -0.0140), (0.0385, -0.0260, -0.0275), (0.0440, -0.0285, -0.0390)], 14)
    shank = sweep(path, circle(0.0050, 12), "steel_bare", scale=[1.25, 1.2, 1.12, 1.05, 1, 0.97, 0.94, 0.91, 0.88, 0.86, 0.84, 0.82, 0.82, 0.84])
    kn = aim_y_to(knob(0.0096, "steel_bare"), (0.0438, -0.0284, -0.0385), (0.42, -0.20, -0.86))
    g.part("Bolt", bolt, ext, root, shank, kn)
    shroud = lathe([(-0.072, 0), (-0.072, 0.0068), (-0.070, 0.0082), (-0.056, 0.0110), (-0.046, 0.0128), (-0.0365, 0.0128), (-0.0355, 0.0120), (-0.0355, 0)], 28,
                   "steel_blued")
    cock = lathe([(-0.088, 0), (-0.088, 0.0048), (-0.0865, 0.0058), (-0.078, 0.0058), (-0.077, 0.0050), (-0.066, 0.0050), (-0.066, 0)], 22, "steel_bare")
    flag = plate([(-0.064, 0.006), (-0.050, 0.008), (-0.0475, 0.0195, 0.003), (-0.054, 0.0235, 0.004), (-0.063, 0.0195, 0.003)], 0.0028, "steel_blued")
    flag.rot("Y", -52).bevel(0.0008, 2)
    g.part("Shroud", shroud, cock, flag)

    # --- hand-held ammunition: five rounds on a stripper clip, and the round that shows in the open action
    rounds = []
    for i in range(5):
        r = cartridge(0.050, 0.0058, 0.0039, 0.022, seg=10).move(0, 0.0, i * 0.0122)
        rounds.append(r)
    g.part("Rounds", *rounds, hidden=True, texel=0.8)
    cl = plate([(-0.0012, -0.008), (0.0030, -0.008), (0.0030, 0.0572), (-0.0012, 0.0572)], 0.0066, "steel_bare")
    cl.cut(plate([(0.0, -0.01), (0.0045, -0.01), (0.0045, 0.06), (0.0, 0.06)], 0.0055)).bevel(0.0003, 1)
    g.part("Clip", cl, hidden=True, texel=0.8)
    g.part("TopRound", cartridge(0.050, 0.0058, 0.0039, 0.022, seg=10).move(0.0032, 0.040, -0.0155), texel=0.7)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.606, 0))
    g.marker("Eject", (0.014, 0.060, 0.010), (1, -0.2, 0.55))
    g.marker("Sight", (0, -0.335, SIGHT_Z))
    g.hold("grip", "R", center=(0.002, -0.078, -0.050), axis=(-0.10, 0.42, 0.90), palm=(-0.95, 0.0, -0.28), radius=0.0205, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.262, -0.014), axis=(-0.42, 0.90, 0.0), palm=(0.22, 0.0, 0.97), radius=0.0225, pose="pose_forend")
    g.hold("knob", "R", part="Bolt", center=(0.0478, -0.0305, -0.0465), axis=(0.25, 0.25, 0.93), palm=(-0.55, 0.80, 0.10), radius=0.010, pose="pose_pinch")
    g.hold("clip", "R", part="Clip", center=(0.004, -0.004, 0.034), axis=(0.1, -0.2, 0.97), palm=(-0.80, 0.58, 0.0), radius=0.012, pose="pose_pinch")
    g.hold("push", "R", center=(0.012, 0.022, 0.050), axis=(-0.89, -0.37, 0.25), palm=(0.0, -0.55, -0.83), radius=0.012, pose="pose_pinch")
    g.hold("push_low", "R", center=(0.010, 0.030, 0.018), axis=(-0.89, -0.37, 0.25), palm=(0.0, -0.55, -0.83), radius=0.012, pose="pose_pinch")
    g.points.update(bolt_travel=0.088, bolt_lift=-78.0, clip_seat=(0, 0.0295, 0.0135))

    # --- surface
    g.paint = {
        "walnut": {"light": "#a8784a", "mid": "#74492b", "dark": "#2b1810", "wear": 0.62, "dents": 0.9, "scratches": 0.9, "rough": 0.50, "grime": 0.8},
        "walnut_dark": {"rough": 0.55},
        "steel_blued": {"wear": 0.62, "rust": 0.10, "rough": 0.38, "scratches": 0.8},
        "steel_worn": {"wear": 0.85, "rust": 0.22, "rough": 0.42, "scratches": 0.9},
        "damage": {"fine": 900, "deep": 130, "dents": 90},
    }
    g.features += [
        Lettering("F-07", (-0.235, -0.088), 0.030, "left", "stencil", depth=0.0, color="#cfc7ae", rough=0.72, alpha=0.82, mats=("walnut",), worn=0.55, spacing=0.06),
        Lettering("HARROW & FINCH", (0.131, 0.0035), 0.0030, "left", "serif", mats=("steel_blued",), color="#8d877c", alpha=0.55, spacing=0.10),
        Lettering("No. 2417  CAL .30", (-0.006, 0.0040), 0.0028, "left", "sans", mats=("steel_blued",), color="#8d877c", alpha=0.5, spacing=0.08),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.135, 0.285, -0.118), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 28.0}
    return g
