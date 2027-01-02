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
