## Everything the player owns and has achieved: coins, level, weapons, dinosaurs, statistics.
## The only place where coins change. Autoload name: Profile.
extends Node

## A lifetime counter changed. Achievements listen to this.
signal stat_changed(key: StringName)

const UNLOCK_COINS := 5000
const WEAPON_SLOTS := 3
const STARTER_WEAPON := &"basic_hunting_rifle"
const STARTER_DINOSAUR := &"velociraptor"
const MAX_GROWTH := 5

var coins: int = 0
var level: int = 1
## XP collected inside the current level.
var xp: int = 0
var owned_weapons: Array[StringName] = [STARTER_WEAPON]
## WEAPON_SLOTS entries, &"" = empty slot.
var equipped_weapons: Array[StringName] = [STARTER_WEAPON, &"", &""]
var dinosaur_mode_unlocked: bool = false
var owned_dinosaurs: Array[StringName] = []
var selected_dinosaur: StringName = &""
var discovered_species: Array[StringName] = []
var discovered_territories: Array[StringName] = []
var discovered_pois: Array[StringName] = []
## Lifetime counters, e.g. "hunts", "hunted.velociraptor", "coins_earned", "distance_m". Achievements read these.
var stats: Dictionary = {}
## How much the same prey in a row still pays; see docs/DESIGN.md 3.
var freshness := Freshness.new()
## Growth stages 0..MAX_GROWTH bought for each dinosaur: +6 % health, damage and stamina per stage.
var dinosaur_growth: Dictionary = {}


func _ready() -> void:
	Save.register(&"profile", self)


# --- Coins ----------------------------------------------------------------------------------------

func add_coins(amount: int, reason: StringName) -> void:
	if amount <= 0:
		return
	coins += amount
	add_stat(&"coins_earned", amount)
	Events.coins_changed.emit(coins, amount, reason)
	Save.request_save()


func spend_coins(amount: int, reason: StringName) -> bool:
	if amount < 0 or coins < amount:
		return false
	coins -= amount
	add_stat(&"coins_spent", amount)
	Events.coins_changed.emit(coins, -amount, reason)
	Save.request_save()
	return true


# --- Level ----------------------------------------------------------------------------------------

func xp_needed(for_level: int = level) -> int:
	return 100 + (for_level - 1) * 60


func add_xp(amount: int) -> void:
	if amount <= 0:
		return
	xp += amount
	while xp >= xp_needed():
		xp -= xp_needed()
		level += 1
		note_best(&"level", level)
		Events.level_up.emit(level)
	Events.xp_changed.emit(level, xp, xp_needed())
	Save.request_save()


# --- Weapons --------------------------------------------------------------------------------------

func owns_weapon(id: StringName) -> bool:
	return id in owned_weapons


## &"ok", &"owned", &"level", &"coins", &"unknown"
func weapon_purchase_state(id: StringName) -> StringName:
	var w := Db.weapon(id)
	if w == null:
		return &"unknown"
	if owns_weapon(id):
		return &"owned"
	if level < w.required_level:
		return &"level"
	if coins < w.price:
		return &"coins"
	return &"ok"


func buy_weapon(id: StringName) -> bool:
	if weapon_purchase_state(id) != &"ok" or not spend_coins(Db.weapon(id).price, &"weapon"):
		return false
	owned_weapons.append(id)
	add_stat(&"weapons_bought")
	Events.weapon_purchased.emit(id)
	Save.request_save()
	return true


func equip_weapon(id: StringName, slot: int) -> bool:
	if not owns_weapon(id) or slot < 0 or slot >= WEAPON_SLOTS:
		return false
	var other := equipped_weapons.find(id)
	if other != -1:
		equipped_weapons[other] = equipped_weapons[slot]
	equipped_weapons[slot] = id
	Events.weapon_selected.emit(slot, id)
	Save.request_save()
	return true


# --- Dinosaur mode --------------------------------------------------------------------------------

func can_unlock_dinosaur_mode() -> bool:
	return not dinosaur_mode_unlocked and coins >= UNLOCK_COINS


## Needs 5 000 coins in the purse; the coins stay with the player.
func unlock_dinosaur_mode() -> bool:
	if not can_unlock_dinosaur_mode():
		return false
	dinosaur_mode_unlocked = true
	if STARTER_DINOSAUR not in owned_dinosaurs:
		owned_dinosaurs.append(STARTER_DINOSAUR)
	selected_dinosaur = STARTER_DINOSAUR
	Events.dinosaur_mode_unlocked.emit()
	Save.save_now()
	return true


func owns_dinosaur(id: StringName) -> bool:
	return id in owned_dinosaurs


## &"ok", &"owned", &"coins", &"locked", &"unknown"
func dinosaur_purchase_state(id: StringName) -> StringName:
	var d := Db.dinosaur(id)
	if d == null or not d.playable:
		return &"unknown"
	if owns_dinosaur(id):
		return &"owned"
	if not dinosaur_mode_unlocked:
		return &"locked"
	if coins < d.market_price:
		return &"coins"
	return &"ok"


func buy_dinosaur(id: StringName) -> bool:
	if dinosaur_purchase_state(id) != &"ok" or not spend_coins(Db.dinosaur(id).market_price, &"dinosaur"):
		return false
	owned_dinosaurs.append(id)
	add_stat(&"dinosaurs_bought")
	Events.dinosaur_purchased.emit(id)
	Save.request_save()
	return true


