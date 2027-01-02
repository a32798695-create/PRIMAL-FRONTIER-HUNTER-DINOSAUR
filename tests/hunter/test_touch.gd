## Several fingers at once: real screen events go through the engine's input, the results are read from the hunter.
extends HunterTest

var hunter: Hunter
var touch: TouchControls


func _start(mode: StringName = &"hunter") -> void:
	Settings.set_value(&"controls/force_touch_ui", true)
	Settings.set_value(&"controls/left_handed", false)
	Profile.load_state({})
	var world := CourseWorld.new()
	bench.add_child(world)
	WorldInfo.register_world(world)
	Game.begin(mode)
	if mode == &"hunter":
		hunter = (load("res://scenes/hunter/hunter.tscn") as PackedScene).instantiate() as Hunter
		bench.add_child(hunter)
		hunter.global_position = Vector3(0, 0.1, 4)
		Game.register_player(hunter)
	touch = (load("res://scenes/hunter/touch_controls.tscn") as PackedScene).instantiate() as TouchControls
	bench.add_child(touch)
	await frames(4)


func _stop() -> void:
	touch.release_all()
	await frames(2)
	Settings.set_value(&"controls/force_touch_ui", false)
	Settings.set_value(&"controls/left_handed", false)
	Input.emulate_touch_from_mouse = false
	Game.finish()


## Interface units -> window pixels, as the screen would report them.
func _pixel(p: Vector2) -> Vector2:
	return bench.get_viewport().get_final_transform() * p


func _down(index: int, at: Vector2) -> void:
	var e := InputEventScreenTouch.new()
	e.index = index
	e.position = _pixel(at)
	e.pressed = true
	Input.parse_input_event(e)


func _up(index: int, at: Vector2 = Vector2.ZERO) -> void:
	var e := InputEventScreenTouch.new()
	e.index = index
	e.position = _pixel(at)
	Input.parse_input_event(e)


func _slide(index: int, from: Vector2, to: Vector2) -> void:
	var e := InputEventScreenDrag.new()
	e.index = index
	e.position = _pixel(to)
	e.relative = _pixel(to) - _pixel(from)
	e.screen_relative = e.relative
	Input.parse_input_event(e)


func _at(id: StringName) -> Vector2:
	return (touch.buttons[id] as TouchButton).center


func test_three_fingers_move_look_and_fire() -> void:
	await _start()
	await seconds(1.2)
	check(touch.visible, "controls are shown")
	var from := hunter.global_position
	var yaw := hunter.rotation.y
	var mag: int = hunter.weapons.current().magazine
	var thumb := touch.stick.center
	_down(0, thumb)
	_slide(0, thumb, thumb + Vector2(0, -touch.stick.radius))
	await frames(3)
	check_near(PlayerInput.move_vector().y, 1.0, 0.02, "the stick pushes forward")
	check(not Input.is_action_pressed(&"fire"), "the first finger is no mouse button")
	var look := Vector2(1150, 420)
	_down(1, look)
	_slide(1, look, look + Vector2(200, 0))
	await frames(2)
	_down(2, _at(&"fire"))
	await frames(6)
	check(Input.is_action_pressed(&"fire"), "fire is down")
	check(hunter.weapons.current().magazine < mag, "a shot was fired while walking and turning")
	_slide(1, look + Vector2(200, 0), look + Vector2(300, 0))
	await seconds(0.5)
	check(absf(wrapf(hunter.rotation.y - yaw, -PI, PI)) > deg_to_rad(20.0), "turned by %.1f degrees" % rad_to_deg(wrapf(hunter.rotation.y - yaw, -PI, PI)))
	check(hunter.global_position.distance_to(from) > 1.0, "walked %.1f m" % hunter.global_position.distance_to(from))
	_up(2)
	_up(1)
	await frames(2)
	check(not Input.is_action_pressed(&"fire"), "fire is up")
	check(PlayerInput.move_vector().y > 0.9, "the other thumb still walks")
	_up(0)
	await frames(2)
	check_equal(PlayerInput.move_vector(), Vector2.ZERO, "and stops when lifted")
	await _stop()


func test_dragging_on_the_fire_button_turns_the_camera() -> void:
	await _start()
	await seconds(1.0)
	var yaw := hunter.rotation.y
	_down(0, _at(&"fire"))
	_slide(0, _at(&"fire"), _at(&"fire") + Vector2(4, 0))
	await frames(2)
	check_near(hunter.rotation.y, yaw, 0.03, "a trembling finger does not turn")
	_slide(0, _at(&"fire") + Vector2(4, 0), _at(&"fire") + Vector2(-160, 0))
	await frames(2)
	check(absf(wrapf(hunter.rotation.y - yaw, -PI, PI)) > deg_to_rad(8.0), "a drag does")
	_up(0)
	await _stop()


