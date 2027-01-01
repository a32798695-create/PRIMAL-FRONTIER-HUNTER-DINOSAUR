## Moves between menu and game with a fade and a threaded loading screen. Autoload name: Router.
extends CanvasLayer

signal scene_changed(path: String)

const MENU := "res://scenes/menus/main_menu.tscn"
const GAME := "res://scenes/main/game.tscn"
## Optional. Root script may implement set_progress(ratio: float, label: String) and set_mode(mode: StringName).
const LOADING := "res://scenes/menus/loading_screen.tscn"

var params: Dictionary = {}
var busy: bool = false

var _fade: ColorRect


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_fade = ColorRect.new()
	_fade.color = Color(0.015, 0.02, 0.018, 0.0)
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade)


func to_menu() -> void:
	await change_scene(MENU, {}, false)


func start_game(mode: StringName) -> void:
	await change_scene(GAME, {"mode": mode}, true)


## Loads `path` in the background. When the new scene has a signal "ready_to_play", the curtain stays down until it
## fires; a signal "load_progress(ratio, label)" on the scene feeds the loading screen.
func change_scene(path: String, new_params: Dictionary = {}, with_loading_screen: bool = false) -> void:
	if busy:
		return
	busy = true
	params = new_params
	_fade.mouse_filter = Control.MOUSE_FILTER_STOP
	await _fade_to(1.0, 0.35)
	get_tree().paused = false
	var loading: Control = null
	if with_loading_screen and ResourceLoader.exists(LOADING):
		loading = (load(LOADING) as PackedScene).instantiate() as Control
		add_child(loading)
		if loading.has_method(&"set_mode"):
			loading.call(&"set_mode", new_params.get("mode", &""))
		await _fade_to(0.0, 0.25)
	var old := get_tree().current_scene
	if old != null:
		get_tree().current_scene = null
		old.queue_free()
		await get_tree().process_frame
	ResourceLoader.load_threaded_request(path)
	var progress: Array = [0.0]
	while true:
		var st := ResourceLoader.load_threaded_get_status(path, progress)
		if st != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			break
		_report(loading, float(progress[0]) * 0.35, "Loading assets")
		await get_tree().process_frame
	var packed := ResourceLoader.load_threaded_get(path) as PackedScene
	if packed == null:
		push_error("Router: cannot load %s" % path)
		busy = false
		if path != MENU:
			await to_menu()
		return
	var scene := packed.instantiate()
	var ready_flag: Array = [not scene.has_signal(&"ready_to_play")]
	if scene.has_signal(&"ready_to_play"):
		scene.connect(&"ready_to_play", func() -> void: ready_flag[0] = true, CONNECT_ONE_SHOT)
	if scene.has_signal(&"load_progress"):
		scene.connect(&"load_progress", func(r: float, label: String) -> void: _report(loading, 0.35 + r * 0.65, label))
	get_tree().root.add_child(scene)
	get_tree().current_scene = scene
	while not ready_flag[0]:
		await get_tree().process_frame
	_report(loading, 1.0, "")
	scene_changed.emit(path)
	if loading != null:
		await _fade_to(1.0, 0.25)
		loading.queue_free()
	await _fade_to(0.0, 0.5)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	busy = false


func _report(loading: Control, ratio: float, label: String) -> void:
	if is_instance_valid(loading) and loading.has_method(&"set_progress"):
		loading.call(&"set_progress", clampf(ratio, 0.0, 1.0), label)


func _fade_to(alpha: float, time: float) -> void:
	move_child(_fade, -1)
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", alpha, time).set_trans(Tween.TRANS_SINE)
	await tw.finished
