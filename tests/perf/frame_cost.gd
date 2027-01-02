## How long the scripts and the physics of the running game take per frame, and which system takes how much. Nothing is drawn.
##   XDG_DATA_HOME=$(mktemp -d) godot --headless --path . res://tests/perf/frame_cost.tscn [-- mode=dinosaur]
## A phone of the middle class needs about three times as long as this machine: the sum should stay below 5 ms here.
extends Node

const FRAMES := 200

var _game: GameScene
var _first := Stopwatch.new()
var _last := Stopwatch.new()


func _ready() -> void:
	var mode := Game.MODE_HUNTER
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("mode="):
			mode = StringName(a.trim_prefix("mode="))
	if mode == Game.MODE_DINOSAUR:
		Profile.add_coins(5000, "test") if Profile.has_method(&"add_coins") else null
	Router.params = {"mode": mode}
	Engine.max_fps = 60
	_game = (load("res://scenes/main/game.tscn") as PackedScene).instantiate()
	get_tree().root.add_child.call_deferred(_game)
	await _game.ready_to_play
	_first.process_priority = -1000000
	_first.process_physics_priority = -1000000
	_last.process_priority = 1000000
	_last.process_physics_priority = 1000000
	for w in [_first, _last]:
		get_tree().root.add_child(w)
	# time to wake up: animals and people arrive
	await get_tree().create_timer(12.0).timeout
	print("%d nodes, %d animals, %d people" % [get_tree().get_node_count(), get_tree().get_nodes_in_group(&"dinosaurs").size(), get_tree().get_nodes_in_group(&"npcs").size()])
	_walk(true)
	var all := await _measure()
	_report("everything", all)
	for child: Node in _game.get_children():
		if child is Light3D:
			continue
		var before := child.process_mode
		child.process_mode = Node.PROCESS_MODE_DISABLED
		var without := await _measure()
		child.process_mode = before
		_report("without " + str(child.name), without, all)
	_walk(false)
	print("frame_cost: scripts %.2f ms, physics %.2f ms, slow frames %.1f ms" % [all[0], all[1], all[2]])
	get_tree().quit()


func _walk(on: bool) -> void:
	var e := InputEventAction.new()
	e.device = -1
	e.action = &"move_forward"
	e.pressed = on
	e.strength = 1.0 if on else 0.0
	Input.parse_input_event(e)


## [script time per frame, physics time per step, slow frames] in milliseconds. Other programs on the machine only ever make a frame
## longer, so the fast quarter of all frames tells the truth.
func _measure() -> Array[float]:
	await get_tree().process_frame
	var process: Array[float] = []
	var physics: Array[float] = []
	var step := _last.steps
	while process.size() < FRAMES or physics.size() < FRAMES / 2:
		await get_tree().process_frame
		if process.size() < FRAMES:
			process.append((_last.drawn - _first.drawn) / 1000.0)
		if _last.steps != step:
			step = _last.steps
			physics.append((_last.stepped - _first.stepped) / 1000.0)
	process.sort()
	physics.sort()
	return [process[process.size() / 4], physics[physics.size() / 4], process[process.size() * 9 / 10]]


func _report(title: String, v: Array[float], all: Array[float] = []) -> void:
	if all.is_empty():
		print("%-34s process %6.2f ms   physics %6.2f ms   slow frames %6.1f ms" % [title, v[0], v[1], v[2]])
	else:
		print("%-34s process %6.2f ms   physics %6.2f ms   -> takes %5.2f + %5.2f ms" % [title, v[0], v[1], all[0] - v[0], all[1] - v[1]])


## Notes when its turn comes; the first and the last in line enclose the work of everybody else.
class Stopwatch extends Node:
	var drawn: int = 0
	var stepped: int = 0
	var steps: int = 0

	func _process(_delta: float) -> void:
		drawn = Time.get_ticks_usec()

	func _physics_process(_delta: float) -> void:
		stepped = Time.get_ticks_usec()
		steps += 1
