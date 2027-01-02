## Draws the land: a quadtree of square patches that all share one grid mesh. The vertex shader lifts the grid from the height
## texture and slides every vertex towards the next coarser level, so there are neither cracks nor pops.
class_name TerrainRenderer
extends Node3D

const HALF := 1024.0
const SIZE := 2048
## Patches are chosen again after the camera moved this far; the shader's morph zone ends 6 m earlier for the same reason.
const RESELECT_M := 4.0
## Per terrain level: cells along a patch edge and metres covered by 1 m cells.
const QUADS: Array[int] = [16, 16, 32, 32]
const REACH: Array[float] = [52.0, 64.0, 104.0, 148.0]
const SHADERS := "res://assets/shaders/environment/terrain_%d.gdshader"
const TEX := "res://assets/textures/environment/terrain/"

var material: ShaderMaterial = ShaderMaterial.new()

var _data: WorldData
var _quads: int = 32
var _reach: float = 104.0
var _level: int = -1
var _mesh: ArrayMesh
var _top: int = 6
var _eye := Vector2(INF, INF)
var _shown: Dictionary[int, RID] = {}
var _wanted: Dictionary[int, bool] = {}
var _spare: Array[RID] = []
## Lowest and highest ground per patch: one array per level of 32 m, 64 m, ... blocks.
var _ranges: Array[PackedFloat32Array] = []


func setup(data: WorldData, height_texture: Texture2D, water_texture: Texture2D) -> void:
	_data = data
	_build_ranges()
	material.set_shader_parameter(&"height_map", height_texture)
	material.set_shader_parameter(&"water_map", water_texture)
	material.set_shader_parameter(&"land_normal", load(TEX + "land_normal.png"))
	material.set_shader_parameter(&"land_tint", load(TEX + "land_tint.webp"))
	for i in 3:
		material.set_shader_parameter(StringName("splat_%d" % i), load(TEX + "splat_%d.webp" % i))
	material.set_shader_parameter(&"ground_albedo", load(TEX + "ground_albedo.webp"))
	material.set_shader_parameter(&"ground_shape", load(TEX + "ground_normal_rough.jpg"))
	apply_graphics()


func apply_graphics() -> void:
	var level: int = Settings.graphics(&"terrain_detail")
	material.set_shader_parameter(&"shadow_distance", float(Settings.graphics(&"shadow_distance_m")))
	material.set_shader_parameter(&"forest_distance", float(Settings.graphics(&"view_distance_m")))
	if level == _level:
		return
	_level = level
	material.shader = load(SHADERS % level)
	_reach = REACH[level]
	material.set_shader_parameter(&"lod_range", _reach)
	_clear()
	_quads = QUADS[level]
	_top = roundi(log(float(SIZE) / _quads) / log(2.0))
	_mesh = _grid(_quads)
	_mesh.surface_set_material(0, material)
	_eye = Vector2(INF, INF)


## Call every frame with the camera position.
func update(eye: Vector3) -> void:
	var e := Vector2(eye.x, eye.z)
	if e.distance_squared_to(_eye) < RESELECT_M * RESELECT_M:
		return
	_eye = e
	_wanted.clear()
	_select(0, 0, _top)
	for key: int in _shown.keys():
		if not _wanted.has(key):
			var old: RID = _shown[key]
			RenderingServer.instance_set_visible(old, false)
			_spare.append(old)
			_shown.erase(key)
	for key: int in _wanted:
		if not _shown.has(key):
			_shown[key] = _place(key)


func patch_count() -> int:
	return _shown.size()


func _select(ix: int, iz: int, lod: int) -> void:
	var size := float(_quads << lod)
	var x0 := ix * size - HALF
	var z0 := iz * size - HALF
	var dx := maxf(maxf(x0 - _eye.x, _eye.x - x0 - size), 0.0)
	var dz := maxf(maxf(z0 - _eye.y, _eye.y - z0 - size), 0.0)
	if lod > 0:
		var r := _reach * (1 << (lod - 1))
		if dx * dx + dz * dz < r * r:
			for i in 4:
				_select(ix * 2 + (i & 1), iz * 2 + (i >> 1), lod - 1)
			return
	_wanted[(lod << 20) | (ix << 10) | iz] = true


func _place(key: int) -> RID:
	var lod := key >> 20
	var ix := (key >> 10) & 1023
	var iz := key & 1023
	var cell := float(1 << lod)
	var size := _quads * cell
	var rid: RID
	if _spare.is_empty():
		rid = RenderingServer.instance_create2(_mesh.get_rid(), get_world_3d().scenario)
		RenderingServer.instance_geometry_set_cast_shadows_setting(rid, RenderingServer.SHADOW_CASTING_SETTING_ON)
	else:
		rid = _spare.pop_back()
		RenderingServer.instance_set_visible(rid, true)
	RenderingServer.instance_set_transform(rid, Transform3D(Basis.from_scale(Vector3(cell, 1.0, cell)), Vector3(ix * size - HALF, 0.0, iz * size - HALF)))
	var low_high := _range_of(ix, iz, int(size))
	RenderingServer.instance_set_custom_aabb(rid, AABB(Vector3(0.0, low_high.x - 0.5, 0.0), Vector3(_quads, low_high.y - low_high.x + 1.0, _quads)))
	return rid


func _range_of(ix: int, iz: int, size: int) -> Vector2:
	var level := 0
	while size > WorldData.BLOCK:
		size >>= 1
		level += 1
	var shrink := WorldData.BLOCK / size
	var n := (SIZE / WorldData.BLOCK) >> level
	var i := ((iz / shrink) * n + ix / shrink) * 2
	return Vector2(_ranges[level][i], _ranges[level][i + 1])


func _build_ranges() -> void:
	_ranges = [_data.block_range]
	var n := SIZE / WorldData.BLOCK
	while n > 1:
		var fine := _ranges[-1]
		var half := n / 2
		var coarse := PackedFloat32Array()
		coarse.resize(half * half * 2)
		for z in half:
			for x in half:
				var a := (z * 2 * n + x * 2) * 2
				var b := a + n * 2
				var o := (z * half + x) * 2
				coarse[o] = minf(minf(fine[a], fine[a + 2]), minf(fine[b], fine[b + 2]))
				coarse[o + 1] = maxf(maxf(fine[a + 1], fine[a + 3]), maxf(fine[b + 1], fine[b + 3]))
		_ranges.append(coarse)
		n = half


## Flat grid with the same diagonal as the collision shape: triangles (00, 10, 01) and (10, 11, 01).
func _grid(quads: int) -> ArrayMesh:
	var side := quads + 1
	var points := PackedVector3Array()
	var uv := PackedVector2Array()
	for z in side:
		for x in side:
			points.append(Vector3(x, 0.0, z))
			uv.append(Vector2(x, z))
	var index := PackedInt32Array()
	for z in quads:
		for x in quads:
			var a := z * side + x
			index.append_array([a, a + 1, a + side, a + 1, a + side + 1, a + side])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _clear() -> void:
	for key: int in _shown:
		RenderingServer.free_rid(_shown[key])
	for rid: RID in _spare:
		RenderingServer.free_rid(rid)
	_shown.clear()
	_spare.clear()


func _exit_tree() -> void:
	_clear()
