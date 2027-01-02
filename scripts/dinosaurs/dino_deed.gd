## One activity at a place: go there, turn to it, do it for a while and get up again. Eating, drinking, resting and marking.
class_name DinoDeed
extends RefCounted

enum Step { APPROACH, ACT, RISE, DONE, FAILED }

const MAX_APPROACH := 4.0
## Above this weight an animal marks with its voice instead of its cheek.
const VOICE_MASS := 2500.0

var kind: StringName
var place: Vector3
var seconds: float
var amount: float
var step: Step = Step.APPROACH
var age: float = 0.0
## Seconds the activity itself has lasted.
var done: float = 0.0

var _body: PlayerDinosaur
var _wait: float = 0.0


func _init(body: PlayerDinosaur, p_kind: StringName, p_place: Vector3, p_seconds: float, p_amount: float) -> void:
	_body = body
	kind = p_kind
	place = p_place
	seconds = maxf(p_seconds, 0.5)
	amount = p_amount


func is_over() -> bool:
	return step == Step.DONE or step == Step.FAILED


func progress() -> float:
	return clampf(done / seconds, 0.0, 1.0)


func update(delta: float) -> void:
	age += delta
	match step:
		Step.APPROACH:
			_approach()
		Step.ACT:
			_act(delta)
		Step.RISE:
			_wait -= delta
			if _wait <= 0.0:
				step = Step.DONE


func cancel() -> void:
	step = Step.FAILED
	_body.intent.posture = &""


## The mouth has to reach the food; for resting the middle of the body goes to the middle of the nest.
func _approach() -> void:
	var it := _body.intent
	var to := place - _body.global_position
	to.y = 0.0
	var gap := to.length()
	var size := _body.rig.front * _body.body_scale
	var wanted: float = {&"eat": size * 0.86, &"drink": size * 0.80, &"rest": 0.25 * size, &"mark": size * 0.95}.get(kind, size)
	var slack := maxf(0.25, size * 0.14)
	var off := rad_to_deg(_body.forward().angle_to(to)) if gap > 0.05 else 0.0
	if age < MAX_APPROACH and gap > wanted + slack:
		it.go(to, _body.data.walk_speed * 1.15)
		return
	if age < MAX_APPROACH and off > 16.0 and gap > 0.4 and kind != &"rest":
		it.stop()
		it.face = to
		return
	it.stop()
	it.face = Vector3.ZERO
	if _body.move_speed > 0.2:
		return
	_begin()


func _begin() -> void:
	step = Step.ACT
	match kind:
		&"eat", &"drink":
			_body.intent.posture = kind
		&"rest":
			_body.intent.posture = &"sleep"
		&"mark":
			var clip: StringName = &"mark" if _body.rig.has_clip(&"mark") and _body.data.mass_kg < VOICE_MASS else &"roar"
			if clip == &"roar":
				_body.roar()
			else:
				_body.start_action(&"mark", clip, null)
			seconds = maxf(seconds, _body.rig.clip_length(clip) * 0.9)
	_wait = 0.5


func _act(delta: float) -> void:
	# The need fills while the animal really eats, drinks or sleeps, not while it lies down.
	if _wait > 0.0:
		_wait -= delta
		if kind == &"rest" and not _body.is_settled():
			_wait = 0.1
		return
	var part := minf(delta, seconds - done)
	done += part
	_body.take(kind, amount * part / seconds, part / seconds)
	if done >= seconds - 0.0001:
		_body.intent.posture = &""
		step = Step.RISE
		_wait = 0.35 if kind != &"rest" else _body.rig.clip_length(&"rest_up") * 0.8
