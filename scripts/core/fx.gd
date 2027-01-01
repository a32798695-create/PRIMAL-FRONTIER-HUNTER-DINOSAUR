## Pool of short visual effects. Autoload name: Fx.
## An effect is res://scenes/fx/<id>.tscn. If its root (or any child) is a particle node it is restarted; if the root
## has a method play(scale: float) that is called instead. Metadata "lifetime" (float, seconds) on the root says when it
## returns to the pool, default 2.0. A missing effect is silently ignored.
extends Node

const DIR := "res://scenes/fx/"
const MAX_PER_ID := 24

var _scenes: Dictionary = {}
var _free: Dictionary = {}
var _busy: Array[Dictionary] = []
var _counts: Dictionary = {}


func spawn(id: StringName, position: Vector3, normal: Vector3 = Vector3.UP, effect_scale: float = 1.0) -> Node3D:
	if Settings.graphics(&"effects_amount") <= 0.0:
		return null
	var node := _take(id)
	if node == null:
		return null
	node.visible = true
	node.global_transform = Transform3D(_basis_from_normal(normal), position)
	if node.has_method(&"play"):
		node.call(&"play", effect_scale)
	else:
		node.scale = Vector3.ONE * effect_scale
		_restart(node)
	var life: float = node.get_meta(&"lifetime", 2.0)
	_busy.append({"id": id, "node": node, "left": life})
	return node


func _process(delta: float) -> void:
	for i in range(_busy.size() - 1, -1, -1):
		var b: Dictionary = _busy[i]
		b["left"] = float(b["left"]) - delta
		if float(b["left"]) <= 0.0:
			_busy.remove_at(i)
			var n: Variant = b["node"]
			if is_instance_valid(n):
				(n as Node3D).visible = false
				(_free[b["id"]] as Array).append(n)


func _take(id: StringName) -> Node3D:
	if not _free.has(id):
		_free[id] = []
	var pool: Array = _free[id]
	while not pool.is_empty():
		var n: Variant = pool.pop_back()
		if is_instance_valid(n):
			return n
	if int(_counts.get(id, 0)) >= MAX_PER_ID:
		return null
	if not _scenes.has(id):
		var path := DIR + str(id) + ".tscn"
		_scenes[id] = load(path) if ResourceLoader.exists(path) else null
	var ps: PackedScene = _scenes[id]
	if ps == null:
		return null
	var node := ps.instantiate() as Node3D
	node.top_level = true
	add_child(node)
	_counts[id] = int(_counts.get(id, 0)) + 1
	return node


func _restart(n: Node) -> void:
	if n is GPUParticles3D:
		(n as GPUParticles3D).amount_ratio = Settings.graphics(&"effects_amount")
		(n as GPUParticles3D).restart()
	elif n is CPUParticles3D:
		(n as CPUParticles3D).restart()
	for c in n.get_children():
		_restart(c)


func _basis_from_normal(n: Vector3) -> Basis:
	var up := n.normalized() if n.length_squared() > 0.001 else Vector3.UP
	var side := up.cross(Vector3.FORWARD)
	if side.length_squared() < 0.001:
		side = up.cross(Vector3.RIGHT)
	side = side.normalized()
	return Basis(side, up, side.cross(up)).orthonormalized()
