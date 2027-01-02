## One characteristic of a weapon or an animal: icon, name, value and a segmented gauge. When a reference value is set the
## gauge shows the difference, teal for better and red for worse.
class_name UiStatBar
extends Control

@export var title: String = ""
@export var icon_name: StringName = &""
@export var segments: int = 24

## Gauge positions 0..1. reference < 0 means "nothing to compare with".
var ratio: float = 0.0
var reference: float = -1.0
var value_text: String = ""

var _shown: float = 0.0:
	set(v):
		_shown = v
		queue_redraw()
var _tween: Tween


static func make(p_title: String, p_icon: StringName) -> UiStatBar:
	var b := UiStatBar.new()
	b.title = p_title
	b.icon_name = p_icon
	return b


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(300, 58)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL


func set_stat(p_ratio: float, p_text: String, p_reference: float = -1.0, delay: float = 0.0) -> void:
	ratio = clampf(p_ratio, 0.0, 1.0)
	reference = p_reference
	value_text = p_text
	if _tween != null and _tween.is_valid():
		_tween.kill()
	if not is_inside_tree():
		_shown = ratio
		return
	_tween = create_tween()
	_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	if delay > 0.0:
		_tween.tween_interval(delay)
	_tween.tween_property(self, "_shown", ratio, 0.45).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	queue_redraw()


func _draw() -> void:
	var caption := Ui.font(&"label")
	var x := 0.0
	if icon_name != &"":
		draw_texture_rect(Ui.icon(icon_name), Rect2(0, 0, 30, 30), false, Ui.PARCHMENT_DIM)
		x = 42.0
	draw_string(caption, Vector2(x, 24), tr(title).to_upper(), HORIZONTAL_ALIGNMENT_LEFT, size.x - x - 120.0, 23, Ui.PARCHMENT_DIM)
	var better := reference >= 0.0 and ratio > reference + 0.004
	var worse := reference >= 0.0 and ratio < reference - 0.004
	var value_color := Ui.TEAL_LIGHT if better else (Ui.RED_LIGHT if worse else Ui.PARCHMENT)
	draw_string(Ui.font(&"number"), Vector2(0, 26), value_text, HORIZONTAL_ALIGNMENT_RIGHT, size.x, 31, value_color)
	var y := 38.0
	var h := 12.0
	var gap := 3.0
	var step := (size.x + gap) / segments
	var base := minf(_shown, reference) if reference >= 0.0 else _shown
	var slant := 2.0
	for i in segments:
		var at := float(i) / segments
		var fill := clampf((_shown - at) * segments, 0.0, 1.0)
		var color := Color(Ui.PARCHMENT, 0.11)
		if fill > 0.5:
			color = Ui.PARCHMENT
			if better and at >= base - 0.001:
				color = Ui.TEAL
		elif worse and at < reference - 0.5 / segments:
			color = Color(Ui.RED, 0.62)
		var px := i * step
		draw_colored_polygon(PackedVector2Array([Vector2(px + slant, y), Vector2(px + step - gap + slant, y), Vector2(px + step - gap, y + h), Vector2(px, y + h)]), color)
