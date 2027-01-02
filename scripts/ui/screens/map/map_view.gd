## The drawn map: pan with a finger or the mouse, zoom with two fingers, the wheel or the shoulder buttons, tap to choose a
## territory or to set a mark. Territories without a licence and unknown ones stay muted.
class_name MapView
extends Control

signal territory_chosen(territory: TerritoryData)
signal place_chosen(position: Vector3)

const MIN_ZOOM := 0.32
const MAX_ZOOM := 2.6
const PLACE_ICONS: Dictionary = {
	&"camp": &"camp", &"trader": &"trader", &"mission_board": &"contract", &"cave": &"cave", &"nest": &"nest", &"viewpoint": &"viewpoint",
	&"lair": &"lair", &"ruin": &"ruin", &"waterfall": &"waterfall", &"bone_field": &"skull_bone"}

## Interface units per metre.
var zoom: float = 0.45
## World position (x, z) in the middle of the view.
var center: Vector2 = Vector2.ZERO
var chosen: TerritoryData

var _map: Texture2D
var _world: Rect2
var _topo: Texture2D
var _pois: Array[Dictionary] = []
var _touches: Dictionary = {}
var _drag: bool = false
var _moved: float = 0.0
var _glide: Vector2 = Vector2.ZERO
var _tween: Tween
var _time: float = 0.0


func _init() -> void:
	clip_contents = true
	focus_mode = Control.FOCUS_ALL


func _ready() -> void:
	_map = WorldInfo.map_texture()
	_world = WorldInfo.world_rect()
	# The test worlds are small; the map always shows the whole frontier.
	if _world.size.x < 1500.0:
		_world = Rect2(-1024, -1024, 2048, 2048)
	_topo = load("res://assets/ui/textures/topo.png")
	_pois = WorldInfo.pois()


## Shows the whole height of the map.
func fit() -> void:
	zoom = clampf(size.y / _world.size.y * 1.15, MIN_ZOOM, MAX_ZOOM)


func to_view(world: Vector2) -> Vector2:
	return size * 0.5 + (world - center) * zoom


func to_world(point: Vector2) -> Vector2:
	return center + (point - size * 0.5) / zoom


func fly_to(target: Vector2, new_zoom: float = -1.0) -> void:
	_glide = Vector2.ZERO
	if _tween != null and _tween.is_valid():
		_tween.kill()
	_tween = create_tween().set_parallel()
	_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_tween.tween_property(self, "center", target, 0.45).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if new_zoom > 0.0:
		_tween.tween_property(self, "zoom", clampf(new_zoom, MIN_ZOOM, MAX_ZOOM), 0.45).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func zoom_by(factor: float, around: Vector2 = Vector2.INF) -> void:
	if around == Vector2.INF:
		around = size * 0.5
	var before := to_world(around)
	zoom = clampf(zoom * factor, MIN_ZOOM, MAX_ZOOM)
	center += before - to_world(around)
	_clamp()


func _clamp() -> void:
	center = center.clamp(_world.position, _world.end)


func _process(delta: float) -> void:
	_time += delta
	if has_focus():
		var push := Input.get_vector(&"ui_left", &"ui_right", &"ui_up", &"ui_down")
		if push != Vector2.ZERO:
			center += push * 900.0 * delta / zoom
			_clamp()
	if not _drag and _glide.length() > 5.0:
		center -= _glide * delta / zoom
		_glide *= exp(-6.0 * delta)
		_clamp()
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			_touches[t.index] = t.position
		else:
			_touches.erase(t.index)
	elif event is InputEventScreenDrag:
		_on_finger(event as InputEventScreenDrag)
	elif event is InputEventMouseButton:
		_on_button(event as InputEventMouseButton)
	elif event is InputEventMouseMotion and _drag and _touches.size() < 2:
		var m := event as InputEventMouseMotion
		center -= m.relative / zoom
		_moved += m.relative.length()
		_glide = _glide.lerp(m.relative / maxf(get_process_delta_time(), 0.004), 0.4)
		_clamp()
	elif event is InputEventMagnifyGesture:
		zoom_by((event as InputEventMagnifyGesture).factor, (event as InputEventMagnifyGesture).position)
	elif event.is_action_pressed(&"ui_page_down"):
		zoom_by(1.35)
		accept_event()
	elif event.is_action_pressed(&"ui_page_up"):
		zoom_by(1.0 / 1.35)
		accept_event()
	elif event.is_action_pressed(&"ui_accept"):
		_choose(size * 0.5)
		accept_event()
	elif event.is_action(&"ui_left") or event.is_action(&"ui_right") or event.is_action(&"ui_up") or event.is_action(&"ui_down"):
		# The arrows move the map; the buttons are reached with tabulator or the shoulder keys.
		accept_event()


