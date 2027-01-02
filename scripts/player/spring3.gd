## Damped spring for one Vector3, used for recoil, sway and landing. Integrated in small steps, so it behaves the same at 30 and 144 fps.
class_name Spring3
extends RefCounted

const STEP := 1.0 / 240.0

var value := Vector3.ZERO
var velocity := Vector3.ZERO
var target := Vector3.ZERO
## Oscillations per second and damping ratio (1 = no overshoot).
var frequency: float = 6.0
var damping: float = 0.7


func _init(p_frequency: float = 6.0, p_damping: float = 0.7) -> void:
	frequency = p_frequency
	damping = p_damping


func kick(impulse: Vector3) -> void:
	velocity += impulse


func reset(to: Vector3 = Vector3.ZERO) -> void:
	value = to
	target = to
	velocity = Vector3.ZERO


func update(delta: float) -> Vector3:
	var w := TAU * frequency
	var left := minf(delta, 0.1)
	while left > 0.0:
		var h := minf(left, STEP)
		velocity += ((target - value) * w * w - velocity * 2.0 * damping * w) * h
		value += velocity * h
		left -= h
	return value
