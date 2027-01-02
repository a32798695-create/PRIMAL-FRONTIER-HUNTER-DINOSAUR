"""Parasaurolophus: long swept-back crest, duck bill, deep tail, slender forelegs. Walks on four legs, runs on two."""
import numpy as np

from dinolib import heads, parts
from dinolib.curves import Frame, normalize, smoothstep
from dinolib.sculpt import Sculpt
from dinolib.skin import aspect_map, finish, lip_distance, mix, ramp, scale_map, scars, wrinkles

HEAD = Frame(origin=(2.90, 3.02, 0), pitch=-15, scale=1.00)
JAW_HINGE = (0.04, 0.015, 0.0)
JAW_OPEN = 12.0


def V(f, top, bottom, w, c=0.5, v=0.0, nu=2.0, nd=2.0):
    h = bottom + (top - bottom) * c
    return (f, h, w, top - h, h - bottom, v, nu, nd)


LEG = dict(hip=(-0.92, 2.50, 0.32), knee=(-0.42, 1.72, 0.47), ankle=(-0.96, 0.80, 0.39), ball=(-0.72, 0.21, 0.385),
           toe=(-0.38, 0.13, 0.39), tip=(-0.13, 0.10, 0.39))
ARM = dict(scapula=(0.92, 2.50, 0.38), shoulder=(1.42, 1.90, 0.41), elbow=(1.08, 1.30, 0.50), wrist=(1.30, 0.62, 0.43),
           knuckle=(1.35, 0.24, 0.415), tip=(1.49, 0.055, 0.41))
RIG = dict(spine=(-0.45, 0.20, 0.85), neck=(1.60, 1.95, 2.27, 2.52, 2.74), tail=(-1.45, -2.00, -2.60, -3.20, -3.80, -4.35, -4.85),
           tail_tip=-5.28, leg=LEG, arm=ARM, leg_soft=0.14, arm_soft=0.07, shoulder=dict(radius=0.40, amount=0.45),
           breath=dict(at=(0.45, 2.0, 0), size=(0.85, 0.75, 0.85), bone=1), throat=dict(at=(2.30, 2.25, 0), size=(0.30, 0.34, 0.26)),
           heart=(1.02, 1.82, 0))


def sculpt():
    sc = Sculpt("parasaurolophus")
    with sc.into("trunk"):
        trunk(sc)
    leg(sc)
    arm(sc)
    head(sc)
    sc.merge("trunk", k=0.02)
    sc.merge("leg", k=0.24, crease=(0.012, 0.08))
    sc.merge("arm", k=0.15, crease=(0.008, 0.05))
    sc.merge("head", k=0.15)
    sc.plane((0, 0.0, 0), (0, 1, 0), k=0.025)
    hard(sc)
    return sc


def hard(sc):
    with sc.local(HEAD) as fr:
        sc.marks["head_frame"] = fr
        with sc.into("mouth"):
            sc.loft("mouth", "f h w up dn n", [(0.10, -.01, .060, .035, .035, 2), (0.30, -.03, .086, .050, .060, 2.4), (0.52, -.055, .072, .075, .085, 2.8), (0.74, -.08, .076, .095, .105, 3),
                                               (0.90, -.105, .098, .115, .125, 3), (0.965, -.11, .080, .110, .120, 2.6)], n=40, plane=(1, 0, 0), k=.01)
        sc.joint("head", (-0.02, 0.20, 0))
        sc.mark("snout", (1.0, 0.03, 0))
        parts.eyeball(sc, pupil="round")
        parts.eyelid(sc)
        with sc.local(Frame(origin=JAW_HINGE, pivot=JAW_HINGE, pitch=-JAW_OPEN)):
            sc.joint("jaw", JAW_HINGE)
            sc.mark("jaw_tip", (0.955, -.045, 0))
            sc.marks["head_scale"] = HEAD.scale
    sc.marks["jaw_open_from"], sc.marks["jaw_open_to"] = -15.0, -15.0 - JAW_OPEN
    for (base, mid, tip), r in (([(-.215, .135, .390), (-.110, .115, .390), (-.030, .030, .390)], .098),
                                ([(-.400, .135, .235), (-.325, .115, .205), (-.265, .030, .185)], .078),
                                ([(-.420, .135, .545), (-.345, .115, .580), (-.285, .030, .603)], .078)):
        parts.claw(sc, [base, mid, tip], r, "toes", flat=1.45, taper=.78)
    for (base, mid, tip), r in (([(1.440, .130, .365), (1.478, .080, .360), (1.500, .020, .357)], .046), ([(1.445, .130, .432), (1.490, .080, .434), (1.515, .020, .436)], .048),
                                ([(1.405, .140, .492), (1.435, .085, .502), (1.452, .025, .508)], .042)):
        parts.claw(sc, [base, mid, tip], r, "fingers", flat=1.3, taper=.78)


