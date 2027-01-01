## One place where keyboard, mouse, gamepad and touch meet. Autoload name: PlayerInput.
## Buttons are ordinary InputMap actions (touch buttons call Input.action_press/release). Analogue values live here.
extends Node

## Written by the on-screen joystick, length 0..1. Zero when unused.
var touch_move: Vector2 = Vector2.ZERO
## Set by the joystick when it is pushed past its rim.
var touch_sprint: bool = false

var _look: Vector2 = Vector2.ZERO
var _touch_used: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func touch_active() -> bool:
	return _touch_used or OS.has_feature("mobile") or bool(Settings.get_value(&"controls/force_touch_ui"))


## x right, y forward, length 0..1.
func move_vector() -> Vector2:
	var v := Input.get_vector(&"move_left", &"move_right", &"move_back", &"move_forward")
	if touch_move.length() > v.length():
		v = touch_move
	return v.limit_length(1.0)


func wants_sprint() -> bool:
	return Input.is_action_pressed(&"sprint") or touch_sprint


## Adds camera rotation in degrees (x yaw right, y pitch up). Called by mouse, touch area and gyro.
func add_look(degrees: Vector2) -> void:
	_look += degrees


## Camera rotation since the last call, in degrees, sensitivity already applied.
func consume_look(delta: float) -> Vector2:
	var pad := Input.get_vector(&"look_left", &"look_right", &"look_down", &"look_up")
	var out := _look + pad * 160.0 * delta
	_look = Vector2.ZERO
	if bool(Settings.get_value(&"controls/invert_y")):
		out.y = -out.y
	return out * float(Settings.get_value(&"controls/look_sensitivity"))


func capture_mouse(on: bool) -> void:
	if touch_active():
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and DisplayServer.is_touchscreen_available():
		_touch_used = true
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var m := event as InputEventMouseMotion
		add_look(Vector2(m.screen_relative.x, -m.screen_relative.y) * 0.12)
