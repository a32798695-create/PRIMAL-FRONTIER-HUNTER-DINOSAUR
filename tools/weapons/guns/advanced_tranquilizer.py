"""Advanced Tranquilizer: an air repeater for smart darts. White composite with orange, a carbon air bottle as the butt, a revolving drum with five glowing darts, a display for the shooter."""
import math

import numpy as np

from gunkit import actions
from gunkit.curves import spline3
from gunkit.gun import Gun
from gunkit.mesh import box, circle, lathe, plate, sweep, tube
from gunkit.optics import _ribbed, scope, scope_ring
from gunkit.paint import Lettering, Mask
from gunkit.parts import rail, screw, trigger
from gunkit.stocks import StockForm, pistol_grip

SCOPE_Z = 0.0700
DRUM = (0, 0.1000, -0.0230)
DRUM_R = 0.0335
STEP = 72.0


def drum():
    """Two discs, a hub and five darts; the uppermost one lies in line with the barrel."""
    y0, y1 = 0.0600, 0.1400
    rear = lathe([(y0, 0), (y0, DRUM_R - 0.0012), (y0 + 0.0012, DRUM_R), (y0 + 0.0060, DRUM_R), (y0 + 0.0070, DRUM_R - 0.0010), (y0 + 0.0070, 0)], 40, "anodised")
    front = lathe([(y1 - 0.0080, 0), (y1 - 0.0080, DRUM_R - 0.0010), (y1 - 0.0070, DRUM_R), (y1 - 0.0012, DRUM_R), (y1, DRUM_R - 0.0012), (y1, 0)], 40, "anodised")
    for i in range(5):
        a = math.radians(90 + STEP * i)
        rear.cut(tube(y0 - 0.01, y0 + 0.02, 0.0070, seg=18, mat="anodised").move(0.0230 * math.cos(a), 0, 0.0230 * math.sin(a)))
        b = a + math.radians(STEP / 2)
        front.cut(tube(y1 - 0.02, y1 + 0.01, 0.0060, seg=14, mat="anodised").move((DRUM_R + 0.0010) * math.cos(b), 0, (DRUM_R + 0.0010) * math.sin(b)))
    out = [rear, front, _ribbed(y0 - 0.0050, y0 + 0.0010, 0.0100, 14, 0.0010, "paint:orange"), tube(y0, y1, 0.0108, seg=24, mat="paint:orange"),
           screw((0, y0 - 0.0050, 0), (0, -1, 0), 0.0036, 0.0010, "hex", "steel_bare", 10)]
    for i in range(5):
        a = math.radians(90 + STEP * i)
        x, z = 0.0230 * math.cos(a), 0.0230 * math.sin(a)
        seg = 16
        out.append(lathe([(0.0665, 0), (0.0665, 0.0046), (0.0700, 0.0062), (0.0750, 0.0062), (0.0755, 0.0050)], seg, "steel_bare").move(x, 0, z))
        out.append(tube(0.0755, 0.1130, 0.0056, seg=seg, mat="glow_dose").move(x, 0, z))
        out.append(tube(0.0930, 0.0952, 0.0059, seg=seg, mat="steel_bare").move(x, 0, z))
        out.append(lathe([(0.1125, 0.0050), (0.1130, 0.0062), (0.1180, 0.0062), (0.1230, 0.0032), (0.1290, 0.0013), (0.1330, 0.0011)], seg, "steel_bare").move(x, 0, z))
        out.append(lathe([(0.0560, 0), (0.0552, 0.0056), (0.0600, 0.0062), (0.0665, 0.0044), (0.0665, 0)], 14, "tuft").move(x, 0, z))
        b = a + math.radians(STEP / 2)
        out.append(tube(y0 + 0.004, y1 - 0.004, 0.0021, seg=8, mat="anodised").move(0.0300 * math.cos(b), 0, 0.0300 * math.sin(b)))
    for s in out:
        s.move(0, 0, DRUM[2])
    return out


SEGMENTS = {"4": "bcfg", "0": "abcdef", "8": "abcdefg", "2": "abged", "5": "afgcd"}


