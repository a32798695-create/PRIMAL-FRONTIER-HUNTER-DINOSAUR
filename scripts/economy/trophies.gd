## From the last shot to the payout: remembers how an animal was hunted, marks it on the map, pays when the trophy is claimed.
##
## Runs as a child of the Missions autoload, so it needs no node in anybody's scene.
class_name Trophies
extends Node

## Alert level from which an animal knows about the hunter (Events.dinosaur_alert_changed).
const ALARMED := 2

const META_HITS := &"hunter_hits"
const META_UNSEEN := &"hunter_unseen"
const META_ALARMED_AT := &"alarmed_at"
const META_CLAIMED := &"trophy_paid"
const META_WIRED := &"trophy_wired"

## Fallen animals that wait for the hunter: instance id -> [Hunt, WeaponData]
var _open: Dictionary = {}


func _ready() -> void:
	Events.dinosaur_alert_changed.connect(_on_alert_changed)
	Events.dinosaur_downed.connect(_on_downed)
	Events.game_ended.connect(func(_mode: StringName) -> void: _open.clear())


func _process(delta: float) -> void:
	if Game.mode != &"":
		Profile.freshness.tick(delta)


## Called by Projectiles for each blow before the damage arrives. fired_at: physics frame of the shot.
static func note_hit(actor: Node, fired_at: int) -> void:
	if not actor.has_meta(META_HITS):
		# the bang alarms the herd before a distant bullet lands, so the moment of the shot counts
		actor.set_meta(META_UNSEEN, int(actor.get_meta(META_ALARMED_AT, 1 << 60)) >= fired_at)
		# animals are reused: the next one must not inherit our notes
		actor.tree_exiting.connect(forget.bind(actor), CONNECT_ONE_SHOT)
	actor.set_meta(META_HITS, int(actor.get_meta(META_HITS, 0)) + 1)


static func forget(actor: Node) -> void:
	for key: StringName in [META_HITS, META_UNSEEN, META_ALARMED_AT, META_CLAIMED]:
		actor.remove_meta(key)
	Game.clear_marker(_marker_id(actor))


func _on_alert_changed(dinosaur: Node3D, level: int) -> void:
	if level < ALARMED:
		dinosaur.remove_meta(META_ALARMED_AT)
	elif not dinosaur.has_meta(META_ALARMED_AT):
		dinosaur.set_meta(META_ALARMED_AT, Engine.get_physics_frames())


func _on_downed(dinosaur: Node3D, info: DamageInfo) -> void:
	var trophy := dinosaur.get_node_or_null(^"Trophy") as Interactable
	if trophy == null:
		return
	var ours := Game.mode == Game.MODE_HUNTER and info != null and info.is_from_player()
	# what others bring down is no trophy of ours, and a measured animal is not measured twice
	if not ours or dinosaur.has_meta(META_CLAIMED):
		trophy.enabled = false
		return
	var hunt := describe(dinosaur, info)
	if hunt == null:
		return
	_open[dinosaur.get_instance_id()] = [hunt, info.weapon]
	trophy.icon = &"trophy"
	trophy.hold_time = maxf(trophy.hold_time, 0.6)
	if not dinosaur.has_meta(META_WIRED):
		dinosaur.set_meta(META_WIRED, true)
		trophy.interacted.connect(func(_by: Node3D) -> void: claim(dinosaur))
		if dinosaur.has_signal(&"woke_up"):
			dinosaur.connect(&"woke_up", _close.bind(dinosaur))
	if not dinosaur.has_meta(META_HITS):
		dinosaur.tree_exiting.connect(forget.bind(dinosaur), CONNECT_ONE_SHOT)
	Game.set_marker(_marker_id(dinosaur), {"node": dinosaur, "icon": &"trophy", "label": hunt.species.display_name, "color": Color("e0a24a"), "kind": &"trophy"})


## The animal got up before anybody measured it: the next time it goes down is a new hunt.
func _close(dinosaur: Node3D) -> void:
	_open.erase(dinosaur.get_instance_id())
	dinosaur.remove_meta(META_HITS)
	dinosaur.remove_meta(META_UNSEEN)
	Game.clear_marker(_marker_id(dinosaur))


