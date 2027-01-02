## Darts that stay in what they hit for a while: in the animal (they move with the bone) or in the ground.
class_name StuckDarts
extends Node

const MAX_DARTS := 12

var _darts: Array[MeshInstance3D] = []


## box may be null: then the dart stays where it is in the world.
func stick(box: Node3D, at: Vector3, direction: Vector3) -> void:
	var mesh := WeaponProps.mesh(&"Dart")
	if mesh == null:
		return
	var alive: Array[MeshInstance3D] = []
	for i in _darts.size():
		if is_instance_valid(_darts[i]):
			alive.append(_darts[i])
	_darts = alive
	var m: MeshInstance3D
	if _darts.size() >= MAX_DARTS:
		m = _darts.pop_front()
		m.get_parent().remove_child(m)
	else:
		m = MeshInstance3D.new()
		m.mesh = mesh
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.visibility_range_end = 90.0
	_darts.append(m)
	var parent: Node = box if box != null else self
	parent.add_child(m)
	m.top_level = box == null
	var up := Vector3.UP if absf(direction.y) < 0.98 else Vector3.RIGHT
	# the tail stays visible: only the needle disappears in the hide
	m.global_transform = Transform3D(Basis.looking_at(direction, up), at - direction * 0.022)
