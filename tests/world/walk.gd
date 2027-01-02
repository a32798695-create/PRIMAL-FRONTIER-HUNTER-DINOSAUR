## Headless test of the world: builds it, lets the focus run 320 m through four territories, checks queries, collision and streaming time.
## godot --headless --path . res://tests/world/walk.tscn
extends Node

const PATHS: Array[Array] = [
	[Vector2(58, 520), Vector2(20, 360), Vector2(-40, 220)], [Vector2(-300, 200), Vector2(-430, 110), Vector2(-470, -60)], [Vector2(-430, 590), Vector2(-700, 620)], [Vector2(440, 600), Vector2(600, 660)]]
const SPEED := 12.0

var _bad: int = 0


func _ready() -> void:
	var world: World = (load("res://scenes/world/world.tscn") as PackedScene).instantiate()
	add_child(world)
	var walker := Node3D.new()
	add_child(walker)
	var cam := Camera3D.new()
	walker.add_child(cam)
	cam.position.y = 1.7
	walker.position = Vector3(58, world_y(world, 58, 520), 520)
	var t := Time.get_ticks_msec()
	await world.build(walker.position)
	print("built in ", Time.get_ticks_msec() - t, " ms")
	world.set_focus_node(walker)
	_expect(world.is_world_ready, "world is ready")
	_expect(world.territory(58, 520) == &"hunter_camps", "territory at the camp")
	_expect(world.water_height(130, 70) > 0.0 or world.water_height(150, 36) > 0.0, "river has water")
	_expect(world.pois(&"spawn_hunter")[0]["id"] == &"spawn_main_camp", "first spawn is the main camp")
	var kinds: Dictionary = {}
	for p: Dictionary in world.pois():
		kinds[p["kind"]] = int(kinds.get(p["kind"], 0)) + 1
	print(kinds)
	for need: Array in [["cave", 6], ["nest", 12], ["bones", 8], ["viewpoint", 10], ["drink", 20], ["feed", 25], ["lair", 8], ["camp", 5], ["lake", 3], ["trader", 1], ["waterfall", 1], ["ruin", 3], ["patrol_route", 3]]:
		_expect(int(kinds.get(StringName(need[0]), 0)) >= int(need[1]), "%s: at least %d" % need)
	var space := world.get_world_3d().direct_space_state
	var worst := 0
	var sum := 0
	var frames := 0
	var hits := 0
	for path: Array in PATHS:
		for leg in path.size() - 1:
			var a: Vector2 = path[leg]
			var b: Vector2 = path[leg + 1]
			var steps := int(a.distance_to(b) / (SPEED / 60.0))
			for i in steps:
				var q := a.lerp(b, float(i) / steps)
				walker.position = Vector3(q.x, world.height(q.x, q.y), q.y)
				var t0 := Time.get_ticks_usec()
				world._process(1.0 / 60.0)
				var took := Time.get_ticks_usec() - t0
				worst = maxi(worst, took)
				sum += took
				frames += 1
				if i % 30 == 0:
					await get_tree().physics_frame
					var ray := PhysicsRayQueryParameters3D.create(walker.position + Vector3.UP * 30.0, walker.position + Vector3.DOWN * 30.0, 1)
					var hit := space.intersect_ray(ray)
					_expect(not hit.is_empty(), "ground below (%.0f, %.0f)" % [q.x, q.y])
					for o: Vector3 in world.obstacles_near(q.x, q.y, 12.0):
						var from := Vector3(o.x + o.z + 1.0, world.height(o.x, o.y) + 1.5, o.y)
						var side := PhysicsRayQueryParameters3D.create(from, from - Vector3(o.z + 1.0, 0, 0), 1)
						hits += 1 if not space.intersect_ray(side).is_empty() else 0
	print("streaming: %d frames, mean %.2f ms, worst %.2f ms, %d trunks hit by rays, near trees %d, tree cells %d, undergrowth cells %d" % [frames, sum / 1000.0 / frames, worst / 1000.0, hits,
		world.vegetation._near.size(), world.vegetation.trees.cells.size(), world.vegetation.under.cells.size()])
	_expect(hits > 20, "trunks have collision")
	t = Time.get_ticks_usec()
	for i in 2000:
		world.obstacles_near(-430.0 + i * 0.01, 110.0, 8.0)
	print("obstacles_near: %.1f us" % ((Time.get_ticks_usec() - t) / 2000.0))
	print("walk test: ", "passed" if _bad == 0 else "%d failures" % _bad)
	world.queue_free()
	await get_tree().process_frame
	get_tree().quit(0 if _bad == 0 else 1)


func world_y(_w: World, _x: float, _z: float) -> float:
	return 20.0


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_bad += 1
		printerr("FAILED: ", what)
