"""Tranquilizer Rifle: a slim CO2 dart gun. Gas cylinder under the barrel, pressure gauge, pale birch skeleton stock, orange dart tails."""
import math

import numpy as np
from PIL import Image, ImageDraw

from gunkit import actions
from gunkit.curves import spline3
from gunkit.gun import Gun
from gunkit.mesh import aim_y_to, box, circle, lathe, plate, sweep, tube
from gunkit.optics import _ribbed
from gunkit.paint import Artwork, Lettering
from gunkit.parts import barrel, dart, knob, notch_leaf, screw, swivel, trigger, trigger_guard
from gunkit.stocks import StockForm, butt_cut, pad

SIGHT_Z = 0.0340
GAS_Z = -0.0345
TRAVEL = 0.095


def stock_form():
    return StockForm(
        top=[(-0.345, -0.0300), (-0.28, -0.0290), (-0.20, -0.0300), (-0.150, -0.0330), (-0.120, -0.0345), (-0.095, -0.0290), (-0.070, -0.0170), (-0.045, -0.0085),
             (0.0, -0.0060), (0.165, -0.0050)],
        bottom=[(-0.345, -0.1560), (-0.30, -0.1450), (-0.22, -0.1230), (-0.175, -0.1130), (-0.150, -0.1160), (-0.130, -0.1215), (-0.112, -0.1160), (-0.095, -0.0960),
                (-0.075, -0.0680), (-0.050, -0.0480), (-0.020, -0.0430), (0.06, -0.0420), (0.120, -0.0360), (0.165, -0.0280)],
        width=[(-0.345, 0.0350), (-0.22, 0.0300), (-0.14, 0.0300), (-0.10, 0.0305), (-0.06, 0.0340), (0.0, 0.0380), (0.09, 0.0380), (0.165, 0.0340)],
        mid=[(-0.345, 0.55), (-0.10, 0.55), (0.0, 0.68), (0.165, 0.7)],
        n_top=[(-0.345, 2.3), (-0.10, 2.2), (-0.03, 4.0), (0.165, 4.2)],
        n_bot=[(-0.345, 2.3), (-0.13, 2.2), (-0.05, 2.6), (0.165, 2.6)])


def gauge_face(w, h):
    """Dial seen from above; +Y of the gun is up for the shooter, so the picture is drawn upright and then turned."""
    s = 4
    im = Image.new("L", (w * s, w * s), 0)
    red = Image.new("L", (w * s, w * s), 0)
    d, r = ImageDraw.Draw(im), ImageDraw.Draw(red)
    c, R = w * s / 2, w * s / 2
    for i in range(0, 11):
        a = math.radians(-220 + 26 * i)
        r0 = R * (0.62 if i % 5 == 0 else 0.72)
        d.line([(c + math.cos(a) * r0, c + math.sin(a) * r0), (c + math.cos(a) * R * 0.86, c + math.sin(a) * R * 0.86)], fill=255, width=int(s * w * 0.028))
    r.arc([c - R * 0.80, c - R * 0.80, c + R * 0.80, c + R * 0.80], -12, 42, fill=255, width=int(s * w * 0.07))
    a = math.radians(-62)
    d.line([(c - math.cos(a) * R * 0.18, c - math.sin(a) * R * 0.18), (c + math.cos(a) * R * 0.72, c + math.sin(a) * R * 0.72)], fill=255, width=int(s * w * 0.045))
    d.ellipse([c - R * 0.11, c - R * 0.11, c + R * 0.11, c + R * 0.11], fill=255)
    turn = lambda x: np.asarray(x.resize((w, h), Image.LANCZOS).rotate(-90), np.float32) / 255
    return {"cut": turn(im), "inlay": turn(red)}


