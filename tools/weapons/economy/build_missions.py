"""Writes data/missions/*.tres. Rewards follow from the value of the work, so that balance is a matter of the few factors below.

    python3 tools/weapons/economy/build_missions.py
"""

import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))

import dinosaur_missions  # noqa: E402
import hunter_missions  # noqa: E402

KINDS = {"STORY": 0, "CONTRACTS": 1, "DAILY": 2, "EXPEDITIONS": 3}
TIERS = ["small", "medium", "dangerous", "apex"]

# A hunting contract pays this much on top of the trophy itself.
PAY = {"hunt": 1.45, "tranquilize": 1.95, "prey": 1.15, "duel": 2.1}
# Flat work: coins for the first step and for each further one, before the level factor.
FLAT = {"track": (16, 8), "spot": (18, 7), "visit": (30, 18), "inspect_nest": (38, 28),
        "eat": (16, 8), "drink": (12, 8), "mark": (26, 16), "roar": (16, 9), "repel_hunters": (34, 20), "defend_nest": (70, 55), "reach": (30, 20)}
CONDITION = {"period": 1.15, "zone": 1.15, "one_shot": 1.2, "unseen": 1.15, "no_damage": 1.2, "min_distance": 1.2, "weapon_category": 1.1, "variant": 2.0}
KIND = {"STORY": 1.25, "CONTRACTS": 1.0, "DAILY": 0.85, "EXPEDITIONS": 1.0}
XP_SHARE = 0.80


def species():
    out = {}
    for f in glob.glob(os.path.join(ROOT, "data/dinosaurs/*.tres")):
        t = open(f).read()
        get = lambda k: re.search(r"^%s = (.*)$" % k, t, re.M).group(1)
        out[get("id").strip('&"')] = {"tier": int(get("tier")), "value": (float(get("reward_min")) + float(get("reward_max"))) / 2, "diet": int((re.search(r"^diet = (.*)$", t, re.M) or [0, "0"])[1])}
    return out


SPECIES = species()


def value_of(target, level):
    """Mean trophy value of what the contract asks for; open targets are valued by what a hunter of this level usually meets."""
    if target in SPECIES:
        return SPECIES[target]["value"]
    if target in TIERS:
        rows = [s["value"] for s in SPECIES.values() if s["tier"] == TIERS.index(target)]
        return sum(rows) / len(rows)
    return min(30.0 + 5.0 * level, 140.0)


def work(type, target, count, level, conditions):
    if type in PAY:
        v = value_of(target, level) if type != "duel" else 75.0
        coins = PAY[type] * v * count ** 0.92
    else:
        first, more = FLAT[type]
        coins = (first + more * (count - 1)) * (1.0 + 0.14 * (level - 1))
    for k, f in CONDITION.items():
        if k in conditions:
            coins *= f
    return coins


def nice(x):
    step = 5 if x < 300 else 10 if x < 1000 else 25
    return int(round(x / step) * step)


def variant(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ", ".join(variant(x) for x in v) + "]"
    return "{\n" + ",\n".join("%s: %s" % (json.dumps(k), variant(x)) for k, x in v.items()) + "\n}" if v else "{}"


def write(mode, kind, index, row, type, target, count, territory, conditions, coins, time=0.0):
    id, level, difficulty = row[:3]
    title, text = row[-2:] if not isinstance(row[-1], (dict, list)) else row[-3:-1]
    coins = nice(coins * KIND[kind])
    lines = ['[gd_resource type="Resource" script_class="MissionData" format=3]', "",
             '[ext_resource type="Script" path="res://scripts/core/data/mission_data.gd" id="1"]', "", "[resource]", 'script = ExtResource("1")',
             'id = &"%s"' % id, 'mode = &"%s"' % mode, "kind = %d" % KINDS[kind], 'type = &"%s"' % type, "title = " + variant(title), "description = " + variant(text),
             'target = &"%s"' % target, "count = %d" % count, 'territory = &"%s"' % territory, "required_level = %d" % level, "difficulty = %d" % difficulty,
             "reward_coins = %d" % coins, "reward_xp = %d" % nice(coins * XP_SHARE)]
    if time:
        lines.append("time_limit_s = %.1f" % time)
    lines.append("conditions = " + variant(conditions))
    lines.append("story_index = %d" % (index if kind == "STORY" else -1))
    with open(os.path.join(ROOT, "data/missions", id + ".tres"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return coins


def main():
    os.makedirs(os.path.join(ROOT, "data/missions"), exist_ok=True)
    for f in glob.glob(os.path.join(ROOT, "data/missions/*.tres")):
        os.remove(f)
    ids, totals = set(), {}
    for mode, table in (("hunter", hunter_missions), ("dinosaur", dinosaur_missions)):
        for kind in KINDS:
            for i, row in enumerate(getattr(table, kind)):
                assert row[0] not in ids, row[0]
                ids.add(row[0])
                if kind == "EXPEDITIONS":
                    stages = row[5]
                    for s in stages:
                        assert s["target"] in ("", "herbivore", "carnivore", *TIERS, *SPECIES) or s["type"] in ("visit", "reach"), s
                    coins = sum(work(s["type"], s["target"], s["count"], row[1], s) for s in stages) * 1.15
                    c = write(mode, kind, i, row, "expedition", "", 1, "", {"stages": stages}, coins)
                else:
                    type, target, count, territory, conditions = row[3:8]
                    more = row[10] if len(row) > 10 else {}
                    coins = work(type, target, count, row[1], conditions) * (1.2 if more.get("time") else 1.0)
                    c = write(mode, kind, i, row, type, target, count, territory, conditions, coins, more.get("time", 0.0))
                if "-v" in sys.argv:
                    print("%-9s %-11s L%-2d %5d  %s" % (mode, kind, row[1], c, row[0]))
                totals.setdefault((mode, kind), []).append(c)
    for k, v in totals.items():
        print("%-9s %-11s %2d missions, %5d to %5d coins" % (*k, len(v), min(v), max(v)))


main()
