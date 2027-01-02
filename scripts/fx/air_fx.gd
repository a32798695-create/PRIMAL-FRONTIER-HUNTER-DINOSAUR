## Small things in the air: dust and pollen that glow in the light shafts, leaves that sail down below the crowns and fly in a storm.
class_name AirFx
extends Node3D

const MOTES: Array[int] = [0, 90, 220, 380]
const LEAVES: Array[int] = [0, 26, 60, 100]

var _motes: FxField
var _leaves: FxField
var _drift := Vector3.ZERO
var _travel := Vector3.ZERO


func setup(fixed_canopy: float) -> void:
	_motes = FxField.make("motes", FxField.quad(), 0, {&"dot_map": load("res://assets/textures/fx/dot.png"),
		&"beam_map": load("res://assets/textures/fx/beams.png"), &"menu_canopy": fixed_canopy})
	add_child(_motes)
	var leaf := PlaneMesh.new()
	leaf.size = Vector2.ONE
	leaf.subdivide_width = 1
	leaf.orientation = PlaneMesh.FACE_Z
	_leaves = FxField.make("falling_leaf", leaf, 0, {&"leaves": load("res://assets/textures/fx/leaves.png"), &"menu_canopy": fixed_canopy})
	add_child(_leaves)


func apply_level(level: int) -> void:
	_motes.resize(MOTES[clampi(level, 0, 3)])
	_leaves.resize(LEAVES[clampi(level, 0, 3)])


func update(post: PostStack, delta: float) -> void:
	var wind := Climate.wind_dir.normalized() * Climate.wind_strength
	_drift += Vector3(wind.x * 0.45, -0.02 + 0.03 * sin(post.seconds * 0.2), wind.y * 0.45) * delta
	_travel += Vector3(wind.x * (0.5 + 6.5 * Climate.storm), -0.75 - 0.5 * Climate.storm, wind.y * (0.5 + 6.5 * Climate.storm)) * delta
	var dry := (1.0 - Climate.rain) * (1.0 - 0.7 * Climate.wetness)
	_motes.show_share(dry * (1.0 - Climate.night_factor()) if post.sun_way != Vector3.ZERO else 0.0)
	if _motes.visible:
		var axes := post.beam_axes()
		_motes.material.set_shader_parameter(&"beam_u", axes[0])
		_motes.material.set_shader_parameter(&"beam_v", axes[1])
		_motes.material.set_shader_parameter(&"drift", _drift)
	_leaves.show_share(1.0)
	if _leaves.visible:
		_leaves.material.set_shader_parameter(&"travel", _travel)
		_leaves.material.set_shader_parameter(&"amount", clampf(0.16 + 0.5 * maxf(Climate.wind_strength - 0.3, 0.0) + 0.5 * Climate.storm, 0.0, 1.0))
