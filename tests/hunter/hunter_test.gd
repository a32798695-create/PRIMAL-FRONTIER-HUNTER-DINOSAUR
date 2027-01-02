## Base of the headless tests in tests/hunter. A test file extends this class; every method named test_* is one test and may await.
class_name HunterTest
extends RefCounted

## Scene tree node that tests may hang things under; freed after each test.
var bench: Node3D
var failures: PackedStringArray = []


func check(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)


func check_near(value: float, wanted: float, tolerance: float, message: String) -> void:
	check(absf(value - wanted) <= tolerance, "%s: got %.4f, wanted %.4f +- %.4f" % [message, value, wanted, tolerance])


func check_equal(value: Variant, wanted: Variant, message: String) -> void:
	check(typeof(value) == typeof(wanted) and value == wanted, "%s: got %s, wanted %s" % [message, str(value), str(wanted)])


func frames(n: int) -> void:
	for i in n:
		await bench.get_tree().process_frame


func seconds(t: float) -> void:
	await frames(int(ceil(t * 60.0)))


func press(action: StringName) -> void:
	Input.action_press(action)


func release(action: StringName) -> void:
	Input.action_release(action)


## A short tap that also arrives as an input event (Input.action_press alone creates none).
func tap(action: StringName) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	await frames(2)
	var r := InputEventAction.new()
	r.action = action
	r.pressed = false
	Input.parse_input_event(r)
	await frames(1)
