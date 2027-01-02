## What a life as a dinosaur earns, by the same principles as the hunt: bigger deeds pay more, repetition pays less.
class_name DinoRewards
extends RefCounted

## Base coins and experience of everyday activities; the real income are missions.
const ACTIVITY := {&"eat": [3, 4], &"drink": [1, 2], &"mark": [5, 7], &"nest_defended": [28, 34], &"rest": [0, 0]}
const PREY_FACTOR := 0.55
const HUMAN_COINS := 9
const HUMAN_XP := 12
## Weight classes: overcoming something bigger than oneself pays extra, bullying small game pays less.
const PER_TIER := 0.30


static func activity(kind: StringName, own_tier: int, freshness: float) -> Dictionary:
	var row: Array = ACTIVITY.get(kind, [0, 0])
	var k := (1.0 + 0.25 * own_tier) * freshness
	return {"coins": roundi(float(row[0]) * k), "xp": roundi(float(row[1]) * k)}


static func prey(target: DinosaurData, own_tier: int, alpha: bool, freshness: float) -> Dictionary:
	var k := clampf(1.0 + PER_TIER * (int(target.tier) - own_tier), 0.4, 1.9) * (1.6 if alpha else 1.0) * freshness
	var base := (target.reward_min + target.reward_max) * 0.5 * PREY_FACTOR
	return {"coins": maxi(roundi(base * k), 1), "xp": maxi(roundi(target.xp_reward * 0.7 * k), 1)}


static func human(freshness: float) -> Dictionary:
	return {"coins": roundi(HUMAN_COINS * freshness), "xp": roundi(HUMAN_XP * freshness)}
