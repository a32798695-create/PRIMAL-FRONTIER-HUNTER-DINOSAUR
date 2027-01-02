## The player's will. Sticks, keys and the view become intents; it also decides whom an attack is meant for, so that a bite on a
## phone lands without pixel work.
class_name PlayerBrain
extends DinoBrain

## A button pressed a moment too early still counts.
const BUFFER := 0.38
## Share of the way from walking to running that a full stick without sprinting means.
const TROT := 0.36
const SECOND_WIND := 0.22
const BUTTONS: Dictionary = {
	&"dino_attack": &"attack", &"dino_ability_1": &"ability_1", &"dino_ability_2": &"ability_2", &"dino_roar": &"roar",
}

## The player may steer right now (false in cutscenes, while lying or carrying out an activity).
var allowed: bool = true
var sprinting: bool = false
## Length of the stick, 0..1.
var effort: float = 0.0
## Flat direction of the view.
var aim: Vector3 = Vector3.FORWARD

var _wish: StringName = &""
var _wish_left: float = 0.0
var _winded: bool = false
var _still: float = 0.0
var _foe: Node3D
var _foe_wait: float = 0.0


func setup(p_body: Dinosaur) -> void:
	super(p_body)
	body.action_started.connect(func(_a: StringName) -> void: _wish = &"")


func think(delta: float) -> void:
	var me := body as PlayerDinosaur
	var it := body.intent
	aim = me.camera.heading()
	var stick := PlayerInput.move_vector() if allowed else Vector2.ZERO
	effort = stick.length()
	if me.occupied():
		_wish = &""
		sprinting = false
		return
	var dir := aim * stick.y + aim.cross(Vector3.UP) * stick.x
	_winded = body.stamina < (SECOND_WIND if _winded else 0.02)
	sprinting = effort > 0.45 and PlayerInput.wants_sprint() and not _winded
	it.go(dir, _pace())
	_still = 0.0 if effort > 0.1 else _still + delta
	if allowed:
		_read_buttons()
	_wish_left -= delta
	if _wish_left <= 0.0:
		_wish = &""
	if _wish != &"":
		it.action = _wish
		it.target = find_target(_range_of(_wish))
	# While a blow is on its way the body turns to where the player looks; a target wins over that.
	it.face = aim if body.current_action() != &"" or _wish != &"" else Vector3.ZERO
	_watch(delta)


func _pace() -> float:
	var d := body.data
	if effort < 0.12:
		return 0.0
	if effort < 0.55:
		return d.walk_speed * 1.1
	return d.run_speed if sprinting else trot_speed(d)


static func trot_speed(d: DinosaurData) -> float:
	return lerpf(d.walk_speed, d.run_speed, TROT)


func _read_buttons() -> void:
	for button: StringName in BUTTONS:
		if Input.is_action_just_pressed(button):
			_wish = BUTTONS[button]
			_wish_left = BUFFER
	if _wish == &"" and Input.is_action_pressed(&"dino_attack"):
		_wish = &"attack"
		_wish_left = 0.05


## How far away something may be to become the target of this action.
func _range_of(action: StringName) -> float:
	var near := body.reach() + 2.0 + body.move_speed * 0.3
	match action:
		&"ability_1", &"ability_2":
			var id := body.data.ability_1 if action == &"ability_1" else body.data.ability_2
			return maxf(near, float((DinoAbilities.TABLE[id]["range"] as Vector2).y))
	return near


## Whoever stands best in the line of view and movement; friends never.
func find_target(max_distance: float) -> Node3D:
	var best: Node3D = null
	var best_score := INF
	var ahead := body.forward()
	for a: Node3D in DinoMelee.actors(body.get_tree(), body):
		if is_friend(a):
			continue
		var to := a.global_position - body.global_position
		to.y = 0.0
		var gap := maxf(to.length() - DinoMelee.radius_of(a), 0.0)
		if gap > max_distance:
			continue
		var off := rad_to_deg(minf(aim.angle_to(to), ahead.angle_to(to) + 0.15)) if to.length_squared() > 0.01 else 0.0
		# Close to the body everything counts, far away only what the player really looks at.
		var limit := lerpf(150.0, 32.0, clampf(gap / 12.0, 0.0, 1.0))
		if off > limit:
			continue
		var score := gap / maxf(max_distance, 1.0) + off / limit
		if score < best_score:
			best_score = score
			best = a
	return best


func is_friend(a: Node3D) -> bool:
	var d := a as Dinosaur
	return d != null and d.brain is AiBrain and (d.brain as AiBrain).herd.ally_of == body


## The head follows the view; after a while without input the animal looks at what it likes.
func _watch(delta: float) -> void:
	_foe_wait -= delta
	if _foe_wait <= 0.0:
		_foe_wait = 0.3
		_foe = find_target(maxf(10.0, body.reach() * 2.2))
	if is_instance_valid(_foe) and bool(_foe.call(&"is_alive")):
		var high := (_foe as Dinosaur).head_position() if _foe is Dinosaur else _foe.global_position + Vector3.UP * 1.4
		body.intent.look_at = high
	elif _still > 5.0:
		body.intent.look_at = Vector3.INF
	else:
		body.intent.look_at = body.head_position() + (body as PlayerDinosaur).camera.direction() * 30.0


func state_name() -> StringName:
	return (body as PlayerDinosaur).activity()
