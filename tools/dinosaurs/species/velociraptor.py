"""Velociraptor: light and long-legged, stiff tail, long folded hands, a sickle claw held off the ground, plumage on body and arms."""
import numpy as np

from dinolib import heads, parts
from dinolib.curves import Frame, normalize, smoothstep
from dinolib.sculpt import Sculpt
from dinolib.skin import aspect_map, finish, lip_distance, mix, ramp, scale_map, scars, wrinkles

HEAD = Frame(origin=(0.872, 1.352, 0), pitch=-9, scale=0.352)
JAW_HINGE = (0.04, 0.035, 0.0)
JAW_OPEN = 16.0


def V(f, top, bottom, w, c=0.5, v=0.0, nu=2.0, nd=2.0):
    h = bottom + (top - bottom) * c
    return (f, h, w, top - h, h - bottom, v, nu, nd)


LEG = dict(hip=(0.01, 0.965, 0.100), knee=(0.255, 0.715, 0.155), ankle=(-0.045, 0.352, 0.118), ball=(0.068, 0.062, 0.114),
           toe=(0.160, 0.034, 0.117), tip=(0.238, 0.028, 0.118))
ARM = dict(scapula=(0.34, 1.045, 0.100), shoulder=(0.500, 0.905, 0.118), elbow=(0.385, 0.765, 0.158), wrist=(0.535, 0.668, 0.160),
           knuckle=(0.612, 0.622, 0.156), tip=(0.724, 0.520, 0.148))
RIG = dict(spine=(0.10, 0.25, 0.40), neck=(0.550, 0.660, 0.742, 0.800), tail=(-0.14, -0.32, -0.54, -0.80, -1.10, -1.42, -1.72),
           tail_tip=-1.98, leg=LEG, arm=ARM, leg_soft=0.045, arm_soft=0.018, shoulder=dict(radius=0.11, amount=0.35),
           breath=dict(at=(0.36, 0.90, 0), size=(0.17, 0.17, 0.20), bone=1), throat=dict(at=(0.73, 1.03, 0), size=(0.08, 0.10, 0.08)),
           heart=(0.41, 0.89, 0), heart_size=.20)


def sculpt():
    sc = Sculpt("velociraptor")
    with sc.into("trunk"):
        trunk(sc)
    leg(sc)
    arm(sc)
    head(sc)
    sc.merge("trunk", k=0.006)
    sc.merge("leg", k=0.075, crease=(0.004, 0.025))
    sc.merge("arm", k=0.030, crease=(0.002, 0.012))
    sc.merge("head", k=0.062)
    sc.plane((0, 0.0, 0), (0, 1, 0), k=0.008)
    hard(sc)
    return sc


def hard(sc):
    with sc.local(HEAD) as fr:
        sc.marks["head_frame"] = fr
        with sc.into("mouth"):
            sc.loft("mouth", "f h w up dn n", [(0.07, -.015, .075, .045, .05, 2), (0.24, -.020, .118, .080, .095, 2.6), (0.42, -.055, .100, .100, .125, 3), (0.62, -.090, .082, .125, .160, 3),
                                               (0.80, -.120, .066, .150, .190, 3), (0.925, -.130, .040, .160, .190, 2.6)], n=40, plane=(1, 0, 0), k=.006)
        sc.joint("head", (-0.03, 0.19, 0))
        sc.mark("snout", (1.0, 0.10, 0))
        parts.eyeball(sc, pupil="slit", slit=0.42)
        parts.eyelid(sc)
        parts.teeth(sc, [(.965, .046, .020), (.915, .036, .046), (.82, .026, .064), (.70, .022, .076), (.56, .024, .090), (.44, .036, .108), (.35, .048, .122)],
                    14, [(0, .036), (.12, .046), (.35, .062), (.55, .058), (.8, .044), (1, .026)], "head", lean=.35, seed=4, density=1.0)
        with sc.local(Frame(origin=JAW_HINGE, pivot=JAW_HINGE, pitch=-JAW_OPEN)):
            sc.joint("jaw", JAW_HINGE)
            sc.mark("jaw_tip", (0.965, -.022, 0))
            sc.marks["head_scale"] = HEAD.scale
            parts.teeth(sc, [(.945, -.010, .018), (.895, -.012, .040), (.79, -.018, .058), (.66, -.018, .070), (.52, -.012, .084), (.40, .000, .102)],
                        14, [(0, .030), (.15, .040), (.4, .050), (.7, .040), (1, .024)], "jaw", direction=(0, 1, 0), lean=.25, seed=9, density=1.0)
    sc.marks["jaw_open_from"], sc.marks["jaw_open_to"] = -9.0, -9.0 - JAW_OPEN
    for (base, mid, tip), r in (([(.222, .030, .1175), (.252, .027, .118), (.275, .006, .118)], .0135),
                                ([(.158, .030, .1830), (.184, .027, .1925), (.205, .006, .200)], .0125)):
        parts.claw(sc, [base, mid, tip], r, "toes")
    # The sickle claw of the second toe rides above the ground.
    parts.claw(sc, [(.128, .128, .0745), (.182, .168, .0715), (.226, .086, .0690)], .0205, "toes", flat=.5)
    parts.claw(sc, [(-.012, .075, .083), (-.022, .058, .078), (-.016, .040, .075)], .008, "metatarsal")
    for base, mid, tip in ([(.660, .549, .1385), (.692, .532, .1360), (.697, .494, .1340)], [(.718, .525, .1490), (.752, .507, .1475), (.759, .466, .1465)],
                           [(.687, .522, .1630), (.719, .503, .1640), (.724, .465, .1645)]):
        parts.claw(sc, [base, mid, tip], .0100, "fingers", flat=.55)


