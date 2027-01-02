## Turns steps of the motor into sound and into noise that animals can hear.
class_name HunterFootsteps
extends Node

## How far a step carries compared with short grass.
const LOUDNESS := {
	&"grass": 0.85, &"leaves": 1.45, &"dirt": 0.9, &"mud": 1.0, &"sand": 0.6, &"gravel": 1.5, &"rock": 0.95, &"water": 1.7, &"wood": 1.25,
}
const WALK_RADIUS := 13.0
const SPRINT_RADIUS := 32.0
const CROUCH_RADIUS := 4.0

## Length of the boot print in metres.
const BOOT := 0.31

var _body: Node3D
var _motor: HunterMotor


func setup(body: Node3D, motor: HunterMotor) -> void:
	_body = body
	_motor = motor
	motor.stepped.connect(_on_stepped)
	motor.landed.connect(_on_landed)
	motor.jumped.connect(_on_jumped)
	motor.swimming_changed.connect(_on_swimming_changed)


## Metres at which a step on this surface is heard right now.
func step_radius(surface: StringName, speed: float) -> float:
	var r := CROUCH_RADIUS if _motor.crouched else lerpf(WALK_RADIUS, SPRINT_RADIUS,
			clampf((speed - HunterMotor.WALK_SPEED) / (HunterMotor.SPRINT_SPEED - HunterMotor.WALK_SPEED), 0.0, 1.0))
	r *= clampf(speed / (HunterMotor.CROUCH_SPEED if _motor.crouched else HunterMotor.WALK_SPEED), 0.45, 1.1)
	# rain covers small sounds
	return r * float(LOUDNESS.get(surface, 1.0)) * (1.0 - 0.55 * Climate.rain)


func _on_stepped(left: bool, surface: StringName, speed: float) -> void:
	if _motor.swimming:
		Audio.play_2d(&"player.swim", -6.0, randf_range(0.92, 1.08))
		_noise(12.0)
		return
	var volume := -14.0 if _motor.crouched else lerpf(-8.0, 0.0, clampf(speed / HunterMotor.SPRINT_SPEED, 0.0, 1.0))
	Audio.play_2d(StringName("player.step." + surface), volume, randf_range(0.94, 1.07))
	_noise(step_radius(surface, speed))
	Events.footprint_made.emit(_body.global_position + _body.global_basis.x * (-0.11 if left else 0.11), _body.global_rotation.y, &"human", BOOT, _body)


func _on_landed(fall_speed: float) -> void:
	if fall_speed < 2.5:
		return
	Audio.play_2d(&"player.land", clampf(-10.0 + fall_speed, -8.0, 2.0), randf_range(0.95, 1.05))
	_noise(clampf(fall_speed * 3.0, 8.0, 45.0))


func _on_jumped() -> void:
	Audio.play_2d(&"player.jump", -4.0, randf_range(0.96, 1.05))


func _on_swimming_changed(swimming: bool) -> void:
	if swimming:
		Fx.spawn(&"env_splash_small", _body.global_position + Vector3.UP * _motor.submersion)
		Audio.play_2d(&"player.step.water", 2.0, 0.8)


func _noise(radius: float) -> void:
	Events.noise_emitted.emit(_body.global_position, radius, _body, &"footstep")
