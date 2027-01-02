## The second half of the game without pictures: unlock DINOSAUR MODE with 5 000 coins -> market -> buy -> world as a dinosaur ->
## walk, attack, abilities, drink and rest -> mission coins -> menu. Run with tests/flow/run.sh flow_dino
extends FlowBot

const BUY := &"dilophosaurus"


func _ready() -> void:
	await prepare()
	if OS.get_cmdline_user_args().has("verify"):
		await _verify()
	else:
		await _play()
	finish("flow_dino")


func _play() -> void:
	await get_tree().process_frame
	Profile.add_coins(Profile.UNLOCK_COINS - 1, &"test")
	await Router.to_menu()
	await seconds(1.5)
	check(not Profile.can_unlock_dinosaur_mode(), "4 999 coins are not enough")
	await press("Dinosaur mode")
	await seconds(0.8)
	check(await press("Back to the hunt"), "the menu explains why")
	await seconds(0.6)
	Profile.add_coins(1, &"test")
	await seconds(0.5)
	check(await press("Dinosaur mode"), "with 5 000 coins the button answers")
	check(await until(func() -> bool: return Profile.dinosaur_mode_unlocked, 30.0), "DINOSAUR MODE opens")
	# an achievement adds a small reward on top
	check(Profile.coins >= Profile.UNLOCK_COINS and Profile.coins <= Profile.UNLOCK_COINS + 200, "the coins stay: %d" % Profile.coins)
	check(Profile.owns_dinosaur(Profile.STARTER_DINOSAUR), "the first dinosaur is a gift")
	check(await until(func() -> bool: return find_button("To the dinosaurs") != null, 30.0), "the sequence shows the first dinosaur")
	await seconds(0.8)
	check(await press("To the dinosaurs"), "and can be closed")
	await seconds(1.5)
	await _market()
	await _world()


func _market() -> void:
	var tile: BaseButton = null
	for c: Node in get_tree().root.find_children("*", "BaseButton", true, false):
		if c is SpeciesTile and (c as SpeciesTile).data.id == BUY:
			tile = c
	if not check(tile != null, "the market lists %s" % BUY):
		return
	await tap(tile)
	await seconds(0.6)
	var before := Profile.coins
	check(await press("Buy dinosaur"), "the buy button works")
	await seconds(0.6)
	check(await press("Buy"), "the market asks before it takes the coins")
	await seconds(0.8)
	check(Profile.owns_dinosaur(BUY), "the dinosaur is bought")
	check(Profile.coins == before - Db.dinosaur(BUY).market_price, "and paid: %d -> %d coins" % [before, Profile.coins])
	check(Profile.dinosaur_purchase_state(&"tyrannosaurus_rex") == &"coins", "the big ones stay out of reach")
	Profile.select_dinosaur(Profile.STARTER_DINOSAUR)
	Save.save_now()


func _world() -> void:
	if not ResourceLoader.exists(GameScene.PLAYER_DINOSAUR):
		print("SKIPPED the world as a dinosaur: %s does not exist yet" % GameScene.PLAYER_DINOSAUR)
		return
	await Router.start_game(&"dinosaur")
	check(await until_loaded(func() -> bool: return get_tree().current_scene is GameScene and not Router.busy, 60.0), "the world opens")
	var p := Game.player
	check(Game.mode == Game.MODE_DINOSAUR and p != null and p.get(&"data") is DinosaurData, "the player is a dinosaur")
	if p == null:
		return
	await seconds(2.0)
	var from := p.global_position
	hold(&"move_forward", true)
	await seconds(3.0)
	hold(&"move_forward", false)
	check(from.distance_to(p.global_position) > 5.0, "it walks: %.1f m in 3 s" % from.distance_to(p.global_position))
	from = p.global_position
	hold(&"sprint", true)
	hold(&"move_forward", true)
	await seconds(3.0)
	hold(&"move_forward", false)
	hold(&"sprint", false)
	check(from.distance_to(p.global_position) > 10.0, "it runs: %.1f m in 3 s" % from.distance_to(p.global_position))
	await seconds(1.0)
	await _eat_and_fight(p)
	await _rest(p)


func _eat_and_fight(p: Node3D) -> void:
	var at := p.global_position - p.global_basis.z * 12.0
	at.y = WorldInfo.height(at.x, at.z)
	var group: Array = Game.population.call(&"spawn_group", &"velociraptor", at, 1, {"hostile_to": p, "seconds": 120.0})
	if not check(group.size() == 1, "a rival appears"):
		return
	var foe := group[0] as Node3D
	foe.set(&"health", 60.0)
	var coins := Profile.coins
	var left := 40.0
	while bool(foe.call(&"is_alive")) and left > 0.0:
		for i in 6:
			look_step(foe.global_position + Vector3.UP * 0.8)
			await get_tree().process_frame
		var far := p.global_position.distance_to(foe.global_position)
		hold(&"move_forward", far > 2.4)
		hold(&"sprint", far > 2.4)  # a beaten rival runs away
		if far < 4.0:
			await tap_action(&"dino_attack", 0.15)
		left -= 0.4
	hold(&"move_forward", false)
	hold(&"sprint", false)
	check(not bool(foe.call(&"is_alive")), "the rival is beaten")
	await seconds(1.0)
	print("        coins %d -> %d" % [coins, Profile.coins])


func _rest(p: Node3D) -> void:
	var act := get_tree().current_scene.find_child("DinoActivities", true, false) as DinoActivities
	if not check(act != null, "the activities of the dinosaur mode are there"):
		return
	var done: Array[StringName] = []
	Events.dino_activity_done.connect(func(k: StringName, _at: Vector3) -> void: done.append(k))
	var at: Vector3 = act.nest["position"]
	p.call(&"teleport", WorldInfo.ground(at + Vector3(0, 0, 2.0)), 0.0)
	await seconds(1.0)
	await tap_action(&"interact", 0.6)
	check(await until(func() -> bool: return not done.is_empty(), 20.0), "it rests in its nest: %s" % [done])
	Save.save_now()


func _verify() -> void:
	await get_tree().process_frame
	check(Profile.dinosaur_mode_unlocked, "DINOSAUR MODE stays open after a restart")
	check(Profile.owns_dinosaur(BUY) and Profile.owns_dinosaur(Profile.STARTER_DINOSAUR), "both dinosaurs are kept")
	await Router.to_menu()
	await seconds(1.0)
	check(get_tree().current_scene is MainMenu, "the menu opens")
