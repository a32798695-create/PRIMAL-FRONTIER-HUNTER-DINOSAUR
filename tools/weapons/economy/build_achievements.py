"""Writes data/achievements/*.tres.   python3 tools/weapons/economy/build_achievements.py"""

import glob
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

# id, stat, goal, coins, xp, icon, title, description
ROWS = [
    ("first_trophy", "trophies", 1, 15, 20, "trophy", "The First One", "Claim your first trophy."),
    ("hunter_10", "trophies", 10, 40, 50, "trophy", "Camp Provider", "Claim 10 trophies."),
    ("hunter_50", "trophies", 50, 120, 150, "trophy", "Known at Every Fire", "Claim 50 trophies."),
    ("hunter_200", "trophies", 200, 350, 400, "trophy", "Name on the Wall", "Claim 200 trophies."),
    ("hunter_500", "trophies", 500, 900, 1000, "trophy", "Older Than the Wall", "Claim 500 trophies."),
    ("heart_25", "heart_trophies", 25, 150, 180, "crosshair", "Know Your Anatomy", "Finish 25 hunts with a heart shot."),
    ("heart_100", "heart_trophies", 100, 400, 450, "crosshair", "Textbook", "Finish 100 hunts with a heart shot."),
    ("one_shot_25", "one_shot_trophies", 25, 150, 180, "fire", "Economy of Motion", "Bring down 25 animals with a single shot each."),
    ("one_shot_100", "one_shot_trophies", 100, 400, 450, "fire", "Spare Cartridges", "Bring down 100 animals with a single shot each."),
    ("unseen_25", "unseen_trophies", 25, 150, 180, "crouch", "Part of the Scenery", "Take 25 animals that never noticed you."),
    ("unseen_100", "unseen_trophies", 100, 400, 450, "crouch", "Was Anybody Here?", "Take 100 animals that never noticed you."),
    ("distance_150", "longest_shot", 150, 80, 100, "aim", "Allow for the Drop", "Claim a trophy from 150 metres."),
    ("distance_300", "longest_shot", 300, 300, 350, "aim", "Different Postcode", "Claim a trophy from 300 metres."),
    ("night_20", "night_trophies", 20, 140, 160, "flashlight", "Night Eyes", "Claim 20 trophies between dusk and dawn."),
    ("asleep_1", "tranquilized", 1, 40, 50, "dart", "Lullaby", "Put your first dinosaur to sleep."),
    ("asleep_20", "tranquilized", 20, 180, 220, "dart", "Anaesthetist", "Put 20 dinosaurs to sleep."),
    ("asleep_75", "tranquilized", 75, 450, 500, "dart", "Sandman", "Put 75 dinosaurs to sleep."),
    ("rare_1", "rare_trophies", 1, 80, 100, "star", "One in Twenty-Five", "Claim an alpha or an albino."),
    ("rare_10", "rare_trophies", 10, 450, 500, "star", "Collector of Exceptions", "Claim 10 rare animals."),
    ("small_60", "trophies_tier.0", 60, 120, 140, "hunter", "Quick Hands", "Claim 60 small dinosaurs."),
    ("medium_60", "trophies_tier.1", 60, 220, 240, "hunter", "Heavy Pack", "Claim 60 medium dinosaurs."),
    ("dangerous_1", "trophies_tier.2", 1, 60, 80, "hunter", "It Was Looking at Me", "Claim your first dangerous dinosaur."),
    ("dangerous_40", "trophies_tier.2", 40, 400, 450, "hunter", "Professional Risk", "Claim 40 dangerous dinosaurs."),
    ("apex_1", "trophies_tier.3", 1, 150, 180, "dinosaur", "Top of the Chain", "Claim your first apex dinosaur."),
    ("apex_25", "trophies_tier.3", 25, 800, 900, "dinosaur", "Nobody Above You", "Claim 25 apex dinosaurs."),
    ("raptor_30", "hunted.velociraptor", 30, 120, 140, "dinosaur", "Pack Breaker", "Hunt 30 Velociraptors."),
    ("rex_5", "hunted.tyrannosaurus_rex", 5, 450, 500, "dinosaur", "Kingslayer", "Hunt 5 Tyrannosaurus Rex."),
    ("shotgun_30", "trophies_category.1", 30, 140, 160, "reload", "Close Enough", "Claim 30 trophies with shotguns."),
    ("species_6", "species_found", 6, 60, 80, "binoculars", "Field Notes", "Identify 6 species."),
    ("species_12", "species_found", 12, 300, 350, "binoculars", "The Complete Book", "Identify all 12 species."),
    ("identify_100", "animals_identified", 100, 120, 150, "binoculars", "I Know That Walk", "Identify 100 animals."),
    ("tracks_25", "tracks_read", 25, 60, 80, "track", "Literate", "Inspect 25 tracks."),
    ("tracks_150", "tracks_read", 150, 220, 260, "track", "The Ground Talks", "Inspect 150 tracks."),
    ("nests_12", "nests_inspected", 12, 160, 180, "nest", "Godparent", "Inspect 12 nests."),
    ("land_5", "territories_found", 5, 80, 100, "map", "Beyond the Fence", "Discover 5 territories."),
    ("land_10", "territories_found", 10, 300, 350, "map", "No White Spots", "Discover every territory."),
    ("camps_4", "found_camp", 4, 90, 100, "camp", "A Bed Anywhere", "Find 4 camps."),
    ("views_6", "found_viewpoint", 6, 90, 100, "map", "Good Knees", "Find 6 viewpoints."),
    ("places_40", "places_found", 40, 260, 300, "compass", "Cartographer", "Find 40 places."),
    ("walk_10", "distance_m", 10000, 50, 60, "sprint", "New Boots", "Walk 10 kilometres."),
    ("walk_marathon", "distance_m", 42195, 140, 160, "sprint", "Marathon", "Walk 42.195 kilometres."),
    ("walk_200", "distance_m", 200000, 400, 450, "sprint", "Third Pair of Boots", "Walk 200 kilometres."),
    ("missions_10", "missions", 10, 80, 100, "mission", "Reliable", "Complete 10 missions."),
    ("missions_50", "missions", 50, 250, 300, "mission", "First Name Basis", "Complete 50 missions."),
    ("missions_150", "missions", 150, 600, 650, "mission", "They Ask for You", "Complete 150 missions."),
    ("story_hunter", "missions_kind.0", 20, 600, 700, "journal", "The Whole Story", "Complete 20 chapters."),
    ("expeditions_3", "missions_kind.3", 3, 200, 240, "expedition", "Long Way Round", "Complete 3 expeditions."),
    ("expeditions_9", "missions_kind.3", 9, 500, 600, "expedition", "Out of Maps", "Complete 9 expeditions."),
    ("daily_10", "missions_kind.2", 10, 90, 110, "daily", "Morning Person", "Complete 10 daily tasks."),
    ("daily_60", "missions_kind.2", 60, 350, 400, "daily", "Regular", "Complete 60 daily tasks."),
    ("weapons_1", "weapons_bought", 1, 20, 40, "store", "An Upgrade", "Buy a weapon."),
    ("weapons_6", "weapons_bought", 6, 200, 240, "store", "Small Arsenal", "Buy 6 weapons."),
    ("weapons_14", "weapons_bought", 14, 1000, 1200, "store", "One of Everything", "Own all fifteen weapons."),
    ("level_10", "level", 10, 100, 0, "star", "Licence to Explore", "Reach level 10."),
    ("level_20", "level", 20, 300, 0, "star", "Veteran", "Reach level 20."),
    ("level_30", "level", 30, 600, 0, "star", "Living Legend", "Reach level 30."),
    ("earned_10k", "coins_earned", 10000, 150, 180, "coin", "Honest Work", "Earn 10 000 coins in total."),
    ("earned_100k", "coins_earned", 100000, 700, 800, "coin", "Old Money", "Earn 100 000 coins in total."),
    ("other_side", "dinosaur_mode", 1, 100, 100, "dinosaur", "The Other Side", "Unlock DINOSAUR MODE."),
    ("dino_collection_4", "dinosaurs_bought", 3, 200, 240, "collection", "A Small Herd", "Own 4 dinosaurs."),
    ("dino_collection_12", "dinosaurs_bought", 11, 1500, 1600, "collection", "Ark", "Own every dinosaur."),
    ("grown_up", "growth_bought", 5, 180, 200, "collection", "They Grow So Fast", "Buy 5 growth stages."),
    ("fully_grown", "growth_bought", 30, 700, 800, "collection", "Ancient Ones", "Buy 30 growth stages."),
    ("dino_appetite", "dino_eat", 60, 100, 120, "eat", "Second Breakfast", "Eat 60 times as a dinosaur."),
    ("dino_scent", "dino_mark", 30, 140, 160, "nest", "Property Line", "Mark 30 scent posts."),
    ("dino_strength_40", "dino_prey", 40, 250, 280, "dinosaur", "Pecking Order", "Defeat 40 dinosaurs as a dinosaur."),
    ("dino_hunters_40", "dino_humans", 40, 250, 280, "hunter", "No Trespassing", "Drive away 40 hunters."),
    ("dino_duels_8", "dino_duels", 8, 350, 400, "star", "Undisputed", "Defeat 8 alphas as a dinosaur."),
    ("dino_guardian", "dino_nest_defended", 10, 220, 250, "nest", "Good Parent", "Defend the nest 10 times."),
    ("dino_walk_50", "dino_distance_m", 50000, 180, 200, "sprint", "On Four Feet, Mostly", "Travel 50 kilometres as a dinosaur."),
    ("dino_missions_30", "dino_missions", 30, 400, 450, "mission", "Instinct", "Complete 30 dinosaur missions."),
]

os.makedirs(os.path.join(ROOT, "data/achievements"), exist_ok=True)
for f in glob.glob(os.path.join(ROOT, "data/achievements/*.tres")):
    os.remove(f)
assert len({r[0] for r in ROWS}) == len(ROWS)
for i, (id, stat, goal, coins, xp, icon, title, text) in enumerate(ROWS):
    with open(os.path.join(ROOT, "data/achievements", id + ".tres"), "w") as f:
        f.write("\n".join(['[gd_resource type="Resource" script_class="AchievementData" format=3]', "",
                           '[ext_resource type="Script" path="res://scripts/core/data/achievement_data.gd" id="1"]', "", "[resource]", 'script = ExtResource("1")',
                           'id = &"%s"' % id, "order = %d" % (i + 1), "title = " + json.dumps(title), "description = " + json.dumps(text), 'stat = &"%s"' % stat,
                           "goal = %d" % goal, "reward_coins = %d" % coins, "reward_xp = %d" % xp, 'icon = &"%s"' % icon]) + "\n")
print(len(ROWS), "achievements,", sum(r[3] for r in ROWS), "coins in total")
