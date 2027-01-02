"""The five camps and other built places: which prop stands where (metres from the middle of the camp, x east, z south, yaw in degrees,
people and fronts look along -Z turned by yaw). register() turns them into POI data, gen_places.py into geometry."""
import numpy as np

import layout as L

PAD = {p[0]: p for p in L.PADS}


def ring(x, z, r, count, start=0.0):
    a = np.radians(start) + np.arange(count) * 2 * np.pi / count
    return [(x + r * np.cos(b), z + r * np.sin(b), float(np.degrees(np.arctan2(np.cos(b), np.sin(b))))) for b in a]


def fire_place(x, z, seats, start, r=2.55):
    """Campfire with log seats; the seats look at the fire. Returns props and sit points."""
    props, sits = [("campfire", x, z, 0)], []
    for sx, sz, yaw in ring(x, z, r, seats, start):
        props.append(("log_seat", sx, sz, yaw))
        sits.append(dict(x=sx, z=sz, yaw=yaw, height=0.45))
    return props, sits


def talk(x, z, yaw, n):
    """Two people, 1.1 m apart, looking at each other."""
    a = np.radians(yaw)
    fx, fz = -np.sin(a) * 0.55, -np.cos(a) * 0.55
    return [("idle", x - fx, z - fz, yaw, n), ("idle", x + fx, z + fz, yaw + 180, n)]


def by(kind, x, z, yaw, d, back=False):
    """Somebody who stands d metres in front of (or behind) a prop and looks at it."""
    a = np.radians(yaw)
    s = -1.0 if back else 1.0
    return (kind, x - np.sin(a) * d * s, z - np.cos(a) * d * s, yaw if back else yaw + 180)


CAMPS = {}

