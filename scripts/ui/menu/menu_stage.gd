## Living background of the main menu. Shows the painted forest at once and fades into the real 3D clearing as soon as it
## has been loaded in the background. Runs the camera drift, the parallax, the animal that wanders through the scene and
## the person or dinosaur that stands in the foreground.
class_name MenuStage
extends Node

signal stage_ready()

enum Focus { WIDE, HUNTER, DINOSAUR }

const DIORAMA := "res://scenes/environments/menu_diorama.tscn"
const HUNTER := "res://scenes/npc/hunter_preview.tscn"
## Species that are calm enough to wander past, and how long they stop to eat.
const WANDERERS: Array[StringName] = [&"parasaurolophus", &"triceratops", &"stegosaurus"]

var focus: Focus = Focus.WIDE
## Pointer or tilt, -1..1.
var look: Vector2 = Vector2.ZERO
## Path of the scene; tests replace it.
var diorama_path: String = DIORAMA

var _backdrop: ForestBackdrop
var _figure: MenuFigure
var _diorama: Node3D
var _camera: Camera3D
var _attributes: CameraAttributesPractical
var _cams: Array[Transform3D] = []
var _loading: String = ""
var _time: float = 0.0
var _look: Vector2 = Vector2.ZERO
var _blend: float = 0.0

var _subjects: Dictionary = {}
var _subject_focus: Focus = Focus.WIDE
var _spin: float = 0.0
var _spin_speed: float = 0.0

var _wanderer: Node3D
var _wander_from: Vector3
var _wander_to: Vector3
var _wander_speed: float = 1.4
var _wander_pause: float = 0.0


func _ready() -> void:
	var layer := CanvasLayer.new()
	layer.layer = -10
	add_child(layer)
	_backdrop = ForestBackdrop.new()
	layer.add_child(_backdrop)
	_figure = MenuFigure.new()
	layer.add_child(_figure)
	if ResourceLoader.exists(diorama_path):
		_loading = diorama_path
		UiLoader.request(diorama_path)


func has_diorama() -> bool:
	return _diorama != null


func backdrop() -> ForestBackdrop:
	return _backdrop


## Nothing moves while a full screen covers the stage.
func set_active(on: bool) -> void:
	set_process(on or not has_diorama())
	if _diorama == null:
		_figure.set_active(on)


## Shows the player's character in the foreground. Returns false while there is no model for it.
func show_subject(kind: Focus, scene_path: String) -> bool:
	_subject_focus = kind
	if _diorama == null:
		if not ResourceLoader.exists(scene_path):
			return false
		_figure.show_figure(scene_path, _arm)
		return true
	for f: Focus in _subjects:
		(_subjects[f]["node"] as Node3D).visible = f == kind and _subjects[f]["path"] == scene_path
	if _diorama == null or scene_path == "" or not ResourceLoader.exists(scene_path):
		return false
	if _subjects.has(kind):
		if _subjects[kind]["path"] == scene_path:
			return true
		(_subjects[kind]["node"] as Node).queue_free()
		_subjects.erase(kind)
	var node := (load(scene_path) as PackedScene).instantiate() as Node3D
	if node == null:
		return false
	if node.has_method(&"set_preview"):
		node.call(&"set_preview", true)
	var spot := _marker("HunterSpot" if kind == Focus.HUNTER else "DinoSpot")
	_diorama.add_child(node)
	node.global_transform = spot
	_subjects[kind] = {"node": node, "path": scene_path, "yaw": node.rotation.y}
	_spin = 0.0
	_arm(node)
	return true


## The hunter carries the first weapon of the loadout that has a model.
func refresh_weapon() -> void:
	if _subjects.has(Focus.HUNTER):
		_arm(_subjects[Focus.HUNTER]["node"] as Node3D)
	elif is_instance_valid(_figure.model):
		_arm(_figure.model)