func select_dinosaur(id: StringName) -> bool:
	if not owns_dinosaur(id):
		return false
	selected_dinosaur = id
	Events.dinosaur_selected.emit(id)
	Save.request_save()
	return true


## Bought growth stages of a dinosaur, 0..MAX_GROWTH.
func growth_stage(id: StringName) -> int:
	return int(dinosaur_growth.get(id, 0))


func growth_factor(id: StringName) -> float:
	return 1.0 + 0.06 * growth_stage(id)


## Price of the next stage: a tenth of the animal's price at first, then more each time.
func growth_price(id: StringName) -> int:
	var d := Db.dinosaur(id)
	if d == null:
		return 0
	return snappedi(roundi(maxi(d.market_price, 1200) * (0.10 + 0.07 * growth_stage(id))), 10)


## &"ok", &"max", &"coins", &"earn" (the animal has to earn the price itself first), &"locked"
func growth_state(id: StringName) -> StringName:
	if not owns_dinosaur(id):
		return &"locked"
	if growth_stage(id) >= MAX_GROWTH:
		return &"max"
	if get_stat(StringName("dino_coins." + str(id))) < growth_price(id):
		return &"earn"
	return &"ok" if coins >= growth_price(id) else &"coins"


func buy_growth(id: StringName) -> bool:
	var price := growth_price(id)
	if growth_state(id) != &"ok" or not spend_coins(price, &"growth"):
		return false
	add_stat(StringName("dino_coins." + str(id)), -price)
	dinosaur_growth[id] = growth_stage(id) + 1
	add_stat(&"growth_bought")
	Events.dinosaur_purchased.emit(id)
	Save.request_save()
	return true


# --- Statistics and discoveries -------------------------------------------------------------------

## Keeps the highest value seen. True when it is a new record.
func note_best(key: StringName, value: float) -> bool:
	if value <= get_stat(key):
		return false
	stats[str(key)] = value
	stat_changed.emit(key)
	return true


func discover_species(id: StringName) -> bool:
	return _discover(discovered_species, id, &"species_found")


func discover_territory(id: StringName) -> bool:
	return _discover(discovered_territories, id, &"territories_found")


func discover_poi(id: StringName) -> bool:
	return _discover(discovered_pois, id, &"places_found")


func _discover(list: Array[StringName], id: StringName, counter: StringName) -> bool:
	if id == &"" or id in list:
		return false
	list.append(id)
	add_stat(counter)
	Save.request_save()
	return true


func add_stat(key: StringName, amount: float = 1.0) -> void:
	stats[str(key)] = float(stats.get(str(key), 0.0)) + amount
	stat_changed.emit(key)


func get_stat(key: StringName) -> float:
	return float(stats.get(str(key), 0.0))


# --- Save -----------------------------------------------------------------------------------------

func save_state() -> Dictionary:
	return {
		"coins": coins, "level": level, "xp": xp,
		"owned_weapons": owned_weapons.map(func(s: StringName) -> String: return str(s)),
		"equipped_weapons": equipped_weapons.map(func(s: StringName) -> String: return str(s)),
		"dinosaur_mode_unlocked": dinosaur_mode_unlocked,
		"owned_dinosaurs": owned_dinosaurs.map(func(s: StringName) -> String: return str(s)),
		"selected_dinosaur": str(selected_dinosaur),
		"discovered_species": discovered_species.map(func(s: StringName) -> String: return str(s)),
		"discovered_territories": discovered_territories.map(func(s: StringName) -> String: return str(s)),
		"discovered_pois": discovered_pois.map(func(s: StringName) -> String: return str(s)),
		"stats": stats, "freshness": freshness.save_state(),
		"dinosaur_growth": dinosaur_growth.keys().reduce(func(out: Dictionary, k: StringName) -> Dictionary:
			out[str(k)] = dinosaur_growth[k]
			return out, {}),
	}


func load_state(data: Dictionary) -> void:
	coins = maxi(int(data.get("coins", 0)), 0)
	level = maxi(int(data.get("level", 1)), 1)
	xp = maxi(int(data.get("xp", 0)), 0)
	owned_weapons = _names(data.get("owned_weapons", [str(STARTER_WEAPON)]))
	if STARTER_WEAPON not in owned_weapons:
		owned_weapons.push_front(STARTER_WEAPON)
	equipped_weapons = _names(data.get("equipped_weapons", [str(STARTER_WEAPON), "", ""]))
	equipped_weapons.resize(WEAPON_SLOTS)
	dinosaur_mode_unlocked = bool(data.get("dinosaur_mode_unlocked", false))
	owned_dinosaurs = _names(data.get("owned_dinosaurs", []))
	selected_dinosaur = StringName(str(data.get("selected_dinosaur", "")))
	discovered_species = _names(data.get("discovered_species", []))
	discovered_territories = _names(data.get("discovered_territories", []))
	discovered_pois = _names(data.get("discovered_pois", []))
	stats = (data.get("stats", {}) as Dictionary).duplicate()
	freshness.load_state(data.get("freshness", {}))
	dinosaur_growth.clear()
	for k: Variant in data.get("dinosaur_growth", {}):
		dinosaur_growth[StringName(str(k))] = clampi(int(data["dinosaur_growth"][k]), 0, MAX_GROWTH)
	Events.profile_loaded.emit()


func _names(list: Array) -> Array[StringName]:
	var out: Array[StringName] = []
	for v: Variant in list:
		out.append(StringName(str(v)))
	return out
