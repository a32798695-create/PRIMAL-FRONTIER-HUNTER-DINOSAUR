## Damage-receiving volume on physics layer "hitbox" (4). Weapon rays and melee sweeps look for it.
## Put it under a BoneAttachment3D and set zone; damage goes to actor.apply_damage(info).
class_name Hitbox
extends Area3D

@export var zone: StringName = &"body"
@export var actor: Node


func _ready() -> void:
	collision_layer = 1 << 3
	collision_mask = 0
	monitoring = false
	monitorable = true
	if actor == null:
		actor = _find_actor()


func receive(info: DamageInfo) -> void:
	info.zone = zone
	if is_instance_valid(actor) and actor.has_method(&"apply_damage"):
		actor.call(&"apply_damage", info)


func _find_actor() -> Node:
	var n := get_parent()
	while n != null:
		if n.has_method(&"apply_damage"):
			return n
		n = n.get_parent()
	return null