fire, sits = fire_place(0, 5, 4, 45)
CAMPS["main_camp"] = dict(
    name="Main Camp", radius=46, origin="main_camp",
    props=fire + [
        ("tent_command", -2, -12.5, 180), ("table_map", -2.2, -6.6, 0), ("radio_table", 1.9, -7.6, 200), ("antenna", 6.2, -14.5, 0), ("crate_open", -5.2, -7.0, 20), ("crate", -6.0, -8.1, 75),
        ("mission_board", 9.2, -4.2, 130), ("trader_stall", 17.5, 3.0, 90), ("crate_stack", 20.9, 7.3, 80), ("crate", 15.0, 7.0, 15), ("barrel", 15.2, -0.6, 0), ("barrel", 15.9, -1.2, 40), ("sacks", 19.6, -1.9, 100),
        ("wagon", 22.5, -11.5, 65), ("crate_stack", 18.3, -14.6, 200), ("crate", 16.6, -15.8, 35), ("tent_ridge", -15.5, -2.5, -95), ("tent_ridge", -17.0, 4.0, -85), ("tent_ridge", -15.8, 10.6, -62),
        ("tent_ridge", -11.5, 16.4, -35), ("tent_wall", 12.0, 17.5, 35), ("lantern_post", 8.6, 11.0, 0), ("cot", 7.4, 18.5, 35), ("tarp", -1.0, 21.0, 180), ("workbench", -1.2, 22.0, 180), ("sawhorse", 2.6, 21.0, 180),
        ("chopping_block", 5.3, 23.3, 0), ("wood_pile", 1.6, 24.6, 180), ("drying_rack", -6.6, 23.6, 15), ("drying_rack", -10.4, 24.6, -12), ("barrel", -3.9, 21.5, 0), ("watch_tower", 27.5, 12.0, 90),
        ("lantern_post", 5.0, -1.0, 0), ("lantern_post", -6.2, -1.6, 0), ("lantern_post", -6.4, 10.4, 0), ("lantern_post", 13.4, -5.6, 0), ("lantern_post", -11.8, -7.0, 0), ("flag_pole", 4.4, -11.5, 0),
        ("string_lights", -6.2, -1.6, 0, dict(to=(5.0, -1.0))), ("string_lights", -6.4, 10.4, 0, dict(to=(-6.2, -1.6))), ("string_lights", 5.0, -1.0, 0, dict(to=(8.6, 11.0))),
        ("sacks", -19.5, 0.8, 30), ("crate", -19.0, 7.4, 10), ("barrel", -13.0, 13.9, 0), ("bear_hide_frame", -14.6, 24.0, -30), ("field_bag", -12.9, 3.2, 95), ("canoe", 30.5, -2.0, 15), ("rifle_rack", 4.2, -7.0, 180), ("cart_wheel", 24.9, -8.3, 20),
    ] + [("fence", x, z, yaw) for x, z, yaw in ring(0, 0, 41.5, 84) if (x < -25 and abs(z) < 32 and z > -14) or (z > 27 and abs(x - 4) > 5)],
    work=[by("hammer", -1.2, 22.0, 180, 1.0, True), by("saw", 2.6, 21.0, 180, 0.92, True), by("chop", 5.3, 23.3, 180, 0.85, True), by("table", -2.2, -6.6, 0, 1.03, True), by("table", 1.9, -7.6, 200, 0.92), by("crate_from", 18.3, -14.6, 200, 0.80),
          by("crate_to", 20.9, 7.3, 80, 0.80), by("kneel", -12.9, 3.2, 95, 0.45, True), ("look", 34.5, 3.0, -90), ("dig", -22.5, 19.0, 90)] + talk(9.4, 1.2, 30, 1) + talk(-9.2, -11.4, 110, 2),
    sits=sits, trader=(17.94, 3.0, 90), board=(8.1, -3.25, -50), spawn=(2.0, 16.0, 35),
    use=[("trade", 16.9, 3.0, 90, "Trade"), ("board", 9.2, -4.2, 130, "Read the mission board"), ("sleep", 7.4, 18.5, 35, "Rest"), ("sleep", -2.0, -12.5, 180, "Rest"), ("supplies", -5.2, -7.0, 20, "Take supplies")],
    patrol=[(-30, -2), (-27, 16), (-15, 29), (6, 31), (24, 26), (33, 8), (31, -14), (14, -24), (-6, -25), (-24, -14)],
    shelter=[(-19.3, -2.5), (-20.8, 4.0), (-2.2, -13.6), (-1.6, -18.0), (12.8, 18.8), (21.8, 3.0)])

fire, sits = fire_place(1.5, 1.5, 3, 200)
CAMPS["north_outpost"] = dict(
    name="North Outpost", radius=17, origin="north_outpost",
    props=fire + [("tent_ridge", -7.2, -4.5, -120), ("tent_ridge", -1.6, -8.4, 190), ("tarp", 7.6, -5.0, 120), ("radio_table", 7.9, -5.2, 120), ("antenna", 10.6, -8.0, 0), ("telescope", 11.6, 2.2, -60), ("crate_stack", 5.4, -8.6, 160),
                  ("crate", -4.4, 2.6, 20), ("barrel", -5.6, 1.7, 0), ("wood_pile", -7.6, 3.4, 80), ("chopping_block", -4.0, 6.6, 0), ("lantern_post", -1.9, -3.4, 0), ("lantern_post", 6.4, 5.2, 0), ("sacks", -9.6, -1.8, 10),
                  ("flag_pole", 3.0, -5.6, 0), ("rifle_rack", -3.3, -4.9, 190), ("cairn", 13.2, -3.4, 0), ("field_bag", 4.9, 3.6, -40)],
    work=[by("table", 7.9, -5.2, 120, 0.92), by("look", 11.6, 2.2, -60, 0.62, True), by("chop", -4.0, 6.6, 180, 0.85, True), by("kneel", 4.9, 3.6, -40, 0.45), by("crate_from", 5.4, -8.6, 160, 0.80)] + talk(-1.2, 7.4, 70, 1),
    sits=sits, use=[("sleep", -1.6, -8.4, 190, "Rest"), ("supplies", 5.4, -8.6, 160, "Take supplies")], spawn=(-2.0, 12.0, 5), patrol=[(-25, -10), (-22, 12), (-6, 24), (14, 22), (26, 4), (18, -18), (-4, -26)], shelter=[(-9.0, -5.6), (-2.2, -10.4), (9.2, -6.2), (-7.0, -4.0)])