def trunk(sc):
    ax = sc.loft("axial", "f h w up dn v nu nd", [
        V(-1.985, 1.072, 1.058, .007),
        V(-1.72, 1.082, 1.046, .016),
        V(-1.42, 1.090, 1.030, .025),
        V(-1.10, 1.094, 1.012, .035, nu=1.9),
        V(-0.80, 1.097, .988, .047, nu=1.9),
        V(-0.54, 1.100, .956, .061, nu=1.8),
        V(-0.32, 1.104, .908, .080, nu=1.8),
        V(-0.14, 1.108, .855, .098, nu=1.8),
        V(0.00, 1.112, .815, .112, nu=1.9),
        V(0.13, 1.116, .782, .126, v=-.05, nu=1.9, nd=2.1),
        V(0.27, 1.120, .752, .140, v=-.10, nu=1.9, nd=2.2),
        V(0.40, 1.120, .738, .143, v=-.10, nu=1.9, nd=2.2),
        (0.510, .945, .122, .168, .190, -.08, 1.9, 2.1),
        (0.610, .990, .092, .128, .146, 0, 1.9, 2.0),
        (0.695, 1.055, .072, .098, .104, 0, 1.9, 2.0),
        (0.752, 1.135, .062, .080, .082, 0, 2, 2),
        (0.785, 1.225, .057, .072, .072, 0, 2, 2),
        (0.815, 1.320, .055, .070, .068, 0, 2, 2),
        (0.862, 1.405, .045, .054, .052, 0, 2, 2),
        (0.900, 1.452, .024, .030, .028, 0, 2, 2),
    ], n=170)
    st = lambda f: float(ax.station(f=f))
    sc.loft("caudofemoralis", "f h s w up dn", [(-.02, .935, .085, .045, .105, .10), (-.22, .955, .066, .032, .066, .068), (-.46, .990, .040, .018, .036, .038),
                                                (-.72, 1.01, .025, .012, .025, .025)], k=.05)
    sc.loft("scapula", "f h s w up dn", [(.20, 1.075, .085, .022, .024, .024), (.34, 1.030, .118, .028, .034, .034), (.45, .960, .124, .032, .042, .042),
                                         (.515, .900, .108, .034, .042, .042)], n=40, k=.04)
    sc.ellipsoid((.505, .835, .062), (.085, .080, .060), k=.06, pitch=35)
    sc.stroke(ax, [(st(.45), 62), (st(.10), 60), (st(-.35), 58), (st(-1.0), 55)], [.055, .055, .045, .02], [.004, .006, .006, .002])
    for i in range(7):
        f = .10 + i * .048
        sc.stroke(ax, [(st(f + .028), 36), (st(f + .005), 6), (st(f - .035), -30)], .017, [0, .0022, 0], n=10)
    for i, f in enumerate((.60, .665, .720, .758, .785)):
        sc.stroke(ax, [(st(f), -90), (st(f) + 1.2, -45), (st(f) + 2.0, 5)], [.018, .014, .010], [-.0035, -.003, 0], n=12)
    return ax


