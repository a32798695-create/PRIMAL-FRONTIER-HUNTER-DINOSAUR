## Plays the game through the same inputs a person uses: buttons of the interface, InputMap actions and PlayerInput.add_look().
class_name FlowBot
extends Node

var failures: int = 0
var checks: int = 0


## Call first: without a display the window would be 64 x 64.
func prepare() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().current_scene = null
	if DisplayServer.get_name() == "headless":
		get_tree().root.size = Vector2i(1600, 900)
	await get_tree().process_frame


func check(ok: bool, what: String) -> bool:
	checks += 1
	failures += int(not ok)
	print(("ok      " if ok else "FAILED  ") + what)
	return ok


func finish(title: String) -> void:
	print("%s: %d checks, %d failed" % [title, checks, failures])
	get_tree().quit(1 if failures > 0 else 0)


# --- Time ---------------------------------------------------------------------------------------------------------------

func seconds(t: float) -> void:
	var left := t
	while left > 0.0:
		await get_tree().process_frame
		left -= get_process_delta_time()


## Waits for loading: real seconds.
func until_loaded(condition: Callable, limit: float) -> bool:
	var end := Time.get_ticks_msec() + int(limit * 1000.0)
	while Time.get_ticks_msec() < end:
		if condition.call():
			return true
		await get_tree().process_frame
	return bool(condition.call())


## Waits until the condition holds; false when it took too long (game seconds).
func until(condition: Callable, limit: float) -> bool:
	var left := limit
	while left > 0.0:
		if condition.call():
			return true
		await get_tree().process_frame
		left -= maxf(get_process_delta_time(), 0.001)
	return bool(condition.call())


# --- Interface -------------------------------------------------------------------------------------------------------------

## Presses a visible, enabled button or menu entry by its English text, like a finger: move, press, release.
func press(text: String) -> bool:
	var all := find_buttons(text)
	if all.is_empty():
		print("        no button \"%s\", visible: %s" % [text, ", ".join(visible_buttons())])
	# the one that lies on top answers
	for i in range(all.size() - 1, -1, -1):
		if is_instance_valid(all[i]) and await tap(all[i]):
			return true
	return false


func find_button(text: String, allow_disabled: bool = false) -> BaseButton:
	var all := find_buttons(text, allow_disabled)
	return all.back() if not all.is_empty() else null


func find_buttons(text: String, allow_disabled: bool = false) -> Array[BaseButton]:
	var out: Array[BaseButton] = []
	for n: Node in get_tree().root.find_children("*", "BaseButton", true, false):
		var b := n as BaseButton
		if b.is_visible_in_tree() and (allow_disabled or not b.disabled) and str(b.get(&"text")).to_lower() == text.to_lower() and _alpha(b) > 0.3:
			out.append(b)
	return out


func visible_buttons() -> PackedStringArray:
	var out := PackedStringArray()
	for n: Node in get_tree().root.find_children("*", "BaseButton", true, false):
		var b := n as BaseButton
		if b.is_visible_in_tree() and not b.disabled and _alpha(b) > 0.3 and str(b.get(&"text")) != "":
			out.append(str(b.get(&"text")))
	return out


## True when the button really received the press and nothing lies over it.
func tap(c: BaseButton) -> bool:
	var got: Array = [false]
	var note := func() -> void: got[0] = true
	c.pressed.connect(note, CONNECT_ONE_SHOT)
	var at := c.get_global_transform_with_canvas() * (c.size * 0.5)
	var xf := get_tree().root.get_final_transform()
	for down: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
		e.pressed = down
		e.position = xf * at
		e.global_position = e.position
		var m := InputEventMouseMotion.new()
		m.position = e.position
		m.global_position = e.position
		Input.parse_input_event(m)
		Input.parse_input_event(e)
		await get_tree().process_frame
		await get_tree().process_frame
		await get_tree().process_frame
	if is_instance_valid(c) and c.pressed.is_connected(note):
		c.pressed.disconnect(note)
	return got[0]


func _alpha(c: CanvasItem) -> float:
	var a := 1.0
	var n: Node = c
	while n is CanvasItem:
		a *= (n as CanvasItem).modulate.a * ((n as CanvasItem).self_modulate.a if n == c else 1.0)
		n = n.get_parent()
	return a


# --- Player -------------------------------------------------------------------------------------------------------------------

## Turns the camera towards a point for one frame, with the speed of a quick hand. Returns the remaining error in degrees.
func look_step(at: Vector3) -> float:
	var cam := get_viewport().get_camera_3d()
	var local := cam.global_transform.affine_inverse() * at
	var yaw := rad_to_deg(atan2(local.x, -local.z))
	var pitch := rad_to_deg(atan2(local.y, Vector2(local.x, local.z).length()))
	PlayerInput.add_look(Vector2(clampf(yaw * 0.35, -14, 14), clampf(pitch * 0.35, -14, 14)))
	return Vector2(yaw, pitch).length()


func aim(at: Callable, tolerance: float, limit: float) -> bool:
	return await until(func() -> bool: return look_step(at.call()) < tolerance, limit)


func hold(action: StringName, on: bool) -> void:
	var e := InputEventAction.new()
	e.device = -1
	e.action = action
	e.pressed = on
	e.strength = 1.0 if on else 0.0
	Input.parse_input_event(e)


func tap_action(action: StringName, time: float = 0.08) -> void:
	hold(action, true)
	await seconds(time)
	hold(action, false)
	await get_tree().process_frame
