## Keeps the lifetime counters that no other system owns, and the collection of identified species.
class_name Chronicle
extends Node

const SPECIES_COINS := 10
const SPECIES_XP := 25

var _tracks: Array[Vector2i] = []
var _nests: Array[StringName] = []
var _seen: Dictionary = {}


func _ready() -> void:
	Events.track_inspected.connect(_on_track)
	Events.nest_inspected.connect(_on_nest)
	Events.dinosaur_spotted.connect(_on_spotted)
	Events.dinosaur_mode_unlocked.connect(func() -> void: Profile.note_best(&"dinosaur_mode", 1.0))
	Events.player_died.connect(func(_p: Node3D, _c: StringName) -> void: Profile.add_stat(&"deaths"))
	Events.game_started.connect(func(_m: StringName) -> void:
		_tracks.clear()
		_nests.clear()
		_seen.clear())


func _on_track(_species: StringName, at: Vector3) -> void:
	# the same print again is no new track
	var cell := Vector2i(roundi(at.x / 6.0), roundi(at.z / 6.0))
	if cell not in _tracks:
		_tracks.append(cell)
		Profile.add_stat(&"tracks_read")


func _on_nest(poi: StringName) -> void:
	if poi not in _nests:
		_nests.append(poi)
		Profile.add_stat(&"nests_inspected")


func _on_spotted(species: StringName, dinosaur: Node3D) -> void:
	if not _seen.has(dinosaur.get_instance_id()):
		_seen[dinosaur.get_instance_id()] = true
		Profile.add_stat(&"animals_identified")
	if Profile.discover_species(species):
		Profile.add_coins(SPECIES_COINS, &"exploration")
		Profile.add_xp(SPECIES_XP)
