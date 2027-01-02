## Stand-in of a person for the tests of the animals: takes damage and effects and can walk a simple path.
extends CharacterBody3D

enum Walk { STAND, AWAY, CIRCLE }

var health := 9000.0
var hits := 0
var taken := 0.0
var first := -1.0
var clock := 0.0
var effects: Array[StringName] = []
var walk := Walk.STAND
var pace := 0.0
var around: Node3D


func _init() -> void:
	add_to_group(&"npcs")


func _process(delta: float) -> void:
	clock += delta
	if walk == Walk.STAND or not is_instance_valid(around):
		velocity = Vector3.ZERO
		return
	var to := global_position - around.global_position
	to.y = 0.0
	var dir := to.normalized()
	if walk == Walk.CIRCLE:
		dir = (dir.cross(Vector3.UP) + dir * clampf((3.0 - to.length()) * 0.4, -0.6, 0.6)).normalized()
	velocity = dir * pace
	global_position += velocity * delta


func apply_damage(info: DamageInfo) -> void:
	health -= info.amount
	taken += info.amount
	hits += 1
	if first < 0.0:
		first = clock


func apply_status(id: StringName, _seconds: float, _strength: float, _source: Node) -> void:
	effects.append(id)


func is_alive() -> bool:
	return health > 0.0


func get_faction() -> StringName:
	return &"human"


func get_visibility_factor() -> float:
	return 1.0


func get_body_radius() -> float:
	return 0.35
