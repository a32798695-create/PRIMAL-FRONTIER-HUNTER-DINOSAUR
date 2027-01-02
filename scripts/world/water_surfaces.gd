## Shows rivers, lakes, swamp and waterfalls: ready-made meshes in 256 m pieces, one material per graphics level.
class_name WaterSurfaces
extends Node3D

const MESHES := "res://assets/models/environment/water/"
const TEX := "res://assets/textures/environment/water/"
const SHADER := "res://assets/shaders/environment/water_%d.gdshader"

var material: ShaderMaterial = ShaderMaterial.new()


func setup(height_texture: Texture2D) -> void:
	material.set_shader_parameter(&"waves", load(TEX + "waves.png"))
	material.set_shader_parameter(&"height_map", height_texture)
	material.render_priority = -10
	var curtain := ShaderMaterial.new()
	curtain.shader = load("res://assets/shaders/environment/waterfall.gdshader")
	curtain.set_shader_parameter(&"streaks", load(TEX + "falls.png"))
	for file: String in ResourceLoader.list_directory(MESHES):
		var piece := MeshInstance3D.new()
		piece.mesh = load(MESHES + file)
		piece.material_override = curtain if file.begins_with("falls") else material
		piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(piece)
	apply_graphics()


func apply_graphics() -> void:
	material.shader = load(SHADER % clampi(Settings.graphics(&"water_level"), 0, 3))