def leg(sc):
    front = (1, 0, 0)
    with sc.into("leg"):
        sc.loft("thigh", "f h s w up dn n", [
            (-.010, 1.055, .086, .034, .095, .105, 2.0),
            (.050, .965, .116, .070, .145, .150, 2.1),
            (.115, .880, .140, .083, .132, .138, 2.1),
            (.180, .797, .153, .074, .104, .106, 2.0),
            (.246, .712, .154, .054, .070, .070, 2.0)], up=front, k=.025)
        sc.loft("shin", "f h s w up dn n", [
            (.246, .722, .154, .053, .060, .066, 2.0),
            (.190, .640, .152, .063, .056, .094, 2.0),
            (.110, .540, .143, .050, .043, .072, 2.0),
            (.030, .440, .128, .031, .031, .043, 2.0),
            (-.040, .352, .118, .0275, .031, .036, 2.0)], up=front, k=.025, crease=(.003, .012))
        sc.loft("metatarsal", "f h s w up dn n", [
            (-.043, .358, .118, .0275, .030, .034, 2.0),
            (.010, .218, .115, .0270, .0245, .0265, 2.2),
            (.058, .100, .113, .0350, .0275, .0285, 2.2)], up=front, k=.018)
        sc.ellipsoid((-.045, .345, .118), (.036, .031, .031), k=.018)
        sc.ridge([(.03, .97, .190), (.085, .85, .222), (.16, .75, .222)], [.032, .032, .022], [-.002, -.005, -.0015])
        sc.bump((.318, .710, .156), (.036, .042, .042), .011)
        sc.ridge([(.130, .665, .214), (.095, .565, .194), (.052, .460, .160)], [.026, .026, .018], [0, .007, 0])
        sc.ridge([(-.010, .450, .128), (-.062, .345, .118), (-.040, .270, .116)], [.018, .015, .014], [0, .008, 0])
        toes = [("toe3", [(.058, .088, .114, .030), (.100, .060, .115, .0265), (.145, .041, .1165, .0225), (.190, .0315, .1175, .0195), (.226, .0285, .118, .0135)]),
                ("toe4", [(.052, .084, .126, .0265), (.088, .057, .146, .0235), (.126, .0395, .167, .0205), (.158, .0300, .1825, .0135)]),
                ("toe2", [(.050, .088, .100, .0250), (.082, .093, .087, .0235), (.108, .112, .079, .0215), (.130, .130, .0745, .0170)])]
        for name, rows in toes:
            sc.loft(name, "f h s r", rows, n=40, k=.016, crease=(.0025, .007))
            pad(sc, rows)
        sc.loft("hallux", "f h s r", [(.030, .140, .092, .012), (.005, .105, .086, .011), (-.010, .078, .0835, .0085)], n=24, up=front, k=.012)


def pad(sc, rows):
    for (f0, h0, s0, r0), (f1, h1, s1, r1) in zip(rows[1:-1], rows[2:]):
        f, h, s, r = (f0 + f1) / 2, (h0 + h1) / 2, (s0 + s1) / 2, (r0 + r1) / 2
        sc.bump((f0, h0 + r0 * .8, s0), (r0 * .9, r0 * .6, r0), r0 * .18)
        d = np.array([s1 - s0, 0, -(f1 - f0)]) / np.hypot(f1 - f0, s1 - s0)
        c, side = np.array([f, h, s]), np.array([-d[0], 0, -d[2]]) * r
        sc.ridge([c + side * .9, c + np.array([0, r * .92, 0]), c - side * .9], r * .24, -r * .12, n=9)


def arm(sc):
    front = (1, 0, 0)
    with sc.into("arm"):
        sc.loft("upperarm", "f h s w up dn", [(.505, .920, .116, .036, .046, .046), (.455, .850, .138, .036, .040, .044), (.415, .800, .152, .027, .030, .032),
                                              (.384, .765, .158, .021, .024, .025)], n=36, up=front, k=.022)
        sc.loft("forearm", "f h s w up dn", [(.384, .766, .158, .023, .025, .026), (.425, .738, .1605, .026, .029, .029), (.480, .702, .1610, .020, .022, .022),
                                             (.535, .668, .160, .0155, .016, .016)], n=36, k=.014, crease=(.002, .008))
        sc.loft("palm", "f h s w up dn", [(.528, .672, .160, .0175, .0170, .0170), (.572, .646, .158, .0220, .0155, .0155), (.616, .620, .156, .0205, .0140, .0140)], n=28, k=.012)
        sc.loft("finger1", "f h s r", [(.572, .642, .146, .0125), (.612, .604, .142, .0112), (.644, .566, .139, .0098), (.661, .548, .1385, .0070)], n=28, k=.008)
        sc.loft("finger2", "f h s r", [(.612, .622, .154, .0128), (.660, .586, .152, .0112), (.696, .546, .1495, .0098), (.718, .524, .149, .0070)], n=28, k=.008)
        sc.loft("finger3", "f h s r", [(.602, .622, .167, .0122), (.640, .584, .1675, .0108), (.669, .542, .1640, .0092), (.687, .521, .163, .0066)], n=28, k=.008)


