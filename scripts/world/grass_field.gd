## Grass around the camera: three rings of square patches that share one mesh each. All blade logic is in grass.gdshader.
class_name GrassField
extends Node3D

const SHADER := "res://assets/shaders/environment/grass.gdshader"
const STEP := 2.0
## From the feet to the edge of the grass: patch size, end of the ring (share of the whole distance, least, most metres), segments per blade, width.
const RINGS: Array[Dictionary] = [
	{"patch": 5.0, "end": 0.16, "least": 4.5, "most": 15.0, "segments": 2, "width": 0.0095},
	{"patch": 8.0, "end": 0.42, "least": 9.0, "most": 38.0, "segments": 1, "width": 0.017},
	{"patch": 16.0, "end": 1.0, "least": 0.0, "most": 1000.0, "segments": 1, "width": 0.030},
]
## Blades per square metre of each ring for LOW..ULTRA
const DENSITY: Array[Array] = [[14.0, 36.0, 66.0, 100.0], [6.0, 13.0, 24.0, 36.0], [2.2, 4.2, 7.0, 10.0]]


class Ring:
	extends RefCounted
	var patch: float
	var mesh: ArrayMesh
	var material: ShaderMaterial
	var inner: float
	var outer: float
	var shown: Dictionary[Vector2i, RID] = {}
	var spare: Array[RID] = []


var _data: WorldData
var _height: Texture2D
var _rings: Array[Ring] = []
var _eye := Vector2(INF, INF)


func setup(data: WorldData, height_texture: Texture2D) -> void:
	_data = data
	_height = height_texture
	apply_graphics()


func apply_graphics() -> void:
	_clear()
	_rings.clear()
	var far := float(Settings.graphics(&"grass_distance_m"))
	var level := clampi(Settings.graphics(&"terrain_detail"), 0, 3)
	var amount: float = Settings.graphics(&"vegetation_amount")
	var inner := 0.0
	for i in RINGS.size():
		var d := RINGS[i]
		var outer := clampf(far * float(d["end"]), float(d["least"]), float(d["most"]))
		var r := _make_ring(d["patch"], DENSITY[i][level], d["segments"], inner, outer, d["width"], amount)
		var from := Vector2(-2.0, -1.0) if i == 0 else Vector2(inner * 0.64, inner * 0.96)
		r.material.set_shader_parameter(&"ring", Vector4(from.x, from.y, outer * 0.70, outer))
		_rings.append(r)
		inner = outer


func update(eye: Vector3) -> void:
	var e := Vector2(eye.x, eye.z)
	if e.distance_squared_to(_eye) < STEP * STEP:
		return
	_eye = e
	for r: Ring in _rings:
		_place(r)


func _place(r: Ring) -> void:
	var wanted: Dictionary[Vector2i, bool] = {}
	var span := ceili(r.outer / r.patch)
	var c := Vector2i(floori(_eye.x / r.patch), floori(_eye.y / r.patch))
	for z in range(c.y - span, c.y + span + 1):
		for x in range(c.x - span, c.x + span + 1):
			var x0 := x * r.patch
			var z0 := z * r.patch
			if absf(x0 + r.patch * 0.5) > 1016.0 or absf(z0 + r.patch * 0.5) > 1016.0:
				continue
			var dx := maxf(maxf(x0 - _eye.x, _eye.x - x0 - r.patch), 0.0)
			var dz := maxf(maxf(z0 - _eye.y, _eye.y - z0 - r.patch), 0.0)
			if dx * dx + dz * dz > r.outer * r.outer:
				continue
			# patches that lie completely inside the closer ring are not needed
			var fx := maxf(absf(x0 - _eye.x), absf(x0 + r.patch - _eye.x))
			var fz := maxf(absf(z0 - _eye.y), absf(z0 + r.patch - _eye.y))
			if fx * fx + fz * fz < r.inner * r.inner * 0.36:
				continue
			wanted[Vector2i(x, z)] = true
	for at: Vector2i in r.shown.keys():
		if not wanted.has(at):
			RenderingServer.instance_set_visible(r.shown[at], false)
			r.spare.append(r.shown[at])
			r.shown.erase(at)
	for at: Vector2i in wanted:
		if not r.shown.has(at):
			r.shown[at] = _put(r, at)


func _put(r: Ring, at: Vector2i) -> RID:
	var rid: RID
	if r.spare.is_empty():
		rid = RenderingServer.instance_create2(r.mesh.get_rid(), get_world_3d().scenario)
		RenderingServer.instance_geometry_set_material_override(rid, r.material.get_rid())
		RenderingServer.instance_geometry_set_cast_shadows_setting(rid, RenderingServer.SHADOW_CASTING_SETTING_OFF)
	else:
		rid = r.spare.pop_back()
		RenderingServer.instance_set_visible(rid, true)
	var x0 := at.x * r.patch
	var z0 := at.y * r.patch
	RenderingServer.instance_set_transform(rid, Transform3D(Basis.IDENTITY, Vector3(x0, 0.0, z0)))
	var low := INF
	var high := -INF
	for z in 3:
		for x in 3:
			var h := _data.height(x0 + x * r.patch * 0.5, z0 + z * r.patch * 0.5)
			low = minf(low, h)
			high = maxf(high, h)
	RenderingServer.instance_set_custom_aabb(rid, AABB(Vector3(-0.5, low - 2.0, -0.5), Vector3(r.patch + 1.0, high - low + 5.0, r.patch + 1.0)))
	return rid


func _make_ring(patch: float, density: float, segments: int, inner: float, outer: float, width: float, amount: float) -> Ring:
	var r := Ring.new()
	r.patch = patch
	r.inner = inner
	r.outer = outer
	r.mesh = _patch_mesh(patch, int(patch * patch * density), segments)
	r.material = ShaderMaterial.new()
	r.material.shader = load(SHADER)
	r.material.set_shader_parameter(&"height_map", _height)
	r.material.set_shader_parameter(&"grass_map", load("res://assets/textures/environment/terrain/grass.webp"))
	r.material.set_shader_parameter(&"land_tint", load("res://assets/textures/environment/terrain/land_tint.webp"))
	r.material.set_shader_parameter(&"blade_width", width)
	r.material.set_shader_parameter(&"share", lerpf(0.75, 1.15, amount))
	return r


func _patch_mesh(patch: float, blades: int, segments: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 99 + segments
	var points := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var index := PackedInt32Array()
	var side := ceili(sqrt(float(blades)))
	for n in blades:
		var root := Vector3((n % side + rng.randf()) / side * patch, 0.0, (n / side + rng.randf()) / ceilf(float(blades) / side) * patch)
		var fate := Vector2(rng.randf(), rng.randf())
		var base := points.size()
		for s in segments:
			for e: float in [-1.0, 1.0]:
				points.append(root)
				uv.append(Vector2(e, float(s) / segments))
				uv2.append(fate)
		points.append(root)
		uv.append(Vector2(0.0, 1.0))
		uv2.append(fate)
		for s in segments - 1:
			var i := base + s * 2
			index.append_array([i, i + 1, i + 2, i + 1, i + 3, i + 2])
		index.append_array([base + segments * 2 - 2, base + segments * 2 - 1, base + segments * 2])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _clear() -> void:
	for r: Ring in _rings:
		for rid: RID in r.shown.values():
			RenderingServer.free_rid(rid)
		for rid: RID in r.spare:
			RenderingServer.free_rid(rid)
		r.shown.clear()
		r.spare.clear()
	_eye = Vector2(INF, INF)


func _exit_tree() -> void:
	_clear()
	_rings.clear()
