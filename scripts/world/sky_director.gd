## Light of the world: turns Climate into sun, moon, sky dome, ambient light and fog.
## The dome is drawn every frame; the ambient sky (reflections, sky light) is refreshed only when it has visibly changed.
class_name SkyDirector
extends Node3D

const AIR_W := 24
const AIR_H := 64
const AIR_D := 48
const SUN_LOW := -14.0
const SUN_HIGH := 70.0
const SUN_POWER := 1.6
const SHARED: Array[StringName] = [&"sun_slice", &"sun_way", &"moon_way", &"night_share", &"cloud_light", &"cloud_shade", &"cover", &"storm_dark", &"drift",
	&"haze_color", &"haze_amount", &"flash", &"night_zenith", &"night_horizon"]
const SUN_STRENGTH := 2.35
const MOON_COLOR := Color(0.56, 0.70, 1.0)
const MOON_STRENGTH := 0.20
const DOME_RADIUS := 100.0
const AMBIENT := 1.45

var light: DirectionalLight3D
var environment: Environment
## Linear colours other systems may read: direct light, sky light on level ground, air at the horizon.
var direct_color := Color.WHITE
var ambient_color := Color.GRAY
var air_color := Color.GRAY
## 0..1, how much of the sun or moon gets through the clouds.
var clear_share: float = 1.0
var flash: float = 0.0

var _dome: MeshInstance3D
var _dome_mat: ShaderMaterial
var _sky_mat: ShaderMaterial
var _light_table: Image
var _stale: float = INF
var _last_slice: float = -1.0
var _last_cover: float = -1.0
var _drift := Vector2.ZERO
var _clock: float = 0.0
var _strike_age: float = INF
var _strike_power: float = 0.0
var _pending: Dictionary[StringName, Variant] = {}


func _ready() -> void:
	_light_table = load("res://data/world/sky_light.res")
	_dome_mat = ShaderMaterial.new()
	_dome_mat.shader = load("res://assets/shaders/environment/sky_dome.gdshader")
	_dome_mat.render_priority = 100
	_sky_mat = ShaderMaterial.new()
	_sky_mat.shader = load("res://assets/shaders/environment/sky_ambient.gdshader")
	var air := _volume("air")
	var haze := _volume("haze")
	for m: ShaderMaterial in [_dome_mat, _sky_mat]:
		m.set_shader_parameter(&"air_map", air)
		m.set_shader_parameter(&"haze_map", haze)
		m.set_shader_parameter(&"cloud_map", load("res://assets/textures/environment/sky/clouds.png"))
	_dome_mat.set_shader_parameter(&"moon_map", load("res://assets/textures/environment/sky/moon.png"))
	var ball := SphereMesh.new()
	ball.radius = DOME_RADIUS
	ball.height = DOME_RADIUS * 2.0
	ball.radial_segments = 32
	ball.rings = 16
	ball.material = _dome_mat
	_dome = MeshInstance3D.new()
	_dome.mesh = ball
	_dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_dome.custom_aabb = AABB(Vector3.ONE * -50000.0, Vector3.ONE * 100000.0)
	_dome.ignore_occlusion_culling = true
	add_child(_dome)
	light = DirectionalLight3D.new()
	light.name = "SunMoon"
	light.shadow_enabled = true
	light.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(light)
	_make_environment()
	Climate.lightning.connect(_on_lightning)
	apply_graphics()
	refresh(0.0)
	_push_ambient()


func apply_graphics() -> void:
	match int(Settings.graphics(&"shadow_splits")):
		1:
			light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
		2:
			light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		_:
			light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	light.directional_shadow_max_distance = Settings.graphics(&"shadow_distance_m")
	light.directional_shadow_split_1 = 0.09
	light.directional_shadow_split_2 = 0.25
	light.directional_shadow_split_3 = 0.55
	light.directional_shadow_blend_splits = int(Settings.graphics(&"shadow_splits")) == 4
	light.directional_shadow_fade_start = 0.85
	light.shadow_bias = 0.06
	light.shadow_normal_bias = 1.6
	light.shadow_blur = 1.0
	environment.glow_enabled = Settings.get_value(&"graphics/bloom")


