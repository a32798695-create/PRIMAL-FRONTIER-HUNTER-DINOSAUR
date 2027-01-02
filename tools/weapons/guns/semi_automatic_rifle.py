"""Semi-Automatic Rifle: a gas-operated ranch rifle. Blond birch stock with a burned-in brand, vented heat shield, rocking ten-round magazine, canvas pouch on the butt."""
import math

import numpy as np

from gunkit import actions
from gunkit.curves import spline3
from gunkit.gun import Gun
from gunkit.mesh import box, circle, lathe, plate, rounded_rect, sweep, tube
from gunkit.optics import _ribbed
from gunkit.paint import Lettering, Mask
from gunkit.parts import barrel, box_magazine, cartridge, screw, sling, trigger, trigger_guard
from gunkit.stocks import StockForm, butt_cut, pad, sleeve

SIGHT_Z = 0.0400
GAS_Z = -0.0190
BACK = 0.056


def stock_form():
    return StockForm(
        top=[(-0.335, -0.0420), (-0.26, -0.0375), (-0.20, -0.0345), (-0.172, -0.0350), (-0.145, -0.0390), (-0.120, -0.0365), (-0.095, -0.0265), (-0.068, -0.0140), (-0.046, -0.0085),
             (0.0, -0.0070), (0.10, -0.0065), (0.335, -0.0060)],
        bottom=[(-0.335, -0.1660), (-0.28, -0.1480), (-0.21, -0.1230), (-0.180, -0.1125), (-0.165, -0.1125), (-0.151, -0.1200), (-0.136, -0.1245), (-0.120, -0.1185), (-0.102, -0.0970),
                (-0.082, -0.0730), (-0.062, -0.0565), (-0.040, -0.0500), (0.02, -0.0490), (0.12, -0.0470), (0.20, -0.0405), (0.335, -0.0340)],
        width=[(-0.335, 0.0405), (-0.24, 0.0390), (-0.17, 0.0345), (-0.125, 0.0340), (-0.085, 0.0380), (-0.045, 0.0440), (0.0, 0.0460), (0.13, 0.0455), (0.20, 0.0420), (0.335, 0.0355)],
        mid=[(-0.335, 0.55), (-0.13, 0.52), (-0.05, 0.64), (0.0, 0.72), (0.335, 0.72)],
        n_top=[(-0.335, 2.4), (-0.13, 2.2), (-0.06, 2.8), (-0.03, 4.6), (0.15, 4.6), (0.335, 3.6)],
        n_bot=[(-0.335, 2.4), (-0.14, 2.2), (-0.04, 2.6), (0.05, 3.0), (0.20, 2.5), (0.335, 2.3)])


def animate(g):
    actions.common(g, raise_len=0.50, weight=0.95)
    actions.fire(g, 0.20, ["Bolt"], back=BACK, back_t=0.050, home_t=0.135)

    c = g.clip("reload", 2.4)
    tilt = ((-0.052, -0.010, 0.062), (15, 52, 15))
    c.body(0.0).body(0.28, *tilt).body(0.52, (-0.050, -0.008, 0.066), (16, 55, 15)).body(0.90, (-0.053, -0.010, 0.064), (14, 52, 16)).body(1.14, (-0.051, -0.010, 0.068), (16.5, 51, 15))
    c.body(1.50, (-0.018, -0.014, 0.014), (6, 10, 5)).body(1.74, (-0.010, -0.016, 0.006), (4.5, 5, 4)).body(2.12, (0, 0.002, -0.001), (-0.6, -0.8, 0)).body(2.4)
    low = ((-0.075, -0.060, -0.260), (-24, 0, -20))
    c.hand("L", 0.0, "forend").hand("L", 0.26, "mag", arc=(-0.030, -0.010, -0.030)).hand("L", 1.19, "mag").hand("L", 1.52, "forend", arc=(-0.030, 0.0, -0.025))
    # rocks out forwards, drops away, the full one rocks in from the front
    c.part("Mag", 0.0).part("Mag", 0.30).part("Mag", 0.40, (0, 0.006, -0.010), (-17, 0, 0), "io").part("Mag", 0.66, *low, ease="in")
    c.part("Mag", 0.74, *low).part("Mag", 0.91, (-0.085, 0.012, -0.060), (-14, 24, -14), "out").part("Mag", 1.05, (0, 0.007, -0.016), (-19, 0, 0), "io").part("Mag", 1.10, (0, 0.005, -0.006), (-15, 0, 0)).part("Mag", 1.19, ease="slam")
    c.cue(0.31, "action").cue(1.17, "insert").kick(0.33, (0, 0.002, 0), (-0.6, 0.6, 0), 10, 14).kick(1.19, (0, -0.002, 0.004), (1.3, -0.6, 0), 9, 12)
    # slingshot of the operating rod
    c.hand("R", 0.0, "grip").hand("R", 1.26, "grip").hand("R", 1.54, "rod", arc=(0.030, -0.010, 0.012)).hand("R", 1.70, "rod").hand("R", 1.76, "rod_off", ease="out").hand("R", 2.08, "grip", arc=(0.018, 0, 0.004))
    c.part("Bolt", 0.0).part("Bolt", 1.55).part("Bolt", 1.70, (0, -BACK, 0), ease="io").part("Bolt", 1.72, (0, -BACK, 0)).part("Bolt", 1.775, ease="in")
    c.cue(1.745, "close").kick(1.70, (0, -0.003, 0), (0.7, 0.4, 0), 9, 13).kick(1.775, (0, 0.004, 0), (-1.0, 0, 0), 9, 12)


