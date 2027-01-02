## On-screen controls for both modes. Every finger has its own job (stick, camera, one button), so moving, looking and shooting work together.
##
## Buttons send ordinary input actions; stick and camera go through PlayerInput. Nothing else in the game knows that there is a touch screen.
## Where things are: TouchLayout. How they look: TouchArt.
class_name TouchControls
extends CanvasLayer

## Degrees of turn per interface unit (the screen is 1080 units high).
const LOOK_DEG := 0.115
## Quick swipes turn a little further than slow ones.
const FLICK_FROM := 1100.0
const FLICK_GAIN := 0.55
## Shorter presses on a latching button count as a tap.
const TAP_TIME := 0.28
## A finger on a button must move this far before it turns the camera.
const SLOP := 9.0
const COOLDOWN_BUTTONS: Array[StringName] = [&"attack", &"ability_1", &"ability_2", &"roar"]
const LOOK_BUTTONS: Array[StringName] = [&"fire", &"aim", &"attack", &"ability_1", &"ability_2", &"sense"]
const STATUS_INTERVAL := 0.2


class Finger:
	var button: TouchButton
	var stick: bool = false
	var start: Vector2
	var since: float = 0.0
	var turned: bool = false


var buttons: Dictionary = {}
var stick := TouchStick.new()

@onready var _view: TouchControlsView = $View

var _fingers: Dictionary = {}
var _mode: StringName = &"hunter"
var _time: float = 0.0
var _status_in: float = 0.0
var _binoculars: bool = false
var _scoped: bool = false


func _ready() -> void:
	_mode = Game.mode if Game.mode != &"" else Game.MODE_HUNTER
	_view.controls = self
	_build()
	get_viewport().size_changed.connect(_build)
	Settings.setting_changed.connect(_on_setting_changed)
	Events.interaction_focus_changed.connect(_on_focus_changed)
	Events.interaction_progress.connect(_on_progress)
	Events.ability_cooldown.connect(_on_cooldown)
	Events.stance_changed.connect(func(crouched: bool) -> void: _set_active(&"crouch", crouched))
	Events.aim_changed.connect(_on_aim_changed)
	Events.binoculars_changed.connect(_on_binoculars_changed)
	Events.ammo_changed.connect(func(mag: int, reserve: int) -> void: _set_active(&"reload", mag == 0 and reserve > 0))
	Events.player_died.connect(func(_p: Node3D, _c: StringName) -> void: release_all())
	_apply_visibility()


func _exit_tree() -> void:
	release_all()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED]:
		release_all()


# --- layout ---------------------------------------------------------------------------------------

func _build() -> void:
	release_all()
	var old := buttons
	buttons = {}
	var view := get_viewport().get_visible_rect().size
	var places := TouchLayout.resolve(_mode, view, UiSafeArea.insets(get_viewport()))
	for id: StringName in places:
		var p: Dictionary = places[id]
		if id == TouchLayout.STICK:
			stick.place(p["center"], p["radius"], bool(Settings.get_value(&"controls/fixed_joystick")))
			continue
		var b: TouchButton = old.get(id, TouchButton.new())
		b.id = id
		b.center = p["center"]
		b.radius = p["radius"]
		b.action = p["action"]
		b.icon = _icon(id, p["icon"])
		b.context = p["context"]
		b.primary = id in [&"fire", &"attack"]
		b.drags_look = id in LOOK_BUTTONS
		b.mode = TouchButton.Mode.LATCH if id == &"aim" else TouchButton.Mode.PULSE
		if not old.has(id):
			b.visible = not b.context
			b.fade = 1.0 if b.visible else 0.0
		buttons[id] = b
	_apply_context()
	_view.queue_redraw()


func _icon(id: StringName, icon: StringName) -> StringName:
	var d := Db.dinosaur(Profile.selected_dinosaur)
	if d == null:
		d = Db.dinosaur(Profile.STARTER_DINOSAUR)
	match id:
		&"ability_1":
			return StringName("ability_" + d.ability_1)
		&"ability_2":
			return StringName("ability_" + d.ability_2)
	return icon


