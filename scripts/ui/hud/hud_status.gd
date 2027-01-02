## Upper left corner: level with experience ring, coins, and the mission that is being followed.
class_name HudStatus
extends HudWidget

var _badge: UiLevelBadge
var _coins: UiCoins
var _mission: MissionInstance
var _wait: float = 0.0
var _distance: float = -1.0
var _box: Control
var _pulse: float = 0.0


func _init() -> void:
	super()
	custom_minimum_size = Vector2(536, 236)


func _ready() -> void:
	var row := Ui.hbox(16)
	row.position = Vector2(6, 2)
	add_child(row)
	_badge = UiLevelBadge.make(74.0)
	row.add_child(_badge)
	_coins = UiCoins.make(42)
	_coins.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(_coins)
	_box = Control.new()
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box.position = Vector2(0, 96)
	_box.size = Vector2(500, 120)
	_box.draw.connect(_draw_mission)
	add_child(_box)
	_badge.level = Profile.level
	_badge.set_progress(float(Profile.xp) / Profile.xp_needed(), false)
	Events.xp_changed.connect(func(level: int, xp: int, needed: int) -> void:
		_badge.level = level
		_badge.set_progress(float(xp) / maxf(needed, 1.0)))
	Events.mission_list_changed.connect(_refresh)
	Events.mission_accepted.connect(func(_m: MissionInstance) -> void: _refresh())
	Events.mission_completed.connect(func(_m: MissionInstance) -> void: _refresh())
	Events.mission_failed.connect(func(_m: MissionInstance) -> void: _refresh())
	Events.mission_progressed.connect(func(m: MissionInstance) -> void:
		if m == _mission:
			_pulse = 1.0
		_refresh())
	_refresh()


func _refresh() -> void:
	_mission = Missions.tracked
	_wait = 0.0
	_box.queue_redraw()


func _process(delta: float) -> void:
	if _mission == null:
		return
	_wait -= delta
	if _pulse > 0.0:
		_pulse = maxf(_pulse - delta * 1.4, 0.0)
		_box.queue_redraw()
	if _wait > 0.0:
		return
	_wait = 0.25
	var place := _mission.location
	_distance = Game.player_position().distance_to(place) if place.is_finite() and Game.has_player() else -1.0
	_box.queue_redraw()


func _draw_mission() -> void:
	if _mission == null or _mission.data == null:
		return
	var b := _box
	b.draw_polygon(PackedVector2Array([Vector2(0, 0), Vector2(500, 0), Vector2(500, 104), Vector2(0, 104)]), PackedColorArray([Color(Ui.INK, 0.58), Color(Ui.INK, 0), Color(Ui.INK, 0), Color(Ui.INK, 0.58)]))
	b.draw_rect(Rect2(0, 0, 4, 104), Ui.AMBER.lerp(Ui.AMBER_LIGHT, _pulse))
	var icon := Ui.icon(&"objective")
	if icon != null:
		b.draw_texture_rect(icon, Rect2(18, 13, 32, 32), false, Ui.AMBER)
	var f := Ui.font(&"label")
	var caption := tr(_mission.data.title).to_upper()
	b.draw_string(f, Vector2(60, 38), caption, HORIZONTAL_ALIGNMENT_LEFT, 420, Ui.fit(f, caption, 25, 420.0, 17), Ui.PARCHMENT)
	var n := Ui.font(&"number")
	var y := 72.0
	b.draw_string(n, Vector2(18, y), "%d / %d" % [_mission.progress, _mission.goal], HORIZONTAL_ALIGNMENT_LEFT, -1, 27, Ui.AMBER_LIGHT)
	var x := 110.0
	if _distance >= 0.0:
		var inside := _distance <= maxf(_mission.location_radius, 8.0)
		b.draw_string(f, Vector2(x, y), tr("In the search area") if inside else Ui.distance(_distance), HORIZONTAL_ALIGNMENT_LEFT, 260, 24, Ui.TEAL_LIGHT if inside else Ui.PARCHMENT_DIM)
		x += 150.0 if not inside else 250.0
	if _mission.data.time_limit_s > 0.0:
		var hurry := _mission.time_left < 60.0
		b.draw_string(n, Vector2(x, y), Ui.clock(_mission.time_left), HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Ui.RED_LIGHT if hurry else Ui.PARCHMENT_DIM)
	UiKitDraw.gauge(b, Rect2(18, 86, 320, 7), _mission.ratio(), Ui.AMBER.lerp(Color.WHITE, _pulse * 0.6), Color(Ui.PARCHMENT, 0.18), 3.0)