def head(sc):
    with sc.local(HEAD), sc.into("head"):
        sc.net("skull", [
            (-.13, [(0, .305), (.04, .300), (.080, .268), (.098, .212), (.094, .150), (.070, .110), (.035, .100), (0, .100)]),
            (-.05, [(0, .358), (.060, .348), (.115, .302), (.145, .222), (.140, .132), (.100, .076), (.060, .062), (0, .065)]),
            (.05, [(0, .386), (.074, .377), (.134, .328), (.168, .228), (.168, .122), (.130, .056), (.090, .040), (0, .055)]),
            (.16, [(0, .400), (.084, .397), (.146, .348), (.166, .242), (.174, .136), (.150, .050), (.110, .034), (0, .065)]),
            (.27, [(0, .394), (.088, .396), (.140, .346), (.142, .246), (.160, .142), (.148, .046), (.110, .028), (0, .070)]),
            (.38, [(0, .360), (.073, .358), (.113, .302), (.120, .220), (.136, .132), (.132, .034), (.098, .014), (0, .065)]),
            (.50, [(0, .308), (.053, .302), (.083, .256), (.098, .188), (.111, .116), (.112, .026), (.082, .010), (0, .060)]),
            (.63, [(0, .264), (.044, .257), (.069, .220), (.083, .163), (.094, .100), (.096, .024), (.070, .010), (0, .055)]),
            (.76, [(0, .242), (.042, .234), (.063, .198), (.074, .145), (.082, .090), (.084, .028), (.060, .016), (0, .055)]),
            (.87, [(0, .214), (.038, .205), (.056, .170), (.065, .125), (.070, .080), (.070, .036), (.050, .024), (0, .055)]),
            (.95, [(0, .164), (.030, .157), (.045, .130), (.052, .100), (.055, .070), (.052, .044), (.036, .034), (0, .055)])],
            n=120, tip=(1.0, .095))
        sc.ellipsoid((.945, .075, 0), (.052, .036, .050), k=.022)
        with sc.local(Frame(origin=JAW_HINGE, pivot=JAW_HINGE, pitch=-JAW_OPEN)), sc.into("jaw"):
            sc.net("jaw", [
                (-.11, [(0, -.02), (.04, -.015), (.065, -.018), (.075, -.040), (.065, -.065), (.035, -.080), (0, -.083)]),
                (.00, [(0, .0), (.085, .010), (.125, .010), (.140, -.035), (.125, -.085), (.070, -.110), (0, -.115)]),
                (.12, [(0, -.01), (.110, .020), (.150, .020), (.160, -.030), (.140, -.090), (.080, -.125), (0, -.130)]),
                (.27, [(0, -.03), (.100, .015), (.138, .010), (.145, -.035), (.125, -.090), (.075, -.120), (0, -.125)]),
                (.45, [(0, -.045), (.075, .0), (.105, -.004), (.110, -.040), (.095, -.082), (.058, -.108), (0, -.112)]),
                (.62, [(0, -.045), (.062, -.008), (.088, -.012), (.092, -.042), (.080, -.078), (.050, -.100), (0, -.104)]),
                (.78, [(0, -.040), (.052, -.008), (.074, -.011), (.077, -.038), (.067, -.070), (.042, -.090), (0, -.094)]),
                (.89, [(0, -.030), (.040, -.003), (.057, -.006), (.060, -.030), (.052, -.058), (.032, -.076), (0, -.079)]),
                (.94, [(0, -.018), (.026, .001), (.038, -.001), (.040, -.020), (.034, -.044), (.020, -.058), (0, -.061)])], n=90, centre=.5, tip=(.970, -.026))
            sc.loft("tongue", "f h w up dn", [(.14, -.022, .050, .022, .03), (.38, -.036, .046, .020, .03), (.62, -.045, .034, .014, .025), (.76, -.040, .018, .009, .015)], n=40, k=.012)
            sc.ridge([(.22, .018, .142), (.45, -.002, .104), (.65, -.012, .086), (.82, -.010, .070), (.90, -.004, .052), (.95, .0, .024)], .015, [0, .004, .005, .005, .004, .002], n=36)
        sc.merge("jaw", "head", k=.030)
        # Keeled brow, hollow in front of the eye, temple, lips.
        sc.ridge([(.56, .262, .066), (.44, .318, .088), (.34, .352, .122), (.24, .370, .150), (.13, .352, .158), (.05, .33, .150)], [.020, .028, .034, .036, .030, .024], [0, .006, .016, .020, .008, 0], n=44)
        sc.bump((.50, .168, .095), (.100, .062, .04), -.022, pitch=-10)
        sc.bump((.68, .135, .085), (.055, .032, .03), -.008, pitch=-8)
        sc.bump((.08, .245, .165), (.07, .07, .05), -.014)
        sc.bump((.16, .105, .172), (.09, .05, .05), .012)
        sc.ridge([(.24, .046, .150), (.45, .026, .122), (.65, .022, .096), (.82, .028, .080), (.92, .040, .060), (.985, .058, .024)], .016, [0, .005, .006, .006, .005, .003], n=40)
        for f in np.arange(.50, .88, .055):
            sc.bump((f, .305 - (f - .5) * .20, .040), (.030, .016, .018), .005)
        heads.eye(sc, (.246, .258, .108), .063, axis=(.38, .05, 1.0), opening=.72, k=.018, droop=-10)
        heads.nostril(sc, (.905, .140, .058), (.030, .015, .022), yaw=68, pitch=14, roll=6)
        heads.ear(sc, (.005, .175, .150), .020)


