## Everything that grows: far trees as lit photographs, middle trees and undergrowth as MultiMesh cells, close trees as single meshes,
## trunks as collision around the focus. The plants themselves were sown offline (PlantField).
class_name Vegetation
extends Node3D

const FAR_CELL := 256
const FAR_ROW := 8
const NEAR_STEP := 1.5
const BODY_CELL := 32.0
const BODY_REACH := 120.0
const TRUNK_HEIGHT := 16.0
const LAYER_WORLD := 1
const LAYER_CAMERA := 512

var library := PlantLibrary.new()
var trees: PlantCells
var under: PlantCells

var _data: WorldData
var _field: PlantField
var _far: Array[RID] = []
var _far_buffers: Array[PackedFloat32Array] = []
var _far_bounds: Array[Vector2] = []
var _near: Dictionary[int, RID] = {}
var _near_wanted: Dictionary[int, bool] = {}
var _near_eye := Vector2(INF, INF)
var _mesh_shadows: bool = true
var _bodies: Dictionary[int, RID] = {}
var _body_eye := Vector2(INF, INF)
var _body_queue: PackedInt32Array = []
var _trunk_shapes: Dictionary[int, RID] = {}


func setup(data: WorldData, field: PlantField) -> void:
	_data = data
	_field = field
	library.setup()
	trees = PlantCells.new(data, library, get_world_3d().scenario, field.trees, field.tree_cells, PlantField.TREE_CELL, false)
	under = PlantCells.new(data, library, get_world_3d().scenario, field.under, field.under_cells, PlantField.UNDER_CELL, true)
	_make_far()
	apply_graphics()


func apply_graphics() -> void:
	library.apply_graphics()
	var level: int = Settings.graphics(&"vegetation_shadows")
	var scale: float = Settings.graphics(&"lod_scale")
	_mesh_shadows = level >= 2
	library.impostor.set_shader_parameter(&"mesh_shadow", 1.0 if _mesh_shadows else 0.0)
	trees.configure(library.farthest(false, false), 1.0, 0.0, 0.0)
	under.configure(library.farthest(false, true), Settings.graphics(&"vegetation_amount"), [0.0, 0.0, 10.0, 22.0][level], PlantLibrary.UNDER_NEAR_M * scale)
	var view := float(Settings.graphics(&"view_distance_m"))
	for i in range(0, _far.size(), 2):
		RenderingServer.instance_geometry_set_visibility_range(_far[i], 0.0, view + FAR_CELL * 0.75, 0.0, 0.0, RenderingServer.VISIBILITY_RANGE_FADE_DISABLED)
		RenderingServer.instance_geometry_set_cast_shadows_setting(_far[i], RenderingServer.SHADOW_CASTING_SETTING_ON if level > 0 else RenderingServer.SHADOW_CASTING_SETTING_OFF)
	_clear_near()


func update(eye: Vector3, focus: Vector3, at_once: bool = false) -> void:
	trees.update(eye, at_once)
	under.update(eye, at_once)
	var e := Vector2(eye.x, eye.z)
	if at_once or e.distance_squared_to(_near_eye) > NEAR_STEP * NEAR_STEP:
		_near_eye = e
		_pick_near()
	_update_bodies(Vector2(focus.x, focus.z), at_once)


## Trunks near a point as (x, z, radius).
func trunks_near(x: float, z: float, r: float, out: PackedVector3Array) -> void:
	var row := PlantField.SOLID_ROW
	var size := float(PlantField.SOLID_CELL)
	var reach := r + 3.0
	for cz in range(clampi(int((z - reach + 1024.0) / size), 0, row - 1), clampi(int((z + reach + 1024.0) / size), 0, row - 1) + 1):
		for cx in range(clampi(int((x - reach + 1024.0) / size), 0, row - 1), clampi(int((x + reach + 1024.0) / size), 0, row - 1) + 1):
			var key := cz * row + cx
			for i in range(_field.trunk_cells[key], _field.trunk_cells[key + 1]):
				var t := _field.trunks[i]
				var dx := t.x - x
				var dz := t.y - z
				var d := r + t.z
				if dx * dx + dz * dz < d * d:
					out.append(t)