func _process(delta: float) -> void:
	_strike_age += delta
	flash = Lightning.pulse(_strike_age) * _strike_power
	environment.ambient_light_energy = AMBIENT + flash * 2.6
	refresh(delta)
	_stale += delta
	if _stale > 4.0 or absf(_slice() - _last_slice) > 0.012 or absf(Climate.clouds - _last_cover) > 0.06:
		_push_ambient()


## The bolt itself, and for a moment cold light from everywhere. Close strokes are brighter.
func _on_lightning(at: Vector3, strength: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var eye := cam.global_position
	_strike_age = 0.0
	_strike_power = strength * clampf(1.25 - eye.distance_to(at) / 1400.0, 0.35, 1.0)
	Lightning.strike(self, Vector3(at.x, WorldInfo.height(at.x, at.z), at.z), eye, strength)


## Recomputes everything from the state of Climate.
func refresh(delta: float) -> void:
	_clock += delta
	var wind := Climate.wind_dir * (0.0012 + 0.0035 * Climate.wind_strength)
	_drift += wind * delta
	var sun := Climate.sun_direction()
	var moon := Climate.moon_direction()
	var height := rad_to_deg(asin(sun.y))
	var slice := _slice()
	var sun_raw := _table(slice, 0)
	var dome := _table(slice, 1)
	var night := smoothstep(0.0, -11.0, height)
	var c := Climate.clouds
	var closed := smoothstep(0.5, 1.0, c)
	clear_share = lerpf(1.0, 0.10, closed) * (1.0 - 0.5 * Climate.storm) * (1.0 - 0.55 * Climate.fog)

	# direct light: sun by day, moon by night, never both, faded to nothing while they trade places
	var grey := sun_raw.get_luminance()
	var warm := sun_raw.lerp(Color(grey, grey, grey), 0.18) * SUN_STRENGTH * smoothstep(-1.5, 3.0, height)
	var moon_up := smoothstep(-5.0, -9.0, height) * smoothstep(0.02, 0.16, moon.y)
	var by_moon := height < -4.0
	direct_color = (MOON_COLOR.srgb_to_linear() * (MOON_STRENGTH * moon_up) if by_moon else warm) * clear_share
	var power := maxf(maxf(direct_color.r, direct_color.g), maxf(direct_color.b, 0.0001))
	light.light_color = Color(direct_color.r / power, direct_color.g / power, direct_color.b / power).linear_to_srgb()
	light.light_energy = power
	light.visible = power > 0.002
	light.shadow_opacity = 1.0
	var way := moon if by_moon else sun
	way.y = maxf(way.y, 0.035)
	light.basis = Basis.looking_at(-way.normalized(), Vector3.UP if absf(way.y) < 0.99 else Vector3.FORWARD)
	light.light_angular_distance = 0.0

	# sky light and clouds
	var day_light := Color(dome.r, dome.g, dome.b)
	ambient_color = day_light + Color(0.012, 0.018, 0.034) * night
	var cloud_sun := warm * lerpf(0.62, 0.30, closed) + MOON_COLOR.srgb_to_linear() * (0.05 * moon_up)
	var mean := day_light.get_luminance()
	var cloud_shade := day_light.lerp(Color(mean, mean, mean) * 1.25, 0.55) * lerpf(1.25, 1.05, closed) + Color(0.008, 0.011, 0.018) * night
	var horizon := day_light.lerp(warm * 0.20 + Color(mean, mean, mean) * 0.4, 0.32)
	air_color = horizon * lerpf(1.35, 1.0, closed) + Color(0.010, 0.015, 0.026) * night
	var params: Dictionary[StringName, Variant] = {
		&"sun_slice": slice,
		&"sun_way": sun,
		&"moon_way": moon,
		&"night_share": night,
		&"night_zenith": Vector3(0.0065, 0.0105, 0.0235),
		&"night_horizon": Vector3(0.016, 0.024, 0.041),
		&"cloud_light": _v(cloud_sun),
		&"cloud_shade": _v(cloud_shade),
		&"cover": c,
		&"storm_dark": Climate.storm * 0.55 + maxf(c - 0.8, 0.0),
		&"drift": _drift,
		&"haze_color": _v(air_color),
		&"haze_amount": clampf(0.18 + Climate.fog * 1.2 + Climate.rain * 0.5, 0.0, 1.0),
		&"flash": flash,
	}
	for k: StringName in SHARED:
		_dome_mat.set_shader_parameter(k, params[k])
	_dome_mat.set_shader_parameter(&"clock", fmod(_clock, 1000.0))
	_dome_mat.set_shader_parameter(&"star_light", smoothstep(-4.0, -12.0, height) * (1.0 - closed))
	_dome_mat.set_shader_parameter(&"moon_light", smoothstep(2.0, -6.0, height))
	_dome_mat.set_shader_parameter(&"sky_turn", Climate.time_of_day / 24.0 * TAU)
	_dome_mat.set_shader_parameter(&"sun_disc", _v(sun_raw * 9.0 * (1.0 - closed)))
	_pending = params
	RenderingServer.global_shader_parameter_set(&"sun_color", _v(direct_color))

	# air
	var f := Climate.fog
	environment.fog_density = 0.00042 + 0.022 * f * f * f + 0.0022 * Climate.rain + 0.0005 * c * c
	environment.fog_light_color = Color(air_color.r, air_color.g, air_color.b).linear_to_srgb()
	environment.fog_light_energy = 1.0
	environment.fog_aerial_perspective = lerpf(0.75, 0.15, clampf(f + Climate.rain * 0.5, 0.0, 1.0))
	environment.fog_sun_scatter = 0.10 * clear_share * smoothstep(-1.0, 6.0, height)


func _push_ambient() -> void:
	_stale = 0.0
	_last_slice = _slice()
	_last_cover = Climate.clouds
	for k: StringName in SHARED:
		_sky_mat.set_shader_parameter(k, _pending[k])
	var bounce := direct_color * (maxf(light.basis.z.y, 0.0) * 0.085) + ambient_color * 0.10
	_sky_mat.set_shader_parameter(&"ground_bounce", Vector3(bounce.r * 1.05, bounce.g, bounce.b * 0.62))


func _make_environment() -> void:
	environment = Environment.new()
	var sky := Sky.new()
	sky.sky_material = _sky_mat
	sky.process_mode = Sky.PROCESS_MODE_REALTIME
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	environment.sky = sky
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.BLACK
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.ambient_light_sky_contribution = 1.0
	environment.ambient_light_energy = AMBIENT
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	environment.tonemap_exposure = 1.2
	environment.tonemap_agx_contrast = 1.5
	environment.fog_enabled = true
	environment.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	environment.glow_intensity = 0.55
	environment.glow_bloom = 0.04
	environment.glow_hdr_threshold = 0.95
	environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	environment.adjustment_enabled = true
	environment.adjustment_contrast = 1.06
	environment.adjustment_saturation = 1.08
	var node := WorldEnvironment.new()
	node.name = "Environment"
	node.environment = environment
	add_child(node)


func _slice() -> float:
	var h := rad_to_deg(asin(Climate.sun_direction().y))
	return pow(clampf((h - SUN_LOW) / (SUN_HIGH - SUN_LOW), 0.0, 1.0), 1.0 / SUN_POWER)


func _table(slice: float, row: int) -> Color:
	var x := slice * (AIR_D - 1)
	var i := mini(int(x), AIR_D - 2)
	return _light_table.get_pixel(i, row).lerp(_light_table.get_pixel(i + 1, row), x - i)


func _volume(id: String) -> ImageTexture3D:
	var all: Image = load("res://data/world/sky_%s.res" % id)
	var slices: Array[Image] = []
	for s in AIR_D:
		slices.append(all.get_region(Rect2i(0, s * AIR_H, AIR_W, AIR_H)))
	var tex := ImageTexture3D.new()
	tex.create(Image.FORMAT_RGBAH, AIR_W, AIR_H, AIR_D, false, slices)
	return tex


func _v(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)
