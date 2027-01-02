## A place a dinosaur can use: food, water, a nest to rest in, a scent post. Calls the player's perform() and recovers afterwards.
class_name DinoPlace
extends Interactable

## &"eat", &"drink", &"rest" or &"mark"
var kind: StringName = &"eat"
## &"plants", &"meat" or &"fish" for food.
var food: StringName = &""
var seconds: float = 4.0
## Share of the need that one use fills.
var amount: float = 0.4
## Uses left, -1 = endless.
var servings: int = -1
## Seconds until it can be used again.
var regrow: float = 0.0
## Name in Game.markers while it is shown on the map.
var marker: StringName = &""

var _ready_at: int = 0


static func make(p_kind: StringName, p_prompt: String, p_icon: StringName, p_seconds: float, p_amount: float, reach_m: float = 2.5) -> DinoPlace:
	var p := DinoPlace.new()
	p.kind = p_kind
	p.prompt = p_prompt
	p.icon = p_icon
	p.seconds = p_seconds
	p.amount = p_amount
	p.max_distance = reach_m
	p.mode = &"dinosaur"
	p.payload = {"action": "dino_place"}
	var s := CollisionShape3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 0.8
	s.shape = ball
	p.add_child(s)
	return p


func is_ready() -> bool:
	return servings != 0 and Time.get_ticks_msec() >= _ready_at


func can_interact(by: Node3D) -> bool:
	return super(by) and is_ready() and suits(by)


## Plant-eaters leave meat alone and the other way round.
func suits(by: Node3D) -> bool:
	return food == &"" or eats(by, food)


static func eats(by: Node3D, what: StringName) -> bool:
	var d := by.get(&"data") as DinosaurData
	if d == null:
		return true
	match d.diet:
		DinosaurData.Diet.HERBIVORE:
			return what == &"plants"
		DinosaurData.Diet.PISCIVORE:
			return what in [&"fish", &"meat"]
		DinosaurData.Diet.OMNIVORE:
			return true
	return what in [&"meat", &"fish"]


func try_interact(by: Node3D) -> bool:
	if not can_interact(by):
		return false
	if not by.has_method(&"perform") or not bool(by.call(&"perform", kind, global_position, seconds, amount)):
		return false
	if servings > 0:
		servings -= 1
	_ready_at = Time.get_ticks_msec() + int((seconds + regrow) * 1000.0)
	if marker != &"" and regrow > 60.0:
		Game.clear_marker(marker)
	interacted.emit(by)
	Events.interaction_done.emit(self, by)
	return true