GRID = dict(bounds=((-2.03, 1.30), (-.012, 1.54), .285),
            knots=([(-2.0, .014), (-.5, .010), (.2, .0075), (.80, .0050), (.88, .0030), (1.28, .0030)],
                   [(0, .0030), (.08, .0036), (.25, .0070), (.60, .0065), (1.1, .0065), (1.28, .0045), (1.34, .0030), (1.53, .0030)],
                   [(0, .0030), (.09, .0030), (.16, .0045), (.28, .0065)]))
VIEW_BODY = ((-.36, .78), 3.5)
VIEW_HEAD = ((1.03, 1.40), .58)


# --- skin: short plumage on the body, small scales on muzzle, hands and feet ---------------------------------------------------
MESH = dict(triangles=7000, detail=dict(head=3.2, hand=2.4, foot=2.2))
CLAW = ((.060, .052, .050), (.30, .25, .19))
EYE = ((.86, .58, .10), (.42, .20, .03))
LID = (.14, .13, .14)
MOUTH = ((.56, .27, .26), (.17, .05, .06))


def plumage(c):
    """1 where short feathers cover the body, 0 on bare scaly skin."""
    g = c.g
    bare = np.clip(g["meta"] + g["foot"] + g["hand"] + smoothstep(.30, .75, g["shin"]) * smoothstep(.50, .38, c.p[:, 1]), 0, 1)
    face = c.head * smoothstep(.02, .20, c.hp[:, 0] + .05 * c.noise(18, 3, 31))
    return np.clip(1 - bare - face, 0, 1)


def skin(c):
    f = plumage(c)
    size = scale_map(c, .0046, back=1.3, belly=1.2, face=.72, limb=1.0, hand=.80, throat=.8, tail=1.0)
    feather = .0105 * (1 - .35 * c.g["neck"] - .40 * c.head - .25 * c.g["tail"] * smoothstep(1.1, .3, c.along))
    return dict(size=size * (1 - f) + feather * f, depth=.30 * (1 - f) + .22 * f, aspect=aspect_map(c) * (1 - f) + .36 * f)


def height(c):
    f = plumage(c)
    barb = c.ring_noise(260, 30, 2, 9)      # fine lines along the vanes
    return wrinkles(c, .0035, 30) * (1 - f) + .0017 * f * (barb - .5) + .0012 * f * c.noise(26, 3, 3)


def feature_scales(sc):
    return np.zeros((0, 3)), np.zeros(0)


def paint(c):
    g = c.g
    f = plumage(c)
    n1, n2, n3 = c.noise(3.6, 4, 1), c.noise(14, 4, 2), c.noise(60, 3, 6)
    b = np.clip(c.belly * (1 - .5 * c.leg) + .11 * n1 + .05 * n2, 0, 1)
    col = ramp(b, [(0, (.120, .082, .060)), (.20, (.205, .120, .070)), (.45, (.420, .235, .115)), (.64, (.560, .385, .225)), (.84, (.740, .640, .490)), (1, (.800, .720, .590))])
    # Chevrons on the back that turn into rings on the tail.
    tail = g["tail"]
    s = c.along * (1 + .55 * tail) + .05 * n1 - .10 * np.abs(c.ang) * (1 - tail)
    bar = smoothstep(.30, .72, np.sin(s * 2 * np.pi / .135) * .5 + .5 + .26 * n2)
    bar *= smoothstep(.66, .30, b) * (1 - tail) * (1 - c.head) * .85 + tail * smoothstep(1.02, .72, b + .25 * (1 - tail)) * .95
    bar *= 1 - .75 * np.clip(g["shin"] + g["neck"] * smoothstep(.2, .5, b), 0, 1)
    col = mix(col, np.broadcast_to((.070, .052, .048), col.shape), .86 * np.clip(bar, 0, 1) * f)
    # Fine streaks along the vanes; each feather is paler at the rim.
    col = col * (1 + .34 * f * (c.ring_noise(260, 30, 2, 9) - .5))[:, None]
    col = col * (.86 + .26 * smoothstep(.9, .1, c.edge) * f + .14 * (1 - f))[:, None]
    # Bare skin: slate grey limbs, a dark mask with a blue-grey shine and a rust-red patch behind the eye.
    bare = np.broadcast_to((.215, .195, .185), col.shape) * (1 + .35 * n2[:, None])
    bare = mix(bare, np.broadcast_to((.42, .37, .30), col.shape), .55 * smoothstep(.45, .95, c.belly) * (1 - c.head))
    h = c.hp
    face = mix(np.broadcast_to((.115, .125, .145), col.shape), np.broadcast_to((.50, .43, .35), col.shape), smoothstep(.10, -.06, h[:, 1] - .05 * h[:, 0] + .03 * n2))
    bare = mix(bare, face, c.head)
    col = mix(bare, col, f)
    red = c.head * np.exp(-(((h[:, 0] - .17) / .11) ** 2 + ((h[:, 1] - .25) / .085) ** 2))
    col = mix(col, np.broadcast_to((.56, .135, .050), col.shape), np.clip(1.1 * red + .3 * n2 * red, 0, .88))
    col = mix(col, np.broadcast_to((.055, .050, .055), col.shape), .85 * c.near("eye", .024, .042))
    lip = np.exp(-(lip_distance(c) / .006) ** 2) * c.head
    col = mix(col, np.broadcast_to((.095, .075, .075), col.shape), .7 * lip)
    col = finish(c, col, dust=(.45, .37, .27), dust_amount=.42, vary=.20, hue=.05)
    rough = .58 * (1 - f) + .80 * f - .10 * c.head * (1 - f) + .05 * n3 - .14 * lip
    return col, rough, scars(c, [[(.18, 1.02, .12), (.25, .92, .15), (.28, .82, .14)], [(.24, 1.03, .12), (.31, .93, .15), (.34, .84, .14)],
                                 [(1.02, 1.44, .03), (1.07, 1.39, .05), (1.09, 1.34, .05)]], .0045)


