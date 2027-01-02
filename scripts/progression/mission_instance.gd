## A mission the player can see or has accepted: template plus live progress.
class_name MissionInstance
extends RefCounted

enum State { AVAILABLE, ACTIVE, COMPLETED, CLAIMED, FAILED }

var uid: int = 0
var data: MissionData
var state: State = State.AVAILABLE
var progress: int = 0
var goal: int = 1
## Rewards may differ from the template (daily scaling, bonuses).
var reward_coins: int = 0
var reward_xp: int = 0
var time_left: float = 0.0
## Search area or destination in the world; Vector3.INF when the mission has no place.
var location: Vector3 = Vector3.INF
var location_radius: float = 0.0
## "stage": int of an expedition, "seen": ids already counted, "spawned": targets were placed, "day": calendar day of a daily task
var extra: Dictionary = {}


static func from_data(d: MissionData) -> MissionInstance:
	var m := MissionInstance.new()
	m.data = d
	m.reward_coins = d.reward_coins
	m.reward_xp = d.reward_xp
	m.time_left = d.time_limit_s
	m.begin_stage(0)
	return m


func ratio() -> float:
	var here := clampf(float(progress) / float(maxi(goal, 1)), 0.0, 1.0)
	return (float(stage()) + here) / float(stage_count())


func is_active() -> bool:
	return state == State.ACTIVE


# --- steps ----------------------------------------------------------------------------------------
# An expedition carries a list of steps in conditions["stages"]; every other mission is its own single step.

func stage() -> int:
	return int(extra.get("stage", 0))


func stage_count() -> int:
	return maxi((data.conditions.get("stages", []) as Array).size(), 1)


func begin_stage(index: int) -> void:
	extra = {"stage": index, "seen": [], "day": extra.get("day", 0)}
	progress = 0
	goal = maxi(int(_step("count", data.count)), 1)
	location = Vector3.INF
	location_radius = 0.0


func type() -> StringName:
	return StringName(str(_step("type", data.type)))


## Species id, territory id or POI kind, depending on type. Empty = any.
func target() -> StringName:
	return StringName(str(_step("target", data.target)))


func territory() -> StringName:
	return StringName(str(_step("territory", data.territory)))


func condition(key: String, fallback: Variant = null) -> Variant:
	return _step(key, data.conditions.get(key, fallback))


## Ids (places, animals, tracks) that count only once.
func count_once(id: Variant) -> bool:
	var seen: Array = extra["seen"]
	if str(id) in seen:
		return false
	seen.append(str(id))
	return true


## One line for the HUD: what to do right now.
func objective() -> String:
	return str(_step("text", data.title))


func _step(key: String, fallback: Variant) -> Variant:
	var stages: Array = data.conditions.get("stages", [])
	if stages.is_empty():
		return fallback
	var s: Dictionary = stages[clampi(stage(), 0, stages.size() - 1)]
	return s.get(key, fallback if key not in ["target", "territory", "count"] else {"target": "", "territory": "", "count": 1}[key])


# --- saving ---------------------------------------------------------------------------------------

func save_state() -> Dictionary:
	var out := {"id": str(data.id), "progress": progress, "goal": goal, "coins": reward_coins, "xp": reward_xp, "time": time_left, "extra": extra.duplicate(true)}
	if location != Vector3.INF:
		out["at"] = [location.x, location.y, location.z, location_radius]
	return out


## null when the mission no longer exists in the data.
static func load_state(d: Dictionary) -> MissionInstance:
	var template := Db.mission(StringName(str(d.get("id", ""))))
	if template == null:
		return null
	var m := from_data(template)
	var saved: Dictionary = d.get("extra", {})
	m.extra = {"stage": clampi(int(saved.get("stage", 0)), 0, m.stage_count() - 1), "seen": (saved.get("seen", []) as Array).map(func(v: Variant) -> String: return str(v)),
			"day": int(saved.get("day", 0))}
	m.goal = maxi(int(d.get("goal", m.goal)), 1)
	m.progress = clampi(int(d.get("progress", 0)), 0, m.goal)
	m.reward_coins = maxi(int(d.get("coins", m.reward_coins)), 0)
	m.reward_xp = maxi(int(d.get("xp", m.reward_xp)), 0)
	m.time_left = float(d.get("time", m.time_left))
	var at: Array = d.get("at", [])
	if at.size() == 4:
		m.location = Vector3(float(at[0]), float(at[1]), float(at[2]))
		m.location_radius = float(at[3])
	return m