def trunk(sc):
    ax = sc.loft("axial", "f h w up dn v nu nd", [
        V(-5.29, 2.43, 2.35, .022),
        V(-4.85, 2.54, 2.29, .045, nu=1.8, nd=1.8),
        V(-4.20, 2.68, 2.20, .078, nu=1.8, nd=1.8),
        V(-3.50, 2.80, 2.10, .115, nu=1.8, nd=1.8),
        V(-2.80, 2.91, 1.98, .165, nu=1.7, nd=1.8),
        V(-2.20, 2.99, 1.86, .230, nu=1.7, nd=1.8),
        V(-1.65, 3.04, 1.72, .310, nu=1.7, nd=1.9),
        V(-1.15, 3.07, 1.56, .400, nu=1.7),
        V(-0.60, 3.07, 1.40, .510, nu=1.7),
        V(0.00, 3.03, 1.30, .610, v=-.08, nu=1.75, nd=2.1),
        V(0.55, 2.94, 1.28, .625, v=-.10, nu=1.8, nd=2.2),
        V(1.05, 2.80, 1.36, .550, v=-.05, nu=1.8, nd=2.1),
        (1.48, 2.10, .410, .530, .600, 0, 1.9, 2.0),
        (1.85, 2.24, .295, .400, .460, 0, 1.9, 2.0),
        (2.17, 2.43, .225, .310, .340, 0, 1.9, 2.0),
        (2.43, 2.66, .185, .250, .265, 0, 1.9, 2.0),
        (2.64, 2.90, .160, .210, .215, 0, 2, 2),
        (2.83, 3.10, .125, .155, .155, 0, 2, 2),
        (2.97, 3.22, .065, .080, .080, 0, 2, 2),
    ], n=170)
    st = lambda f: float(ax.station(f=f))
    sc.loft("caudofemoralis", "f h s w up dn", [(-.95, 2.34, .27, .15, .38, .36), (-1.75, 2.34, .24, .14, .30, .32), (-2.60, 2.40, .15, .09, .20, .20), (-3.4, 2.46, .08, .05, .10, .10)], k=.20)
    sc.loft("scapula", "f h s w up dn", [(.45, 2.66, .36, .08, .08, .08), (.90, 2.46, .50, .10, .12, .12), (1.25, 2.18, .52, .12, .16, .16), (1.45, 1.92, .44, .13, .17, .17)], n=40, k=.14)
    sc.ellipsoid((1.42, 1.68, .22), (.32, .30, .22), k=.22, pitch=35)
    sc.stroke(ax, [(st(1.2), 62), (st(-.4), 60), (st(-2.2), 56), (st(-4.2), 52)], [.18, .18, .13, .06], [.014, .018, .018, .006])
    sc.stroke(ax, [(st(-1.7), 22), (st(-3.0), 12), (st(-4.6), 6)], [.12, .10, .05], [0, -.012, 0])
    for i in range(8):
        f = -.25 + i * .165
        sc.stroke(ax, [(st(f + .09), 34), (st(f + .01), 4), (st(f - .12), -32)], .058, [0, .007, 0], n=10)
    for i, f in enumerate((1.70, 1.98, 2.22, 2.42, 2.60)):
        sc.stroke(ax, [(st(f), -90), (st(f) + 1.5, -45), (st(f) + 2.5, 5)], [.055, .045, .03], [-.014, -.011, 0], n=12)
    # Low segmented frill along the spine.
    for f in np.arange(-4.9, 2.2, .105):
        s = st(f)
        p = ax.surface(s, 90)[0]
        r = .052 * np.interp(f, [-4.9, -2.5, 0, 1.6, 2.2], [.45, .95, 1.0, .85, .5])
        sc.ellipsoid((p[0], p[1] + r * .30, 0), (r * .95, r * 1.05, r * .34), k=r * .28)
    sc.ridge([(-.05, 1.50, .52), (.12, 1.74, .58), (.35, 2.02, .62)], [.12, .11, .08], [.04, .028, 0])
    return ax


