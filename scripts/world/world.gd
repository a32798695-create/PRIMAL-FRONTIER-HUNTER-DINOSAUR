## The real world: loads the land, builds what stands on it and streams everything around the focus node.
## Answers every WorldBase question from WorldData, independent of what is loaded or visible at the moment.
class_name World
extends WorldBase

const BENDERS: Array[StringName] = [&"grass_bender_0", &"grass_bender_1", &"grass_bender_2", &"grass_bender_3"]

## The land is read on first use: the game asks for places and heights before build() to choose where to start.
var data: WorldData:
	get:
		if data == null:
			data = load("res://data/world/land.res")
			data.prepare()
			_index_pois()
		return data
var sky: SkyDirector
var terrain: TerrainRenderer
var ground: TerrainCollision
var water: WaterSurfaces
var places: BuiltPlaces
var caves: Caves
var vegetation: Vegetation
var grass: GrassField

var _focus: Node3D
var _focus_point := Vector3.ZERO
var _ground_done: bool = false
var _pois_by_kind: Dictionary[StringName, Array] = {}
var _all_pois: Array[Dictionary] = []


func build(focus: Vector3) -> void:
	_focus_point = focus
	await _step(0.02, "Reading the land")
	RenderingServer.global_shader_parameter_set(&"canopy_map", load("res://assets/textures/environment/terrain/canopy.webp"))
	sky = SkyDirector.new()
	sky.name = "Sky"
	add_child(sky)
	await _step(0.15, "Shaping hills and valleys")
	terrain = TerrainRenderer.new()
	terrain.name = "Terrain"
	add_child(terrain)
	var heights := ImageTexture.create_from_image(data.height_image())
	terrain.setup(data, heights, ImageTexture.create_from_image(data.water_image()))
	ground = TerrainCollision.new()
	ground.name = "Ground"
	add_child(ground)
	ground.setup(data)
	ground.build_near(focus, 200.0)
	terrain.update(focus)
	await _step(0.3, "Filling the river")
	water = WaterSurfaces.new()
	water.name = "Water"
	add_child(water)
	water.setup(heights)
	await _step(0.35, "Pitching the camps")
	places = BuiltPlaces.new()
	places.name = "Places"
	add_child(places)
	places.setup(load("res://data/world/places.res"))
	caves = Caves.new()
	caves.name = "Caves"
	add_child(caves)
	caves.setup(load("res://data/world/caves.res"))
	await _step(0.4, "Growing the forest")
	vegetation = Vegetation.new()
	vegetation.name = "Vegetation"
	add_child(vegetation)
	vegetation.setup(data, load("res://data/world/plant_field.res"))
	await _step(0.7, "Planting ferns")
	vegetation.update(focus, focus, true)
	grass = GrassField.new()
	grass.name = "Grass"
	add_child(grass)
	grass.setup(data, heights)
	grass.update(focus)
	Settings.graphics_changed.connect(_on_graphics_changed)
	await _step(1.0, "")
	is_world_ready = true
	world_ready.emit()


func set_focus_node(node: Node3D) -> void:
	_focus = node


func _process(delta: float) -> void:
	if not is_world_ready:
		return
	if is_instance_valid(_focus) and _focus.is_inside_tree():
		_focus_point = _focus.global_position
	var cam := get_viewport().get_camera_3d()
	var eye := cam.global_position if cam != null else _focus_point
	terrain.update(eye)
	vegetation.update(eye, _focus_point)
	grass.update(eye)
	places.update(eye, delta)
	_update_benders(eye)
	if not _ground_done:
		_ground_done = not ground.build_next()


func world_rect() -> Rect2:
	return Rect2(-1024.0, -1024.0, 2048.0, 2048.0)


func height(x: float, z: float) -> float:
	return data.height(x, z)


func normal(x: float, z: float) -> Vector3:
	return data.normal(x, z)


func territory(x: float, z: float) -> StringName:
	return data.territory(x, z)


func surface(x: float, z: float) -> StringName:
	return data.surface(x, z)


func water_height(x: float, z: float) -> float:
	return data.water_height(x, z)


func cover(x: float, z: float) -> float:
	return data.cover(x, z)


func obstacles_near(x: float, z: float, radius: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	vegetation.trunks_near(x, z, radius, out)
	places.circles_near(x, z, radius, out)
	return out


func map_texture() -> Texture2D:
	return load("res://assets/textures/environment/terrain/map.webp")


func pois(kind: StringName = &"") -> Array[Dictionary]:
	if data == null:
		return []
	if kind == &"":
		return _all_pois
	var out: Array[Dictionary] = []
	out.assign(_pois_by_kind.get(kind, []))
	return out


func _index_pois() -> void:
	_all_pois.assign(data.pois)
	for p: Dictionary in _all_pois:
		var k: StringName = p["kind"]
		if not _pois_by_kind.has(k):
			_pois_by_kind[k] = []
		_pois_by_kind[k].append(p)


## Hands the four nearest bodies of group "grass_benders" to the grass and fern shaders.
func _update_benders(eye: Vector3) -> void:
	var near: Array[Node3D] = []
	for n: Node in get_tree().get_nodes_in_group(&"grass_benders"):
		if n is Node3D and (n as Node3D).global_position.distance_squared_to(eye) < 3600.0:
			near.append(n)
	if near.size() > 4:
		near.sort_custom(func(a: Node3D, b: Node3D) -> bool: return a.global_position.distance_squared_to(eye) < b.global_position.distance_squared_to(eye))
	for i in 4:
		var v := Vector4(0.0, -9999.0, 0.0, 0.0)
		if i < near.size():
			var p := near[i].global_position
			var r: float = near[i].get_meta(&"bend_radius", 0.0)
			if r <= 0.0:
				r = float(near[i].call(&"get_body_radius")) * 1.3 if near[i].has_method(&"get_body_radius") else 0.8
			v = Vector4(p.x, p.y, p.z, r)
		RenderingServer.global_shader_parameter_set(BENDERS[i], v)


func _step(ratio: float, label: String) -> void:
	load_progress.emit(ratio, label)
	await get_tree().process_frame


func _on_graphics_changed() -> void:
	sky.apply_graphics()
	terrain.apply_graphics()
	water.apply_graphics()
	places.apply_graphics()
	caves.apply_graphics()
	vegetation.apply_graphics()
	grass.apply_graphics()
