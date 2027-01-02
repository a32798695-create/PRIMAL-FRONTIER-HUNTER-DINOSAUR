## Whoever decides for a Dinosaur. Wild animals have an AiBrain, the player's animal a PlayerBrain.
class_name DinoBrain
extends RefCounted

var body: Dinosaur


func setup(p_body: Dinosaur) -> void:
	body = p_body


## Called every frame; fills body.intent.
func think(_delta: float) -> void:
	pass


func on_damaged(_info: DamageInfo) -> void:
	pass


func on_noise(_position: Vector3, _radius: float, _source: Node, _kind: StringName) -> void:
	pass


## The body could not do what it was told for a while (stun, panic...).
func on_afflicted(_id: StringName, _source: Node3D) -> void:
	pass


func on_downed() -> void:
	pass


func on_woken() -> void:
	pass


func state_name() -> StringName:
	return &"idle"


## 0 calm, 1 curious, 2 alarmed, 3 attacking or fleeing.
func alert_level() -> int:
	return 0
