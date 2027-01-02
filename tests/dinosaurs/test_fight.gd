## Headless check that every wild animal can really fight: against somebody who stands, walks away or circles around it.
## Run: godot --headless --fixed-fps 30 --path . res://tests/dinosaurs/test_fight.tscn [-- --species=velociraptor --trace]
extends Node3D

const Victim := preload("res://tests/dinosaurs/victim.gd")
const SECONDS := 24.0

var failures := 0
var trace := false
var _pop: DinosaurPopulation


func _ready() -> void:
	var only := ""
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--species="):
			only = arg.trim_prefix("--species=")
		trace = trace or arg == "--trace"
	var world := (load("res://tests/sandbox/flat_world.tscn") as PackedScene).instantiate() as WorldBase
	add_child(world)
	# Without a registered world the population starts empty.
	_pop = (load("res://scenes/dinosaurs/dinosaur_population.tscn") as PackedScene).instantiate() as DinosaurPopulation
	add_child(_pop)
	WorldInfo.register_world(world)
	Climate.running = false
	Climate.set_time(10.0)
	for d: DinosaurData in Db.dinosaurs:
		if (only == "" or str(d.id) == only) and ResourceLoader.exists(DinosaurPopulation.scene_path(d.id)):
			for walk: int in Victim.Walk.values():
				await _duel(d, walk)
	if only == "" or only == "velociraptor":
		await _pack_call()
	print("test_fight: %s" % ("PASS" if failures == 0 else "%d failures" % failures))
	get_tree().quit(failures)


func check(ok: bool, what: String) -> void:
	failures += int(not ok)
	print(("  ok    " if ok else "  FAIL  ") + what)


## A call brings the own herd, and nobody else.
func _pack_call() -> void:
	var v := Victim.new()
	add_child(v)
	var mine := _pop.spawn_group(&"velociraptor", Vector3(0, 0, -16), 3, {"fixed": true, "variant": &""})
	var strangers := _pop.spawn_group(&"velociraptor", Vector3(45, 0, -16), 3, {"fixed": true, "variant": &""})
	mine[0].brain.on_afflicted(&"rally", v)
	var calls := 0
	var joined := 0
	var others := 0
	var calling: Array[Dinosaur] = []
	for i: int in 30 * 20:
		_pop.set(&"_focus", v.global_position)
		await get_tree().process_frame
		for a: Dinosaur in mine:
			if a.current_action() == &"pack_call" and not calling.has(a):
				calling.append(a)
				calls += 1
			elif a.current_action() != &"pack_call":
				calling.erase(a)
		joined = maxi(joined, mine.filter(func(a: Dinosaur) -> bool: return a.brain.state_name() == &"attacking").size())
		others = maxi(others, strangers.filter(func(a: Dinosaur) -> bool: return a.brain.state_name() == &"attacking").size())
	check(calls <= 2, "the herd calls %d times in 20 s, not in a choir" % calls)
	check(joined == 3, "%d of 3 of the own herd join" % joined)
	check(others == 0, "%d of the strange pack join" % others)
	check(v.hits >= 15, "three together bite %d times, %.0f damage in 20 s" % [v.hits, v.taken])
	_pop.herds.clear()
	for a: Dinosaur in mine + strangers:
		a.queue_free()
	v.queue_free()
	await get_tree().process_frame


func _duel(d: DinosaurData, walk: int) -> void:
	var v := Victim.new()
	add_child(v)
	v.global_position = Vector3(0, 0, 0)
	var group := _pop.spawn_group(d.id, Vector3(0, 0, -13.0 - d.length_m), 1, {"fixed": true, "hostile_to": v, "variant": &"", "size": 0.5, "yaw": PI * 0.5})
	var a := group[0]
	v.around = a
	v.walk = walk
	v.pace = 0.0 if walk == Victim.Walk.STAND else (2.6 if walk == Victim.Walk.AWAY else 2.2)
	var still := 0.0
	var moving := false
	for i: int in int(SECONDS * 30.0):
		_pop.set(&"_focus", v.global_position)
		await get_tree().process_frame
		if not moving:
			moving = a.move_speed > 0.3
			still += 1.0 / 30.0
		if trace and i % 12 == 0:
			var to := v.global_position - a.global_position
			print("    %.1f gap %.2f off %.0f v%.1f %s act '%s' hits %d busy %s" % [i / 30.0, to.length() - a.get_body_radius() - 0.35, rad_to_deg(a.forward().angle_to(to)), a.move_speed, a.brain.state_name(), a.current_action(), v.hits, a.busy()])
	var wanted := 2 if d.attack_cooldown > 2.0 else 4
	# A cry, a quarter turn, the way there at the difference of both speeds, the time to get going and a little patience.
	var cry := 3.5
	var start := 13.0 + d.length_m
	var turn := 90.0 / d.turn_rate_deg
	var limit := cry + turn + (start + v.pace * (cry + turn)) / (d.run_speed - v.pace) + d.run_speed / d.acceleration + 2.5
	var ok := v.hits >= wanted and v.first >= 0.0 and v.first < limit
	failures += int(not ok)
	print("%s %-20s against one who %s: first hit after %.1f s (limit %.1f), %d hits, %.0f damage in %d s; stood still for %.1f s" % ["  ok   " if ok else "  FAIL ", d.id,
		["stands", "walks away", "circles"][walk], v.first, limit, v.hits, v.taken, int(SECONDS), still])
	for h: DinoHerd in _pop.herds:
		for m: Dinosaur in h.members:
			m.queue_free()
	_pop.herds.clear()
	v.queue_free()
	await get_tree().process_frame
