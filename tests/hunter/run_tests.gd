## Runs all tests of the hunter area. See tests/hunter/run.sh.  --only=text runs the tests whose name contains the text.
extends Node3D

const DIR := "res://tests/hunter/"

var _only: String = ""
var _errors := ErrorCounter.new()


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			_only = a.trim_prefix("--only=")
	OS.add_logger(_errors)
	# the real save file must never be touched by a test
	Save.set_process(false)
	await get_tree().process_frame
	var total := 0
	var failed := 0
	for f: String in ResourceLoader.list_directory(DIR):
		if not f.begins_with("test_") or not f.ends_with(".gd"):
			continue
		var script := load(DIR + f) as GDScript
		for m: Dictionary in script.get_script_method_list():
			var test_name: String = m["name"]
			if not test_name.begins_with("test_") or (_only != "" and not (f + "." + test_name).contains(_only)):
				continue
			total += 1
			failed += 1 if not await _run(script, f, test_name) else 0
	OS.remove_logger(_errors)
	print("tests: %d run, %d failed" % [total, failed])
	get_tree().quit(1 if failed > 0 else 0)


func _run(script: GDScript, file: String, test_name: String) -> bool:
	var t := script.new() as HunterTest
	var bench := Node3D.new()
	add_child(bench)
	t.bench = bench
	_errors.messages.clear()
	var before := Time.get_ticks_msec()
	await t.call(test_name)
	remove_child(bench)
	bench.queue_free()
	await get_tree().process_frame
	for e in _errors.messages:
		t.failures.append("error: " + e)
	var ok := t.failures.is_empty()
	print("%s %s.%s (%d ms)" % ["ok  " if ok else "FAIL", file.get_basename(), test_name, Time.get_ticks_msec() - before])
	for msg in t.failures:
		print("       " + msg)
	return ok
