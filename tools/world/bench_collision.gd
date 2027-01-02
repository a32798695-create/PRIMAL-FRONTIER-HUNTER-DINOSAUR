extends SceneTree
func _initialize() -> void:
	var t := Time.get_ticks_usec()
	var d: WorldData = load("res://data/world/land.res")
	print("load ", (Time.get_ticks_usec() - t) / 1000.0)
	t = Time.get_ticks_usec()
	d.prepare()
	print("prepare ", (Time.get_ticks_usec() - t) / 1000.0)
	var c := TerrainCollision.new()
	root.add_child(c)
	c.setup(d)
	t = Time.get_ticks_usec()
	var n := 0
	while c.build_next():
		n += 1
	print("collision ", n, " tiles ", (Time.get_ticks_usec() - t) / 1000.0, " ms  mem ", OS.get_static_memory_usage() / 1048576)
	t = Time.get_ticks_usec()
	var s := 0.0
	for i in 100000:
		s += d.height(randf_range(-1000, 1000), randf_range(-1000, 1000))
	print("100k heights ", (Time.get_ticks_usec() - t) / 1000.0)
	t = Time.get_ticks_usec()
	for i in 100000:
		s += d.water_level(randf_range(-1000, 1000), randf_range(-1000, 1000))
	print("100k water ", (Time.get_ticks_usec() - t) / 1000.0)
	_probe.call_deferred(d)
func _probe(d: WorldData) -> void:
	await physics_frame
	await physics_frame
	var space := root.world_3d.direct_space_state
	var worst := 0.0
	var misses := 0
	for i in 20000:
		var x := randf_range(-1020, 1020)
		var z := randf_range(-1020, 1020)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, 500, z), Vector3(x, -60, z)))
		if hit.is_empty():
			misses += 1
		else:
			worst = maxf(worst, absf(hit.position.y - d.height(x, z)))
	print("ray vs query: worst ", worst, " m, misses ", misses)
	quit()
