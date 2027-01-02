## Show case for weapons and animals: own little world with studio light, automatic framing, turntable by drag (with
## inertia), wheel or pinch to zoom. Content is loaded in the background by path; until it is there, or while it does not
## exist yet, a large icon is shown instead.
class_name UiPreview3D
extends SubViewportContainer

signal content_ready()

enum Stage { WEAPON, ANIMAL, PERSON }

const SILHOUETTE := preload("res://assets/shaders/ui/silhouette.gdshader")
const TURNTABLE := preload("res://assets/shaders/ui/turntable.gdshader")

## Slow rotation when nobody touches it, degrees per second.
@export var auto_spin: float = 9.0
@export var placeholder_icon: StringName = &"rifle"
@export var pool_color: Color = Color(0.46, 0.43, 0.33, 0.42)

var stage: Stage = Stage.WEAPON

var _view: SubViewport
var _pivot: Node3D
var _camera: Camera3D
var _environment: Environment
var _floor: MeshInstance3D
var _floor_material: ShaderMaterial
var _sun: DirectionalLight3D
var _rim: DirectionalLight3D
var _model: Node3D
var _icon: TextureRect
var _note: Label
var _pool: Control
var _path: String = ""
var _loading: bool = false
var _silhouette: bool = false
var _after_load: Callable

var _yaw: float = 0.0
var _tilt: float = 0.0
var _velocity: float = 0.0
var _zoom: float = 1.0
var _zoom_target: float = 1.0
var _idle: float = 99.0
var _drag: bool = false
var _distance: float = 3.0
var _target: Vector3 = Vector3.ZERO
var _base_tilt: float = 0.0
var _appear: float = 1.0
var _touches: Dictionary = {}
var _time: float = 0.0


func _init() -> void:
	stretch = true
	mouse_default_cursor_shape = Control.CURSOR_DRAG


func _ready() -> void:
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.handle_input_locally = false
	_view.gui_disable_input = true
	_view.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	_view.positional_shadow_atlas_size = 0
	add_child(_view)
	_build_studio()
	_icon = TextureRect.new()
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_icon.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_icon.modulate = Color(Ui.PARCHMENT, 0.10)
	_icon.visible = false
	# A container would stretch the picture over the viewport, so it lives beside it.
	add_child(_icon, false, Node.INTERNAL_MODE_BACK)
	_note = Ui.label("The 3D model is still being made", &"Small", Ui.PARCHMENT_DIM)
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.visible = false
	add_child(_note, false, Node.INTERNAL_MODE_BACK)
	# Pool of light behind the exhibit, so that dark steel stands out from a dark page.
	_pool = Control.new()
	_pool.show_behind_parent = true
	_pool.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pool.draw.connect(_draw_pool)
	add_child(_pool, false, Node.INTERNAL_MODE_FRONT)
	resized.connect(_layout_icon)
	_layout_icon()


func _draw_pool() -> void:
	var center := size * Vector2(0.5, 0.52)
	var reach := Vector2(size.x * 0.62, size.y * 0.55)
	var mote: Texture2D = load("res://assets/ui/textures/mote.png")
	_pool.draw_texture_rect(mote, Rect2(center - reach * 1.35, reach * 2.7), false, Color(Ui.INK, 0.80))
	_pool.draw_texture_rect(mote, Rect2(center - reach * 0.92, reach * 1.84), false, Color(pool_color, pool_color.a))


func _layout_icon() -> void:
	var s := minf(size.x, size.y) * 0.5
	_icon.set_deferred(&"size", Vector2(s, s))
	_icon.set_deferred(&"position", (size - Vector2(s, s)) * 0.5 - Vector2(0, 24))
	_note.set_deferred(&"size", Vector2(size.x, 40))
	_note.set_deferred(&"position", Vector2(0, (size.y + s) * 0.5 - 12))
	_frame()


