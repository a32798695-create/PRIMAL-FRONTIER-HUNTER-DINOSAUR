## Everything a player's dinosaur can do in the world besides fighting. Scene of the dinosaur mode, added by GameScene.
## Places that never move (nest, scent posts, feeding grounds, fishing spots) are built once, water and grazing follow the player.
class_name DinoActivities
extends Node3D

const TICK := 0.3
const POSTS_PER_TERRITORY := 4
const POST_SCENE := "res://scenes/environments/scent_post.tscn"
const SHOW_MARKERS := 260.0
const GRAZE_CELL := 9.0
const GRAZE_REST_MS := 240000

var nest: Dictionary = {}
var posts: Array[DinoPlace] = []
var pressure: HuntPressure
var guard: NestGuard

var _fixed: Array[DinoPlace] = []
var _water: DinoPlace
var _graze: DinoPlace
var _wait: float = 0.0
var _grazed: Dictionary = {}


func _ready() -> void:
	name = "DinoActivities"
	Interactable.extra_rule = _suits_player
	_find_nest()
	_build_posts()
	_build_food()
	_water = _add(DinoPlace.make(&"drink", "Drink", &"water", 3.6, 0.55, 2.0), Vector3.ZERO)
	_graze = _add(DinoPlace.make(&"eat", "Graze", &"food", 3.4, 0.16, 1.5), Vector3.ZERO)
	_graze.food = &"plants"
	_graze.interacted.connect(func(_by: Node3D) -> void: _grazed[_cell(_graze.global_position)] = Time.get_ticks_msec())
	for p: DinoPlace in [_water, _graze]:
		p.enabled = false
	pressure = HuntPressure.new()
	add_child(pressure)
	guard = NestGuard.new()
	guard.nest = nest
	add_child(guard)
	Events.dinosaur_downed.connect(_on_downed)


func _exit_tree() -> void:
	Interactable.extra_rule = Callable()


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0 or not Game.has_player():
		return
	_wait = TICK
	_update_water()
	_update_graze()
	_update_markers()


## Feeding plants the world has put down are only offered to those who eat them.
func _suits_player(it: Interactable, by: Node3D) -> bool:
	if it is DinoPlace or Game.mode != Game.MODE_DINOSAUR:
		return true
	match str(it.payload.get("action", "")):
		"feed":
			return false
		"trade", "board", "sleep", "supplies", "lore", "nest":
			return false
	return true


func _add(p: DinoPlace, at: Vector3) -> DinoPlace:
	add_child(p)
	p.global_position = at
	return p


# --- Places that stay ---------------------------------------------------------------------------------------------------

## The home of the chosen species; without one the place where the player woke up.
func _find_nest() -> void:
	var best := INF
	for p in WorldInfo.pois(&"nest"):
		var d: float = (p["position"] as Vector3).distance_to(Game.player_position())
		if str((p.get("data", {}) as Dictionary).get("species", "")) != str(Profile.selected_dinosaur):
			d += 5000.0
		if d < best:
			best = d
			nest = p
	if nest.is_empty():
		nest = {"id": &"home", "position": WorldInfo.ground(Game.player_position()), "radius": 6.0, "name": "Nest"}
	var rest := DinoPlace.make(&"rest", "Rest in the nest", &"rest", 7.0, 1.0, 5.0)
	rest.regrow = 20.0
	rest.interacted.connect(func(_by: Node3D) -> void: Save.request_save())
	_fixed.append(_add(rest, (nest["position"] as Vector3) + Vector3.UP * 0.6))
	Game.set_marker(&"home_nest", {"position": nest["position"], "icon": &"nest", "label": "Your nest", "kind": &"home", "color": Color("#6FB3A8"), "radius": 0.0})
	for p in WorldInfo.pois(&"lair"):
		var l := DinoPlace.make(&"rest", "Rest", &"rest", 7.0, 0.8, 5.0)
		l.regrow = 60.0
		_fixed.append(_add(l, (p["position"] as Vector3) + Vector3.UP * 0.6))


