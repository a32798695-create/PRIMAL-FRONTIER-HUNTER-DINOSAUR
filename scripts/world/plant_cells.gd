## Keeps the square cells around the eye filled with plants: transforms are computed on worker threads, MultiMeshes are made on the
## main thread, a few per frame. Used once for trees (32 m cells) and once for undergrowth (16 m cells).
class_name PlantCells
extends RefCounted

const MAKE_PER_FRAME := 2
const TASKS := 3


class Cell:
	extends RefCounted
	var key: int
	var middle: Vector3
	var groups: Array[Group] = []


class Group:
	extends RefCounted
	var kind: int
	var count: int
	var buffer: PackedFloat32Array
	var multimesh: RID
	var instance: RID


var cells: Dictionary[int, Cell] = {}
var size_m: float
var reach: float

var _row: int
var _bytes: PackedByteArray
var _first: PackedInt32Array
var _data: WorldData
var _library: PlantLibrary
var _scenario: RID
var _share: float = 1.0
var _under: bool
var _shadow_reach: float = 0.0
var _close: float = 0.0
var _lock := Mutex.new()
var _done: Array[Cell] = []
var _busy: Dictionary[int, int] = {}
var _queue: PackedInt32Array = []
var _eye := Vector2(INF, INF)
var _epoch: int = 0


func _init(data: WorldData, library: PlantLibrary, scenario: RID, bytes: PackedByteArray, first: PackedInt32Array, cell: int, under: bool) -> void:
	_data = data
	_library = library
	_scenario = scenario
	_bytes = bytes
	_first = first
	_under = under
	size_m = float(cell)
	_row = 2048 / cell


## reach: metres around the eye; share: part of the plants that is drawn; shadow_reach: cells nearer than this cast shadows with their meshes
func configure(new_reach: float, share: float, shadow_reach: float, close: float) -> void:
	reach = new_reach
	_share = share
	_shadow_reach = shadow_reach
	_close = close
	clear()


func clear() -> void:
	_epoch += 1
	for task: int in _busy.values():
		WorkerThreadPool.wait_for_task_completion(task)
	_busy.clear()
	_done.clear()
	_queue.clear()
	for c: Cell in cells.values():
		_free_cell(c)
	cells.clear()
	_eye = Vector2(INF, INF)


## Call every frame. at_once: wait until everything around the eye is there (loading screen).
func update(eye: Vector3, at_once: bool = false) -> void:
	var e := Vector2(eye.x, eye.z)
	if e.distance_squared_to(_eye) > size_m * size_m * 0.06:
		_eye = e
		_select()
	_collect()
	_feed()
	while at_once and (not _queue.is_empty() or not _busy.is_empty()):
		for task: int in _busy.values():
			WorkerThreadPool.wait_for_task_completion(task)
		_collect(1000)
		_feed()


func _select() -> void:
	var span := ceili(reach / size_m) + 1
	var cx := floori((_eye.x + 1024.0) / size_m)
	var cz := floori((_eye.y + 1024.0) / size_m)
	for key: int in cells.keys():
		if _distance(key) > reach + size_m * 0.75:
			_free_cell(cells[key])
			cells.erase(key)
	var wanted: Array[Vector2] = []
	for z in range(maxi(cz - span, 0), mini(cz + span + 1, _row)):
		for x in range(maxi(cx - span, 0), mini(cx + span + 1, _row)):
			var key := z * _row + x
			if _first[key + 1] == _first[key]:
				continue
			var d := _distance(key)
			if cells.has(key):
				if _under:
					_detail(cells[key], d)
			elif d < reach and not _busy.has(key):
				wanted.append(Vector2(d, key))
	wanted.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x < b.x)
	_queue.clear()
	for w: Vector2 in wanted:
		_queue.append(int(w.y))


## Distance from the eye to the nearest edge of a cell.
func _distance(key: int) -> float:
	var x0 := (key % _row) * size_m - 1024.0
	var z0 := (key / _row) * size_m - 1024.0
	return Vector2(maxf(maxf(x0 - _eye.x, _eye.x - x0 - size_m), 0.0), maxf(maxf(z0 - _eye.y, _eye.y - z0 - size_m), 0.0)).length()


