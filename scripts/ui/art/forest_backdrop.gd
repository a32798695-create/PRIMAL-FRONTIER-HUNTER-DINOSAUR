## Full-screen painted forest with mist, parallax and floating dust. See forest_layers.gdshader.
class_name ForestBackdrop
extends ColorRect

const SHADER := preload("res://assets/shaders/ui/forest_layers.gdshader")

## Light and colour by name; every value is a shader parameter.
const MOODS: Dictionary = {
	&"dawn": {"sky_top": Color(0.13, 0.19, 0.20), "sky_low": Color(0.60, 0.50, 0.36), "glow_color": Color(1.0, 0.70, 0.36), "mist_color": Color(0.50, 0.47, 0.38), "glow_strength": 1.0, "ray_strength": 0.55, "mist_strength": 0.62},
	&"night": {"sky_top": Color(0.03, 0.055, 0.075), "sky_low": Color(0.13, 0.20, 0.23), "glow_color": Color(0.50, 0.72, 0.82), "mist_color": Color(0.14, 0.20, 0.22), "glow_strength": 0.75, "ray_strength": 0.28, "mist_strength": 0.75},
	&"ember": {"sky_top": Color(0.10, 0.045, 0.035), "sky_low": Color(0.46, 0.20, 0.10), "glow_color": Color(1.0, 0.42, 0.16), "mist_color": Color(0.30, 0.15, 0.10), "glow_strength": 0.95, "ray_strength": 0.45, "mist_strength": 0.7},
	&"jungle": {"sky_top": Color(0.09, 0.16, 0.13), "sky_low": Color(0.46, 0.52, 0.34), "glow_color": Color(0.90, 0.92, 0.52), "mist_color": Color(0.36, 0.43, 0.32), "glow_strength": 0.9, "ray_strength": 0.6, "mist_strength": 0.66},
}

var mood: StringName = &"dawn":
	set(value):
		mood = value
		_apply_mood()
## Where the camera looks, -1..1 on both axes.
var look: Vector2 = Vector2.ZERO
## Sideways walking speed in screen widths per second.
var walk_speed: float = 0.0
var brightness: float = 1.0:
	set(value):
		brightness = value
		_material.set_shader_parameter(&"brightness", value)
var motes: int = 34

var _material: ShaderMaterial = ShaderMaterial.new()
var _look: Vector2 = Vector2.ZERO
var _travel: float = 0.0
var _time: float = 0.0
var _seeds: PackedVector4Array = []
var _mote: Texture2D


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	color = Color.BLACK
	_material.shader = SHADER
	for i in 5:
		_material.set_shader_parameter("layer_%d" % i, load("res://assets/ui/art/forest_%d.png" % i))
	_material.set_shader_parameter(&"mist_map", load("res://assets/ui/textures/mist.png"))
	_apply_mood()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# The quad carries the shader, the dust is drawn by a child on top of it.
	material = _material
	_mote = load("res://assets/ui/textures/mote.png")
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in motes:
		_seeds.append(Vector4(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	var dust := Control.new()
	dust.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dust.draw.connect(_draw_dust.bind(dust))
	add_child(Ui.full_rect(dust))
	resized.connect(_on_resized)
	_on_resized()


func _on_resized() -> void:
	if size.y > 0.0:
		_material.set_shader_parameter(&"aspect", size.x / size.y)


func set_parameter(parameter: StringName, value: Variant) -> void:
	_material.set_shader_parameter(parameter, value)


func _apply_mood() -> void:
	var m: Dictionary = MOODS.get(mood, MOODS[&"dawn"])
	for key: String in m:
		_material.set_shader_parameter(key, m[key])


func _process(delta: float) -> void:
	_time += delta
	_travel = fposmod(_travel + walk_speed * delta, 100.0)
	_look = _look.lerp(look + Vector2(sin(_time * 0.11), sin(_time * 0.17) * 0.6) * 0.5, 1.0 - exp(-2.5 * delta))
	_material.set_shader_parameter(&"parallax", _look)
	_material.set_shader_parameter(&"travel", _travel)
	get_child(0).queue_redraw()


## Dust in the light: slow, out of focus, brighter near the glow.
func _draw_dust(canvas: Control) -> void:
	var tint: Color = (MOODS.get(mood, MOODS[&"dawn"]) as Dictionary)["glow_color"]
	for s in _seeds:
		var depth := 0.35 + s.w * 0.65
		var x := fposmod(s.x + _time * 0.006 * depth - _look.x * 0.05 * depth - _travel * depth + sin(_time * 0.3 + s.z * 30.0) * 0.01, 1.0)
		var y := fposmod(s.y - _time * 0.008 * (0.4 + s.z) + sin(_time * 0.23 + s.x * 40.0) * 0.012, 1.0)
		var near := exp(-pow((x - 0.64) * 2.2, 2.0) - pow((y - 0.5) * 1.9, 2.0))
		var d := lerpf(5.0, 26.0, s.w * s.w) * size.y / 1080.0
		var twinkle := 0.55 + 0.45 * sin(_time * (0.5 + s.z) + s.y * 20.0)
		canvas.draw_texture_rect(_mote, Rect2(Vector2(x * size.x, y * size.y) - Vector2.ONE * d * 0.5, Vector2.ONE * d), false, Color(tint, (0.05 + 0.55 * near) * twinkle * brightness))
