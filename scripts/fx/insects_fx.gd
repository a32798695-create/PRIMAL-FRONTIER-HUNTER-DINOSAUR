## Insects around the player: big lacewings over open ground by day, dragonflies over water, glowing beetles at night. They keep away
## from somebody who comes close, sit down now and then and hide from the rain.
class_name InsectsFx
extends Node3D

const DAY: Array[int] = [0, 5, 9, 14]
const NIGHT: Array[int] = [0, 26, 50, 80]
const REACH := 15.0


class Bug:
	extends RefCounted
	var dragonfly: bool = false
	var at := Vector3.ZERO
	var speed := Vector3.ZERO
	var target := Vector3.ZERO
	var rest: float = 0.0
	var wait: float = 0.0
	var phase: float = 0.0
	var yaw: float = 0.0
	var cell: float = 0.0
	var size: float = 1.0
	var active: bool = false


var _bugs: Array[Bug] = []
var _day := MultiMeshInstance3D.new()
var _night := MultiMeshInstance3D.new()
var _night_material := ShaderMaterial.new()
var _rng := RandomNumberGenerator.new()
var _cursor: int = 0
var _wings := ShaderMaterial.new()


func _ready() -> void:
	_rng.randomize()
	_wings.shader = load("res://assets/shaders/fx/insect.gdshader")
	_wings.set_shader_parameter(&"wings", load("res://assets/textures/fx/wings.png"))
	_night_material.shader = load("res://assets/shaders/fx/firefly.gdshader")
	_night_material.set_shader_parameter(&"dot_map", load("res://assets/textures/fx/dot.png"))
	for n: MultiMeshInstance3D in [_day, _night]:
		n.top_level = true
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
		add_child(n)
	_day.material_override = _wings
	_night.material_override = _night_material


func apply_level(level: int) -> void:
	var l := clampi(level, 0, 3)
	_day.multimesh = _sheet(_insect_mesh(), DAY[l])
	_night.multimesh = _sheet(FxField.quad(), NIGHT[l])
	_bugs.clear()
	for i in DAY[l]:
		var b := Bug.new()
		b.dragonfly = i % 3 == 2
		b.cell = 3.0 if b.dragonfly else float(_rng.randi() % 3)
		b.size = _rng.randf_range(0.085, 0.11) if b.dragonfly else _rng.randf_range(0.055, 0.08)
		b.phase = _rng.randf() * TAU
		b.wait = _rng.randf() * 3.0
		_bugs.append(b)
	for i in NIGHT[l]:
		_night.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(0, -500, 0)))
		_night.multimesh.set_instance_custom_data(i, Color(_rng.randf(), _rng.randf_range(0.7, 1.3), _rng.randf_range(0.7, 1.2), _rng.randf()))


func update(cam: Camera3D, delta: float) -> void:
	var eye := cam.global_position
	var dark := Climate.night_factor()
	var dry := Climate.rain < 0.12 and Climate.storm < 0.2
	_day.visible = not _bugs.is_empty() and dark < 0.5
	if _day.visible:
		for i in _bugs.size():
			_fly(_bugs[i], eye, delta, dry and dark < 0.35)
			_draw(i, _bugs[i])
	_night.visible = _night.multimesh != null and _night.multimesh.instance_count > 0 and dark > 0.4 and dry
	if _night.visible:
		_night_material.set_shader_parameter(&"amount", smoothstep(0.4, 0.9, dark))
		for k in 3:
			_settle_beetle(eye, -cam.global_basis.z)


func _ground(p: Vector3) -> float:
	return WorldInfo.height(p.x, p.z) if WorldInfo.has_world() else 0.0


func _near(eye: Vector3, inner: float, outer: float) -> Vector3:
	var a := _rng.randf() * TAU
	var r := _rng.randf_range(inner, outer)
	return Vector3(eye.x + cos(a) * r, 0.0, eye.z + sin(a) * r)


func _settle_beetle(eye: Vector3, ahead: Vector3) -> void:
	_cursor = (_cursor + 1) % _night.multimesh.instance_count
	var at := _night.multimesh.get_instance_transform(_cursor).origin
	if Vector2(at.x - eye.x, at.z - eye.z).length() < 27.0 and absf(at.y - eye.y) < 20.0:
		return
	var p := _near(eye + Vector3(ahead.x, 0, ahead.z) * 7.0, 5.0, 24.0)
	p.y = _ground(p)
	if WorldInfo.has_world():
		p.y = maxf(p.y, WorldInfo.water_height(p.x, p.z))
	p.y += _rng.randf_range(0.5, 2.2)
	_night.multimesh.set_instance_transform(_cursor, Transform3D(Basis.IDENTITY, p))


func _place_for(b: Bug, eye: Vector3) -> Vector3:
	for k in 4:
		var p := _near(b.at if b.active and _rng.randf() < 0.6 else eye, 2.5, 11.0)
		if Vector2(p.x - eye.x, p.z - eye.z).length() > REACH:
			continue
		var g := _ground(p)
		if b.dragonfly:
			if WorldInfo.has_world() and WorldInfo.water_depth(p.x, p.z) > 0.05:
				p.y = g + WorldInfo.water_depth(p.x, p.z) + _rng.randf_range(0.35, 1.3)
				return p
		elif not WorldInfo.has_world() or (WorldInfo.water_depth(p.x, p.z) < 0.02 and WorldInfo.cover(p.x, p.z) < 0.85):
			p.y = g + _rng.randf_range(0.5, 2.1)
			return p
	return Vector3.INF


