## What the eye sees of a shot in flight: a quick streak, a vapour trail, an energy line or the dart itself.
##
## Shots start at the eye, the picture starts at the muzzle; the difference is faded out over the first metres.
class_name Tracer
extends Node3D

enum Look { STREAK, VAPOUR, ENERGY, DART }

const SHADER := preload("res://assets/shaders/weapons/tracer.gdshader")
const CONVERGE := 45.0
const STREAK_LENGTH := 9.0
const LINGER := {Look.STREAK: 0.04, Look.VAPOUR: 1.1, Look.ENERGY: 0.38, Look.DART: 0.0}

static var _quad: QuadMesh
static var _material: ShaderMaterial

var look: Look = Look.STREAK
var busy: bool = false

var _line: MeshInstance3D
var _dart: MeshInstance3D
var _start := Vector3.ZERO
var _offset := Vector3.ZERO
var _head := Vector3.ZERO
var _travelled: float = 0.0
var _fade: float = -1.0
var _alpha: float = 0.0
var _color := Color.WHITE


## Takes a free tracer from the pool, or returns null when this shot needs none.
static func take(owner: Projectiles, d: WeaponData, muzzle: Vector3, from: Vector3, _direction: Vector3) -> Tracer:
	if d.pellets > 1 and randf() > 0.4:
		return null
	for t in owner.tracers:
		if not t.busy:
			t._begin(d, muzzle, from)
			return t
	if owner.tracers.size() >= 20:
		return null
	var n := Tracer.new()
	owner.add_child(n)
	owner.tracers.append(n)
	n._begin(d, muzzle, from)
	return n


func _begin(d: WeaponData, muzzle: Vector3, from: Vector3) -> void:
	_ensure_nodes()
	busy = true
	visible = true
	_fade = -1.0
	_travelled = 0.0
	_start = muzzle
	_head = muzzle
	_offset = muzzle - from
	if d.is_tranquilizer():
		look = Look.DART
	elif d.category == WeaponData.Category.EXPERIMENTAL:
		look = Look.ENERGY
	elif d.damage >= 300.0:
		look = Look.VAPOUR
	else:
		look = Look.STREAK
	_line.visible = look != Look.DART
	_dart.visible = look == Look.DART
	match look:
		Look.STREAK:
			_style(Color(1.0, 0.93, 0.78), 0.20 if d.pellets == 1 else 0.13, 0.010, 0.0, 1.0)
		Look.VAPOUR:
			_style(Color(0.93, 0.95, 0.97), 0.26, 0.030, 1.0, 1.0)
		Look.ENERGY:
			_style(Color(0.35, 1.0, 0.90), 0.95, 0.022, 0.0, 5.0)
	_show(_start, _start)
	set_process(true)


func move_to(point: Vector3) -> void:
	var before := _head
	_travelled += (point - before).length()
	_head = point + _offset * maxf(1.0 - _travelled / CONVERGE, 0.0)
	match look:
		Look.DART:
			_dart.global_position = _head
			if _head.distance_squared_to(before) > 0.0001:
				_dart.look_at(_head + (_head - before), Vector3.UP if absf((_head - before).normalized().y) < 0.98 else Vector3.RIGHT)
		Look.STREAK:
			var back := (_start - _head).limit_length(STREAK_LENGTH)
			_show(_head + back, _head)
		_:
			_show(_start, _head)


## The shot is over; the trail may linger.
func finish() -> void:
	_fade = LINGER[look]
	if _fade <= 0.0:
		_stop()


func _process(delta: float) -> void:
	if _fade < 0.0:
		return
	_fade -= delta
	if _fade <= 0.0:
		_stop()
		return
	var left: float = _fade / LINGER[look]
	_line.set_instance_shader_parameter(&"tint", Color(_color.r, _color.g, _color.b, _alpha * left))
	if look == Look.VAPOUR:
		_line.set_instance_shader_parameter(&"width", lerpf(0.11, 0.030, left))


func _style(color: Color, alpha: float, width: float, softness: float, glow: float) -> void:
	_color = color
	_alpha = alpha
	_line.set_instance_shader_parameter(&"tint", Color(color.r, color.g, color.b, alpha))
	_line.set_instance_shader_parameter(&"width", width)
	_line.set_instance_shader_parameter(&"softness", softness)
	_line.set_instance_shader_parameter(&"glow", glow)


func _show(a: Vector3, b: Vector3) -> void:
	_line.global_position = b
	_line.set_instance_shader_parameter(&"from_point", a)
	_line.set_instance_shader_parameter(&"to_point", b)


func _stop() -> void:
	busy = false
	visible = false
	_fade = -1.0
	set_process(false)


func _ensure_nodes() -> void:
	if _line != null:
		return
	if _quad == null:
		_quad = QuadMesh.new()
		_material = ShaderMaterial.new()
		_material.shader = SHADER
	_line = MeshInstance3D.new()
	_line.mesh = _quad
	_line.material_override = _material
	_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_line.extra_cull_margin = 1500.0
	add_child(_line)
	_dart = MeshInstance3D.new()
	_dart.mesh = WeaponProps.mesh(&"Dart")
	_dart.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_dart)
