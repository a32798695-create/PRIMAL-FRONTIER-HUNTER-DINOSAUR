## Puts a weapon scene into the hands of a person. The bone "weapon" carries the weapon's GripR marker, so every weapon fits.
class_name HandGun
extends BoneAttachment3D

var weapon: Node3D
var muzzle: Node3D


static func give(person: Node3D, scene: PackedScene) -> HandGun:
	var skeleton := person.get_node("Rig/Skeleton3D") as Skeleton3D
	var gun := HandGun.new()
	gun.name = "HandGun"
	gun.bone_name = "weapon"
	skeleton.add_child(gun)
	gun.weapon = scene.instantiate() as Node3D
	gun.add_child(gun.weapon)
	gun.weapon.transform = (gun.weapon.get_node("GripR") as Node3D).transform.affine_inverse()
	gun.muzzle = gun.weapon.get_node("Muzzle") as Node3D
	return gun