func _fly(b: Bug, eye: Vector3, delta: float, may_fly: bool) -> void:
	b.wait -= delta
	if not b.active:
		if may_fly and b.wait <= 0.0:
			b.wait = 1.2 + _rng.randf()
			var p := _place_for(b, eye)
			if p != Vector3.INF and p.distance_to(eye) > 5.0:
				b.at = p
				b.target = p
				b.speed = Vector3.ZERO
				b.rest = 0.0
				b.active = true
		return
	if b.at.distance_to(eye) > REACH * 1.5 or (not may_fly and b.at.distance_to(eye) > 4.0):
		b.active = false
		b.wait = _rng.randf_range(0.5, 3.0)
		return
	var scared := b.at.distance_to(eye) < 1.7
	if b.rest > 0.0 and not scared:
		b.rest -= delta
		b.phase += delta * 1.6
		b.speed = Vector3.ZERO
		return
	b.rest = 0.0
	b.phase += delta * (95.0 if b.dragonfly else 34.0 + 10.0 * sin(b.phase * 0.07))
	if b.wait <= 0.0 or b.at.distance_to(b.target) < 0.35:
		if b.at.distance_to(b.target) < 0.45 and not b.dragonfly and _rng.randf() < 0.3 and b.at.y - _ground(b.at) < 0.8:
			b.rest = _rng.randf_range(2.5, 7.0)
			b.at.y = _ground(b.at) + 0.30
		b.wait = _rng.randf_range(0.5, 1.6) if b.dragonfly else _rng.randf_range(1.4, 3.6)
		var p := _place_for(b, eye)
		if p != Vector3.INF:
			b.target = p if _rng.randf() > 0.25 or b.dragonfly else Vector3(p.x, _ground(p) + 0.35, p.z)
	var way := b.target - b.at
	var pace := 4.6 if b.dragonfly else 1.5
	var wanted := way.limit_length(1.0) * pace
	if scared:
		wanted = (b.at - eye).normalized() * pace * 1.8 + Vector3.UP * 1.4
	# lacewings flutter from side to side, dragonflies dart and stand still
	if not b.dragonfly:
		wanted += Vector3(sin(b.phase * 0.11), sin(b.phase * 0.23) * 1.2, cos(b.phase * 0.13)) * 0.9
	b.speed = b.speed.lerp(wanted, 1.0 - exp(-delta * (7.0 if b.dragonfly else 3.0)))
	b.at += b.speed * delta
	b.at.y = maxf(b.at.y, _ground(b.at) + 0.2)
	if Vector2(b.speed.x, b.speed.z).length() > 0.25:
		b.yaw = lerp_angle(b.yaw, atan2(-b.speed.x, -b.speed.z), 1.0 - exp(-delta * 9.0))


func _draw(i: int, b: Bug) -> void:
	var mm := _day.multimesh
	if not b.active:
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))
		return
	var climb := clampf(b.speed.y * 0.25, -0.5, 0.5)
	var wing := 0.0
	if b.rest > 0.0:
		wing = 0.95 + 0.45 * sin(b.phase)
	elif b.dragonfly:
		wing = sin(b.phase) * 0.5
	else:
		wing = 0.28 + sin(b.phase) * 1.0
	mm.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(climb, b.yaw, 0.0)), b.at))
	mm.set_instance_custom_data(i, Color(wing, b.cell, b.size, 1.0))


static func _sheet(mesh: Mesh, count: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	return mm


## Body along Z (head at -Z) and two wing sheets; one unit is the length of a wing pair. Colour: r side of the wing, g 1 = wing.
static func _insect_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array[Vector2] = [Vector2(-0.46, 0.0), Vector2(-0.42, 0.045), Vector2(-0.34, 0.05), Vector2(-0.28, 0.03), Vector2(-0.16, 0.065), Vector2(0.0, 0.055),
		Vector2(0.18, 0.035), Vector2(0.50, 0.028), Vector2(0.62, 0.0)]
	st.set_color(Color(0.5, 0.0, 0.0))
	for i in rings.size() - 1:
		for k in 6:
			var a0 := TAU * k / 6.0
			var a1 := TAU * (k + 1) / 6.0
			var q: Array[Vector3] = []
			for c: Vector2 in [Vector2(i, a0), Vector2(i, a1), Vector2(i + 1, a1), Vector2(i + 1, a0)]:
				var r := rings[int(c.x)]
				q.append(Vector3(cos(c.y) * r.y, sin(c.y) * r.y, r.x))
			for v: Vector3 in [q[0], q[1], q[2], q[0], q[2], q[3]]:
				st.set_normal(Vector3(v.x, v.y, 0.0).normalized() if Vector2(v.x, v.y).length() > 0.001 else Vector3(0, 0, signf(v.z)))
				st.set_uv(Vector2.ZERO)
				st.add_vertex(v)
	for side: float in [0.0, 1.0]:
		st.set_color(Color(side, 1.0, 0.0))
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_normal(Vector3.UP)
			st.set_uv(c)
			st.add_vertex(Vector3((c.x + 0.02) * (side * 2.0 - 1.0), 0.02, c.y - 0.56))
	return st.commit()
