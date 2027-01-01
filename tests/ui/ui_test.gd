## Base of the interface tests: checks and simulated input.
class_name UiTest
extends Node

var checks: int = 0
var failures: PackedStringArray = []


func check(condition: bool, text: String) -> void:
	checks += 1
	if not condition:
		failures.append(text)


func equal(actual: Variant, expected: Variant, text: String) -> void:
	check(actual == expected, "%s: expected %s, got %s" % [text, str(expected), str(actual)])


func frames(count: int = 2) -> void:
	for i in count:
		await get_tree().process_frame


func seconds(time: float) -> void:
	await get_tree().create_timer(time, true, false, true).timeout


## Presses and releases the left mouse button in the middle of a control.
func click(control: Control) -> void:
	await click_at(control.get_global_rect().get_center())


func click_at(at: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = _to_window(at)
	motion.relative = Vector2(4, 0)
	Input.parse_input_event(motion)
	await get_tree().process_frame
	for pressed: bool in [true, false]:
		var b := InputEventMouseButton.new()
		b.button_index = MOUSE_BUTTON_LEFT
		b.pressed = pressed
		b.position = _to_window(at)
		b.button_mask = MOUSE_BUTTON_MASK_LEFT if pressed else 0 as MouseButtonMask
		Input.parse_input_event(b)
		await get_tree().process_frame
	await get_tree().process_frame


func touch_at(at: Vector2, index: int = 0) -> void:
	for pressed: bool in [true, false]:
		var t := InputEventScreenTouch.new()
		t.index = index
		t.pressed = pressed
		t.position = _to_window(at)
		Input.parse_input_event(t)
		await get_tree().process_frame
	await get_tree().process_frame


func key(code: Key) -> void:
	for pressed: bool in [true, false]:
		var k := InputEventKey.new()
		k.keycode = code
		k.physical_keycode = code
		k.pressed = pressed
		Input.parse_input_event(k)
		await get_tree().process_frame
	await get_tree().process_frame


func pad(button: JoyButton) -> void:
	for pressed: bool in [true, false]:
		var k := InputEventJoypadButton.new()
		k.button_index = button
		k.pressed = pressed
		k.pressure = 1.0 if pressed else 0.0
		Input.parse_input_event(k)
		await get_tree().process_frame
	await get_tree().process_frame


func _to_window(at: Vector2) -> Vector2:
	return get_tree().root.get_final_transform() * at


## Every control below node that can be pressed right now.
func buttons(node: Node) -> Array[BaseButton]:
	var out: Array[BaseButton] = []
	for b: BaseButton in node.find_children("*", "BaseButton", true, false):
		if b.is_visible_in_tree() and not b.disabled:
			out.append(b)
	return out
