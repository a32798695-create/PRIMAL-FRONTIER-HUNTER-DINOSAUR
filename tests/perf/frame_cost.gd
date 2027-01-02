## How long the scripts and the physics of the running game take per frame, and which system takes how much. Nothing is drawn.
##   XDG_DATA_HOME=$(mktemp -d) godot --headless --path . res://tests/perf/frame_cost.tscn [-- mode=dinosaur]
## A phone of the middle class needs about three times as long as this machine: the sum should stay below 5 ms here.
extends Node

const PARTS: Array[StringName] = [&"World", &"WorldFx", &"TrackSystem", &"DinosaurPopulation", &"NpcPopulation", &"Hud", &"TouchControls", &"DinoActivities"]
const FRAMES := 240

var _game: GameScene


func _ready() -> void:
	var mode := Game.MODE_HUNTER
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("mode="):
			mode = StringName(a.trim_prefix("mode="))
	if mode == Game.MODE_DINOSAUR:
		Profile.add_coins(5000, "test") if Profile.has_method(&"add_coins") else null
	Router.params = {"mode": mode}
	Engine.max_fps = 0
	_game = (load("res://scenes/main/game.tscn") as PackedScene).instantiate()
	get_tree().root.add_child.call_deferred(_game)
	await _game.ready_to_play
	# time to wake up: animals and people arrive
	await get_tree().create_timer(12.0).timeout
	print("%d nodes, %d animals, %d people" % [get_tree().get_node_count(), get_tree().get_nodes_in_group(&"dinosaurs").size(), get_tree().get_nodes_in_group(&"npcs").size()])
	_walk(true)
	var all := await _measure()
	_report("everything", all)
	for child: Node in _game.get_children():
		if child == Game.player or child is Light3D:
			continue
		var before := child.process_mode
		child.process_mode = Node.PROCESS_MODE_DISABLED
		var without := await _measure()
		child.process_mode = before
		_report("without " + str(child.name), without, all)
	_walk(false)
	print("frame_cost: scripts %.2f ms, physics %.2f ms, worst frame %.1f ms" % [all[0], all[1], all[2]])
	get_tree().quit()


func _walk(on: bool) -> void:
	var e := InputEventAction.new()
	e.device = -1
	e.action = &"move_forward"
	e.pressed = on
	e.strength = 1.0 if on else 0.0
	Input.parse_input_event(e)


## [script time per frame, physics time per step, worst frame] in milliseconds
func _measure() -> Array[float]:
	await get_tree().process_frame
	var process := 0.0
	var physics := 0.0
	var worst := 0.0
	for i in FRAMES:
		await get_tree().process_frame
		var p := Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
		process += p
		worst = maxf(worst, p)
		physics += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0
	return [process / FRAMES, physics / FRAMES, worst]


func _report(title: String, v: Array[float], all: Array[float] = []) -> void:
	if all.is_empty():
		print("%-34s process %6.2f ms   physics %6.2f ms   worst %6.1f ms" % [title, v[0], v[1], v[2]])
	else:
		print("%-34s process %6.2f ms   physics %6.2f ms   -> takes %5.2f + %5.2f ms" % [title, v[0], v[1], all[0] - v[0], all[1] - v[1]])
