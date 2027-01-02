## Spent casings that hop out of the action. A small pool with hand-made physics: cheap, and it never fights with the player capsule.
class_name ShellEjector
extends Node3D

const POOL := 10
const LIFE := 6.0
const FADE := 0.5

class Casing:
	var node: MeshInstance3D
	var velocity := Vector3.ZERO
	var spin := Vector3.ZERO
	var floor_y: float = 0.0
	var left: float = 0.0
	var size: float = 1.0
	var resting: bool = false

var _pool: Array[Casing] = []
var _next: int = 0


func _ready() -> void:
	top_level = true


## at: where and in which direction (-Z) it leaves the gun.
func eject(at: Transform3D, d: WeaponData, carrier_velocity: Vector3) -> void:
	if d.category in [WeaponData.Category.TRANQUILIZER, WeaponData.Category.EXPERIMENTAL]:
		return
	var mesh := WeaponProps.mesh(&"Shotshell" if d.category == WeaponData.Category.SHOTGUN else &"Casing")
	if mesh == null:
		return
	var c := _take()
	c.node.mesh = mesh
	c.size = 1.15 if d.category == WeaponData.Category.SHOTGUN else clampf(0.85 + d.damage / 900.0, 0.85, 1.5)
	c.node.visible = true
	c.node.global_transform = Transform3D(at.basis.orthonormalized() * Basis.from_euler(Vector3(0.2, 1.3, 0.0)), at.origin)
	c.node.scale = Vector3.ONE * c.size
	c.velocity = -at.basis.z.normalized() * randf_range(1.9, 2.7) + Vector3.UP * randf_range(0.6, 1.2) + carrier_velocity
	c.spin = Vector3(randf_range(-22.0, 22.0), randf_range(-14.0, 14.0), randf_range(-26.0, 26.0))
	c.left = LIFE
	c.resting = false
	var q := PhysicsRayQueryParameters3D.create(at.origin, at.origin + Vector3.DOWN * 4.0, 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	c.floor_y = (hit["position"] as Vector3).y if not hit.is_empty() else WorldInfo.height(at.origin.x, at.origin.z)
	set_physics_process(true)


func _physics_process(delta: float) -> void:
	var any := false
	for c in _pool:
		if c.left <= 0.0:
			continue
		any = true
		c.left -= delta
		if c.left <= 0.0:
			c.node.visible = false
			continue
		if c.left < FADE:
			c.node.scale = Vector3.ONE * c.size * (c.left / FADE)
		if c.resting:
			continue
		c.velocity.y -= 9.8 * delta
		c.node.global_position += c.velocity * delta
		var angle := c.spin.length() * delta
		if angle > 0.0001:
			c.node.global_rotate(c.spin.normalized(), angle)
		if c.node.global_position.y <= c.floor_y + 0.008 and c.velocity.y < 0.0:
			c.node.global_position.y = c.floor_y + 0.008
			c.velocity = Vector3(c.velocity.x * 0.45, -c.velocity.y * 0.32, c.velocity.z * 0.45)
			c.spin *= 0.5
			c.resting = c.velocity.y < 0.35
			if c.resting:
				_lay_down(c)
	if not any:
		set_physics_process(false)


func _lay_down(c: Casing) -> void:
	var f := -c.node.global_basis.z
	f.y = 0.0
	if f.length_squared() > 0.001:
		c.node.global_basis = Basis.looking_at(f.normalized()).scaled(Vector3.ONE * c.size)


func _take() -> Casing:
	if _pool.size() < POOL:
		var c := Casing.new()
		c.node = MeshInstance3D.new()
		c.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(c.node)
		_pool.append(c)
		return c
	_next = (_next + 1) % POOL
	return _pool[_next]
