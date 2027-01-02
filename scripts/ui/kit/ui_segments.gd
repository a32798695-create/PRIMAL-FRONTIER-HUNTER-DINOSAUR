## Row of options of which exactly one is active, e.g. LOW MEDIUM HIGH ULTRA. Tap, or left and right on keys and gamepad.
class_name UiSegments
extends Control

signal chosen(index: int)

@export var options: PackedStringArray = []
@export var height: float = 62.0
@export var font_size: int = 24
@export var index: int = 0:
	set(value):
		index = value
		_slide()

## Index of an option that is shown but cannot be chosen (the CUSTOM preset); -1 = none.
var passive_index: int = -1

var _pos: float = 0.0:
	set(v):
		_pos = v
		queue_redraw()
var _hover: int = -1
var _pressed_at: int = -1
var _tween: Tween


static func make(p_options: PackedStringArray, p_index: int, on_chosen: Callable = Callable()) -> UiSegments:
	var s := UiSegments.new()
	s.options = p_options
	s.index = p_index
	s._pos = p_index
	if on_chosen.is_valid():
		s.chosen.connect(on_chosen)
	return s


func _init() -> void:
	focus_mode = Control.FOCUS_ALL
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	focus_entered.connect(queue_redraw)
	focus_exited.connect(queue_redraw)
	mouse_exited.connect(func() -> void:
		_hover = -1
		queue_redraw())


func _get_minimum_size() -> Vector2:
	return Vector2(options.size() * 92.0, height)


func choose(i: int) -> void:
	if i < 0 or i >= options.size() or i == index or i == passive_index:
		return
	index = i
	Audio.play_ui(&"ui.tab")
	chosen.emit(i)


func _slide() -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
	if not is_inside_tree():
		_pos = index
		return
	_tween = create_tween()
	_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_tween.tween_property(self, "_pos", float(index), Ui.NORMAL).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var h := _index_at((event as InputEventMouseMotion).position.x)
		if h != _hover:
			_hover = h
			queue_redraw()
	elif event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var b := event as InputEventMouseButton
		if b.pressed:
			_pressed_at = _index_at(b.position.x)
		elif _pressed_at == _index_at(b.position.x) and Rect2(Vector2.ZERO, size).grow(12).has_point(b.position):
			choose(_pressed_at)
		accept_event()
	elif event.is_action_pressed(&"ui_left") and index > 0:
		choose(index - 1)
		accept_event()
	elif event.is_action_pressed(&"ui_right") and index < options.size() - 1:
		choose(index + 1)
		accept_event()
	elif event.is_action_pressed(&"ui_accept"):
		choose(posmod(index + 1, options.size()))
		accept_event()


func _index_at(x: float) -> int:
	return clampi(int(x / maxf(size.x / maxi(options.size(), 1), 1.0)), 0, options.size() - 1)


func _draw() -> void:
	var count := options.size()
	if count == 0:
		return
	var r := Rect2(Vector2.ZERO, size)
	Ui.style(&"Inset").draw(get_canvas_item(), r)
	var w := size.x / count
	var knob := Rect2(_pos * w + 4.0, 4.0, w - 8.0, size.y - 8.0)
	var shape := UiPanelStyle.outline(knob, Vector4(8, 0, 8, 0))
	draw_polygon(shape, _ramp(shape, knob, Ui.AMBER.lerp(Ui.AMBER_LIGHT, 0.35), Ui.AMBER.darkened(0.12)))
	var f := Ui.font(&"label")
	for i in count:
		var caption := tr(options[i]).to_upper()
		var near := clampf(1.0 - absf(_pos - i), 0.0, 1.0)
		var color := (Ui.PARCHMENT if i == _hover and UiInput.can_hover() else Ui.PARCHMENT_DIM).lerp(Color(0.085, 0.06, 0.025), near)
		if i == passive_index and near < 0.5:
			color = Color(Ui.PARCHMENT_FAINT, 0.55)
		var fs := Ui.fit(f, caption, font_size, w - 18.0)
		draw_string(f, Vector2(i * w, size.y * 0.5 + fs * 0.335), caption, HORIZONTAL_ALIGNMENT_CENTER, w, fs, color)
		if i > 0 and absf(_pos - i) > 0.6 and absf(_pos - i + 1) > 0.6:
			draw_line(Vector2(i * w, size.y * 0.28), Vector2(i * w, size.y * 0.72), Color(Ui.PARCHMENT, 0.12), 1.5)
	if has_focus(true) and UiInput.wants_focus():
		UiKitDraw.focus(self, r)


func _ramp(shape: PackedVector2Array, rect: Rect2, top: Color, bottom: Color) -> PackedColorArray:
	var out := PackedColorArray()
	for p in shape:
		out.append(top.lerp(bottom, clampf((p.y - rect.position.y) / rect.size.y, 0.0, 1.0)))
	return out
