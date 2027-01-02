## Small things that leave a weapon: casings, shells, darts, the energy cell. Meshes come from one GLB with one texture.
class_name WeaponProps
extends RefCounted

const PATH := "res://assets/models/weapons/props.glb"

static var _meshes: Dictionary = {}


## Names: Casing, Shotshell, Dart, Cell. Each lies along -Z with its front end forward, origin at its centre.
static func mesh(id: StringName) -> Mesh:
	if _meshes.is_empty() and ResourceLoader.exists(PATH):
		var root := (load(PATH) as PackedScene).instantiate()
		for n: Node in root.find_children("*", "MeshInstance3D", true, false):
			_meshes[StringName(n.name)] = (n as MeshInstance3D).mesh
		root.free()
	return _meshes.get(id)