def animate(g):
    actions.common(g, raise_len=0.5, weight=0.85)
    actions.fire(g, 0.2)
    # action: short straight pull on the cocking handle, 1.4 s with the breath of the gas valve
    c = g.clip("action", 1.35)
    opened, shut = actions.bolt_cycle(g, c, t0=0.05, lift=-52.0, travel=TRAVEL, speed=0.72, follow=(), eject=False)
    c.hand("R", shut + 0.26, "grip", arc=(0.016, 0, 0.004))
    c.body(0.0).body(0.28, (0.002, 0.003, -0.004), (1.0, 3.6, 0.8)).body(opened, (-0.004, -0.010, -0.006), (2.6, 6.2, 1.6))
    c.body(shut, (0, 0.003, -0.006), (0.2, 3.5, 0.6)).body(shut + 0.20, (0, 0, 0.001), (-0.3, -0.6, 0)).body(1.35)

    # reload: open, drop a three-dart rack into the trough with the left hand, close
    c = g.clip("reload", 2.6)
    lift, back = -52.0, (0, -TRAVEL, 0)
    c.hand("R", 0.0, "grip").hand("R", 0.18, "knob", arc=(0.020, -0.012, 0.004))
    c.part("Bolt", 0.18).part("Bolt", 0.28, rot=(0, lift, 0)).part("Bolt", 0.42, back, (0, lift, 0), "slam")
    c.cue(0.22, "action").kick(0.42, (0, -0.004, 0), (0.8, 0.5, 0), 8, 12)
    c.part("Bolt", 1.72, back, (0, lift, 0)).part("Bolt", 1.90, (0, 0, 0), (0, lift, 0), "slam").part("Bolt", 2.00, ease="io")
    c.cue(1.82, "close").kick(1.90, (0, 0.004, 0), (-0.8, 0, 0), 8, 12)
    c.hand("R", 2.02, "knob").hand("R", 2.32, "grip", arc=(0.018, 0, 0.004))
    low = (-0.15, 0.00, -0.26)
    c.hand("L", 0.0, "forend").hand("L", 0.10, "forend").hand("L", 0.62, "rack", arc=(-0.05, -0.02, -0.04))
    c.show("Rack", 0.50, True)
    c.part("Rack", 0.0, low, (10, -30, 20)).part("Rack", 0.64, low, (10, -30, 20))
    c.part("Rack", 1.08, (-0.006, -0.004, 0.052), (4, -8, 3)).part("Rack", 1.20, (0, 0, 0.030), (2, 0, 0)).part("Rack", 1.34, ease="slam")
    c.cue(1.33, "insert").kick(1.34, (0, 0, -0.004), (-0.9, 0, 0), 9, 12)
    c.hand("L", 1.40, "rack").hand("L", 1.52, "pat", ease="io").hand("L", 1.60, "pat").hand("L", 2.04, "forend", arc=(-0.045, 0.0, -0.01))
    c.show("Rack", 1.66, False)
    c.body(0.0).body(0.34, (-0.010, -0.012, 0.004), (4, 7, 7)).body(0.70, (-0.036, -0.030, 0.012), (8, 20, 11))
    c.body(1.30, (-0.040, -0.032, 0.016), (9, 24, 12)).body(1.60, (-0.036, -0.028, 0.012), (7, 20, 11))
    c.body(2.10, (-0.010, -0.006, 0.000), (2, 4, 4)).body(2.42, (0, 0.002, -0.001), (-0.5, -0.6, -0.5)).body(2.6)


