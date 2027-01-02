## Opens one page over the painted forest with a prepared profile, for screenshots and input tests.
extends Control

var host: UiScreenHost


func _ready() -> void:
	Ui.full_rect(self)
	add_child(ForestBackdrop.new())
	host = UiScreenHost.new()
	add_child(host)


func profile(coins: int, level: int, unlocked: bool) -> void:
	Profile.load_state({"coins": coins, "level": level, "xp": 60,
		"owned_weapons": ["basic_hunting_rifle", "classic_rifle", "compact_shotgun"], "equipped_weapons": ["classic_rifle", "compact_shotgun", ""],
		"dinosaur_mode_unlocked": unlocked, "owned_dinosaurs": ["velociraptor", "dilophosaurus"] if unlocked else [],
		"selected_dinosaur": "velociraptor" if unlocked else "",
		"discovered_species": ["velociraptor", "parasaurolophus", "triceratops", "stegosaurus"],
		"discovered_territories": ["hunter_camps", "river_valley", "grasslands", "dense_forest"],
		"stats": {"hunts": 23.0, "hunted.velociraptor": 9.0, "hunted.parasaurolophus": 7.0, "hunted.triceratops": 1.0, "coins_earned": 8400.0, "distance_m": 38400.0, "shots": 61.0}})


func open(id: StringName, args: Dictionary = {}) -> void:
	host.close_all()
	host.open(id, args)


func language(locale: String) -> void:
	Settings.set_value(&"game/language", locale)


func call_page(method: StringName, arguments: Array = []) -> void:
	host.current().callv(method, arguments)


func show_weapon(id: StringName) -> void:
	(host.current() as WeaponStore).show_weapon(Db.weapon(id))


## A player who has been around: missions, known species and territories, trophies.
func sample() -> void:
	Profile.discovered_species = [&"velociraptor", &"parasaurolophus", &"triceratops", &"stegosaurus"]
	Profile.discovered_territories = [&"hunter_camps", &"river_valley", &"grasslands", &"dense_forest"]
	for row: Array in [["hunted.parasaurolophus", 14], ["best_mass.parasaurolophus", 2910.0], ["best_length.parasaurolophus", 9.6], ["hunted.velociraptor", 5], ["hunted_with.classic_rifle", 11]]:
		Profile.stats[row[0]] = row[1]
	Missions.available.clear()
	Missions.active.clear()
	for row: Array in [
			["Breakfast at the gravel bar", "Three parasaurolophus come down to the river every morning. Wait for them in the willows and take one cleanly.", MissionData.Kind.CONTRACT, &"hunt", &"parasaurolophus", 2, &"river_valley", 1, 2, 120, 90, {"period": "morning"}],
			["Shadows at the river", "Something small and clever has been circling the camp at night.", MissionData.Kind.STORY, &"hunt", &"velociraptor", 3, &"river_valley", 1, 2, 160, 130, {"period": "night"}],
			["Counting horns", "The doctor wants to know how many triceratops graze on the plain. Binoculars will do.", MissionData.Kind.DAILY, &"spot", &"triceratops", 4, &"grasslands", 2, 1, 60, 70, {}],
			["Under the cypress knees", "Nobody has come back from the old dock with a full notebook.", MissionData.Kind.EXPEDITION, &"expedition", &"swamp", 1, &"swamp", 9, 4, 420, 380, {"no_damage": true}]]:
		var d := MissionData.new()
		d.title = row[0]
		d.description = row[1]
		d.kind = row[2]
		d.type = row[3]
		d.target = row[4]
		d.count = row[5]
		d.territory = row[6]
		d.required_level = row[7]
		d.difficulty = row[8]
		d.reward_coins = row[9]
		d.reward_xp = row[10]
		d.conditions = row[11]
		Missions.available.append(MissionInstance.from_data(d))
	Missions.accept(Missions.available[1])
	Missions.active[0].progress = 1
	Missions.active[0].location = Vector3(200, 0, 120)