fire, sits = fire_place(-3.0, 4.0, 3, 20)
CAMPS["ruins_camp"] = dict(
    name="Ruins Research Camp", radius=19, origin="ruins_camp",
    props=fire + [("tent_wall", -9.0, -6.5, -140), ("tent_ridge", -11.6, 2.4, -95), ("tarp", 1.5, -7.0, 180), ("table_samples", 1.3, -7.0, 180), ("table_map", 4.6, -8.2, 160), ("dig_pit", 6.0, 2.0, 0), ("crate_open", 1.4, 0.0, 30), ("crate", 0.2, -1.2, 70),
                  ("crate_stack", -3.6, -10.6, 170), ("barrel", -6.0, -10.9, 0), ("lantern_post", -2.0, -4.0, 0), ("lantern_post", 9.9, -3.9, 0), ("string_lights", -2.0, -4.0, 0, dict(to=(9.9, -3.9))), ("bone_table", 9.2, -7.0, 120), ("sacks", -6.4, 8.7, 200), ("antenna", -14.2, -7.0, 0)],
    work=[by("table", 1.3, -7.0, 180, 1.0), by("table", 4.6, -8.2, 160, 1.03), ("dig", 3.1, 2.6, -90), ("kneel", 8.5, 3.8, 50), by("crate_from", -3.6, -10.6, 170, 0.80)] + talk(-7.6, 0.0, 15, 1),
    sits=sits, use=[("sleep", -11.6, 2.4, -95, "Rest"), ("supplies", 1.4, 0.0, 30, "Take supplies")], spawn=(-11.0, 11.0, -25), patrol=[(-26, 6), (-12, 24), (10, 26), (25, 12), (24, -12), (6, -25), (-16, -22)], shelter=[(-10.2, -8.0), (-13.4, 2.6), (1.6, -9.4), (-8.4, -5.8)])

fire, sits = fire_place(3.0, 6.5, 3, 250)
CAMPS["lodge"] = dict(
    name="Old Lodge", radius=24, origin="lodge",
    props=fire + [("log_cabin", -3.0, -6.0, 180), ("wood_pile", 4.4, -6.0, 90), ("wood_pile", 4.4, -9.0, 90), ("chopping_block", 7.8, -3.6, 0), ("drying_rack", 11.4, -7.0, 100), ("bear_hide_frame", 12.0, -2.2, 70), ("barrel", 1.8, -1.2, 0), ("barrel", 2.5, -1.7, 0),
                  ("crate", -8.6, -1.2, 10), ("crate_stack", -9.8, -3.0, -85), ("field_bag", 9.4, -1.4, 70), ("workbench", -10.6, 5.0, -90), ("sawhorse", -9.6, 8.6, -60), ("lantern_post", -2.0, 2.6, 0), ("lantern_post", 9.0, 9.4, 0), ("cart_wheel", 3.6, -2.5, 250), ("wagon", -13.0, -9.4, 20),
                  ("cairn", 17.5, 12.0, 0)] + [("fence", x, z, yaw) for x, z, yaw in ring(0, 0, 21.5, 44) if x < -5 or z < -12],
    work=[by("hammer", -10.6, 5.0, -90, 1.0), by("saw", -9.6, 8.6, -60, 0.92), by("chop", 7.8, -3.6, 180, 0.85, True), by("kneel", 9.4, -1.4, 70, 0.45), by("crate_from", -9.8, -3.0, -85, 0.80)] + talk(-4.4, 4.4, 100, 1),
    sits=sits, use=[("sleep", -4.6, -6.9, 180, "Rest"), ("supplies", -8.6, -1.2, 10, "Take supplies")], spawn=(6.0, 17.0, 40), patrol=[(-27, 4), (-16, 22), (4, 28), (24, 18), (28, -6), (12, -25), (-12, -27)], shelter=[(-3.0, -5.0), (-5.4, -6.0), (-1.2, -12.4), (-13.6, -7.2)])