func test_aim_latches_on_tap_and_holds_on_long_press() -> void:
	await _start()
	await seconds(1.0)
	_down(0, _at(&"aim"))
	await frames(2)
	_up(0)
	await frames(3)
	check(Input.is_action_pressed(&"aim"), "a tap keeps aiming")
	_down(0, _at(&"aim"))
	await frames(2)
	_up(0)
	await frames(2)
	check(not Input.is_action_pressed(&"aim"), "the second tap ends it")
	_down(0, _at(&"aim"))
	await seconds(0.5)
	check(Input.is_action_pressed(&"aim"), "held")
	_up(0)
	await frames(2)
	check(not Input.is_action_pressed(&"aim"), "released after a long press")
	await _stop()


func test_sprint_and_sprint_lock() -> void:
	await _start()
	var c := touch.stick.center
	var r := touch.stick.radius
	_down(0, c)
	_slide(0, c, c + Vector2(0, -r * 1.4))
	await frames(2)
	check(PlayerInput.wants_sprint(), "past the rim is sprinting")
	_slide(0, c, c + Vector2(r * 1.5, 0))
	await frames(2)
	check(not PlayerInput.wants_sprint(), "not sideways")
	_slide(0, c, c + Vector2(0, -r * 2.3))
	_up(0)
	await seconds(0.3)
	check(PlayerInput.wants_sprint() and PlayerInput.move_vector().y > 0.9, "locked: runs without a finger")
	_down(0, c)
	_up(0)
	await frames(3)
	check(not PlayerInput.wants_sprint() and PlayerInput.move_vector() == Vector2.ZERO, "a touch stops it")
	await _stop()


func test_buttons_reach_the_hunter() -> void:
	await _start()
	await seconds(0.5)
	_down(0, _at(&"crouch"))
	await frames(2)
	_up(0)
	await frames(3)
	check(hunter.motor.crouched, "crouch")
	check((touch.buttons[&"crouch"] as TouchButton).active, "shown as active")
	var focus := touch.buttons[&"interact"] as TouchButton
	check(not focus.visible, "no interact button without a target")
	var it := Interactable.new()
	it.icon = &"trophy"
	bench.add_child(it)
	Events.interaction_focus_changed.emit(it)
	check(focus.visible and focus.icon == &"trophy", "appears with the icon of the target")
	_down(1, _at(&"interact"))
	await frames(2)
	check(Input.is_action_pressed(&"interact"), "pressed")
	Events.interaction_focus_changed.emit(null)
	await frames(2)
	check(not Input.is_action_pressed(&"interact") and not focus.visible, "released when the target is gone")
	await _stop()


func test_nothing_stays_pressed_behind_a_menu() -> void:
	await _start()
	_down(0, touch.stick.center)
	_slide(0, touch.stick.center, touch.stick.center + Vector2(0, -100))
	_down(1, _at(&"fire"))
	await frames(2)
	bench.get_tree().paused = true
	check(not Input.is_action_pressed(&"fire") and PlayerInput.move_vector() == Vector2.ZERO, "all up while paused")
	bench.get_tree().paused = false
	await frames(2)
	check(touch._fingers.is_empty(), "fingers forgotten")
	await _stop()


func test_left_handed_layout_is_mirrored() -> void:
	await _start()
	var width := bench.get_viewport().get_visible_rect().size.x
	check(touch.stick.home.x < width * 0.5 and _at(&"fire").x > width * 0.5, "right-handed")
	Settings.set_value(&"controls/left_handed", true)
	await frames(2)
	check(touch.stick.home.x > width * 0.5 and _at(&"fire").x < width * 0.5, "left-handed")
	_down(0, Vector2(width - 300, 800))
	await frames(2)
	check_equal(touch.stick.finger, 0, "the stick listens on the right")
	await _stop()


func test_dinosaur_buttons() -> void:
	await _start(&"dinosaur")
	var wanted := {&"attack": &"dino_attack", &"ability_1": &"dino_ability_1", &"ability_2": &"dino_ability_2", &"roar": &"dino_roar", &"sense": &"dino_sense", &"jump": &"jump"}
	for id: StringName in wanted:
		_down(0, _at(id))
		await frames(2)
		check(Input.is_action_pressed(wanted[id]), "%s" % id)
		_up(0)
		await frames(2)
		check(not Input.is_action_pressed(wanted[id]), "%s released" % id)
	Events.ability_cooldown.emit(1, 4.0, 8.0)
	check_near((touch.buttons[&"ability_1"] as TouchButton).cooldown_ratio(), 0.5, 0.05, "cooldown ring")
	await _stop()


func test_status_effects_hold_and_let_go() -> void:
	await _start()
	hunter.apply_status(&"pinned", 30.0, 1.0, null)
	press(&"move_forward")
	var from := hunter.global_position
	await seconds(0.8)
	check(hunter.global_position.distance_to(from) < 0.1, "held down")
	for i in 8:
		hunter.status.struggle()
	await seconds(0.8)
	check(hunter.global_position.distance_to(from) > 0.8, "broke free")
	release(&"move_forward")
	hunter.apply_status(&"blind", 2.0, 1.0, null)
	check(hunter.status.blindness() > 0.9, "blind")
	await seconds(2.3)
	check(hunter.status.blindness() == 0.0, "sees again")
	hunter.apply_status(&"fury", 2.0, 1.0, null)
	check(hunter.can_act(), "effects for animals do nothing to people")
	await _stop()
