## Describes one hit. Created by whoever deals damage, passed to target.apply_damage(info).
class_name DamageInfo
extends RefCounted

enum Kind { BULLET, TRANQUILIZER, BITE, CHARGE, TAIL, CLAW, STOMP, FALL, DROWN, ENVIRONMENT }

var amount: float = 0.0
var kind: Kind = Kind.BULLET
var position: Vector3 = Vector3.ZERO
var normal: Vector3 = Vector3.UP
## Direction the projectile or blow travels (normalised).
var direction: Vector3 = Vector3.FORWARD
var distance: float = 0.0
## Node responsible for the hit: player, dinosaur or NPC. May be null or freed later; check is_instance_valid.
var source: Node = null
var weapon: WeaponData = null
var zone: StringName = &"body"
var penetration: float = 0.0
var tranq_power: float = 0.0
## Knock-back impulse in m/s.
var impulse: float = 0.0


static func make(p_amount: float, p_kind: Kind, p_source: Node, p_position: Vector3, p_direction: Vector3) -> DamageInfo:
	var info := DamageInfo.new()
	info.amount = p_amount
	info.kind = p_kind
	info.source = p_source
	info.position = p_position
	info.direction = p_direction.normalized() if p_direction.length_squared() > 0.0001 else Vector3.FORWARD
	info.normal = -info.direction
	return info


func is_from_player() -> bool:
	return is_instance_valid(source) and source.is_in_group(&"player")