# --- feathers ------------------------------------------------------------------------------------------------------------------
DARK, RUST, CREAM = (.085, .062, .055), (.33, .165, .075), (.70, .60, .45)
FEATHERS = [dict(base=DARK, tip=(.055, .050, .060), bar=CREAM, bars=5, bar_amount=.72, taper=.80, loose=.16, splits=.22, width=.74, lead=.55),
            dict(base=(.12, .080, .060), tip=(.060, .050, .055), bar=CREAM, bars=4, bar_amount=.62, taper=.74, loose=.22, splits=.35, width=.82, lead=.75),
            dict(base=RUST, tip=(.12, .065, .050), bar=DARK, bars=3, bar_amount=.8, taper=.62, loose=.45, splits=.55, width=.80),
            dict(base=(.24, .115, .060), tip=(.055, .045, .045), taper=.45, loose=.60, splits=.75, width=.55, barbs=44, bars=0),
            dict(base=(.38, .125, .050), tip=(.080, .050, .045), taper=.35, loose=.62, splits=.80, width=.50, barbs=40, bars=0),
            dict(base=DARK, tip=CREAM, bar=CREAM, bars=4, bar_amount=.78, taper=.84, loose=.14, splits=.25, width=.86, lead=.9),
            dict(base=(.20, .12, .080), tip=(.30, .18, .10), taper=.55, loose=.5, splits=.6, width=.75, barbs=50, bars=0),
            dict(base=CREAM, tip=(.55, .42, .28), taper=.55, loose=.5, splits=.6, width=.75, barbs=50, bars=0)]


