## Offers, tracks and pays missions for both modes. Autoload name: Missions.
##
## The work is done by MissionBoard (offers), MissionTracker (what counts), MissionPlaces (where). Trophies, Places and DinoIncome live here
## too, because they must run in both modes without a node in anybody's scene.
extends Node

const MAX_ACTIVE := 3

var available: Array[MissionInstance] = []
var active: Array[MissionInstance] = []
## The mission shown on the HUD.
var tracked: MissionInstance = null
var board := MissionBoard.new()

var _next_uid: int = 1
var _tracker := MissionTracker.new()
var _places := MissionPlaces.new()
var _day_check: float = 0.0


func _ready() -> void:
	_tracker.source = _running
	_places.source = _running
	_places.tracker = _tracker
	_tracker.advanced.connect(_on_advanced)
	for n: Node in [_tracker, _places, Trophies.new(), Places.new(), Chronicle.new(), DinoIncome.new()]:
		add_child(n)
	Events.game_started.connect(_on_game_started)
	Events.level_up.connect(func(_l: int) -> void: refresh())
	Events.weapon_purchased.connect(func(_id: StringName) -> void: refresh())
	Events.dinosaur_selected.connect(func(_id: StringName) -> void: refresh())
	board.check_day()
	refresh()
	Save.register(&"missions", self)


func _process(delta: float) -> void:
	_day_check -= delta
	if _day_check <= 0.0:
		_day_check = 20.0
		if board.check_day():
			refresh()
			Save.request_save()
	if Game.mode == &"" or not Game.has_player() or get_tree().paused:
		return
	for m in _running():
		if m.data.time_limit_s > 0.0:
			m.time_left -= delta
			if m.time_left <= 0.0:
				_fail(m)
				break


func list_available(mode: StringName) -> Array[MissionInstance]:
	return available.filter(func(m: MissionInstance) -> bool: return m.data.mode == mode)


func list_active(mode: StringName) -> Array[MissionInstance]:
	return active.filter(func(m: MissionInstance) -> bool: return m.data.mode == mode)


## &"ok", &"level" (licence too low), &"full" (three are running), &"state"
func accept_state(m: MissionInstance) -> StringName:
	if m == null or m.state != MissionInstance.State.AVAILABLE:
		return &"state"
	if Profile.level < m.data.required_level:
		return &"level"
	return &"full" if list_active(m.data.mode).size() >= MAX_ACTIVE else &"ok"


func accept(m: MissionInstance) -> bool:
	if accept_state(m) != &"ok":
		return false
	m.state = MissionInstance.State.ACTIVE
	available.erase(m)
	active.append(m)
	if tracked == null or tracked.data.mode != m.data.mode:
		tracked = m
	Events.mission_accepted.emit(m)
	Events.mission_list_changed.emit()
	Save.request_save()
	return true


func abandon(m: MissionInstance) -> void:
	if m not in active:
		return
	_remove(m)
	var again := MissionBoard.scaled(m.data)
	again.extra["day"] = int(m.extra.get("day", 0))
	again.uid = _uid()
	available.append(again)
	refresh()
	Save.request_save()


func track(m: MissionInstance) -> void:
	tracked = m
	Events.mission_list_changed.emit()


## Brings the offers up to date without touching what is still valid.
func refresh() -> void:
	var out: Array[MissionInstance] = []
	for mode: StringName in [Game.MODE_HUNTER, Game.MODE_DINOSAUR]:
		for m in board.fill(mode, list_available(mode), list_active(mode)):
			if m.uid == 0:
				m.uid = _uid()
			out.append(m)
	available = out
	Events.mission_list_changed.emit()


func seconds_to_next_day() -> int:
	return board.seconds_to_next_day()


# --- progress -------------------------------------------------------------------------------------

func _running() -> Array[MissionInstance]:
	return list_active(Game.mode)


func _on_advanced(m: MissionInstance, amount: int) -> void:
	if m not in active or m.state != MissionInstance.State.ACTIVE:
		return
	m.progress = mini(m.progress + amount, m.goal)
	if m.progress < m.goal:
		if m.type() in MissionPlaces.PLACE_TYPES:
			_places.forget(m)
		Events.mission_progressed.emit(m)
	elif m.stage() + 1 < m.stage_count():
		m.begin_stage(m.stage() + 1)
		_places.forget(m)
		Events.mission_progressed.emit(m)
	else:
		_complete(m)
	Save.request_save()


func _complete(m: MissionInstance) -> void:
	m.state = MissionInstance.State.COMPLETED
	_remove(m)
	board.finished(m)
	Profile.add_stat(&"missions" if m.data.mode == Game.MODE_HUNTER else &"dino_missions")
	if m.data.mode == Game.MODE_HUNTER:
		Profile.add_stat(StringName("missions_kind.%d" % m.data.kind))
	Profile.add_coins(m.reward_coins, &"mission")
	Profile.add_xp(m.reward_xp)
	m.state = MissionInstance.State.CLAIMED
	Events.mission_completed.emit(m)
	refresh()


func _fail(m: MissionInstance) -> void:
	m.state = MissionInstance.State.FAILED
	_remove(m)
	Events.mission_failed.emit(m)
	refresh()
	Save.request_save()


func _remove(m: MissionInstance) -> void:
	active.erase(m)
	if tracked == m:
		var same := list_active(m.data.mode)
		tracked = same[0] if not same.is_empty() else null


func _on_game_started(mode: StringName) -> void:
	# animals placed for a contract are gone with the last session
	for m in active:
		m.extra.erase("spawned")
	if tracked == null or tracked.data.mode != mode:
		var mine := list_active(mode)
		tracked = mine[0] if not mine.is_empty() else null
	Events.mission_list_changed.emit()


func _uid() -> int:
	_next_uid += 1
	return _next_uid


# --- saving ---------------------------------------------------------------------------------------

func save_state() -> Dictionary:
	return {
		"board": board.save_state(),
		"active": active.map(func(m: MissionInstance) -> Dictionary: return m.save_state()),
		"offers": available.map(func(m: MissionInstance) -> Dictionary: return m.save_state()),
		"tracked": str(tracked.data.id) if tracked != null else "",
	}


func load_state(data: Dictionary) -> void:
	board.load_state(data.get("board", {}))
	board.check_day()
	active.clear()
	available.clear()
	tracked = null
	for d: Variant in data.get("active", []):
		var m := MissionInstance.load_state(d)
		if m != null:
			m.uid = _uid()
			m.state = MissionInstance.State.ACTIVE
			active.append(m)
			if str(m.data.id) == str(data.get("tracked", "")):
				tracked = m
	for d: Variant in data.get("offers", []):
		var m := MissionInstance.load_state(d)
		if m != null:
			m.uid = _uid()
			available.append(m)
	refresh()
