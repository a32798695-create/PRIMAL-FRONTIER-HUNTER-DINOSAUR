## Camps and other built places: meshes with a coarse twin for the distance, solids, circles for walkers, lamps, fires and things to use.
class_name BuiltPlaces
extends Node3D

const MESHES := "res://assets/models/environment/places/"
const TEX := "res://assets/textures/environment/props/"
const NEAR_M := 42.0
const FAR_M := 420.0
const GRID := 16.0
const LAMP_COLOR := Color(1.0, 0.66, 0.34)
## Lamps that are lit at the same time. The Mobile renderer shows eight per surface, a fire needs one of them.
const LAMPS: Array[int] = [3, 5, 7, 7]
const LAMP_RANGE: Dictionary[StringName, float] = {&"lamp": 8.5, &"bulb": 5.5, &"torch": 10.0}
const LAMP_POWER: Dictionary[StringName, float] = {&"lamp": 2.6, &"bulb": 1.2, &"torch": 3.4}
const LAYER_WORLD := 1
const LAYER_CAMERA := 1 << 9

var material := ShaderMaterial.new()
var _near: Array[MeshInstance3D] = []
var _far: Array[MeshInstance3D] = []
var _set: PlaceSet
var _circle_cells: Dictionary[Vector2i, PackedInt32Array] = {}
var _widest: float = 0.0
var _lamps: Array[Dictionary] = []
var _pool: Array[OmniLight3D] = []
var _clock: float = 0.0


func setup(places: PlaceSet) -> void:
	_set = places
	material.shader = load("res://assets/shaders/environment/prop.gdshader")
	material.set_shader_parameter(&"props_albedo", load(TEX + "props_albedo.webp"))
	material.set_shader_parameter(&"props_shape", load(TEX + "props_shape.webp"))
	for p: Dictionary in places.pieces:
		_near.append(_piece(p, 0))
		_far.append(_piece(p, 1))
	_make_solids()
	for i in places.circles.size():
		var c := places.circles[i]
		var cell := Vector2i(floori(c.x / GRID), floori(c.y / GRID))
		if not _circle_cells.has(cell):
			_circle_cells[cell] = PackedInt32Array()
		_circle_cells[cell].append(i)
		_widest = maxf(_widest, c.z)
	for l: Dictionary in places.lights:
		if l["kind"] == &"fire":
			var fire := FirePlace.new()
			fire.position = l["at"]
			add_child(fire)
		else:
			_lamps.append(l)
	for u: Dictionary in places.uses:
		_make_use(u)
	for i in LAMPS[3]:
		var o := OmniLight3D.new()
		o.light_color = LAMP_COLOR
		o.shadow_enabled = false
		o.light_specular = 0.4
		o.visible = false
		add_child(o)
		_pool.append(o)
	apply_graphics()


func apply_graphics() -> void:
	var scale_ := float(Settings.graphics(&"lod_scale"))
	var view := minf(FAR_M * scale_, float(Settings.graphics(&"view_distance_m")))
	for i in _near.size():
		var r := float(_set.pieces[i]["radius"])
		var switch := NEAR_M * scale_ + r * 0.5
		_near[i].visibility_range_end = switch
		_far[i].visibility_range_begin = switch
		_far[i].visibility_range_end = view + r


## Circles (x, z, radius) of built things that touch the asked circle.
func circles_near(x: float, z: float, radius: float, out: PackedVector3Array) -> void:
	var reach := radius + _widest
	for cz in range(floori((z - reach) / GRID), floori((z + reach) / GRID) + 1):
		for cx in range(floori((x - reach) / GRID), floori((x + reach) / GRID) + 1):
			var cell := Vector2i(cx, cz)
			if not _circle_cells.has(cell):
				continue
			for i: int in _circle_cells[cell]:
				var c := _set.circles[i]
				if Vector2(c.x - x, c.y - z).length() < radius + c.z:
					out.append(c)


## Lights the lamps next to the camera; those at the edge of the choice are faded out, so that nothing pops.
func update(eye: Vector3, delta: float) -> void:
	_clock += delta
	if _clock < 0.1:
		return
	_clock = 0.0
	var dark := smoothstep(0.15, 0.7, Climate.night_factor())
	material.set_shader_parameter(&"lamps", 1.0)
	var count := LAMPS[clampi(int(Settings.graphics(&"effects_level")), 0, 3)] if dark > 0.0 else 0
	if count > 0:
		for l in _lamps:
			l["d"] = eye.distance_squared_to(l["at"])
		_lamps.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["d"] < b["d"])
	var limit := sqrt(float(_lamps[count]["d"])) if count > 0 and _lamps.size() > count else 1e6
	limit = minf(limit, 75.0)
	for i in _pool.size():
		var o := _pool[i]
		o.visible = i < count and i < _lamps.size() and float(_lamps[i]["d"]) < limit * limit
		if not o.visible:
			continue
		var l := _lamps[i]
		o.position = l["at"]
		o.omni_range = LAMP_RANGE.get(l["kind"], 8.0)
		o.light_energy = float(LAMP_POWER.get(l["kind"], 2.0)) * dark * clampf((limit - sqrt(float(l["d"]))) / 4.0, 0.0, 1.0)


func _piece(p: Dictionary, lod: int) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = load("%s%s_%d.res" % [MESHES, p["mesh"], lod])
	m.material_override = material
	m.position = p["at"]
	m.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	add_child(m)
	return m


func _make_solids() -> void:
	var body := StaticBody3D.new()
	body.name = "Solids"
	body.collision_layer = LAYER_WORLD | LAYER_CAMERA
	body.collision_mask = 0
	body.add_to_group(&"world_props")
	var s := _set.solids
	for i in s.size() / 9:
		var k := i * 9
		var shape := CollisionShape3D.new()
		if s[k] == 1.0:
			var round_ := CylinderShape3D.new()
			round_.radius = s[k + 4]
			round_.height = s[k + 5]
			shape.shape = round_
		else:
			var box := BoxShape3D.new()
			box.size = Vector3(s[k + 4], s[k + 5], s[k + 6])
			shape.shape = box
		shape.transform = Transform3D(Basis.from_euler(Vector3(s[k + 8], s[k + 7], 0.0)), Vector3(s[k + 1], s[k + 2], s[k + 3]))
		body.add_child(shape)
	add_child(body)


func _make_use(u: Dictionary) -> void:
	var it := Interactable.new()
	it.prompt = u["text"]
	it.payload = {"action": u["action"], "poi": u["poi"]}
	it.payload.merge(u["extra"])
	it.mode = &"hunter"
	it.max_distance = 3.2
	it.position = (u["position"] as Vector3) + Vector3(0.0, 0.9, 0.0)
	it.rotation.y = u["yaw"]
	var shape := CollisionShape3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 1.3
	shape.shape = ball
	it.add_child(shape)
	add_child(it)
