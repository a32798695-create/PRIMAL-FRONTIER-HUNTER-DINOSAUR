## Full-screen effect for venom in the eyes. Hidden, and therefore free, while there is none.
class_name BlindOverlay
extends CanvasLayer

var _rect := ColorRect.new()
var _material := ShaderMaterial.new()


func _ready() -> void:
	# above the world, below the HUD
	layer = 9
	visible = false
	var noise := FastNoiseLite.new()
	noise.noise_type = FastNoiseLite.TYPE_CELLULAR
	noise.frequency = 0.018
	noise.fractal_octaves = 3
	noise.domain_warp_enabled = true
	noise.domain_warp_amplitude = 40.0
	var texture := NoiseTexture2D.new()
	texture.width = 256
	texture.height = 256
	texture.seamless = true
	texture.noise = noise
	_material.shader = preload("res://assets/shaders/weapons/blind.gdshader")
	_material.set_shader_parameter(&"blotches", texture)
	_rect.material = _material
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_rect)


func set_amount(v: float) -> void:
	visible = v > 0.001
	if visible:
		_material.set_shader_parameter(&"amount", v)
