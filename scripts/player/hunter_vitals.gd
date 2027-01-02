## Health, stamina and breath of the hunter.
class_name HunterVitals
extends Node

signal died(cause: StringName)
signal hurt(info: DamageInfo)

const MAX_HEALTH := 100.0
const REGEN_PER_S := 4.0
const REGEN_DELAY := 7.0
const LOW_HEALTH := 30.0

const MAX_STAMINA := 100.0
const SPRINT_COST := 9.0
const SWIM_SPRINT_COST := 7.0
const JUMP_COST := 8.0
const BREATH_COST := 12.0
const STAMINA_REGEN := 14.0
const STAMINA_DELAY := 1.2
## After running dry the hunter has to catch breath up to this value before sprinting again.
const SECOND_WIND := 25.0
const FALL_DAMAGE_PER_MS := 9.0

var health: float = MAX_HEALTH
var stamina: float = MAX_STAMINA
var exhausted: bool = false
var holding_breath: bool = false
var alive: bool = true
## Set by tests and by the respawn: no damage is taken while it runs.
var protected_for: float = 0.0

var _since_hurt: float = 99.0
var _since_effort: float = 99.0
var _sent_stamina: float = -1.0
var _sent_health: float = -1.0
var _heart_in: float = 0.0
var _breath_in: float = 0.0


func can_sprint() -> bool:
	return alive and not exhausted and stamina > 0.0


func jump_effort() -> void:
	_spend(JUMP_COST)


## Called every physics tick.
func tick(delta: float, sprinting: bool, swimming: bool) -> void:
	protected_for = maxf(protected_for - delta, 0.0)
	_since_hurt += delta
	_since_effort += delta
	if not alive:
		return
	if sprinting:
		_spend((SWIM_SPRINT_COST if swimming else SPRINT_COST) * delta)
	if holding_breath:
		_spend(BREATH_COST * delta)
		if stamina <= 0.0:
			holding_breath = false
	if _since_effort > STAMINA_DELAY and stamina < MAX_STAMINA:
		stamina = minf(stamina + STAMINA_REGEN * (0.5 if swimming else 1.0) * delta, MAX_STAMINA)
	if exhausted and stamina >= SECOND_WIND:
		exhausted = false
	if _since_hurt > REGEN_DELAY and health < MAX_HEALTH:
		health = minf(health + REGEN_PER_S * delta, MAX_HEALTH)
	_publish()
	_body_sounds(delta)


func apply(info: DamageInfo) -> void:
	if not alive or protected_for > 0.0 or info.amount <= 0.0:
		return
	_since_hurt = 0.0
	health = maxf(health - info.amount, 0.0)
	Events.player_damaged.emit(info.amount, _towards_source(info))
	Audio.play_2d(&"player.hurt", 0.0, randf_range(0.95, 1.06))
	hurt.emit(info)
	_publish()
	if health <= 0.0:
		alive = false
		holding_breath = false
		died.emit(_cause(info))


func fall(speed: float) -> void:
	var over := speed - HunterMotor.SAFE_FALL_SPEED
	if over > 0.0:
		var info := DamageInfo.make(over * FALL_DAMAGE_PER_MS, DamageInfo.Kind.FALL, null, Vector3.ZERO, Vector3.DOWN)
		apply(info)


func restore() -> void:
	alive = true
	exhausted = false
	health = MAX_HEALTH
	stamina = MAX_STAMINA
	_since_hurt = 99.0
	_sent_health = -1.0
	_publish()


## 0 rested .. 1 out of breath; the camera and the aim use it.
func fatigue() -> float:
	return clampf(1.0 - stamina / 60.0, 0.0, 1.0)


func _spend(amount: float) -> void:
	_since_effort = 0.0
	stamina = maxf(stamina - amount, 0.0)
	if stamina <= 0.0:
		exhausted = true


func _publish() -> void:
	if absf(stamina - _sent_stamina) > 0.4 or (stamina != _sent_stamina and (stamina == MAX_STAMINA or stamina == 0.0)):
		_sent_stamina = stamina
		Events.player_stamina_changed.emit(stamina, MAX_STAMINA)
	if absf(health - _sent_health) > 0.4 or (health != _sent_health and (health == MAX_HEALTH or health == 0.0)):
		_sent_health = health
		Events.player_health_changed.emit(health, MAX_HEALTH)


func _body_sounds(delta: float) -> void:
	_heart_in -= delta
	if health < LOW_HEALTH and _heart_in <= 0.0:
		_heart_in = lerpf(0.55, 1.0, health / LOW_HEALTH)
		Audio.play_2d(&"player.heartbeat", lerpf(0.0, -10.0, health / LOW_HEALTH))
	_breath_in -= delta
	if stamina < 35.0 and not holding_breath and _breath_in <= 0.0:
		_breath_in = lerpf(0.9, 1.5, stamina / 35.0)
		Audio.play_2d(&"player.breath_run", lerpf(-2.0, -12.0, stamina / 35.0), randf_range(0.96, 1.05))


func _towards_source(info: DamageInfo) -> Vector3:
	if is_instance_valid(info.source) and info.source is Node3D and get_parent() is Node3D:
		var d := (info.source as Node3D).global_position - (get_parent() as Node3D).global_position
		if d.length_squared() > 0.01:
			return d.normalized()
	return -info.direction


func _cause(info: DamageInfo) -> StringName:
	match info.kind:
		DamageInfo.Kind.FALL:
			return &"fall"
		DamageInfo.Kind.DROWN:
			return &"drown"
		DamageInfo.Kind.BULLET, DamageInfo.Kind.TRANQUILIZER:
			return &"hunter"
	return &"dinosaur"
