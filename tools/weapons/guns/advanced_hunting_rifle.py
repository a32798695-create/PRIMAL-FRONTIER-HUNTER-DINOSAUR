"""Advanced Hunting Rifle: straight-pull carriage on a titanium frame, skeletonised carbon stock, slim fluted barrel, compact three-power scope with bronze trim."""
import numpy as np

from gunkit import actions
from gunkit.curves import spline3
from gunkit.gun import Gun
from gunkit.mesh import aim_y_to, box, circle, lathe, plate, sweep, tube
from gunkit.optics import scope, scope_ring
from gunkit.paint import Checkering, Lettering, Mask
from gunkit.parts import box_magazine, cartridge, fluted_barrel, knob, screw, trigger, trigger_guard
from gunkit.stocks import StockForm, butt_cut, pad, sleeve

SCOPE_Z = 0.0520
TRAVEL = 0.072


def stock_form():
    return StockForm(
        top=[(-0.335, -0.0235), (-0.27, -0.0185), (-0.205, -0.0205), (-0.168, -0.0285), (-0.138, -0.0335), (-0.108, -0.0290), (-0.080, -0.0195), (-0.058, -0.0135), (0.0, -0.0095), (0.15, -0.0065),
             (0.340, -0.0015)],
        bottom=[(-0.335, -0.1580), (-0.31, -0.1530), (-0.245, -0.1210), (-0.204, -0.1020), (-0.180, -0.1030), (-0.163, -0.1160), (-0.147, -0.1310), (-0.129, -0.1340), (-0.113, -0.1240), (-0.097, -0.0980),
                (-0.077, -0.0700), (-0.057, -0.0550), (-0.030, -0.0500), (0.02, -0.0490), (0.12, -0.0460), (0.20, -0.0390), (0.300, -0.0285), (0.328, -0.0275), (0.340, -0.0305)],
        width=[(-0.335, 0.0395), (-0.24, 0.0370), (-0.165, 0.0320), (-0.125, 0.0335), (-0.085, 0.0365), (-0.045, 0.0425), (0.05, 0.0440), (0.14, 0.0430), (0.25, 0.0350), (0.325, 0.0300), (0.340, 0.0330)],
        mid=[(-0.335, 0.55), (-0.13, 0.52), (-0.05, 0.66), (0.0, 0.72), (0.340, 0.72)],
        n_top=[(-0.335, 2.3), (-0.13, 2.1), (-0.06, 2.8), (-0.03, 4.0), (0.15, 4.0), (0.340, 3.0)],
        n_bot=[(-0.335, 2.2), (-0.14, 2.1), (-0.04, 2.5), (0.05, 2.7), (0.20, 2.2), (0.340, 2.0)])


def animate(g):
    actions.common(g, raise_len=0.55, weight=1.0)
    actions.fire(g, 0.18)
    back = (0, -TRAVEL, 0)
    c = g.clip("action", 0.80)
    # straight back, straight home: no turning of the wrist
    c.hand("R", 0.0, "grip").hand("R", 0.17, "knob", arc=(0.020, -0.006, 0.002)).hand("R", 0.52, "knob").hand("R", 0.74, "grip", arc=(0.014, 0, 0.002))
    c.part("Bolt", 0.0).part("Bolt", 0.185).part("Bolt", 0.315, back, ease="io").part("Bolt", 0.350, back).part("Bolt", 0.500, ease="slam")
    c.show("TopRound", 0.0, False).cue(0.205, "action").cue(0.305, "eject").cue(0.450, "close")
    c.kick(0.315, (0, -0.004, 0), (0.8, 0.3, 0), 10, 14).kick(0.500, (0, 0.004, 0), (-0.9, 0, 0), 10, 14)
    c.body(0.0).body(0.18, (0.001, 0.003, -0.003), (0.8, 2.6, 0.6)).body(0.33, (-0.002, -0.009, -0.004), (2.0, 4.2, 1.2)).body(0.51, (0, 0.003, -0.004), (-0.3, 2.0, 0.3)).body(0.66, (0, 0, 0.001), (-0.3, -0.5, 0)).body(0.80)

    c = g.clip("reload", 2.5)
    actions.swap_magazine(c, 0.26, 0.35, 0.58, 0.66, 0.98, 1.12, 1.50, ((-0.070, -0.070, -0.250), (-12, 0, -24)), slip=(0, 0, -0.018), arc=(-0.026, -0.008, -0.030))
    c.hand("R", 0.0, "grip").hand("R", 1.22, "grip").hand("R", 1.48, "knob", arc=(0.020, -0.006, 0.002)).hand("R", 1.90, "knob").hand("R", 2.18, "grip", arc=(0.016, 0, 0.002))
    c.part("Bolt", 0.0).part("Bolt", 1.52).part("Bolt", 1.68, back, ease="io").part("Bolt", 1.72, back).part("Bolt", 1.87, ease="slam")
    c.cue(1.55, "action").cue(1.82, "close").kick(1.68, (0, -0.004, 0), (0.8, 0.3, 0), 10, 14).kick(1.87, (0, 0.004, 0), (-0.9, 0, 0), 10, 14)
    c.show("TopRound", 0.0, False).show("TopRound", 1.13, True)
    c.body(0.0).body(0.28, (-0.036, -0.010, 0.030), (13, 20, 10)).body(0.56, (-0.034, -0.010, 0.034), (14, 23, 10)).body(1.00, (-0.036, -0.010, 0.032), (13, 20, 11)).body(1.14, (-0.035, -0.010, 0.037), (15, 19, 10))
    c.body(1.50, (-0.008, -0.004, 0.004), (2.4, 5, 2)).body(1.70, (-0.005, -0.010, -0.002), (2.6, 5, 1.6)).body(1.90, (0, 0.003, -0.003), (-0.2, 2, 0.3)).body(2.20, (0, 0.001, 0), (-0.4, -0.5, 0)).body(2.5)


