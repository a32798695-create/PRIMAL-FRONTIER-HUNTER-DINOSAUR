"""Precision Rifle: laminated thumbhole stock, stainless fluted barrel with a brake, folded bipod, rail-mounted six-power scope."""
import numpy as np

from gunkit import actions, bolts
from gunkit.curves import spline3
from gunkit.gun import Gun
from gunkit.mesh import aim_y_to, box, circle, lathe, plate, sweep, tube
from gunkit.optics import _ribbed, scope, scope_ring
from gunkit.paint import Lettering, Mask
from gunkit.parts import barrel, box_magazine, cartridge, fluted_barrel, muzzle_brake, rail, screw, trigger, trigger_guard
from gunkit.stocks import StockForm, butt_cut, pad

SCOPE_Z = 0.0590
TRAVEL = 0.084
LIFT = -62.0


def stock_form():
    return StockForm(
        top=[(-0.335, -0.0330), (-0.28, -0.0310), (-0.20, -0.0310), (-0.165, -0.0325), (-0.135, -0.0300), (-0.10, -0.0200), (-0.060, -0.0090), (-0.030, -0.0055), (0.0, -0.0050), (0.30, -0.0040), (0.350, -0.0060)],
        bottom=[(-0.335, -0.1660), (-0.30, -0.1620), (-0.25, -0.1410), (-0.208, -0.1260), (-0.184, -0.1310), (-0.162, -0.1420), (-0.138, -0.1440), (-0.116, -0.1350), (-0.098, -0.1070), (-0.078, -0.0760),
                (-0.057, -0.0600), (-0.035, -0.0545), (0.13, -0.0520), (0.18, -0.0480), (0.30, -0.0460), (0.350, -0.0420)],
        width=[(-0.335, 0.0440), (-0.22, 0.0420), (-0.15, 0.0400), (-0.11, 0.0400), (-0.060, 0.0470), (0.0, 0.0510), (0.13, 0.0520), (0.22, 0.0560), (0.31, 0.0560), (0.350, 0.0500)],
        mid=[(-0.335, 0.55), (-0.14, 0.50), (-0.05, 0.62), (0.0, 0.70), (0.35, 0.62)],
        n_top=[(-0.335, 2.8), (-0.13, 2.4), (-0.06, 2.8), (-0.03, 4.6), (0.35, 4.6)],
        n_bot=[(-0.335, 2.8), (-0.15, 2.4), (-0.04, 2.8), (0.05, 3.4), (0.20, 4.6), (0.35, 4.6)])


def animate(g):
    actions.common(g, raise_len=0.70, lower_len=0.38, weight=1.3)
    actions.fire(g, 0.22)
    actions.bolt_action(g, 1.22, speed=0.84, travel=TRAVEL, lift=LIFT)
    c = g.clip("reload", 3.0)
    actions.swap_magazine(c, 0.30, 0.40, 0.66, 0.76, 1.08, 1.24, 1.62, ((-0.080, -0.060, -0.270), (-22, 0, -18)), rock=(-7, 0, 0), slip=(0, 0.002, -0.014))
    opened, shut = actions.bolt_cycle(g, c, t0=1.42, speed=0.92, travel=TRAVEL, lift=LIFT)
    c.hand("R", min(shut + 0.24, 2.72), "grip", arc=(0.018, 0, 0.004))
    c.body(0.0).body(0.32, (-0.030, -0.012, 0.026), (9, 24, 7)).body(0.60, (-0.028, -0.012, 0.030), (10, 26, 7)).body(1.10, (-0.030, -0.012, 0.030), (9, 24, 7)).body(1.26, (-0.029, -0.012, 0.033), (10.5, 23, 7))
    c.body(1.66, (-0.006, -0.004, 0.004), (2.2, 6, 2)).body(opened, (-0.006, -0.012, -0.004), (3.0, 8, 2)).body(shut, (0, 0.003, -0.004), (0, 4, 0.5)).body(2.74, (0, 0.001, 0), (-0.4, -0.6, 0)).body(3.0)


