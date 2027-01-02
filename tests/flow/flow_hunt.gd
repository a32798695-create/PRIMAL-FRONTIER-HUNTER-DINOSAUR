## The whole loop of the game without pictures: menu -> hunter mode -> world -> hunt -> trophy -> coins -> store -> save -> menu.
## Run with tests/flow/run.sh (own save folder). Second run with "-- verify" checks that everything was saved.
extends FlowBot

const PRICE_TEST := &"classic_rifle"


func _ready() -> void:
	await prepare()
	if OS.get_cmdline_user_args().has("verify"):
		await _verify()
	else:
		await _play()
	finish("flow_hunt")


func _play() -> void:
	await get_tree().process_frame
	var start := Time.get_ticks_msec()
	await Router.to_menu()
	check(get_tree().current_scene is MainMenu, "the menu opens (%d ms)" % (Time.get_ticks_msec() - start))
	await seconds(1.5)
	check(Profile.coins == 0 and Profile.level == 1, "a new game starts with nothing: %d coins, level %d" % [Profile.coins, Profile.level])
	var locked := find_button("Dinosaur mode", true)
	check(locked != null, "the menu has DINOSAUR MODE")
	await press("Dinosaur mode")
	await seconds(1.0)
	check(not Router.busy and get_tree().current_scene is MainMenu, "DINOSAUR MODE stays locked")
	check(await press("Back to the hunt"), "the explanation can be closed")
	await seconds(0.6)
	start = Time.get_ticks_msec()
	check(await press("Hunter mode"), "HUNTER MODE can be pressed")
	check(await until_loaded(func() -> bool: return get_tree().current_scene is GameScene and not Router.busy, 40.0), "the world opens (%d ms)" % (Time.get_ticks_msec() - start))
	check(Game.mode == Game.MODE_HUNTER and Game.has_player(), "the hunter is in the world")
	await seconds(2.0)
	await _walk()
	await _hunt()
	await _leave()
	await _store()


func _walk() -> void:
	var from := Game.player.global_position
	hold(&"move_forward", true)
	await seconds(2.0)
	hold(&"move_forward", false)
	await seconds(0.5)
	var way := from.distance_to(Game.player.global_position)
	check(way > 3.0, "walking works: %.1f m in 2 s" % way)


## An open lane far from the camps: people there would join in, and trees would decide whether the test passes.
func _go_hunting() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var camps := WorldInfo.pois(&"camp")
	for i in 400:
		var from := WorldInfo.random_point({"radius": 1.5}, rng)
		if from == Vector3.INF or camps.any(func(c: Dictionary) -> bool: return (c["position"] as Vector3).distance_to(from) < 260.0):
			continue
		var yaw := rng.randf() * TAU
		var way := Vector3(-sin(yaw), 0, -cos(yaw))
		var free := true
		for d in range(3, 50, 2):
			var q := from + way * d
			free = free and WorldInfo.water_depth(q.x, q.z) < 0.1 and absf(WorldInfo.height(q.x, q.z) - from.y) < 1.6 + d * 0.04 \
					and WorldInfo.obstacles_near(q.x, q.z, 1.6).is_empty()
		if free:
			Game.player.global_position = from + Vector3.UP * 0.2
			Game.player.rotation.y = yaw
			print("        hunting ground %s after %d tries" % [from.round(), i + 1])
			await seconds(1.5)
			return