def leg(sc):
    front = (1, 0, 0)
    with sc.into("leg"):
        sc.loft("thigh", "f h s w up dn n", [
            (-.94, 2.78, .29, .11, .30, .34, 2.0), (-.79, 2.46, .39, .27, .55, .56, 2.1), (-.66, 2.20, .44, .310, .50, .52, 2.1),
            (-.53, 1.94, .47, .275, .395, .41, 2.0), (-.42, 1.70, .47, .205, .265, .275, 2.0)], up=front, k=.09)
        sc.loft("shin", "f h s w up dn n", [
            (-.42, 1.74, .47, .200, .225, .245, 2.0), (-.53, 1.50, .46, .235, .205, .385, 2.0), (-.69, 1.24, .43, .205, .175, .315, 2.0),
            (-.84, 1.00, .40, .140, .135, .195, 2.0), (-.95, .81, .39, .122, .135, .155, 2.0)], up=front, k=.08, crease=(.010, .04))
        sc.loft("metatarsal", "f h s w up dn n", [
            (-.955, .83, .39, .125, .135, .150, 2.0), (-.83, .53, .387, .148, .125, .130, 2.2), (-.72, .29, .385, .190, .150, .150, 2.3)], up=front, k=.06)
        sc.ellipsoid((-.95, .79, .39), (.155, .135, .140), k=.06)
        sc.ridge([(-.75, 2.45, .64), (-.58, 2.12, .735), (-.42, 1.82, .70)], [.10, .10, .07], [-.008, -.016, -.004])
        sc.bump((-.23, 1.70, .48), (.11, .13, .13), .034)
        sc.ridge([(-.66, 1.60, .66), (-.74, 1.32, .62), (-.84, 1.08, .52)], [.09, .09, .06], [0, .022, 0])
        sc.ridge([(-.98, 1.12, .41), (-1.07, .84, .39), (-.97, .62, .387)], [.06, .05, .045], [0, .024, 0])
        for name, rows in (("toe3", [(-.72, .29, .388, .165), (-.50, .215, .390, .155), (-.30, .165, .390, .135), (-.16, .130, .390, .105)]),
                           ("toe2", [(-.73, .28, .320, .145), (-.58, .205, .270, .135), (-.44, .160, .240, .118), (-.355, .130, .220, .088)]),
                           ("toe4", [(-.74, .28, .450, .145), (-.60, .205, .505, .135), (-.465, .160, .540, .118), (-.380, .130, .562, .088)])):
            sc.loft(name, "f h s r", rows, n=36, k=.06, crease=(.008, .025))


def arm(sc):
    front = (1, 0, 0)
    with sc.into("arm"):
        sc.loft("upperarm", "f h s w up dn", [(1.44, 1.98, .40, .150, .215, .215), (1.32, 1.72, .455, .150, .185, .205), (1.19, 1.49, .49, .118, .135, .150), (1.08, 1.29, .50, .092, .105, .110)], n=44, up=front, k=.07)
        sc.loft("forearm", "f h s w up dn", [(1.08, 1.33, .50, .096, .105, .115), (1.14, 1.10, .485, .104, .105, .110), (1.23, .84, .455, .078, .080, .085), (1.30, .62, .43, .070, .074, .078)], n=44, up=front, k=.05,
                crease=(.006, .03))
        sc.loft("palm", "f h s w up dn", [(1.30, .64, .43, .070, .074, .078), (1.33, .45, .42, .078, .066, .070), (1.36, .27, .415, .094, .072, .075)], n=30, up=front, k=.04)
        sc.ellipsoid((1.300, .62, .43), (.084, .080, .078), k=.04)
        for i, rows in enumerate(([(1.355, .28, .385, .062), (1.405, .18, .372, .060), (1.455, .115, .364, .050)], [(1.360, .28, .425, .064), (1.415, .18, .430, .062), (1.468, .115, .433, .052)],
                                  [(1.345, .28, .465, .058), (1.385, .18, .482, .056), (1.420, .120, .495, .046)])):
            sc.loft(f"finger{i + 1}", "f h s r", rows, n=24, k=.035)
        sc.loft("finger5", "f h s r", [(1.28, .50, .475, .034), (1.245, .36, .515, .030), (1.235, .25, .530, .020)], n=24, up=front, k=.03)