def build():
    g = Gun("semi_automatic_rifle")
    form = stock_form()

    # --- furniture
    stock = form.mesh(-0.335, 0.335, "walnut", tol=0.0006)
    butt_cut(stock, -0.335, -0.104, slope=0.06, curve=0.003)
    stock.cut(box(0, 0.045, 0.004, 0.0345, 0.205, 0.040, "walnut_dark"))
    plate_butt = pad(form, -0.335, 0.009, "rubber", grow=0.0004, grooves=0)
    butt_cut(plate_butt, -0.335, -0.104, slope=0.06, curve=0.003)
    ferrule = sleeve(form, 0.3340, 0.3520, "steel_park", 0.0007, close=0.002)

    # --- receiver: open top, bolt in plain sight
    rec = plate([(-0.060, -0.042), (0.138, -0.042), (0.138, 0.0150, 0.006), (0.128, 0.0178, 0.006), (0.094, 0.0180, 0.003), (0.090, 0.0055, 0.004), (-0.012, 0.0055, 0.004), (-0.016, 0.0190, 0.004),
                 (-0.050, 0.0205, 0.005), (-0.060, 0.0080, 0.006)], 0.0166, "steel_park").bevel(0.0030, 3)
    rec.cut(tube(-0.040, 0.126, 0.0100, seg=22, mat="steel_bare"), box(0, 0.039, 0.0090, 0.0200, 0.100, 0.020, "steel_bare"))
    rec.cut(box(0, 0.066, -0.024, 0.0228, 0.070, 0.050, "bore"))
    rec.bevel(0.0005, 1)
    bar = barrel([(0.130, 0.0135), (0.155, 0.0128), (0.160, 0.0104), (0.40, 0.0094), (0.420, 0.0088), (0.556, 0.0080)], bore=0.0042, seg=24, mat="steel_park")

    # flash hider with five slots
    hider = lathe([(0.540, 0), (0.540, 0.0092), (0.5415, 0.0102), (0.556, 0.0102), (0.560, 0.0096), (0.6045, 0.0110), (0.606, 0.0102), (0.606, 0.0068), (0.560, 0.0060), (0.560, 0)], 30, "steel_park")
    for i in range(5):
        hider.cut(box(0, 0.583, 0.0120, 0.0034, 0.032, 0.014, "steel_park").rot("Y", 72 * i))
    # gas block and cylinder
    gas = lathe([(0.352, 0), (0.352, 0.0090), (0.420, 0.0090), (0.421, 0.0102), (0.436, 0.0102), (0.437, 0.0094), (0.437, 0)], 22, "steel_park").move(z=GAS_Z)
    block = plate([(-0.0116, GAS_Z - 0.0100, 0.008), (0.0116, GAS_Z - 0.0100, 0.008), (0.0122, 0.0070, 0.007), (0.0070, 0.0125, 0.005), (-0.0070, 0.0125, 0.005), (-0.0122, 0.0070, 0.007)], 0.0120, "steel_park",
                  x=0.404, axis="Y").bevel(0.0008, 2)
    gas_cap = screw((0, 0.4368, GAS_Z), (0, 1, 0), 0.0060, 0.0016, "hex", "steel_bare", 10)
    lug = lathe([(0, 0), (0, 0.0042), (0.006, 0.0042), (0.006, 0)], 12, "steel_park").rot("X", -90).move(0, 0.404, GAS_Z - 0.008)
    loop = sweep(np.array([(-0.0125, 0.404, GAS_Z - 0.0120), (-0.0140, 0.404, GAS_Z - 0.0230), (-0.0110, 0.404, GAS_Z - 0.0280), (0.0110, 0.404, GAS_Z - 0.0280), (0.0140, 0.404, GAS_Z - 0.0230),
                           (0.0125, 0.404, GAS_Z - 0.0120)]), circle(0.0015, 6), "steel_park")
    bar2 = tube(-0.0125, 0.0125, 0.0015, seg=8, mat="steel_park").rot("Z", 90).move(0, 0.404, GAS_Z - 0.0120)

    # vented heat shield over the barrel
    shield_form = StockForm(top=[(0.150, 0.0192), (0.335, 0.0178)], bottom=[(0.150, -0.0060), (0.335, -0.0060)], width=[(0.150, 0.0400), (0.335, 0.0345)], mid=0.10, n_top=2.3, n_bot=8)
    shield = shield_form.mesh(0.150, 0.335, "polymer", count=26, round_front=0.003, round_rear=0.003)
    shield.cut(tube(0.10, 0.40, 0.0126, seg=20, mat="bore"))
    for i in range(6):
        y = 0.1735 + 0.0262 * i
        for a in (-44, 0, 44):
            shield.cut(plate([(-0.0024, y - 0.0085, 0.0023), (0.0024, y - 0.0085, 0.0023), (0.0024, y + 0.0085, 0.0023), (-0.0024, y + 0.0085, 0.0023)], 0.012, "bore", x=0.022, axis="Z").rot("Y", a))

    # --- aperture sight between drums, front post between ears
    base = plate([(-0.057, 0.014), (-0.026, 0.014), (-0.026, 0.0250, 0.002), (-0.032, 0.0290, 0.003), (-0.052, 0.0290, 0.003), (-0.057, 0.0230, 0.003)], 0.0098, "steel_park").bevel(0.0008, 2)
    drums = [_ribbed(0.0, 0.0085, 0.0078, 14, 0.0008, "steel_park").rot("Z", -90 * s).move(s * 0.0100, -0.0420, 0.0225) for s in (-1, 1)]
    disc_path = np.array([(0.0045 * math.cos(a), -0.0400, SIGHT_Z + 0.0045 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 23)[:-1]])
    disc = sweep(disc_path, rounded_rect(0.0044, 0.0026, 0.0008, 1), "steel_park", up=(0, 1, 0), closed=True)
    stalk = box(0, -0.0400, 0.0318, 0.0064, 0.0028, 0.0082, "steel_park").bevel(0.0005, 1)
    wings = [plate([(-0.054, 0.024), (-0.029, 0.024), (-0.033, 0.0410, 0.004), (-0.049, 0.0435, 0.004)], 0.0013, "steel_park", x=s * 0.0112).bevel(0.0006, 1) for s in (-1, 1)]
    fs_ring = lathe([(0.498, 0), (0.498, 0.0106), (0.4995, 0.0116), (0.5225, 0.0116), (0.524, 0.0106), (0.524, 0)], 26, "steel_park")
    fs_base = plate([(0.4990, 0.006), (0.5230, 0.006), (0.5215, 0.0215, 0.002), (0.5010, 0.0215, 0.002)], 0.0058, "steel_park").bevel(0.0007, 1)
    post = plate([(0.5080, 0.020), (0.5150, 0.020), (0.5140, SIGHT_Z, 0.0006), (0.5092, SIGHT_Z, 0.0004)], 0.0009, "steel_park").bevel(0.0002, 1)
    ears = []
    for s in (-1, 1):
        e = plate([(0.5010, 0.018), (0.5215, 0.018), (0.5200, 0.0425, 0.005), (0.5040, 0.0425, 0.005)], 0.0011, "steel_park").rot("Y", s * 10, (0, 0, 0.018)).move(s * 0.0052, 0, 0).bevel(0.0005, 1)
        ears.append(e)

    # --- underside
    bow = trigger_guard(0.032, -0.038, -0.0490, 0.0335, 0.0130, 0.0030, "steel_park", tang=0.036)
    catch = plate([(0.0235, -0.046), (0.0330, -0.046), (0.0320, -0.0640, 0.003), (0.0265, -0.0650, 0.002)], 0.0060, "steel_park").bevel(0.0007, 1)
    skirt = plate([(0.0285, -0.044), (0.1035, -0.044), (0.1020, -0.0520, 0.002), (0.0300, -0.0530, 0.002)], 0.0150, "steel_park").bevel(0.0009, 2)
    skirt.cut(box(0, 0.066, -0.05, 0.0240, 0.0665, 0.03, "bore"))
    pins = [screw((s * 0.0232, y, -0.0270), (s, 0, 0), 0.0042, 0.0010, "slot", "steel_park", 40 * s + 20 * i) for s in (-1, 1) for i, y in enumerate((0.118, -0.026))]
    toe = float(form.bottom(-0.285))
    stud = lathe([(0, 0), (0, 0.0045), (0.004, 0.0045), (0.006, 0.0030), (0.012, 0.0030), (0.012, 0)], 12, "steel_park").rot("X", -90).move(0, -0.285, toe + 0.003)
    loop_r = sweep(np.array([(-0.013, -0.285, toe - 0.006), (-0.0135, -0.285, toe - 0.014), (-0.011, -0.285, toe - 0.018), (0.011, -0.285, toe - 0.018), (0.0135, -0.285, toe - 0.014), (0.013, -0.285, toe - 0.006)]),
                   circle(0.0015, 6), "steel_park")
    bar_r = tube(-0.013, 0.013, 0.0015, seg=8, mat="steel_park").rot("Z", 90).move(0, -0.285, toe - 0.006)

    # canvas pouch on the left of the butt, held by a band
    band = sleeve(form, -0.2690, -0.2230, "canvas", 0.0011, edge=0.0006, steps=3)
    pouch = box(-0.0275, -0.2460, -0.0905, 0.0185, 0.0620, 0.0780, "canvas").bevel(0.0045, 3)
    flap = plate([(-0.2790, -0.0470, 0.004), (-0.2130, -0.0470, 0.004), (-0.2130, -0.0790, 0.012), (-0.2790, -0.0790, 0.012)], 0.0012, "canvas", x=-0.0376).bevel(0.0005, 1)
    lid = box(-0.0290, -0.2460, -0.0490, 0.0190, 0.0645, 0.0050, "canvas").bevel(0.0018, 2)
    snap = lathe([(0, 0), (0, 0.0048), (0.0012, 0.0046), (0.0022, 0.0030), (0.0022, 0)], 16, "brass").rot("Z", 90).move(-0.0386, -0.2460, -0.0715)

    g.part("Body", stock, plate_butt, ferrule, rec, bar, hider, gas, block, gas_cap, lug, loop, bar2, shield, base, *drums, disc, stalk, *wings, fs_ring, fs_base, post, *ears, bow, catch, skirt, *pins,
           stud, loop_r, bar_r, band, pouch, flap, lid, snap)
    g.part("Sling", sling(0.404, GAS_Z - 0.0265, -0.285, toe - 0.0165, 0.050, w=0.025, mat="canvas", n=24), texel=0.55)
    g.part("Trigger", trigger(0.004, -0.0330, 0.0330, 0.0060, "steel_park"), pivot=(0, 0.004, -0.0330))

    # --- bolt with operating rod and its hooked handle
    bolt = lathe([(-0.012, 0), (-0.012, 0.0080), (-0.010, 0.0092), (0.082, 0.0092), (0.084, 0.0086), (0.092, 0.0086), (0.092, 0)], 26, "steel_bare")
    lugs = box(0.0095, 0.070, 0.0020, 0.0070, 0.022, 0.0068, "steel_bare").bevel(0.0008, 1)
    claw = plate([(0.052, 0.0070), (0.090, 0.0070), (0.090, 0.0102, 0.001), (0.054, 0.0102, 0.001)], 0.0026, "steel_park").bevel(0.0003, 1).rot("Y", 25)
    rod = box(0.0188, 0.103, -0.0010, 0.0038, 0.100, 0.0095, "steel_park").bevel(0.0009, 2)
    hook = sweep(spline3([(0.0175, 0.0640, 0.0015), (0.0255, 0.0620, 0.0035), (0.0330, 0.0560, 0.0050), (0.0375, 0.0460, 0.0045)], 12), rounded_rect(0.0100, 0.0062, 0.0024, 2), "steel_park",
                 scale=[1.0, 1, 1, 1, 1, 1.02, 1.04, 1.06, 1.08, 1.08, 1.04, 0.92])
    g.part("Bolt", bolt, lugs, claw, rod, hook)

    # --- magazine with the top rounds showing
    mag = box_magazine(0.0350, 0.0985, -0.0300, 0.0800, 0.0215, "steel_park", lean=0.012, ribs=3, curve=0.006)
    rounds = [cartridge(0.046, 0.0050, 0.0036, 0.015, seg=10).move(x, 0.0370, z) for x, z in ((0.0045, -0.0285), (-0.0040, -0.0350))]
    lips = [plate([(0.0365, -0.0325), (0.0800, -0.0325), (0.0800, -0.0262, 0.002), (0.0365, -0.0262, 0.002)], 0.0009, "steel_park", x=s * 0.0098) for s in (-1, 1)]
    g.part("Mag", mag, *rounds, *lips, pivot=(0, 0.0980, -0.0420))

    # --- markers and hands
    g.marker("Muzzle", (0, 0.607, 0))
    g.marker("Eject", (0.012, 0.045, 0.012), (0.9, 0.25, 0.75))
    g.marker("Sight", (0, -0.330, SIGHT_Z))
    g.hold("grip", "R", center=(0.002, -0.096, -0.0650), axis=(-0.08, 0.47, 0.88), palm=(-0.95, 0.0, -0.28), radius=0.0190, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.255, -0.0165), axis=(-0.40, 0.91, 0.0), palm=(0.24, 0.0, 0.97), radius=0.0230, pose="pose_forend")
    g.hold("mag", "L", part="Mag", center=(0, 0.0720, -0.1030), axis=(-0.30, 0.93, 0.20), palm=(0.28, 0.05, 0.96), radius=0.0180, pose="pose_forend")
    g.hold("rod", "R", part="Bolt", center=(0.0400, 0.0470, 0.0050), axis=(0.30, 0.45, 0.84), palm=(-0.60, 0.78, -0.10), radius=0.0100, pose="pose_pinch")
    g.hold("rod_off", "R", center=(0.0520, -0.0300, 0.0120), axis=(0.30, 0.45, 0.84), palm=(-0.60, 0.78, -0.10), radius=0.0100, pose="pose_pinch")

    # --- surface
    g.paint = {
        "walnut": {"light": "#dcae6c", "mid": "#b8864a", "dark": "#7a4f27", "wear": 0.55, "dents": 0.8, "scratches": 0.8, "rough": 0.50, "grime": 0.75, "rings": 0.7},
        "walnut_dark": {"light": "#9a7040", "mid": "#7a5228"},
        "steel_park": {"wear": 0.58, "rough": 0.52, "scratches": 0.7, "color": "#4a4d4a"},
        "polymer": {"color": "#2c2d2b", "stipple": 0.35, "wear": 0.5},
        "canvas": {"color": "#70734c"},
        "rubber": {"color": "#211c19"},
        "damage": {"fine": 900, "deep": 110, "dents": 70},
    }
    burn = lambda s: ((np.abs(np.hypot(s.p[:, 1] + 0.247, s.p[:, 2] + 0.0905) - 0.0245) < 0.0023) & (s.n[:, 0] > 0.3)).astype(np.float32)
    horns = lambda s: ((np.abs(np.hypot(s.p[:, 1] + 0.247, s.p[:, 2] + 0.0665) - 0.0150) < 0.0022) & (s.p[:, 2] > -0.0640) & (s.n[:, 0] > 0.3)).astype(np.float32)
    g.features += [
        Mask(burn, ("walnut",), "#25130a", 0.85, 0.0, -0.0007), Mask(horns, ("walnut",), "#25130a", 0.85, 0.0, -0.0007),
        Lettering("R", (-0.247, -0.0915), 0.0250, "right", "stencil", depth=7e-4, color="#25130a", rough=0.85, alpha=0.95, mats=("walnut",), worn=0.2),
        Lettering("MERIDIAN FIELD CO.", (0.022, -0.0040), 0.0036, "left", "sans", mats=("steel_park",), color="#c0bcb0", alpha=0.75, spacing=0.12),
        Lettering("RANCHER 10   CAL .308", (0.116, 0.0040), 0.0028, "right", "sans", mats=("steel_park",), color="#c0bcb0", alpha=0.7, spacing=0.06),
        Lettering("MF 30412", (-0.040, 0.0050), 0.0030, "left", "mono", mats=("steel_park",), color="#c0bcb0", alpha=0.7),
        Lettering("FIELD\nAMMO", (-0.246, -0.1060), 0.0085, "left", "stencil", depth=0.0, color="#2a2a1c", rough=0.95, alpha=0.75, mats=("canvas",), worn=0.35),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.130, 0.280, -0.120), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 30.0}
    return g
