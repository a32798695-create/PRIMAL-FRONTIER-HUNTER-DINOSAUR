## Facade over the loaded world, safe to call at any time (answers for a flat ground when no world is loaded).
## Gameplay code asks WorldInfo, never the world scene itself. Autoload name: WorldInfo.
extends Node

var world: WorldBase = null

var _fallback: WorldBase = WorldBase.new()


func _exit_tree() -> void:
	if is_instance_valid(_fallback):
		_fallback.free()


func register_world(w: WorldBase) -> void:
	world = w


func unregister_world(w: WorldBase) -> void:
	if world == w:
		world = null


func has_world() -> bool:
	return is_instance_valid(world)


func _w() -> WorldBase:
	return world if is_instance_valid(world) else _fallback


func height(x: float, z: float) -> float:
	return _w().height(x, z)


func normal(x: float, z: float) -> Vector3:
	return _w().normal(x, z)


func territory(x: float, z: float) -> StringName:
	return _w().territory(x, z)


func surface(x: float, z: float) -> StringName:
	return _w().surface(x, z)


func water_height(x: float, z: float) -> float:
	return _w().water_height(x, z)


## Metres of water above the ground, 0 on dry land.
func water_depth(x: float, z: float) -> float:
	var wh := _w().water_height(x, z)
	if wh == -INF:
		return 0.0
	return maxf(wh - _w().height(x, z), 0.0)


func cover(x: float, z: float) -> float:
	return _w().cover(x, z)


func obstacles_near(x: float, z: float, radius: float) -> PackedVector3Array:
	return _w().obstacles_near(x, z, radius)


func pois(kind: StringName = &"") -> Array[Dictionary]:
	return _w().pois(kind)


func nearest_poi(kind: StringName, from: Vector3) -> Dictionary:
	var best: Dictionary = {}
	var best_d := INF
	for p: Dictionary in _w().pois(kind):
		var d := from.distance_squared_to(p["position"])
		if d < best_d:
			best_d = d
			best = p
	return best


func world_rect() -> Rect2:
	return _w().world_rect()


func map_texture() -> Texture2D:
	return _w().map_texture()


## Puts a point on the ground.
func ground(p: Vector3) -> Vector3:
	return Vector3(p.x, _w().height(p.x, p.z), p.z)


func slope_deg(x: float, z: float) -> float:
	return rad_to_deg(_w().normal(x, z).angle_to(Vector3.UP))


## True when a body of `radius` can stand here: in bounds, not steep, not deep water, no trunk or boulder.
func is_walkable(x: float, z: float, radius: float = 0.5, max_slope_deg: float = 40.0, max_water: float = 0.8) -> bool:
	if not _w().world_rect().grow(-8.0).has_point(Vector2(x, z)):
		return false
	if slope_deg(x, z) > max_slope_deg or water_depth(x, z) > max_water:
		return false
	for o: Vector3 in _w().obstacles_near(x, z, radius):
		if Vector2(o.x - x, o.y - z).length() < o.z + radius:
			return false
	return true


## Random walkable point. filter keys (all optional): territory: StringName, near: Vector3, min_dist: float,
## max_dist: float, radius: float (body radius), tries: int. Returns Vector3.INF when nothing was found.
func random_point(filter: Dictionary = {}, rng: RandomNumberGenerator = null) -> Vector3:
	var r := rng
	if r == null:
		r = RandomNumberGenerator.new()
		r.randomize()
	var rect := _w().world_rect().grow(-40.0)
	var tries: int = filter.get("tries", 48)
	var body: float = filter.get("radius", 1.0)
	var want: StringName = filter.get("territory", &"")
	for i in tries:
		var x: float
		var z: float
		if filter.has("near"):
			var near: Vector3 = filter["near"]
			var d := sqrt(r.randf()) * float(filter.get("max_dist", 200.0))
			d = maxf(d, float(filter.get("min_dist", 0.0)))
			var a := r.randf() * TAU
			x = near.x + cos(a) * d
			z = near.z + sin(a) * d
		else:
			x = r.randf_range(rect.position.x, rect.end.x)
			z = r.randf_range(rect.position.y, rect.end.y)
			if want != &"" and i < tries - 8:
				var t := Db.territory(want)
				if t != null:
					var a2 := r.randf() * TAU
					var d2 := sqrt(r.randf()) * t.radius
					x = t.center.x + cos(a2) * d2
					z = t.center.y + sin(a2) * d2
		if want != &"" and territory(x, z) != want:
			continue
		if is_walkable(x, z, body):
			return Vector3(x, height(x, z), z)
	return Vector3.INF
