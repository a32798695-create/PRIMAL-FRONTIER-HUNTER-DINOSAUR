## Finds the Interactable the animal could use, offers it to the HUD and runs hold-to-use. The counterpart of HunterInteraction, but a
## dinosaur uses what is near its jaws, not what the camera points at.
class_name DinoInteraction
extends RefCounted

const SCAN_INTERVAL := 0.15
const RELEASE_SPEED := 3.0

var focus: Interactable
var progress: float = 0.0

var _body: PlayerDinosaur
var _wait: float = 0.0
var _used: bool = false


func _init(body: PlayerDinosaur) -> void:
	_body = body


func update(delta: float, allowed: bool) -> void:
	_wait -= delta
	if not allowed:
		_set_focus(null)
	elif _wait <= 0.0:
		_wait = SCAN_INTERVAL
		_set_focus(_find())
	_run_hold(delta, allowed)


func clear() -> void:
	_set_focus(null)
	_set_progress(0.0)


func _run_hold(delta: float, allowed: bool) -> void:
	var pressed := allowed and Input.is_action_pressed(&"interact")
	if not pressed:
		_used = false
	if not pressed or _used or not is_instance_valid(focus):
		_set_progress(maxf(progress - delta * RELEASE_SPEED, 0.0))
		return
	if focus.hold_time > 0.0:
		_set_progress(minf(progress + delta / focus.hold_time, 1.0))
		if progress < 1.0:
			return
	_used = true
	focus.try_interact(_body)
	_wait = 0.0
	_set_progress(0.0)


func _find() -> Interactable:
	var ahead := _body.forward()
	var view := _body.camera.heading()
	var best: Interactable = null
	var best_score := INF
	for n: Node in _body.get_tree().get_nodes_in_group(&"interactable"):
		var it := n as Interactable
		if it == null or not it.can_interact(_body):
			continue
		var to := it.global_position - _body.global_position
		to.y = 0.0
		var d := to.length()
		var off := minf(ahead.angle_to(to), view.angle_to(to)) if d > 0.3 else 0.0
		# Something behind the back is still offered when it is right there: the animal turns around for it.
		var score := d / maxf(it.reach(_body), 0.5) + off * 0.45
		if it == focus:
			score *= 0.8
		if score < best_score:
			best_score = score
			best = it
	return best


func _set_focus(it: Interactable) -> void:
	if it == focus and (it != null or focus == null):
		return
	focus = it
	_set_progress(0.0)
	Events.interaction_focus_changed.emit(it)


func _set_progress(v: float) -> void:
	if v == progress:
		return
	progress = v
	Events.interaction_progress.emit(v)