func _build_studio() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.sky.process_mode = Sky.PROCESS_MODE_QUALITY
	var panorama := PanoramaSkyMaterial.new()
	panorama.panorama = ImageTexture.create_from_image(_studio_panorama())
	env.sky.sky_material = panorama
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.15
	_environment = env
	var we := WorldEnvironment.new()
	we.environment = env
	_view.add_child(we)
	_sun = DirectionalLight3D.new()
	_sun.rotation_degrees = Vector3(-44, 38, 0)
	_sun.light_color = Color(1.0, 0.90, 0.74)
	_sun.light_energy = 1.9
	_sun.shadow_enabled = true
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	_sun.directional_shadow_max_distance = 40.0
	_sun.shadow_blur = 1.6
	_view.add_child(_sun)
	_rim = DirectionalLight3D.new()
	_rim.rotation_degrees = Vector3(-22, -148, 0)
	_rim.light_color = Color(0.62, 0.86, 0.92)
	_rim.light_energy = 1.5
	_view.add_child(_rim)
	_pivot = Node3D.new()
	_view.add_child(_pivot)
	_floor = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2, 2)
	_floor.mesh = plane
	_floor_material = ShaderMaterial.new()
	_floor_material.shader = TURNTABLE
	_floor_material.set_shader_parameter(&"noise_map", load("res://assets/ui/textures/grain.png"))
	_floor.material_override = _floor_material
	_floor.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_pivot.add_child(_floor)
	_camera = Camera3D.new()
	_camera.fov = 28.0
	_camera.near = 0.05
	_camera.far = 400.0
	_view.add_child(_camera)


## Soft boxes of a photo studio as a small panorama; they give steel and wood their long highlights.
func _studio_panorama() -> Image:
	var w := 128
	var h := 64
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBH)
	for y in h:
		var v := float(y) / h
		for x in w:
			var u := float(x) / w
			var c := Color(0.045, 0.055, 0.052).lerp(Color(0.16, 0.18, 0.17), clampf(1.0 - v * 1.7, 0.0, 1.0))
			var top := smoothstep(0.10, 0.16, v) * smoothstep(0.34, 0.27, v)
			c += Color(2.6, 2.25, 1.75) * top * smoothstep(0.10, 0.16, u) * smoothstep(0.46, 0.40, u)
			c += Color(1.0, 1.45, 1.6) * smoothstep(0.24, 0.30, v) * smoothstep(0.56, 0.50, v) * smoothstep(0.64, 0.67, u) * smoothstep(0.78, 0.74, u)
			c += Color(0.75, 0.66, 0.52) * smoothstep(0.38, 0.41, v) * smoothstep(0.47, 0.44, v) * smoothstep(0.86, 0.90, u)
			img.set_pixel(x, y, c)
	return img


# --- Content --------------------------------------------------------------------------------------

func show_weapon(data: WeaponData) -> void:
	stage = Stage.WEAPON
	placeholder_icon = [&"rifle", &"shotgun", &"tranquilizer", &"experimental"][data.category]
	_show(data.scene_path, false)


## silhouette: species the player has not met yet.
func show_dinosaur(data: DinosaurData, silhouette: bool = false) -> void:
	stage = Stage.ANIMAL
	placeholder_icon = &"dinosaur"
	_show(data.scene_path, silhouette)


## The hunter with this weapon in his hands.
func show_hunter(data: WeaponData) -> void:
	stage = Stage.PERSON
	placeholder_icon = &"hunter"
	_show(MenuStage.HUNTER, false)
	with_model(func(m: Node3D) -> void:
		if m is HunterPreview and (m as HunterPreview).weapon_id != data.id:
			(m as HunterPreview).set_weapon(data.id))


func show_scene(path: String, as_stage: Stage, icon: StringName) -> void:
	stage = as_stage
	placeholder_icon = icon
	_show(path, false)


func has_model() -> bool:
	return is_instance_valid(_model)


## Runs `action(model)` now or as soon as the model has been loaded.
func with_model(action: Callable) -> void:
	if is_instance_valid(_model) and not _loading:
		action.call(_model)
	else:
		_after_load = action


func _show(path: String, silhouette: bool) -> void:
	if path == _path and silhouette == _silhouette and is_instance_valid(_model):
		return
	_path = path
	_silhouette = silhouette
	_after_load = Callable()
	_remove_model()
	_zoom_target = 1.0
	_velocity = 0.0
	_idle = 99.0
	_floor.visible = stage == Stage.ANIMAL
	var exists := path != "" and ResourceLoader.exists(path)
	_icon.texture = Ui.icon(placeholder_icon)
	_say_missing(not exists)
	_loading = exists
	if exists:
		UiLoader.request(path)