func _arm(node: Node3D) -> void:
	if not node is HunterPreview:
		return
	var hunter := node as HunterPreview
	for id: StringName in Profile.equipped_weapons + Profile.owned_weapons:
		var data := Db.weapon(id)
		if data and ResourceLoader.exists(data.scene_path):
			if hunter.weapon_id != id:
				hunter.set_weapon(id)
			return


func turn_subject(radians: float, velocity: float) -> void:
	if _diorama == null:
		_figure.turn(radians, velocity)
	_spin += radians
	_spin_speed = velocity


func play_subject() -> void:
	var node: Node3D = _subjects[_subject_focus]["node"] if _subjects.has(_subject_focus) else _figure.model
	if not is_instance_valid(node):
		return
	if node is HunterPreview:
		(node as HunterPreview).play([&"rifle_look", &"rifle_aim", &"wave"].pick_random() as StringName)
		Audio.play_2d(&"player.crouch", 2.0)
	elif node.has_method(&"play_action"):
		node.call(&"play_action", &"roar")
		Audio.play_2d(StringName("dino.%s.roar" % Profile.selected_dinosaur), -4.0)


func _process(delta: float) -> void:
	_time += delta
	if _loading != "":
		_poll()
	_look = _look.lerp(look, 1.0 - exp(-3.0 * delta))
	if _diorama == null:
		_backdrop.look = look
		_figure.look = look
		_figure.closeness = 0.0 if focus == Focus.WIDE else 1.0
		return
	_move_camera(delta)
	_move_wanderer(delta)
	_spin += _spin_speed * delta
	_spin_speed = lerpf(_spin_speed, 0.0, 1.0 - exp(-3.0 * delta))
	if _subjects.has(_subject_focus):
		var s: Dictionary = _subjects[_subject_focus]
		(s["node"] as Node3D).rotation.y = float(s["yaw"]) + _spin


func _poll() -> void:
	var status := ResourceLoader.load_threaded_get_status(_loading)
	if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	var packed := ResourceLoader.load_threaded_get(_loading) as PackedScene
	_loading = ""
	if packed != null:
		_enter(packed.instantiate() as Node3D)


func _enter(scene: Node3D) -> void:
	if scene == null:
		return
	_diorama = scene
	add_child(scene)
	for n: String in ["CamA", "CamB", "CamC"]:
		_cams.append(_marker(n))
	_camera = Camera3D.new()
	_camera.fov = 50.0
	_attributes = CameraAttributesPractical.new()
	_attributes.dof_blur_amount = 0.06
	_camera.attributes = _attributes
	add_child(_camera)
	_camera.make_current()
	Settings.graphics_changed.connect(_apply_graphics)
	_apply_graphics()
	_move_camera(0.0)
	_spawn_wanderer()
	stage_ready.emit()
	# Two frames so that the first expensive one is hidden behind the painting.
	await get_tree().process_frame
	await get_tree().process_frame
	_figure.hide()
	_figure.set_active(false)
	var tw := create_tween()
	tw.tween_property(_backdrop, "modulate:a", 0.0, 1.6).set_trans(Tween.TRANS_SINE)
	tw.tween_callback(func() -> void:
		_backdrop.hide()
		_backdrop.process_mode = Node.PROCESS_MODE_DISABLED)


func _marker(marker_name: String) -> Transform3D:
	var m := _diorama.find_child(marker_name, true, false) as Node3D
	return m.global_transform.orthonormalized() if m != null else Transform3D(Basis.IDENTITY, Vector3(0, 1.7, 8))


func _apply_graphics() -> void:
	# The world effects bring their own soft background, which also works on phones.
	_attributes.dof_blur_far_enabled = WorldFx.current == null and bool(Settings.get_value(&"graphics/depth_of_field"))


func _focus_on(distance: float, amount: float) -> void:
	_attributes.dof_blur_far_distance = distance * 2.2
	_attributes.dof_blur_far_transition = distance * 2.5
	if WorldFx.current:
		WorldFx.current.set_focus(distance, amount)


