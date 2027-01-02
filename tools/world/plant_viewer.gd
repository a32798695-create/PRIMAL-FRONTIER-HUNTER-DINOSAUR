## Lines up plants on a plain floor under the real sky: pick names with the "show" call of shot.sh.
extends Node3D

const DIR := "res://assets/models/environment/plants/"

var _sky: SkyDirector
var _row: Node3D


func _ready() -> void:
	_sky = SkyDirector.new()
	add_child(_sky)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(600, 600)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.20, 0.19, 0.13)
	m.roughness = 1.0
	floor_mesh.material = m
	var f := MeshInstance3D.new()
	f.mesh = floor_mesh
	add_child(f)
	RenderingServer.global_shader_parameter_set(&"canopy_map", _white())



## names: array of "redwood_0_0"; gap: metres between two; small: undergrowth shader
func show_row(names: Array, gap: float, shader: String) -> void:
	if _row != null:
		_row.free()
	_row = Node3D.new()
	add_child(_row)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/environment/plant_%s.gdshader" % shader)
	mat.set_shader_parameter(&"plants_albedo", load("res://assets/textures/environment/plants/plants_albedo.webp"))
	mat.set_shader_parameter(&"plants_shape", load("res://assets/textures/environment/plants/plants_shape.webp"))
	for i in names.size():
		var n := MeshInstance3D.new()
		n.mesh = load(DIR + str(names[i]) + ".res")
		n.material_override = mat
		n.position = Vector3((i - (names.size() - 1) * 0.5) * gap, 0.0, 0.0)
		_row.add_child(n)


func _white() -> ImageTexture:
	var img := Image.create(4, 4, false, Image.FORMAT_RGB8)
	img.fill(Color(0, 1, 0))
	return ImageTexture.create_from_image(img)