func _feed() -> void:
	while _busy.size() < TASKS and not _queue.is_empty():
		var key := _queue[0]
		_queue.remove_at(0)
		if not cells.has(key):
			_busy[key] = WorkerThreadPool.add_task(_build.bind(key, _epoch), false, "plants")


## Worker thread: nothing but packed arrays is touched here.
func _build(key: int, epoch: int) -> void:
	var c := Cell.new()
	c.key = key
	var by_kind: Dictionary[int, PackedInt32Array] = {}
	var from := _first[key]
	var to := from + ceili((_first[key + 1] - from) * _share)
	for i in range(from, to):
		var k := _bytes[i * 8 + 4]
		if not by_kind.has(k):
			by_kind[k] = PackedInt32Array()
		by_kind[k].append(i)
	var low := INF
	var high := -INF
	for k: int in by_kind:
		var list := by_kind[k]
		var g := Group.new()
		g.kind = k
		g.count = list.size()
		g.buffer.resize(list.size() * 12)
		var follow := 0.75 if _under else 0.0
		var sink := 0.0 if _under else 0.15
		for i in list.size():
			PlantField.put(g.buffer, i * 12, _bytes, list[i], _data, follow, sink)
			low = minf(low, g.buffer[i * 12 + 7])
			high = maxf(high, g.buffer[i * 12 + 7])
		c.groups.append(g)
	c.middle = Vector3((key % _row + 0.5) * size_m - 1024.0, (low + high) * 0.5, (key / _row + 0.5) * size_m - 1024.0)
	_lock.lock()
	if epoch == _epoch:
		_done.append(c)
	_lock.unlock()


func _collect(limit: int = MAKE_PER_FRAME) -> void:
	for n in limit:
		_lock.lock()
		var c: Cell = _done.pop_front() if not _done.is_empty() else null
		_lock.unlock()
		if c == null:
			return
		WorkerThreadPool.wait_for_task_completion(_busy[c.key])
		_busy.erase(c.key)
		_show(c)


func _show(c: Cell) -> void:
	cells[c.key] = c
	for g: Group in c.groups:
		var kind := _library.kinds[g.kind]
		g.multimesh = RenderingServer.multimesh_create()
		RenderingServer.multimesh_allocate_data(g.multimesh, g.count, RenderingServer.MULTIMESH_TRANSFORM_3D)
		RenderingServer.multimesh_set_mesh(g.multimesh, kind.meshes[1].get_rid())
		RenderingServer.multimesh_set_buffer(g.multimesh, g.buffer)
		g.instance = RenderingServer.instance_create2(g.multimesh, _scenario)
		RenderingServer.instance_geometry_set_material_override(g.instance, kind.materials[1].get_rid())
		RenderingServer.instance_geometry_set_cast_shadows_setting(g.instance, RenderingServer.SHADOW_CASTING_SETTING_OFF)
		RenderingServer.instance_geometry_set_visibility_range(g.instance, 0.0, kind.middle_end + size_m * 0.72 + kind.height * 0.5, 0.0, 0.0, RenderingServer.VISIBILITY_RANGE_FADE_DISABLED)
	if _under:
		_detail(c, _distance(c.key))


## Undergrowth changes its mesh per cell: close cells get the fine one, and only they cast shadows.
func _detail(c: Cell, d: float) -> void:
	for g: Group in c.groups:
		var kind := _library.kinds[g.kind]
		RenderingServer.multimesh_set_mesh(g.multimesh, kind.meshes[0 if d < _close else 1].get_rid())
		RenderingServer.instance_geometry_set_cast_shadows_setting(g.instance, RenderingServer.SHADOW_CASTING_SETTING_ON if d < _shadow_reach else RenderingServer.SHADOW_CASTING_SETTING_OFF)


func _free_cell(c: Cell) -> void:
	for g: Group in c.groups:
		if g.instance.is_valid():
			RenderingServer.free_rid(g.instance)
			RenderingServer.free_rid(g.multimesh)
