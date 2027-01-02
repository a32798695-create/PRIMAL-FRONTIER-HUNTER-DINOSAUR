## "Do this here" line above the lower edge: icon in a ring that fills while the button is held, text and the key to press.
class_name HudPrompt
extends HudWidget

var _text: String = ""
var _icon: StringName = &"interact"
var _hold: float = 0.0
var _progress: float = 0.0
var _shown: float = 0.0
var _alpha: float = 0.0
var _on: bool = false
var _done: float = 0.0


func _init() -> void:
	super()
	custom_minimum_size = Vector2(760, 84)


func _ready() -> void:
	set_process(false)
	Events.interaction_focus_changed.connect(_on_focus)
	Events.interaction_progress.connect(func(ratio: float) -> void:
		if _progress > 0.9 and ratio <= 0.0:
			_done = 1.0
		_progress = ratio
		set_process(true))


func _on_focus(target: Interactable) -> void:
	_on = target != null
	if target != null:
		_text = tr(target.prompt)
		_icon = target.icon
		_hold = target.hold_time
		_progress = 0.0
		_shown = 0.0
	set_process(true)


func _process(delta: float) -> void:
	_alpha = move_toward(_alpha, 1.0 if _on else 0.0, delta * 7.0)
	_shown = lerpf(_shown, _progress, 1.0 - exp(-25.0 * delta))
	_done = maxf(_done - delta * 3.0, 0.0)
	if not _on and _alpha <= 0.0:
		set_process(false)
	queue_redraw()


func _draw() -> void:
	if _alpha <= 0.0:
		return
	var f := Ui.font(&"label")
	var caption := _text.to_upper()
	var fs := Ui.fit(f, caption, 29, 520.0, 19)
	var text_width := f.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var hint := UiInput.hint(&"interact")
	var hint_width := 0.0
	if hint != "":
		hint_width = maxf(Ui.font(&"label").get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 25).x + 22.0, 42.0) + 18.0
	var total := 76.0 + 18.0 + text_width + (22.0 + hint_width if hint != "" else 0.0)
	var x := (size.x - total) * 0.5
	var y := size.y * 0.5
	draw_polygon(PackedVector2Array([Vector2(x - 70, y - 38), Vector2(size.x * 0.5, y - 38), Vector2(x + total + 70, y - 38), Vector2(x + total + 70, y + 38), Vector2(size.x * 0.5, y + 38), Vector2(x - 70, y + 38)]),
			PackedColorArray([Color(Ui.INK, 0), Color(Ui.INK, 0.62 * _alpha), Color(Ui.INK, 0), Color(Ui.INK, 0), Color(Ui.INK, 0.62 * _alpha), Color(Ui.INK, 0)]))
	var c := Vector2(x + 38.0, y)
	draw_arc(c, 33.0, 0.0, TAU, 48, Color(Ui.PARCHMENT, 0.28 * _alpha), 3.0, true)
	if _hold > 0.0 and _shown > 0.005:
		draw_arc(c, 33.0, -PI * 0.5, -PI * 0.5 + TAU * _shown, 48, Color(Ui.AMBER_LIGHT, _alpha), 6.0, true)
	if _done > 0.0:
		draw_arc(c, 33.0 + (1.0 - _done) * 26.0, 0.0, TAU, 48, Color(Ui.AMBER_LIGHT, _done), 4.0, true)
	var t := Ui.icon(_icon)
	if t != null:
		draw_texture_rect(t, Rect2(c - Vector2(20, 20), Vector2(40, 40)), false, Color(Ui.AMBER_LIGHT, _alpha))
	var at := Vector2(x + 94.0, y + fs * 0.36)
	draw_text(f, at, caption, fs, Color(Ui.PARCHMENT, _alpha))
	if hint != "":
		var r := Rect2(at.x + text_width + 22.0, y - 21.0, hint_width - 18.0, 42.0)
		draw_rect(r, Color(Ui.PARCHMENT, 0.92 * _alpha))
		draw_string(f, Vector2(r.position.x, y + 9.0), hint, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 25, Color(Ui.INK, _alpha))