func _on_finger(d: InputEventScreenDrag) -> void:
	var old: Vector2 = _touches.get(d.index, d.position)
	if _touches.size() == 2:
		var other := Vector2.ZERO
		for i: int in _touches:
			if i != d.index:
				other = _touches[i]
		var before := maxf(old.distance_to(other), 20.0)
		zoom_by(d.position.distance_to(other) / before, (d.position + other) * 0.5)
		center -= (d.position - old) * 0.5 / zoom
		_moved += 50.0
		_clamp()
	_touches[d.index] = d.position


func _on_button(b: InputEventMouseButton) -> void:
	match b.button_index:
		MOUSE_BUTTON_WHEEL_UP:
			if b.pressed:
				zoom_by(1.16, b.position)
				accept_event()
		MOUSE_BUTTON_WHEEL_DOWN:
			if b.pressed:
				zoom_by(1.0 / 1.16, b.position)
				accept_event()
		MOUSE_BUTTON_LEFT:
			_drag = b.pressed
			if b.pressed:
				_moved = 0.0
				_glide = Vector2.ZERO
				if _tween != null and _tween.is_valid():
					_tween.kill()
			elif _moved < 14.0:
				_choose(b.position)


func _choose(point: Vector2) -> void:
	var at := to_world(point)
	place_chosen.emit(Vector3(at.x, WorldInfo.height(at.x, at.y), at.y))
	var best: TerritoryData = null
	var nearest := 1.0
	for t in Db.territories:
		var d := at.distance_to(t.center) / maxf(t.radius, 1.0)
		if d < nearest:
			nearest = d
			best = t
	if best != chosen:
		chosen = best
		Audio.play_ui(&"ui.tab")
		territory_chosen.emit(best)


# --- Drawing --------------------------------------------------------------------------------------

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.030, 0.040, 0.036))
	var sheet := Rect2(to_view(_world.position), _world.size * zoom)
	if _map != null:
		draw_texture_rect(_map, sheet, false, Color(0.92, 0.92, 0.88))
	else:
		draw_rect(sheet, Color(0.085, 0.105, 0.082))
		draw_texture_rect_region(_topo, sheet, Rect2(Vector2.ZERO, _topo.get_size() * 3.0), Color(Ui.PARCHMENT, 0.16))
	draw_rect(sheet, Color(Ui.PARCHMENT, 0.35), false, 2.0)
	for t in Db.territories:
		_draw_territory(t)
	for p in _pois:
		_draw_place(p)
	for id: StringName in Game.markers:
		_draw_marker(Game.markers[id])
	if Game.has_player():
		_draw_player()
	if has_focus(true):
		var c := size * 0.5
		for d: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
			draw_line(c + d * 10.0, c + d * 30.0, Ui.AMBER_LIGHT, 3.0, true)


