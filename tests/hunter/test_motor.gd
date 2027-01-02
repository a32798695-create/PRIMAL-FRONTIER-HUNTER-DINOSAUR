## Walking, sprinting, steps, slopes, crouching, jumping and falling on a course with known numbers.
extends HunterTest

var world: CourseWorld
var hunter: Hunter


func _start(at: Vector3, yaw: float = 0.0) -> void:
	world = CourseWorld.new()
	bench.add_child(world)
	WorldInfo.register_world(world)
	hunter = (load("res://scenes/hunter/hunter.tscn") as PackedScene).instantiate() as Hunter
	bench.add_child(hunter)
	hunter.global_position = at
	hunter.rotation.y = yaw
	hunter.head.snap()
	await frames(20)


func test_walk_and_sprint_speed() -> void:
	await _start(Vector3(40, 0.05, 40))
	press(&"move_forward")
	await seconds(1.0)
	check_near(hunter.motor.ground_speed, HunterMotor.WALK_SPEED, 0.15, "walk speed")
	press(&"sprint")
	await seconds(1.5)
	check_near(hunter.motor.ground_speed, HunterMotor.SPRINT_SPEED, 0.25, "sprint speed")
	check(hunter.vitals.stamina < 95.0, "sprinting costs stamina")
	release(&"sprint")
	release(&"move_forward")
	await seconds(0.8)
	check_near(hunter.motor.ground_speed, 0.0, 0.05, "stops")
	check_near(hunter.global_position.x, 40.0, 0.05, "walked straight")


func test_stamina_runs_out() -> void:
	await _start(Vector3(40, 0.05, 200))
	press(&"move_forward")
	press(&"sprint")
	await seconds(12.5)
	check(hunter.vitals.exhausted, "exhausted after 11 s")
	check_near(hunter.motor.ground_speed, HunterMotor.WALK_SPEED, 0.3, "falls back to walking")
	release(&"sprint")
	release(&"move_forward")
	await seconds(4.0)
	check(not hunter.vitals.exhausted, "second wind")


func test_low_step_is_climbed_high_ledge_is_not() -> void:
	await _start(Vector3(0, 0.05, -2))
	press(&"move_forward")
	await seconds(1.35)
	check_near(hunter.global_position.y, 0.3, 0.06, "stands on the 30 cm step")
	check(hunter.global_position.z < -5.2, "moved on")
	release(&"move_forward")
	hunter.motor.teleport(Vector3(6, 0.05, -2))
	await frames(5)
	press(&"move_forward")
	await seconds(2.0)
	release(&"move_forward")
	check(hunter.global_position.y < 0.1, "a 90 cm ledge blocks")


func test_slopes() -> void:
	await _start(Vector3(-8, 0.05, -6))
	press(&"move_forward")
	await seconds(2.2)
	release(&"move_forward")
	check(hunter.global_position.y > 1.5, "walks up 30 degrees, y = %.2f" % hunter.global_position.y)
	hunter.motor.teleport(Vector3(-14, 0.05, -6))
	await frames(5)
	press(&"move_forward")
	await seconds(2.2)
	release(&"move_forward")
	check(hunter.global_position.y < 0.9, "58 degrees are too steep, y = %.2f" % hunter.global_position.y)


func test_crouch_needs_room_to_stand() -> void:
	await _start(Vector3(-4, 0.05, 16))
	check(hunter.motor.set_crouched(true), "crouches")
	press(&"move_forward")
	await seconds(2.4)
	release(&"move_forward")
	check(absf(hunter.global_position.z - 12.0) < 1.5, "crept under the roof, z = %.2f" % hunter.global_position.z)
	check(not hunter.motor.set_crouched(false), "no room to stand up")
	check_near(hunter.head.global_position.y, HunterCamera.EYE_CROUCH, 0.08, "low eye")


func test_jump_and_fall_damage() -> void:
	await _start(Vector3(40, 0.05, 40))
	await tap(&"jump")
	var top := 0.0
	for i in 30:
		await frames(1)
		top = maxf(top, hunter.global_position.y)
	check(top > 0.5 and top < 0.85, "jump height %.2f" % top)
	await seconds(0.6)
	hunter.motor.teleport(Vector3(40, 3.0, 40))
	await seconds(1.5)
	check_near(hunter.vitals.health, 100.0, 0.01, "three metres are harmless")
	hunter.motor.teleport(Vector3(40, 8.0, 40))
	await seconds(1.8)
	check(hunter.vitals.health < 75.0 and hunter.vitals.health > 40.0, "eight metres hurt, health %.0f" % hunter.vitals.health)
	hunter.motor.teleport(Vector3(40, 26.0, 40))
	await seconds(2.4)
	check(not hunter.is_alive(), "26 m are deadly")
	await seconds(4.5)
	check(hunter.is_alive(), "wakes up again")
	check_near(hunter.vitals.health, 100.0, 0.01, "healthy after waking up")


func test_swimming() -> void:
	await _start(Vector3(16, 0.05, 0), -PI / 2.0)
	# the sandbox floor has no hole: take the collision away below the pool
	for b in world.get_children():
		if b is StaticBody3D and (b as StaticBody3D).position == Vector3.ZERO:
			b.queue_free()
	press(&"move_forward")
	await seconds(6.0)
	check(hunter.motor.swimming, "swims, submersion %.2f at x %.1f" % [hunter.motor.submersion, hunter.global_position.x])
	check(hunter.head.global_position.y > CourseWorld.WATER_Y, "the eye stays above the water: %.2f" % hunter.head.global_position.y)
	check(hunter.motor.ground_speed < 2.2, "swimming is slow")
	release(&"move_forward")


func test_step_events_and_surface() -> void:
	await _start(Vector3(0, 0.15, 14))
	var seen: Array[StringName] = []
	var radii: Array[float] = []
	hunter.motor.stepped.connect(func(_l: bool, s: StringName, _v: float) -> void: seen.append(s))
	var on_noise := func(_p: Vector3, r: float, _s: Node, kind: StringName) -> void:
		if kind == &"footstep":
			radii.append(r)
	Events.noise_emitted.connect(on_noise)
	press(&"move_forward")
	await seconds(1.2)
	check(seen.size() >= 3, "%d steps in 1.2 s" % seen.size())
	check(&"wood" in seen, "surface meta of the floor is used: %s" % str(seen))
	release(&"move_forward")
	Events.noise_emitted.disconnect(on_noise)
	check(radii.size() == seen.size() and radii.max() < 20.0, "walking is heard up to %s m" % str(radii))
