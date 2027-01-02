## Flat test field with things to climb, bump into and swim through. Built in code so that tests know every number.
class_name CourseWorld
extends FlatWorld

const WATER_Y := 0.0
const POOL := Rect2(20, -10, 20, 20)
## The pool floor slopes from the edge down to this depth.
const POOL_DEPTH := 3.0


func _ready() -> void:
	super()
	# low step, high ledge, ramps
	_block(Vector3(0, 0.15, -6), Vector3(3, 0.3, 2))
	_block(Vector3(6, 0.45, -6), Vector3(3, 0.9, 2))
	_ramp(Vector3(-8, 0, -8), 30.0)
	_ramp(Vector3(-14, 0, -8), 58.0)
	var wood := _block(Vector3(0, 0.05, 12), Vector3(6, 0.1, 6))
	wood.set_meta(&"surface", &"wood")
	# a low roof to crouch under
	_block(Vector3(-4, 1.75, 12), Vector3(3, 0.5, 3))


func height(x: float, z: float) -> float:
	if POOL.has_point(Vector2(x, z)):
		return -clampf((x - POOL.position.x) / 8.0, 0.0, 1.0) * POOL_DEPTH
	return 0.0


func water_height(x: float, z: float) -> float:
	return WATER_Y - 0.05 if POOL.has_point(Vector2(x, z)) else -INF


func _block(center: Vector3, size: Vector3, turn := Vector3.ZERO) -> StaticBody3D:
	var b := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	cs.shape = box
	b.add_child(cs)
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	b.add_child(mi)
	add_child(b)
	b.position = center
	b.rotation_degrees = turn
	return b


func _ramp(foot: Vector3, angle: float) -> void:
	# a slab whose upper face starts at the foot point and rises towards -Z
	var length := 8.0
	var a := deg_to_rad(angle)
	var up := Vector3(0, cos(a), sin(a))
	var along := Vector3(0, sin(a), -cos(a))
	_block(foot + along * length * 0.5 - up * 0.25, Vector3(4, 0.5, length), Vector3(angle, 0, 0))