func _make_far() -> void:
	_far_buffers.resize(FAR_ROW * FAR_ROW)
	_far_bounds.resize(FAR_ROW * FAR_ROW)
	var task := WorkerThreadPool.add_group_task(_fill_far, FAR_ROW * FAR_ROW, 3, true, "far trees")
	WorkerThreadPool.wait_for_group_task_completion(task)
	var quad := ArrayMesh.new()
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, -1, 0), Vector3(1, -1, 0), Vector3(-1, 1, 0), Vector3(1, 1, 0)])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 1, 2, 3])
	quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	set_meta(&"quad", quad)
	for c in FAR_ROW * FAR_ROW:
		var buffer := _far_buffers[c]
		if buffer.is_empty():
			continue
		var mm := RenderingServer.multimesh_create()
		RenderingServer.multimesh_allocate_data(mm, buffer.size() / 16, RenderingServer.MULTIMESH_TRANSFORM_3D, false, true)
		RenderingServer.multimesh_set_mesh(mm, quad.get_rid())
		RenderingServer.multimesh_set_buffer(mm, buffer)
		var inst := RenderingServer.instance_create2(mm, get_world_3d().scenario)
		RenderingServer.instance_geometry_set_material_override(inst, library.impostor.get_rid())
		var b := _far_bounds[c]
		RenderingServer.instance_set_custom_aabb(inst, AABB(Vector3((c % FAR_ROW) * 256.0 - 1032.0, b.x - 2.0, (c / FAR_ROW) * 256.0 - 1032.0), Vector3(272.0, b.y - b.x + 70.0, 272.0)))
		_far.append(inst)
		_far.append(mm)
	_far_buffers.clear()


## Worker threads: transforms and plant numbers of all trees in one far cell.
func _fill_far(c: int) -> void:
	var per := FAR_CELL / PlantField.TREE_CELL
	var out := PackedFloat32Array()
	var one := PackedFloat32Array()
	one.resize(12)
	var bounds := Vector2(INF, -INF)
	for z in per:
		for x in per:
			var key := ((c / FAR_ROW) * per + z) * PlantField.TREE_ROW + (c % FAR_ROW) * per + x
			for i in range(_field.tree_cells[key], _field.tree_cells[key + 1]):
				PlantField.put(one, 0, _field.trees, i, _data, 0.0, 0.15)
				out.append_array(one)
				out.append_array([float(_field.trees[i * 8 + 4]), 0.0, 0.0, 0.0])
				bounds = Vector2(minf(bounds.x, one[7]), maxf(bounds.y, one[7]))
	_far_buffers[c] = out
	_far_bounds[c] = bounds


func _pick_near() -> void:
	_near_wanted.clear()
	var reach := library.farthest(true, false)
	for c: PlantCells.Cell in trees.cells.values():
		if Vector2(c.middle.x - _near_eye.x, c.middle.z - _near_eye.y).length() > reach + 23.0:
			continue
		for n in c.groups.size():
			var g := c.groups[n]
			var kind := library.kinds[g.kind]
			var r := kind.near_end + NEAR_STEP
			for i in g.count:
				var dx := g.buffer[i * 12 + 3] - _near_eye.x
				var dz := g.buffer[i * 12 + 11] - _near_eye.y
				if dx * dx + dz * dz < r * r:
					var id := (c.key << 16) | (n << 10) | i
					_near_wanted[id] = true
					if not _near.has(id):
						_near[id] = _make_near(g, i, kind)
	for id: int in _near.keys():
		if not _near_wanted.has(id):
			RenderingServer.free_rid(_near[id])
			_near.erase(id)


