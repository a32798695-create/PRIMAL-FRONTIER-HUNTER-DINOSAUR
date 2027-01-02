## Shooting: hits, falloff, travel time, ammunition, every kind of reload, switching.
extends HunterTest

var world: CourseWorld
var hunter: Hunter
var target: TargetDummy


func _start(ids: Array[StringName], distance: float = 20.0) -> void:
	Profile.load_state({})
	for id in ids:
		if id != &"basic_hunting_rifle":
			Profile.owned_weapons.append(id)
	Profile.equipped_weapons.assign([&"", &"", &""])
	for i in ids.size():
		Profile.equipped_weapons[i] = ids[i]
	world = CourseWorld.new()
	bench.add_child(world)
	WorldInfo.register_world(world)
	hunter = (load("res://scenes/hunter/hunter.tscn") as PackedScene).instantiate() as Hunter
	bench.add_child(hunter)
	hunter.global_position = Vector3(40, 0.05, 40)
	hunter.head.snap()
	target = TargetDummy.new()
	bench.add_child(target)
	target.global_position = Vector3(40, 0, 40 - distance)
	await seconds(1.0)


## Turns the camera so that the crosshair lies on a point. Hands sway, so the real direction of the camera is corrected a few times.
func _look_at(p: Vector3) -> void:
	for i in 4:
		var d := (p - hunter.head.camera.global_position).normalized()
		var f := -hunter.head.camera.global_basis.z
		hunter.rotation.y += wrapf(atan2(-d.x, -d.z) - atan2(-f.x, -f.z), -PI, PI)
		hunter.head.pitch += rad_to_deg(asin(d.y) - asin(f.y))
		await frames(1)


func _shoot() -> void:
	press(&"fire")
	await frames(2)
	release(&"fire")


func test_hit_reaches_the_zone_under_the_crosshair() -> void:
	await _start([&"basic_hunting_rifle"])
	press(&"aim")
	await seconds(0.6)
	check(hunter.weapons.aiming, "aims")
	var seen: Array = []
	Events.hit_confirmed.connect(func(z: StringName, d: bool) -> void: seen.append([z, d]), CONNECT_ONE_SHOT)
	await _look_at(target.global_position + Vector3(1.05, 1.65, 0.17))
	await _shoot()
	await seconds(0.3)
	check_equal(target.hits, 1, "one hit")
	if target.last != null:
		check_equal(target.last.zone, &"head", "zone")
		check_near(target.last.amount, Db.weapon(&"basic_hunting_rifle").damage, 0.01, "full damage at 20 m")
		check(target.last.is_from_player(), "source is the player")
	check(seen.size() == 1 and seen[0][0] == &"head", "hit_confirmed for the HUD")
	release(&"aim")


func test_falloff_drop_and_travel_time() -> void:
	await _start([&"basic_hunting_rifle"], 160.0)
	var d := Db.weapon(&"basic_hunting_rifle")
	check_near(d.damage_at(d.max_range), d.damage * 0.45, 0.01, "falloff at max range")
	var from := Vector3(40, 1.05, 40)
	var dir := (target.global_position + Vector3(0, 1.20, 0.25) - from).normalized()
	var t := 0.0
	hunter.projectiles.launch(d, from, dir, hunter, from, 1.0, [hunter.get_rid()])
	while target.hits == 0 and t < 1.0:
		await frames(1)
		t += 1.0 / 60.0
	check_equal(target.hits, 1, "arrives")
	check_near(t, 160.0 / d.muzzle_velocity, 0.05, "travel time")
	if target.last != null:
		# 160 m at 640 m/s: a quarter of a second, about 30 cm of drop
		check_near(target.last.position.y, 1.20 - 0.5 * 9.81 * pow(160.0 / d.muzzle_velocity, 2.0), 0.06, "drop")
		check(target.last.amount < d.damage * 0.9, "less damage far away")


func test_magazine_runs_dry_and_reloads_by_itself() -> void:
	await _start([&"basic_hunting_rifle"])
	var s := hunter.weapons.current()
	await _look_at(target.global_position + Vector3(0, 1.0, 0))
	for i in 5:
		await _shoot()
		await seconds(1.0 / s.data.fire_rate + 0.15)
	check_equal(s.magazine, 0, "five shots")
	check_equal(s.reserve, s.data.reserve_ammo, "reserve untouched")
	await _shoot()
	await seconds(0.3)
	check_equal(hunter.weapons.state, WeaponController.State.RELOAD, "reloads when empty")
	await seconds(s.data.reload_time)
	check_equal(s.magazine, 5, "full again")
	check_equal(s.reserve, s.data.reserve_ammo - 5, "taken from the reserve")


func test_fire_rate_is_respected() -> void:
	await _start([&"basic_hunting_rifle"])
	var s := hunter.weapons.current()
	for i in 20:
		await _shoot()
		await frames(4)
	# 20 presses in 2 s, the bolt allows one shot each 1.25 s
	check(s.magazine >= 3, "bolt action cannot be hammered: %d left" % s.magazine)


func test_switching_keeps_ammunition() -> void:
	await _start([&"basic_hunting_rifle", &"compact_shotgun", &"tranquilizer_rifle"])
	await _shoot()
	await seconds(0.3)
	await tap(&"weapon_2")
	await seconds(1.4)
	check_equal(hunter.weapons.data().id, &"compact_shotgun", "slot 2")
	check_equal(hunter.weapons.state, WeaponController.State.READY, "ready")
	await tap(&"weapon_prev")
	await seconds(1.4)
	check_equal(hunter.weapons.data().id, &"basic_hunting_rifle", "back to slot 1")
	check_equal(hunter.weapons.current().magazine, 4, "remembers its rounds")


func test_shotgun_is_one_blow_and_loads_shell_by_shell() -> void:
	await _start([&"compact_shotgun"], 5.0)
	var s := hunter.weapons.current()
	await _look_at(target.global_position + Vector3(-0.2, 1.05, 0.25))
	press(&"aim")
	await seconds(0.5)
	await _shoot()
	await seconds(0.3)
	check(target.hits <= 3 and target.hits >= 1, "pellets are bundled per zone: %d" % target.hits)
	release(&"aim")
	var got := target.max_health - target.health
	check(got > s.data.damage * 5.0, "most pellets hit at 5 m: %.0f" % got)
	await seconds(1.0)
	await _shoot()
	await seconds(1.2)
	check_equal(s.magazine, s.data.magazine_size - 2, "two shots")
	await tap(&"reload")
	await seconds(s.data.reload_time + 1.0)
	check(s.magazine > s.data.magazine_size - 2, "shells go in one by one")
	await _shoot()
	await seconds(1.6)
	check(hunter.weapons.state != WeaponController.State.RELOAD, "a shot interrupts the reload")


func test_dart_puts_to_sleep() -> void:
	await _start([&"tranquilizer_rifle"], 15.0)
	target.resistance = Db.weapon(&"tranquilizer_rifle").tranq_power * 1.5
	press(&"aim")
	await seconds(0.6)
	for i in 2:
		await _look_at(target.global_position + Vector3(-0.3, 1.12, 0.25))
		await _shoot()
		await seconds(1.9)
	release(&"aim")
	check_equal(target.hits, 2, "two darts")
	check(target.last != null and target.last.kind == DamageInfo.Kind.TRANQUILIZER, "kind")
	check(not target.is_alive(), "asleep")
	check(target.health > 150.0, "hardly hurt")
