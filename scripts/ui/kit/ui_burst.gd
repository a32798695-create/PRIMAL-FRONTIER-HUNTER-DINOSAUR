## Burst of light, ring and sparks behind a short line of text. Played over a showcase when something was bought or
## unlocked. Frees nothing and blocks no input.
class_name UiBurst
extends Control

const SPARKS := 42

var _t: float = 1.0
var _text: String = ""
var _seeds: PackedVector4Array = []
var _spark: Texture2D
var _duration: float = 1.9


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_spark = load("res://assets/ui/textures/mote.png")
	set_process(false)
	hide()


func play(text: String, duration: float = 1.9) -> void:
	_text = text
	_duration = duration
	_t = 0.0
	_seeds.clear()
	for i in SPARKS:
		_seeds.append(Vector4(randf() * TAU, randf_range(0.35, 1.0), randf_range(0.4, 1.0), randf()))
	show()
	set_process(true)


func _process(delta: float) -> void:
	_t += delta / _duration
	if _t >= 1.0:
		hide()
		set_process(false)
	queue_redraw()


func _draw() -> void:
	var c := size * 0.5
	var reach := size.length() * 0.42
	var fast := 1.0 - pow(1.0 - minf(_t * 1.8, 1.0), 3.0)
	var fade := 1.0 - smoothstep(0.35, 1.0, _t)
	# Flash.
	var flash := maxf(1.0 - _t * 5.0, 0.0)
	draw_texture_rect(_spark, Rect2(c - Vector2.ONE * reach * 1.3, Vector2.ONE * reach * 2.6), false, Color(Ui.AMBER_LIGHT, 0.85 * flash + 0.28 * fade))
	# Rays.
	for i in 18:
		var a := i * TAU / 18.0 + _t * 0.25
		var half := 0.045 + 0.03 * sin(i * 2.4)
		var near := c + Vector2.from_angle(a) * reach * 0.12
		var far := reach * (0.55 + 0.45 * sin(i * 5.1 + 1.0)) * fast
		draw_polygon(PackedVector2Array([near, c + Vector2.from_angle(a - half) * far, c + Vector2.from_angle(a + half) * far]),
				PackedColorArray([Color(Ui.AMBER_LIGHT, 0.34 * fade), Color(Ui.AMBER, 0.0), Color(Ui.AMBER, 0.0)]))
	# Ring.
	var ring := reach * (0.15 + 0.75 * fast)
	draw_arc(c, ring, 0.0, TAU, 96, Color(Ui.AMBER_LIGHT, 0.5 * (1.0 - fast) + 0.08 * fade), lerpf(14.0, 1.5, fast), true)
	# Sparks fly out and sink.
	for s in _seeds:
		var d := reach * s.y * (1.0 - pow(1.0 - minf(_t * 1.35, 1.0), 2.4))
		var p := c + Vector2.from_angle(s.x) * d + Vector2(0, _t * _t * 190.0 * s.z)
		var w := lerpf(6.0, 20.0, s.w) * (1.0 - _t * 0.6)
		draw_texture_rect(_spark, Rect2(p - Vector2.ONE * w * 0.5, Vector2.ONE * w), false, Color(Ui.AMBER_LIGHT, fade * (0.6 + 0.4 * sin(_t * 40.0 + s.x * 9.0))))
	if _text == "":
		return
	var f := Ui.font(&"display")
	var caption := tr(_text).to_upper()
	var grow := lerpf(1.55, 1.0, 1.0 - pow(1.0 - minf(_t * 6.0, 1.0), 3.0))
	var alpha := minf(_t * 9.0, 1.0) * (1.0 - smoothstep(0.72, 0.98, _t))
	var fs := Ui.fit(f, caption, 92, size.x - 60.0)
	draw_set_transform(c, 0.0, Vector2(grow, grow))
	draw_string_outline(f, Vector2(-size.x * 0.5, fs * 0.335), caption, HORIZONTAL_ALIGNMENT_CENTER, size.x, fs, 18, Color(Ui.INK, 0.75 * alpha))
	draw_string(f, Vector2(-size.x * 0.5, fs * 0.335), caption, HORIZONTAL_ALIGNMENT_CENTER, size.x, fs, Color(Ui.AMBER_LIGHT, alpha))
	draw_set_transform(Vector2.ZERO)
