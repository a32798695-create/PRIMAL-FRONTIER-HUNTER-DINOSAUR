## Offers, tracks and pays missions for both modes. Autoload name: Missions.
extends Node

const MAX_ACTIVE := 3

var available: Array[MissionInstance] = []
var active: Array[MissionInstance] = []
## The mission shown on the HUD.
var tracked: MissionInstance = null

var _next_uid: int = 1


func _ready() -> void:
	refresh()
	Save.register(&"missions", self)


func list_available(mode: StringName) -> Array[MissionInstance]:
	return available.filter(func(m: MissionInstance) -> bool: return m.data.mode == mode)


func list_active(mode: StringName) -> Array[MissionInstance]:
	return active.filter(func(m: MissionInstance) -> bool: return m.data.mode == mode)


func accept(m: MissionInstance) -> bool:
	if m == null or active.size() >= MAX_ACTIVE or m.state != MissionInstance.State.AVAILABLE:
		return false
	m.state = MissionInstance.State.ACTIVE
	available.erase(m)
	active.append(m)
	if tracked == null:
		tracked = m
	Events.mission_accepted.emit(m)
	Events.mission_list_changed.emit()
	return true


func abandon(m: MissionInstance) -> void:
	active.erase(m)
	if tracked == m:
		tracked = active[0] if not active.is_empty() else null
	m.state = MissionInstance.State.AVAILABLE
	m.progress = 0
	available.append(m)
	Events.mission_list_changed.emit()


func track(m: MissionInstance) -> void:
	tracked = m
	Events.mission_list_changed.emit()


func refresh() -> void:
	available.clear()
	for d: MissionData in Db.missions:
		var m := MissionInstance.from_data(d)
		m.uid = _next_uid
		_next_uid += 1
		available.append(m)
	Events.mission_list_changed.emit()


func save_state() -> Dictionary:
	return {}


func load_state(_data: Dictionary) -> void:
	pass