func _make_near(g: PlantCells.Group, i: int, kind: PlantLibrary.Kind) -> RID:
	var b := g.buffer
	var o := i * 12
	var inst := RenderingServer.instance_create2(kind.meshes[0].get_rid(), get_world_3d().scenario)
	RenderingServer.instance_geometry_set_material_override(inst, kind.materials[0].get_rid())
	RenderingServer.instance_set_transform(inst, Transform3D(Vector3(b[o], b[o + 4], b[o + 8]), Vector3(b[o + 1], b[o + 5], b[o + 9]), Vector3(b[o + 2], b[o + 6], b[o + 10]), Vector3(b[o + 3], b[o + 7], b[o + 11])))
	RenderingServer.instance_geometry_set_cast_shadows_setting(inst, RenderingServer.SHADOW_CASTING_SETTING_ON if _mesh_shadows else RenderingServer.SHADOW_CASTING_SETTING_OFF)
	return inst


func _clear_near() -> void:
	for id: int in _near:
		RenderingServer.free_rid(_near[id])
	_near.clear()
	_near_eye = Vector2(INF, INF)


func _update_bodies(focus: Vector2, at_once: bool) -> void:
	if focus.distance_squared_to(_body_eye) > 64.0:
		_body_eye = focus
		var span := ceili(BODY_REACH / BODY_CELL)
		var c := Vector2i(floori((focus.x + 1024.0) / BODY_CELL), floori((focus.y + 1024.0) / BODY_CELL))
		for key: int in _bodies.keys():
			var at := Vector2((key % 64 + 0.5) * BODY_CELL - 1024.0, (key / 64 + 0.5) * BODY_CELL - 1024.0)
			if at.distance_to(focus) > BODY_REACH + BODY_CELL * 1.5:
				PhysicsServer3D.free_rid(_bodies[key])
				_bodies.erase(key)
		var wanted: Array[Vector2] = []
		for z in range(maxi(c.y - span, 0), mini(c.y + span + 1, 64)):
			for x in range(maxi(c.x - span, 0), mini(c.x + span + 1, 64)):
				var at := Vector2((x + 0.5) * BODY_CELL - 1024.0, (z + 0.5) * BODY_CELL - 1024.0)
				var d := at.distance_to(focus)
				if d < BODY_REACH + BODY_CELL * 0.5 and not _bodies.has(z * 64 + x):
					wanted.append(Vector2(d, z * 64 + x))
		wanted.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x < b.x)
		_body_queue.clear()
		for w: Vector2 in wanted:
			_body_queue.append(int(w.y))
	while not _body_queue.is_empty():
		var key := _body_queue[0]
		_body_queue.remove_at(0)
		_bodies[key] = _make_body(key)
		if not at_once:
			break


func _make_body(key: int) -> RID:
	var body := PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(body, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_set_collision_layer(body, LAYER_WORLD | LAYER_CAMERA)
	PhysicsServer3D.body_set_collision_mask(body, 0)
	for s in 4:
		var cell := ((key / 64) * 2 + (s >> 1)) * PlantField.SOLID_ROW + (key % 64) * 2 + (s & 1)
		for i in range(_field.trunk_cells[cell], _field.trunk_cells[cell + 1]):
			var t := _field.trunks[i]
			PhysicsServer3D.body_add_shape(body, _trunk_shape(t.z), Transform3D(Basis.IDENTITY, Vector3(t.x, _data.height(t.x, t.y) + TRUNK_HEIGHT * 0.5 - 1.0, t.y)))
	PhysicsServer3D.body_set_space(body, get_world_3d().space)
	return body


func _trunk_shape(radius: float) -> RID:
	var key := ceili(radius * 20.0)
	if not _trunk_shapes.has(key):
		var shape := PhysicsServer3D.cylinder_shape_create()
		PhysicsServer3D.shape_set_data(shape, {"radius": key * 0.05, "height": TRUNK_HEIGHT})
		_trunk_shapes[key] = shape
	return _trunk_shapes[key]


func _exit_tree() -> void:
	if trees == null:
		return
	trees.clear()
	under.clear()
	_clear_near()
	for rid: RID in _far:
		RenderingServer.free_rid(rid)
	for body: RID in _bodies.values():
		PhysicsServer3D.free_rid(body)
	for shape: RID in _trunk_shapes.values():
		PhysicsServer3D.free_rid(shape)
