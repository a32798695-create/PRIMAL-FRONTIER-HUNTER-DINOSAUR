## Lets the hunter speak to a person: one line, sometimes with a marker on the map.
class_name TalkPoint
extends Interactable

const MARK_SECONDS := 240.0

var person: Human
var _wait: float = 0.0


static func attach(h: Human) -> void:
	if Game.mode != Game.MODE_HUNTER:
		return
	var t := TalkPoint.new()
	t.person = h
	t.prompt = "Talk"
	t.icon = &"interact"
	t.mode = &"hunter"
	t.max_distance = 2.6
	var s := CollisionShape3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 0.55
	s.shape = ball
	t.add_child(s)
	t.position.y = 1.35
	h.add_child(t)


func _ready() -> void:
	super()
	interacted.connect(_on_interacted)


func can_interact(by: Node3D) -> bool:
	return super(by) and Time.get_ticks_msec() * 0.001 > _wait and person.brain != null and person.brain.can_talk()


func _on_interacted(by: Node3D) -> void:
	_wait = Time.get_ticks_msec() * 0.001 + 4.0
	person.look.target = by.global_position + Vector3.UP * 1.6
	person.look.attention = 1.0
	Audio.play_3d(&"npc.greet", person.eye_position())
	var what := SmallTalk.say(person)
	Events.toast.emit("%s: %s" % [person.display_name, what["text"]], &"info", &"info")
	if what.has("marker"):
		var m: Dictionary = what["marker"]
		var id := StringName("rumour_%s" % m["species"])
		Game.set_marker(id, {"position": m["position"], "icon": &"dinosaur", "label": m["label"], "kind": &"rumour", "color": Color("#6FB3A8"), "radius": 45.0})
		get_tree().create_timer(MARK_SECONDS).timeout.connect(func() -> void: Game.clear_marker(id))
