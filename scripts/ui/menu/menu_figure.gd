## The player's character in front of the painted forest: one figure in a small 3D view of its own, lit from behind by the glow
## between the trees. Used while the real 3D clearing is not there or the phone is too weak for it.
class_name MenuFigure
extends SubViewportContainer

const SHADER := preload("res://assets/shaders/ui/menu_figure.gdshader")

var look: Vector2 = Vector2.ZERO
## 0 wide view .. 1 the mode of this character is chosen.
var closeness: float = 0.0
var model: Node3D = null

var _view: SubViewport
var _pivot: Node3D
var _camera: Camera3D
var _material: ShaderMaterial
var _distance: float = 4.0
var _target: Vector3 = Vector3(0, 1.1, 0)
var _base_yaw: float = 0.0
var _yaw: float = 0.0
var _speed: float = 0.0
var _rest: float = 0.0
var _look: Vector2 = Vector2.ZERO
var _near: float = 0.0
var _time: float = 0.0
var _fade: float = 0.0
var _path: String = ""
var _loading: bool = false
var _ready_call: Callable


func _init() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	anchor_left = 0.20
	anchor_right = 0.94
	anchor_bottom = 1.0
	_material = ShaderMaterial.new()
	_material.shader = SHADER
	_material.set_shader_parameter(&"fade", 0.0)
	material = _material


func _ready() -> void:
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.gui_disable_input = true
	_view.handle_input_locally = false
	_view.positional_shadow_atlas_size = 0
	add_child(_view)
	_build_light()
	_pivot = Node3D.new()
	_view.add_child(_pivot)
	_camera = Camera3D.new()
	_camera.fov = 24.0
	_camera.near = 0.1
	_camera.far = 120.0
	_view.add_child(_camera)
	resized.connect(_frame)


## Loads in the background; the figure of before stays until the new one is there.
func show_figure(path: String, on_ready: Callable) -> void:
	if path == _path:
		if is_instance_valid(model) and not _loading:
			on_ready.call(model)
		else:
			_ready_call = on_ready
		return
	_path = path
	_ready_call = on_ready
	_loading = ResourceLoader.load_threaded_request(path) == OK


func turn(radians: float, velocity: float) -> void:
	_yaw += radians
	_speed = velocity
	_rest = 4.0


func set_active(on: bool) -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE if on else SubViewport.UPDATE_DISABLED
	set_process(on)


func _process(delta: float) -> void:
	if _loading:
		_poll()
	_time += delta
	_fade = minf(_fade + delta * 2.2, 1.0) if is_instance_valid(model) else 0.0
	_material.set_shader_parameter(&"fade", smoothstep(0.0, 1.0, _fade))
	_look = _look.lerp(look, 1.0 - exp(-3.0 * delta))
	_near = move_toward(_near, closeness, delta * 0.9)
	_rest -= delta
	_yaw += _speed * delta
	_speed = lerpf(_speed, 0.0, 1.0 - exp(-3.0 * delta))
	if _rest < 0.0:
		# Back to the good side, the short way round.
		_yaw = lerpf(wrapf(_yaw, -PI, PI), 0.0, 1.0 - exp(-1.2 * delta))
	_pivot.rotation.y = _base_yaw + _yaw - (1.0 - smoothstep(0.0, 1.0, _fade)) * 0.35
	var close := lerpf(1.07, 1.0, smoothstep(0.0, 1.0, _near))
	var side := (_look.x * 0.035 + sin(_time * 0.31) * 0.012) * _distance
	_camera.position = _target + Vector3(side, -0.04 * _distance - _look.y * 0.02 * _distance, _distance * close)
	_camera.look_at(_target + Vector3(side * 0.35, 0, 0))


func _poll() -> void:
	match ResourceLoader.load_threaded_get_status(_path):
		ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		ResourceLoader.THREAD_LOAD_LOADED:
			_enter((ResourceLoader.load_threaded_get(_path) as PackedScene).instantiate() as Node3D)
	_loading = false


func _enter(node: Node3D) -> void:
	if is_instance_valid(model):
		model.queue_free()
	model = node
	if node.has_method(&"set_preview"):
		node.call(&"set_preview", true)
	_pivot.add_child(node)
	_fade = 0.0
	_yaw = 0.0
	_speed = 0.0
	_frame()
	if _ready_call.is_valid():
		_ready_call.call(node)


## A person is cut at the knees, so that face and rifle can be read; an animal is shown whole.
func _frame() -> void:
	if not is_instance_valid(model) or size.y < 2.0:
		return
	var tan_v := tan(deg_to_rad(_camera.fov * 0.5))
	if model is HunterPreview:
		_target = Vector3(0.02, 1.16, 0)
		_distance = 0.79 / tan_v
		_base_yaw = PI - deg_to_rad(26.0)
		_material.set_shader_parameter(&"sink_from", 0.60)
		return
	var box := UiPreview3D.bounds(model)
	if model.has_method(&"get_aabb_size"):
		var s: Vector3 = model.call(&"get_aabb_size")
		if s.length() > 0.1:
			box = AABB(Vector3(-s.x * 0.5, 0.0, -s.z * 0.5), s)
	var turn_in := deg_to_rad(44.0)
	var wide := box.size.z * sin(turn_in) + box.size.x * cos(turn_in)
	_base_yaw = PI + turn_in
	_distance = maxf(wide * 0.52 / (tan_v * size.x / size.y), box.size.y * 0.66 / tan_v) + box.size.z * 0.25
	_target = Vector3(0, box.size.y * 0.50, 0)
	_material.set_shader_parameter(&"sink_from", 0.66)


func _build_light() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128
	env.sky.process_mode = Sky.PROCESS_MODE_QUALITY
	var panorama := PanoramaSkyMaterial.new()
	panorama.panorama = ImageTexture.create_from_image(_glow_panorama())
	env.sky.sky_material = panorama
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.62
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	_view.add_child(we)
	_add_sun(Vector3(-24, -150, 0), Color(1.0, 0.68, 0.34), 7.5, false)
	_add_sun(Vector3(-14, 146, 0), Color(1.0, 0.76, 0.46), 4.0, false)
	_add_sun(Vector3(-32, -46, 0), Color(0.96, 0.93, 0.84), 0.70, true)


func _add_sun(degrees: Vector3, color: Color, energy: float, shadow: bool) -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = degrees
	sun.light_color = color
	sun.light_energy = energy
	sun.shadow_enabled = shadow
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 30.0
	_view.add_child(sun)


## Surroundings that steel and eyes reflect: the burning gap between the trees behind, dim green forest in front.
func _glow_panorama() -> Image:
	var w := 96
	var h := 48
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBH)
	for y in h:
		var v := float(y) / h
		for x in w:
			var u := float(x) / w
			var c := Color(0.030, 0.040, 0.034).lerp(Color(0.13, 0.13, 0.10), clampf(1.0 - v * 1.8, 0.0, 1.0))
			# The view looks along -Z: the middle of the picture.
			var d := Vector2((u - 0.5) * 2.2, (v - 0.46) * 2.6).length()
			c += Color(2.6, 1.65, 0.70) * pow(clampf(1.0 - d, 0.0, 1.0), 2.0)
			c += Color(0.55, 0.62, 0.55) * smoothstep(0.18, 0.24, v) * smoothstep(0.42, 0.36, v) * (smoothstep(0.93, 0.97, u) + smoothstep(0.12, 0.06, u))
			img.set_pixel(x, y, c)
	return img
