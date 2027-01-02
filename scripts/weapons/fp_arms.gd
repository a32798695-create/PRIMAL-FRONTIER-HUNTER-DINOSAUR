## The hunter's arms in first person. Hands follow two HandTargets; when the weapon changes they glide to the new ones.
class_name FpArms
extends Node3D

const SCENE := "res://assets/models/humans/fp_arms.tscn"
const GLIDE := 9.0

var solver: ArmSolver

var _rig: Node3D
## What the solver follows: copies of the weapon's targets, blended after a change.
var _right := HandTarget.new()
var _left := HandTarget.new()
var _source_right: HandTarget
var _source_left: HandTarget
var _materials: Array[BaseMaterial3D] = []
var _fov: float = 0.0


func setup(view_fov: float) -> void:
	_rig = (load(SCENE) as PackedScene).instantiate() as Node3D
	add_child(_rig)
	add_child(_right)
	add_child(_left)
	var sk := _rig.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	var anim := _rig.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	anim.active = false
	solver = ArmSolver.new()
	sk.add_child(solver)
	sk.move_child(solver, 0)
	solver.setup(anim)
	solver.set_targets(_right, _left)
	for n: Node in _rig.find_children("*", "MeshInstance3D", true, false):
		_materials.append_array(WeaponModel.apply_view_material(n as MeshInstance3D, view_fov))
	_fov = view_fov


func set_view_fov(fov: float) -> void:
	if absf(fov - _fov) < 0.05:
		return
	_fov = fov
	for m in _materials:
		m.fov_override = fov


func follow(right: HandTarget, left: HandTarget) -> void:
	_source_right = right
	_source_left = left


## Call after the weapon has been moved in this frame.
func update(_delta: float) -> void:
	_copy(_source_right, _right)
	_copy(_source_left, _left)


func _copy(from: HandTarget, to: HandTarget) -> void:
	if not is_instance_valid(from):
		return
	to.global_transform = from.global_transform
	to.pose = from.pose
	to.spread = from.spread
	to.squeeze = from.squeeze
