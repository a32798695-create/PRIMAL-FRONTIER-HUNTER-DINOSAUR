## Something an animal left besides footprints: droppings, a resting place, a snapped sapling. Reading it marks the trail.
class_name TrackClue
extends Node3D

const PROMPTS := {&"dung": "Examine droppings", &"rest": "Examine resting place", &"sapling": "Examine broken sapling"}
const WORDS := {&"dung": "droppings", &"rest": "slept here", &"sapling": "pushed through here"}

var kind: StringName
var species: DinosaurData

@onready var _use: Interactable = $Interactable

var _born: float = 0.0
var _trail: int = 0
var _system: TrackSystem


func place(what: StringName, whose: DinosaurData, at: Vector3, heading: float, born: float, trail: int, system: TrackSystem) -> void:
	kind = what
	species = whose
	_born = born
	_trail = trail
	_system = system
	global_position = at
	rotation.y = heading + randf_range(-0.6, 0.6)
	var mesh_name := ""
	match kind:
		&"dung":
			mesh_name = "DungPlant" if whose.diet == DinosaurData.Diet.HERBIVORE else "DungMeat"
			scale = Vector3.ONE * clampf(whose.length_m / 8.0, 0.45, 1.9)
		&"sapling":
			mesh_name = "Sapling"
			scale = Vector3.ONE * clampf(whose.height_m / 3.2, 0.8, 1.6)
	for n: Node in $Models.get_children():
		(n as Node3D).visible = n.name == mesh_name
	_use.prompt = PROMPTS[kind]
	_use.icon = &"track"
	_use.precedence = -1
	_use.interacted.connect(func(_by: Node3D) -> void: _read())


func _read() -> void:
	_use.enabled = false
	Haptics.tick()
	var text := "%s, %s, %s" % [tr(species.display_name), tr(WORDS[kind]), _system.age_text(_system.clock - _born)]
	Events.toast.emit(text, &"discovery", &"track")
	_system.mark_trail(_trail)
	Events.track_inspected.emit(species.id, global_position)