func _on_setting_changed(key: StringName, _value: Variant) -> void:
	if str(key).begins_with("controls/"):
		_build()
		_apply_visibility()


func _apply_visibility() -> void:
	var on := PlayerInput.touch_active()
	if visible and not on:
		release_all()
	visible = on
	# lets the touch layout be tried with a mouse on a computer
	if on and not DisplayServer.is_touchscreen_available():
		Input.emulate_touch_from_mouse = bool(Settings.get_value(&"controls/force_touch_ui"))


# --- fingers --------------------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if not visible:
			_apply_visibility()
		var t := event as InputEventScreenTouch
		if t.pressed and not t.canceled:
			_press(t.index, t.position)
		else:
			_release(t.index)
	elif event is InputEventScreenDrag and visible:
		var d := event as InputEventScreenDrag
		_drag(d.index, d.position, d.relative, d.velocity.length())


func _press(index: int, at: Vector2) -> void:
	_release(index)
	if not _player_listens():
		return
	var f := Finger.new()
	f.start = at
	f.since = _time
	f.button = _button_at(at)
	_fingers[index] = f
	if f.button != null:
		_press_button(f.button, index)
	elif stick.finger < 0 and stick.wants(at, get_viewport().get_visible_rect().size):
		f.stick = true
		stick.press(index, at, get_viewport().get_visible_rect().size)
		_send_stick()
	_view.queue_redraw()


func _button_at(at: Vector2) -> TouchButton:
	var best: TouchButton = null
	var nearest := INF
	for b: TouchButton in buttons.values():
		var d := at.distance_to(b.center) / b.radius
		if b.finger < 0 and b.hit(at) and d < nearest:
			nearest = d
			best = b
	return best


func _press_button(b: TouchButton, index: int) -> void:
	b.finger = index
	if b.latched:
		# the second tap switches it off as soon as it touches
		b.latched = false
		_send(b.action, false)
		(_fingers[index] as Finger).since = -INF
		return
	_send(b.action, true)
	if b.id != &"fire":
		Haptics.tick()


func _drag(index: int, at: Vector2, relative: Vector2, speed: float) -> void:
	var f: Finger = _fingers.get(index)
	if f == null:
		return
	if f.stick:
		stick.move(at)
		_send_stick()
		_view.queue_redraw()
		return
	if f.button != null:
		if not f.button.drags_look:
			return
		if not f.turned and at.distance_to(f.start) < SLOP:
			return
	f.turned = true
	var gain := 1.0 + clampf((speed - FLICK_FROM) / 3000.0, 0.0, 1.0) * FLICK_GAIN
	PlayerInput.add_look(Vector2(relative.x, -relative.y) * LOOK_DEG * gain)


func _release(index: int) -> void:
	var f: Finger = _fingers.get(index)
	if f == null:
		return
	_fingers.erase(index)
	if f.stick:
		stick.release()
		_send_stick()
	elif f.button != null and f.button.finger == index:
		f.button.finger = -1
		if f.button.mode == TouchButton.Mode.LATCH and _time - f.since < TAP_TIME and not f.turned:
			f.button.latched = true
		elif f.since > -INF:
			_send(f.button.action, false)
	_view.queue_redraw()


## Lifts every finger, for example before a menu opens. Nothing may stay pressed behind it.
func release_all() -> void:
	for index: int in _fingers.keys():
		_release(index)
	for b: TouchButton in buttons.values():
		if b.latched:
			b.latched = false
			_send(b.action, false)
	stick.reset()
	_send_stick()


func _send_stick() -> void:
	PlayerInput.touch_move = stick.value
	PlayerInput.touch_sprint = stick.sprinting or stick.locked
	if PlayerInput.touch_sprint:
		unlatch(&"aim")


func unlatch(id: StringName) -> void:
	var b: TouchButton = buttons.get(id)
	if b != null and b.latched:
		b.latched = false
		_send(b.action, false)
		_view.queue_redraw()


