## The air and the lens of the game: screen effects, depth of field, rain, floating life. Works in every scene that has a camera and a
## directional light; reads only Climate, Settings and WorldInfo. GameScene and the menu diorama add scenes/fx/world_fx.tscn.
class_name WorldFx
extends Node3D

const BEAMS := "res://assets/textures/fx/beams.png"
const CANOPY := "res://assets/textures/environment/terrain/canopy.webp"

## The one that belongs to the running scene, null in headless tests.
static var current: WorldFx

## Set in scenes without the big world (menu): share of crowns overhead instead of the canopy map.
@export_range(0.0, 1.0) var fixed_canopy: float = -1.0
## Extra strength of the light shafts, e.g. for the menu.
@export var shaft_boost: float = 1.0

var post := PostStack.new()
var rain := RainFx.new()
var air := AirFx.new()
var insects := InsectsFx.new()
var flyers := FlyersFx.new()

var _light: DirectionalLight3D
var _light_wait: float = 0.0
var _focus_distance: float = 0.0
var _focus_amount: float = 0.0
var _focus_shown: float = 0.0
var _compositor := Compositor.new()
var _lens: CameraAttributesPractical
var _lens_camera: Camera3D
var _camera: Camera3D
var _depth_speck: MeshInstance3D


func _ready() -> void:
	current = self
	process_priority = 90
	_compositor.compositor_effects = [post]
	post.beam_map = load(BEAMS) if ResourceLoader.exists(BEAMS) else null
	if fixed_canopy >= 0.0:
		var img := Image.create(4, 4, false, Image.FORMAT_RGB8)
		img.fill(Color(fixed_canopy, 1.0, 0.0))
		post.canopy_map = ImageTexture.create_from_image(img)
	elif ResourceLoader.exists(CANOPY):
		post.canopy_map = load(CANOPY)
	_make_depth_speck()
	rain.name = "Rain"
	add_child(rain)
	air.name = "Air"
	add_child(air)
	air.setup(fixed_canopy)
	insects.name = "Insects"
	add_child(insects)
	flyers.name = "Flyers"
	add_child(flyers)
	Settings.graphics_changed.connect(apply_graphics)
	apply_graphics()


func _exit_tree() -> void:
	if current == self:
		current = null
	_give_back_camera()


## Blurs everything in front of and behind `distance` metres; amount 0 switches it off. Ignored while the player has switched it off.
func set_focus(distance: float, amount: float) -> void:
	_focus_distance = distance
	_focus_amount = clampf(amount, 0.0, 1.0)


## For tests, see PostStack.debug_view.
func debug(view: int) -> void:
	post.debug_view = view


func apply_graphics() -> void:
	var level := int(Settings.graphics(&"post_level"))
	post.occlusion_level = int(Settings.get_value(&"graphics/ambient_occlusion"))
	post.shaft_level = maxi(level, 1) if bool(Settings.get_value(&"graphics/sun_shafts")) else 0
	post.motion_blur = bool(Settings.get_value(&"graphics/motion_blur"))
	post.vignette = [0.0, 0.12, 0.17, 0.19][level]
	post.enabled = post.is_needed()
	var effects := int(Settings.graphics(&"effects_level"))
	rain.apply_level(effects)
	air.apply_level(effects)
	insects.apply_level(effects)
	flyers.apply_level(effects)
	_depth_speck.visible = post.enabled and get_viewport().msaa_3d != Viewport.MSAA_DISABLED


## An invisible triangle whose material reads the depth texture: with multisampling this makes the renderer resolve the depth for PostStack.
func _make_depth_speck() -> void:
	var mesh := ArrayMesh.new()
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3(0.001, 0, 0), Vector3(0, 0.001, 0)])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/fx/depth_speck.gdshader")
	mesh.surface_set_material(0, m)
	_depth_speck = MeshInstance3D.new()
	_depth_speck.mesh = mesh
	_depth_speck.custom_aabb = AABB(Vector3.ONE * -20000.0, Vector3.ONE * 40000.0)
	_depth_speck.ignore_occlusion_culling = true
	_depth_speck.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_depth_speck)


func _process(delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam != _camera:
		_give_back_camera()
		_camera = cam
		if cam != null and cam.compositor == null:
			cam.compositor = _compositor
	if cam == null:
		return
	post.seconds += delta
	post.frame_time = delta
	_find_light(delta)
	_update_light(cam)
	_update_focus(cam, delta)
	rain.update(cam, delta)
	air.update(post, delta)
	insects.update(cam, delta)
	flyers.update(cam, delta)


func _give_back_camera() -> void:
	if is_instance_valid(_camera):
		if _camera.compositor == _compositor:
			_camera.compositor = null
		if _lens != null and _camera.attributes == _lens:
			_camera.attributes = null


func _find_light(delta: float) -> void:
	_light_wait -= delta
	if is_instance_valid(_light) and _light.is_inside_tree() or _light_wait > 0.0:
		return
	_light_wait = 1.0
	_light = null
	for n: Node in get_tree().root.find_children("*", "DirectionalLight3D", true, false):
		if (n as DirectionalLight3D).shadow_enabled and n.get_viewport() == get_viewport():
			_light = n
			return


func _update_light(cam: Camera3D) -> void:
	post.ground_height = cam.global_position.y - 1.7
	if WorldInfo.has_world():
		post.ground_height = WorldInfo.height(cam.global_position.x, cam.global_position.z)
	if not is_instance_valid(_light) or not _light.visible:
		post.sun_way = Vector3.ZERO
		return
	post.sun_way = _light.global_basis.z.normalized()
	var c := _light.light_color.srgb_to_linear() * _light.light_energy
	# light in the air looks warmer than on the ground
	post.sun_light = Color(c.r * 1.06, c.g * 0.92, c.b * 0.72)
	# beams need something in the air: morning mist, dust, rain that has just stopped
	var moist := clampf(0.30 + 1.1 * Climate.fog + 0.45 * Climate.wetness + 0.55 * _morning(), 0.0, 1.25)
	post.shaft_strength = 0.85 * moist * shaft_boost * (1.0 - 0.8 * Climate.rain)


func _morning() -> float:
	var h := Climate.time_of_day
	return smoothstep(5.0, 6.5, h) * (1.0 - smoothstep(8.5, 11.0, h)) + 0.6 * smoothstep(16.5, 18.5, h) * (1.0 - smoothstep(19.5, 20.5, h))


func _update_focus(cam: Camera3D, delta: float) -> void:
	var wanted := _focus_amount if bool(Settings.get_value(&"graphics/depth_of_field")) else 0.0
	_focus_shown = move_toward(_focus_shown, wanted, delta * 3.5)
	if _focus_shown < 0.01:
		if _lens != null and is_instance_valid(_lens_camera) and _lens_camera.attributes == _lens:
			_lens.dof_blur_far_enabled = false
			_lens.dof_blur_near_enabled = false
		return
	if _lens == null:
		_lens = CameraAttributesPractical.new()
	if cam.attributes != _lens:
		cam.attributes = _lens
		_lens_camera = cam
	_lens.dof_blur_far_enabled = true
	_lens.dof_blur_far_distance = _focus_distance * 1.25 + 1.0
	_lens.dof_blur_far_transition = _focus_distance * 1.2 + 4.0
	_lens.dof_blur_near_enabled = _focus_distance > 3.0
	_lens.dof_blur_near_distance = _focus_distance * 0.6
	_lens.dof_blur_near_transition = _focus_distance * 0.4
	_lens.dof_blur_amount = 0.10 * _focus_shown
