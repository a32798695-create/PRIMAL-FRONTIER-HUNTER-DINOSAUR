## The running game on the flat test field: hunter, real HUD, touch controls and animals. For pictures and for trying things by hand.
##
##   godot --path . res://tests/hunter/field.tscn -- touch=1 species=tyrannosaurus_rex distance=25 pose=aim
##
## For pictures shot.sh loads the scene and calls start() with the same options.
extends Node3D

var hunter: Hunter
var _args: Dictionary = {}


func _ready() -> void:
	if get_tree().current_scene != self:
		return
	var options: Dictionary = {}
	for a in OS.get_cmdline_user_args():
		if a.contains("="):
			options[a.get_slice("=", 0)] = a.get_slice("=", 1)
	start(options)


func start(options: Dictionary) -> void:
	_args = options
	var world := CourseWorld.new()
	add_child(world)
	WorldInfo.register_world(world)
	Settings.set_value(&"controls/force_touch_ui", _args.get("touch", "0") == "1")
	Climate.running = false
	Climate.set_time(float(_args.get("hour", "9.5")))
	Profile.load_state({})
	Profile.level = 30
	Game.begin(StringName(str(_args.get("mode", "hunter"))))
	for id: String in str(_args.get("weapons", "basic_hunting_rifle,compact_shotgun,tranquilizer_rifle")).split(","):
		if StringName(id) not in Profile.owned_weapons:
			Profile.owned_weapons.append(StringName(id))
	var slot := 0
	for id: String in str(_args.get("weapons", "basic_hunting_rifle,compact_shotgun,tranquilizer_rifle")).split(","):
		Profile.equip_weapon(StringName(id), slot)
		slot += 1
	hunter = (load("res://scenes/hunter/hunter.tscn") as PackedScene).instantiate() as Hunter
	add_child(hunter)
	hunter.global_position = Vector3(0, 0.05, 20)
	Game.register_player(hunter)
	for path: String in ["res://scenes/hunter/track_system.tscn", "res://scenes/ui/hud.tscn", "res://scenes/hunter/touch_controls.tscn"]:
		if ResourceLoader.exists(path):
			add_child((load(path) as PackedScene).instantiate())
	if _args.has("species"):
		_add_animal(StringName(str(_args["species"])), float(_args.get("distance", "25")))
	Events.game_started.emit(Game.mode)
	if _args.has("pose"):
		await get_tree().create_timer(0.9).timeout
		pose(str(_args["pose"]))


func _add_animal(species: StringName, distance: float) -> void:
	var path := "res://scenes/dinosaurs/%s.tscn" % species
	if not ResourceLoader.exists(path):
		push_warning("no scene for %s" % species)
		return
	var d := (load(path) as PackedScene).instantiate() as Node3D
	add_child(d)
	d.global_position = Vector3(0, 0.0, 20.0 - distance)
	d.rotation.y = deg_to_rad(float(_args.get("turn", "90")))


## Every species' print, the clues and one marked trail in front of the hunter's feet.
func show_prints() -> void:
	var tracks := find_child("TrackSystem", true, false) as TrackSystem
	var i := 0
	for d: DinosaurData in Db.dinosaurs:
		var at := Vector3(-2.6 + (i % 6) * 1.05, 0, 17.4 if i < 6 else 15.6)
		tracks.add_print(at, 0.0, d.id, d.footprint_size, tracks.new_trail(), 30.0 * i)
		i += 1
	for k in 5:
		tracks.add_print(Vector3(3.6 + (0.16 if k % 2 == 0 else -0.16), 0, 18.4 - k * 0.55), 0.0, &"human", 0.31, 201)
	var trail := tracks.new_trail()
	for k in 30:
		tracks.add_print(Vector3(-4.0 + (0.35 if k % 2 == 0 else -0.35) + k * 0.12, 0, 16.0 - k * 1.1), -0.1, &"triceratops", 0.55, trail, 200.0 - k * 4.0)
	tracks.mark_trail(trail)
	var x := -1.6
	for kind: StringName in [&"dung", &"sapling", &"rest", &"dung"]:
		var clue := (load("res://scenes/hunter/track_clue.tscn") as PackedScene).instantiate() as TrackClue
		add_child(clue)
		clue.place(kind, Db.dinosaur(&"allosaurus" if x > 1.0 else &"triceratops"), Vector3(x, 0, 13.6), 0.0, 0.0, trail, tracks)
		if kind == &"rest":
			tracks.add_print(Vector3(x, 0, 12.6), 0.5, &"triceratops", 3.4, trail, 10.0, false, 96, TrackSystem.CELL_REST)
		x += 1.3
	hunter.head.pitch = -24.0


func pose(what: String) -> void:
	match what:
		"aim":
			Input.action_press(&"aim")
		"fire":
			Input.action_press(&"aim")
			await get_tree().create_timer(0.5).timeout
			Input.action_press(&"fire")
		"binoculars":
			var e := InputEventAction.new()
			e.action = &"binoculars"
			e.pressed = true
			Input.parse_input_event(e)
		"blind":
			hunter.apply_status(&"blind", 4.0, 1.0, null)
		"crouch":
			hunter.motor.toggle_crouch()
