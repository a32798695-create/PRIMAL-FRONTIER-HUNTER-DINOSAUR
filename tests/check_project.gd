## Headless smoke test: every script, shader, resource and scene must load; every scene must instantiate.
extends Node

const SKIP_DIRS: Array[String] = ["res://.godot", "res://tools", "res://docs", "res://builds", "res://addons"]
## Scenes that start a whole session and are covered by other tests.
const SKIP_INSTANTIATE: Array[String] = ["res://scenes/main/boot.tscn", "res://tests/check_project.tscn", "res://tests/capture.tscn",
	"res://scenes/main/game.tscn", "res://tests/run_tests.tscn"]

var _filter: String = ""
var _files: Array[String] = []
var _failed: int = 0


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--filter="):
			_filter = a.trim_prefix("--filter=")
	_scan("res://")
	_files.sort()
	var counts: Dictionary = {}
	for f in _files:
		var ext := f.get_extension()
		counts[ext] = int(counts.get(ext, 0)) + 1
		var res := ResourceLoader.load(f)
		if res == null:
			_fail("cannot load " + f)
			continue
		if res is GDScript and not (res as GDScript).can_instantiate() and not (res as GDScript).is_abstract():
			_fail("script does not compile " + f)
		if res is PackedScene and f not in SKIP_INSTANTIATE:
			var n := (res as PackedScene).instantiate()
			if n == null:
				_fail("cannot instantiate " + f)
			else:
				n.free()
	print("check: %d files %s, failures: %d" % [_files.size(), str(counts), _failed])
	get_tree().quit(1 if _failed > 0 else 0)


func _fail(msg: String) -> void:
	_failed += 1
	printerr("ERROR: check: " + msg)


func _scan(dir: String) -> void:
	var d := DirAccess.open(dir)
	if d == null:
		return
	for sub in d.get_directories():
		var p := dir.path_join(sub)
		if sub.begins_with(".") or p in SKIP_DIRS:
			continue
		_scan(p)
	for f in d.get_files():
		var p2 := dir.path_join(f)
		if _filter != "" and not p2.contains(_filter):
			continue
		if f.get_extension() in ["gd", "tscn", "tres", "res", "gdshader"]:
			_files.append(p2)
