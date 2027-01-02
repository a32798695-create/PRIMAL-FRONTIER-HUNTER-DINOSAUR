## Vaults of the caves and the patches of hillside that close their trenches from above.
class_name Caves
extends Node3D

const DIR := "res://assets/models/environment/caves/"
const TEX := "res://assets/textures/environment/terrain/"
const LAYERS := 1 | (1 << 9)

var material := ShaderMaterial.new()
var _meshes: Array[MeshInstance3D] = []


func setup(caves: PlaceSet) -> void:
	material.set_shader_parameter(&"ground_albedo", load(TEX + "ground_albedo.webp"))
	material.set_shader_parameter(&"ground_shape", load(TEX + "ground_normal_rough.jpg"))
	var body := StaticBody3D.new()
	body.name = "Rock"
	body.collision_layer = LAYERS
	body.collision_mask = 0
	body.add_to_group(&"world_rock")
	for c: Dictionary in caves.pieces:
		for part: String in ["_rock", "_lid"]:
			var m := MeshInstance3D.new()
			m.mesh = load(DIR + str(c["mesh"]) + part + ".res")
			m.material_override = material
			m.position = c["at"]
			# the vault shows its inside only, but must keep the sun out from above
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
			add_child(m)
			_meshes.append(m)
			var shape := CollisionShape3D.new()
			shape.shape = load(DIR + str(c["mesh"]) + part + "_solid.res")
			shape.position = c["at"]
			body.add_child(shape)
	add_child(body)
	apply_graphics()


func apply_graphics() -> void:
	material.shader = load("res://assets/shaders/environment/%s.gdshader" % ("rock" if int(Settings.graphics(&"terrain_detail")) >= 2 else "rock_low"))
	for m in _meshes:
		m.visibility_range_end = float(Settings.graphics(&"view_distance_m")) + 60.0
