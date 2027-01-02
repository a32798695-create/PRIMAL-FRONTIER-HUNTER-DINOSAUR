## On/off switch. Reads like a mechanical selector: a plate slides between two stops.
class_name UiToggle
extends UiPressable

signal switched(on: bool)

var on: bool = false:
	set(value):
		if on == value:
			return
		on = value
		_animate(&"select_t", 1.0 if value else 0.0, Ui.NORMAL)


static func make(value: bool, on_switched: Callable = Callable()) -> UiToggle:
	var t := UiToggle.new()
	t.on = value
	t.select_t = 1.0 if value else 0.0
	if on_switched.is_valid():
		t.switched.connect(on_switched)
	return t


func _init() -> void:
	super()
	click_sound = &"ui.tab"
	pressed.connect(func() -> void:
		on = not on
		switched.emit(on))


func _get_minimum_size() -> Vector2:
	return Vector2(190, 62)


func _gui_input(event: InputEvent) -> void:
	if (event.is_action_pressed(&"ui_left") and on) or (event.is_action_pressed(&"ui_right") and not on):
		pressed.emit()
		accept_event()


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	Ui.style(&"Inset").draw(get_canvas_item(), r)
	var w := size.x * 0.5
	var knob := Rect2(select_t * w + 4.0, 4.0, w - 8.0, size.y - 8.0)
	var off_top := Ui.GLASS_LIGHT.lightened(0.16)
	draw_plate(knob, Vector4(8, 0, 8, 0), off_top.lerp(Ui.AMBER.lerp(Ui.AMBER_LIGHT, 0.35), select_t).lightened(hover_t * 0.08),
			off_top.darkened(0.2).lerp(Ui.AMBER.darkened(0.12), select_t))
	var f := Ui.font(&"label")
	var dark := Color(0.085, 0.06, 0.025)
	var left := tr("Off").to_upper()
	var right := tr("On").to_upper()
	draw_caps(f, left, Vector2(0, size.y * 0.5), Ui.fit(f, left, 24, w - 18.0), Ui.PARCHMENT.lerp(Ui.PARCHMENT_FAINT, select_t), HORIZONTAL_ALIGNMENT_CENTER, w)
	draw_caps(f, right, Vector2(w, size.y * 0.5), Ui.fit(f, right, 24, w - 18.0), Ui.PARCHMENT_FAINT.lerp(dark, select_t), HORIZONTAL_ALIGNMENT_CENTER, w)
	if should_draw_focus():
		draw_focus(r)
