## Knows which kind of device the player used last, so that focus marks, hover glow and key hints only appear where they
## make sense. One hidden node under the root, created by the first screen that needs it.
class_name UiInput
extends Node

signal device_changed(device: Device)

enum Device { TOUCH, MOUSE, KEYS, PAD }

static var device: Device = Device.MOUSE
static var _instance: UiInput


static func ensure(tree: SceneTree) -> UiInput:
	if not is_instance_valid(_instance):
		_instance = UiInput.new()
		_instance.name = "UiInput"
		tree.root.add_child.call_deferred(_instance)
	return _instance


## True when a pointer that can hover is in use.
static func can_hover() -> bool:
	return device == Device.MOUSE


## True when focus marks have to be visible.
static func wants_focus() -> bool:
	return device == Device.KEYS or device == Device.PAD


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.has_feature("mobile"):
		device = Device.TOUCH
	_add_pad_button(&"ui_accept", JOY_BUTTON_A)
	_add_pad_button(&"ui_cancel", JOY_BUTTON_B)
	_add_pad_button(&"ui_page_up", JOY_BUTTON_LEFT_SHOULDER)
	_add_pad_button(&"ui_page_down", JOY_BUTTON_RIGHT_SHOULDER)


## The engine defaults do not connect the face buttons of a gamepad.
func _add_pad_button(action: StringName, button: JoyButton) -> void:
	for e in InputMap.action_get_events(action):
		if e is InputEventJoypadButton and (e as InputEventJoypadButton).button_index == button:
			return
	var event := InputEventJoypadButton.new()
	event.button_index = button
	event.device = -1
	InputMap.action_add_event(action, event)


func _input(event: InputEvent) -> void:
	var now := device
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		now = Device.TOUCH
	elif event is InputEventMouse:
		if event.device != InputEvent.DEVICE_ID_EMULATION and (event is InputEventMouseButton or (event as InputEventMouseMotion).relative.length() > 2.0):
			now = Device.MOUSE
	elif event is InputEventKey:
		now = Device.KEYS
	elif event is InputEventJoypadButton or (event is InputEventJoypadMotion and absf((event as InputEventJoypadMotion).axis_value) > 0.5):
		now = Device.PAD
	if now != device:
		device = now
		device_changed.emit(now)
