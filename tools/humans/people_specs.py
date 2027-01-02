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
        trousers=dict(bottom=-0.55, slack=0.075),
        boots=dict(top=-0.530, shaft=0.021, flare=0.010, sole=0.026),
        hair=dict(style="short", volume=0.008, grey=0.10), hat_y=0.056,
        look=dict(tone=(0.655, 0.465, 0.355), hair=(0.150, 0.098, 0.060), stubble=0.75, age=0.75, iris=(0.19, 0.24, 0.22), tan=0.6),
        wear=[("collar", dict(stand=0.030, fall=0.052, gap=0.24)), ("scarf",), ("belt",), ("pouch", dict(deg=-52)), ("pouch", dict(deg=-78, size=(0.075, 0.095, 0.038))), ("cartridges",), ("knife", dict(deg=92)),
              ("pocket", dict(x=0.088, y=0.455, w=0.105, h=0.120)), ("pocket", dict(x=0.100, y=0.105, w=0.125, h=0.115, flap=0.34)),
              ("pocket", dict(surface="pants", y=-0.16, w=0.12, h=0.15, side=68, flap=0.3, kind="trousers")),
              ("hat", dict(style="outback")), ("backpack",)],
        paint=dict(
            jacket=dict(color=(0.300, 0.272, 0.170), stitch=(0.56, 0.49, 0.33), seed=3, soil=0.38), trousers=dict(color=(0.275, 0.222, 0.155), stitch=(0.50, 0.42, 0.29), seed=9, soil=0.60),
            patch=(0.215, 0.135, 0.080), shirt=(0.150, 0.155, 0.150), leather=(0.205, 0.125, 0.074), boot=(0.225, 0.138, 0.080), felt=(0.235, 0.160, 0.098), scarf=(0.370, 0.085, 0.060),
            pack=(0.262, 0.235, 0.150), roll=(0.300, 0.115, 0.085), gloves=(0.385, 0.255, 0.160), button=(0.13, 0.085, 0.055)),
    ),
}
