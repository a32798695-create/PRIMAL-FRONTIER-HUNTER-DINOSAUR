"""Heavy Shotgun: a camouflaged self-loading twelve bore with a drum under it, a slotted barrel jacket, a toothed muzzle and a charging handle on the left."""
import math

import numpy as np

from gunkit import actions
from gunkit.gun import Gun
from gunkit.mesh import box, circle, lathe, plate, sweep, tube
from gunkit.optics import _ribbed
from gunkit.paint import Lettering, Mask
from gunkit.parts import barrel, rail, screw, shotshell, trigger
from gunkit.stocks import StockForm, butt_cut, pad, pistol_grip

SIGHT_Z = 0.0640
DRUM = (0, 0.0780, -0.1190)
BACK = 0.070


def drum(y0, y1, r):
    """Drum with ribs on the rim and five windows in the rear cover that show the shells."""
    cx, _cy, cz = DRUM
    prof = [(y0, 0), (y0, r - 0.006), (y0 + 0.0015, r - 0.0045), (y0 + 0.006, r - 0.0045), (y0 + 0.008, r), (y1 - 0.008, r), (y1 - 0.006, r - 0.0045), (y1 - 0.0015, r - 0.0045), (y1, r - 0.006), (y1, 0)]
    shell = lathe(prof, 44, "polymer")
    for i in range(5):
        a = math.radians(-90 + (i - 2) * 46)
        x, z = 0.0365 * math.cos(a), 0.0365 * math.sin(a)
        shell.cut(tube(y0 - 0.01, y0 + 0.007, 0.0122, seg=18, mat="bore").move(x, 0, z))
    parts = [shell]
    for i in range(5):
        a = math.radians(-90 + (i - 2) * 46)
        x, z = 0.0365 * math.cos(a), 0.0365 * math.sin(a)
        parts.append(lathe([(y0 + 0.0030, 0), (y0 + 0.0030, 0.0034), (y0 + 0.0024, 0.0036), (y0 + 0.0024, 0.0108), (y0 + 0.0060, 0.0110), (y0 + 0.0065, 0)], 18, "brass").move(x, 0, z))
    for i in range(14):
        parts.append(box(0, (y0 + y1) / 2, r - 0.0002, 0.0065, (y1 - y0) - 0.022, 0.0030, "polymer").bevel(0.0008, 1).rot("Y", 360 / 14 * i + 12))
    parts.append(_ribbed(y0 - 0.0060, y0 + 0.001, 0.0130, 12, 0.0012, "polymer"))
    parts.append(screw((0, y0 - 0.0060, 0), (0, -1, 0), 0.0042, 0.0012, "hex", "steel_bare", 15))
    hub = lathe([(y1 - 0.001, 0), (y1 - 0.001, 0.0300), (y1 + 0.0015, 0.0290), (y1 + 0.0015, 0)], 30, "polymer")
    parts.append(hub)
    for p in parts:
        p.move(cx, 0, cz)
    return parts


def animate(g):
    actions.common(g, raise_len=0.65, lower_len=0.36, weight=1.35)
    actions.fire(g, 0.24, ["Bolt"], back=BACK, back_t=0.060, home_t=0.165)

    c = g.clip("reload", 3.2)
    t1 = ((-0.045, 0.000, 0.062), (13, 30, 14))
    c.body(0.0).body(0.36, *t1).body(0.60, (-0.043, 0.002, 0.068), (15, 33, 14)).body(1.20, (-0.046, 0.000, 0.062), (12.5, 30, 15)).body(1.58, (-0.044, 0.000, 0.058), (11, 29, 14)).body(1.72, (-0.043, 0.002, 0.070), (15, 29, 14))
    c.body(2.14, (-0.030, -0.010, 0.030), (8, 20, 12)).body(2.34, (-0.026, -0.004, 0.026), (6.5, 17, 9)).body(2.80, (0, 0.003, -0.003), (-0.8, -1.2, 0)).body(3.2)
    away = ((-0.110, -0.050, -0.270), (-20, -20, -25))
    c.hand("L", 0.0, "forend").hand("L", 0.34, "drum", arc=(-0.035, -0.015, -0.045)).hand("L", 1.70, "drum").hand("L", 2.08, "charge", arc=(-0.050, -0.010, 0.010)).hand("L", 2.28, "charge")
    c.hand("L", 2.36, "charge_off", ease="out").hand("L", 2.74, "forend", arc=(-0.030, 0.0, -0.020))
    c.part("Drum", 0.0).part("Drum", 0.38).part("Drum", 0.52, (0, 0.010, -0.018), (-16, 0, 0), "io").part("Drum", 0.86, *away, ease="in").part("Drum", 0.98, *away)
    c.part("Drum", 1.44, (0, 0.012, -0.030), (-18, 0, 0), "io").part("Drum", 1.54, (0, 0.010, -0.018), (-15, 0, 0)).part("Drum", 1.66, ease="slam")
    c.cue(0.40, "action").cue(1.64, "insert").kick(0.41, (0, 0.002, -0.002), (-0.8, 0.8, 0), 9, 13).kick(1.66, (0, -0.002, 0.006), (1.8, -0.8, 0), 8, 11)
    c.part("Bolt", 0.0).part("Bolt", 2.10).part("Bolt", 2.27, (0, -BACK, 0), ease="io").part("Bolt", 2.29, (0, -BACK, 0)).part("Bolt", 2.35, ease="in")
    c.cue(2.31, "close").kick(2.27, (0, -0.004, 0), (0.9, 0.6, 0), 9, 12).kick(2.35, (0, 0.006, 0), (-1.3, 0, 0), 8, 11)


