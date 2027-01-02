## Footprints of animals and people: draws them in one call, lets them age with time and rain, and lets the hunter read them.
##
## Every source (an animal) owns a limited number of prints, so a busy herd never erases the trail of the animal the player follows.
class_name TrackSystem
extends Node3D

const MAX_PRINTS := 1700
## Prints per animal and per old trail.
const PER_SOURCE := 64
const PER_TRAIL := 96
## Quad edge compared with the length of the foot; the atlas leaves a border for pushed up soil.
const QUAD := 1.5
const CELLS := {
	&"velociraptor": 0, &"dilophosaurus": 1, &"pachycephalosaurus": 2, &"parasaurolophus": 3, &"stegosaurus": 4, &"triceratops": 5, &"carnotaurus": 6,
	&"allosaurus": 7, &"ankylosaurus": 8, &"spinosaurus": 9, &"tyrannosaurus_rex": 10, &"brachiosaurus": 11, &"human": 12,
}
const CELL_DRAG := 13
const CELL_REST := 14
const CELL_DUG := 15
## Strength, lifetime in seconds, colour of the opened soil. Rock, wood and water keep nothing.
const SURFACES := {
	&"mud": [1.0, 1500.0, Color(0.165, 0.125, 0.085)], &"sand": [0.85, 900.0, Color(0.50, 0.41, 0.28)], &"dirt": [0.85, 1100.0, Color(0.255, 0.185, 0.12)],
	&"leaves": [0.66, 750.0, Color(0.20, 0.14, 0.085)], &"grass": [0.62, 650.0, Color(0.165, 0.155, 0.075)], &"gravel": [0.42, 500.0, Color(0.33, 0.30, 0.26)],
}
## Rain wipes tracks away this many times faster.
const RAIN_WEAR := 7.0
const NEAR := 60.0
const SCAN_INTERVAL := 0.2
const PICK_RADIUS := 1.5
const MARK_TIME := 70.0
const CELL_SIZE := 4.0
const COMPASS: Array[String] = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]

## Wear clock in seconds.
var clock: float = 0.0

var _mesh := MultiMeshInstance3D.new()
var _material := ShaderMaterial.new()
var _slots: Array[TrackPrint] = []
var _free: PackedInt32Array = []
## Order of birth of the occupied slots, oldest first.
var _order: Array[TrackPrint] = []
var _grid: Dictionary = {}
## source instance id -> trail number; trail number -> Array[TrackPrint]
var _trail_of: Dictionary = {}
var _trails: Dictionary = {}
var _skip: Dictionary = {}
var _next_trail: int = 0
var _pick := Interactable.new()
var _picked: TrackPrint
var _scan_in: float = 0.0
var _marked: int = -1
var _marked_left: float = 0.0
var _scent: float = 0.0
var _scent_goal: float = 0.0


func _ready() -> void:
	_material.shader = preload("res://assets/shaders/weapons/track.gdshader")
	_material.set_shader_parameter(&"prints", preload("res://assets/textures/weapons/tracks.png"))
	_material.render_priority = -8
	var quad := PlaneMesh.new()
	quad.size = Vector2.ONE
	quad.material = _material
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = MAX_PRINTS
	mm.custom_aabb = AABB(Vector3(-2048, -200, -2048), Vector3(4096, 800, 4096))
	_mesh.multimesh = mm
	_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_mesh)
	_slots.resize(MAX_PRINTS)
	for i in range(MAX_PRINTS - 1, -1, -1):
		_free.append(i)
		mm.set_instance_custom_data(i, Color(0, 0, 0, 0))
	_pick.prompt = "Read track"
	_pick.icon = &"track"
	_pick.hold_time = 0.45
	_pick.max_distance = 3.2
	_pick.mode = Game.MODE_HUNTER
	_pick.enabled = false
	_pick.precedence = -1
	_pick.interacted.connect(func(_by: Node3D) -> void: inspect(_picked))
	add_child(_pick)
	Events.footprint_made.connect(_on_footprint)
	Events.dino_sense_changed.connect(func(active: bool) -> void: _scent_goal = 1.0 if active else 0.0)


