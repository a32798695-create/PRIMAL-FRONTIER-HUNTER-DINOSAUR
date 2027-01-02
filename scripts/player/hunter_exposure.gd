## How visible the hunter is: stance, pace, cover, light, flashlight, a fresh muzzle flash.
## `factor` is what animals multiply their sight with (see Hunter.get_visibility_factor), `exposure` is the HUD meter.
class_name HunterExposure
extends Node

const INTERVAL := 0.2
const FLASH_SECONDS := 2.5

## 0 hidden .. 1.5 very visible. Contains stance, pace, cover and own light, but not daylight or weather: animals apply those themselves.
var factor: float = 0.8
## 0 .. 1 including daylight, smoothed.
var exposure: float = 0.8

var _motor: HunterMotor
var _flash: float = 0.0
var _wait: float = 0.0
var _sent: float = -1.0


func setup(motor: HunterMotor) -> void:
	_motor = motor
	Events.weapon_fired.connect(_on_weapon_fired)


func tick(delta: float, flashlight_on: bool) -> void:
	_flash = maxf(_flash - delta / FLASH_SECONDS, 0.0)
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = INTERVAL
	var p := (get_parent() as Node3D).global_position
	var stance := 0.55 if _motor.crouched else 1.0
	if _motor.swimming:
		stance = 0.4
	var pace := lerpf(0.72, 1.25, clampf(_motor.ground_speed / HunterMotor.SPRINT_SPEED, 0.0, 1.0))
	# foliage hides a crouched hunter much better than a standing one
	var cover := clampf(WorldInfo.cover(p.x, p.z), 0.0, 1.0)
	var hidden := cover * (0.88 if _motor.crouched else 0.5)
	factor = clampf(stance * pace * (1.0 - hidden) + _flash * 0.35, 0.03, 1.5)
	var light := lerpf(1.0, 0.45, Climate.night_factor()) * lerpf(1.0, 0.7, Climate.fog)
	if flashlight_on:
		factor = clampf(factor + 0.25, 0.0, 1.5)
		light = maxf(light, 0.9)
	exposure = lerpf(exposure, clampf(factor * light, 0.0, 1.0), 0.45)
	if absf(exposure - _sent) > 0.02:
		_sent = exposure
		Events.player_exposure_changed.emit(exposure)


func _on_weapon_fired(data: WeaponData, _origin: Vector3) -> void:
	if not data.is_tranquilizer():
		_flash = 1.0
