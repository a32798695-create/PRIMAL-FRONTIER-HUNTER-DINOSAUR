## The HUD without the other systems: fakes a player with a camera and fires the events of a whole session.
##   hud_probe.tscn, methods mode(name), act(name), fire(signal, args)
extends Node3D

var hud: Hud
var camera: Camera3D
var _player: CharacterBody3D
var _animals: Array[Node3D] = []


## Stands where an animal would stand.
class Dummy extends Node3D:
	var data: DinosaurData
	var health: float = 100.0
	var awareness: float = 0.0


func _ready() -> void:
	var layer := CanvasLayer.new()
	layer.layer = -1
	add_child(layer)
	var back := ForestBackdrop.new()
	back.mood = &"jungle"
	back.brightness = 1.35
	layer.add_child(Ui.full_rect(back))
	_player = CharacterBody3D.new()
	camera = Camera3D.new()
	camera.position = Vector3(0, 1.7, 0)
	_player.add_child(camera)
	add_child(_player)
	if get_parent() == get_tree().root and not OS.has_environment("SHOT"):
		mode("hunter")


func mode(id: String) -> void:
	if is_instance_valid(hud):
		hud.queue_free()
	Game.begin(StringName(id))
	Game.register_player(_player)
	hud = (load("res://scenes/ui/hud.tscn") as PackedScene).instantiate()
	add_child(hud)
	Profile.coins = 3480
	Profile.level = 6
	Profile.xp = 190
	Events.xp_changed.emit(6, 190, Profile.xp_needed())
	Events.coins_changed.emit(3480, 0, &"test")
	Events.player_health_changed.emit(100.0, 100.0)
	Events.player_stamina_changed.emit(100.0, 100.0)
	Events.territory_entered.emit(&"river_valley")
	Game.set_marker(&"mission", {"position": Vector3(60, 0, -140), "icon": &"objective", "label": "Hunt", "color": Ui.AMBER_LIGHT, "kind": &"objective", "radius": 45.0})
	Game.set_marker(&"camp", {"position": Vector3(-70, 0, -60), "icon": &"camp", "label": "Camp", "color": Ui.PARCHMENT, "kind": &"camp"})
	Game.set_marker(&"trader", {"position": Vector3(-200, 0, 90), "icon": &"trader", "label": "Trader", "color": Ui.PARCHMENT, "kind": &"trader"})
	var d := MissionData.new()
	d.title = "Shadows at the river"
	d.count = 3
	d.time_limit_s = 600.0
	var m := MissionInstance.from_data(d)
	m.state = MissionInstance.State.ACTIVE
	m.progress = 1
	m.time_left = 312.0
	m.location = Vector3(60, 0, -140)
	m.location_radius = 45.0
	Missions.tracked = m
	Events.mission_list_changed.emit()


func animal(id: String, at: Vector3, aware: float = 0.0) -> Node3D:
	var a := Dummy.new()
	a.data = Db.dinosaur(StringName(id))
	a.awareness = aware
	a.add_to_group(&"dinosaurs")
	a.position = at
	add_child(a)
	_animals.append(a)
	return a


func act(id: String) -> void:
	match id:
		"play":
			Events.weapon_equipped.emit(Db.weapon(&"classic_rifle"), 0)
			Events.ammo_changed.emit(5, 42)
			Events.crosshair_spread_changed.emit(1.6)
			Events.player_health_changed.emit(64.0, 100.0)
			Events.player_stamina_changed.emit(48.0, 100.0)
			Events.player_exposure_changed.emit(0.55)
			Events.stance_changed.emit(true)
			Events.toast.emit("Fresh tracks of a parasaurolophus herd", &"info", &"track")
			Events.toast.emit("Mission goal 1 / 3", &"reward", &"objective")
			for row: Array in [["triceratops", Vector3(30, 0, -40), 0.4, 1], ["velociraptor", Vector3(-50, 0, -12), 0.8, 2], ["tyrannosaurus_rex", Vector3(70, 0, 40), 1.0, 3]]:
				Events.dinosaur_alert_changed.emit(animal(row[0], row[1], row[2]), row[3])
			var use := Interactable.new()
			use.prompt = "Examine the tracks"
			use.icon = &"track"
			use.hold_time = 1.5
			add_child(use)
			Events.interaction_focus_changed.emit(use)
			Events.interaction_progress.emit(0.6)
		"hit":
			Events.interaction_focus_changed.emit(null)
			Events.hit_confirmed.emit(&"heart", false)
			Events.player_damaged.emit(30.0, Vector3(1, 0, 0.3))
			Events.player_health_changed.emit(18.0, 100.0)
			Events.reload_started.emit(3.0)
		"trophy":
			Events.trophy_claimed.emit(&"triceratops", {"base": 88, "coins": 131, "xp": 95, "length_m": 8.1, "mass_kg": 7900.0, "zone": &"heart", "distance_m": 74.0, "record": true,
				"factors": [{"label": "Clean shot to the heart", "value": 1.25}, {"label": "Long distance", "value": 1.1}, {"label": "No animal was alarmed", "value": 1.08}, {"label": "Freshness", "value": 1.0},
					{"label": "Hunted often", "value": 0.85, "hint": "Other species or a little patience bring the full value back."}]})
		"level":
			Events.level_up.emit(6)
		"binoculars":
			for a in _animals:
				a.queue_free()
			_animals.clear()
			animal("parasaurolophus", Vector3(-9, 0.2, -60))
			Events.dinosaur_spotted.emit(&"triceratops", animal("triceratops", Vector3(14, 0, -70)))
			Events.binoculars_changed.emit(true, 6.0)
		"scope":
			Events.binoculars_changed.emit(false, 1.0)
			Events.weapon_equipped.emit(Db.weapon(&"precision_rifle"), 1)
			Events.aim_changed.emit(true, true)
		"down":
			Events.aim_changed.emit(false, false)
			Events.player_died.emit(_player, &"dinosaur")
		"dinosaur":
			Events.player_health_changed.emit(310.0, 480.0)
			Events.player_stamina_changed.emit(80.0, 100.0)
			Events.dino_needs_changed.emit(0.42, 0.18, 0.86)
			Events.ability_cooldown.emit(1, 6.4, 10.0)
			Events.ability_cooldown.emit(3, 2.0, 12.0)
			var a := animal("triceratops", Vector3(0.5, 0, -14)) as Dummy
			a.health = 2100.0
			Events.toast.emit("This place belongs to a rival", &"warning", &"territory")
			Events.npc_alarm.emit(Vector3(40, 0, -30), 1)


func fire(signal_name: String, args: Array = []) -> void:
	Events.emit_signal.callv([StringName(signal_name)] + args)
