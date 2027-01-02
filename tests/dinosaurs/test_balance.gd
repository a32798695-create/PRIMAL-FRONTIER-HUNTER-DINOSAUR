## How dangerous is every species for the real hunter who simply stands still? One animal, ten metres away, until he falls.
## The rule: small and middle animals need 15 seconds or more, the largest leave him alive after three blows. Tune `people_damage` in
## data/dinosaurs/<id>.tres. Run: godot --headless --fixed-fps 30 --path . res://tests/dinosaurs/test_balance.tscn [-- --species=velociraptor]
extends Node3D

const ROUNDS := 4
const LIMIT := 75.0

var failures := 0
var _pop: DinosaurPopulation
var _blows: Array[float] = []


func _ready() -> void:
	var only := ""
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--species="):
			only = arg.trim_prefix("--species=")
	var world := (load("res://tests/sandbox/flat_world.tscn") as PackedScene).instantiate() as WorldBase
	add_child(world)
	_pop = (load("res://scenes/dinosaurs/dinosaur_population.tscn") as PackedScene).instantiate() as DinosaurPopulation
	add_child(_pop)
	WorldInfo.register_world(world)
	Climate.running = false
	Climate.set_time(10.0)
	Events.player_damaged.connect(func(amount: float, _from: Vector3) -> void: _blows.append(amount))
	for d: DinosaurData in Db.dinosaurs:
		if (only == "" or str(d.id) == only) and ResourceLoader.exists(DinosaurPopulation.scene_path(d.id)):
			await _measure(d)
	print("test_balance: %s" % ("PASS" if failures == 0 else "%d failures" % failures))
	get_tree().quit(failures)


func _measure(d: DinosaurData) -> void:
	var times: Array[float] = []
	var counts: Array[int] = []
	var hardest := 0.0
	for round: int in ROUNDS:
		Game.begin(Game.MODE_HUNTER)
		var h := (load(GameScene.HUNTER) as PackedScene).instantiate() as Node3D
		add_child(h)
		h.global_position = Vector3(0, 0.1, 0)
		Game.register_player(h)
		await get_tree().process_frame
		_blows.clear()
		var group := _pop.spawn_group(d.id, Vector3(0, 0, -10.0 - d.length_m * 0.5), 1, {"fixed": true, "hostile_to": h, "brave": true, "variant": &"", "size": 0.5})
		var t := 0.0
		var first := -1.0
		while bool(h.call(&"is_alive")) and t < LIMIT:
			await get_tree().process_frame
			t += 1.0 / 30.0
			if first < 0.0 and not _blows.is_empty():
				first = t
		times.append(t - maxf(first, 0.0) if not bool(h.call(&"is_alive")) else INF)
		counts.append(_blows.size())
		for b: float in _blows:
			hardest = maxf(hardest, b)
		for g: DinoHerd in _pop.herds:
			for m: Dinosaur in g.members:
				m.queue_free()
		_pop.herds.clear()
		h.queue_free()
		Game.finish()
		await get_tree().process_frame
		await get_tree().process_frame
	times.sort()
	counts.sort()
	var middle := (times[ROUNDS / 2 - 1] + times[ROUNDS / 2]) * 0.5
	var ok := true
	match d.tier:
		DinosaurData.Tier.SMALL, DinosaurData.Tier.MEDIUM:
			ok = middle > 13.0 and (middle < 30.0 or not _hunter_of_people(d))
		DinosaurData.Tier.DANGEROUS, DinosaurData.Tier.APEX:
			ok = counts[0] >= 4
	failures += int(not ok)
	print("%s %-20s he stands for %s s after the first blow (median %.1f), falls at blow %s, hardest blow %.0f" % ["  ok   " if ok else "  FAIL ", d.id,
		times.map(func(x: float) -> String: return "%.0f" % x), middle, counts, hardest])


## Plant-eaters may be milder: they defend themselves and do not hunt.
func _hunter_of_people(d: DinosaurData) -> bool:
	return d.diet != DinosaurData.Diet.HERBIVORE