func _draw_territory(t: TerritoryData) -> void:
	var at := to_view(t.center)
	var r := t.radius * zoom
	if not Rect2(Vector2(-r, -r), size + Vector2(r, r) * 2.0).has_point(at):
		return
	var known := t.id in Profile.discovered_territories
	var licensed := Profile.level >= t.required_level or Game.mode == Game.MODE_DINOSAUR
	var tint := t.map_color if known else Color(0.3, 0.32, 0.30)
	var on := t == chosen
	if on or _map == null:
		draw_circle(at, r, Color(tint, 0.30 if on else 0.20), true, -1.0, true)
	# Dashed border, like on a hand-drawn map.
	var dashes := clampi(int(r * TAU / 34.0), 16, 120)
	var edge := Ui.AMBER_LIGHT if on else Color(tint.lightened(0.45), 0.55)
	for i in dashes:
		var a := i * TAU / dashes
		draw_arc(at, r, a, a + TAU / dashes * 0.55, 4, edge, 3.0 if on else 2.0, true)
	if zoom < 0.36 and not on:
		return
	var f := Ui.font(&"display")
	var caption := (tr(t.display_name) if known else tr("Unknown territory")).to_upper()
	var fs := Ui.fit(f, caption, clampi(int(34.0 * sqrt(zoom / 0.45)), 24, 46), maxf(r * 1.9, 210.0), 18)
	draw_string_outline(f, at + Vector2(-300, 0), caption, HORIZONTAL_ALIGNMENT_CENTER, 600, fs, 8, Color(0, 0, 0, 0.55))
	draw_string(f, at + Vector2(-300, 0), caption, HORIZONTAL_ALIGNMENT_CENTER, 600, fs, Ui.PARCHMENT if known else Ui.PARCHMENT_DIM)
	if not licensed:
		var line := tr("Licence level %d") % t.required_level
		var label := Ui.font(&"label")
		var w := label.get_string_size(line.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
		draw_texture_rect(Ui.icon(&"lock"), Rect2(at.x - w * 0.5 - 28, at.y + 12, 24, 24), false, Ui.AMBER)
		draw_string_outline(label, at + Vector2(-w * 0.5 + 2, 32), line.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 22, 6, Color(0, 0, 0, 0.6))
		draw_string(label, at + Vector2(-w * 0.5 + 2, 32), line.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Ui.AMBER)


func _draw_place(p: Dictionary) -> void:
	var kind: StringName = p.get("kind", &"")
	if not PLACE_ICONS.has(kind):
		return
	var id := StringName(str(p.get("id", "")))
	# Camps are known from the start, everything else has to be found.
	if kind not in [&"camp", &"trader", &"mission_board"] and id not in Profile.discovered_pois:
		return
	var w: Vector3 = p.get("position", Vector3.ZERO)
	_pin(to_view(Vector2(w.x, w.z)), PLACE_ICONS[kind], Ui.PARCHMENT, 30.0)


func _pin(at: Vector2, icon: StringName, color: Color, s: float) -> void:
	if not Rect2(Vector2(-40, -40), size + Vector2(80, 80)).has_point(at):
		return
	draw_circle(at, s * 0.66, Color(Ui.INK, 0.86), true, -1.0, true)
	draw_arc(at, s * 0.66, 0, TAU, 40, Color(color, 0.6), 2.0, true)
	var t := Ui.icon(icon)
	if t != null:
		draw_texture_rect(t, Rect2(at - Vector2(s, s) * 0.45, Vector2(s, s) * 0.9), false, color)


func _draw_marker(m: Dictionary) -> void:
	var w := Game.marker_position(m)
	var at := to_view(Vector2(w.x, w.z))
	var color: Color = m.get("color", Ui.AMBER)
	var r := float(m.get("radius", 0.0)) * zoom
	if r > 6.0:
		draw_circle(at, r, Color(color, 0.14), true, -1.0, true)
		draw_arc(at, r, 0, TAU, 64, Color(color, 0.8), 2.5, true)
	_pin(at, m.get("icon", &"objective"), color, 38.0)
	var caption := tr(str(m.get("label", "")))
	if caption != "" and zoom > 0.5:
		draw_string_outline(Ui.font(&"text_strong"), at + Vector2(-150, 48), caption, HORIZONTAL_ALIGNMENT_CENTER, 300, 23, 6, Color(0, 0, 0, 0.6))
		draw_string(Ui.font(&"text_strong"), at + Vector2(-150, 48), caption, HORIZONTAL_ALIGNMENT_CENTER, 300, 23, color)


func _draw_player() -> void:
	var p := Game.player_position()
	var at := to_view(Vector2(p.x, p.z))
	var cam := Game.player.get_viewport().get_camera_3d()
	var f := -(cam.global_basis.z if cam != null else Game.player.global_basis.z)
	var a := atan2(f.x, -f.z)
	draw_circle(at, 20.0 + 12.0 * fposmod(_time * 0.7, 1.0), Color(Ui.AMBER_LIGHT, 0.35 * (1.0 - fposmod(_time * 0.7, 1.0))), true, -1.0, true)
	var arrow := PackedVector2Array()
	for v: Vector2 in [Vector2(0, -22), Vector2(15, 16), Vector2(0, 8), Vector2(-15, 16)]:
		arrow.append(at + v.rotated(a))
	draw_colored_polygon(arrow, Ui.AMBER_LIGHT)
	arrow.append(arrow[0])
	draw_polyline(arrow, Color(Ui.INK, 0.9), 2.5, true)
