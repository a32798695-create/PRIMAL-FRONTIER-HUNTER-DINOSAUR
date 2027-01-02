## Assembles a playable session from the parts the systems provide: world, player, animals, people, HUD.
## Parts are looked up by path so that the game still runs while a part is missing during development.
class_name GameScene
extends Node3D

signal ready_to_play()
signal load_progress(ratio: float, label: String)

const WORLD := "res://scenes/world/world.tscn"
const FLAT_WORLD := "res://tests/sandbox/flat_world.tscn"
const HUNTER := "res://scenes/hunter/hunter.tscn"
const PLAYER_DINOSAUR := "res://scenes/dinosaurs/player_dinosaur.tscn"
const POPULATION := "res://scenes/dinosaurs/dinosaur_population.tscn"
const NPC_POPULATION := "res://scenes/npc/npc_population.tscn"
const TRACK_SYSTEM := "res://scenes/hunter/track_system.tscn"
const TOUCH_CONTROLS := "res://scenes/hunter/touch_controls.tscn"
const HUD := "res://scenes/ui/hud.tscn"
const PAUSE_MENU := "res://scenes/ui/pause_menu.tscn"
const DINO_ACTIVITIES := "res://scenes/npc/dino_activities.tscn"
const WORLD_FX := "res://scenes/fx/world_fx.tscn"

var mode: StringName = Game.MODE_HUNTER
var world: WorldBase


func _ready() -> void:
	mode = Router.params.get("mode", Game.MODE_HUNTER)
	Game.begin(mode)
	await _build()
	load_progress.emit(1.0, "")
	ready_to_play.emit()
	Events.game_started.emit(mode)


func _exit_tree() -> void:
	if is_instance_valid(world):
		WorldInfo.unregister_world(world)
	Game.finish()
	Save.request_save()


func _build() -> void:
	world = (load(WORLD if ResourceLoader.exists(WORLD) else FLAT_WORLD) as PackedScene).instantiate() as WorldBase
	world.load_progress.connect(func(r: float, label: String) -> void: load_progress.emit(r * 0.8, label))
	add_child(world)
	WorldInfo.register_world(world)
	var spawn := _spawn_point()
	world.build(spawn["position"])
	while not world.is_world_ready:
		await get_tree().process_frame
	# a world may know its places only after it has been built
	spawn = _spawn_point()
	load_progress.emit(0.82, "Waking the forest")
	await get_tree().process_frame
	var player := _spawn_player(spawn)
	world.set_focus_node(player)
	_add(WORLD_FX)
	_add(TRACK_SYSTEM)
	Game.population = _add(POPULATION)
	load_progress.emit(0.9, "Waking the forest")
	await get_tree().process_frame
	Game.npcs = _add(NPC_POPULATION)
	add_child(InteractionRouter.new())
	if mode == Game.MODE_DINOSAUR:
		_add(DINO_ACTIVITIES)
	load_progress.emit(0.95, "Waking the forest")
	await get_tree().process_frame
	_add(HUD)
	_add(TOUCH_CONTROLS)
	_add(PAUSE_MENU)


func _spawn_point() -> Dictionary:
	var kind: StringName = &"spawn_dinosaur" if mode == Game.MODE_DINOSAUR else &"spawn_hunter"
	var points := world.pois(kind)
	if points.is_empty():
		return {"position": Vector3(0, world.height(0, 0) if world.is_world_ready else 0.0, 0), "yaw": 0.0}
	if mode == Game.MODE_DINOSAUR:
		for p: Dictionary in points:
			var wanted: Variant = (p.get("data", {}) as Dictionary).get("species", "")
			if str(wanted) == str(Profile.selected_dinosaur):
				return p
	return points[0]


func _spawn_player(spawn: Dictionary) -> Node3D:
	var path := PLAYER_DINOSAUR if mode == Game.MODE_DINOSAUR else HUNTER
	if not ResourceLoader.exists(path):
		push_warning("GameScene: %s is missing" % path)
		var dummy := Node3D.new()
		var cam := Camera3D.new()
		cam.position = Vector3(0, 1.7, 0)
		dummy.add_child(cam)
		add_child(dummy)
		dummy.global_position = spawn["position"]
		Game.register_player(dummy)
		return dummy
	var p := (load(path) as PackedScene).instantiate() as Node3D
	if mode == Game.MODE_DINOSAUR and p.has_method(&"setup"):
		p.call(&"setup", Profile.selected_dinosaur if Profile.selected_dinosaur != &"" else Profile.STARTER_DINOSAUR)
	add_child(p)
	p.global_position = (spawn["position"] as Vector3) + Vector3.UP * 0.1
	p.rotation.y = float(spawn.get("yaw", 0.0))
	Game.register_player(p)
	return p


func _add(path: String) -> Node:
	if not ResourceLoader.exists(path):
		return null
	var n := (load(path) as PackedScene).instantiate()
	add_child(n)
	return n
