## Great moments in large letters, one after the other: a new territory, level up, a finished mission, an achievement.
class_name HudBanner
extends HudWidget

const LIFE := 4.4
const DANGER: PackedStringArray = ["Safe", "Low danger", "Moderate danger", "Dangerous", "Very dangerous", "Deadly"]

## {caption, title, line, color, icon, sound, pips, warning}
var _queue: Array[Dictionary] = []
var _now: Dictionary = {}
var _age: float = 0.0
var _last_territory: StringName = &""
var _territory_time: Dictionary = {}


func _init() -> void:
	super()
	custom_minimum_size = Vector2(1100, 260)


func _ready() -> void:
	set_process(false)
	Events.territory_entered.connect(_on_territory)
	Events.level_up.connect(_on_level)
	Events.mission_completed.connect(_on_mission)
	Events.mission_failed.connect(func(m: MissionInstance) -> void:
		push({"caption": "Mission failed", "title": m.data.title, "line": "It returns to the board.", "color": Ui.RED_LIGHT, "icon": &"mission", "sound": &"ui.error"}))
	Events.achievement_unlocked.connect(_on_achievement)


func push(moment: Dictionary) -> void:
	_queue.append(moment)
	set_process(true)


func _on_territory(id: StringName) -> void:
	var t := Db.territory(id)
	if t == null or id == _last_territory:
		return
	_last_territory = id
	# Walking along a border must not repeat the banner.
	var now := Time.get_ticks_msec()
	if now - int(_territory_time.get(id, -100000)) < 90000:
		return
	_territory_time[id] = now
	var moment := {"caption": "Territory", "title": t.display_name, "line": DANGER[clampi(t.danger, 0, 5)], "pips": t.danger, "color": Ui.PARCHMENT, "icon": &"territory", "sound": &""}
	if Game.mode == Game.MODE_HUNTER and Profile.level < t.required_level:
		moment["warning"] = tr("Licence from level %d: until then hunts here pay 40 %%") % t.required_level
	push(moment)


func _on_level(level: int) -> void:
	var news := ""
	for w in Db.weapons:
		if w.required_level == level:
			news = tr("New in the store: %s") % tr(w.display_name)
	for t in Db.territories:
		if t.required_level == level and level > 1:
			news = (news + "   " if news != "" else "") + tr("Licence for %s") % tr(t.display_name)
	push({"caption": "Level up", "title": tr("Level %d") % level, "line": news, "color": Ui.AMBER_LIGHT, "icon": &"level", "sound": &"ui.level_up"})


func _on_mission(m: MissionInstance) -> void:
	push({"caption": "Mission complete", "title": m.data.title, "line": tr("%s coins   %s experience") % [Ui.signed(m.reward_coins), Ui.signed(m.reward_xp)], "color": Ui.AMBER_LIGHT, "icon": &"mission", "sound": &"ui.mission_complete"})


func _on_achievement(id: StringName) -> void:
	var a := Db.achievement(id)
	if a != null:
		push({"caption": "Achievement", "title": a.title, "line": a.description, "color": Ui.AMBER_LIGHT, "icon": &"trophy", "sound": &"ui.achievement"})


func _process(delta: float) -> void:
	if _now.is_empty():
		if _queue.is_empty():
			set_process(false)
			return
		_now = _queue.pop_front()
		_age = 0.0
		if _now.get("sound", &"") != &"":
			Audio.play_ui(_now["sound"])
	_age += delta
	if _age > LIFE * (0.75 if not _queue.is_empty() else 1.0):
		_now = {}
	queue_redraw()


func _draw() -> void:
	if _now.is_empty():
		return
	var life := LIFE * (0.75 if not _queue.is_empty() else 1.0)
	var into := ease(clampf(_age / 0.6, 0.0, 1.0), 0.25)
	var alpha := clampf(_age / 0.35, 0.0, 1.0) * clampf((life - _age) / 0.5, 0.0, 1.0)
	var mid := size.x * 0.5
	var color: Color = _now["color"]
	var band := Color(Ui.INK, 0.50 * alpha)
	var none := Color(Ui.INK, 0.0)
	draw_polygon(PackedVector2Array([Vector2(0, 46), Vector2(mid, 40), Vector2(size.x, 46), Vector2(size.x, 190), Vector2(mid, 196), Vector2(0, 190)]), PackedColorArray([none, band, none, none, band, none]))
	# Two lines run outwards from the icon.
	var reach := 430.0 * into
	for side: float in [-1.0, 1.0]:
		draw_polyline_colors(PackedVector2Array([Vector2(mid + side * 34, 42), Vector2(mid + side * (34 + reach), 42)]), PackedColorArray([Color(Ui.AMBER, alpha), Color(Ui.AMBER, 0)]), 2.0)
	var t := Ui.icon(_now["icon"])
	if t != null:
		draw_texture_rect(t, Rect2(mid - 22, 20, 44, 44), false, Color(Ui.AMBER, alpha))
	draw_text(Ui.font(&"label"), Vector2(0, 92), tr(_now["caption"]).to_upper(), 24, Color(Ui.AMBER, alpha), HORIZONTAL_ALIGNMENT_CENTER, size.x)
	var f := Ui.font(&"display")
	var title := tr(_now["title"]).to_upper()
	draw_text(f, Vector2(0, 160), title, Ui.fit(f, title, 72, size.x - 60.0, 36), Color(color, alpha), HORIZONTAL_ALIGNMENT_CENTER, size.x)
	var line := tr(_now.get("line", ""))
	var text := Ui.font(&"text")
	if line != "":
		var fs := Ui.fit(text, line, 27, size.x - 80.0, 19)
		draw_text(text, Vector2(0, 202), line, fs, Color(Ui.PARCHMENT_DIM, alpha), HORIZONTAL_ALIGNMENT_CENTER, size.x)
		if _now.has("pips"):
			var w := text.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
			for i in 5:
				var on := i < int(_now["pips"])
				var p := Vector2(mid - w * 0.5 - 112 + i * 21, 194)
				draw_colored_polygon(PackedVector2Array([p + Vector2(0, -8), p + Vector2(7, 0), p + Vector2(0, 8), p + Vector2(-7, 0)]), Color(Ui.RED_LIGHT if on else Ui.PARCHMENT, alpha if on else 0.38 * alpha))
	if _now.has("warning"):
		draw_text(text, Vector2(0, 242), _now["warning"], 26, Color(Ui.AMBER_LIGHT, alpha), HORIZONTAL_ALIGNMENT_CENTER, size.x)
