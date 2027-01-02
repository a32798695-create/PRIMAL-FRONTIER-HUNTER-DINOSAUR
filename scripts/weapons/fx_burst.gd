## Root script of the effects muzzle_* and hit_*. Restarts the particles and fades flash quads, light and ring by hand.
class_name FxBurst
extends Node3D

@export var flash_time: float = 0.05
@export var light_time: float = 0.07
@export var light_energy: float = 5.0
## Final diameter of the ring on water, metres.
@export var ring_size: float = 1.2
@export var ring_time: float = 0.9
## Cells of the flash sheet, first and number.
@export var front_frames := Vector2i(0, 4)
@export var side_frames := Vector2i(4, 4)

var _age: float = 0.0
var _particles: Array[CPUParticles3D] = []
var _flashes: Array[MeshInstance3D] = []
var _light: OmniLight3D
var _ring: MeshInstance3D


func _ready() -> void:
	for c in get_children():
		if c is CPUParticles3D:
			c.set_meta(&"full", (c as CPUParticles3D).amount)
			_particles.append(c)
		elif c is OmniLight3D:
			_light = c
		elif c.name.begins_with("Ring"):
			_ring = c
		elif c is MeshInstance3D:
			_flashes.append(c)
	set_process(false)


func play(amount: float) -> void:
	scale = Vector3.ONE * amount
	_age = 0.0
	var quality := clampf(Settings.graphics(&"effects_amount"), 0.35, 1.0)
	for p in _particles:
		var n := maxi(int(ceil(int(p.get_meta(&"full")) * quality)), 1)
		if p.amount != n:
			p.amount = n
		p.restart()
	for f in _flashes:
		var cells := front_frames if f.name.begins_with("Front") else side_frames
		f.set_instance_shader_parameter(&"frame", float(cells.x + randi() % cells.y))
		f.set_instance_shader_parameter(&"turn", randf() * TAU)
		f.visible = true
	set_process(true)
	_process(0.0)


func _process(delta: float) -> void:
	_age += delta
	var done := true
	var f := 1.0 - _age / flash_time
	for m in _flashes:
		m.visible = f > 0.0
		m.set_instance_shader_parameter(&"power", maxf(f, 0.0))
	if _light != null:
		_light.light_energy = light_energy * maxf(1.0 - _age / light_time, 0.0)
		_light.visible = _light.light_energy > 0.0
		done = not _light.visible
	if _ring != null:
		var t := _age / ring_time
		_ring.visible = t < 1.0
		_ring.scale = Vector3.ONE * lerpf(0.15, ring_size, 1.0 - pow(1.0 - minf(t, 1.0), 2.0))
		_ring.set_instance_shader_parameter(&"power", maxf(1.0 - t, 0.0))
		done = done and t >= 1.0
	if done and f <= 0.0:
		set_process(false)