## Collects everything the payout depends on. null when the node is not a proper dinosaur.
static func describe(dinosaur: Node3D, info: DamageInfo) -> HuntRewards.Hunt:
	var h := HuntRewards.Hunt.new()
	h.species = dinosaur.get(&"data") as DinosaurData
	if h.species == null:
		return null
	h.size = size_roll(dinosaur)
	h.variant = StringName(str(dinosaur.get(&"variant"))) if dinosaur.get(&"variant") != null else &""
	h.zone = info.zone
	h.hits = int(dinosaur.get_meta(META_HITS, 1))
	h.distance = info.distance
	h.unseen = bool(dinosaur.get_meta(META_UNSEEN, false))
	h.tranquilized = info.kind == DamageInfo.Kind.TRANQUILIZER
	return h


## 0..1. Dinosaurs may offer `size_roll`; without it the roll follows from the node, so that it never changes for one animal.
static func size_roll(dinosaur: Node3D) -> float:
	var v: Variant = dinosaur.get(&"size_roll")
	return clampf(float(v), 0.0, 1.0) if v != null else float(hash(dinosaur.get_instance_id()) % 1000) / 999.0


func claim(dinosaur: Node3D) -> Dictionary:
	var entry: Array = _open.get(dinosaur.get_instance_id(), [])
	if entry.is_empty() or dinosaur.has_meta(META_CLAIMED):
		return {}
	_open.erase(dinosaur.get_instance_id())
	dinosaur.set_meta(META_CLAIMED, true)
	var trophy := dinosaur.get_node_or_null(^"Trophy") as Interactable
	if trophy != null:
		trophy.enabled = false
	Game.clear_marker(_marker_id(dinosaur))
	var hunt: HuntRewards.Hunt = entry[0]
	var t := Db.territory(WorldInfo.territory(dinosaur.global_position.x, dinosaur.global_position.z))
	hunt.licence_needed = t.required_level if t != null else 1
	hunt.level = Profile.level
	hunt.freshness = Profile.freshness.factor(hunt.species.id)
	return pay(hunt, entry[1])


## Books a hunt. Separate from claim() so that tests and the simulation can use the real thing.
static func pay(hunt: HuntRewards.Hunt, weapon: WeaponData) -> Dictionary:
	var s := HuntRewards.compute(hunt)
	var id := str(hunt.species.id)
	s["hits"] = hunt.hits
	s["unseen"] = hunt.unseen
	s["weapon"] = weapon.id if weapon != null else &""
	s["record"] = float(s["mass_kg"]) > Profile.get_stat(StringName("best_mass." + id))
	Profile.freshness.record(hunt.species.id)
	Profile.note_best(StringName("best_mass." + id), s["mass_kg"])
	Profile.note_best(StringName("best_length." + id), s["length_m"])
	Profile.note_best(&"longest_shot", hunt.distance)
	Profile.discover_species(hunt.species.id)
	for key: String in _counters(hunt, weapon):
		Profile.add_stat(StringName(key))
	Game.session["hunts"] = int(Game.session.get("hunts", 0)) + 1
	Profile.add_coins(s["coins"], &"hunt")
	Profile.add_xp(s["xp"])
	Audio.play_2d(&"player.trophy")
	Events.trophy_claimed.emit(hunt.species.id, s)
	return s


static func _counters(h: HuntRewards.Hunt, weapon: WeaponData) -> PackedStringArray:
	var id := str(h.species.id)
	var out: PackedStringArray = ["trophies", ("tranquilized" if h.tranquilized else "hunts"), ("tranquilized." if h.tranquilized else "hunted.") + id,
		"trophies_tier.%d" % h.species.tier]
	if weapon != null:
		out.append("hunted_with." + str(weapon.id))
		out.append("trophies_category.%d" % weapon.category)
	if h.variant != &"":
		out.append("rare_trophies")
	if h.hits <= 1:
		out.append("one_shot_trophies")
	if h.zone == &"heart":
		out.append("heart_trophies")
	if h.unseen:
		out.append("unseen_trophies")
	if h.distance >= 150.0:
		out.append("long_trophies")
	if Climate.is_night():
		out.append("night_trophies")
	return out


static func _marker_id(dinosaur: Node) -> StringName:
	return StringName("trophy_%d" % dinosaur.get_instance_id())