fire, sits = fire_place(-3.0, 3.6, 3, 90)
CAMPS["swamp_dock"] = dict(
    name="Swamp Dock", radius=16, origin="swamp_dock",
    props=fire + [("stilt_hut", 2.6, -6.4, 200), ("dock", 13.5, 3.0, -90), ("canoe", 11.6, 8.2, 65), ("canoe", 9.0, 9.8, 48), ("fish_rack", -8.4, 7.4, 30), ("fish_rack", -4.6, 10.2, 8), ("crate_stack", 7.6, -1.6, 80), ("crate", 9.9, -3.6, 200), ("crate_open", 8.6, 1.9, 200), ("field_bag", 3.4, 9.9, 10), ("barrel", 8.1, 0.6, 0), ("barrel", 8.9, 0.1, 0),
                  ("sacks", 6.4, -3.6, 220), ("workbench", -9.4, -2.0, -90), ("lantern_post", 1.9, 0.4, 0), ("lantern_post", 10.3, 4.9, 0), ("lantern_post", -8.6, 2.2, 0), ("net_rack", 3.0, 10.9, 10), ("tent_ridge", -6.8, -7.4, -150)],
    work=[by("hammer", -9.4, -2.0, -90, 1.0), by("kneel", 3.4, 9.9, 10, 0.45, True), by("crate_from", 7.6, -1.6, 80, 0.80), by("crate_to", 9.9, -3.6, 200, 0.62), ("look", 12.0, -3.0, -80)] + talk(3.6, 4.4, 140, 1),
    sits=sits, use=[("sleep", -6.8, -7.4, -150, "Rest"), ("supplies", 8.6, 1.9, 200, "Take supplies")], spawn=(-11.0, 11.0, -70), patrol=[(-14, -3), (-12, 7), (-3, 13), (8, 12), (13, -1), (6, -12), (-6, -12)], shelter=[(2.6, -8.6), (-7.6, -9.0), (4.8, -8.4), (0.4, -9.2)])


def world(camp, x, z):
    _n, cx, cz, *_ = PAD[CAMPS[camp]["origin"]]
    return cx + x, cz + z


def register(land, add, clear, _vectors):
    for cid, c in CAMPS.items():
        _n, cx, cz, flat, _soft, _h = PAD[c["origin"]]

        def spot(p, land=land, cx=cx, cz=cz):
            kind, x, z, yaw = p[:4]
            d = dict(position=[cx + x, land.height(cx + x, cz + z), cz + z], yaw=float(np.radians(yaw)), kind=kind)
            if len(p) > 4:
                d["pair"] = p[4]
            return d
        data = dict(work_points=[spot(p) for p in c["work"]], sit_points=[dict(position=[cx + s["x"], land.height(cx + s["x"], cz + s["z"]), cz + s["z"]], yaw=float(np.radians(s["yaw"])), height=s["height"], kind="sit") for s in c["sits"]],
                    patrol_points=[[cx + x, land.height(cx + x, cz + z), cz + z] for x, z in c["patrol"]], shelter_points=[[cx + x, land.height(cx + x, cz + z), cz + z] for x, z in c["shelter"]], main=cid == "main_camp")
        if "trader" in c:
            data["trader_point"] = spot(("trade",) + c["trader"])
            data["board_point"] = spot(("read",) + c["board"])
            tx, tz, tyaw = c["trader"]
            add("trader", "trader_main", "Trader", cx + tx, cz + tz, np.radians(tyaw), 3, {})
        add("camp", cid, c["name"], cx, cz, 0.0, c["radius"], data)
        x, z, yaw = c["spawn"]
        add("spawn_hunter", "spawn_" + cid, c["name"], cx + x, cz + z, np.radians(yaw), 2)
        clear.append((cx, cz, flat * 0.95, 1.0))
