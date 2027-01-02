## "Sense" of the player's animal. While it is on, living things within reach of the nose glow through the forest (prey amber, danger
## red, people pale, friends green), old footprints give off wisps of the same colours, and food and water shine where they are.
class_name DinoScent
extends Node3D

const SECONDS := 14.0
const PREY := Color(1.0, 0.55, 0.12)
const DANGER := Color(1.0, 0.14, 0.07)
const PEOPLE := Color(0.55, 0.72, 1.0)
const FRIEND := Color(0.25, 0.95, 0.55)
const FOOD := Color(0.75, 0.95, 0.25)
const WATER := Color(0.2, 0.65, 1.0)
const MAX_PRINTS := 360
const MAX_WISPS := 300
const PRINT_LIFE := 420.0

var active: bool = false

var _body: PlayerDinosaur
var _left: float = 0.0
var _power: float = 0.0
var _wait: float = 0.0
## Each {at, color_key, time, size}
var _prints: Array[Dictionary] = []
var _lit: Dictionary = {}
var _materials: Dictionary = {}
var _wisps: MultiMeshInstance3D
var _wisp_material: ShaderMaterial


func setup(body: PlayerDinosaur) -> void:
	_body = body


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	Events.footprint_made.connect(_on_footprint)
	_wisp_material = ShaderMaterial.new()
	_wisp_material.shader = load("res://assets/shaders/dinosaurs/dino_trail.gdshader")
	var quad := QuadMesh.new()
	quad.material = _wisp_material
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = MAX_WISPS
	mm.visible_instance_count = 0
	_wisps = MultiMeshInstance3D.new()
	_wisps.multimesh = mm
	_wisps.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_wisps.custom_aabb = AABB(Vector3(-5000, -500, -5000), Vector3(10000, 2000, 10000))
	_wisps.visible = false
	add_child(_wisps)


func reach() -> float:
	return clampf(_body.data.smell_range * 1.15, 60.0, 160.0)


func toggle() -> void:
	set_on(not active)


func set_on(on: bool) -> void:
	if on == active:
		return
	active = on
	_left = SECONDS
	_wait = 0.0
	Events.dino_sense_changed.emit(on)
	Audio.play_2d(&"dino.common.sense", -4.0)


func update(delta: float) -> void:
	if active:
		_left -= delta
		if _left <= 0.0:
			set_on(false)
	_power = move_toward(_power, 1.0 if active else 0.0, delta * 1.8)
	if _power <= 0.0:
		if not _lit.is_empty():
			_put_out()
		_wisps.visible = false
		return
	for key: Color in _materials:
		(_materials[key] as ShaderMaterial).set_shader_parameter(&"strength", _power)
	_wisp_material.set_shader_parameter(&"strength", _power * 0.55)
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.35
		_light_up()
		_lay_trails()


# ---------------------------------------------------------------- living things

func color_of(who: Node3D) -> Color:
	var d := who as Dinosaur
	if d == null:
		return PEOPLE
	if d.data.id == _body.data.id:
		return FRIEND
	if d.is_predator() or d.data.mass_kg > _body.data.mass_kg * 2.5 and d.data.temperament != DinosaurData.Temperament.SKITTISH:
		return DANGER
	return PREY


func _light_up() -> void:
	var far := reach()
	var seen: Dictionary = {}
	for a: Node3D in DinoMelee.actors(get_tree(), _body):
		if a.global_position.distance_to(_body.global_position) > far:
			continue
		seen[a] = true
		if _lit.has(a):
			continue
		var meshes: Array[MeshInstance3D] = []
		for n: Node in a.find_children("*", "MeshInstance3D", true, false):
			var m := n as MeshInstance3D
			if m.material_overlay == null and m.visible:
				m.material_overlay = _material(color_of(a))
				meshes.append(m)
		_lit[a] = meshes
	for a: Variant in _lit.keys():
		if not seen.has(a):
			_dim(a)


func _material(c: Color) -> ShaderMaterial:
	if not _materials.has(c):
		var m := ShaderMaterial.new()
		m.shader = load("res://assets/shaders/dinosaurs/dino_scent.gdshader")
		m.set_shader_parameter(&"tint", c)
		m.set_shader_parameter(&"reach", reach() * 1.2)
		m.set_shader_parameter(&"strength", _power)
		_materials[c] = m
	return _materials[c]


func _dim(a: Variant) -> void:
	for m: Variant in _lit.get(a, []):
		if is_instance_valid(m):
			(m as MeshInstance3D).material_overlay = null
	_lit.erase(a)


func _put_out() -> void:
	for a: Variant in _lit.keys():
		_dim(a)


# ---------------------------------------------------------------- trails, food and water

func _on_footprint(at: Vector3, _yaw: float, species: StringName, size: float, source: Node3D) -> void:
	if source == _body:
		return
	if not _prints.is_empty() and (_prints.back()["at"] as Vector3).distance_squared_to(at) < 0.6:
		return
	var key := PEOPLE if Db.dinosaur(species) == null else (color_of(source) if source is Dinosaur else PREY)
	_prints.append({"at": at, "color": key, "time": Time.get_ticks_msec() * 0.001, "size": clampf(size * 1.5, 0.35, 1.5)})
	if _prints.size() > MAX_PRINTS:
		_prints.pop_front()


func _lay_trails() -> void:
	var mm := _wisps.multimesh
	var n := 0
	var now := Time.get_ticks_msec() * 0.001
	var here := _body.global_position
	var far := reach()
	for node: Node in get_tree().get_nodes_in_group(&"interactable"):
		var it := node as Interactable
		if it == null or not it.enabled or it.mode == &"hunter" or it.global_position.distance_to(here) > far:
			continue
		var kind: StringName = it.get(&"kind") if it.get(&"kind") is StringName else &""
		if kind != &"eat" and kind != &"drink":
			continue
		for j: int in 5:
			if n >= MAX_WISPS:
				break
			var a := j * 2.4
			n = _wisp(mm, n, it.global_position + Vector3(cos(a), 0.1 * j, sin(a)) * 0.7, 1.5, FOOD if kind == &"eat" else WATER, 1.0, j * 0.19)
	for i: int in range(_prints.size() - 1, -1, -1):
		if n >= MAX_WISPS:
			break
		var p := _prints[i]
		var age := (now - float(p["time"])) / PRINT_LIFE
		if age > 1.0:
			break
		if (p["at"] as Vector3).distance_to(here) < far:
			n = _wisp(mm, n, p["at"], float(p["size"]), p["color"], 0.8 * (1.0 - age), fposmod(i * 0.377, 1.0))
	mm.visible_instance_count = n
	_wisps.visible = n > 0


func _wisp(mm: MultiMesh, i: int, at: Vector3, size: float, color: Color, alpha: float, phase: float) -> int:
	mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * size), at))
	mm.set_instance_color(i, Color(color, alpha))
	mm.set_instance_custom_data(i, Color(phase, 0.0, 0.0, 0.0))
	return i + 1
