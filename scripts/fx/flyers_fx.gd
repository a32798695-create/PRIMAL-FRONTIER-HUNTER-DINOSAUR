## Pterosaurs: a few circle in the warm air over the forest, now and then a flock crosses the sky in a line. None in rain and darkness.
class_name FlyersFx
extends Node3D

const CIRCLING: Array[int] = [2, 3, 4, 5]
const FLOCK: Array[int] = [0, 5, 7, 9]

var _birds := MultiMeshInstance3D.new()
var _level: int = 2
var _middle := Vector3.ZERO
var _phase: PackedFloat32Array = []
var _rng := RandomNumberGenerator.new()
var _time: float = 0.0
var _shown: float = 0.0
## The flock: start, direction, time since the start; negative = time until the next one.
var _flock_from := Vector3.ZERO
var _flock_way := Vector3.FORWARD
var _flock_time: float = -60.0


func _ready() -> void:
	_rng.randomize()
	_time = _rng.randf() * 200.0
	_flock_time = -_rng.randf_range(20.0, 120.0)
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/fx/flyer.gdshader")
	_birds.material_override = m
	_birds.top_level = true
	_birds.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_birds.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	add_child(_birds)


func apply_level(level: int) -> void:
	_level = clampi(level, 0, 3)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = load("res://assets/models/fx/pterosaur.obj")
	mm.instance_count = CIRCLING[_level] + FLOCK[_level]
	_birds.multimesh = mm
	_phase.resize(mm.instance_count)
	for i in mm.instance_count:
		_phase[i] = _rng.randf() * TAU


func update(cam: Camera3D, delta: float) -> void:
	_time += delta
	var wanted := 1.0 if Climate.rain < 0.15 and Climate.fog < 0.7 and Climate.night_factor() < 0.45 else 0.0
	_shown = move_toward(_shown, wanted, delta * 0.08)
	_birds.visible = _shown > 0.0 and _birds.multimesh != null
	if not _birds.visible:
		return
	var eye := cam.global_position
	# the circling place follows far behind the player
	if _middle == Vector3.ZERO or Vector2(_middle.x - eye.x, _middle.z - eye.z).length() > 330.0:
		var a := atan2(-cam.global_basis.z.z, -cam.global_basis.z.x) + _rng.randf_range(-0.8, 0.8)
		_middle = Vector3(eye.x + cos(a) * 150.0, 0.0, eye.z + sin(a) * 150.0)
		_middle.y = (WorldInfo.height(_middle.x, _middle.z) if WorldInfo.has_world() else 0.0) + 78.0
	_middle += Vector3(sin(_time * 0.021), 0.0, cos(_time * 0.017)) * 2.2 * delta
	var mm := _birds.multimesh
	for i in CIRCLING[_level]:
		var radius := 30.0 + 11.0 * i + 6.0 * sin(_time * 0.05 + i)
		var turn := -1.0 if i % 2 == 0 else 1.0
		var angle := turn * _time * 10.5 / radius + _phase[i]
		var at := _middle + Vector3(cos(angle) * radius, (i * 7.0) + 5.0 * sin(_time * 0.07 + _phase[i]) + 160.0 * (1.0 - _shown), sin(angle) * radius)
		var way := Vector3(-sin(angle), 0.03 * sin(_time * 0.3 + i), cos(angle)) * turn
		# mostly gliding, a few beats when it has lost height
		var beats := smoothstep(0.55, 0.85, sin(_time * 0.43 + _phase[i] * 3.0))
		_phase_step(i, at, way, -turn * 0.42, _time * 5.2 + _phase[i], beats * 0.9, 1.05 + 0.1 * (i % 3))
	_move_flock(eye, cam, delta)


func _move_flock(eye: Vector3, cam: Camera3D, delta: float) -> void:
	var first: int = CIRCLING[_level]
	var count: int = FLOCK[_level]
	if count == 0:
		return
	var before := _flock_time
	_flock_time += delta
	if before < 0.0 and _flock_time >= 0.0:
		var a := atan2(-cam.global_basis.z.z, -cam.global_basis.z.x) + _rng.randf_range(1.9, 2.5) * (1.0 if _rng.randf() < 0.5 else -1.0)
		_flock_from = eye + Vector3(cos(a), 0, sin(a)) * 330.0
		_flock_way = (Vector3(eye.x, 0, eye.z) + Vector3(-cam.global_basis.z.x, 0, -cam.global_basis.z.z) * 90.0 - Vector3(_flock_from.x, 0, _flock_from.z)).normalized()
		_flock_from.y = eye.y + _rng.randf_range(52.0, 80.0)
	elif _flock_time > 62.0:
		_flock_time = -_rng.randf_range(150.0, 330.0)
	var side := _flock_way.cross(Vector3.UP)
	for k in count:
		if _flock_time < 0.0:
			_birds.multimesh.set_instance_transform(first + k, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -900, 0)))
			continue
		var wing := (1 if k % 2 == 0 else -1) * ((k + 1) / 2)
		var at := _flock_from + _flock_way * (12.5 * _flock_time - absi(wing) * 5.5) + side * wing * 6.0
		at += Vector3(0.7 * sin(_time * 0.6 + k), 1.2 * sin(_time * 0.45 + k * 1.3), 0.7 * cos(_time * 0.5 + k))
		_phase_step(first + k, at, _flock_way, 0.05 * sin(_time * 0.7 + k), _time * 6.5 + k * 0.7, 0.75, 0.72)


func _phase_step(i: int, at: Vector3, way: Vector3, bank: float, beat: float, strength: float, size: float) -> void:
	var b := Basis.looking_at(way, Vector3.UP) * Basis(Vector3.BACK, bank)
	_birds.multimesh.set_instance_transform(i, Transform3D(b.scaled(Vector3.ONE * size), at))
	_birds.multimesh.set_instance_custom_data(i, Color(fmod(beat, TAU), strength, 0.16 * (1.0 - strength * 0.5), fmod(i * 0.37, 1.0)))
