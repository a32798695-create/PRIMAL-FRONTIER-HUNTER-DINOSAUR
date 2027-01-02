## From the last shot to the payout: remembers how an animal was hunted, marks it on the map, pays when the trophy is claimed.
##
## Runs as a child of the Missions autoload, so it needs no node in anybody's scene.
class_name Trophies
extends Node

## Alert level from which an animal knows about the hunter (Events.dinosaur_alert_changed).
const ALARMED := 2
## Smallest part of the payout for an animal that somebody else finished off.
const SHARE_MIN := 0.40
const SHARE_MAX := 0.95

const META_HITS := &"hunter_hits"
const META_UNSEEN := &"hunter_unseen"
## Part of the way from healthy to fallen that was the hunter's work, 0..1
const META_WORK := &"hunter_work"
## The hunter's last blow: what counts when the final one came from somebody else.
const META_BLOW := &"hunter_blow"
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


## How far an animal is from falling: 1 healthy and awake, 0 dead or asleep. Anything without these properties counts as 0.
static func condition(actor: Node) -> float:
	var health: Variant = actor.get(&"health")
	var full: Variant = actor.get(&"max_health")
	if health == null or full == null:
		return 0.0
	var left := clampf(float(health) / maxf(float(full), 1.0), 0.0, 1.0)
	var sedation: Variant = actor.get(&"sedation")
	var data := actor.get(&"data") as DinosaurData
	if sedation != null and data != null:
		left -= clampf(float(sedation) / maxf(data.tranq_resistance, 1.0), 0.0, 1.0)
	return left


## Called by Projectiles after each blow. before: condition() of the animal before it landed.
static func note_work(actor: Node, before: float, info: DamageInfo) -> void:
	actor.set_meta(META_WORK, float(actor.get_meta(META_WORK, 0.0)) + maxf(before - condition(actor), 0.0))
	actor.set_meta(META_BLOW, info)


static func forget(actor: Node) -> void:
	for key: StringName in [META_HITS, META_UNSEEN, META_ALARMED_AT, META_CLAIMED, META_WORK, META_BLOW]:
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
	var last := info != null and info.is_from_player()
	# an animal the hunter never touched is no trophy of ours, and a measured animal is not measured twice
	if Game.mode != Game.MODE_HUNTER or dinosaur.has_meta(META_CLAIMED) or not (last or dinosaur.has_meta(META_BLOW)):
		trophy.enabled = false
		return
	var blow: DamageInfo = info if last else dinosaur.get_meta(META_BLOW)
	var hunt := describe(dinosaur, blow)
	if hunt == null:
		return
	if not last:
		hunt.share = clampf(snappedf(float(dinosaur.get_meta(META_WORK, 0.0)), 0.01), SHARE_MIN, SHARE_MAX)
		hunt.shared_with = "Finished by another animal" if info != null and info.source != null and info.source.is_in_group(&"dinosaurs") else "Shared with the camp"
	_open[dinosaur.get_instance_id()] = [hunt, blow.weapon]
	trophy.icon = &"trophy"
	# fresh tracks around the animal must not take the prompt away
	trophy.precedence = 1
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
	for key: StringName in [META_HITS, META_UNSEEN, META_WORK, META_BLOW]:
		dinosaur.remove_meta(key)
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
	if hunt.share >= 1.0:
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
	# marksmanship only counts when the animal fell to the hunter
	if h.share >= 1.0:
		if h.hits <= 1:
			out.append("one_shot_trophies")
		if h.zone == &"heart":
			out.append("heart_trophies")
		if h.unseen:
			out.append("unseen_trophies")
		if h.distance >= 150.0:
			out.append("long_trophies")
	else:
		out.append("shared_trophies")
	if Climate.is_night():
		out.append("night_trophies")
	return out


static func _marker_id(dinosaur: Node) -> StringName:
	return StringName("trophy_%d" % dinosaur.get_instance_id())