def digit(c, x, z, w, h, t):
    """One seven-segment figure as thin dark plates in front of a glowing screen (local axes: x right for the reader, z up)."""
    spots = {"a": (0, h / 2, w, t), "g": (0, 0, w, t), "d": (0, -h / 2, w, t), "b": (w / 2, h / 4, t, h / 2), "c": (w / 2, -h / 4, t, h / 2), "f": (-w / 2, h / 4, t, h / 2), "e": (-w / 2, -h / 4, t, h / 2)}
    return [box(-(x + spots[k][0]), 0.0043, z + spots[k][1], spots[k][2], 0.0003, spots[k][3], "bore") for k in SEGMENTS[c]]


def display():
    """Dose computer on the left shoulder; its face looks at the eye of the shooter."""
    case = box(0, 0, 0, 0.0370, 0.0080, 0.0280, "polymer").bevel(0.0016, 2)
    glass = box(0, 0.0040, 0.0005, 0.0310, 0.0004, 0.0215, "glow_screen")
    parts = [case, glass] + digit("4", -0.0088, 0.0034, 0.0042, 0.0090, 0.0011) + digit("8", -0.0005, 0.0034, 0.0042, 0.0090, 0.0011)
    parts.append(box(0.0046, 0.0043, -0.0008, 0.0012, 0.0003, 0.0012, "bore"))
    for i in range(5):
        parts.append(box(-(-0.0112 + 0.0044 * i), 0.0043, -0.0072, 0.0030, 0.0003, 0.0034, "bore"))
    parts += [box(-0.0095, 0.0043, 0.0060 - 0.0026 * i, 0.0052 - 0.0012 * i, 0.0003, 0.0011, "bore") for i in range(3)]
    parts += [lathe([(0.0030, 0), (0.0052, 0), (0.0052, 0.0013), (0.0046, 0.0017), (0.0030, 0.0017)], 10, "paint:orange").move(x, 0, -0.0123) for x in (-0.009, 0.0, 0.009)]
    for p in parts:
        p.rot("X", 20).rot("Z", 157).move(-0.0345, -0.0330, 0.0440)
    arm = box(-0.0200, -0.0290, 0.0350, 0.0200, 0.0120, 0.0060, "anodised").bevel(0.0012, 1)
    return parts + [arm]


def animate(g):
    actions.common(g, raise_len=0.50, weight=0.9)
    # the drum turns one dart further behind the shot; it looks the same after a fifth of a turn, so the jump back is not visible
    c = actions.fire(g, 0.62)
    c.part("Drum", 0.0).part("Drum", 0.16).part("Drum", 0.44, rot=(0, STEP + 5, 0), ease="io").part("Drum", 0.52, rot=(0, STEP, 0)).part("Drum", 0.600, rot=(0, STEP, 0)).part("Drum", 0.601)
    c.cue(0.20, "action").kick(0.45, (0, 0, 0), (0.15, 0.5, 0), 12, 20)

    c = g.clip("reload", 2.4)
    actions.swap_magazine(c, 0.30, 0.44, 0.72, 0.80, 1.22, 1.38, 1.96, ((-0.100, -0.050, -0.260), (-10, 30, -30)), hold="drum", part="Drum", rock=(0, 16, 0), slip=(-0.010, 0, -0.030),
                          arc=(-0.040, -0.012, -0.030), via=((-0.105, 0.000, -0.045), (-6, 34, -22)))
    c.hand("L", 1.50, "drum").hand("L", 1.62, "slap", ease="io")
    c.part("Drum", 1.60).part("Drum", 1.98, rot=(0, -2 * STEP, 0), ease="out").part("Drum", 2.20, rot=(0, -2 * STEP, 0)).part("Drum", 2.201)
    c.cue(0.36, "action").cue(1.64, "close")
    c.body(0.0).body(0.32, (-0.038, -0.006, 0.040), (11, 30, 12)).body(0.62, (-0.036, -0.006, 0.044), (12, 33, 12)).body(1.20, (-0.038, -0.006, 0.041), (11, 30, 13)).body(1.40, (-0.037, -0.006, 0.046), (13, 29, 12))
    c.body(1.64, (-0.030, -0.006, 0.036), (10, 24, 10)).body(1.98, (-0.008, -0.004, 0.006), (2.5, 7, 3)).body(2.20, (0, 0.002, -0.001), (-0.5, -0.8, 0)).body(2.4)