def build():
    g = Gun("heavy_shotgun")

    # --- receiver shell
    rec = plate([(-0.082, -0.0400, 0.006), (-0.082, 0.0140, 0.010), (-0.066, 0.0290, 0.008), (0.152, 0.0290, 0.004), (0.152, -0.0240, 0.006), (0.128, -0.0440, 0.008), (0.030, -0.0480, 0.004), (-0.030, -0.0480, 0.010)],
                0.0220, "camo").bevel(0.0038, 3)
    rec.cut(box(0.0200, 0.0700, 0.0080, 0.0200, 0.082, 0.0250, "steel_park"))
    rec.cut(box(-0.0215, 0.0520, 0.0110, 0.0080, 0.1060, 0.0068, "bore"))
    rec.cut(box(0, 0.0780, -0.0450, 0.0345, 0.0800, 0.030, "bore"))
    ribs = [box(s * 0.0222, -0.0420 + 0.0105 * i, -0.0060, 0.0016, 0.0046, 0.0340, "camo").bevel(0.0007, 1).rot("X", -16, (0, -0.0420 + 0.0105 * i, -0.0060)) for s in (-1, 1) for i in range(4)]
    well = plate([(0.0300, -0.0440), (0.1260, -0.0420), (0.1250, -0.0600, 0.004), (0.0310, -0.0640, 0.004)], 0.0235, "camo").bevel(0.0020, 2)
    well.cut(box(0, 0.0780, -0.055, 0.0345, 0.0800, 0.040, "bore"))
    frame = plate([(-0.0560, -0.0460), (0.0320, -0.0460), (0.0320, -0.0830, 0.006), (0.0260, -0.0890, 0.006), (-0.0200, -0.0890, 0.010), (-0.0380, -0.0700, 0.010), (-0.0560, -0.0600, 0.004)], 0.0092, "polymer")
    frame.cut(plate([(-0.0300, -0.0500, 0.004), (0.0265, -0.0500, 0.004), (0.0265, -0.0800, 0.005), (0.0200, -0.0845, 0.005), (-0.0160, -0.0845, 0.009), (-0.0300, -0.0660, 0.008)], 0.03, "polymer")).bevel(0.0014, 2)
    grip = pistol_grip((-0.0520, -0.0460), (-0.0860, -0.1380), 0.0330, 0.0340, 0.0480, 0.0500, "polymer", swell=0.0035, finger=0.0022)
    pins = [screw((s * 0.0222, y, z), (s, 0, 0), 0.0036, 0.0008, "hex", "steel_park", 10) for s in (-1, 1) for y, z in ((-0.0640, -0.0250), (0.0120, -0.0330), (0.1340, -0.0180), (0.1340, 0.0190))]
    selector = plate([(-0.0320, -0.0330, 0.004), (-0.0100, -0.0300, 0.003), (-0.0100, -0.0240, 0.003), (-0.0330, -0.0230, 0.004)], 0.0024, "steel_park", x=-0.0240).bevel(0.0008, 1)

    # --- barrel, jacket, gas tube, muzzle with teeth
    bar = barrel([(0.145, 0.0165), (0.20, 0.0150), (0.445, 0.0140)], bore=0.0096, seg=26, mat="steel_park")
    jacket = lathe([(0.152, 0.0196), (0.152, 0.0214), (0.1525, 0.0218), (0.3975, 0.0218), (0.398, 0.0214), (0.398, 0.0196), (0.152, 0.0196)], 36, "steel_park", mats=["steel_park"] * 5 + ["bore"])
    for i in range(7):
        y = 0.1740 + 0.0300 * i
        for a in (-52, 0, 52):
            jacket.cut(plate([(-0.0042, y - 0.0100, 0.0040), (0.0042, y - 0.0100, 0.0040), (0.0042, y + 0.0100, 0.0040), (-0.0042, y + 0.0100, 0.0040)], 0.012, "bore", x=0.0240, axis="Z").rot("Y", a))
    cage = lathe([(0.392, 0), (0.392, 0.0205), (0.394, 0.0222), (0.404, 0.0222), (0.406, 0.0205), (0.406, 0)], 32, "steel_park")
    gas = lathe([(0.150, 0), (0.150, 0.0100), (0.428, 0.0100), (0.430, 0.0112), (0.446, 0.0112), (0.448, 0.0096), (0.448, 0)], 22, "steel_park").move(z=-0.0285)
    gas_block = plate([(-0.0120, -0.0385, 0.009), (0.0120, -0.0385, 0.009), (0.0158, 0.0060, 0.009), (0.0092, 0.0160, 0.006), (-0.0092, 0.0160, 0.006), (-0.0158, 0.0060, 0.009)], 0.0110, "steel_park", x=0.4260, axis="Y").bevel(0.0010, 2)
    brake = lathe([(0.440, 0), (0.440, 0.0172), (0.442, 0.0186), (0.512, 0.0186), (0.514, 0.0178), (0.514, 0.0118), (0.440, 0.0110), (0.440, 0)], 36, "steel_park", mats=["steel_park"] * 5 + ["bore"] * 2)
    for i in range(3):
        for a in (-55, 55, 180):
            brake.cut(plate([(-0.0055, 0.4560 + 0.0160 * i, 0.0030), (0.0055, 0.4560 + 0.0160 * i, 0.0030), (0.0055, 0.4640 + 0.0160 * i, 0.0030), (-0.0055, 0.4640 + 0.0160 * i, 0.0030)], 0.012, "bore", x=0.0200, axis="Z").rot("Y", a))
    for i in range(6):
        brake.cut(plate([(-0.0052, 0.5060), (0.0052, 0.5060), (0.0066, 0.5200), (-0.0066, 0.5200)], 0.012, "steel_park", x=0.0180, axis="Z").rot("Y", 60 * i + 30))

    # --- handguard with a stop for the left hand
    hand_form = StockForm(top=[(0.152, -0.0100), (0.372, -0.0100)], bottom=[(0.152, -0.0480), (0.180, -0.0510), (0.330, -0.0490), (0.372, -0.0440)], width=[(0.152, 0.0450), (0.26, 0.0470), (0.372, 0.0430)], mid=0.55, n_top=4.5, n_bot=3.0)
    guard = hand_form.mesh(0.152, 0.372, "camo", count=30, round_front=0.005)
    for s in (-1, 1):
        for i in range(5):
            guard.cut(plate([(0.186 + 0.0330 * i, -0.0330, 0.003), (0.204 + 0.0330 * i, -0.0330, 0.003), (0.210 + 0.0330 * i, -0.0200, 0.003), (0.192 + 0.0330 * i, -0.0200, 0.003)], 0.0028, "polymer", x=s * 0.0240))
    stop = plate([(0.3180, -0.0460), (0.3600, -0.0430), (0.3480, -0.0690, 0.007), (0.3330, -0.0720, 0.006)], 0.0115, "polymer").bevel(0.0022, 2)

    # --- rail with a ghost ring and a glowing front post
    rl = rail(-0.0600, 0.1500, 0.0280, "steel_park")
    rear = plate([(-0.0560, 0.0350), (-0.0260, 0.0350), (-0.0260, 0.0420, 0.002), (-0.0320, 0.0480, 0.003), (-0.0500, 0.0480, 0.003), (-0.0560, 0.0420, 0.002)], 0.0110, "steel_park").bevel(0.0010, 2)
    ring_path = np.array([(0.0096 * math.cos(a), -0.0410, SIGHT_Z + 0.0096 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 27)[:-1]])
    ring = sweep(ring_path, circle(0.0019, 8), "steel_park", up=(0, 1, 0), closed=True)
    neck = box(0, -0.0410, 0.0505, 0.0084, 0.0042, 0.0080, "steel_park").bevel(0.0007, 1)
    wings = [plate([(-0.0530, 0.0420), (-0.0290, 0.0420), (-0.0330, 0.0670, 0.005), (-0.0470, 0.0700, 0.005)], 0.0014, "steel_park", x=s * 0.0138).bevel(0.0006, 1) for s in (-1, 1)]
    tower = plate([(0.4100, 0.0120), (0.4420, 0.0120), (0.4360, 0.0440, 0.005), (0.4330, 0.0490, 0.003), (0.4210, 0.0490, 0.003), (0.4160, 0.0420, 0.006)], 0.0060, "steel_park").bevel(0.0010, 2)
    tower.cut(plate([(0.4200, 0.0210, 0.003), (0.4340, 0.0210, 0.003), (0.4310, 0.0390, 0.003), (0.4220, 0.0390, 0.003)], 0.02, "steel_park"))
    fears = [plate([(0.4190, 0.0460), (0.4360, 0.0460), (0.4340, 0.0690, 0.005), (0.4230, 0.0690, 0.005)], 0.0012, "steel_park").rot("Y", s * 9, (0, 0, 0.046)).move(s * 0.0050, 0, 0).bevel(0.0005, 1) for s in (-1, 1)]
    post = box(0, 0.4280, 0.0540, 0.0024, 0.0060, 0.0160, "steel_park").bevel(0.0004, 1)
    fibre = tube(0.4200, 0.4360, 0.0019, seg=12, mat="glow_red").move(z=SIGHT_Z - 0.0006)

    # --- shoulder stock
    form = StockForm(top=[(-0.345, -0.0020), (-0.32, 0.0060), (-0.22, 0.0080), (-0.150, 0.0060), (-0.110, 0.0000), (-0.078, -0.0020)], bottom=[(-0.345, -0.1320), (-0.32, -0.1340), (-0.27, -0.1060), (-0.200, -0.0660), (-0.140, -0.0440), (-0.078, -0.0400)],
                     width=[(-0.345, 0.0440), (-0.28, 0.0420), (-0.16, 0.0360), (-0.078, 0.0380)], mid=0.6, n_top=3.0, n_bot=3.0)
    stock = form.mesh(-0.345, -0.078, "camo", tol=0.0006)
    stock.cut(plate([(-0.312, -0.0300, 0.008), (-0.212, -0.0240, 0.010), (-0.196, -0.0370, 0.008), (-0.250, -0.0700, 0.012), (-0.312, -0.1030, 0.008)], 0.05, "camo", seg=5)).bevel(0.0020, 2, 40)
    butt = pad(form, -0.345, 0.026, "rubber", grow=0.0016, bulge=0.003, grooves=4)
    cheek = StockForm(top=[(-0.300, 0.0150), (-0.285, 0.0190), (-0.190, 0.0190), (-0.172, 0.0140)], bottom=[(-0.300, 0.0010), (-0.172, 0.0010)], width=[(-0.300, 0.0330), (-0.172, 0.0310)], mid=0.4, n_top=2.3, n_bot=4).mesh(-0.300, -0.172, "rubber", count=24, round_front=0.004, round_rear=0.004)
    qd = lathe([(0, 0), (0, 0.0070), (0.0016, 0.0066), (0.0016, 0.0042), (0.0004, 0.0038), (0.0004, 0)], 20, "steel_park").rot("Z", 90).move(-0.0182, -0.1300, -0.0200)

    g.part("Body", rec, *ribs, well, frame, grip, *pins, selector, bar, jacket, cage, gas, gas_block, brake, guard, stop, rl, rear, ring, neck, *wings, tower, *fears, post, stock, butt, cheek, qd)
    g.part("Glow", fibre)
    g.part("Trigger", trigger(0.004, -0.0490, 0.0290, 0.0068, "steel_park", curve=0.006), pivot=(0, 0.004, -0.0490))
    bolt = plate([(0.0300, -0.0040), (0.1100, -0.0040), (0.1100, 0.0200, 0.002), (0.0300, 0.0200, 0.002)], 0.0060, "steel_bare", x=0.0115).bevel(0.0012, 2)
    groove = box(0.0178, 0.0620, 0.0080, 0.0020, 0.0440, 0.0060, "steel_bare")
    bolt.cut(groove)
    stub = box(-0.0210, 0.0960, 0.0110, 0.0080, 0.0140, 0.0058, "steel_bare").bevel(0.0008, 1)
    knob = lathe([(0, 0), (0, 0.0062), (0.0020, 0.0076), (0.0170, 0.0082), (0.0240, 0.0076), (0.0265, 0.0050), (0.0265, 0)], 20, "polymer").rot("Z", 90).move(-0.0240, 0.0960, 0.0110)
    g.part("Bolt", bolt, stub, knob)

    # --- drum with its tower and the top shell
    top = box(0, 0.0780, -0.0530, 0.0320, 0.0760, 0.0300, "polymer").bevel(0.0016, 2)
    first = shotshell(seg=16).move(0, 0.0430, -0.0330)
    g.part("Drum", *drum(0.0380, 0.1180, 0.0560), top, first, pivot=(0, 0.1180, -0.0440))

    # --- markers and hands
    g.marker("Muzzle", (0, 0.516, 0))
    g.marker("Eject", (0.026, 0.0700, 0.0080), (1, -0.15, 0.35))
    g.marker("Sight", (0, -0.330, SIGHT_Z))
    g.hold("grip", "R", center=(0.001, -0.0700, -0.0880), axis=(-0.06, 0.35, 0.93), palm=(-0.96, 0.0, -0.22), radius=0.0210, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.255, -0.0290), axis=(-0.36, 0.93, 0.0), palm=(0.24, 0.0, 0.97), radius=0.0245, pose="pose_forend")
    g.hold("drum", "L", part="Drum", center=(0, 0.0800, -0.1330), axis=(0.05, 0.86, 0.50), palm=(0.62, -0.10, 0.78), radius=0.0440, pose="pose_forend", spread=0.45)
    g.hold("charge", "L", part="Bolt", center=(-0.0400, 0.0960, 0.0110), axis=(0.55, 0.20, 0.81), palm=(0.30, 0.88, -0.35), radius=0.0100, pose="pose_pinch")
    g.hold("charge_off", "L", center=(-0.0600, 0.0150, 0.0160), axis=(0.55, 0.20, 0.81), palm=(0.30, 0.88, -0.35), radius=0.0100, pose="pose_pinch")

    # --- surface
    g.paint = {
        "camo": {"colors": ("#a79d78", "#64704a", "#332d22", "#cdbf96"), "wear": 0.55, "scale": 26.0},
        "polymer": {"color": "#26282a", "stipple": 0.7, "wear": 0.45},
        "steel_park": {"wear": 0.55, "rough": 0.52},
        "rubber": {"color": "#1c1b1a"},
        "damage": {"fine": 700, "deep": 110, "dents": 50},
    }
    dots = lambda s: ((np.mod(s.p[:, 1] * 260, 1) < 0.5) & (np.mod(s.p[:, 2] * 260, 1) < 0.5) & (s.p[:, 1] < -0.046) & (s.p[:, 2] < -0.060)).astype(np.float32) * 0.8
    g.features += [
        Mask(dots, ("polymer",), None, 0.75, None, -0.00035),
        Lettering("BULWARK", (-0.0060, 0.0190), 0.0095, "left", "stencil", depth=0.0, color="#1b1a16", rough=0.8, alpha=0.85, mats=("camo",), worn=0.35, spacing=0.10),
        Lettering("BULWARK", (-0.0060, 0.0190), 0.0095, "right", "stencil", depth=0.0, color="#1b1a16", rough=0.8, alpha=0.85, mats=("camo",), worn=0.35, spacing=0.10),
        Lettering("KESTREL WORKS  12 GA", (0.0900, -0.0540), 0.0036, "left", "sans", depth=0.0, color="#1b1a16", rough=0.8, alpha=0.8, mats=("camo",), spacing=0.08),
        Lettering("8", (0.0, 0.0), 0.001, "left", "sans", mats=("steel_park",)),
    ]
    g.features.pop()
    animate(g)
    g.view = {"hip": {"pos": (0.138, 0.300, -0.140), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 32.0}
    return g
