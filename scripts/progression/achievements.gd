## Long-term goals computed from Profile.stats. Autoload name: Achievements.
extends Node

var unlocked: Array[StringName] = []

## stat key -> achievements that depend on it
var _by_stat: Dictionary = {}


func _ready() -> void:
	for a: AchievementData in Db.achievements:
		if not _by_stat.has(a.stat):
			_by_stat[a.stat] = []
		(_by_stat[a.stat] as Array).append(a)
	Profile.stat_changed.connect(_on_stat_changed)
	Events.profile_loaded.connect(check_all)
	Save.register(&"achievements", self)


func is_unlocked(id: StringName) -> bool:
	return id in unlocked


## 0..1
func progress(a: AchievementData) -> float:
	return clampf(Profile.get_stat(a.stat) / float(maxi(a.goal, 1)), 0.0, 1.0)


## Catches up after loading, for example when an update brought new achievements.
func check_all() -> void:
	for key: StringName in _by_stat:
		_on_stat_changed(key)


func _on_stat_changed(key: StringName) -> void:
	for a: AchievementData in _by_stat.get(key, []):
		if a.id not in unlocked and Profile.get_stat(key) >= float(a.goal):
			unlocked.append(a.id)
			Profile.add_coins(a.reward_coins, &"achievement")
			Profile.add_xp(a.reward_xp)
			Events.achievement_unlocked.emit(a.id)
			Save.request_save()


func save_state() -> Dictionary:
	return {"unlocked": unlocked.map(func(s: StringName) -> String: return str(s))}


func load_state(data: Dictionary) -> void:
	unlocked.clear()
	for v: Variant in data.get("unlocked", []):
		unlocked.append(StringName(str(v)))
