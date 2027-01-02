## Tool or crate in the hands of a person. Single-handed things follow the grip bone; long tools are aligned with the other hand,
## and a crate floats between both hands.
class_name HandProp
extends Node3D

const SCENE := "res://assets/models/humans/camp_tools.glb"
const MATERIAL := "res://assets/materials/humans/camp_tools.tres"
## Activity -> [object in the scene, how it is held]. &"fist": one hand, &"both": the handle runs through both hands, &"between": carried.
const TOOLS: Dictionary = {
	&"hammer": [&"Hammer", &"fist"], &"saw": [&"Saw", &"fist"], &"dig": [&"Shovel", &"both"], &"chop": [&"Axe", &"both"],
	&"crate": [&"Crate", &"between"],
}

## Centre of a gripped bar in the space of a hand bone.
const GRIP_IN_HAND := Vector3(0.0, 0.088, -0.034)

static var _meshes: Dictionary = {}

var _skeleton: Skeleton3D
var _shown: MeshInstance3D
var _how: StringName = &""
var _right: int = -1
var _left: int = -1


static func attach(skeleton: Skeleton3D) -> HandProp:
	var p := HandProp.new()
	p.name = "HandProp"
	p._skeleton = skeleton
	p._right = skeleton.find_bone("weapon")
	p._left = skeleton.find_bone("hand.L")
	skeleton.add_child(p)
	skeleton.skeleton_updated.connect(p._follow)
	return p


## &"" puts everything away.
func show_for(activity: StringName) -> void:
	var tool_info: Array = TOOLS.get(activity, [])
	if tool_info.is_empty():
		if _shown != null:
			_shown.visible = false
		_how = &""
		return
	if _shown == null:
		_shown = MeshInstance3D.new()
		_shown.material_override = load(MATERIAL)
		add_child(_shown)
	_shown.mesh = _mesh(tool_info[0])
	_shown.visible = _shown.mesh != null
	_how = tool_info[1]
	_follow()


func _follow() -> void:
	if _how == &"" or _shown == null or not _shown.visible:
		return
	var right := _skeleton.get_bone_global_pose(_right)
	match _how:
		&"fist":
			transform = right
		&"both":
			var left := _skeleton.get_bone_global_pose(_left)
			var low := left * GRIP_IN_HAND
			var along := low - right.origin
			if along.length() < 0.05:
				return
			var y := along.normalized()
			var x := right.basis.x - y * right.basis.x.dot(y)
			x = x.normalized() if x.length() > 0.01 else y.cross(Vector3.UP).normalized()
			transform = Transform3D(Basis(x, y, x.cross(y)), right.origin)
		&"between":
			var l := _skeleton.get_bone_global_pose(_left)
			var middle := (l * GRIP_IN_HAND + right.origin) * 0.5
			var side := (l * GRIP_IN_HAND - right.origin).normalized()
			var up := (Vector3.UP - side * side.y).normalized()
			transform = Transform3D(Basis(-side, up, (-side).cross(up)), middle + up * 0.10 + Vector3(0, 0, -0.03))


static func _mesh(id: StringName) -> Mesh:
	if _meshes.is_empty() and ResourceLoader.exists(SCENE):
		var root := (load(SCENE) as PackedScene).instantiate()
		for n: Node in root.find_children("*", "MeshInstance3D", true, false):
			_meshes[StringName(n.name)] = (n as MeshInstance3D).mesh
		root.free()
	return _meshes.get(id)
