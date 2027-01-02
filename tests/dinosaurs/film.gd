## Runs a small scenario on the flat world and photographs it at given moments. Development tool, not part of the game.
## godot res://tests/dinosaurs/film.tscn -- --film=<json>   {out, size:[w,h], columns, world, wetness, hour, animals:[{species, at, count, options}],
##   player:[x,y,z] (a walking dummy), walk:[vx,vz], camera:{follow:0, offset:[..], look:[..], fov}, times:[...], events:[{t, do, ...}]}
## With "dinosaur":{species, at, yaw} the player's own animal runs through its own camera (or through `camera` when that is given);
## events press/hold/release {action}, stick {v:[x,y]}, look {v:[yaw,pitch]}, perform {kind, ahead, seconds, amount}, status {id, seconds}.
extends Node3D

var _job: Dictionary = {}
var _t := 0.0
var _world: WorldBase
var _pop: DinosaurPopulation
var _cam := Camera3D.new()
var _dummy: Node3D
var _beast: PlayerDinosaur
var _shots: Array[Image] = []
var _herds: Array = []
var _events: Array = []
var _cost := 0.0
var _frames := 0


class Dummy:
	extends CharacterBody3D
	var health := 100.0
	var step := Vector3.ZERO
	var hits := 0

	func apply_damage(info: DamageInfo) -> void:
		health -= info.amount
		hits += 1
		print("player hit %.0f by %s kind %d" % [info.amount, info.source.name if info.source else "?", info.kind])

	func is_alive() -> bool:
		return health > 0.0

	func get_faction() -> StringName:
		return &"human"

	func get_visibility_factor() -> float:
		return 1.0

	func get_body_radius() -> float:
		return 0.35

	func _process(d: float) -> void:
		if health > 0.0:
			global_position += step * d


func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--film="):
			_job = JSON.parse_string(FileAccess.get_file_as_string(arg.trim_prefix("--film=")))
	if bool(_job.get("game", false)):
		await _enter_game(_job["dinosaur"])
		return
	_world = (load(str(_job.get("world", "res://tests/sandbox/flat_world.tscn"))) as PackedScene).instantiate() as WorldBase
	add_child(_world)
	WorldInfo.register_world(_world)
	Climate.running = false
	Climate.set_time(float(_job.get("hour", 9.5)))
	add_child(_cam)
	_cam.current = true
	_cam.fov = float((_job.get("camera", {}) as Dictionary).get("fov", 45.0))
	if _job.has("player"):
		var walker := Dummy.new()
		_dummy = walker
		var c := CollisionShape3D.new()
		c.shape = CapsuleShape3D.new()
		_dummy.add_child(c)
		var m := MeshInstance3D.new()
		var cm := CapsuleMesh.new()
		cm.radius = 0.28
		cm.height = 1.8
		m.mesh = cm
		m.position.y = 0.9
		_dummy.add_child(m)
		_dummy.add_to_group(&"player")
		add_child(_dummy)
		_dummy.global_position = _v(_job["player"])
		if _job.has("walk"):
			walker.step = Vector3(float(_job["walk"][0]), 0.0, float(_job["walk"][1]))
		Game.register_player(_dummy)
	if _job.has("dinosaur"):
		_enter_as_dinosaur(_job["dinosaur"])
	_pop = DinosaurPopulation.new()
	_pop.set_script(load("res://scripts/dinosaurs/dinosaur_population.gd"))
	WorldInfo.unregister_world(_world)
	add_child(_pop)
	WorldInfo.register_world(_world)
	for a: Dictionary in _job.get("animals", []):
		_herds.append(_pop.spawn_group(StringName(a["species"]), _v(a["at"]), int(a.get("count", 1)), a.get("options", {})))
	if _beast != null:
		Game.population = _pop
	_events = _job.get("events", [])
	Events.dinosaur_alert_changed.connect(func(d: Node3D, l: int) -> void: print("%.1f s alert %d %s" % [_t, l, d.name]))
	Events.dinosaur_downed.connect(func(d: Node3D, i: DamageInfo) -> void: print("%.1f s down %s by %s" % [_t, d.name, i.source.name if i.source else "?"]))