def head(sc):
    with sc.local(HEAD), sc.into("head"):
        sc.net("skull", [
            (-.13, [(0, .300), (.040, .290), (.078, .250), (.095, .190), (.090, .120), (.062, .075), (.032, .062), (0, .060)]),
            (-.02, [(0, .365), (.058, .355), (.108, .305), (.132, .215), (.128, .110), (.096, .048), (.055, .032), (0, .038)]),
            (.11, [(0, .405), (.068, .395), (.122, .340), (.148, .232), (.148, .110), (.118, .034), (.078, .018), (0, .040)]),
            (.25, [(0, .402), (.066, .392), (.110, .328), (.130, .222), (.140, .110), (.124, .030), (.086, .012), (0, .045)]),
            (.40, [(0, .352), (.050, .340), (.082, .283), (.100, .195), (.114, .100), (.110, .022), (.076, .005), (0, .045)]),
            (.55, [(0, .295), (.042, .283), (.068, .236), (.086, .162), (.097, .085), (.096, .015), (.066, .000), (0, .040)]),
            (.70, [(0, .240), (.042, .228), (.070, .190), (.090, .132), (.101, .070), (.100, .010), (.070, -.005), (0, .030)]),
            (.82, [(0, .188), (.052, .178), (.092, .148), (.118, .104), (.128, .054), (.124, .004), (.086, -.010), (0, .020)]),
            (.91, [(0, .134), (.064, .124), (.110, .102), (.136, .072), (.143, .034), (.135, -.006), (.094, -.018), (0, .010)]),
            (.97, [(0, .080), (.058, .073), (.100, .058), (.121, .040), (.124, .016), (.113, -.010), (.074, -.020), (0, .000)])],
            n=120, tip=(1.005, .022))
        # The crest: two nasal tubes that sweep back over the neck.
        sc.loft("crest", "f h w up dn v nu nd", [(.50, .245, .030, .050, .055, 0, 2, 2), (.32, .345, .048, .080, .090, 0, 2, 2), (.12, .445, .060, .092, .110, 0, 2, 2), (-.10, .548, .060, .088, .100, 0, 2, 2),
                                                 (-.34, .652, .056, .083, .088, 0, 2, 2), (-.58, .738, .053, .078, .080, 0, 2, 2), (-.80, .790, .050, .073, .074, 0, 2, 2), (-.96, .806, .044, .060, .062, 0, 2, 2),
                                                 (-1.045, .806, .026, .034, .036, 0, 2, 2)], n=110, k=.07)
        for side in (.026,):
            sc.ridge([(.25, .335, .060), (-.10, .548, .060 + side * .2), (-.58, .738, .054), (-.92, .803, .046)], [.022, .026, .024, .016], [0, -.0065, -.0065, 0], n=50)
        with sc.local(Frame(origin=JAW_HINGE, pivot=JAW_HINGE, pitch=-JAW_OPEN)), sc.into("jaw"):
            sc.net("jaw", [
                (-.10, [(0, -.020), (.030, -.015), (.058, -.020), (.070, -.055), (.058, -.095), (.032, -.118), (0, -.122)]),
                (.02, [(0, .000), (.074, .008), (.112, .005), (.126, -.055), (.106, -.122), (.058, -.158), (0, -.163)]),
                (.15, [(0, -.010), (.094, .010), (.128, .008), (.138, -.055), (.116, -.128), (.062, -.168), (0, -.173)]),
                (.30, [(0, -.020), (.082, .000), (.113, -.002), (.121, -.050), (.100, -.112), (.056, -.147), (0, -.152)]),
                (.48, [(0, -.025), (.066, -.008), (.093, -.010), (.099, -.050), (.083, -.096), (.046, -.122), (0, -.126)]),
                (.65, [(0, -.030), (.062, -.015), (.087, -.018), (.093, -.050), (.077, -.085), (.043, -.105), (0, -.108)]),
                (.79, [(0, -.035), (.074, -.022), (.103, -.025), (.109, -.050), (.090, -.078), (.049, -.094), (0, -.097)]),
                (.88, [(0, -.035), (.082, -.025), (.114, -.028), (.120, -.048), (.100, -.070), (.053, -.083), (0, -.085)]),
                (.93, [(0, -.036), (.064, -.029), (.090, -.031), (.095, -.046), (.078, -.063), (.042, -.073), (0, -.075)])], n=90, centre=.5, tip=(.960, -.047))
            sc.loft("tongue", "f h w up dn", [(.15, -.040, .048, .024, .03), (.40, -.048, .046, .022, .03), (.66, -.050, .040, .018, .028), (.80, -.048, .024, .011, .018)], n=40, k=.014)
            sc.ridge([(.18, .004, .132), (.40, -.008, .104), (.62, -.016, .090), (.80, -.024, .106), (.90, -.028, .100), (.95, -.034, .050)], .018, [0, .006, .007, .008, .007, .003], n=36)
        sc.merge("jaw", "head", k=.045)
        # Cheek, brow, hollow before the eye, lips and the rim of the bill.
        sc.ridge([(.42, .300, .082), (.30, .352, .108), (.17, .365, .128), (.06, .330, .132)], [.040, .045, .046, .036], [0, .012, .014, 0], n=36)
        sc.bump((.44, .180, .104), (.12, .060, .04), -.016, pitch=-8)
        sc.bump((.07, .215, .140), (.085, .09, .05), -.012)
        sc.bump((.14, .060, .145), (.13, .060, .05), .016)
        sc.ridge([(.20, .028, .128), (.42, .020, .112), (.64, .010, .100), (.80, .002, .126), (.90, -.008, .138), (.975, -.012, .080)], .020, [0, .007, .009, .011, .011, .004], n=40)
        heads.eye(sc, (.215, .262, .096), .050, axis=(.20, .05, 1.0), opening=.74, k=.022, droop=-4)
        heads.nostril(sc, (.735, .145, .078), (.075, .022, .030), yaw=78, pitch=12, roll=-6)
        heads.ear(sc, (-.01, .190, .126), .022)


