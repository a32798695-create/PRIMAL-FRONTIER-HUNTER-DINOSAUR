## Long-term goals computed from Profile.stats. Autoload name: Achievements.
extends Node

var unlocked: Array[StringName] = []


func _ready() -> void:
	Save.register(&"achievements", self)


func is_unlocked(id: StringName) -> bool:
	return id in unlocked


## 0..1
func progress(a: AchievementData) -> float:
	return clampf(Profile.get_stat(a.stat) / float(maxi(a.goal, 1)), 0.0, 1.0)


func save_state() -> Dictionary:
	return {"unlocked": unlocked.map(func(s: StringName) -> String: return str(s))}


func load_state(data: Dictionary) -> void:
	unlocked.clear()
	for v: Variant in data.get("unlocked", []):
		unlocked.append(StringName(str(v)))