def build():
    g = Gun("advanced_tranquilizer")

    # --- composite shell with an open bay for the drum
    shell = plate([(-0.1080, -0.0360, 0.010), (-0.1080, 0.0150, 0.014), (-0.0720, 0.0290, 0.014), (0.1520, 0.0290, 0.010), (0.1740, 0.0160, 0.008), (0.1740, -0.0400, 0.012), (0.1520, -0.0590, 0.010), (0.0420, -0.0590, 0.006),
                   (0.0420, -0.0460, 0.004), (-0.0700, -0.0460, 0.012)], 0.0225, "paint").bevel(0.0046, 3)
    shell.cut(box(0, DRUM[1], -0.0300, 0.08, 0.0860, 0.0850, "polymer"))
    shell.bevel(0.0009, 1, 50)
    spine = plate([(0.0500, 0.0105), (0.1500, 0.0105), (0.1500, 0.0150), (0.0500, 0.0150)], 0.0170, "polymer").bevel(0.0008, 1)
    vents = [box(s * 0.0226, -0.0880 + 0.0085 * i, -0.0080, 0.0014, 0.0038, 0.0220, "paint:orange").bevel(0.0005, 1).rot("X", -18, (0, -0.0880 + 0.0085 * i, -0.0080)) for s in (-1, 1) for i in range(4)]
    bolts_ = [screw((s * 0.0224, y, z), (s, 0, 0), 0.0032, 0.0008, "hex", "steel_park", 10) for s in (-1, 1) for y, z in ((-0.0520, -0.0340), (0.0480, 0.0190), (0.1580, 0.0140), (0.1580, -0.0440))]
    frame = plate([(-0.0560, -0.0440), (0.0500, -0.0440), (0.0500, -0.0800, 0.008), (0.0420, -0.0870, 0.008), (-0.0180, -0.0870, 0.012), (-0.0380, -0.0680, 0.010), (-0.0560, -0.0580, 0.004)], 0.0090, "polymer")
    frame.cut(plate([(-0.0300, -0.0470, 0.004), (0.0420, -0.0470, 0.004), (0.0420, -0.0780, 0.006), (0.0370, -0.0826, 0.006), (-0.0150, -0.0826, 0.010), (-0.0300, -0.0650, 0.008)], 0.03, "polymer")).bevel(0.0014, 2)
    grip = pistol_grip((-0.0510, -0.0440), (-0.0840, -0.1360), 0.0330, 0.0345, 0.0480, 0.0505, "rubber", swell=0.0035, finger=0.0020)
    heel = pistol_grip((-0.0826, -0.1330), (-0.0850, -0.1400), 0.0360, 0.0350, 0.0530, 0.0520, "paint:orange")

    # --- barrel: orange core in a slotted black sleeve, fat white silencer
    core = tube(0.160, 0.460, 0.0128, seg=26, mat="paint:orange")
    sleeve_ = lathe([(0.170, 0.0146), (0.170, 0.0166), (0.1705, 0.0170), (0.4555, 0.0170), (0.456, 0.0166), (0.456, 0.0146), (0.170, 0.0146)], 34, "anodised", mats=["anodised"] * 5 + ["bore"])
    for i in range(6):
        y = 0.1960 + 0.0420 * i
        for a in (-60, 0, 60):
            yy = y + (0.021 if a == 0 else 0.0)
            if yy < 0.44:
                sleeve_.cut(plate([(-0.0040, yy - 0.0140, 0.0038), (0.0040, yy - 0.0140, 0.0038), (0.0040, yy + 0.0140, 0.0038), (-0.0040, yy + 0.0140, 0.0038)], 0.010, "anodised", x=0.0200, axis="Z").rot("Y", a))
    can = lathe([(0.446, 0), (0.446, 0.0170), (0.449, 0.0198), (0.452, 0.0205), (0.548, 0.0205), (0.551, 0.0198), (0.551, 0)], 36, "paint")
    ring = lathe([(0.456, 0.0200), (0.456, 0.0210), (0.463, 0.0210), (0.463, 0.0200)], 36, "paint:orange")
    nose = lathe([(0.550, 0), (0.550, 0.0192), (0.5510, 0.0198), (0.566, 0.0198), (0.569, 0.0180), (0.569, 0.0078), (0.540, 0.0070), (0.540, 0)], 36, "anodised", mats=["anodised"] * 5 + ["bore"] * 2)
    for i in range(6):
        nose.cut(box(0, 0.5610, 0.0205, 0.0060, 0.0100, 0.0040, "anodised").rot("Y", 60 * i + 30))

    # --- fore-end: white shell, rubber grip, orange edge
    form = StockForm(top=[(0.170, -0.0080), (0.350, -0.0080)], bottom=[(0.170, -0.0580), (0.200, -0.0570), (0.300, -0.0470), (0.350, -0.0380)], width=[(0.170, 0.0440), (0.25, 0.0440), (0.350, 0.0380)], mid=0.6, n_top=4.5, n_bot=3.0)
    fore = form.mesh(0.172, 0.350, "paint", count=26, round_front=0.006)
    wrap = StockForm(top=[(0.170, -0.0180), (0.350, -0.0160)], bottom=[(0.170, -0.0594), (0.200, -0.0584), (0.300, -0.0484), (0.350, -0.0394)], width=[(0.170, 0.0464), (0.25, 0.0464), (0.350, 0.0404)], mid=0.55, n_top=4.5, n_bot=3.0)
    rubber = wrap.mesh(0.196, 0.326, "rubber", count=24, round_front=0.004, round_rear=0.004)
    for i in range(8):
        for side in (-1, 1):
            rubber.cut(box(side * 0.0240, 0.2080 + 0.0150 * i, -0.0370, 0.0050, 0.0034, 0.0200, "rubber"))
    lip = form.mesh(0.349, 0.354, "paint:orange", count=3).scale(0.94, 1, 0.94)

    # --- the bottle, its regulator and the shoulder pad on a strut
    BZ = -0.0300
    bottle = lathe([(-0.1300, 0), (-0.1300, 0.0110), (-0.1360, 0.0120), (-0.1440, 0.0200), (-0.1540, 0.0262), (-0.1680, 0.0290), (-0.3250, 0.0290), (-0.3330, 0.0270), (-0.3380, 0.0220), (-0.3390, 0)][::-1], 40, "carbon").move(z=BZ)
    bands = [lathe([(y, 0.0286), (y, 0.0297), (y + w, 0.0297), (y + w, 0.0286)], 40, m).move(z=BZ) for y, w, m in ((-0.2280, 0.0340, "paint"), (-0.1900, 0.0050, "paint:orange"), (-0.2370, 0.0050, "paint:orange"))]
    regulator = lathe([(-0.1360, 0), (-0.1360, 0.0150), (-0.1345, 0.0165), (-0.1150, 0.0165), (-0.1120, 0.0190), (-0.1040, 0.0190), (-0.1040, 0)], 8, "steel_satin").bevel(0.0010, 1).move(z=BZ)
    valve = _ribbed(0.0, 0.0110, 0.0088, 12, 0.0011, "paint:orange").rot("Z", 90).move(-0.0160, -0.1245, BZ)
    gauge = lathe([(0, 0), (0, 0.0100), (0.0010, 0.0110), (0.0075, 0.0110), (0.0084, 0.0102), (0.0072, 0.0090), (0.0072, 0)], 24, "steel_satin", mats=["steel_satin"] * 5 + ["bone"]).rot("X", 62).rot("Z", 170).move(0, -0.1250, BZ + 0.0230)
    stem = tube(0, 0.0120, 0.0040, seg=10, mat="steel_satin").rot("X", 90).move(0, -0.1250, BZ + 0.0140)
    cup = lathe([(-0.3440, 0), (-0.3440, 0.0270), (-0.3420, 0.0310), (-0.3160, 0.0312), (-0.3150, 0.0300), (-0.3150, 0.0285)], 36, "polymer").move(z=BZ)
    back = plate([(-0.3440, 0.0060, 0.008), (-0.3340, 0.0060, 0.004), (-0.3340, -0.1120, 0.004), (-0.3440, -0.1160, 0.008)], 0.0160, "polymer").bevel(0.0020, 2)
    pad_ = plate([(-0.3620, -0.0020, 0.012), (-0.3430, 0.0080, 0.005), (-0.3430, -0.1180, 0.005), (-0.3600, -0.1120, 0.014), (-0.3560, -0.0560, 0.06)], 0.0185, "rubber").bevel(0.0040, 2)
    for i in range(7):
        pad_.cut(box(0, -0.3625, -0.0160 - 0.0140 * i, 0.05, 0.0100, 0.0022, "rubber"))
    strut = sweep(spline3([(0, -0.3400, -0.0980), (0, -0.2700, -0.0900), (0, -0.1750, -0.0760), (0, -0.0900, -0.0440)], 22), circle(0.0066, 12), "anodised")
    clamp = box(0, -0.2100, -0.0690, 0.0120, 0.0160, 0.0300, "polymer").bevel(0.0020, 2)
    hose = sweep(spline3([(0.0140, -0.1180, BZ + 0.0020), (0.0270, -0.1000, BZ - 0.0010), (0.0300, -0.0600, -0.0250), (0.0290, -0.0100, -0.0200), (0.0265, 0.0250, -0.0160), (0.0190, 0.0330, -0.0150)], 30), circle(0.0032, 10), "paint:orange")
    nuts = [lathe([(0, 0), (0, 0.0052), (0.0070, 0.0052), (0.0070, 0)], 6, "brass").bevel(0.0004, 1).rot("Z", a).move(*p) for a, p in ((-50, (0.0130, -0.1185, BZ + 0.0020)), (-250, (0.0270, 0.0210, -0.0166)))]
    whip = sweep(spline3([(0.0250, 0.1380, 0.0180), (0.0262, 0.1390, 0.0500), (0.0290, 0.1440, 0.0900), (0.0330, 0.1520, 0.1240)], 14), circle(0.0011, 7), "rubber")
    whip_base = lathe([(0, 0), (0, 0.0040), (0.0120, 0.0034), (0.0160, 0.0016), (0.0160, 0)], 12, "anodised").rot("X", 90).move(0.0250, 0.1380, 0.0100)
    tip = lathe([(0, 0), (0.0008, 0.0024), (0.0050, 0.0026), (0.0066, 0.0014), (0.0070, 0)], 12, "paint:orange").rot("X", 78).move(0.0330, 0.1520, 0.1225)

    # --- scope
    rl = rail(-0.0480, 0.1500, 0.0280, "anodised")
    glass, lens = scope(-0.1100, 0.2700, SCOPE_Z, tube_r=0.0150, obj_r=0.0232, oc_r=0.0212, obj_len=0.075, oc_len=0.060, turret_y=0.0420, turret_h=0.0140, turret_r=0.0130, seg=32, ring_y=(0.0060, 0.0860), ring_z=0.0340,
                        trim="paint:orange")

    g.part("Body", shell, spine, *vents, *bolts_, frame, grip, heel, core, sleeve_, can, ring, nose, fore, rubber, lip, bottle, *bands, regulator, valve, gauge, stem, cup, back, pad_, strut, clamp, hose, *nuts,
           whip, whip_base, tip, rl, glass, *display())
    g.part("Lens", lens)
    g.part("Trigger", trigger(0.008, -0.0470, 0.0290, 0.0068, "paint:orange", curve=0.006), pivot=(0, 0.008, -0.0470))
    g.part("Drum", *drum(), pivot=DRUM)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.570, 0))
    g.marker("Eject", (0.030, 0.1000, -0.0100), (1, 0, 0.3))
    g.marker("Sight", (0, -0.200, SCOPE_Z))
    g.hold("grip", "R", center=(0.001, -0.0680, -0.0860), axis=(-0.06, 0.35, 0.93), palm=(-0.96, 0.0, -0.22), radius=0.0210, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.262, -0.0330), axis=(-0.36, 0.93, 0.0), palm=(0.24, 0.0, 0.97), radius=0.0235, pose="pose_forend")
    g.hold("drum", "L", part="Drum", center=(0, 0.0980, -0.0330), axis=(0.05, 0.86, 0.50), palm=(0.62, -0.10, 0.78), radius=0.0320, pose="pose_forend", spread=0.25)
    g.hold("slap", "L", center=(-0.0060, 0.0980, -0.0420), axis=(0.05, 0.86, 0.50), palm=(0.62, -0.10, 0.78), radius=0.0340, pose="pose_forend", spread=0.6)

    # --- surface
    g.paint = {
        "paint": {"color": "#dcd8cc", "wear": 0.34, "rough": 0.42, "under": "#8f9092", "under_metal": 0.0, "dust": 0.5},
        "paint:orange": {"color": "#d9571e", "wear": 0.35, "rough": 0.45},
        "polymer": {"color": "#232527", "stipple": 0.5},
        "rubber": {"color": "#1b1b1c"},
        "bone": {"color": "#efe9d8"},
        "tuft": {"color": "#e2662a"},
        "anodised": {"wear": 0.28},
        "damage": {"fine": 520, "deep": 55, "dents": 30},
    }
    stripes = lambda s: ((np.mod((s.p[:, 1] + s.p[:, 2] * 0.8) * 95, 1) < 0.5) & (s.p[:, 1] > 0.1535) & (s.p[:, 1] < 0.1700) & (np.abs(s.n[:, 0]) > 0.6)).astype(np.float32)
    line = lambda s: ((np.abs(s.p[:, 2] + 0.0265) < 0.0011) & (s.p[:, 1] < 0.0500) & (np.abs(s.n[:, 0]) > 0.6)).astype(np.float32)
    knurl = lambda s: ((np.mod(s.p[:, 1] * 250, 1) < 0.5) & (np.mod(s.p[:, 2] * 250, 1) < 0.5) & (s.p[:, 1] < -0.040) & (s.p[:, 1] > -0.13) & (s.p[:, 2] < -0.060)).astype(np.float32) * 0.8
    g.features += [
        Mask(stripes, ("paint",), "#1d1d1e", 0.5), Mask(line, ("paint",), "#d9571e", 0.45), Mask(knurl, ("rubber",), None, 0.8, None, -0.00035),
        Lettering("MERIDIAN BIO", (-0.0060, -0.0060), 0.0078, "left", "sans", depth=0.0, color="#1d1d1e", rough=0.5, alpha=0.95, mats=("paint",), spacing=0.10),
        Lettering("SMART DART  MODEL 5", (-0.0060, -0.0170), 0.0042, "left", "sans", depth=0.0, color="#1d1d1e", rough=0.5, alpha=0.9, mats=("paint",), spacing=0.08),
        Lettering("MERIDIAN BIO", (-0.0060, 0.0080), 0.0078, "right", "sans", depth=0.0, color="#1d1d1e", rough=0.5, alpha=0.95, mats=("paint",), spacing=0.10),
        Lettering("SEDATE  TRACK  RELEASE", (-0.0060, -0.0350), 0.0036, "left", "sans", depth=0.0, color="#d9571e", rough=0.5, alpha=0.95, mats=("paint",), spacing=0.10),
        Lettering("AIR 250 BAR", (-0.2110, BZ + 0.0020), 0.0072, "left", "stencil", depth=0.0, color="#1d1d1e", rough=0.5, alpha=0.9, mats=("paint",), rotate=90, spacing=0.08),
        Lettering("MB-5", (0.5050, 0.0), 0.0120, "left", "sans", depth=0.0, color="#1d1d1e", rough=0.5, alpha=0.9, mats=("paint",), spacing=0.10),
        Lettering("MB-5", (0.5050, 0.0), 0.0120, "right", "sans", depth=0.0, color="#1d1d1e", rough=0.5, alpha=0.9, mats=("paint",), spacing=0.10),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.134, 0.290, -0.134), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 30.0}
    return g