## "game": true plays in the real world with people, HUD and everything else. at: offset from the nest or "poi": kind.
func _enter_game(d: Dictionary) -> void:
	set_process(false)
	Settings.apply_preset(int(_job.get("preset", 2)))
	Profile.selected_dinosaur = StringName(d["species"])
	Router.params = {"mode": Game.MODE_DINOSAUR}
	RenderingServer.render_loop_enabled = false
	var g := (load("res://scenes/main/game.tscn") as PackedScene).instantiate() as GameScene
	add_child(g)
	await g.ready_to_play
	_beast = Game.player as PlayerDinosaur
	_dummy = _beast
	_pop = Game.population as DinosaurPopulation
	Climate.running = false
	Climate.set_time(float(_job.get("hour", 9.5)))
	if d.has("poi"):
		var q := WorldInfo.nearest_poi(StringName(d["poi"]), _beast.global_position)
		if not q.is_empty():
			_beast.teleport((q["position"] as Vector3) + _v(d.get("at", [0, 0, 0])), deg_to_rad(float(d.get("yaw", 0.0))))
	elif d.has("at") or d.has("yaw"):
		_beast.teleport(_beast.global_position + _v(d.get("at", [0, 0, 0])), deg_to_rad(float(d.get("yaw", rad_to_deg(_beast.rotation.y)))))
	print("starts at %s in %s" % [_beast.global_position, WorldInfo.territory(_beast.global_position.x, _beast.global_position.z)])
	for a: Dictionary in _job.get("animals", []):
		var at := _beast.global_position + _beast.global_basis * _v(a["at"])
		_herds.append(_pop.spawn_group(StringName(a["species"]), WorldInfo.ground(at), int(a.get("count", 1)), a.get("options", {})))
	_events = _job.get("events", [])
	_listen_to_player()
	for i: int in int(_job.get("warm_up", 20)):
		await get_tree().process_frame
	add_child(_cam)
	if _job.has("camera"):
		_cam.make_current()
	_t = 0.0
	set_process(true)


func _enter_as_dinosaur(d: Dictionary) -> void:
	Game.begin(Game.MODE_DINOSAUR)
	_beast = (load("res://scenes/dinosaurs/player_dinosaur.tscn") as PackedScene).instantiate() as PlayerDinosaur
	_beast.setup(StringName(d["species"]))
	add_child(_beast)
	_beast.teleport(_v(d.get("at", [0, 0, 0])), deg_to_rad(float(d.get("yaw", 0.0))))
	Game.register_player(_beast)
	_dummy = _beast
	if _job.has("camera"):
		_cam.make_current()
	_listen_to_player()


func _listen_to_player() -> void:
	var say := func(what: String) -> void: print("%.1f s %s" % [_t, what])
	Events.ability_cooldown.connect(func(slot: int, left: float, total: float) -> void: say.call("slot %d %.1f/%.1f" % [slot, left, total]))
	Events.dino_activity_done.connect(func(k: StringName, _p: Vector3) -> void: say.call("done %s" % k))
	Events.player_damaged.connect(func(a: float, _d: Vector3) -> void: say.call("hurt %.0f, life %.0f" % [a, _beast.health]))
	Events.player_died.connect(func(_p: Node3D, c: StringName) -> void: say.call("died by %s" % c))
	Events.player_respawned.connect(func(_p: Node3D) -> void: say.call("woke up at %s" % _beast.global_position))
	Events.hit_confirmed.connect(func(z: StringName, down: bool) -> void: say.call("hit %s%s" % [z, " down" if down else ""]))
	Events.dino_sense_changed.connect(func(on: bool) -> void: say.call("sense %s" % on))


func _animal(i: int) -> Dinosaur:
	var n := 0
	for g: Array in _herds:
		for d: Variant in g:
			if n == i and is_instance_valid(d):
				return d as Dinosaur
			n += 1
	return null


func _process(delta: float) -> void:
	_t += delta
	_frames += 1
	_cost += Performance.get_monitor(Performance.TIME_PROCESS)
	for e: Dictionary in _events.duplicate():
		if _t >= float(e["t"]):
			_events.erase(e)
			_do(e)
	var c: Dictionary = _job.get("camera", {})
	var focus := _beast.global_position if _beast != null else Vector3.ZERO
	var a := _animal(int(c.get("follow", 0)))
	if c.get("follow", 0) != null and a != null:
		focus = a.global_position
	_cam.global_position = focus + _v(c.get("offset", [9, 3, 4]))
	_cam.look_at(focus + _v(c.get("look", [0, 2, 0])))
	if _beast != null and not c.is_empty() and bool(c.get("turn", false)):
		_cam.global_position = focus + _beast.global_basis * _v(c.get("offset", [9, 3, 4]))
		_cam.look_at(focus + _beast.global_basis * _v(c.get("look", [0, 2, 0])))
	var times: Array = _job.get("times", [])
	var want := _shots.size() < times.size() and _t >= float(times[_shots.size()])
	RenderingServer.render_loop_enabled = want or _frames < 3
	if want:
		await RenderingServer.frame_post_draw
		_shots.append(get_viewport().get_texture().get_image())
		_report()
		if _shots.size() == times.size():
			_finish()


