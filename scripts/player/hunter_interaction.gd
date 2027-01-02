## Finds the Interactable the player looks at, offers it to the HUD and runs hold-to-use.
class_name HunterInteraction
extends Node

const SCAN_INTERVAL := 0.12
## Half angle of the view cone in which something can be picked; close things may sit further off centre.
const CONE_DEG := 24.0
const CONE_CLOSE_DEG := 48.0
const HOLD_RELEASE_SPEED := 3.0

var focus: Interactable = null
var progress: float = 0.0

var _camera: Camera3D
var _body: Node3D
var _wait: float = 0.0
var _used: bool = false


func setup(body: Node3D, camera: Camera3D) -> void:
	_body = body
	_camera = camera


func update(delta: float, allowed: bool) -> void:
	_wait -= delta
	if _wait <= 0.0:
		_wait = SCAN_INTERVAL
		_set_focus(_find() if allowed else null)
	_run_hold(delta, allowed)


func clear() -> void:
	_set_focus(null)
	_set_progress(0.0)


func _run_hold(delta: float, allowed: bool) -> void:
	var pressed := allowed and Input.is_action_pressed(&"interact")
	if not pressed:
		_used = false
	if not is_instance_valid(focus) or _used:
		_set_progress(0.0 if _used else maxf(progress - delta * HOLD_RELEASE_SPEED, 0.0))
		return
	if not pressed:
		_set_progress(maxf(progress - delta * HOLD_RELEASE_SPEED, 0.0))
		return
	if focus.hold_time > 0.0:
		_set_progress(minf(progress + delta / focus.hold_time, 1.0))
		if progress < 1.0:
			return
	_used = true
	var target := focus
	if target.try_interact(_body):
		_wait = 0.0
	_set_progress(0.0)


func _find() -> Interactable:
	var eye := _camera.global_position
	var forward := -_camera.global_transform.basis.z
	var best: Interactable = null
	var best_score := INF
	var best_precedence := -1000
	for n: Node in get_tree().get_nodes_in_group(&"interactable"):
		var it := n as Interactable
		if it == null or it.precedence < best_precedence or not it.can_interact(_body):
			continue
		var to := it.global_position - eye
		var d := to.length()
		var angle := rad_to_deg(forward.angle_to(to)) if d > 0.05 else 0.0
		# things on the ground next to the feet are far off centre although the player clearly looks at them
		var limit := lerpf(CONE_CLOSE_DEG, CONE_DEG, clampf((d - 1.2) / 3.0, 0.0, 1.0))
		if angle > limit:
			continue
		var score := angle / limit + d / maxf(it.max_distance, 0.5) * 0.6
		if it == focus:
			score *= 0.8
		# inside the cone the more important thing wins, however close to the centre the other one lies
		if (it.precedence > best_precedence or score < best_score) and _in_sight(eye, it):
			best_score = score
			best_precedence = it.precedence
			best = it
	return best


func _in_sight(eye: Vector3, it: Interactable) -> bool:
	var q := PhysicsRayQueryParameters3D.create(eye, it.global_position + Vector3.UP * 0.15, 1)
	var hit := _camera.get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		return true
	# a target may stand inside or right behind its own collision (a stall, a nest wall)
	return (hit["position"] as Vector3).distance_to(it.global_position) < 0.9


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