GRID = dict(bounds=((-5.36, 3.98), (-.035, 4.25), .78),
            knots=([(-5.3, .045), (-2.2, .030), (.8, .024), (1.8, .020), (2.0, .012), (2.8, .0085), (3.95, .0085)],
                   [(0, .010), (.25, .012), (.9, .020), (2.4, .022), (2.7, .016), (2.85, .0095), (4.2, .0095)],
                   [(0, .0085), (.17, .0085), (.28, .014), (.62, .016), (.77, .022)]))
VIEW_BODY = ((-.66, 2.05), 9.9)
VIEW_HEAD = ((3.05, 3.35), 2.3)
MESH = dict(triangles=7600, detail=dict(head=2.6, hand=1.5, foot=1.5))
CLAW = ((.110, .095, .080), (.38, .33, .26))
EYE = ((.62, .30, .08), (.25, .09, .03))
LID = (.20, .17, .13)
MOUTH = ((.62, .34, .30), (.24, .08, .07))
SWIM_DEPTH = .62
LOOK = dict(yaw=80, up=40, down=44)
CREST = np.array([(.50, .245, 0), (.32, .345, 0), (.12, .445, 0), (-.10, .548, 0), (-.34, .652, 0), (-.58, .738, 0), (-.80, .790, 0), (-.96, .806, 0), (-1.045, .806, 0)])
OLIVE, BACK, OCHRE, CREAM = (.265, .235, .125), (.120, .108, .070), (.455, .365, .200), (.735, .660, .500)
SPOT, RUST, SLATE, BEAK = (.640, .560, .375), (.560, .215, .075), (.070, .095, .130), (.105, .092, .080)


def clusters(sc):
    """Centres of the large scale clusters: three loose rows on the flank, from the neck to the middle of the tail."""
    if "clusters" in sc.marks:
        return sc.marks["clusters"]
    ax = sc.lofts["axial"]
    rng = np.random.default_rng(12)
    out = []
    for row, (ang, step, lo, hi) in enumerate(((62, .33, -3.9, 2.35), (39, .36, -3.5, 2.0), (15, .40, -2.9, 1.4))):
        for f in np.arange(lo + .5 * step * (row % 2), hi, step):
            s = float(ax.station(f=f + rng.uniform(-.07, .07)))
            p = ax.surface(s, ang + rng.uniform(-7, 7))[0]
            size = np.interp(f, [-3.9, -2, 0, 1.4, 2.35], [.45, .85, 1, .8, .5]) * rng.uniform(.75, 1.2)
            out.append((p[0], p[1], abs(p[2]), size))
    sc.marks["clusters"] = np.array(out)
    return sc.marks["clusters"]


def skin(c):
    size = scale_map(c, .0165, back=1.5, belly=1.6, face=.62, limb=.95, hand=.66, throat=.65, tail=.85)
    depth = np.full(len(c.p), .27) + .09 * smoothstep(.35, .05, c.belly) - .10 * c.near("eye", .07, .16) - .16 * crest(c)[1]
    return dict(size=size, depth=depth, aspect=aspect_map(c, belly=2.0))


def height(c):
    return wrinkles(c, .010, 30) + .0015 * c.noise(34, 3, 3) + .0005 * c.noise(190, 2, 4)


def feature_scales(sc):
    """Every cluster is one large rounded scale with five or six smaller ones around it."""
    ax = sc.lofts["axial"]
    rng = np.random.default_rng(5)
    pts, rad = [], []
    for f, h, s, k in clusters(sc):
        pts.append((f, h, s))
        rad.append(.040 * k)
        a0 = rng.uniform(0, 2 * np.pi)
        for j in range(6):
            a = a0 + j * np.pi / 3 + rng.uniform(-.2, .2)
            d = .068 * k * rng.uniform(.95, 1.15)
            q = float(ax.station(f=f + d * np.cos(a)))
            here = np.array((f, h, s))
            n = ax.surface(q, 0)[0] * 0 + np.array((0, .55, .83))
            up = np.cross((1, 0, 0), n)
            pts.append(tuple(here + d * np.cos(a) * np.array((1, 0, 0)) + d * np.sin(a) * up / np.linalg.norm(up)))
            rad.append(.026 * k * rng.uniform(.85, 1.15))
    for f in np.arange(-4.8, 2.1, .105):
        rad.append(.030 * np.interp(f, [-4.8, -2, 1, 2.1], [.5, 1, 1, .6]))
        pts.append(ax.surface(float(ax.station(f=f)), 90)[0])
    p = np.array(pts)
    p[:, 2] = np.abs(p[:, 2])
    return p, np.array(rad)