def feathers(k):
    sc = k.sc
    rng = np.random.default_rng(12)
    P = lambda key: np.asarray(ARM[key], float)
    out = np.array([0, 0, 1.0])
    # Secondaries along the forearm, primaries on the hand: folded back below the elbow like a closed wing.
    for i in range(9):
        t = i / 8
        root = P("elbow") + (P("wrist") - P("elbow")) * (.04 + .92 * t) + np.array([-.004, -.012, .012 + .0022 * (i % 2)])
        d = np.array([-.92 + .20 * t, -.44 - .22 * t, .05 + .05 * t])
        k.add(root, d, out + np.array([0, .18, 0]), .150 + .085 * np.sin(np.pi * (.25 + .6 * t)), .046, 1 if i % 2 else 0, "forearm.R", droop=.10)
        # Coverts lie over the roots of the long feathers.
        k.add(root + np.array([.004, .010, .007]), d, out + np.array([0, .25, 0]), .075, .036, 2, "forearm.R", droop=.06, rows=3)
    for i in range(6):
        t = i / 5
        root = P("wrist") + (P("knuckle") - P("wrist")) * (.1 + .9 * t) + np.array([-.006, -.010, .012 + .002 * (i % 2)])
        k.add(root, np.array([-.80 + .30 * t, -.60 - .16 * t, .05]), out, .215 - .03 * abs(t - .4), .040, 0, "hand.R", droop=.12)
    for i in range(6):
        t = i / 5
        root = P("shoulder") + (P("elbow") - P("shoulder")) * (.25 + .75 * t) + np.array([-.030 + .012 * t, .010, .020])
        k.add(root, np.array([-.80, -.58, .10]), out + np.array([-.1, .3, 0]), .095, .050, 2, "upperarm.R", droop=.12, rows=3)
    # Crest: loose plumes from the back of the skull down the nape, standing a little to both sides.
    ax = sc.lofts["axial"]
    hf = sc.marks["head_frame"]
    for i in range(17):
        t = i / 16
        sd = .006 + .034 * ((i * 7) % 5) / 4
        p = hf.points(np.array([[.16 - .27 * t, .385 - .05 * t ** 2 - .05 * t - .9 * sd, sd]]))[0]
        back = np.array([-.92 + .25 * (1 - t), .40 - .60 * t, .06 + 3.2 * sd * rng.uniform(.6, 1.2)])
        k.add(p, back, np.array([.15, .35, 1.0]), (.095 + .045 * np.sin(np.pi * t)) * rng.uniform(.8, 1.15), .024, 4 if i % 3 else 3, "head", droop=-.06, rows=4)
    for i in range(22):
        t = i / 21
        f = .855 - .36 * t ** .8
        s = float(ax.station(f=f))
        ang = 90 - (6 + 12 * (i % 3)) - 4 * t
        p = ax.surface(s, ang, lift=-.004)[0]
        nrm = normalize(p - ax.surface(s, -ang)[0] * np.array([1, 1, -1]))
        tail = normalize(ax.surface(s - 6, ang)[0] - ax.surface(s + 6, ang)[0])
        bone = "head" if f > .84 else ("neck_04" if f > .785 else ("neck_03" if f > .72 else ("neck_02" if f > .62 else "neck_01")))
        k.add(p, tail + nrm * (.38 - .12 * t), np.array([0, .2, 1.0]) + .4 * nrm, .085 + .020 * np.sin(np.pi * t), .034, 3 if i % 2 else 6, bone, droop=.05, rows=3)
    # Tufts that break the outline of back, thigh and throat.
    for f, ang, ln, wd, cell, bone in [(.40, 72, .085, .05, 6, "spine_03"), (.28, 66, .085, .05, 6, "spine_02"), (.15, 70, .085, .05, 3, "spine_01"), (.02, 64, .09, .05, 6, "pelvis"),
                                       (-.12, 70, .09, .046, 3, "tail_01"), (-.28, 62, .09, .044, 6, "tail_01"), (-.45, 70, .09, .040, 3, "tail_02")]:
        s = float(ax.station(f=f))
        p = ax.surface(s, ang, lift=-.004)[0]
        nrm = normalize(p - np.array([p[0], p[1] - .14, 0]))
        tail = normalize(ax.surface(s - 6, ang)[0] - ax.surface(s + 6, ang)[0])
        k.add(p, tail + nrm * .16, nrm, ln, wd, cell, bone, droop=.06, rows=3)
    for i in range(9):
        t = i / 8
        root = np.array([-.035 + .17 * t - .060 + .012 * (i % 2), .99 - .235 * t, .158 + .020 * np.sin(np.pi * t)])
        k.add(root, np.array([-.75, -.62, .05]), np.array([-.35, .15, 1.0]), .095, .050, 6 if i % 2 else 2, "thigh.R", droop=.14, rows=3)
    # Frond on the tail: paired feathers that grow longer towards the end.
    bones = [("tail_05", -1.10), ("tail_06", -1.42), ("tail_07", -1.72)]
    for i in range(15):
        t = i / 14
        f = -1.02 - .95 * t
        s = float(ax.station(f=f))
        p = ax.surface(s, 12, lift=-.003)[0]
        bone = [n for n, x in bones if f <= x + .02]
        k.add(p, np.array([-1.0, .02, .55 - .40 * t]), np.array([0, 1.0, .12]), .105 + .115 * smoothstep(0, .85, t), .038 + .012 * t, 5 if i % 2 else 1, bone[-1] if bone else "tail_05", droop=.05)
    k.add(ax.surface(float(ax.station(f=-1.965)), 90)[0], np.array([-1, .02, 0]), np.array([0, 1, 0]), .235, .052, 5, "tail_07", droop=.04, middle=True)


# --- movement: light, springy, quick head -------------------------------------------------------------------------------------
ANIM = dict(
    walk=dict(speed=1.9, stride=1.86, duty=.60, lift=.17, heel=46, heel_swing=74, toe_up=10, curl=34, push=.36, bob=.016, sway=.016, roll=2.2, yaw=5.5, pitch=1.0, narrow=.30,
              shift=.03, crouch=-.03, nod=4.5, level=.96, tail=7, tail_lag=.035, tail_lift=3, tail_bounce=2.0, arm=5, arm_rest=(6, 10)),
    run=dict(speed=12.0, stride=3.6, duty=.29, lift=.20, heel=60, heel_swing=84, toe_up=12, curl=44, push=.48, bob=.040, vault=-1.0, sway=.010, roll=2.2, yaw=8, pitch=2.6,
             lean=-9, narrow=.25, shift=.01, crouch=-.105, neck=-20, curve=-8, nod=2.0, level=.97, tail=9, tail_lag=.04, tail_lift=7, tail_bounce=8, jaw=6, arm=9, arm_rest=(10, 24)),
    turn=dict(duty=.60, lift=.16), turn_angle=75, turn_time=.95, attack_kind="bite", attack_radius=.34,
    idle=dict(length=4.2, sway=.014, look=15, turn=48, tail=7, neck=2), alert=dict(pitch=7, neck=12, curl=-8, tail=12, head=4, jaw=3),
    roar=dict(time=2.0, open=44, shake=5.0, neck=-14, rear=24, head=17), bite=dict(time=.95, reach=.34, open=52, low=.9),
    reach=dict(pitch=34, spine=14, neck=66, crouch=.16, head=40), rest_pose=dict(neck=-18, curl=16, pitch=5, rise=.18, arm=30, elbow=26), eat_time=3.0, tug=1.35, lie_time=2.1,
    death=dict(time=2.2, fall=.8, roll=84), mark=dict(yaw=36, low=-46, scrape=.34), jump=True)


