## Headless check of the player's animal: movement, needs, activities at places, attacks with target assist, both abilities, darts,
## death and waking up, for every species that has a model. Exit code = number of failures.
## Run: godot --headless --fixed-fps 30 --path . res://tests/dinosaurs/test_player.tscn [-- --species=velociraptor]
extends Node3D

var failures := 0
var beast: PlayerDinosaur
var heard: Dictionary = {}
var _world: WorldBase


class Victim:
	extends CharacterBody3D
	var health := 400.0
	var hits := 0
	var effects: Array[StringName] = []

	func _init() -> void:
		add_to_group(&"npcs")

	func apply_damage(info: DamageInfo) -> void:
		health -= info.amount
		hits += 1

	func apply_status(id: StringName, _seconds: float, _strength: float, _source: Node) -> void:
		effects.append(id)

	func is_alive() -> bool:
		return health > 0.0

	func get_faction() -> StringName:
		return &"human"

	func get_visibility_factor() -> float:
		return 1.0

	func get_body_radius() -> float:
		return 0.35


func _ready() -> void:
	var only := ""
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--species="):
			only = arg.trim_prefix("--species=")
	_world = (load("res://tests/sandbox/flat_world.tscn") as PackedScene).instantiate() as WorldBase
	add_child(_world)
	WorldInfo.register_world(_world)
	Climate.running = false
	Climate.set_time(10.0)
	for s: StringName in [&"player_health_changed", &"player_stamina_changed", &"dino_needs_changed", &"ability_cooldown", &"player_damaged", &"player_died", &"player_respawned",
			&"dino_activity_done", &"interaction_focus_changed", &"dino_sense_changed", &"hit_confirmed", &"footprint_made", &"noise_emitted"]:
		_listen(s)
	for d: DinosaurData in Db.dinosaurs:
		if (only == "" or str(d.id) == only) and ResourceLoader.exists(PlayerDinosaur.RIG % d.id):
			await _test(d)
	print("test_player: %s" % ("PASS" if failures == 0 else "%d failures" % failures))
	get_tree().quit(failures)


func _listen(s: StringName) -> void:
	heard[s] = []
	var n := 0
	for x: Dictionary in Events.get_signal_list():
		if x["name"] == s:
			n = (x["args"] as Array).size()
	match n:
		1: Events.connect(s, func(a: Variant) -> void: (heard[s] as Array).append([a]))
		2: Events.connect(s, func(a: Variant, b: Variant) -> void: (heard[s] as Array).append([a, b]))
		3: Events.connect(s, func(a: Variant, b: Variant, c: Variant) -> void: (heard[s] as Array).append([a, b, c]))
		4: Events.connect(s, func(a: Variant, b: Variant, c: Variant, d: Variant) -> void: (heard[s] as Array).append([a, b, c, d]))
		5: Events.connect(s, func(a: Variant, b: Variant, c: Variant, d: Variant, e: Variant) -> void: (heard[s] as Array).append([a, b, c, d, e]))


func check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print(("  ok    " if ok else "  FAIL  ") + what)


func live(seconds: float) -> void:
	for i: int in int(seconds * 30.0):
		await get_tree().process_frame


func tap(action: StringName) -> void:
	Input.action_press(action)
	await live(0.1)
	Input.action_release(action)


func forget() -> void:
	for k: StringName in heard:
		(heard[k] as Array).clear()