## Scent posts: the same places in every game, spread over all territories.
func _build_posts() -> void:
	var scene: PackedScene = load(POST_SCENE) if ResourceLoader.exists(POST_SCENE) else null
	for t: TerritoryData in Db.territories:
		var rng := RandomNumberGenerator.new()
		rng.seed = hash(t.id)
		var taken: Array[Vector3] = []
		for attempt in 24:
			if taken.size() >= POSTS_PER_TERRITORY:
				break
			var at := WorldInfo.random_point({"territory": t.id, "radius": 2.5}, rng)
			if at == Vector3.INF or taken.any(func(o: Vector3) -> bool: return o.distance_to(at) < 90.0):
				continue
			taken.append(at)
			var p := DinoPlace.make(&"mark", "Mark your territory", &"claw", 2.8, 0.0, 3.5)
			p.regrow = 600.0
			p.marker = StringName("scent_%d" % posts.size())
			if scene != null:
				var model := scene.instantiate() as Node3D
				p.add_child(model)
				model.rotation.y = rng.randf() * TAU
			posts.append(_add(p, at))


func _build_food() -> void:
	for p in WorldInfo.pois(&"feed"):
		var f := DinoPlace.make(&"eat", "Feed", &"food", 4.5, 0.55, 3.0)
		f.food = &"plants"
		f.regrow = 260.0
		f.marker = StringName("feed_%s" % p["id"])
		_fixed.append(_add(f, (p["position"] as Vector3) + Vector3.UP * 0.8))
	for p in WorldInfo.pois(&"drink"):
		var f := DinoPlace.make(&"eat", "Catch fish", &"food", 3.2, 0.3, 3.5)
		f.food = &"fish"
		f.regrow = 75.0
		f.marker = StringName("fish_%s" % p["id"])
		_fixed.append(_add(f, (p["position"] as Vector3) + Vector3.UP * 0.3))


# --- Places that come along -----------------------------------------------------------------------------------------------------

## Water anywhere: the nearest shallow spot in front of the head.
func _update_water() -> void:
	var p := Game.player
	var ahead := -p.global_basis.z
	var r := float(p.call(&"get_body_radius")) if p.has_method(&"get_body_radius") else 1.0
	_water.enabled = false
	for step: float in [1.0, 2.0, 3.2]:
		var at := p.global_position + ahead * r * step
		if WorldInfo.water_depth(at.x, at.z) > 0.12:
			_water.global_position = Vector3(at.x, WorldInfo.water_height(at.x, at.z), at.z)
			_water.enabled = true
			return


## Ferns and grass anywhere, but the same bushes are empty for some minutes.
func _update_graze() -> void:
	var p := Game.player
	_graze.enabled = false
	if not DinoPlace.eats(p, &"plants"):
		return
	var r := float(p.call(&"get_body_radius")) if p.has_method(&"get_body_radius") else 1.0
	var at := p.global_position - p.global_basis.z * r * 2.2
	if WorldInfo.cover(at.x, at.z) < 0.34 or WorldInfo.water_depth(at.x, at.z) > 0.1:
		return
	if Time.get_ticks_msec() - int(_grazed.get(_cell(at), -GRAZE_REST_MS)) < GRAZE_REST_MS:
		return
	_graze.global_position = WorldInfo.ground(at) + Vector3.UP * 0.5
	_graze.enabled = true


func _cell(at: Vector3) -> Vector2i:
	return Vector2i(int(floor(at.x / GRAZE_CELL)), int(floor(at.z / GRAZE_CELL)))


## Useful places near the player appear on map and compass.
func _update_markers() -> void:
	var here := Game.player.global_position
	for list: Array in [posts, _fixed]:
		for p: DinoPlace in list:
			if p.marker == &"":
				continue
			var show := p.is_ready() and p.suits(Game.player) and p.global_position.distance_to(here) < SHOW_MARKERS
			if show != Game.markers.has(p.marker):
				if show:
					Game.set_marker(p.marker, {"position": p.global_position, "icon": p.icon, "label": p.prompt, "kind": &"place", "color": Color("#9DB38A"), "radius": 0.0})
				else:
					Game.clear_marker(p.marker)


## Whatever falls feeds the one who eats meat.
func _on_downed(d: Node3D, _info: DamageInfo) -> void:
	var data := d.get(&"data") as DinosaurData
	if data == null or d == Game.player:
		return
	var meal := DinoPlace.make(&"eat", "Feed on the carcass", &"food", 5.0, 0.45 + 0.1 * data.tier, 3.0)
	meal.food = &"meat"
	meal.servings = 1 + data.tier
	d.add_child(meal)
	meal.position = Vector3.UP * 0.6
	d.tree_exiting.connect(meal.queue_free)
