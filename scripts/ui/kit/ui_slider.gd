## Horizontal slider with a big touch area, tick marks and its value on the right.
class_name UiSlider
extends Control

signal moved(value: float)
## The finger was lifted or a key step is finished.
signal released(value: float)

@export var minimum: float = 0.0
@export var maximum: float = 1.0
@export var step: float = 0.05
@export var value: float = 0.5:
	set(v):
		value = clampf(snappedf(v, step), minimum, maximum)
		queue_redraw()

## Turns the value into text; default is percent.
var formatter: Callable = func(v: float) -> String: return "%d%%" % int(round(v * 100.0))

var _drag: bool = false
var _hover: bool = false


static func make(p_min: float, p_max: float, p_step: float, p_value: float, on_moved: Callable = Callable()) -> UiSlider:
	var s := UiSlider.new()
	s.minimum = p_min
	s.maximum = p_max
	s.step = p_step
	s.value = p_value
	if on_moved.is_valid():
		s.moved.connect(on_moved)
	return s


func _init() -> void:
	focus_mode = Control.FOCUS_ALL
	custom_minimum_size = Vector2(320, 62)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	focus_entered.connect(queue_redraw)
	focus_exited.connect(queue_redraw)
	mouse_entered.connect(func() -> void:
		_hover = true
		queue_redraw())
	mouse_exited.connect(func() -> void:
		_hover = false
		queue_redraw())


func _track() -> Rect2:
	return Rect2(16.0, size.y * 0.5 - 5.0, size.x - 16.0 - 122.0, 10.0)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_drag = (event as InputEventMouseButton).pressed
		if _drag:
			_apply((event as InputEventMouseButton).position.x)
		else:
			released.emit(value)
		accept_event()
	elif event is InputEventMouseMotion and _drag:
		_apply((event as InputEventMouseMotion).position.x)
		accept_event()
	elif event.is_action_pressed(&"ui_left", true):
		_nudge(-1.0)
	elif event.is_action_pressed(&"ui_right", true):
		_nudge(1.0)


func _nudge(direction: float) -> void:
	var big := maxf(step, (maximum - minimum) / 20.0)
	_set_by_user(value + direction * big)
	released.emit(value)
	accept_event()


func _apply(x: float) -> void:
	var t := _track()
	_set_by_user(lerpf(minimum, maximum, clampf((x - t.position.x) / t.size.x, 0.0, 1.0)))


func _set_by_user(v: float) -> void:
	var old := value
	value = v
	if not is_equal_approx(old, value):
		Audio.play_ui(&"ui.slider")
		moved.emit(value)


func _draw() -> void:
	var t := _track()
	var ratio := inverse_lerp(minimum, maximum, value)
	var hot := _drag or (_hover and UiInput.can_hover())
	UiKitDraw.gauge(self, t, 1.0, Color(Ui.PARCHMENT, 0.13), Color(0, 0, 0, 0.4), 4.0)
	for i in 11:
		var x := t.position.x + t.size.x * i / 10.0
		draw_line(Vector2(x, t.end.y + 7.0), Vector2(x, t.end.y + (13.0 if i % 5 == 0 else 10.0)), Color(Ui.PARCHMENT, 0.26), 1.5)
	UiKitDraw.gauge(self, t, ratio, Ui.AMBER, Color.TRANSPARENT, 4.0)
	var c := Vector2(t.position.x + t.size.x * ratio, size.y * 0.5)
	var half := Vector2(11.0, 21.0) if hot else Vector2(10.0, 19.0)
	var knob := UiPanelStyle.outline(Rect2(c - half, half * 2.0), Vector4(7, 0, 7, 0))
	draw_colored_polygon(knob, Ui.AMBER_LIGHT if hot else Ui.PARCHMENT)
	draw_line(c - Vector2(0, 8), c + Vector2(0, 8), Color(Ui.INK, 0.7), 2.5)
	draw_string(Ui.font(&"number"), Vector2(size.x - 112.0, size.y * 0.5 + 11.0), formatter.call(value), HORIZONTAL_ALIGNMENT_RIGHT, 112.0, 31, Ui.PARCHMENT)
	if has_focus(true) and UiInput.wants_focus():
		UiKitDraw.focus(self, Rect2(Vector2.ZERO, size))
