#!/usr/bin/env python3
"""Writes the first version of data/weapons, data/dinosaurs and data/territories from compact tables.

It was used once to seed the project. After that the .tres files are the source of truth; running it again overwrites
balance changes, so it refuses to touch existing files unless --force is given.
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FORCE = "--force" in sys.argv


def val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, Name):
        return '&"%s"' % v.s
    if isinstance(v, Raw):
        return v.s
    if isinstance(v, list):
        return "Array[StringName]([" + ", ".join('&"%s"' % x for x in v) + "])"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


class Name:
    def __init__(self, s):
        self.s = s


class Raw:
    def __init__(self, s):
        self.s = s


def write(kind, cls, script, rid, fields):
    path = os.path.join(ROOT, "data", kind, rid + ".tres")
    if os.path.exists(path) and not FORCE:
        print("keep", path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = ['[gd_resource type="Resource" script_class="%s" format=3]' % cls, "",
           '[ext_resource type="Script" path="res://scripts/core/data/%s" id="1"]' % script, "", "[resource]",
           'script = ExtResource("1")', 'id = &"%s"' % rid]
    for k, v in fields:
        out.append("%s = %s" % (k, val(v)))
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


# ------------------------------------------------------------------------------------------------ weapons
RIFLE, SHOTGUN, TRANQ, EXPERIMENTAL = range(4)
BOLT, LEVER, SEMI, PUMP, BREAK, BURST, CHARGE = range(7)
W = [
    # id, name, category, mode, price, level, dmg, pellets, rate, accuracy, hip, aim, eff, max, vel, pen, tranq, mag, reserve,
    # reload, per_round, raise, aim_time, aim_fov, scope, zoom, pitch, yaw, kick, sway, move, noise, text
    ("basic_hunting_rifle", "Basic Hunting Rifle", RIFLE, BOLT, 0, 1, 42, 1, 0.8, 0.62, 3.0, 0.32, 90, 220, 640, 0.05, 0, 5, 45,
     2.8, False, 0.55, 0.30, 52, False, 1.0, 2.2, 0.7, 0.06, 0.60, 1.0, 190,
     "A worn bolt-action carbine handed to every newcomer. Honest, simple and a little tired."),
    ("classic_rifle", "Classic Rifle", RIFLE, LEVER, 350, 2, 50, 1, 1.4, 0.66, 2.8, 0.30, 100, 240, 620, 0.06, 0, 8, 56,
     0.55, True, 0.50, 0.26, 54, False, 1.0, 2.4, 0.8, 0.065, 0.55, 1.0, 195,
     "Lever-action frontier rifle. Quick follow-up shots for hunters who keep their nerve."),
    ("heavy_hunting_rifle", "Heavy Hunting Rifle", RIFLE, BOLT, 900, 4, 110, 1, 0.65, 0.70, 3.4, 0.26, 130, 300, 720, 0.25, 0, 4, 32,
     3.2, False, 0.70, 0.36, 50, False, 1.0, 4.6, 1.2, 0.11, 0.70, 0.95, 260,
     "Big-bore bolt action with a thick walnut stock. Kicks like a hadrosaur and hits like one too."),
    ("semi_automatic_rifle", "Semi-Automatic Rifle", RIFLE, SEMI, 1600, 6, 58, 1, 3.2, 0.68, 2.6, 0.30, 130, 290, 760, 0.10, 0, 10, 70,
     2.4, False, 0.50, 0.25, 54, False, 1.0, 1.7, 0.9, 0.05, 0.50, 1.0, 215,
     "Gas-operated ranch rifle. Ten quick rounds when a pack closes in."),
    ("precision_rifle", "Precision Rifle", RIFLE, BOLT, 2600, 8, 150, 1, 0.7, 0.92, 4.2, 0.05, 260, 520, 880, 0.20, 0, 5, 35,
     3.0, False, 0.70, 0.40, 18, True, 6.0, 3.2, 0.6, 0.08, 0.42, 0.95, 240,
     "Free-floating barrel, glass-bedded action and a six-power scope. Made for patient people."),
    ("advanced_hunting_rifle", "Advanced Hunting Rifle", RIFLE, BOLT, 4200, 11, 175, 1, 1.0, 0.86, 3.0, 0.09, 220, 460, 860, 0.30, 0, 6, 42,
     2.5, False, 0.55, 0.30, 30, True, 3.0, 3.0, 0.7, 0.075, 0.38, 1.0, 235,
     "Straight-pull action in a carbon stock. Light on the shoulder, serious downrange."),
    ("powerful_rifle", "Powerful Rifle", RIFLE, BREAK, 6500, 14, 380, 1, 2.0, 0.74, 3.6, 0.28, 140, 300, 650, 0.50, 0, 2, 24,
     3.4, False, 0.65, 0.34, 54, False, 1.0, 7.5, 2.0, 0.17, 0.60, 0.92, 320,
     "A double express rifle built for the largest animals that ever lived. Two shots. Make them count."),
    ("compact_shotgun", "Compact Shotgun", SHOTGUN, PUMP, 700, 3, 16, 9, 1.1, 0.40, 5.0, 3.2, 18, 48, 400, 0.02, 0, 5, 40,
     0.60, True, 0.40, 0.20, 60, False, 1.0, 4.2, 1.6, 0.10, 0.50, 1.05, 200,
     "Short pump-action for thick undergrowth, where things happen at arm's length."),
    ("heavy_shotgun", "Heavy Shotgun", SHOTGUN, SEMI, 5200, 12, 30, 10, 1.6, 0.46, 4.4, 2.6, 26, 65, 420, 0.12, 0, 8, 48,
     0.55, True, 0.60, 0.28, 58, False, 1.0, 5.6, 1.9, 0.13, 0.60, 0.93, 250,
     "Magazine-fed heavy gauge. Stops a charge that nothing else would."),
    ("tactical_rifle", "Tactical Rifle", RIFLE, BURST, 9000, 17, 68, 1, 6.0, 0.78, 2.4, 0.16, 180, 380, 840, 0.25, 0, 21, 126,
     2.2, False, 0.45, 0.22, 40, False, 1.6, 1.5, 0.9, 0.045, 0.36, 1.0, 230,
     "Three-round burst, reflex sight and a cool-running barrel. Expedition security issue."),
    ("long_range_rifle", "Long Range Rifle", RIFLE, BOLT, 14000, 21, 460, 1, 0.5, 0.97, 6.0, 0.02, 450, 900, 980, 0.60, 0, 5, 25,
     4.0, False, 0.95, 0.55, 10, True, 10.0, 6.8, 1.0, 0.16, 0.45, 0.85, 380,
     "A precision heavy rifle with a ten-power scope. The animal is down before the sound arrives."),
    ("tranquilizer_rifle", "Tranquilizer Rifle", TRANQ, BOLT, 1200, 5, 2, 1, 0.6, 0.75, 2.6, 0.22, 70, 140, 120, 0.0, 45, 3, 24,
     2.6, False, 0.50, 0.28, 46, False, 1.5, 0.8, 0.3, 0.03, 0.50, 1.02, 35,
     "CO2 dart rifle used by field researchers. Quiet, and the animal wakes up afterwards."),
    ("advanced_tranquilizer", "Advanced Tranquilizer", TRANQ, SEMI, 8000, 16, 3, 1, 1.1, 0.88, 2.2, 0.08, 120, 240, 190, 0.0, 120, 5, 30,
     2.4, False, 0.50, 0.28, 24, True, 4.0, 0.9, 0.3, 0.03, 0.34, 1.02, 25,
     "Pneumatic repeater with smart darts. Strong enough to put a tyrant to sleep."),
    ("experimental_rifle", "Experimental Rifle", EXPERIMENTAL, CHARGE, 22000, 25, 210, 1, 2.2, 0.90, 1.8, 0.06, 200, 420, 2000, 0.70, 0, 12, 60,
     2.8, False, 0.60, 0.26, 36, False, 2.0, 1.4, 0.4, 0.04, 0.30, 0.98, 150,
     "A coil accelerator prototype recovered from the ruins expedition. Hums when it is happy."),
    ("legendary_hunter_rifle", "Legendary Hunter Rifle", RIFLE, BOLT, 38000, 30, 620, 1, 1.1, 0.98, 2.4, 0.02, 400, 850, 1020, 0.65, 0, 6, 36,
     2.6, False, 0.55, 0.30, 14, True, 8.0, 4.6, 0.7, 0.10, 0.25, 1.0, 300,
     "Hand-engraved, gold-inlaid and carried by the first hunter who crossed the frontier."),
]
for i, w in enumerate(W):
    (rid, name, cat, mode, price, level, dmg, pel, rate, acc, hip, aim, eff, mx, vel, pen, tq, mag, res, rel, per, rai, at, fov,
     scope, zoom, pit, yaw, kick, sway, mv, noise, text) = w
    write("weapons", "WeaponData", "weapon_data.gd", rid, [
        ("order", i + 1), ("display_name", name), ("description", text), ("category", cat), ("fire_mode", mode), ("price", price),
        ("required_level", level), ("damage", float(dmg)), ("pellets", pel), ("fire_rate", float(rate)), ("accuracy", acc),
        ("spread_hip_deg", float(hip)), ("spread_aim_deg", float(aim)), ("effective_range", float(eff)), ("max_range", float(mx)),
        ("muzzle_velocity", float(vel)), ("penetration", float(pen)), ("tranq_power", float(tq)), ("magazine_size", mag),
        ("reserve_ammo", res), ("reload_time", float(rel)), ("reload_per_round", per), ("raise_time", float(rai)),
        ("aim_time", float(at)), ("aim_fov", float(fov)), ("has_scope", scope), ("scope_zoom", float(zoom)),
        ("recoil_pitch_deg", float(pit)), ("recoil_yaw_deg", float(yaw)), ("recoil_kick_back", float(kick)), ("sway_deg", float(sway)),
        ("move_multiplier", float(mv)), ("noise_radius", float(noise)), ("scene_path", "res://scenes/weapons/%s.tscn" % rid),
        ("icon_path", "res://assets/icons/weapons/%s.png" % rid), ("sound_prefix", "weapon.%s" % rid)])

# ------------------------------------------------------------------------------------------------ dinosaurs
SMALL, MEDIUM, DANGEROUS, APEX = range(4)
HERB, CARN, PISC, OMNI = range(4)
SKIT, NEUT, DEFN, TERR, AGGR = range(5)
D = [
    # id, name, latin, tier, diet, temperament, len, height, mass, radius, foot, hp, armor, tranq, head, heart, limb,
    # walk, run, accel, turn, stamina, swim, dmg, range, cooldown, sight, fov, hearing, smell, gmin, gmax, habitats, activity,
    # abundance, rmin, rmax, xp, price, ability1, ability2, pitch, text
    ("velociraptor", "Velociraptor", "Velociraptor mongoliensis", SMALL, CARN, AGGR, 3.2, 1.55, 85, 0.42, 0.22, 100, 0.0, 40, 2.6, 1.9, 0.75,
     1.9, 12.0, 11.0, 260, 22, False, 12, 1.9, 1.1, 75, 190, 1.25, 55, 3, 5, ["dense_forest", "ancient_ruins", "river_valley"], "any",
     1.2, 24, 30, 24, 0, "pounce", "pack_call", 1.25,
     "Fast, clever and never alone. Flankers move while one of them keeps your attention."),
    ("triceratops", "Triceratops", "Triceratops horridus", DANGEROUS, HERB, DEFN, 8.4, 3.0, 8200, 1.5, 0.55, 950, 0.25, 360, 0.9, 1.7, 0.6,
     1.5, 8.6, 3.2, 70, 14, False, 75, 3.4, 2.4, 60, 230, 0.9, 30, 2, 5, ["grasslands", "river_valley"], "day",
     0.9, 100, 130, 95, 6000, "horn_charge", "shield_stance", 0.72,
     "A herd closes ranks around its young. The frill stops most bullets; the charge stops most hunters."),
    ("stegosaurus", "Stegosaurus", "Stegosaurus stenops", MEDIUM, HERB, DEFN, 8.0, 3.9, 5000, 1.35, 0.45, 520, 0.15, 230, 2.2, 1.6, 0.65,
     1.2, 5.2, 2.4, 62, 12, False, 65, 4.2, 2.6, 48, 250, 0.8, 30, 1, 3, ["river_valley", "dense_forest", "waterfall"], "day",
     1.0, 60, 75, 55, 4000, "tail_sweep", "plate_flush", 0.85,
     "Slow and peaceful until something steps behind it. Nobody steps behind it twice."),
    ("ankylosaurus", "Ankylosaurus", "Ankylosaurus magniventris", MEDIUM, HERB, DEFN, 6.6, 1.9, 6000, 1.4, 0.42, 620, 0.50, 300, 1.6, 1.3, 0.6,
     1.1, 4.6, 2.2, 66, 10, False, 90, 3.6, 2.8, 42, 210, 0.75, 35, 1, 2, ["mountain_forest", "hidden_lake"], "day",
     0.8, 62, 75, 60, 14000, "tail_club", "fortify", 0.78,
     "Living fortress. Light rounds only annoy it, and its tail answers with interest."),
    ("parasaurolophus", "Parasaurolophus", "Parasaurolophus walkeri", MEDIUM, HERB, SKIT, 9.2, 4.0, 2700, 1.15, 0.42, 360, 0.0, 190, 2.4, 1.8, 0.7,
     1.6, 11.0, 4.6, 92, 30, True, 30, 2.8, 2.2, 95, 270, 1.4, 60, 4, 8, ["river_valley", "swamp", "grasslands", "waterfall"], "day",
     1.3, 40, 55, 42, 3000, "resonant_call", "fleet_foot", 0.9,
     "Its crest carries a call for kilometres. When one sings in alarm, every animal nearby listens."),
    ("carnotaurus", "Carnotaurus", "Carnotaurus sastrei", DANGEROUS, CARN, AGGR, 7.8, 3.1, 1900, 1.0, 0.45, 640, 0.05, 260, 2.3, 1.8, 0.7,
     2.1, 14.0, 6.5, 78, 16, False, 52, 2.9, 1.8, 90, 170, 1.0, 70, 1, 1, ["grasslands", "rocky_cliffs"], "any",
     0.7, 120, 155, 110, 9000, "ambush_sprint", "ram", 0.95,
     "The fastest large predator of the plains. Turns badly, so let it run past you."),
    ("allosaurus", "Allosaurus", "Allosaurus fragilis", DANGEROUS, CARN, TERR, 9.2, 3.6, 2300, 1.15, 0.5, 820, 0.08, 320, 2.3, 1.8, 0.7,
     1.9, 10.4, 5.0, 95, 24, False, 62, 3.2, 1.7, 88, 180, 1.1, 80, 1, 2, ["mountain_forest", "ancient_ruins"], "any",
     0.6, 140, 180, 130, 12000, "hatchet_bite", "hunting_fury", 0.82,
     "Patient and persistent. It will follow a wounded herd for a day."),
    ("spinosaurus", "Spinosaurus", "Spinosaurus aegyptiacus", APEX, PISC, TERR, 14.5, 5.0, 7400, 1.7, 0.65, 1500, 0.15, 620, 2.0, 1.6, 0.65,
     1.7, 7.6, 3.6, 72, 20, True, 95, 4.4, 2.1, 80, 180, 1.0, 60, 1, 1, ["swamp", "hidden_lake", "river_valley"], "any",
     0.4, 230, 290, 190, 22000, "river_surge", "claw_combo", 0.68,
     "Master of the shallows. The sail appears first. If you can read the scars, you are too close."),
    ("tyrannosaurus_rex", "Tyrannosaurus Rex", "Tyrannosaurus rex", APEX, CARN, TERR, 12.3, 4.9, 8600, 1.6, 0.8, 1900, 0.18, 760, 1.9, 1.7, 0.65,
     1.8, 9.0, 3.8, 74, 22, False, 130, 4.2, 2.2, 105, 170, 1.2, 130, 1, 1, ["rocky_cliffs", "grasslands", "dense_forest"], "any",
     0.35, 290, 350, 240, 35000, "crushing_bite", "terror_roar", 0.6,
     "The ground announces it. Everything that lives here has an opinion about where it is right now."),
    ("brachiosaurus", "Brachiosaurus", "Brachiosaurus altithorax", APEX, HERB, NEUT, 21.0, 11.5, 42000, 2.9, 1.0, 2800, 0.22, 1100, 2.4, 1.4, 0.6,
     1.4, 4.4, 1.4, 34, 15, True, 120, 5.5, 3.4, 110, 280, 0.8, 30, 2, 4, ["waterfall", "hidden_lake", "grasslands"], "day",
     0.5, 220, 270, 180, 40000, "ground_stomp", "canopy_feast", 0.5,
     "A walking landmark. Gentle, and large enough not to need any other quality."),
    ("dilophosaurus", "Dilophosaurus", "Dilophosaurus wetherilli", SMALL, CARN, TERR, 6.0, 2.2, 400, 0.65, 0.32, 140, 0.0, 70, 2.5, 1.9, 0.75,
     1.8, 9.4, 7.5, 165, 20, False, 18, 2.3, 1.5, 65, 190, 1.2, 55, 1, 2, ["swamp", "dense_forest", "ancient_ruins"], "night",
     0.9, 22, 30, 26, 1500, "venom_spit", "frill_display", 1.1,
     "Twin crests and a very bad temper after dark. Keep your distance, then keep a little more."),
    ("pachycephalosaurus", "Pachycephalosaurus", "Pachycephalosaurus wyomingensis", SMALL, HERB, SKIT, 4.4, 1.9, 420, 0.6, 0.28, 110, 0.05, 60, 0.5, 2.0, 0.8,
     1.7, 10.2, 7.0, 150, 18, False, 24, 2.0, 1.8, 70, 250, 1.1, 45, 2, 5, ["mountain_forest", "rocky_cliffs", "dense_forest"], "day",
     1.2, 16, 24, 20, 2500, "headbutt", "adrenaline", 1.05,
     "Twenty-five centimetres of solid bone above the eyes. Aim anywhere else."),
]
DORDER = ["velociraptor", "dilophosaurus", "pachycephalosaurus", "parasaurolophus", "stegosaurus", "triceratops", "carnotaurus",
          "allosaurus", "ankylosaurus", "spinosaurus", "tyrannosaurus_rex", "brachiosaurus"]
for d in D:
    (rid, name, latin, tier, diet, temp, ln, ht, mass, rad, foot, hp, arm, tq, head, heart, limb, walk, run, acc, turn, stam, swim, dmg,
     rng, cd, sight, fov, hear, smell, g0, g1, hab, act, abund, r0, r1, xp, price, a1, a2, pitch, text) = d
    write("dinosaurs", "DinosaurData", "dinosaur_data.gd", rid, [
        ("order", DORDER.index(rid) + 1), ("display_name", name), ("latin_name", latin), ("description", text), ("tier", tier),
        ("diet", diet), ("temperament", temp), ("length_m", float(ln)), ("height_m", float(ht)), ("mass_kg", float(mass)),
        ("body_radius", float(rad)), ("footprint_size", float(foot)), ("max_health", float(hp)), ("armor", float(arm)),
        ("tranq_resistance", float(tq)), ("head_multiplier", float(head)), ("heart_multiplier", float(heart)),
        ("limb_multiplier", float(limb)), ("walk_speed", float(walk)), ("run_speed", float(run)), ("acceleration", float(acc)),
        ("turn_rate_deg", float(turn)), ("stamina_seconds", float(stam)), ("can_swim", swim), ("attack_damage", float(dmg)),
        ("attack_range", float(rng)), ("attack_cooldown", float(cd)), ("sight_range", float(sight)), ("sight_fov_deg", float(fov)),
        ("hearing", float(hear)), ("smell_range", float(smell)), ("group_min", g0), ("group_max", g1), ("habitats", hab),
        ("activity", Name(act)), ("abundance", float(abund)), ("reward_min", r0), ("reward_max", r1), ("xp_reward", xp),
        ("playable", True), ("market_price", price), ("ability_1", Name(a1)), ("ability_2", Name(a2)),
        ("scene_path", "res://scenes/dinosaurs/%s.tscn" % rid), ("icon_path", "res://assets/icons/dinosaurs/%s.png" % rid),
        ("voice_pitch", float(pitch))])

# ------------------------------------------------------------------------------------------------ territories
T = [
    ("hunter_camps", "Hunter Camps", 0, 1, 60, 520, 150, "0.80,0.62,0.34", 0, 0,
     "Canvas, coffee and radio static. The only place on the frontier with a door that locks."),
    ("river_valley", "River Valley", 1, 1, 140, 60, 300, "0.36,0.62,0.66", 20, 30,
     "The river feeds everything, so sooner or later everything comes to the river."),
    ("grasslands", "Open Grasslands", 2, 1, -480, 620, 380, "0.72,0.70,0.36", 25, 35,
     "Wide, golden and honest. You see them from far away. They see you too."),
    ("dense_forest", "Dense Forest", 2, 3, -420, 60, 400, "0.20,0.42,0.22", 30, 45,
     "Light falls here in coins. Most of what moves is only wind. Most of it."),
    ("waterfall", "Waterfall Area", 2, 5, 120, -640, 260, "0.52,0.74,0.78", 40, 60,
     "Cold mist, loud water and the best drinking spot for the giants."),
    ("mountain_forest", "Mountain Forest", 3, 7, -480, -580, 400, "0.30,0.40,0.36", 50, 75,
     "Thin air, old pines and narrow ledges shared with animals that weigh six tonnes."),
    ("swamp", "Swamp", 4, 9, 560, 640, 330, "0.34,0.38,0.24", 60, 90,
     "Black water and cypress knees. Count the logs, then count them again."),
    ("ancient_ruins", "Ancient Ruins", 4, 11, 620, 70, 250, "0.62,0.56,0.46", 70, 110,
     "Nobody knows who stacked these stones. The raptors consider the question settled."),
    ("rocky_cliffs", "Rocky Cliffs", 5, 13, 620, -520, 380, "0.56,0.46,0.38", 80, 130,
     "Red stone, long echoes and the lair of the tyrant."),
    ("hidden_lake", "Hidden Lake", 5, 15, -780, -240, 190, "0.28,0.56,0.70", 100, 160,
     "It is on no map. Older hunters change the subject."),
]
for i, t in enumerate(T):
    rid, name, danger, lvl, cx, cz, rad, col, dc, dx, text = t
    c = [float(x) for x in col.split(",")]
    write("territories", "TerritoryData", "territory_data.gd", rid, [
        ("order", i), ("display_name", name), ("description", text), ("danger", danger), ("required_level", lvl),
        ("center", Raw("Vector2(%d, %d)" % (cx, cz))), ("radius", float(rad)), ("map_color", Raw("Color(%g, %g, %g, 1)" % tuple(c))),
        ("discovery_coins", dc), ("discovery_xp", dx)])
print("done")
