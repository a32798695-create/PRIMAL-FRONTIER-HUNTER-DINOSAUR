## Runs a small scenario on the flat world and photographs it at given moments. Development tool, not part of the game.
## godot res://tests/dinosaurs/film.tscn -- --film=<json>   {out, size:[w,h], columns, world, wetness, hour, animals:[{species, at, count, options}],
##   player:[x,y,z] (a walking dummy), walk:[vx,vz], camera:{follow:0, offset:[..], look:[..], fov}, times:[...], events:[{t, do, ...}]}
extends Node3D

var _job: Dictionary = {}
var _t := 0.0
var _world: WorldBase
var _pop: DinosaurPopulation
var _cam := Camera3D.new()
var _dummy: Dummy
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
	_world = (load(str(_job.get("world", "res://tests/sandbox/flat_world.tscn"))) as PackedScene).instantiate() as WorldBase
	add_child(_world)
	WorldInfo.register_world(_world)
	Climate.running = false
	Climate.set_time(float(_job.get("hour", 9.5)))
	add_child(_cam)
	_cam.current = true
	_cam.fov = float((_job.get("camera", {}) as Dictionary).get("fov", 45.0))
	if _job.has("player"):
		_dummy = Dummy.new()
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
			_dummy.step = Vector3(float(_job["walk"][0]), 0.0, float(_job["walk"][1]))
		Game.register_player(_dummy)
	_pop = DinosaurPopulation.new()
	_pop.set_script(load("res://scripts/dinosaurs/dinosaur_population.gd"))
	WorldInfo.unregister_world(_world)
	add_child(_pop)
	WorldInfo.register_world(_world)
	for a: Dictionary in _job.get("animals", []):
		_herds.append(_pop.spawn_group(StringName(a["species"]), _v(a["at"]), int(a.get("count", 1)), a.get("options", {})))
	_events = _job.get("events", [])
	Events.dinosaur_alert_changed.connect(func(d: Node3D, l: int) -> void: print("%.1f s alert %d %s" % [_t, l, d.name]))
	Events.dinosaur_downed.connect(func(d: Node3D, i: DamageInfo) -> void: print("%.1f s down %s by %s" % [_t, d.name, i.source.name if i.source else "?"]))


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
	var focus := Vector3.ZERO
	var a := _animal(int(c.get("follow", 0)))
	if c.get("follow", 0) != null and a != null:
		focus = a.global_position
	_cam.global_position = focus + _v(c.get("offset", [9, 3, 4]))
	_cam.look_at(focus + _v(c.get("look", [0, 2, 0])))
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
	var i := 0
	while _animal(i) != null:
		var d := _animal(i)
		s += " [%s %s v%.1f hp%d%s]" % [d.data.id, d.state_name(), d.move_speed, roundi(d.health), " " + d.current_action() if d.current_action() != &"" else ""]
		i += 1
	print(s)


func _do(e: Dictionary) -> void:
	var a := _animal(int(e.get("animal", 0)))
	match str(e["do"]):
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
