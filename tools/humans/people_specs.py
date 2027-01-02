"""Who is who: body shape, clothes and colours. Colours are sRGB 0..1."""

MALE = "macrodetails/caucasian-male-young"
AVG, MAX, MIN = (f"macrodetails/universal-male-young-{m}muscle-averageweight" for m in ("average", "max", "min"))
FEMALE, F_AVG = "macrodetails/caucasian-female-young", "macrodetails/universal-female-young-averagemuscle-averageweight"

PEOPLE = {
    "hunter": dict(
        body={MALE: 0.75, "macrodetails/caucasian-male-old": 0.25, AVG: 0.55, MAX: 0.45, "chin/chin-width-incr": 0.35, "chin/chin-prominent-incr": 0.3, "nose/nose-hump-incr": 0.35, "nose/nose-scale-vert-incr": 0.2,
              "cheek/l-cheek-bones-incr": 0.45, "cheek/r-cheek-bones-incr": 0.5, "eyebrows/eyebrows-angle-down": 0.35, "eyes/l-eye-height2-decr": 0.30, "eyes/r-eye-height2-decr": 0.34,
              "mouth/mouth-angles-down": 0.25, "head/head-rectangular": 0.35, "ears/l-ear-scale-decr": 0.3, "ears/r-ear-scale-decr": 0.3, "cheek/l-cheek-volume-decr": 0.4, "cheek/r-cheek-volume-decr": 0.35},
        budget=dict(head=2900, hand=560, jacket=4200, trousers=2300),
        jacket=dict(hem=0.045, tail=0.085, ease=0.014, waist_ease=0.019, sleeve_ease=0.015, slack=0.085, body_slack=0.40),
        trousers=dict(bottom=-0.60, slack=0.080),
        boots=dict(top=-0.575, shaft=0.017, flare=0.006, sole=0.026),
        hair=dict(style="short", volume=0.008, grey=0.10), hat_y=0.056,
        look=dict(tone=(0.655, 0.465, 0.355), hair=(0.150, 0.098, 0.060), stubble=0.75, age=0.75, iris=(0.19, 0.24, 0.22), tan=0.6),
        wear=[("collar", dict(stand=0.030, fall=0.052, gap=0.24)), ("scarf",), ("belt",), ("pouch", dict(deg=-52)), ("pouch", dict(deg=-78, size=(0.075, 0.095, 0.038))), ("cartridges",), ("knife", dict(deg=92)),
              ("pocket", dict(x=0.088, y=0.455, w=0.105, h=0.120)), ("pocket", dict(x=0.100, y=0.105, w=0.125, h=0.115, flap=0.34)),
              ("pocket", dict(surface="pants", y=-0.16, w=0.12, h=0.15, side=68, flap=0.3, kind="trousers")),
              ("hat", dict(style="outback")), ("backpack",)],
        paint=dict(
            jacket=dict(color=(0.395, 0.365, 0.245), stitch=(0.64, 0.57, 0.40), seed=3, soil=0.36), trousers=dict(color=(0.385, 0.318, 0.228), stitch=(0.60, 0.51, 0.36), seed=9, soil=0.62),
            patch=(0.300, 0.195, 0.120), shirt=(0.230, 0.235, 0.225), leather=(0.285, 0.180, 0.110), boot=(0.300, 0.190, 0.115), felt=(0.325, 0.232, 0.150), scarf=(0.470, 0.115, 0.080),
            pack=(0.360, 0.325, 0.215), roll=(0.395, 0.160, 0.115), gloves=(0.430, 0.295, 0.190), button=(0.17, 0.115, 0.075)),
    ),
    "researcher": dict(
        body={"macrodetails/african-male-young": 1.0, AVG: 0.9, MIN: 0.1, "head/head-oval": 0.3, "nose/nose-scale-horiz-incr": 0.15, "chin/chin-height-incr": 0.2},
        budget=dict(head=2400, hand=760, jacket=3000, trousers=1900),
        jacket=dict(hem=0.045, tail=0.05, ease=0.013, waist_ease=0.022, sleeve_ease=0.016, slack=0.085, body_slack=0.5, cuff=0.03, sleeve_to=0.185, belted=False),
        trousers=dict(bottom=-0.66, slack=0.075), hand_to=0.215,
        boots=dict(top=-0.645, shaft=0.018, flare=0.004, sole=0.024),
        hair=dict(style="short", volume=0.004, width=0.0016), beard=dict(volume=0.004, length=0.6, color=(0.050, 0.042, 0.038)), hat_y=0.056,
        look=dict(tone=(0.425, 0.280, 0.198), red=(0.43, 0.170, 0.120), lips=(0.42, 0.225, 0.190), hair=(0.045, 0.038, 0.034), age=0.35, iris=(0.10, 0.055, 0.025), tan=0.1, seed=141, grime=0.12),
        wear=[("collar", dict(stand=0.028, fall=0.050, gap=0.30)), ("rolled",), ("vest",), ("belt",), ("pouch", dict(deg=-70, size=(0.075, 0.095, 0.036))),
              ("pocket", dict(x=0.100, y=0.43, w=0.092, h=0.10, kind="vest")), ("pocket", dict(x=0.112, y=0.235, w=0.105, h=0.115, kind="vest")), ("glasses",), ("hat", dict(style="boonie")), ("satchel", dict(side=-1))],
        paint=dict(
            jacket=dict(color=(0.560, 0.585, 0.560), stitch=(0.74, 0.74, 0.70), seed=103, soil=0.24), trousers=dict(color=(0.455, 0.405, 0.305), stitch=(0.66, 0.58, 0.44), seed=109, soil=0.5),
            vest=dict(color=(0.520, 0.440, 0.300), stitch=(0.72, 0.64, 0.47), seed=113, soil=0.3), shirt=(0.62, 0.62, 0.60), leather=(0.300, 0.190, 0.115), boot=(0.365, 0.245, 0.150), pack=(0.340, 0.300, 0.205),
            cap=dict(color=(0.480, 0.420, 0.295)), webbing=(0.235, 0.205, 0.140), button=(0.30, 0.26, 0.21), scarf=(0.2, 0.2, 0.25)),
    ),
    "researcher_f": dict(
        body={FEMALE: 1.0, F_AVG: 1.0, "head/head-oval": 0.35, "cheek/l-cheek-bones-incr": 0.3, "cheek/r-cheek-bones-incr": 0.3, "nose/nose-scale-horiz-decr": 0.2, "eyes/l-eye-scale-incr": 0.12, "eyes/r-eye-scale-incr": 0.12},
        budget=dict(head=2400, hand=760, jacket=3000, trousers=1900),
        jacket=dict(hem=0.035, tail=0.035, ease=0.011, waist_ease=0.016, sleeve_ease=0.014, slack=0.080, body_slack=0.45, cuff=0.03, sleeve_to=0.160, belted=False),
        trousers=dict(bottom=-0.60, slack=0.065, ease=0.013), hand_to=0.190, neckline=0.10,
        boots=dict(top=-0.585, shaft=0.014, flare=0.004, sole=0.022),
        hair=dict(style="tied", volume=0.010), hat_y=0.060,
        look=dict(tone=(0.765, 0.580, 0.480), red=(0.72, 0.36, 0.30), lips=(0.66, 0.335, 0.30), hair=(0.285, 0.135, 0.060), brow_color=None, brow=0.72, age=0.05, iris=(0.16, 0.26, 0.17), tan=0.2, freckles=0.5, make_up=0.35, seed=241, grime=0.10),
        wear=[("collar", dict(stand=0.026, fall=0.046, gap=0.34)), ("rolled",), ("vest", dict(gap=0.034)), ("belt", dict(width=0.034)), ("pouch", dict(deg=72, size=(0.070, 0.085, 0.034))),
              ("pocket", dict(x=0.098, y=0.215, w=0.095, h=0.105, kind="vest")), ("ponytail",), ("hat", dict(style="cap")), ("binoculars", dict(y=0.33))],
        paint=dict(
            jacket=dict(color=(0.300, 0.445, 0.470), stitch=(0.55, 0.66, 0.66), seed=203, soil=0.22), trousers=dict(color=(0.420, 0.385, 0.305), stitch=(0.62, 0.56, 0.45), seed=209, soil=0.5),
            vest=dict(color=(0.565, 0.485, 0.345), stitch=(0.75, 0.67, 0.50), seed=213, soil=0.28), shirt=(0.70, 0.69, 0.66), leather=(0.355, 0.225, 0.135), boot=(0.385, 0.255, 0.155), pack=(0.340, 0.300, 0.205),
            cap=dict(color=(0.505, 0.430, 0.300)), webbing=(0.10, 0.095, 0.080), button=(0.32, 0.28, 0.23), scarf=(0.25, 0.40, 0.42)),
    ),
    "worker": dict(
        body={MALE: 1.0, MAX: 0.75, "macrodetails/universal-male-young-maxmuscle-maxweight": 0.25, "head/head-square": 0.5, "nose/nose-volume-incr": 0.3, "neck/neck-scale-horiz-incr": 0.3, "chin/chin-width-incr": 0.4},
        budget=dict(head=2500, hand=760, jacket=3200, trousers=1900),
        jacket=dict(hem=0.050, tail=0.0, ease=0.013, waist_ease=0.020, sleeve_ease=0.016, slack=0.085, body_slack=0.5, sleeve_to=0.170),
        trousers=dict(bottom=-0.64, slack=0.080, ease=0.018), hand_to=0.20, neckline=0.10,
        boots=dict(top=-0.625, shaft=0.018, flare=0.005, sole=0.028),
        hair=dict(style="short", volume=0.007), beard=dict(volume=0.011, length=1.3, color=(0.215, 0.105, 0.050)), hat_y=0.056,
        look=dict(tone=(0.715, 0.500, 0.400), red=(0.68, 0.28, 0.22), hair=(0.215, 0.110, 0.055), age=0.55, iris=(0.15, 0.22, 0.30), tan=0.7, seed=341, grime=0.45),
        wear=[("collar", dict(stand=0.026, fall=0.048, gap=0.32)), ("rolled",), ("belt", dict(width=0.046)), ("tools",), ("pouch", dict(deg=-62, size=(0.105, 0.125, 0.050))), ("pouch", dict(deg=48, size=(0.070, 0.085, 0.040))),
              ("pocket", dict(x=0.092, y=0.45, w=0.100, h=0.110)), ("suspenders",), ("hat", dict(style="helmet"))],
        paint=dict(
            jacket=dict(color=(0.42, 0.10, 0.08), pattern="plaid", stitch=(0.30, 0.10, 0.08), seed=303, soil=0.30), trousers=dict(color=(0.215, 0.265, 0.345), stitch=(0.66, 0.50, 0.28), seed=309, soil=0.65, mottling=0.16),
            shirt=(0.58, 0.57, 0.54), leather=(0.330, 0.205, 0.120), boot=(0.420, 0.275, 0.150), pack=(0.30, 0.27, 0.19), helmet=(0.760, 0.475, 0.090), gloves=(0.520, 0.420, 0.280), gloves_full=True, webbing=(0.09, 0.085, 0.08),
            button=(0.60, 0.56, 0.50), scarf=(0.2, 0.2, 0.25)),
    ),
    "trader": dict(
        body={"macrodetails/caucasian-male-old": 0.55, MALE: 0.45, "macrodetails/universal-male-young-averagemuscle-maxweight": 0.55, AVG: 0.45, "head/head-round": 0.5, "head/head-fat-incr": 0.5, "nose/nose-volume-incr": 0.5,
              "nose/nose-scale-horiz-incr": 0.2, "neck/neck-double-incr": 0.5, "stomach/stomach-tone-decr": 0.4},
        budget=dict(head=2400, hand=520, jacket=3200, trousers=1900),
        jacket=dict(hem=0.045, tail=0.04, ease=0.014, waist_ease=0.022, sleeve_ease=0.018, slack=0.090, body_slack=0.45, belted=False),
        trousers=dict(bottom=-0.66, slack=0.080, ease=0.018), neckline=0.09,
        boots=dict(top=-0.645, shaft=0.018, flare=0.004, sole=0.024),
        hair=dict(style="receding", volume=0.005, grey=0.75), beard=dict(volume=0.008, length=1.0, grey=0.8, color=(0.30, 0.27, 0.24)), hat_y=0.056,
        look=dict(tone=(0.730, 0.515, 0.415), red=(0.72, 0.28, 0.22), hair=(0.26, 0.23, 0.20), age=0.95, iris=(0.20, 0.16, 0.09), tan=0.5, seed=441, grime=0.15),
        wear=[("collar", dict(stand=0.030, fall=0.052, gap=0.20)), ("scarf",), ("vest", dict(gap=0.022, vneck=0.16)), ("belt", dict(width=0.048)), ("pouch", dict(deg=-40, size=(0.125, 0.105, 0.050))), ("pouch", dict(deg=55, size=(0.085, 0.095, 0.042))),
              ("pocket", dict(x=0.120, y=0.235, w=0.095, h=0.075, kind="vest", flap=0.0, button=False)), ("hat", dict(style="outback", brim=0.070, crown=0.098, curl=0.014, droop=0.016))],
        paint=dict(
            jacket=dict(color=(0.640, 0.585, 0.475), stitch=(0.78, 0.72, 0.58), seed=403, soil=0.26), trousers=dict(color=(0.300, 0.250, 0.200), stitch=(0.52, 0.44, 0.33), seed=409, soil=0.5),
            vest=dict(color=(0.330, 0.185, 0.110), stitch=(0.62, 0.48, 0.30), seed=413, soil=0.22, grain=0.0030), shirt=(0.60, 0.56, 0.48), leather=(0.255, 0.155, 0.090), boot=(0.250, 0.155, 0.095), felt=(0.420, 0.345, 0.245),
            scarf=(0.130, 0.235, 0.245), pack=(0.30, 0.27, 0.19), button=(0.55, 0.42, 0.22)),
    ),
    "ranger": dict(
        body={"macrodetails/asian-male-young": 1.0, AVG: 0.5, MAX: 0.5, "head/head-rectangular": 0.25, "chin/chin-width-incr": 0.2},
        budget=dict(head=2400, hand=520, jacket=3200, trousers=1900),
        jacket=dict(hem=0.050, tail=0.0, ease=0.012, waist_ease=0.018, sleeve_ease=0.014, slack=0.080, body_slack=0.45),
        trousers=dict(bottom=-0.60, slack=0.080, ease=0.017),
        boots=dict(top=-0.580, shaft=0.016, flare=0.005, sole=0.026),
        hair=dict(style="short", volume=0.004), hat_y=0.058,
        look=dict(tone=(0.665, 0.480, 0.345), red=(0.62, 0.30, 0.21), lips=(0.52, 0.29, 0.235), hair=(0.040, 0.034, 0.032), stubble=0.25, age=0.25, iris=(0.085, 0.048, 0.026), tan=0.5, seed=541, grime=0.2),
        wear=[("collar", dict(stand=0.028, fall=0.048, gap=0.18)), ("vest", dict(gap=0.016, vneck=0.10, hem=0.10, lift=0.013, smooth=16)), ("belt", dict(width=0.046)), ("pouch", dict(deg=-60, size=(0.080, 0.110, 0.044))), ("pouch", dict(deg=-95, size=(0.080, 0.120, 0.048))), ("pouch", dict(deg=62, size=(0.080, 0.110, 0.044))),
              ("pocket", dict(x=0.078, y=0.300, w=0.078, h=0.135, kind="vest", flap=0.34, depth=0.024)), ("pocket", dict(x=0.100, y=0.465, w=0.085, h=0.075, kind="vest", flap=0.40)), ("radio", dict(side=1, y=0.475)),
              ("pocket", dict(surface="pants", y=-0.16, w=0.125, h=0.155, side=72, flap=0.3, kind="trousers")), ("hat", dict(style="cap"))],
        paint=dict(
            jacket=dict(color=(0.330, 0.350, 0.255), stitch=(0.52, 0.53, 0.40), seed=503, soil=0.28), trousers=dict(color=(0.290, 0.300, 0.225), stitch=(0.48, 0.48, 0.36), seed=509, soil=0.58),
            vest=dict(color=(0.215, 0.220, 0.170), stitch=(0.36, 0.36, 0.28), seed=513, soil=0.30), shirt=(0.215, 0.220, 0.190), leather=(0.120, 0.105, 0.085), boot=(0.155, 0.125, 0.095), pack=(0.25, 0.25, 0.18),
            cap=dict(color=(0.300, 0.320, 0.230)), gloves=(0.180, 0.170, 0.140), webbing=(0.11, 0.11, 0.085), button=(0.14, 0.14, 0.11)),
    ),
}