func _exit_tree() -> void:
	if _diorama and WorldFx.current:
		WorldFx.current.set_focus(10.0, 0.0)


## Slow swing through the three camera marks; choosing a mode pulls the camera to the character.
func _move_camera(delta: float) -> void:
	var u := 0.5 - 0.5 * cos(_time * TAU / 74.0)
	var wide := _cams[0].interpolate_with(_cams[1], smoothstep(0.0, 1.0, u * 2.0)) if u < 0.5 else _cams[1].interpolate_with(_cams[2], smoothstep(0.0, 1.0, u * 2.0 - 1.0))
	_blend = move_toward(_blend, 0.0 if focus == Focus.WIDE else 1.0, delta * 0.9)
	var t := wide
	if _subjects.has(_subject_focus):
		var node: Node3D = _subjects[_subject_focus]["node"]
		var tall := 1.8
		if node.has_method(&"get_aabb_size"):
			tall = maxf((node.call(&"get_aabb_size") as Vector3).y, 1.0)
		var center := node.global_position + Vector3.UP * tall * 0.55
		var toward := (wide.origin - center).normalized()
		var near := Transform3D(Basis.IDENTITY, center + toward * tall * 2.3)
		# Look past the character so that it stands in the right third, free of the menu.
		near = near.looking_at(center + near.basis.x * 0.0)
		near.basis = near.basis.rotated(Vector3.UP, deg_to_rad(13.0))
		t = wide.interpolate_with(near, smoothstep(0.0, 1.0, _blend) * 0.55)
		_focus_on(t.origin.distance_to(center), 0.7)
	else:
		_focus_on(12.0, 0.35)
	var breathe := Vector2(sin(_time * 0.37), sin(_time * 0.53) * 0.6) * 0.05
	t.origin += t.basis.x * (_look.x * 0.34 + breathe.x) - t.basis.y * (_look.y * 0.14 + breathe.y)
	t.basis = t.basis.rotated(t.basis.y.normalized(), -_look.x * 0.018).rotated(t.basis.x.normalized(), -_look.y * 0.010)
	_camera.global_transform = t


# --- The animal in the background -----------------------------------------------------------------

func _spawn_wanderer() -> void:
	for id in WANDERERS:
		var data := Db.dinosaur(id)
		if data == null or not ResourceLoader.exists(data.scene_path):
			continue
		_wanderer = (load(data.scene_path) as PackedScene).instantiate() as Node3D
		if _wanderer == null:
			continue
		if _wanderer.has_method(&"set_preview"):
			_wanderer.call(&"set_preview", true)
		_diorama.add_child(_wanderer)
		_wander_from = _marker("DinoPathA").origin
		_wander_to = _marker("DinoPathB").origin
		_wander_speed = data.walk_speed
		_wanderer.global_position = _wander_from
		_act(&"walk")
		return


func _move_wanderer(delta: float) -> void:
	if _wanderer == null:
		return
	if _wander_pause > 0.0:
		_wander_pause -= delta
		if _wander_pause <= 0.0:
			_act(&"walk")
		return
	var left := _wander_to - _wanderer.global_position
	left.y = 0.0
	if left.length() < 0.6:
		var back := _wander_from
		_wander_from = _wander_to
		_wander_to = back
		_wander_pause = randf_range(7.0, 14.0)
		_act([&"eat", &"alert", &"idle"].pick_random())
		return
	var wanted := atan2(-left.x, -left.z)
	_wanderer.rotation.y = rotate_toward(_wanderer.rotation.y, wanted, delta * 0.45)
	var forward := -_wanderer.global_basis.z
	_wanderer.global_position += forward * _wander_speed * delta


func _act(action: StringName) -> void:
	if _wanderer.has_method(&"play_action"):
		_wanderer.call(&"play_action", action)