def crest(c):
    """(0 at the brow .. 1 at the tip, mask of the crest)."""
    from dinolib.rig import nearest_on
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(CREST, axis=0), axis=1))])
    a, d = nearest_on(c.hp, CREST, s)
    t = np.clip(a / s[-1], 0, 1)
    free = smoothstep(.10, .24, t)               # the front part is still the face
    return t, c.head * free * smoothstep(.165, .095, d)


def paint(c):
    g, h = c.g, c.hp
    n1, n2, n3 = c.noise(1.0, 4, 21), c.noise(4.2, 4, 22), c.noise(15, 3, 26)
    under = np.clip(c.belly * (1 - .5 * c.leg) + .10 * n1 + .05 * n2, 0, 1)
    col = ramp(under, [(0, BACK), (.16, (.190, .168, .098)), (.36, OLIVE), (.54, OCHRE), (.74, (.610, .520, .345)), (1, CREAM)])
    # Dark wavy saddle bands on the back, denser towards the tail where they become rings.
    wave = c.along + .22 * n1 + .07 * n2 + .10 * np.sin(c.ang * 2.6 + 1.2)
    band = smoothstep(.30, .80, np.sin(wave * 2 * np.pi / .62) * .5 + .5 + .30 * n2)
    reach = smoothstep(.52, .22, c.belly + .10 * n2) + .8 * g["tail"] * smoothstep(.95, .55, c.belly)
    band = band * np.clip(reach, 0, 1) * (1 - c.head) * (1 - .8 * c.leg) * (1 - c.arm)
    col = mix(col, np.broadcast_to((.088, .074, .052), col.shape), .62 * band)
    # Pale spots around the clusters of large scales, with a dark seam.
    q = clusters(c.sc)
    w = c.p * (1, 1, 1)
    w[:, 2] = np.abs(w[:, 2])
    w = w + .020 * np.stack([c.noise(11, 2, 31 + k) for k in range(3)], 1)
    from scipy.spatial import cKDTree
    d, i = cKDTree(q[:, :3]).query(w, k=1)
    r = d / (.112 * q[i, 3])
    body = (1 - c.head) * (1 - .9 * c.arm) * (1 - .7 * np.clip(g["shin"] + g["meta"] + g["foot"], 0, 1))
    col = mix(col, np.broadcast_to((.105, .085, .055), col.shape), .48 * body * np.exp(-((r - 1.18) / .22) ** 2))
    col = mix(col, np.broadcast_to(SPOT, col.shape), .80 * body * smoothstep(1.06, .70, r))
    # A rusty stripe runs from the cheek down the side of the neck.
    side = np.exp(-((c.belly - .46 - .05 * n1) / .15) ** 2) * np.clip(g["neck"] + .4 * g["head"], 0, 1)
    col = mix(col, np.broadcast_to((.470, .225, .095), col.shape), .58 * side * (1 - .4 * smoothstep(0, .6, n2)))
    # Lower legs and arms turn dark like stockings.
    sock = np.clip(.9 * g["meta"] + g["foot"] + .45 * g["shin"] + g["hand"] + .45 * g["forearm"], 0, 1)
    col = mix(col, np.broadcast_to((.165, .140, .095), col.shape), .62 * sock)
    # Head: olive brow, pale cheek and throat, dark mask through the eye, dark beak.
    top = smoothstep(.16, .30, h[:, 1] + .04 * n2)
    col = mix(col, np.broadcast_to((.215, .165, .090), col.shape), .70 * c.head * top)
    col = mix(col, np.broadcast_to((.700, .600, .420), col.shape), .55 * c.head * (1 - top) * smoothstep(.62, .40, h[:, 0]))
    line = np.exp(-((h[:, 1] - (.262 - .20 * (h[:, 0] - .215))) / .036) ** 2) * smoothstep(.02, .12, h[:, 0]) * smoothstep(.70, .50, h[:, 0])
    col = mix(col, np.broadcast_to((.085, .070, .055), col.shape), .80 * c.head * np.clip(line + .9 * c.near("eye", .060, .115), 0, 1))
    t, on = crest(c)
    flame = ramp(t + .035 * n2 + .02 * n3, [(0, (.300, .200, .090)), (.22, (.480, .250, .090)), (.48, RUST), (.66, (.470, .130, .060)), (.76, (.160, .085, .080)), (.86, SLATE), (1, (.045, .065, .095))])
    rings = smoothstep(.55, .9, np.sin((t + .012 * n2) * 2 * np.pi * 7.5) * .5 + .5) * smoothstep(.25, .4, t) * smoothstep(.95, .8, t)
    flame = flame * (1 - .34 * rings[:, None])
    col = mix(col, flame, .94 * on)
    bill = c.head * smoothstep(.72, .84, h[:, 0] + .03 * n2)
    col = mix(col, np.broadcast_to(BEAK, col.shape), .88 * bill)
    lip = np.exp(-(lip_distance(c) / .018) ** 2) * c.head
    col = mix(col, np.broadcast_to((.120, .095, .080), col.shape), .55 * lip)
    col = finish(c, col, dust=(.45, .38, .27), dust_amount=.50)
    rough = .76 - .10 * c.edge * smoothstep(.5, .1, c.belly) + .06 * n3 - .22 * bill - .14 * on - .12 * lip
    return col, rough, scars(c, [[(-.35, 2.86, .40), (-.10, 2.50, .56), (.12, 2.10, .62)], [(-.12, 2.90, .38), (.12, 2.52, .57), (.32, 2.14, .63)], [(.10, 2.90, .36), (.34, 2.54, .57), (.52, 2.20, .62)],
                                 [(-1.05, 2.60, .52), (-.80, 2.25, .68), (-.62, 1.95, .70)], [(1.80, 2.55, .25), (1.95, 2.35, .29), (2.02, 2.15, .27)]], .020)