func _test(d: DinosaurData) -> void:
	print(d.display_name)
	Game.begin(Game.MODE_DINOSAUR)
	forget()
	beast = (load("res://scenes/dinosaurs/player_dinosaur.tscn") as PackedScene).instantiate() as PlayerDinosaur
	beast.setup(d.id)
	add_child(beast)
	beast.teleport(Vector3.ZERO, 0.0)
	Game.register_player(beast)
	await live(0.5)
	check(beast.data.id == d.id and beast.is_in_group(&"player") and not beast.is_in_group(&"dinosaurs"), "enters the world as the player")
	check(not (heard[&"player_health_changed"] as Array).is_empty() and not (heard[&"dino_needs_changed"] as Array).is_empty(), "tells the HUD its health and needs")
	# --- movement
	PlayerInput.touch_move = Vector2(0, 0.4)
	await live(2.0)
	check(absf(beast.move_speed - d.walk_speed * 1.1) < d.walk_speed * 0.25, "walks: %.1f m/s" % beast.move_speed)
	PlayerInput.touch_move = Vector2(0, 1)
	Input.action_press(&"sprint")
	await live(4.0)
	check(beast.move_speed > d.run_speed * 0.9, "runs: %.1f of %.1f m/s" % [beast.move_speed, d.run_speed])
	check(beast.stamina < 0.95, "running costs breath: %.2f" % beast.stamina)
	check(not (heard[&"footprint_made"] as Array).is_empty(), "leaves %d footprints" % (heard[&"footprint_made"] as Array).size())
	Input.action_release(&"sprint")
	PlayerInput.touch_move = Vector2.ZERO
	await live(3.0)
	check(beast.move_speed < 0.1, "stops")
	# --- attack
	var near := beast.reach() + 0.4
	var v := Victim.new()
	v.health = 9000.0
	add_child(v)
	v.global_position = beast.global_position + beast.forward().rotated(Vector3.UP, 0.5) * near
	await live(0.4)
	await tap(&"dino_attack")
	await live(1.8)
	check(v.hits > 0, "bites what stands beside its nose: %d hits" % v.hits)
	check(not (heard[&"hit_confirmed"] as Array).is_empty(), "the hit is confirmed")
	check((heard[&"ability_cooldown"] as Array).any(func(a: Array) -> bool: return a[0] == 0 and a[2] > 0.0), "the attack reports its pause")
	# --- abilities
	for slot: int in [1, 2]:
		var id := d.ability_1 if slot == 1 else d.ability_2
		var span: Vector2 = DinoAbilities.TABLE[id]["range"]
		v.global_position = beast.global_position + beast.forward() * clampf((span.x + minf(span.y, 14.0)) * 0.5, near * 0.9, 14.0)
		var hits := v.hits
		v.effects.clear()
		await tap(StringName("dino_ability_%d" % slot))
		check(beast.current_action() == id, "%s begins" % id)
		await live(5.5)
		check((heard[&"ability_cooldown"] as Array).any(func(a: Array) -> bool: return a[0] == slot and a[2] > 0.0), "%s reports its pause; %d hits, effects %s, own effects %s" % [id, v.hits - hits, v.effects, beast.status._time.keys()])
		check(beast.current_action() == &"" and not beast.abilities.is_charging() and not beast.airborne, "%s ends" % id)
	# --- roar and sense
	forget()
	await live(1.5)
	await tap(&"dino_roar")
	await live(4.0)
	check((heard[&"noise_emitted"] as Array).any(func(a: Array) -> bool: return a[3] == &"roar"), "roars")
	await tap(&"dino_sense")
	await live(0.5)
	check(beast.scent.active, "scent vision on")
	await tap(&"dino_sense")
	await live(0.5)
	check(not beast.scent.active, "scent vision off")
	# --- activities
	v.global_position = beast.global_position + Vector3(0, 0, 400)
	for kind: StringName in [&"eat", &"drink", &"rest", &"mark"]:
		beast.needs.fill(0.3)
		forget()
		var place := DinoPlace.make(kind, "Test", &"food", 2.5, 0.5, 2.5)
		add_child(place)
		place.global_position = beast.global_position + beast.forward().rotated(Vector3.UP, 0.8) * (beast.get_body_radius() * 2.2 + 1.0)
		await live(0.5)
		check(beast.interaction.focus == place, "%s is offered" % kind)
		await tap(&"interact")
		await live(0.3)
		check(beast.deed != null, "%s begins" % kind)
		var t := 0.0
		while beast.deed != null and t < 30.0:
			await live(0.1)
			t += 0.1
		var need: float = {&"eat": beast.needs.hunger, &"drink": beast.needs.thirst, &"rest": beast.needs.energy, &"mark": 0.8}[kind]
		check(absf(need - 0.8) < 0.04, "%s fills its need to %.2f in %.1f s" % [kind, need, t])
		check((heard[&"dino_activity_done"] as Array).size() == 1, "%s reports that it is done" % kind)
		place.queue_free()
		await live(2.0)
	forget()
	beast.perform(&"eat", beast.global_position + beast.forward() * 3.0, 5.0, 0.4)
	await live(2.5)
	PlayerInput.touch_move = Vector2(0, 1)
	await live(0.5)
	PlayerInput.touch_move = Vector2.ZERO
	check(beast.deed == null and (heard[&"dino_activity_done"] as Array).is_empty(), "moving ends an activity early")
	# --- darts, death, waking up
	await live(1.5)
	var dart := DamageInfo.make(1.0, DamageInfo.Kind.TRANQUILIZER, v, beast.global_position, Vector3.FORWARD)
	dart.tranq_power = d.tranq_resistance * 1.5
	beast.apply_damage(dart)
	await live(1.0)
	check(beast.life == Dinosaur.Life.SLEEPING and beast.is_alive(), "falls asleep from darts")
	await live(11.0)
	check(beast.is_active(), "wakes up by itself")
	var calm := beast.health
	forget()
	beast.apply_damage(DamageInfo.make(beast.max_health * 0.3, DamageInfo.Kind.BULLET, v, beast.global_position, Vector3.FORWARD))
	check(beast.health < calm and (heard[&"player_damaged"] as Array).size() == 1, "feels a shot")
	beast.apply_damage(DamageInfo.make(beast.max_health * 20.0, DamageInfo.Kind.BULLET, v, beast.global_position, Vector3.FORWARD))
	check(not beast.is_alive() and (heard[&"player_died"] as Array).size() == 1 and heard[&"player_died"][0][1] == &"hunter", "dies by a hunter")
	await live(4.5)
	check(beast.is_alive() and (heard[&"player_respawned"] as Array).size() == 1, "wakes up again")
	check(beast.health >= beast.max_health * 0.99 and beast.needs.hunger > 0.85, "healthy and fed")
	PlayerInput.touch_move = Vector2(0, 1)
	await live(5.0)
	check(beast.move_speed > d.walk_speed, "gets up and walks on: %.1f m/s" % beast.move_speed)
	PlayerInput.touch_move = Vector2.ZERO
	beast.queue_free()
	v.queue_free()
	Game.finish()
	await live(0.3)