func _hunt() -> void:
	await _go_hunting()
	var p := Game.player
	var at := p.global_position - p.global_basis.z * 45.0
	at.y = WorldInfo.height(at.x, at.z)
	var group: Array = Game.population.call(&"spawn_group", &"tyrannosaurus_rex", at, 1)
	if not check(group.size() == 1, "an animal stands in front of the hunter"):
		return
	var beast := group[0] as Node3D
	# the basic rifle needs many hits for a tyrant, and people of the camp may join in: here the first hit decides
	beast.set(&"health", 25.0)
	var coins := Profile.coins
	var shots := [0]
	Events.weapon_fired.connect(func(_d: WeaponData, _o: Vector3) -> void: shots[0] += 1)
	var left := 110.0
	while bool(beast.call(&"is_alive")) and bool(p.call(&"is_alive")) and left > 0.0:
		# the test is about the loop of the game, not about its difficulty
		(p.get_node("Vitals") as HunterVitals).restore()
		var chest := func() -> Vector3: return beast.global_position + Vector3.UP * (beast.call(&"get_aabb_size") as Vector3).y * 0.55
		await aim(chest, 1.2, 2.0)
		await tap_action(&"fire")
		await seconds(0.3)
		print("        shot %d, %.0f m, animal %.0f, hunter %s" % [shots[0], p.global_position.distance_to(beast.global_position), float(beast.get(&"health")), p.get_node("Vitals").get(&"health") if p.has_node("Vitals") else "?"])
		left -= 1.5
	check(shots[0] > 0, "the rifle fires: %d shots" % shots[0])
	if not check(not bool(beast.call(&"is_alive")), "the animal goes down"):
		return
	await seconds(3.0)
	# walk to it until the prompt appears and claim the trophy
	var focus: Array = [null]
	Events.interaction_focus_changed.connect(func(t: Interactable) -> void: focus[0] = t)
	hold(&"sprint", true)
	hold(&"move_forward", true)
	var near := await until(func() -> bool:
		(p.get_node("Vitals") as HunterVitals).restore()
		look_step(beast.global_position + Vector3.UP * 0.8)
		return focus[0] != null and (focus[0] as Interactable).name == &"Trophy", 30.0)
	hold(&"move_forward", false)
	hold(&"sprint", false)
	check(near, "the prompt appears beside the animal: %.1f m, offered: %s" % [p.global_position.distance_to(beast.global_position),
		(focus[0] as Interactable).prompt if is_instance_valid(focus[0]) else "nothing"])
	await seconds(0.3)
	await tap_action(&"interact", 2.5)
	await until(func() -> bool: return Profile.coins > coins, 4.0)
	check(Profile.coins > coins, "the trophy pays: %d -> %d coins, %d XP" % [coins, Profile.coins, Profile.xp])
	check(Profile.get_stat(&"trophies") > 0.0, "the trophy is counted")


func _leave() -> void:
	await tap_action(&"pause")
	await seconds(0.6)
	check(get_tree().paused, "the pause menu stops the game")
	check(await press("Main menu"), "the pause menu leads back")
	await seconds(0.8)
	if not Router.busy and not get_tree().current_scene is MainMenu:
		check(await press("Main menu"), "and asks before")
	check(await until_loaded(func() -> bool: return get_tree().current_scene is MainMenu and not Router.busy, 20.0), "back in the main menu")
	check(not get_tree().paused, "the menu is not paused")
	await seconds(1.0)


func _store() -> void:
	var data := Db.weapon(PRICE_TEST)
	check(not Profile.owns_weapon(PRICE_TEST), "the next rifle is not owned yet")
	var before := Profile.coins
	if before < data.price:
		Profile.add_coins(data.price - before, &"test")
	while Profile.level < data.required_level:
		Profile.add_xp(50)
	check(await press("Weapon store"), "the store opens")
	await seconds(1.2)
	var card: StoreCard = null
	for c: Node in get_tree().root.find_children("*", "BaseButton", true, false):
		if c is StoreCard and (c as StoreCard).data.id == PRICE_TEST:
			card = c
	if not check(card != null, "the store lists the rifle"):
		return
	await tap(card)
	await seconds(0.5)
	check(await press("Buy weapon"), "the buy button works")
	await seconds(0.6)
	check(await press("Buy"), "the store asks before it takes the coins")
	await seconds(0.8)
	check(Profile.owns_weapon(PRICE_TEST), "the rifle is bought")
	check(Profile.coins < data.price, "and paid: %d coins left" % Profile.coins)
	Save.save_now()


func _verify() -> void:
	await get_tree().process_frame
	check(Profile.owns_weapon(PRICE_TEST), "the rifle is still owned after a restart")
	check(Profile.xp > 0 or Profile.level > 1, "experience is kept: level %d, %d XP" % [Profile.level, Profile.xp])
	await Router.to_menu()
	await seconds(0.5)
	check(get_tree().current_scene is MainMenu, "the menu opens")
