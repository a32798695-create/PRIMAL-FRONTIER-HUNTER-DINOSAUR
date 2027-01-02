## Anything the player can use: tracks, nests, traders, downed dinosaurs, food, water, camp beds.
## The player controller finds it through group "interactable", shows `prompt` and calls try_interact().
class_name Interactable
extends Area3D

signal interacted(by: Node3D)

## Shown on the HUD, already in English; the HUD passes it through tr().
@export var prompt: String = "Interact"
## Name of an icon in res://assets/icons/ (without extension).
@export var icon: StringName = &"interact"
## Seconds the button must be held; 0 = tap.
@export var hold_time: float = 0.0
@export var max_distance: float = 3.0
## &"any", &"hunter" or &"dinosaur"
@export var mode: StringName = &"any"
@export var enabled: bool = true
## When several things can be used at the same spot the higher one is offered first (trophies 1, tracks -1).
@export var precedence: int = 0
## Free-form payload for systems (species id, poi id...). `payload.action` is answered by InteractionRouter.
@export var payload: Dictionary = {}

## Extra condition of the running mode, e.g. plants are only offered to plant-eaters: func(it: Interactable, by: Node3D) -> bool.
static var extra_rule: Callable


func _ready() -> void:
	add_to_group(&"interactable")
	collision_layer = 1 << 5
	collision_mask = 0
	monitoring = false


func can_interact(by: Node3D) -> bool:
	if not enabled or not is_visible_in_tree():
		return false
	if mode != &"any" and mode != Game.mode:
		return false
	if extra_rule.is_valid() and not extra_rule.call(self, by):
		return false
	return by.global_position.distance_to(global_position) <= reach(by)


## Large animals reach further from the middle of their body.
func reach(by: Node3D) -> float:
	var r := max_distance
	if Game.mode == Game.MODE_DINOSAUR and by.has_method(&"get_body_radius"):
		r += float(by.call(&"get_body_radius")) * 2.6
	return r


func try_interact(by: Node3D) -> bool:
	if not can_interact(by):
		return false
	interacted.emit(by)
	Events.interaction_done.emit(self, by)
	return true