def clips(k):
    """Leap with both sickle claws forward, pack call, slashing kick."""
    T = 1.25
    lead = {"H": dict(f=[(0, 0), (.30, 0), (.43, -.24), (.62, .46), (.82, .60), (.92, .12), (T, 0)], h=[(0, 0), (.30, 0), (.42, .08), (.62, .33), (.82, .25), (.92, 0), (T, 0)],
                      heel=[(0, 0), (.30, 40), (.42, 70), (.62, -10), (.82, -32), (.92, 0), (T, 0)], toes=[(0, 0), (.36, 0), (.50, -35), (.80, 30), (.92, 0), (T, 0)],
                      free=[(0, 0), (.34, 0), (.42, 1), (.86, 1), (.92, 0), (T, 0)])}
    pounce = k.make(T, dict(h=[(0, 0), (.22, -.24), (.38, .05), (.62, .10), (.86, .0), (.98, -.20), (T, 0)], f=[(0, 0), (.22, -.10), (.38, .18), (.8, .05), (T, 0)],
                            pitch=[(0, 0), (.20, -12), (.40, 16), (.64, 26), (.86, 8), (.98, -12), (T, 0)], nk_pitch=[(0, 0), (.2, -14), (.45, 12), (.7, -6), (.9, -18), (T, 0)], level=.8,
                            jaw=[(0, 0), (.25, 8), (.5, 42), (.82, 46), (.94, 10), (T, 0)], arm_pitch=[(0, 6), (.25, -24), (.5, 62), (.8, 78), (.95, 10), (T, 6)], arm_out=[(0, 0), (.5, 24), (.8, 14), (T, 0)],
                            elbow=[(0, 10), (.3, 40), (.55, -14), (.85, -10), (T, 10)], grip=[(0, 0), (.4, -20), (.75, -24), (.9, 26), (T, 0)], tl_pitch=[(0, 0), (.22, 14), (.45, -16), (.7, 10), (.95, 18), (T, 0)],
                            sp_pitch=[(0, 0), (.25, -6), (.55, 8), (.9, -6), (T, 0)], breath=[(0, 0), (.2, 1), (.9, -1), (T, 0)]), lead, hit=.36)
    T = 1.9
    barks = [.35, .72, 1.12]
    pulse = lambda a, b=0.0: [(0, 0), (.22, b)] + [(t + d, v) for t in barks for d, v in ((0, a), (.12, a * .8), (.24, b))] + [(T, 0)]
    call = k.make(T, dict(pitch=[(0, 0), (.25, 12), (1.4, 12), (T, 0)], nk_pitch=pulse(20, 26), nk_curl=[(0, 0), (.25, -10), (1.4, -8), (T, 0)], level=.55, hd_pitch=pulse(30, 14), jaw=pulse(46, 6), throat=pulse(1.0, .1),
                          tl_pitch=pulse(18, 9), arm_out=pulse(24, 8), breath=pulse(-1.0, 1.0), h=[(0, 0), (.3, .02), (1.4, .02), (T, 0)], blink=pulse(.55, 0)), hit=.38)
    T = 1.05
    kick = {"HR": dict(f=[(0, 0), (.20, .04), (.34, .42), (.46, .68), (.60, .56), (.80, .06), (T, 0)], h=[(0, 0), (.20, .16), (.34, .30), (.46, .40), (.60, .22), (.80, .02), (T, 0)], heel=[(0, 0), (.2, 50), (.44, -30), (.56, 4), (.8, 0), (T, 0)],
                      toes=[(0, 0), (.3, -8), (.45, 34), (.58, -24), (.8, 0), (T, 0)])}
    slash = k.make(T, dict(pitch=[(0, 0), (.2, 8), (.44, 20), (.6, 14), (T, 0)], yaw=[(0, 0), (.44, 9), (T, 0)], s=[(0, 0), (.2, -.07), (.6, -.07), (T, 0)], h=[(0, 0), (.2, -.04), (.45, .02), (T, 0)], level=.95,
                           nk_pitch=[(0, 0), (.44, -10), (T, 0)], jaw=[(0, 0), (.3, 30), (.5, 34), (.8, 6), (T, 0)], arm_out=[(0, 0), (.4, 34), (.7, 20), (T, 0)], arm_pitch=[(0, 6), (.4, 40), (T, 6)],
                           tl_pitch=[(0, 0), (.44, -14), (T, 0)], tl_yaw=[(0, 0), (.3, 14), (.6, -18), (T, 0)]), kick, hit=.46)
    return {"ability_1": pounce, "ability_2": call, "attack_2": slash}
