## Coin purse: the amount runs up or down to its new value and the difference floats away.
class_name UiCoins
extends Control

@export var font_size: int = 48
@export var show_delta: bool = true

var _shown: float = 0.0:
	set(v):
		_shown = v
		update_minimum_size()
		queue_redraw()
var _pulse: float = 0.0:
	set(v):
		_pulse = v
		queue_redraw()
var _delta_text: String = ""
var _delta_gain: bool = true
var _delta_t: float = 1.0:
	set(v):
		_delta_t = v
		queue_redraw()
var _tween: Tween


static func make(p_font_size: int = 48) -> UiCoins:
	var c := UiCoins.new()
	c.font_size = p_font_size
	return c


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_shown = Profile.coins
	Events.coins_changed.connect(_on_coins)
	Events.profile_loaded.connect(func() -> void: _shown = Profile.coins)


func _get_minimum_size() -> Vector2:
	var w := Ui.font(&"number").get_string_size(Ui.number(roundi(_shown)), HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	return Vector2(font_size * 1.18 + 12.0 + w, font_size * 1.2)


func _on_coins(total: int, delta: int, _reason: StringName) -> void:
	if delta == 0:
		_shown = total
		return
	if _tween != null and _tween.is_valid():
		_tween.kill()
	_delta_text = Ui.signed(delta)
	_delta_gain = delta >= 0
	_delta_t = 0.0
	_pulse = 1.0
	_tween = create_tween().set_parallel()
	_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_tween.tween_property(self, "_shown", float(total), clampf(absf(delta) / 900.0, 0.35, 1.1)).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.tween_property(self, "_pulse", 0.0, 0.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_tween.tween_property(self, "_delta_t", 1.0, 2.2)


func _draw() -> void:
	var s := font_size * 1.18
	var y := size.y * 0.5
	var grow := 1.0 + _pulse * 0.16
	draw_texture_rect(Ui.icon(&"coin"), Rect2(Vector2(s * 0.5, y) - Vector2.ONE * s * 0.5 * grow, Vector2.ONE * s * grow), false, Ui.AMBER.lerp(Ui.AMBER_LIGHT, _pulse))
	var f := Ui.font(&"number")
	draw_string(f, Vector2(s + 12.0, y + font_size * 0.33), Ui.number(roundi(_shown)), HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, Ui.PARCHMENT.lerp(Ui.AMBER_LIGHT, _pulse))
	if show_delta and _delta_t < 1.0 and _delta_text != "":
		var alpha := clampf(_delta_t * 8.0, 0.0, 1.0) * clampf((1.0 - _delta_t) * 3.0, 0.0, 1.0)
		var color := Ui.AMBER_LIGHT if _delta_gain else Ui.RED_LIGHT
		draw_string(f, Vector2(s + 12.0, size.y + font_size * 0.62 - _delta_t * 8.0), _delta_text, HORIZONTAL_ALIGNMENT_LEFT, -1, int(font_size * 0.68), Color(color, alpha))