func _process(delta: float) -> void:
	clock += delta * (1.0 + RAIN_WEAR * Climate.rain)
	_marked_left = maxf(_marked_left - delta, 0.0)
	_scent = move_toward(_scent, _scent_goal, delta * 2.5)
	_material.set_shader_parameter(&"now", clock)
	_material.set_shader_parameter(&"scent", _scent)
	_material.set_shader_parameter(&"marked", smoothstep(0.0, 6.0, _marked_left))
	if _marked_left <= 0.0 and _marked >= 0:
		_marked = -1
		Game.clear_marker(&"trail")
	_scan_in -= delta
	if _scan_in <= 0.0:
		_scan_in = SCAN_INTERVAL
		_drop_expired()
		_scan()


# --- making prints --------------------------------------------------------------------------------

func _on_footprint(at: Vector3, yaw: float, species: StringName, size: float, source: Node) -> void:
	if not is_instance_valid(source):
		return
	var id := source.get_instance_id()
	# animals far away leave every third print only: enough to follow, a third of the work
	if Game.has_player() and at.distance_to(Game.player_position()) > NEAR:
		_skip[id] = int(_skip.get(id, 0)) + 1
		if int(_skip[id]) % 3 != 0:
			return
	var wounded: bool = source.has_method(&"is_alive") and &"max_health" in source and float(source.get(&"health")) < float(source.get(&"max_health")) * 0.8
	if not _trail_of.has(id):
		_trail_of[id] = new_trail()
		source.tree_exited.connect(func() -> void: _trail_of.erase(id), CONNECT_ONE_SHOT)
	add_print(at, yaw, species, size, _trail_of[id], 0.0, wounded, PER_SOURCE)


## Number for a new chain of prints. Numbers repeat after 250 trails, long after the first ones have faded.
func new_trail() -> int:
	_next_trail = _next_trail % 250 + 1
	for p: TrackPrint in (_trails.get(_next_trail, []) as Array).duplicate():
		_remove(p)
	_trails[_next_trail] = []
	return _next_trail


## age: seconds the print is already old. Returns null where the ground keeps no print.
func add_print(at: Vector3, yaw: float, species: StringName, size: float, trail: int, age: float = 0.0, wounded: bool = false, quota: int = PER_TRAIL, cell: int = -1) -> TrackPrint:
	var ground: Array = SURFACES.get(WorldInfo.surface(at.x, at.z), [])
	if ground.is_empty() or WorldInfo.water_depth(at.x, at.z) > 0.05 or age >= float(ground[1]):
		return null
	var list: Array = _trails.get_or_add(trail, [])
	if list.size() >= quota:
		_remove(list[0])
	if _free.is_empty():
		_remove(_order[0])
	var p := TrackPrint.new()
	p.slot = _free[_free.size() - 1]
	_free.remove_at(_free.size() - 1)
	p.position = Vector3(at.x, WorldInfo.height(at.x, at.z), at.z)
	p.yaw = yaw
	p.species = species
	p.size = size
	p.born = clock - age
	# heavy feet stay longer
	p.life = float(ground[1]) * clampf(0.6 + size, 0.7, 1.6)
	p.trail = trail
	p.wounded = wounded
	_slots[p.slot] = p
	_order.append(p)
	list.append(p)
	(_grid.get_or_add(_cell(p.position), []) as Array).append(p)
	_write(p, ground, cell if cell >= 0 else int(CELLS.get(species, CELL_DUG)), list.size() % 2 == 1)
	return p


func _write(p: TrackPrint, ground: Array, cell: int, mirrored: bool) -> void:
	var mm := _mesh.multimesh
	var up := WorldInfo.normal(p.position.x, p.position.z)
	var ahead := Vector3(-sin(p.yaw), 0.0, -cos(p.yaw)).slide(up).normalized()
	var s := p.size * QUAD
	mm.set_instance_transform(p.slot, Transform3D(Basis(ahead.cross(up) * s, up * s, -ahead * s), p.position + up * 0.012))
	var tint: Color = ground[2]
	mm.set_instance_color(p.slot, Color(tint.r, tint.g, tint.b, p.trail / 255.0))
	mm.set_instance_custom_data(p.slot, Color(cell + (16 if mirrored and cell != CELL_REST else 0), p.born, p.life, float(ground[0]) * (1.15 if p.wounded else 1.0)))


func _remove(p: TrackPrint) -> void:
	if p.slot < 0:
		return
	_mesh.multimesh.set_instance_custom_data(p.slot, Color(0, 0, 0, 0))
	_slots[p.slot] = null
	_free.append(p.slot)
	p.slot = -1
	_order.erase(p)
	(_trails.get(p.trail, []) as Array).erase(p)
	var c := _cell(p.position)
	(_grid.get(c, []) as Array).erase(p)
	if _grid.has(c) and (_grid[c] as Array).is_empty():
		_grid.erase(c)
	if _picked == p:
		_picked = null
		_pick.enabled = false