def bipod(y, z):
    """Folded forwards under the fore-end."""
    parts = [box(0, y, z - 0.0060, 0.0300, 0.0300, 0.0120, "anodised").bevel(0.0022, 2), box(0, y + 0.0030, z - 0.0145, 0.0400, 0.0150, 0.0110, "anodised").bevel(0.0025, 2)]
    parts.append(screw((0, y - 0.0080, z - 0.0118), (0, 0, -1), 0.0050, 0.0016, "hex", "steel_bare", 10))
    for s in (-1, 1):
        a, b = np.array([s * 0.0190, y + 0.006, z - 0.0150]), np.array([s * 0.0235, y + 0.245, z - 0.0075])
        d = (b - a) / np.linalg.norm(b - a)
        L = np.linalg.norm(b - a)
        prof = [(0, 0), (0, 0.0052), (0.002, 0.0060), (L * 0.60, 0.0060), (L * 0.605, 0.0074), (L * 0.66, 0.0074), (L * 0.665, 0.0042), (L * 0.90, 0.0042), (L * 0.905, 0.0066), (L * 0.985, 0.0074), (L, 0.0060), (L, 0)]
        mats = ["anodised"] * 6 + ["steel_bare"] * 1 + ["rubber"] * 4
        parts.append(aim_y_to(lathe(prof, 16, "anodised", mats=mats), a, d))
        parts.append(aim_y_to(_ribbed(0.018, 0.052, 0.0078, 9, 0.0010, "steel_park"), a, d))
        parts.append(screw(tuple(a + np.array([s * 0.0030, -0.001, 0])), (s, 0, 0), 0.0046, 0.0014, "slot", "steel_bare", 30))
    return parts


