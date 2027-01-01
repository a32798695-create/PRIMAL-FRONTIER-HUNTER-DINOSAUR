## Screenshot bench. Loads any scene, puts a camera where asked and writes PNG files.
## Use tools/common/shot.sh; the JSON format is described there.
extends Node

var cfg: Dictionary = {}
var subject: Node
var cam: Camera3D
var started_ms: int = 0


func _ready() -> void:
	started_ms = Time.get_ticks_msec()
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			cfg = JSON.parse_string(FileAccess.get_file_as_string(a.trim_prefix("--shots=")))
	if cfg.is_empty():
		push_error("capture: no --shots=file.json")
		get_tree().quit(2)
		return
	# Nothing is drawn while the scene loads and plays: without a GPU every drawn frame costs seconds.
	# This needs --fixed-fps (shot.sh passes it) so that waiting is measured in game time.
	RenderingServer.render_loop_enabled = false
	await get_tree().process_frame
	if cfg.has("preset"):
		Settings.apply_preset(int(cfg["preset"]))
	for k: String in cfg.get("settings", {}):
		Settings.set_value(StringName(k), cfg["settings"][k])
	if cfg.has("mode"):
		Router.params = {"mode": StringName(str(cfg["mode"]))}
	var packed := load(cfg["scene"]) as PackedScene
	if packed == null:
		push_error("capture: cannot load %s" % cfg["scene"])
		get_tree().quit(2)
		return
	subject = packed.instantiate()
	get_tree().root.add_child.call_deferred(subject)
	await get_tree().process_frame
	await get_tree().process_frame
	if subject is WorldBase:
		WorldInfo.register_world(subject)
		var f: Array = cfg.get("focus", [0, 0, 0])
		(subject as WorldBase).build(Vector3(f[0], f[1], f[2]))
		while not (subject as WorldBase).is_world_ready:
			await get_tree().process_frame
	elif subject.has_signal(&"ready_to_play"):
		await Signal(subject, &"ready_to_play")
	print("capture: scene ready after %d ms" % (Time.get_ticks_msec() - started_ms))
	if cfg.has("script"):
		var s: Object = (load(cfg["script"]) as GDScript).new()
		await s.call(&"setup", subject, self)
	for shot: Dictionary in cfg.get("shots", []):
		await take(shot)
	print("capture: done in %d ms" % (Time.get_ticks_msec() - started_ms))
	get_tree().quit()


## Takes one picture. Keys: out, cam [x,y,z], look [x,y,z], fov, ground (bool: y values are heights above ground),
## time, weather, wait (seconds of game time), frames (drawn frames, default 3), calls [[node_path, method, [args]]], keep_camera
func take(shot: Dictionary) -> void:
	if shot.has("weather"):
		Climate.set_weather(StringName(str(shot["weather"])), 0.0)
	if shot.has("time"):
		Climate.set_time(float(shot["time"]))
	if shot.has("cam"):
		if cam == null:
			cam = Camera3D.new()
			cam.far = 4000.0
			add_child(cam)
		var c: Array = shot["cam"]
		var l: Array = shot["look"]
		var from := Vector3(c[0], c[1], c[2])
		var to := Vector3(l[0], l[1], l[2])
		if bool(shot.get("ground", false)):
			from.y += WorldInfo.height(from.x, from.z)
			to.y += WorldInfo.height(to.x, to.z)
		cam.fov = float(shot.get("fov", 65.0))
		cam.look_at_from_position(from, to)
		cam.make_current()
		if subject is WorldBase:
			(subject as WorldBase).set_focus_node(cam)
	for call_spec: Array in shot.get("calls", []):
		var n := subject if str(call_spec[0]) == "." else subject.get_node_or_null(NodePath(str(call_spec[0])))
		if n == null:
			n = get_node_or_null(NodePath(str(call_spec[0])))
		if n != null:
			n.callv(StringName(str(call_spec[1])), call_spec[2] if call_spec.size() > 2 else [])
	var wait_s := float(shot.get("wait", 0.25))
	var t := 0.0
	while t < wait_s:
		await get_tree().process_frame
		t += get_process_delta_time()
	RenderingServer.render_loop_enabled = true
	for i in int(shot.get("frames", 3)):
		await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var out := str(shot["out"])
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	img.save_png(out)
	var info := "capture: %s  draw_calls=%d  primitives=%d  tex=%.0fMB  buf=%.0fMB  %d ms" % [
		out,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0,
		Time.get_ticks_msec() - started_ms]
	print(info)
	RenderingServer.render_loop_enabled = false