# --- movement --------------------------------------------------------------------------------------------------------------
# Strolls and feeds on four legs, flees on two.
ANIM = dict(
    quadruped=True,
    walk=dict(speed=1.6, stride=2.25, duty=.68, lift=.085, heel=40, heel_swing=54, toe_up=10, curl=18, bob=.010, vault=1.0, sway=.022, roll=2.2, yaw=3.6, pitch=.7, narrow=.30, shift=.02, crouch=-.018,
              phases={"HR": 0.0, "FR": .25, "HL": .5, "FL": .75}, fore=dict(duty=.68, lift=.070, heel=30, heel_swing=46, toe_up=8, curl=26, narrow=.12, shift=.0), fore_sway=1.2, clav=10,
              nod=2.6, neck=-4, gaze=2, tail=12, tail_lag=.065, tail_bounce=2.5),
    run=dict(speed=11.0, stride=5.6, duty=.37, lift=.19, heel=56, heel_swing=86, toe_up=12, curl=34, push=.42, bob=.024, vault=-1.0, sway=.016, roll=2.6, yaw=6.0, pitch=1.8, lean=9, narrow=.48, shift=.01, crouch=-.085,
             phases={"HR": 0.0, "HL": .5, "FR": .5, "FL": 0.0}, carry=dict(f=.03, h=.33, swing=.06, heel=58, toes=-48), spine_yaw=1.1, neck=-9, curve=-6, nod=3.0, tail=12, tail_lag=.07, tail_lift=-5, tail_bounce=5, jaw=4),
    turn=dict(duty=.70, lift=.075), turn_angle=40, turn_time=2.2,
    attack_kind="stomp", attack_radius=.30, idle=dict(sway=.012, look=9, neck=-3, tail=13, turn=34, **{"raise": 12}), alert=dict(pitch=3, neck=17, curl=6, head=-4, tail=6),
    roar=dict(time=3.0, open=15, neck=26, head=12, shake=1.4, rear_up=5), reach=dict(pitch=10, spine=12, neck=66, crouch=.10, head=48, tail=6, f=.03),
    rest_pose=dict(pitch=1, neck=-4, curl=6, rise=.0, fold=76, fold_fore=70), lie_time=2.6, sleep_yaw=34, sleep_tail=30, death=dict(time=2.9, neck=-6))


