## Virtual joystick: appears under the thumb (or stays in place), sprints when pushed past the rim, can lock the sprint.
class_name TouchStick
extends RefCounted

const DEAD_ZONE := 0.13
## In radii from the centre.
const SPRINT_AT := 1.20
const LOCK_AT := 2.15
## The floating stick follows a thumb that wanders off this far.
const FOLLOW_AT := 1.65
## Sprinting needs a mostly forward push.
const SPRINT_CONE := 0.55

var home: Vector2
var center: Vector2
var radius: float = 130.0
var fixed: bool = false
var finger: int = -1
## -1..1, x right, y down.
var knob := Vector2.ZERO
## Result for PlayerInput: x right, y forward, length 0..1.
var value := Vector2.ZERO
var sprinting: bool = false
var locked: bool = false
## 0..1, how close the thumb is to the lock; drawn as an arrow above the stick.
var lock_hint: float = 0.0


func place(at: Vector2, r: float, stay: bool) -> void:
	home = at
	radius = r
	fixed = stay
	if finger < 0:
		center = at


## The floating stick accepts touches in the lower part of its side, the fixed one close to itself.
func wants(at: Vector2, view: Vector2) -> bool:
	if fixed:
		return at.distance_to(home) <= radius * 1.6
	var left := home.x < view.x * 0.5
	var across := at.x if left else view.x - at.x
	return across < view.x * 0.42 and at.y > view.y * 0.30


func press(index: int, at: Vector2, view: Vector2) -> void:
	finger = index
	locked = false
	if not fixed:
		var edge := radius * 0.72
		center = at.clamp(Vector2(edge, edge), view - Vector2(edge, edge))
	move(at)


func move(at: Vector2) -> void:
	var v := (at - center) / radius
	var distance := v.length()
	var forward := distance > 0.01 and -v.y / distance > SPRINT_CONE
	sprinting = forward and distance > (SPRINT_AT if not sprinting else SPRINT_AT - 0.12)
	lock_hint = clampf((distance - SPRINT_AT) / (LOCK_AT - SPRINT_AT), 0.0, 1.0) if sprinting and absf(v.x) < 0.75 else 0.0
	if not fixed and distance > FOLLOW_AT and not forward:
		center += v.normalized() * (distance - FOLLOW_AT) * radius
	knob = v.limit_length(1.0)
	var strength := clampf((distance - DEAD_ZONE) / (1.0 - DEAD_ZONE), 0.0, 1.0)
	value = Vector2(v.x, -v.y).normalized() * strength if strength > 0.0 else Vector2.ZERO


func release() -> void:
	finger = -1
	if lock_hint >= 1.0:
		locked = true
		knob = Vector2(0, -1)
		value = Vector2(0, 1)
	else:
		reset()


func reset() -> void:
	finger = -1
	locked = false
	sprinting = false
	lock_hint = 0.0
	knob = Vector2.ZERO
	value = Vector2.ZERO


## Glides back home after use. Returns true while it moves.
func animate(delta: float) -> bool:
	if finger >= 0 or center.distance_to(home) < 0.5:
		return false
	center = center.lerp(home, 1.0 - exp(-14.0 * delta))
	return true
