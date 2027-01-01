## Level number inside a shield with the experience of the current level as a ring around it.
class_name UiLevelBadge
extends Control

@export var diameter: float = 84.0

var level: int = 1:
	set(value):
		level = value
		queue_redraw()
## 0..1, animated by set_progress.
var progress: float = 0.0:
	set(value):
		progress = value
		queue_redraw()

var _tween: Tween


static func make(p_diameter: float) -> UiLevelBadge:
	var b := UiLevelBadge.new()
	b.diameter = p_diameter
	return b


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _get_minimum_size() -> Vector2:
	return Vector2(diameter, diameter)


func set_progress(ratio: float, animated: bool = true) -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
	if not animated or not is_inside_tree():
		progress = ratio
		return
	_tween = create_tween()
	_tween.tween_property(self, "progress", ratio, 0.5).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _draw() -> void:
	var c := size * 0.5
	var r := diameter * 0.5
	draw_circle(c, r - 1.0, Color(Ui.INK, 0.72), true, -1.0, true)
	var w := maxf(diameter * 0.055, 3.0)
	UiKitDraw.ring(self, c, r - w * 0.5 - 1.0, w, 0.0, TAU, Color(Ui.PARCHMENT, 0.16))
	UiKitDraw.ring(self, c, r - w * 0.5 - 1.0, w, -PI * 0.5, -PI * 0.5 + TAU * clampf(progress, 0.0, 1.0), Ui.AMBER)
	# Six short notches turn the ring into an instrument dial.
	for i in 6:
		var a := -PI * 0.5 + TAU * i / 6.0
		var d := Vector2(cos(a), sin(a))
		draw_line(c + d * (r - w * 2.1), c + d * (r - w * 2.9), Color(Ui.PARCHMENT, 0.35), 2.0, true)
	var f := Ui.font(&"number")
	var s := int(diameter * (0.50 if level < 100 else 0.40))
	draw_string(f, Vector2(0, c.y + s * 0.33), str(level), HORIZONTAL_ALIGNMENT_CENTER, size.x, s, Ui.PARCHMENT)