def build():
    g = Gun("tranquilizer_rifle")
    form = stock_form()

    # --- birch stock with an open butt
    stock = form.mesh(-0.345, 0.165, "walnut", tol=0.0005, round_front=0.008)
    butt_cut(stock, -0.345, -0.093, slope=0.07, curve=0.004)
    hole = plate([(-0.305, -0.060, 0.012), (-0.190, -0.058, 0.010), (-0.178, -0.084, 0.010), (-0.205, -0.101, 0.010), (-0.300, -0.122, 0.014)], 0.05, "walnut")
    stock.cut(hole.bevel(0.0001, 1))
    stock.bevel(0.0022, 2, angle=50)
    stock.cut(box(0, 0.055, 0.004, 0.0245, 0.250, 0.034, "walnut_dark"))
    butt = pad(form, -0.345, 0.014, "rubber", grow=0.0005, bulge=0.0015, grooves=3)
    butt_cut(butt, -0.345, -0.093, slope=0.07, curve=0.004)

    # --- tubular receiver with an open trough on top
    rec = lathe([(-0.066, 0), (-0.066, 0.0128), (-0.064, 0.0142), (0.166, 0.0142), (0.168, 0.0130), (0.168, 0)], 30, "steel_satin")
    rec.cut(tube(-0.09, 0.156, 0.0092, seg=22, mat="steel_bare"))
    rec.cut(box(0, 0.088, 0.0140, 0.0200, 0.100, 0.0240, "steel_satin"))
    rec.cut(plate([(-0.070, 0.0), (0.024, 0.0), (0.024, 0.012, 0.004), (-0.070, 0.012, 0.004)], 0.02, "steel_satin", x=0.020).rot("Y", 10))
    rec.bevel(0.0007, 1)
    collar = lathe([(0.158, 0.0125), (0.158, 0.0162), (0.160, 0.0170), (0.176, 0.0170), (0.178, 0.0162), (0.178, 0.0105)], 30, "anodised")
    bar = barrel([(0.150, 0.0110), (0.190, 0.0100), (0.56, 0.0086), (0.562, 0.0086)], bore=0.0062, seg=24, mat="steel_park")
    shroud = lathe([(0.480, 0.0088), (0.480, 0.0118), (0.482, 0.0126), (0.586, 0.0126), (0.588, 0.0118), (0.588, 0.0070), (0.560, 0.0066)], 26, "anodised")
    for i in range(4):
        for a in range(4):
            shroud.cut(tube(0.0, 0.02, 0.0034, seg=8, mat="bore").rot("X", 90).move(0, 0.499 + i * 0.0200, 0.005).rot("Y", 90 * a + 45 * (i % 2)))

    # --- gas: green cylinder, brass valve, two saddles
    gas = lathe([(0.196, 0), (0.196, 0.0085), (0.199, 0.0125), (0.206, 0.0160), (0.212, 0.0168), (0.400, 0.0168), (0.412, 0.0155), (0.422, 0.0110), (0.426, 0.0050),
                 (0.426, 0)], 30, "paint").move(z=GAS_Z)
    valve = lathe([(0.166, 0), (0.166, 0.0078), (0.170, 0.0088), (0.184, 0.0088), (0.186, 0.0070), (0.198, 0.0070), (0.198, 0)], 20, "brass").move(z=GAS_Z + 0.002)
    nut = lathe([(0.1715, 0.0), (0.1715, 0.0112), (0.1825, 0.0112), (0.1825, 0.0)], 6, "brass").move(z=GAS_Z + 0.002).bevel(0.0005, 1)
    saddles = []
    for y in (0.238, 0.372):
        s = tube(y - 0.006, y + 0.006, 0.0186, seg=28, mat="anodised", chamfer=0.0006).move(z=GAS_Z)
        s.join(tube(y - 0.006, y + 0.006, 0.0124, seg=24, mat="anodised", chamfer=0.0006), box(0, y, -0.0150, 0.0165, 0.0112, 0.0130, "anodised").bevel(0.0006, 1),
               screw((0.0086, y, -0.0150), (1, 0, 0), 0.0030, 0.0014, "hex", "steel_bare", 12))
        saddles.append(s)
    pipe = sweep(spline3([(-0.006, 0.172, GAS_Z + 0.006), (-0.0135, 0.166, -0.0220), (-0.0170, 0.150, -0.0060), (-0.0185, 0.132, 0.0060)], 16), circle(0.0017, 8), "copper")

    # --- gauge on the left shoulder of the receiver, readable from above
    G = (-0.0225, 0.118)
    body = lathe([(0, 0), (0, 0.0120), (0.0010, 0.0132), (0.0088, 0.0132), (0.0098, 0.0124), (0.0098, 0.0110), (0.0084, 0.0108), (0.0084, 0)], 28, "brass",
                 mats=["brass"] * 6 + ["bone"])
    aim_y_to(body, (G[0], G[1] + 0.003, 0.0050), (0, -0.55, 0.84))
    arm = box(-0.0120, 0.118, 0.0060, 0.014, 0.010, 0.006, "steel_satin").bevel(0.0006, 1)

    # --- sights
    leaf = notch_leaf(0.172, 0.0160, SIGHT_Z - 0.0160 + 0.0008, 0.0180, 0.0030, 0.0056, "anodised", shape="U")
    leaf_base = box(0, 0.168, 0.0172, 0.0120, 0.0180, 0.0040, "anodised").bevel(0.0006, 1)
    f_ring = lathe([(0.560, 0.0122), (0.560, 0.0140), (0.578, 0.0140), (0.578, 0.0122)], 26, "anodised")
    post = plate([(0.5640, 0.0130), (0.5750, 0.0130), (0.5740, SIGHT_Z - 0.003, 0.002), (0.5650, SIGHT_Z, 0.0004)], 0.0013, "anodised").bevel(0.0003, 1)
    dot = aim_y_to(lathe([(0, 0), (0, 0.0012), (0.0005, 0.0011), (0.0005, 0)], 12, "tuft"), (0, 0.5648, SIGHT_Z - 0.0021), (0, -1, 0))
    hoop = sweep(np.array([(0.0102 * math.cos(a), 0.569, SIGHT_Z - 0.0010 + 0.0102 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]),
                 [(-0.0055, -0.0008), (0.0055, -0.0008), (0.0055, 0.0008), (-0.0055, 0.0008)], "anodised", up=(1, 0, 0), closed=True)

    # --- trigger group and furniture
    bow = trigger_guard(0.034, -0.034, -0.0445, 0.0330, 0.0115, 0.0026, "anodised", tang=0.034)
    hw = [screw((0, 0.060, -0.0425), (0, 0, -1), 0.0040, 0.0012, "hex", "steel_bare", 12), screw((0, -0.052, -0.0500), (0, -0.45, -1), 0.0038, 0.0012, "hex", "steel_bare", 5)]

    # --- three darts clipped to the left side of the butt: the orange tails are what one remembers
    block = plate([(-0.0300, -0.0385, 0.003), (0.0560, -0.0385, 0.003), (0.0560, -0.0120, 0.003), (-0.0300, -0.0120, 0.003)], 0.0040, "leather", x=-0.0215).bevel(0.0010, 2)
    loops, spare = [], []
    for i in range(3):
        z = -0.0155 - i * 0.0098
        spare.append(dart().rot("Y", 40 * i).move(-0.0285, -0.034, z))
        loops.append(tube(0.000, 0.010, 0.0066, seg=14, mat="leather").move(-0.0285, 0.0, z))
        loops.append(tube(0.018, 0.026, 0.0066, seg=14, mat="leather").move(-0.0285, 0.0, z))

    g.part("Body", stock, butt, rec, collar, bar, shroud, gas, valve, nut, *saddles, pipe, body, arm, leaf, leaf_base, f_ring, post, dot, hoop, bow, *hw, block,
           *loops, *spare, swivel(-0.300, float(form.bottom(-0.300)) + 0.001, mat="steel_satin"), swivel(0.140, float(form.bottom(0.140)) + 0.001, mat="steel_satin"))
    g.part("Trigger", trigger(0.004, -0.030, 0.031, 0.0060, "brass"), pivot=(0, 0.004, -0.030))

    bolt = lathe([(-0.058, 0), (-0.058, 0.0070), (-0.056, 0.0088), (0.030, 0.0088), (0.032, 0.0080), (0.032, 0)], 24, "steel_bare")
    cap = _ribbed(-0.0930, -0.0680, 0.0118, 16, 0.0009, "brass")
    cap.join(lathe([(-0.0700, 0.0), (-0.0700, 0.0090), (-0.0560, 0.0090), (-0.0560, 0.0)], 20, "steel_bare"),
             lathe([(-0.0965, 0), (-0.0965, 0.0060), (-0.0930, 0.0098), (-0.0930, 0)], 20, "brass"))
    path = spline3([(0.004, 0.006, 0.001), (0.019, 0.006, 0.0005), (0.030, 0.005, -0.0060), (0.0385, 0.003, -0.0170), (0.0440, 0.001, -0.0270)], 12)
    shank = sweep(path, circle(0.0044, 10), "steel_bare")
    kn = aim_y_to(knob(0.0092, "walnut_dark"), (0.0436, 0.0012, -0.0262), (0.45, -0.14, -0.88))
    g.part("Bolt", bolt, cap, shank, kn)

    rack = plate([(0.046, 0.0000, 0.002), (0.132, 0.0000, 0.002), (0.132, 0.0085, 0.002), (0.046, 0.0085, 0.002)], 0.0070, "anodised").bevel(0.0006, 1)
    darts = [dart(0.080).rot("Y", 30 * i).move((i - 1) * 0.0082, 0.046, 0.0100 + 0.0035 * (i == 1)) for i in range(3)]
    g.part("Rack", rack, *darts, pivot=(0, 0.088, 0.006), hidden=True, texel=0.8)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.588, 0))
    g.marker("Eject", (0.014, 0.088, 0.010), (1, -0.2, 0.5))
    g.marker("Sight", (0, -0.330, SIGHT_Z))
    g.hold("grip", "R", center=(0.001, -0.100, -0.068), axis=(-0.08, 0.52, 0.85), palm=(-0.95, 0.0, -0.28), radius=0.0180, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.300, GAS_Z + 0.001), axis=(-0.36, 0.93, 0.0), palm=(0.28, 0.0, 0.96), radius=0.0190, pose="pose_forend")
    g.hold("knob", "R", part="Bolt", center=(0.0475, 0.0000, -0.0335), axis=(0.25, 0.25, 0.93), palm=(-0.55, 0.80, 0.10), radius=0.010, pose="pose_pinch")
    g.hold("rack", "L", part="Rack", center=(-0.006, 0.050, 0.0070), axis=(0.18, 0.28, 0.94), palm=(0.93, 0.20, -0.30), radius=0.0125, pose="pose_pinch")
    g.hold("pat", "L", center=(-0.006, 0.090, 0.0180), axis=(0.22, 0.30, 0.92), palm=(0.90, 0.20, -0.38), radius=0.012, pose="pose_pinch", spread=0.25)

    # --- surface
    g.paint = {
        "walnut": {"light": "#d6b183", "mid": "#b98a5a", "dark": "#7a5230", "rings": 0.7, "streak": 0.45, "wear": 0.35, "dents": 0.5, "scratches": 0.6, "rough": 0.46,
                   "grime": 0.55},
        "paint": {"color": "#47683f", "wear": 0.55, "rough": 0.42},
        "steel_satin": {"wear": 0.45, "color": "#a5a7a8"},
        "bone": {"color": "#efe9d8"},
        "leather": {"color": "#3d2b1e"},
        "tuft": {"color": "#e2662a"},
        "damage": {"fine": 600, "deep": 70, "dents": 50},
    }
    g.features += [
        Artwork((G[1] - 0.0020 - 0.0091, G[0] - 0.0108, G[1] - 0.0020 + 0.0091, G[0] + 0.0108), "top", gauge_face, ("bone",), depth=2e-5, cut_color="#15120f", inlay_color="#b3261a",
                px_per_m=12000),
        Lettering("CO2  60 BAR", (0.353, GAS_Z + 0.0030), 0.0062, "left", "stencil", depth=0.0, color="#e9e3cf", alpha=0.85, mats=("paint",), worn=0.35, spacing=0.10),
        Lettering("MERIDIAN FIELD CO.", (0.353, GAS_Z - 0.0060), 0.0036, "left", "sans", depth=0.0, color="#e9e3cf", alpha=0.75, mats=("paint",), worn=0.35, spacing=0.12),
        Lettering("CO2  60 BAR", (0.262, GAS_Z - 0.0010), 0.0062, "right", "stencil", depth=0.0, color="#e9e3cf", alpha=0.85, mats=("paint",), worn=0.35, spacing=0.10),
        Lettering("MODEL 3 DART", (0.020, -0.0035), 0.0030, "left", "sans", mats=("steel_satin",), color="#3a3a3a", alpha=0.7, spacing=0.10),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.130, 0.285, -0.116), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 30.0}
    return g
