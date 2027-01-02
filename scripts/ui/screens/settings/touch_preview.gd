## Picture of the touch layout as it will look in the game. In editing mode the controls can be dragged and resized.
class_name TouchPreview
extends Control

signal selection_changed(id: StringName)

@export var editing: bool = false

var mode: StringName = &"hunter":
	set(value):
		mode = value
		layout = (Settings.get_value(TouchLayout.setting_key(mode)) as Dictionary).duplicate(true)
		selected = &""
		queue_redraw()
## Working copy, id -> [x, y, scale].
var layout: Dictionary = {}
var selected: StringName = &"":
	set(value):
		selected = value
		selection_changed.emit(value)
		queue_redraw()

var _grab: Vector2 = Vector2.ZERO
var _drag: bool = false


func _init() -> void:
	clip_contents = true


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP if editing else Control.MOUSE_FILTER_IGNORE
	mode = mode
	Settings.setting_changed.connect(func(key: StringName, _v: Variant) -> void:
		if str(key).begins_with("controls/") and not editing:
			mode = mode)


## The game's own view that this picture stands for.
func _view() -> Vector2:
	return get_viewport().get_visible_rect().size


func _ratio() -> float:
	return size.x / _view().x


func _circles() -> Dictionary:
	return TouchLayout.resolve(mode, _view(), UiSafeArea.insets(get_viewport()), layout)


func _draw() -> void:
	var k := _ratio()
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(k, k))
	var view := _view()
	if editing:
		_draw_grid(view)
	var opacity := float(Settings.get_value(&"controls/button_opacity"))
	var circles := _circles()
	for id: StringName in circles:
		var c: Dictionary = circles[id]
		if id == TouchLayout.STICK:
			TouchArt.stick(self, c["center"], c["radius"], Vector2.ZERO, opacity)
		else:
			TouchArt.button(self, c["center"], c["radius"], _icon(id, c["icon"]), 0.0, opacity, 0.0, false, id in [&"fire", &"attack"])
		if editing and id == selected:
			draw_arc(c["center"], float(c["radius"]) + 10.0, 0.0, TAU, 64, Ui.AMBER_LIGHT, 4.0, true)
	draw_set_transform(Vector2.ZERO)


func _icon(id: StringName, icon: StringName) -> StringName:
	var data := Db.dinosaur(Profile.selected_dinosaur)
	if data == null:
		data = Db.dinosaur(Profile.STARTER_DINOSAUR)
	match id:
		&"ability_1":
			return StringName("ability_" + data.ability_1)
		&"ability_2":
			return StringName("ability_" + data.ability_2)
	return icon


## Areas that belong to the HUD are marked so that nobody puts a button there.
func _draw_grid(view: Vector2) -> void:
	for x in range(0, int(view.x), 60):
		draw_line(Vector2(x, 0), Vector2(x, view.y), Color(Ui.PARCHMENT, 0.05), 1.0)
	for y in range(0, int(view.y), 60):
		draw_line(Vector2(0, y), Vector2(view.x, y), Color(Ui.PARCHMENT, 0.05), 1.0)
	var hud: Array[Rect2] = [Rect2(24, 24, 536, 236), Rect2(view.x * 0.5 - 340, 12, 680, 84), Rect2(view.x - 300, 24, 276, 386), Rect2(view.x * 0.5 - 300, view.y - 120, 600, 100)]
	for r in hud:
		draw_rect(r, Color(Ui.TEAL, 0.07))
		draw_rect(r, Color(Ui.TEAL, 0.35), false, 2.0)


func _gui_input(event: InputEvent) -> void:
	if not editing:
		return
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var at := (event as InputEventMouseButton).position / _ratio()
		_drag = (event as InputEventMouseButton).pressed
		if _drag:
			selected = _at(at)
			if selected != &"":
				_grab = (_circles()[selected]["center"] as Vector2) - at
				Audio.play_ui(&"ui.tab")
			else:
				_drag = false
	elif event is InputEventMouseMotion and _drag:
		_move(selected, (event as InputEventMouseMotion).position / _ratio() + _grab)


func _at(point: Vector2) -> StringName:
	var best: StringName = &""
	var nearest := INF
	var circles := _circles()
	for id: StringName in circles:
		var d := (circles[id]["center"] as Vector2).distance_to(point)
		if d < float(circles[id]["radius"]) + 16.0 and d < nearest:
			best = id
			nearest = d
	return best


func _move(id: StringName, center: Vector2) -> void:
	layout[str(id)] = TouchLayout.change_for(mode, id, center, scale_of(id), _view(), UiSafeArea.insets(get_viewport()))
	queue_redraw()


func nudge(direction: Vector2) -> void:
	if selected != &"":
		_move(selected, (_circles()[selected]["center"] as Vector2) + direction * 10.0)


func scale_of(id: StringName) -> float:
	return float((layout.get(str(id), [0.0, 0.0, 1.0]) as Array)[2])


func set_scale_of(id: StringName, value: float) -> void:
	var c: Vector2 = _circles()[id]["center"]
	layout[str(id)] = TouchLayout.change_for(mode, id, c, value, _view(), UiSafeArea.insets(get_viewport()))
	queue_redraw()


func store() -> void:
	Settings.set_value(TouchLayout.setting_key(mode), layout.duplicate(true))


func reset() -> void:
	layout = {}
	selected = &""
	queue_redraw()