def build():
    g = Gun("advanced_hunting_rifle")
    form = stock_form()

    # --- carbon stock with an open window below the comb
    stock = form.mesh(-0.335, 0.340, "carbon", tol=0.00055, round_front=0.005)
    butt_cut(stock, -0.335, -0.092, slope=0.06, curve=0.003)
    stock.cut(plate([(-0.306, -0.0560, 0.010), (-0.232, -0.0500, 0.010), (-0.206, -0.0600, 0.008), (-0.212, -0.0720, 0.008), (-0.250, -0.0905, 0.016), (-0.306, -0.1180, 0.009)], 0.05, "carbon", seg=6))
    stock.cut(box(0, 0.040, 0.008, 0.0300, 0.196, 0.040, "bore"), tube(0.12, 0.40, 0.0140, seg=24, mat="bore"))
    stock.bevel(0.0014, 2, 40)
    butt = pad(form, -0.335, 0.020, "rubber", grow=0.0003, bulge=0.0020, grooves=3, spacer="copper", spacer_t=0.0016)
    butt_cut(butt, -0.335, -0.092, slope=0.06, curve=0.003)
    cap = lathe([(-0.004, 0), (-0.004, 0.0145), (0.0010, 0.0152), (0.0036, 0.0138), (0.0046, 0)], 26, "titanium").scale(0.92, 1, 1.20).rot("X", -104).move(0, -0.1375, -0.1325)

    # --- titanium frame
    frame = plate([(-0.066, -0.0240, 0.004), (-0.058, -0.0030, 0.006), (0.056, -0.0010, 0.002), (0.062, 0.0060, 0.005), (0.150, 0.0050, 0.004), (0.150, -0.0300, 0.004), (-0.030, -0.0340, 0.006)], 0.0146,
                  "titanium").bevel(0.0022, 3)
    frame.cut(box(0, 0.030, 0.000, 0.0200, 0.150, 0.0140, "steel_bare"), box(0, 0.050, -0.020, 0.0190, 0.074, 0.040, "bore"))
    lines = [box(s * 0.0147, 0.045, -0.0070, 0.0010, 0.170, 0.0012, "bore") for s in (-1, 1)]
    frame.cut(*lines)
    chamber = lathe([(0.058, 0), (0.058, 0.0140), (0.060, 0.0152), (0.145, 0.0152), (0.166, 0.0122), (0.166, 0)], 30, "titanium")
    chamber.cut(tube(0.0, 0.10, 0.0074, seg=18, mat="bore"))
    flu = fluted_barrel(0.164, 0.585, 0.0120, flutes=6, depth=0.0021, run_in=0.022, f0=0.215, f1=0.545, seg_per=6, mat="anodised", taper=0.80)
    ring = lathe([(0.584, 0), (0.584, 0.0096), (0.5845, 0.0100), (0.5865, 0.0100), (0.587, 0.0096), (0.587, 0)], 26, "copper")
    muzzle = lathe([(0.5865, 0), (0.5865, 0.0092), (0.588, 0.0098), (0.612, 0.0098), (0.6135, 0.0088), (0.6135, 0.0066), (0.6122, 0.0048), (0.6118, 0.0042), (0.590, 0.0042), (0.590, 0)], 26, "titanium",
                   mats=["titanium"] * 7 + ["bore"] * 2)
    for a in range(3):
        muzzle.cut(box(0, 0.6015, 0.0098, 0.0090, 0.0035, 0.0016, "bore").rot("Y", a * 120 + 30))

    # --- scope straddling the chamber
    glass, lens = scope(-0.112, 0.272, SCOPE_Z, tube_r=0.0150, obj_r=0.0208, oc_r=0.0208, obj_len=0.062, oc_len=0.056, turret_y=0.030, turret_h=0.0115, turret_r=0.0135, ribs=16, trim="copper", seg=36)
    saddle = plate([(0.062, 0.0125), (0.150, 0.0125), (0.148, 0.0190, 0.003), (0.064, 0.0190, 0.003)], 0.0100, "titanium").bevel(0.0012, 2)
    saddle.cut(box(0, 0.106, 0.019, 0.05, 0.040, 0.0060, "titanium"))
    rings = [scope_ring(y, SCOPE_Z, 0.0150, 0.0180, "titanium", width=0.012) for y in (0.0725, 0.1060)]
    emitter = lathe([(0, 0), (0, 0.0098), (0.006, 0.0098), (0.0075, 0.0084), (0.0075, 0)], 22, "copper").rot("Z", 90).move(-0.0165, 0.030, SCOPE_Z)

    # --- underside
    bow = trigger_guard(0.030, -0.036, -0.0490, 0.0330, 0.0140, 0.0030, "titanium", tang=0.026)
    buttons = [lathe([(0, 0), (0, 0.0052), (0.0016, 0.0048), (0.0016, 0)], 18, "copper").rot("Z", -90 * s).move(s * 0.0205, 0.105, -0.0330) for s in (-1, 1)]
    safety = plate([(-0.0085, -0.082, 0.003), (0.0085, -0.082, 0.003), (0.0085, -0.064, 0.003), (-0.0085, -0.064, 0.003)], 0.0024, "copper", axis="Z").rot("X", 20, (0, -0.073, 0)).move(0, 0, -0.0135).bevel(0.0008, 2)
    hw = [screw((0, 0.128, -0.0445), (0, 0.08, -1), 0.0046, 0.0012, "torx", "titanium", 12), screw((0, 0.300, -0.0290), (0, 0.1, -1), 0.0044, 0.0012, "torx", "titanium", 12),
          screw((0, -0.300, float(form.bottom(-0.300)) + 0.0004), (0, 0.4, -1), 0.0044, 0.0012, "torx", "titanium", 30)]
    g.part("Body", stock, butt, cap, frame, chamber, flu, ring, muzzle, glass, saddle, *rings, emitter, bow, *buttons, safety, *hw)
    g.part("Lens", lens)
    g.part("Trigger", trigger(0.004, -0.0330, 0.0320, 0.0060, "copper", curve=0.006), pivot=(0, 0.004, -0.0330))

    # --- the carriage that slides over the frame, with a swept handle
    car = plate([(-0.074, -0.0020, 0.003), (-0.064, 0.0150, 0.010), (-0.030, 0.0190, 0.010), (0.056, 0.0178, 0.003), (0.056, 0.0000, 0.001), (-0.060, -0.0020, 0.002)], 0.0140, "titanium").bevel(0.0030, 3)
    for i in range(4):
        car.cut(*[box(s * 0.0140, 0.018 + i * 0.0075, 0.0085, 0.0018, 0.0032, 0.0120, "titanium").rot("X", -18, (0, 0.018 + i * 0.0075, 0.0085)) for s in (-1, 1)])
    head = lathe([(0.030, 0), (0.030, 0.0068), (0.056, 0.0068), (0.0575, 0.0056), (0.0575, 0)], 20, "steel_bare")
    path = spline3([(0.0120, -0.0200, 0.0080), (0.0230, -0.0215, 0.0060), (0.0320, -0.0250, -0.0020), (0.0400, -0.0300, -0.0140), (0.0455, -0.0335, -0.0235)], 14)
    arm = sweep(path, circle(0.0046, 12), "titanium", scale=[1.35, 1.25, 1.15, 1.08, 1.0, 0.97, 0.94, 0.92, 0.9, 0.9, 0.9, 0.9, 0.9, 0.95])
    lean = np.array([0.50, -0.25, -0.83])
    ball = aim_y_to(knob(0.0100, "copper"), (0.0453, -0.0334, -0.0230), lean)
    g.part("Bolt", car, head, arm, ball)

    # --- flush magazine
    mag = box_magazine(0.0150, 0.0855, -0.0180, 0.0345, 0.0184, "polymer", ribs=2, floor=False)
    floor = plate([(0.0115, -0.0485), (0.0890, -0.0478), (0.0885, -0.0528, 0.004), (0.0125, -0.0540, 0.004)], 0.0125, "titanium").bevel(0.0014, 2)
    rounds = [cartridge(0.050, 0.0056, 0.0038, 0.021, seg=10).move(x, 0.0165, z) for x, z in ((0.0032, -0.0165), (-0.0034, -0.0230))]
    g.part("Mag", mag, floor, *rounds, pivot=(0, 0.050, -0.0400))
    g.part("TopRound", cartridge(0.050, 0.0056, 0.0038, 0.021, seg=10).move(0.0030, 0.0165, -0.0130), texel=0.7)

    # --- markers and hands
    g.marker("Muzzle", (0, 0.614, 0))
    g.marker("Eject", (0.010, 0.040, 0.012), (1, -0.15, 0.7))
    g.marker("Sight", (0, -0.200, SCOPE_Z))
    c = np.array([0.0453, -0.0334, -0.0230]) + lean / np.linalg.norm(lean) * 0.010
    g.hold("grip", "R", center=(0.002, -0.100, -0.0750), axis=(-0.08, 0.46, 0.88), palm=(-0.95, 0.0, -0.28), radius=0.0190, pose="pose_trigger")
    g.hold("forend", "L", center=(0, 0.248, -0.0165), axis=(-0.40, 0.91, 0.0), palm=(0.24, 0.0, 0.97), radius=0.0220, pose="pose_forend")
    g.hold("knob", "R", part="Bolt", center=tuple(c), axis=(0.25, 0.25, 0.93), palm=(-0.55, 0.80, 0.10), radius=0.0105, pose="pose_pinch")
    g.hold("mag", "L", part="Mag", center=(0, 0.0500, -0.0370), axis=(-0.30, 0.93, 0.20), palm=(0.28, 0.05, 0.96), radius=0.0180, pose="pose_forend")

    # --- surface
    g.paint = {
        "titanium": {"color": "#8e877c", "worn": "#c9c2b6", "rough": 0.36, "wear": 0.25},
        "copper": {"color": "#c07c42", "tarnish": 0.12, "rough": 0.30},
        "anodised": {"color": "#232427", "wear": 0.25},
        "polymer": {"color": "#1f2022"},
        "rubber": {"color": "#17171a"},
        "damage": {"fine": 380, "deep": 30, "dents": 16},
    }
    grip = [(-0.082, -0.0400), (-0.072, -0.0560), (-0.094, -0.0820), (-0.112, -0.1120), (-0.142, -0.1180), (-0.150, -0.0960), (-0.132, -0.0660), (-0.106, -0.0440)]
    hand = [(0.172, -0.0145), (0.300, -0.0095), (0.312, -0.0165), (0.296, -0.0235), (0.172, -0.0330), (0.160, -0.0240)]
    g.features += [
        Checkering(grip, mats=("carbon",), spacing=0.0026, depth=0.00040, angle=45.0, dark=0.35), Checkering(hand, mats=("carbon",), spacing=0.0026, depth=0.00040, angle=45.0, dark=0.35),
        Lettering("STRIDER", (-0.020, 0.0085), 0.0060, "left", "sans", mats=("titanium",), color="#2a2622", alpha=0.85, spacing=0.20),
        Lettering("SP-3  .300 STR", (0.104, -0.0200), 0.0032, "left", "sans", mats=("titanium",), color="#2a2622", alpha=0.8, spacing=0.10),
        Lettering("TITANIUM", (0.104, -0.0200), 0.0032, "right", "sans", mats=("titanium",), color="#2a2622", alpha=0.8, spacing=0.14),
        Lettering("3x32", (0.060, 0.0), 0.0046, "top", "sans", mats=("anodised",), color="#d8b48c", alpha=0.85, spacing=0.10),
        Mask(lambda s: ((np.abs(s.p[:, 1] - 0.336) < 0.0016)).astype(np.float32), ("carbon",), "#b97a44", 0.32, 0.9),
    ]
    animate(g)
    g.view = {"hip": {"pos": (0.130, 0.280, -0.124), "rot": (1.0, 1.0, 4.0)}, "fov": 54.0, "aim_fov": 30.0}
    return g