def clips(k):
    """Rearing stomp, tail swipe, the long call of the crest and the jump start on two legs."""
    T = 1.75
    up, down = .86, 1.18
    fore = lambda late: dict(f=[(0, 0), (.34, 0), (.60 + late, .05), (up + late, .13), (down - .06, .17), (down, .15), (1.38 + late, .15), (1.55 + late, .05), (T, 0)],
                             h=[(0, 0), (.34, .0), (.60 + late, .26), (up + late, .44), (1.02, .36), (down, 0), (1.38 + late, 0), (1.48 + late, .045), (1.60 + late, 0), (T, 0)],
                             heel=[(0, 0), (.34, 12), (.60 + late, 58), (up + late, 44), (down - .08, 4), (down, 0), (T, 0)], toes=[(0, 0), (.36, -6), (.62 + late, -52), (up + late, -30), (down - .05, 6), (down, 0), (T, 0)])
    stomp = k.make(T, dict(pitch=[(0, 0), (.34, -6), (up, 24), (1.0, 20), (down + .03, -6), (1.38, -3), (T, 0)], f=[(0, 0), (.34, -.05), (up, -.03), (down, .10), (1.40, .08), (T, 0)], h=[(0, 0), (.34, -.055), (up, .0), (down + .03, -.055), (1.4, -.02), (T, 0)],
                           sp_pitch=[(0, 0), (.34, -4), (up, 9), (down, -5), (T, 0)], nk_pitch=[(0, 0), (.34, -12), (up, 18), (down, -14), (1.4, -5), (T, 0)], level=.6, hd_pitch=[(0, 0), (.34, 6), (up, -12), (down + .05, 8), (T, 0)],
                           jaw=[(0, 0), (.45, 8), (up, 17), (down, 9), (1.45, 2), (T, 0)], tl_pitch=[(0, 0), (.34, 8), (up, -9), (down, 9), (T, 0)], tl_yaw=[(0, 0), (.6, 10), (1.2, -9), (T, 0)], blink=blink_at(down), breath=[(0, 0), (.5, 1.6), (down, -1), (T, 0)]),
                   {"FR": fore(0.0), "FL": fore(.045)}, hit=down)
    T = 1.5
    sweep = k.make(T, dict(yaw=[(0, 0), (.36, -11), (.70, 13), (T, 0)], sp_yaw=[(0, 0), (.36, -9), (.7, 10), (T, 0)], h=[(0, 0), (.36, -.03), (.7, -.02), (T, 0)], roll=[(0, 0), (.36, 3), (.7, -4), (T, 0)], nk_yaw=[(0, 0), (.3, 26), (.72, -24), (T, 0)],
                           level=.5, jaw=[(0, 0), (.4, 8), (.9, 3), (T, 0)], tl_yaw=[(0, 0), (.35, -66), (.68, 96), (1.0, 30), (T, 0)], tl_pitch=[(0, 0), (.35, 6), (.7, -4), (T, 0)]), hit=.68, tail_lag=.035)
    # The call: the head goes up, the throat pumps air through the crest, the whole body hums.
    T = 2.9
    pulse = [(.70 + .17 * i, (1.0 if i % 2 == 0 else .25) * (1 - i / 16)) for i in range(11)]
    call = k.make(T, dict(pitch=[(0, 0), (.45, -3), (.75, 6), (2.3, 6), (T, 0)], f=[(0, 0), (.45, -.02), (.8, .02), (2.3, .02), (T, 0)], h=[(0, 0), (.45, -.025), (.8, .006), (2.3, .004), (T, 0)], sp_pitch=[(0, 0), (.75, 6), (2.3, 6), (T, 0)],
                          nk_pitch=[(0, 0), (.45, -14), (.85, 34), (1.6, 38), (2.3, 33), (T, 0)], nk_curl=[(0, 0), (.45, -8), (.9, 12), (2.3, 10), (T, 0)], level=.95, hd_pitch=[(0, 0), (.45, -10), (.85, 16), (1.6, 22), (2.3, 16), (T, 0)],
                          nk_yaw=[(0, 0), (.9, -6), (1.6, 8), (2.3, -3), (T, 0)], jaw=[(0, 0), (.5, 2), (.8, 13), (2.2, 11), (2.5, 2), (T, 0)], throat=[(0, 0), (.55, .2)] + pulse + [(2.6, 0), (T, 0)], tl_pitch=[(0, 0), (.9, 9), (2.3, 7), (T, 0)],
                          tl_yaw=[(0, 0), (.9, 12), (1.6, -12), (2.3, 8), (T, 0)], breath=[(0, 0), (.5, 2.4), (2.3, -1.6), (T, 0)], blink=[(0, 0), (.8, .0), (1.0, .55), (2.2, .55), (2.5, 0), (T, 0)]), hit=.85)
    # Jump start: weight on the hind legs, chest up, forelegs tucked.
    T = 1.0
    tuck = lambda late: dict(f=[(0, 0), (.20, 0), (.50 + late, .04), (T, .03)], h=[(0, 0), (.20, 0), (.50 + late, .30), (T, .33)], heel=[(0, 0), (.22, 14), (.5 + late, 58), (T, 58)], toes=[(0, 0), (.22, -8), (.5 + late, -48), (T, -48)])
    start = k.make(T, dict(pitch=[(0, 0), (.20, -5), (.55, 15), (T, 9)], h=[(0, 0), (.20, -.085), (.55, -.03), (T, -.075)], f=[(0, 0), (.20, -.05), (.60, .06), (T, .03)], sp_pitch=[(0, 0), (.55, 5), (T, 0)], nk_pitch=[(0, 0), (.2, -8), (.5, 14), (T, -6)], level=.9,
                           jaw=[(0, 0), (.35, 12), (.8, 5), (T, 3)], tl_pitch=[(0, 0), (.2, 9), (.6, -8), (T, -5)], tl_yaw=[(0, 0), (.4, 12), (T, -6)], breath=[(0, 0), (.2, 1.5), (T, -.6)]), {"FR": tuck(0.0), "FL": tuck(.05)}, hit=.42)
    return {"attack": stomp, "attack_2": sweep, "ability_1": call, "ability_2": start}


def blink_at(t):
    return [(0, 0), (t - .08, 0), (t, 1), (t + .12, 1), (t + .25, 0)]
