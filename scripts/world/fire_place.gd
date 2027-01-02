## Flames, sparks, smoke, flickering light and crackle of a campfire. Origin = foot of the flames.
class_name FirePlace
extends Node3D

const SEEN_M := 320.0
const LIGHT_M := 90.0

@export var size: float = 1.0
@export var smoke_height: float = 11.0

var _light: OmniLight3D
var _flames: Array[ShaderMaterial] = []
var _seed: float = randf() * 50.0


func _ready() -> void:
	for i in 3:
		var m := ShaderMaterial.new()
		m.shader = load("res://assets/shaders/environment/flame.gdshader")
		m.set_shader_parameter(&"seed", float(i) * 0.37 + fposmod(_seed, 1.0))
		_flames.append(m)
		var wide := [0.95, 0.70, 0.62][i] * size as float
		var card := _card(Vector2(wide, [1.25, 0.95, 0.80][i] * size), m)
		card.position = Vector3([0.0, 0.16, -0.14][i], -0.42, [0.0, 0.10, -0.12][i]) * size
		card.visibility_range_end = SEEN_M
	var s := ShaderMaterial.new()
	s.shader = load("res://assets/shaders/environment/smoke.gdshader")
	s.render_priority = -1
	var column := _card(Vector2(3.6, smoke_height) * size, s, 1, 8)
	column.position.y = 0.25 * size
	column.visibility_range_end = SEEN_M * 1.6
	_light = OmniLight3D.new()
	_light.light_color = Color(1.0, 0.56, 0.24)
	_light.omni_range = 11.0 * sqrt(size)
	_light.omni_attenuation = 1.1
	_light.position.y = 0.55 * size
	_light.distance_fade_enabled = true
	_light.distance_fade_begin = LIGHT_M * 0.7
	_light.distance_fade_length = LIGHT_M * 0.3
	add_child(_light)
	_add_sparks()
	if Audio.has_sound(&"amb.campfire"):
		Audio.attach_3d(&"amb.campfire", self, -4.0)


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() * 0.001 + _seed
	var flicker := 0.84 + 0.10 * sin(t * 9.1) + 0.07 * sin(t * 15.7 + 1.3) + 0.06 * sin(t * 23.9)
	_light.light_energy = lerpf(1.1, 3.4, Climate.night_factor()) * flicker * size
	_light.position.x = 0.05 * sin(t * 7.3)


func _card(extent: Vector2, mat: Material, cols: int = 1, rows: int = 4) -> MeshInstance3D:
	var q := QuadMesh.new()
	q.size = extent
	q.subdivide_depth = rows
	q.subdivide_width = cols
	q.center_offset = Vector3(0.0, extent.y * 0.5, 0.0)
	var m := MeshInstance3D.new()
	m.mesh = q
	m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.extra_cull_margin = 2.0
	add_child(m)
	return m


func _add_sparks() -> void:
	var p := GPUParticles3D.new()
	p.amount = 18
	p.lifetime = 2.2
	p.randomness = 0.7
	p.local_coords = false
	p.visibility_range_end = 45.0
	p.visibility_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 7, 6))
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.22 * size
	m.direction = Vector3.UP
	m.spread = 14.0
	m.initial_velocity_min = 0.9
	m.initial_velocity_max = 2.3
	m.gravity = Vector3(0.0, 0.5, 0.0)
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 1.4
	m.turbulence_noise_scale = 2.4
	m.scale_min = 0.5
	m.scale_max = 1.3
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 1))
	fade.set_color(1, Color(1, 1, 1, 0))
	var ramp := GradientTexture1D.new()
	ramp.gradient = fade
	m.color_ramp = ramp
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.028, 0.028)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/environment/spark.gdshader")
	q.material = mat
	p.draw_pass_1 = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)