func _report() -> void:
	var s := "%.1f s:" % _t
	if _beast != null:
		s += " <%s v%.1f hp%d st%.2f %s @%.1f,%.1f,%.1f yaw%d cam%.1f>" % [_beast.state_name(), _beast.move_speed, roundi(_beast.health), _beast.stamina,
				_beast.animator.current(), _beast.global_position.x, _beast.global_position.y, _beast.global_position.z, roundi(rad_to_deg(_beast.rotation.y)), _beast.camera_distance]
	var i := 0
	while _animal(i) != null:
		var d := _animal(i)
		s += " [%s %s v%.1f hp%d%s]" % [d.data.id, d.state_name(), d.move_speed, roundi(d.health), " " + d.current_action() if d.current_action() != &"" else ""]
		i += 1
	print(s)


func _do(e: Dictionary) -> void:
	var a := _animal(int(e.get("animal", 0)))
	match str(e["do"]):
		"press", "hold":
			Input.action_press(StringName(e["action"]))
			if str(e["do"]) == "press":
				_events.append({"t": _t + 0.12, "do": "release", "action": e["action"]})
		"release":
			Input.action_release(StringName(e["action"]))
		"stick":
			PlayerInput.touch_move = Vector2(float(e["v"][0]), float(e["v"][1]))
		"look":
			PlayerInput.add_look(Vector2(float(e["v"][0]), float(e["v"][1])))
		"perform":
			print("perform %s: %s" % [e["kind"], _beast.perform(StringName(e["kind"]), _beast.global_position + _beast.forward() * float(e.get("ahead", 2.0)),
					float(e.get("seconds", 3.0)), float(e.get("amount", 0.4)))])
		"status":
			_beast.afflict(StringName(e["id"]), float(e.get("seconds", 2.0)), float(e.get("strength", 1.0)), null)
		"hit":
			var h := DamageInfo.make(float(e.get("amount", 50)), DamageInfo.Kind.BULLET, null, _beast.global_position + Vector3.UP, Vector3.RIGHT)
			_beast.apply_damage(h)
		"damage":
			var i := DamageInfo.make(float(e.get("amount", 100)), DamageInfo.Kind.BULLET, _dummy, a.global_position + Vector3.UP, a.global_position - (_dummy.global_position if _dummy else Vector3(9, 0, 0)))
			i.zone = StringName(e.get("zone", "body"))
			a.apply_damage(i)
		"dart":
			var i := DamageInfo.make(1, DamageInfo.Kind.TRANQUILIZER, _dummy, a.global_position + Vector3.UP, Vector3.RIGHT)
			i.tranq_power = float(e.get("amount", 100))
			a.apply_damage(i)
		"noise":
			Events.noise_emitted.emit(_v(e["at"]), float(e.get("radius", 150)), _dummy, StringName(e.get("kind", "gunshot")))
		"action":
			a.intent.action = StringName(e["action"])
			a.intent.target = _animal(int(e["target"])) if e.has("target") else _dummy
		"free":
			a.set_brain(null)
		"go":
			a.intent.go(Vector3(float(e["dir"][0]), 0, float(e["dir"][1])), float(e["speed"]))
		"posture":
			a.intent.stop()
			a.intent.posture = StringName(e["posture"])


func _finish() -> void:
	print("average process time %.2f ms" % (_cost / _frames * 1000.0))
	var cols := int(_job.get("columns", 4))
	var w := _shots[0].get_width()
	var h := _shots[0].get_height()
	var rows := ceili(float(_shots.size()) / cols)
	var sheet := Image.create(w * cols, h * rows, false, Image.FORMAT_RGB8)
	for i: int in _shots.size():
		_shots[i].convert(Image.FORMAT_RGB8)
		sheet.blit_rect(_shots[i], Rect2i(0, 0, w, h), Vector2i((i % cols) * w, (i / cols) * h))
	sheet.save_png(str(_job.get("out", "user://film.png")))
	get_tree().quit()