## A place without a model says so instead of standing empty.
func _say_missing(missing: bool) -> void:
	_icon.visible = missing
	_note.visible = missing
	_pool.visible = not missing


func _remove_model() -> void:
	if is_instance_valid(_model):
		_model.queue_free()
	_model = null


func _poll() -> void:
	var status := ResourceLoader.load_threaded_get_status(_path)
	if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	_loading = false
	var packed := ResourceLoader.load_threaded_get(_path) as PackedScene
	if packed == null:
		_say_missing(true)
		return
	_model = packed.instantiate() as Node3D
	if _model == null:
		_say_missing(true)
		return
	if _model.has_method(&"set_preview"):
		_model.call(&"set_preview", true)
	_pivot.add_child(_model)
	if _silhouette:
		_cover(_model)
	_yaw = 0.0
	_appear = 0.0
	_frame()
	content_ready.emit()
	if _after_load.is_valid():
		_after_load.call(_model)
		_after_load = Callable()


func _cover(node: Node) -> void:
	if node is GeometryInstance3D:
		var m := ShaderMaterial.new()
		m.shader = SILHOUETTE
		(node as GeometryInstance3D).material_override = m
	for c in node.get_children():
		_cover(c)


## Bounding box of everything visible below node, in the space of node's parent.
static func bounds(node: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for v: Node in [node] + node.find_children("*", "VisualInstance3D", true, false):
		if not (v is MeshInstance3D or v is MultiMeshInstance3D) or not (v as Node3D).visible:
			continue
		var t := Transform3D.IDENTITY
		var n: Node = v
		while n != null and n != node.get_parent():
			if n is Node3D:
				t = (n as Node3D).transform * t
			n = n.get_parent()
		var box := t * (v as VisualInstance3D).get_aabb()
		out = box if first else out.merge(box)
		first = false
	return out


func _frame() -> void:
	if _camera == null or not is_instance_valid(_model) or size.y < 2.0:
		return
	var box := bounds(_model)
	if _model.has_method(&"get_aabb_size"):
		var s: Vector3 = _model.call(&"get_aabb_size")
		if s.length() > 0.1:
			# Animals stand with the hips on the origin; the tail needs more room than the head, so the middle moves to the axis.
			var middle := (box.get_center().z - _model.position.z) if box.size.z > s.z * 0.5 else 0.0
			_model.position.z = -middle
			box = AABB(Vector3(-s.x * 0.5, 0.0, -s.z * 0.5), s)
	var tan_v := tan(deg_to_rad(_camera.fov * 0.5))
	var aspect := size.x / size.y
	# The exhibit turns, so its largest horizontal extent has to fit from every side.
	var wide := maxf(box.size.x, box.size.z)
	if stage == Stage.WEAPON:
		_model.position -= box.get_center()
		_target = Vector3.ZERO
		_base_tilt = deg_to_rad(6.0)
		_distance = maxf(wide * 0.56 / (tan_v * aspect), box.size.y * 0.9 / tan_v) + minf(box.size.x, box.size.z)
		_yaw = PI * 0.5 if box.size.z > box.size.x else 0.0
		_yaw += deg_to_rad(-14.0)
	elif stage == Stage.PERSON:
		_target = Vector3(0, 1.20, 0)
		_base_tilt = deg_to_rad(2.0)
		_distance = 0.82 / tan_v
		_yaw = PI - deg_to_rad(24.0)
	else:
		_target = Vector3(0, box.size.y * 0.47, 0)
		_base_tilt = deg_to_rad(7.0)
		_distance = maxf(wide * 0.54 / (tan_v * aspect), box.size.y * 0.62 / tan_v) + wide * 0.30
		_yaw = deg_to_rad(58.0)
		var reach := wide * 0.95
		_floor.scale = Vector3(reach, 1.0, reach)
		_sun.directional_shadow_max_distance = _distance + wide * 2.0


## Still picture from a fixed side; used by tools/ui/pictures.gd. Angles in radians, zoom 1 = the whole exhibit.
func photograph(yaw: float, tilt: float, zoom: float, aim: Vector3 = Vector3.INF, exposure: float = 1.15) -> Image:
	set_process(false)
	_environment.tonemap_exposure = exposure
	_pool.hide()
	_floor.hide()
	_pivot.transform = Transform3D(Basis(Vector3.UP, yaw), Vector3.ZERO)
	var target := _target if aim == Vector3.INF else _pivot.transform * aim
	_camera.position = target + Vector3(0, sin(tilt), cos(tilt)) * _distance * zoom
	_camera.look_at(target)
	# The first frames after loading may still lack materials that are being compiled.
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for i: int in 6:
		await RenderingServer.frame_post_draw
	var img := _view.get_texture().get_image()
	rest()
	return img


## Saves the drawing of frames that nobody looks at.
func rest() -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED


func subject() -> Node3D:
	return _model


## Metres that fit into the height of the picture at zoom 1.
func frame_height() -> float:
	return 2.0 * _distance * tan(deg_to_rad(_camera.fov * 0.5))


# --- Motion ---------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if _loading:
		_poll()
	_time += delta
	_idle += delta
	if not _drag:
		var drift := deg_to_rad(auto_spin) * smoothstep(1.5, 4.0, _idle)
		_velocity = lerpf(_velocity, 0.0, 1.0 - exp(-3.2 * delta))
		_yaw += (_velocity + drift) * delta
		_tilt = lerpf(_tilt, 0.0, 1.0 - exp(-2.0 * delta))
	_zoom = lerpf(_zoom, _zoom_target, 1.0 - exp(-10.0 * delta))
	_appear = minf(_appear + delta * 2.8, 1.0)
	var ease_in := 1.0 - pow(1.0 - _appear, 3.0)
	_pivot.rotation.y = _yaw - (1.0 - ease_in) * 0.7
	if stage == Stage.WEAPON:
		_pivot.position.y = sin(_time * 1.1) * 0.006 * _distance * 0.4
		_pivot.rotation.z = sin(_time * 0.7) * 0.012
	else:
		_pivot.position.y = 0.0
		_pivot.rotation.z = 0.0
	var tilt := _base_tilt + _tilt
	var dist := _distance * _zoom * lerpf(1.12, 1.0, ease_in)
	_camera.position = _target + Vector3(0, sin(tilt), cos(tilt)) * dist
	_camera.look_at(_target)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var t := event as InputEventScreenTouch
		if t.pressed:
			_touches[t.index] = t.position
		else:
			_touches.erase(t.index)
	elif event is InputEventScreenDrag and _touches.size() == 2:
		var d := event as InputEventScreenDrag
		var keys := _touches.keys()
		var before: float = (_touches[keys[0]] as Vector2).distance_to(_touches[keys[1]])
		_touches[d.index] = d.position
		var after: float = (_touches[keys[0]] as Vector2).distance_to(_touches[keys[1]])
		if before > 1.0 and after > 1.0:
			_zoom_target = clampf(_zoom_target * before / after, 0.55, 1.35)
	elif event is InputEventMouseButton:
		var b := event as InputEventMouseButton
		if b.button_index == MOUSE_BUTTON_LEFT:
			_drag = b.pressed
			_idle = 0.0
			if b.pressed:
				_velocity = 0.0
		elif b.pressed and b.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom_target = clampf(_zoom_target * 0.9, 0.55, 1.35)
		elif b.pressed and b.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom_target = clampf(_zoom_target * 1.1, 0.55, 1.35)
		accept_event()
	elif event is InputEventMouseMotion and _drag and _touches.size() < 2:
		var m := (event as InputEventMouseMotion).relative
		var turn := m.x / maxf(size.x, 1.0) * TAU * 0.75
		_yaw += turn
		_velocity = lerpf(_velocity, turn / maxf(get_process_delta_time(), 0.001), 0.4)
		_velocity = clampf(_velocity, -9.0, 9.0)
		_tilt = clampf(_tilt + m.y / maxf(size.y, 1.0) * 1.6, -0.12, 0.75)
		_idle = 0.0
		accept_event()


## Right stick of a gamepad turns the exhibit as well.
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventJoypadMotion and is_visible_in_tree():
		var j := event as InputEventJoypadMotion
		if j.axis == JOY_AXIS_RIGHT_X and absf(j.axis_value) > 0.2:
			_velocity = j.axis_value * 2.6
			_idle = 0.0
