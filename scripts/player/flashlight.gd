## Hand lamp on the hunter's shoulder strap: warm core, soft rim, follows the view with a little lag.
class_name Flashlight
extends SpotLight3D

var on: bool = false

var _energy: float = 0.0
var _full: float = 0.0
var _lag := Vector2.ZERO


func _ready() -> void:
	_full = light_energy
	light_energy = 0.0
	visible = false


func toggle() -> void:
	set_on(not on)


func set_on(value: bool) -> void:
	if value == on:
		return
	on = value
	Audio.play_2d(&"player.flashlight", -4.0, 1.0 if on else 0.92)


func update(delta: float, look_delta: Vector2) -> void:
	_energy = lerpf(_energy, _full if on else 0.0, 1.0 - exp(-(18.0 if on else 24.0) * delta))
	light_energy = _energy
	visible = _energy > 0.01
	if not visible:
		return
	_lag = (_lag + Vector2(look_delta.y, look_delta.x) * 0.6).limit_length(7.0) * exp(-7.0 * delta)
	rotation_degrees = Vector3(-_lag.x - 1.5, _lag.y + 1.0, 0.0)
