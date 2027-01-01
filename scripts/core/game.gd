## State of the running session: mode, player, map markers, pause. Nothing here is saved. Autoload name: Game.
extends Node

const MODE_HUNTER := &"hunter"
const MODE_DINOSAUR := &"dinosaur"

## &"hunter", &"dinosaur" or &"" in the menus.
var mode: StringName = &""
var player: Node3D = null
## The DinosaurPopulation node of the running game, or null.
var population: Node = null
## The NpcPopulation node of the running game, or null.
var npcs: Node = null
## Session counters shown on the summary screen.
var session: Dictionary = {}
## id -> {position: Vector3 | node: Node3D, icon: StringName, label: String, color: Color, kind: StringName, radius: float}
var markers: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Events.coins_changed.connect(_on_coins_changed)


func begin(new_mode: StringName) -> void:
	mode = new_mode
	session = {"coins": 0, "started": Time.get_ticks_msec(), "hunts": 0}
	markers.clear()
	Events.markers_changed.emit()


func finish() -> void:
	var old := mode
	mode = &""
	player = null
	population = null
	npcs = null
	markers.clear()
	if old != &"":
		Events.game_ended.emit(old)


func register_player(p: Node3D) -> void:
	player = p
	if not p.is_in_group(&"player"):
		p.add_to_group(&"player")
	Events.player_spawned.emit(p)


func has_player() -> bool:
	return is_instance_valid(player)


func player_position() -> Vector3:
	return player.global_position if is_instance_valid(player) else Vector3.ZERO


## Adds or replaces a map/compass marker. Give either "position" or "node".
func set_marker(id: StringName, marker: Dictionary) -> void:
	markers[id] = marker
	Events.markers_changed.emit()


func clear_marker(id: StringName) -> void:
	if markers.erase(id):
		Events.markers_changed.emit()


func marker_position(marker: Dictionary) -> Vector3:
	var n: Variant = marker.get("node")
	if is_instance_valid(n):
		return (n as Node3D).global_position
	return marker.get("position", Vector3.ZERO)


func set_paused(paused: bool) -> void:
	get_tree().paused = paused


func is_touch() -> bool:
	return PlayerInput.touch_active()


## Development helpers only exist in the editor and in debug exports.
func dev_tools_enabled() -> bool:
	return OS.is_debug_build()


func _on_coins_changed(_total: int, delta: int, _reason: StringName) -> void:
	if delta > 0 and mode != &"":
		session["coins"] = int(session.get("coins", 0)) + delta