## Also travels through the scene like a key press, because jumping or reloading listens to events.
func _send(action: StringName, pressed: bool) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = pressed
	e.strength = 1.0 if pressed else 0.0
	Input.parse_input_event(e)
	if not pressed:
		# events are handed out with the next frame, but a menu that opens now must find nothing pressed
		Input.action_release(action)


func _player_listens() -> bool:
	return Game.mode != &"" and not get_tree().paused


# --- what the game reports back -------------------------------------------------------------------

func _process(delta: float) -> void:
	_time += delta
	var moving := stick.animate(delta)
	for b: TouchButton in buttons.values():
		moving = b.animate(delta) or moving
	_status_in -= delta
	if _status_in <= 0.0:
		_status_in = STATUS_INTERVAL
		_poll_status()
	if visible:
		_apply_gyro(delta)
		if moving:
			_view.queue_redraw()


func _poll_status() -> void:
	if visible != PlayerInput.touch_active():
		_apply_visibility()
	var hunter := Game.player as Hunter
	if hunter != null:
		_set_active(&"flashlight", hunter.flashlight.on)


func _set_active(id: StringName, on: bool) -> void:
	var b: TouchButton = buttons.get(id)
	if b != null and b.active != on:
		b.active = on
		_view.queue_redraw()


func _on_focus_changed(it: Interactable) -> void:
	var b: TouchButton = buttons.get(&"interact")
	if b == null:
		return
	b.visible = it != null
	if it != null and it.icon != &"":
		b.icon = it.icon
	if it == null and b.finger >= 0:
		_release(b.finger)
	_view.queue_redraw()


func _on_progress(ratio: float) -> void:
	var b: TouchButton = buttons.get(&"interact")
	if b != null:
		b.progress = ratio
		_view.queue_redraw()


func _on_cooldown(slot: int, remaining: float, total: float) -> void:
	if slot < 0 or slot >= COOLDOWN_BUTTONS.size():
		return
	var b: TouchButton = buttons.get(COOLDOWN_BUTTONS[slot])
	if b != null:
		b.cooldown_left = remaining
		b.cooldown_total = maxf(total, 0.01)


func _on_aim_changed(aiming: bool, scoped: bool) -> void:
	_set_active(&"aim", aiming)
	if scoped != _scoped:
		_scoped = scoped
		_apply_context()


func _on_binoculars_changed(active: bool, _zoom: float) -> void:
	_set_active(&"binoculars", active)
	if active != _binoculars:
		_binoculars = active
		if active:
			unlatch(&"aim")
		_apply_context()


## Some buttons mean something else, or nothing, while the player looks through an optic.
func _apply_context() -> void:
	if _mode != Game.MODE_HUNTER or buttons.is_empty():
		return
	for id: StringName in [&"fire", &"reload", &"swap", &"flashlight"]:
		(buttons[id] as TouchButton).visible = not _binoculars
	var aim: TouchButton = buttons[&"aim"]
	aim.icon = &"plus" if _binoculars else &"aim"
	aim.mode = TouchButton.Mode.PULSE if _binoculars else TouchButton.Mode.LATCH
	var jump: TouchButton = buttons[&"jump"]
	if jump.finger >= 0:
		_release(jump.finger)
	jump.visible = not _binoculars
	# nobody jumps with the eye at a scope, but everybody wants to hold the breath
	jump.icon = &"stamina" if _scoped else &"jump"
	jump.action = &"sprint" if _scoped else &"jump"
	_view.queue_redraw()


## Turning the phone turns the barrel while aiming. The axes belong to the landscape screen: x right, y up, z to the player.
func _apply_gyro(delta: float) -> void:
	if not bool(Settings.get_value(&"controls/gyro_aim")):
		return
	var aim: TouchButton = buttons.get(&"aim")
	if not (_binoculars or _scoped or (aim != null and aim.active)):
		return
	var g := Input.get_gyroscope()
	if g.length() > 0.012:
		PlayerInput.add_look(Vector2(-g.y, g.x) * rad_to_deg(delta) * 1.15)