def build():
    g = Gun("precision_rifle")
    form = stock_form()

    # --- stock: one laminated block with a thumbhole, vents and an open barrel channel
    stock = form.mesh(-0.335, 0.350, "laminate", tol=0.0006, round_front=0.008)
    butt_cut(stock, -0.335, -0.100, slope=0.05, curve=0.003)
    hole = plate([(-0.101, -0.0440, 0.009), (-0.134, -0.0480, 0.014), (-0.170, -0.0560, 0.014), (-0.186, -0.0800, 0.013), (-0.176, -0.1000, 0.012), (-0.150, -0.0980, 0.018), (-0.122, -0.0740, 0.016)], 0.05, "laminate", seg=6)
    stock.cut(hole)
    stock.cut(box(0, 0.050, 0.006, 0.0350, 0.205, 0.042, "walnut_dark"), tube(0.12, 0.40, 0.0172, seg=26, mat="walnut_dark"))
    for i in range(4):
        y = 0.190 + 0.0335 * i
        stock.cut(plate([(y, -0.0290, 0.0045), (y + 0.0200, -0.0290, 0.0045), (y + 0.0240, -0.0190, 0.0045), (y + 0.0040, -0.0190, 0.0045)], 0.05, "laminate"))
    stock.bevel(0.0016, 2, 40)
    butt = pad(form, -0.335, 0.020, "rubber", grow=0.0004, bulge=0.0015, grooves=4, spacer="polymer", spacer_t=0.0060)
    butt_cut(butt, -0.335, -0.100, slope=0.05, curve=0.003)
    cheek_form = StockForm(top=[(-0.290, -0.0120), (-0.270, -0.0080), (-0.200, -0.0080), (-0.180, -0.0120)], bottom=[(-0.290, -0.0270), (-0.180, -0.0270)], width=[(-0.290, 0.0330), (-0.180, 0.0330)], mid=0.45, n_top=2.3, n_bot=3.5)
    cheek = cheek_form.mesh(-0.290, -0.180, "polymer", round_front=0.005, round_rear=0.005, count=26)
    posts = [tube(-0.050, -0.018, 0.0040, seg=12, mat="steel_bare").rot("X", 90).move(0, y, 0) for y in (-0.265, -0.205)]
    dial = _ribbed(0, 0.0070, 0.0095, 14, 0.0010, "anodised").rot("Z", -90).move(0.0190, -0.2350, -0.0500)

    # --- action with a rail over its whole length, port on the right
    rec = lathe([(-0.042, 0), (-0.042, 0.0162), (-0.0405, 0.0172), (0.148, 0.0172), (0.150, 0.0162), (0.150, 0)], 32, "anodised")
    rec.cut(tube(-0.06, 0.135, 0.0098, seg=22, mat="steel_bare"), box(0.0160, 0.058, 0.0050, 0.0240, 0.076, 0.0190, "anodised"), box(0, 0.056, -0.014, 0.0190, 0.080, 0.030, "bore"))
    rec.cut(box(0.0160, -0.0280, -0.0030, 0.0240, 0.0200, 0.0150, "anodised")).bevel(0.0008, 1)
    low = bolts.flats(-0.042, 0.148, 0.0150, -0.036, (0.016, 0.096, 0.0190), "anodised")
    rl = rail(-0.0380, 0.1480, 0.0155, "anodised")
    bed = plate([(-0.0400, 0.0120), (0.1490, 0.0120), (0.1490, 0.0160), (-0.0400, 0.0160)], 0.0076, "anodised").bevel(0.0006, 1)

    # --- barrel, stainless with flutes, and its brake
    shank = lathe([(0.146, 0), (0.146, 0.0152), (0.182, 0.0150), (0.205, 0.0135), (0.205, 0)], 30, "steel_satin")
    flu = fluted_barrel(0.204, 0.600, 0.0135, flutes=6, depth=0.0024, run_in=0.022, f0=0.262, f1=0.560, seg_per=6, mat="steel_satin", taper=0.88)
    brake = muzzle_brake(0.598, 0.0150, 0.062, 3, 0.0058, "anodised", slot_w=0.0070, seg=30)
    nut = lathe([(0.588, 0), (0.588, 0.0132), (0.5895, 0.0142), (0.597, 0.0142), (0.598, 0.0132), (0.598, 0)], 12, "anodised")

    # --- scope
    glass, lens = scope(-0.128, 0.352, SCOPE_Z, tube_r=0.0150, obj_r=0.0272, oc_r=0.0212, obj_len=0.090, oc_len=0.062, turret_y=0.052, side_focus=True, turret_h=0.019, turret_r=0.0140, ribs=18, seg=36)
    rings = [scope_ring(y, SCOPE_Z, 0.0150, 0.0232, "anodised", width=0.016) for y in (-0.0050, 0.1130)]
    ring_line = lathe([(0.217, 0.0270), (0.217, 0.02755), (0.2186, 0.02755), (0.2186, 0.0270), (0.217, 0.0270)], 36, "paint").move(z=SCOPE_Z)

    # --- underside
    bow = trigger_guard(0.030, -0.036, -0.0540, 0.0340, 0.0150, 0.0034, "anodised", tang=0.030)
    skirt = plate([(0.0080, -0.050), (0.1060, -0.050), (0.1040, -0.0600, 0.003), (0.0100, -0.0610, 0.003)], 0.0165, "anodised").bevel(0.0012, 2)
    skirt.cut(box(0, 0.056, -0.055, 0.0236, 0.0800, 0.03, "bore"))
    paddle = plate([(0.0070, -0.0560), (0.0155, -0.0560), (0.0140, -0.0730, 0.003), (0.0085, -0.0735, 0.002)], 0.0075, "anodised").bevel(0.0008, 1)
    hw = [screw((0, 0.122, -0.0525), (0, 0, -1), 0.0050, 0.0014, "hex", "steel_bare", 12), screw((0, -0.062, -0.0625), (0, -0.35, -1), 0.0050, 0.0014, "hex", "steel_bare", 40)]
    plaque = lathe([(0, 0), (0, 0.0085), (0.0008, 0.0080), (0.0008, 0)], 24, "steel_satin").rot("Z", 90).move(-0.0222, -0.300, -0.0950)
    swivel_rail = rail(0.245, 0.300, -0.0005, "anodised", w=0.0190).rot("Y", 180).move(0, 0, -0.0462)

    g.part("Body", stock, butt, cheek, *posts, dial, rec, low, rl, bed, shank, flu, brake, nut, glass, *rings, ring_line, bow, skirt, paddle, *hw, plaque, swivel_rail, *bipod(0.322, -0.0450))
    g.part("Lens", lens)
    g.part("Trigger", trigger(0.004, -0.0360, 0.0340, 0.0068, "steel_satin", curve=0.004), pivot=(0, 0.004, -0.0360))

    # --- bolt with a long ribbed knob
    body = bolts.bolt_body(-0.044, 0.118, 0.0095, claw=False, flutes=5, root=(-0.040, -0.017))
    path = spline3([(0.006, -0.0275, -0.0020), (0.022, -0.0275, -0.0065), (0.0350, -0.0285, -0.0140), (0.0470, -0.0300, -0.0235)], 12)
    arm = sweep(path, circle(0.0048, 12), "steel_bare", scale=[1.25, 1.2, 1.12, 1.05, 1, 0.97, 0.94, 0.92, 0.9, 0.9, 0.95, 1.05])
    lean = np.array([0.80, -0.06, -0.60])
    grip = lathe([(0, 0), (0, 0.0058), (0.003, 0.0076), (0.006, 0.0080), (0.030, 0.0094), (0.036, 0.0090), (0.039, 0.0064), (0.039, 0)], 20, "polymer")
    for i in range(4):
        grip.cut(lathe([(0.0090 + i * 0.0055, 0.0078), (0.0090 + i * 0.0055, 0.011), (0.0108 + i * 0.0055, 0.011), (0.0108 + i * 0.0055, 0.0078), (0.0090 + i * 0.0055, 0.0078)], 20, "polymer"))
    aim_y_to(grip, (0.0455, -0.0299, -0.0225), lean)
    g.part("Bolt", body, arm, grip)
    g.part("Shroud", bolts.shroud(-0.0435, 0.034, 0.0132, mat="anodised", wing=None))

    # --- magazine
    mag = box_magazine(0.0180, 0.0935, -0.0320, 0.0620, 0.0222, "anodised", ribs=3, floor_mat="polymer")
    rounds = [cartridge(0.050, 0.0059, 0.0040, 0.022, seg=10).move(x, 0.0200, z) for x, z in ((0.0042, -0.0300), (-0.0042, -0.0375))]
    g.part("Mag", mag, *rounds, pivot=(0, 0.056, -0.0560))

    # --- markers and hands
    g.marker("Muzzle", (0, 0.661, 0))
    g.marker("Eject", (0.018, 0.050, 0.008), (1, -0.25, 0.45))
    g.marker("Sight", (0, -0.218, SCOPE_Z))
    knob = np.array([0.0455, -0.0299, -0.0225]) + lean / np.linalg.norm(lean) * 0.022
    g.hold("grip", "R", center=(0.002, -0.100, -0.0800), axis=(-0.08, 0.40, 0.91), palm=(-0.95, 0.0, -0.28), radius=0.0200, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.232, -0.0235), axis=(-0.36, 0.93, 0.0), palm=(0.20, 0.0, 0.98), radius=0.0255, pose="pose_forend")
    g.hold("knob", "R", part="Bolt", center=tuple(knob), axis=(0.25, 0.25, 0.93), palm=(-0.55, 0.80, 0.10), radius=0.0100, pose="pose_pinch")
    g.hold("mag", "L", part="Mag", center=(0, 0.0540, -0.0850), axis=(-0.30, 0.93, 0.20), palm=(0.28, 0.05, 0.96), radius=0.0180, pose="pose_forend")

    # --- surface
    g.paint = {
        "laminate": {"layers": ("#7b8186", "#33383c", "#7b8186", "#b8722c")},
        "steel_satin": {"color": "#a2a4a4", "rough": 0.34},
        "anodised": {"wear": 0.30},
        "polymer": {"color": "#232426", "wear": 0.3},
        "paint": {"color": "#c96a1e", "wear": 0.1, "dust": 0.1},
        "damage": {"fine": 450, "deep": 40, "dents": 20},
    }
    stipple = lambda s: ((np.hypot((s.p[:, 1] + 0.128) / 0.028, (s.p[:, 2] + 0.116) / 0.022) < 1) & (np.abs(s.p[:, 0]) > 0.006)).astype(np.float32) * (0.5 + 0.5 * np.sin(s.p[:, 1] * 2600) * np.sin(s.p[:, 2] * 2600))
    g.features += [
        Mask(stipple, ("laminate",), "#1d1f21", 0.75, None, -0.0003),
        Lettering("VANTAGE", (0.240, -0.0380), 0.0085, "left", "sans", depth=2e-4, color="#14161a", alpha=0.75, mats=("laminate",), spacing=0.22),
        Lettering("VANTAGE", (0.240, -0.0380), 0.0085, "right", "sans", depth=2e-4, color="#14161a", alpha=0.75, mats=("laminate",), spacing=0.22),
        Lettering("PR-6   .300 VTG", (0.110, -0.0030), 0.0032, "left", "sans", mats=("anodised",), color="#c3c6c8", alpha=0.8, spacing=0.10),
        Lettering("6x44", (0.140, 0.0), 0.0050, "top", "sans", mats=("anodised",), color="#d5d7d8", alpha=0.85, spacing=0.10),
        Lettering("6   8   10   12", (-0.0640, 0.0), 0.0030, "top", "mono", mats=("anodised",), color="#d5d7d8", alpha=0.8, rotate=90),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.134, 0.285, -0.128), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 26.0}
    return g
