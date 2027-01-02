## Answers what the places of the world offer: trader, mission board, beds, nests, supplies, old stones.
## The world only puts Interactable nodes with payload = {"action": ..., "poi": ...} there.
class_name InteractionRouter
extends Node

const NEST_PAUSE_MS := 240000
const SLEEP_HOLD := 0.6

var _nests: Dictionary = {}
var _busy: bool = false


func _ready() -> void:
	name = "InteractionRouter"
	Events.interaction_done.connect(_on_used)


func _on_used(it: Interactable, by: Node3D) -> void:
	if _busy or not by.is_in_group(&"player"):
		return
	var poi := StringName(str(it.payload.get("poi", "")))
	match str(it.payload.get("action", "")):
		"trade", "trader":
			get_tree().call_group(&"game_menus", &"open_screen", &"trader")
		"board", "missions":
			get_tree().call_group(&"game_menus", &"open_screen", &"missions")
		"sleep", "rest", "bed", "campfire":
			if Game.mode == Game.MODE_HUNTER:
				_sleep()
		"supplies", "ammo":
			_supplies(by)
		"nest":
			if Game.mode == Game.MODE_HUNTER:
				_inspect_nest(it, poi)
		"lore":
			_read(it, poi)


# --- Camp ---------------------------------------------------------------------------------------------------------------

func _supplies(by: Node3D) -> void:
	var weapons: Variant = by.get(&"weapons")
	var filled := weapons is Object and (weapons as Object).has_method(&"refill") and bool((weapons as Object).call(&"refill"))
	if filled:
		Audio.play_ui(&"ui.equip")
		Events.toast.emit("Ammunition refilled", &"success", &"ammo")
	else:
		Events.toast.emit("You carry all the ammunition you can", &"info", &"ammo")


## Sleeping passes the time to the next morning or evening, heals and saves.
func _sleep() -> void:
	if _enemies_near(Game.player_position(), 70.0):
		Events.toast.emit("Too dangerous to sleep: something is close", &"warning", &"danger")
		return
	_busy = true
	var h := Climate.time_of_day
	var morning := h > 15.5 or h < 5.0
	var curtain := TimeCurtain.new()
	add_child(curtain)
	await curtain.close("Sleeping until morning" if morning else "Resting until evening")
	Climate.set_time(6.4 if morning else 18.2)
	if Climate.weather == &"storm" or randf() < 0.5:
		Climate.set_weather([&"clear", &"clear", &"cloudy", &"fog"].pick_random(), 0.0)
	var vitals: Variant = Game.player.get(&"vitals")
	if vitals is Object and (vitals as Object).has_method(&"restore"):
		(vitals as Object).call(&"restore")
	Save.request_save()
	await curtain.open()
	curtain.queue_free()
	_busy = false


# --- Discoveries ------------------------------------------------------------------------------------------------------------

func _inspect_nest(it: Interactable, poi: StringName) -> void:
	var now := Time.get_ticks_msec()
	if now - int(_nests.get(poi, -NEST_PAUSE_MS)) < NEST_PAUSE_MS:
		Events.toast.emit("Nothing has changed at this nest", &"info", &"nest")
		return
	_nests[poi] = now
	var species := StringName(str(it.payload.get("species", _poi_data(poi).get("species", ""))))
	var d := Db.dinosaur(species)
	Events.nest_inspected.emit(poi)
	# the eggs are never alone for long
	Events.noise_emitted.emit(it.global_position, 55.0, Game.player, &"nest")
	if d == null:
		Events.toast.emit("An old nest, left seasons ago", &"info", &"nest")
		return
	var found: Dictionary = {}
	if Game.population != null and Game.population.has_method(&"nearest"):
		found = Game.population.call(&"nearest", species, it.global_position)
	if float(found.get("distance", INF)) < 220.0:
		Events.toast.emit(tr("Warm eggs of %s. A parent is close.") % tr(d.display_name), &"warning", &"nest")
	else:
		Events.toast.emit(tr("Eggs of %s, covered with fresh ferns.") % tr(d.display_name), &"info", &"nest")


func _read(it: Interactable, poi: StringName) -> void:
	Audio.play_ui(&"ui.open")
	Events.toast.emit(str(it.payload.get("text", "The carvings are too worn to read")), &"info", &"ruin")
	if poi != &"":
		Profile.discover_poi(poi)


func _poi_data(id: StringName) -> Dictionary:
	for p in WorldInfo.pois():
		if p["id"] == id:
			return p.get("data", {})
	return {}


static func _enemies_near(at: Vector3, radius: float) -> bool:
	if Game.population == null or not Game.population.has_method(&"active"):
		return false
	for d: Node3D in Game.population.call(&"active"):
		if d.global_position.distance_to(at) < radius and bool(d.call(&"is_alive")) and d.call(&"get_faction") == &"carnivore":
			return true
	return false