func _drop_expired() -> void:
	for i in mini(_order.size(), 12):
		var p := _order[i]
		if clock - p.born >= p.life:
			_remove(p)
			return


func count() -> int:
	return _order.size()


func prints_of(trail: int) -> Array:
	return _trails.get(trail, [])


# --- reading them ---------------------------------------------------------------------------------

## The ground the hunter looks at decides which print is offered. One Interactable serves all of them.
func _scan() -> void:
	if Game.mode != Game.MODE_HUNTER or not Game.has_player():
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var eye := cam.global_position
	var ahead := -cam.global_basis.z
	var drop := eye.y - Game.player_position().y
	var reach := minf(drop / maxf(-ahead.y, 0.05), 2.8) if ahead.y < -0.05 else 2.8
	var spot := eye + ahead * reach
	_picked = nearest(Vector3(spot.x, 0, spot.z), PICK_RADIUS)
	_pick.enabled = _picked != null
	if _picked != null:
		_pick.global_position = _picked.position + Vector3.UP * 0.05


## Closest animal print that is still worth reading. Steps next to one that was read tell nothing new.
func nearest(at: Vector3, radius: float) -> TrackPrint:
	var best: TrackPrint = null
	var best_d := radius
	var c := _cell(at)
	var n := ceili(radius / CELL_SIZE)
	for x in range(-n, n + 1):
		for z in range(-n, n + 1):
			for p: TrackPrint in _grid.get(c + Vector2i(x, z), []):
				var d := Vector2(p.position.x - at.x, p.position.z - at.z).length()
				if d < best_d and not p.inspected and p.species != &"human" and clock - p.born < p.life * 0.9:
					best_d = d
					best = p
	return best


func inspect(p: TrackPrint) -> void:
	if p == null or p.slot < 0:
		return
	for q: TrackPrint in prints_of(p.trail):
		if q.position.distance_to(p.position) < 7.0:
			q.inspected = true
	_pick.enabled = false
	_mark(p)
	Haptics.tick()
	Events.toast.emit(describe(p), &"discovery", &"track")
	Events.track_inspected.emit(p.species, p.position)


## Highlights the trail and points to its fresh end.
func _mark(p: TrackPrint) -> void:
	_marked = p.trail
	_marked_left = MARK_TIME
	_material.set_shader_parameter(&"marked_trail", p.trail / 255.0)
	var end := p
	for q: TrackPrint in prints_of(p.trail):
		if q.born > end.born:
			end = q
	var d := Db.dinosaur(p.species)
	Game.set_marker(&"trail", {"position": end.position, "icon": &"track", "label": d.display_name if d != null else "", "color": Color("6fb3a8"), "kind": &"track"})


func mark_trail(trail: int) -> void:
	var list := prints_of(trail)
	if not list.is_empty():
		_mark(list[0])


func describe(p: TrackPrint) -> String:
	var d := Db.dinosaur(p.species)
	var parts: PackedStringArray = [tr(d.display_name) if d != null else tr("Unknown animal"), age_text(clock - p.born)]
	if p.wounded:
		parts.append(tr("limping"))
	else:
		var group := _group_size(p)
		if group > 1:
			parts.append(tr("group of %d") % group)
	parts.append(tr("heading %s") % tr(COMPASS[posmod(roundi(-p.yaw / (PI * 0.25)), 8)]))
	return ", ".join(parts)


## A day lasts 36 minutes, so ages are told in the time of the game.
func age_text(age: float) -> String:
	var hours := age / (Climate.day_length_minutes * 60.0) * 24.0
	if hours < 0.35:
		return tr("still fresh")
	if hours < 0.8:
		return tr("half an hour old")
	if hours < 1.6:
		return tr("an hour old")
	return tr("%d hours old") % roundi(hours)


func _group_size(p: TrackPrint) -> int:
	var seen: Dictionary = {}
	var c := _cell(p.position)
	for x in range(-4, 5):
		for z in range(-4, 5):
			for q: TrackPrint in _grid.get(c + Vector2i(x, z), []):
				if q.species == p.species and absf(q.born - p.born) < 120.0:
					seen[q.trail] = true
	return seen.size()


static func _cell(at: Vector3) -> Vector2i:
	return Vector2i(floori(at.x / CELL_SIZE), floori(at.z / CELL_SIZE))
