## Runs every script in tests/ui/cases headless and ends with exit code 1 when a check failed.
##   XDG_DATA_HOME=$(mktemp -d) godot --headless --path . res://tests/ui/run_tests.tscn [-- name_filter]
## A case extends UiTest; each of its methods that starts with "test_" is one test and may use await.
extends Node

const FOLDER := "res://tests/ui/cases"


func _ready() -> void:
	var filter := OS.get_cmdline_user_args()
	var failed := 0
	var count := 0
	for file in ResourceLoader.list_directory(FOLDER):
		if not file.ends_with(".gd") or (not filter.is_empty() and not file.contains(filter[0])):
			continue
		var script := load(FOLDER + "/" + file) as GDScript
		for m: Dictionary in script.get_script_method_list():
			var method: String = m["name"]
			if not method.begins_with("test_"):
				continue
			var test := script.new() as UiTest
			add_child(test)
			await test.call(method)
			count += 1
			for line in test.failures:
				failed += 1
				print("FAILED  %s.%s: %s" % [file.get_basename(), method, line])
			print("%s  %s.%s (%d checks)" % ["ok    " if test.failures.is_empty() else "FAILED", file.get_basename(), method, test.checks])
			test.queue_free()
			await get_tree().process_frame
	print("tests: %d, failed checks: %d" % [count, failed])
	get_tree().quit(1 if failed > 0 else 0)
