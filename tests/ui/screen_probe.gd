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
		"stats": {"hunts": 23.0, "hunts.velociraptor": 9.0, "hunts.parasaurolophus": 7.0, "hunts.triceratops": 1.0, "coins_earned": 8400.0, "distance_m": 38400.0, "shots": 61.0}})


func open(id: StringName, args: Dictionary = {}) -> void:
	host.close_all()
	host.open(id, args)


func language(locale: String) -> void:
	Settings.set_value(&"game/language", locale)


func call_page(method: StringName, arguments: Array = []) -> void:
	host.current().callv(method, arguments)


func show_weapon(id: StringName) -> void:
	(host.current() as WeaponStore).show_weapon(Db.weapon(id))
