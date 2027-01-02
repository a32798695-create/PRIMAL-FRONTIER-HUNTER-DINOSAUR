## Root of the effects dino_*: dust, clods, drops and rings. play(size) restarts everything; earth takes the colour of the ground
## below and grows thin where plants cover it (alpha).
class_name DinoBurst
extends Node3D

const GROUND: Dictionary = {
	&"mud": Color(0.55, 0.50, 0.46, 0.7), &"sand": Color(1.25, 1.15, 0.98), &"rock": Color(1.0, 1.02, 1.04, 0.7), &"ash": Color(0.62, 0.62, 0.64),
	&"snow": Color(1.35, 1.45, 1.55), &"gravel": Color(1.02, 1.0, 0.98, 0.9), &"leaves": Color(0.78, 0.70, 0.56, 0.55), &"forest": Color(0.74, 0.68, 0.56, 0.55),
	&"grass": Color(0.72, 0.70, 0.56, 0.42), &"dirt": Color(0.95, 0.88, 0.78), &"water": Color(0.9, 1.0, 1.05),
}

## Final diameter of the ring, metres at size 1.
@export var ring_size: float = 0.0
@export var ring_time: float = 0.9
@export var ring_color := Color.WHITE
## Metres a ring travels along the local up axis (voice) instead of lying on the ground.
@export var ring_travel: float = 0.0

var _age: float = 0.0
var _clouds: Array[CPUParticles3D] = []
var _rings: Array[MeshInstance3D] = []


func _ready() -> void:
	for c: Node in get_children():
		if c is CPUParticles3D:
			c.set_meta(&"full", (c as CPUParticles3D).amount)
			c.set_meta(&"color", (c as CPUParticles3D).color)
			_clouds.append(c)
		elif c is MeshInstance3D:
			_rings.append(c)
	set_process(false)


func play(size: float) -> void:
	scale = Vector3.ONE * maxf(size, 0.05)
	_age = 0.0
	var quality := clampf(Settings.graphics(&"effects_amount"), 0.3, 1.0)
	var ground: Color = GROUND.get(WorldInfo.surface(global_position.x, global_position.z), Color.WHITE)
	for p: CPUParticles3D in _clouds:
		var n := maxi(ceili(int(p.get_meta(&"full")) * quality), 2)
		if p.amount != n:
			p.amount = n
		var c: Color = p.get_meta(&"color")
		p.color = Color(c.r * ground.r, c.g * ground.g, c.b * ground.b, c.a * ground.a) if bool(p.get_meta(&"tint", false)) else c
		p.restart()
	for r: MeshInstance3D in _rings:
		r.visible = true
		r.rotation.y = randf() * TAU
	set_process(not _rings.is_empty())
	_process(0.0)


func _process(delta: float) -> void:
	_age += delta
	var busy := false
	for i: int in _rings.size():
		var t := (_age - i * ring_time * 0.28) / ring_time
		var r := _rings[i]
		r.visible = t > 0.0 and t < 1.0
		busy = busy or t < 1.0
		if not r.visible:
			continue
		var open := 1.0 - pow(1.0 - t, 2.0)
		r.scale = Vector3.ONE * lerpf(0.12, 1.0, open) * ring_size
		r.position.y = 0.06 if ring_travel <= 0.0 else ring_travel * open
		r.set_instance_shader_parameter(&"tint", Color(ring_color, ring_color.a * (1.0 - t) * minf(t * 8.0, 1.0)))
	if not busy:
		set_process(false)
