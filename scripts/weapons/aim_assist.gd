## Help for thumbs on glass: the view slows down a little over an animal, and a shot that misses by a hair is bent onto it.
## Only active with touch controls and the setting controls/aim_assist.
class_name AimAssist
extends RefCounted

const MASK := (1 << 0) | (1 << 3)
const RANGE := 260.0
const FRICTION := 0.58
const FRICTION_DEG := 1.3
const BEND_DEG := 0.55
const INTERVAL := 0.08

var _scale: float = 1.0
var _wanted: float = 1.0
var _wait: float = 0.0


static func enabled() -> bool:
	return PlayerInput.touch_active() and bool(Settings.get_value(&"controls/aim_assist"))


## Factor for the look sensitivity, smoothed.
func friction(delta: float, space: PhysicsDirectSpaceState3D, head: HunterCamera, exclude: Array[RID], aim: float) -> float:
	_wait -= delta
	if _wait <= 0.0:
		_wait = INTERVAL
		_wanted = 1.0
		if enabled():
			# zoomed in, the same angle covers more of the screen
			var cone := FRICTION_DEG * head.camera.fov / HunterCamera.BASE_FOV
			if _find(space, head.camera.global_position, head.camera.global_transform.basis, cone, exclude) != Vector3.ZERO:
				_wanted = lerpf(0.8, FRICTION, aim)
	_scale = lerpf(_scale, _wanted, 1.0 - exp(-14.0 * delta))
	return _scale


func bend(space: PhysicsDirectSpaceState3D, from: Vector3, forward: Vector3, exclude: Array[RID]) -> Vector3:
	if not enabled():
		return forward
	var up := Vector3.UP if absf(forward.y) < 0.95 else Vector3.RIGHT
	var found := _find(space, from, Basis.looking_at(forward, up), BEND_DEG, exclude)
	return found if found != Vector3.ZERO else forward


## Centre first, then a ring: direction of the first ray that meets a hitbox.
func _find(space: PhysicsDirectSpaceState3D, from: Vector3, basis: Basis, cone_deg: float, exclude: Array[RID]) -> Vector3:
	var r := tan(deg_to_rad(cone_deg))
	for i in 9:
		var dir := -basis.z
		if i > 0:
			var a := TAU * i / 8.0
			dir += (basis.x * cos(a) + basis.y * sin(a)) * r
		var q := PhysicsRayQueryParameters3D.create(from, from + dir.normalized() * RANGE, MASK, exclude)
		q.collide_with_areas = true
		var hit := space.intersect_ray(q)
		if not hit.is_empty() and hit["collider"] is Hitbox:
			return dir.normalized()
	return Vector3.ZERO
