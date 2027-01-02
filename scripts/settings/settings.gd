## All player settings and the real numbers behind the graphics levels. Autoload name: Settings.
##
## Stored values live under "graphics/...", "controls/...", "audio/...", "game/...". Systems that render something read
## derived numbers with Settings.graphics(&"view_distance_m") and refresh on the graphics_changed signal.
extends Node

signal setting_changed(key: StringName, value: Variant)
## Fired once after a batch of graphics changes (preset or single slider).
signal graphics_changed()

enum Level { LOW, MEDIUM, HIGH, ULTRA, CUSTOM }

const PRESET_NAMES: PackedStringArray = ["LOW", "MEDIUM", "HIGH", "ULTRA", "CUSTOM"]

const DEFAULTS: Dictionary = {
	&"graphics/preset": 2,
	&"graphics/texture_quality": 2,
	&"graphics/shadow_quality": 2,
	&"graphics/shadow_distance": 2,
	&"graphics/view_distance": 2,
	&"graphics/vegetation_density": 2,
	&"graphics/water_quality": 2,
	&"graphics/effects_quality": 2,
	&"graphics/ambient_occlusion": 1,
	&"graphics/post_processing": 2,
	&"graphics/render_scale": 0.9,
	&"graphics/antialiasing": 2,
	&"graphics/bloom": true,
	&"graphics/motion_blur": false,
	&"graphics/depth_of_field": true,
	&"graphics/sun_shafts": true,
	&"graphics/fps_limit": 60,
	&"graphics/adaptive_resolution": false,
	&"graphics/show_fps": false,
	&"controls/look_sensitivity": 1.0,
	&"controls/aim_sensitivity": 0.6,
	&"controls/invert_y": false,
	&"controls/button_scale": 1.0,
	&"controls/button_opacity": 0.75,
	&"controls/joystick_scale": 1.0,
	&"controls/fixed_joystick": false,
	&"controls/left_handed": false,
	&"controls/vibration": true,
	&"controls/aim_assist": true,
	&"controls/force_touch_ui": false,
	&"controls/gyro_aim": false,
	# Moved and resized touch buttons: id -> [x, y, scale], see TouchLayout.
	&"controls/layout_hunter": {},
	&"controls/layout_dinosaur": {},
	&"audio/master": 1.0,
	&"audio/music": 0.7,
	&"audio/sfx": 1.0,
	&"audio/ambience": 0.9,
	&"audio/ui": 0.8,
	&"audio/voices": 1.0,
	&"game/language": "en",
	&"game/units_metric": true,
	&"game/tutorial_hints": true,
	&"game/camera_shake": 1.0,
	&"game/head_bob": 1.0,
}

## Keys changed together by a preset.
const PRESETS: Array[Dictionary] = [
	{&"texture_quality": 0, &"shadow_quality": 0, &"shadow_distance": 0, &"view_distance": 0, &"vegetation_density": 0,
		&"water_quality": 0, &"effects_quality": 0, &"ambient_occlusion": 0, &"post_processing": 0, &"render_scale": 0.65,
		&"antialiasing": 0, &"bloom": false, &"motion_blur": false, &"depth_of_field": false, &"sun_shafts": false},
	{&"texture_quality": 1, &"shadow_quality": 1, &"shadow_distance": 1, &"view_distance": 1, &"vegetation_density": 1,
		&"water_quality": 1, &"effects_quality": 1, &"ambient_occlusion": 0, &"post_processing": 1, &"render_scale": 0.8,
		&"antialiasing": 1, &"bloom": true, &"motion_blur": false, &"depth_of_field": false, &"sun_shafts": false},
	{&"texture_quality": 2, &"shadow_quality": 2, &"shadow_distance": 2, &"view_distance": 2, &"vegetation_density": 2,
		&"water_quality": 2, &"effects_quality": 2, &"ambient_occlusion": 1, &"post_processing": 2, &"render_scale": 0.9,
		&"antialiasing": 2, &"bloom": true, &"motion_blur": false, &"depth_of_field": true, &"sun_shafts": true},
	{&"texture_quality": 3, &"shadow_quality": 3, &"shadow_distance": 3, &"view_distance": 3, &"vegetation_density": 3,
		&"water_quality": 3, &"effects_quality": 3, &"ambient_occlusion": 2, &"post_processing": 3, &"render_scale": 1.0,
		&"antialiasing": 3, &"bloom": true, &"motion_blur": true, &"depth_of_field": true, &"sun_shafts": true},
]

## derived key -> [setting that drives it, value at LOW, MEDIUM, HIGH, ULTRA]
const TABLE: Dictionary = {
	# textures
	&"texture_mip_bias": [&"texture_quality", 1.6, 0.7, 0.0, -0.4],
	&"anisotropy": [&"texture_quality", 0, 1, 2, 3],
	&"terrain_detail": [&"texture_quality", 0, 1, 2, 3],
	# shadows
	&"shadow_atlas": [&"shadow_quality", 1024, 2048, 4096, 4096],
	&"shadow_filter": [&"shadow_quality", 0, 2, 3, 4],
	&"shadow_splits": [&"shadow_quality", 1, 2, 4, 4],
	&"vegetation_shadows": [&"shadow_quality", 0, 1, 2, 3],
	&"shadow_distance_m": [&"shadow_distance", 35.0, 70.0, 130.0, 220.0],
	# distances
	&"view_distance_m": [&"view_distance", 380.0, 650.0, 1050.0, 1700.0],
	&"lod_scale": [&"view_distance", 0.55, 0.8, 1.0, 1.45],
	&"mesh_lod_threshold": [&"view_distance", 4.0, 2.2, 1.2, 0.8],
	&"dinosaur_distance_m": [&"view_distance", 140.0, 200.0, 280.0, 400.0],
	&"max_dinosaurs": [&"view_distance", 9, 14, 20, 28],
	&"max_npcs": [&"view_distance", 6, 9, 13, 18],
	# vegetation
	&"vegetation_amount": [&"vegetation_density", 0.35, 0.6, 0.85, 1.0],
	&"grass_distance_m": [&"vegetation_density", 22.0, 40.0, 65.0, 105.0],
	# water
	&"water_level": [&"water_quality", 0, 1, 2, 3],
	# effects
	&"effects_amount": [&"effects_quality", 0.25, 0.5, 0.8, 1.0],
	&"effects_level": [&"effects_quality", 0, 1, 2, 3],
	# post
	&"post_level": [&"post_processing", 0, 1, 2, 3],
}

## True until the player has played once; quality and language were guessed.
var first_start: bool = true

var _values: Dictionary = {}
var _batch: int = 0
var _pending_graphics: bool = false
var _adaptive: AdaptiveResolution
var _overlay: PerfOverlay


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Localization.setup()
	_values = DEFAULTS.duplicate(true)
	_guess_first_values()
	Save.register(&"settings", self)
	Localization.apply(str(get_value(&"game/language")))
	setting_changed.connect(_on_setting_changed)
	apply_engine_graphics()
	_refresh_helpers.call_deferred()


## Values for a device that has never seen the game. Overwritten by the save when there is one.
func _guess_first_values() -> void:
	_write_preset(DeviceProfile.recommended_level())
	_values[&"game/language"] = Localization.system_language()
	_values[&"graphics/adaptive_resolution"] = OS.has_feature("mobile")


func get_value(key: StringName) -> Variant:
	return _values.get(key, DEFAULTS.get(key))


## Back to the value a fresh installation would have.
func reset_value(key: StringName) -> void:
	set_value(key, DEFAULTS[key].duplicate() if DEFAULTS[key] is Dictionary else DEFAULTS[key])


func set_value(key: StringName, value: Variant) -> void:
	if _values.get(key) == value:
		return
	_values[key] = value
	setting_changed.emit(key, value)
	if str(key).begins_with("graphics/"):
		if key != &"graphics/preset" and _batch == 0 and PRESETS[0].has(StringName(str(key).trim_prefix("graphics/"))):
			_values[&"graphics/preset"] = _matching_preset()
		_graphics_touched()
	Save.request_save()


## level: 0 LOW .. 3 ULTRA
func apply_preset(level: int) -> void:
	_batch += 1
	_write_preset(level)
	for k: StringName in PRESETS[level]:
		setting_changed.emit(StringName("graphics/" + k), _values[StringName("graphics/" + k)])
	_batch -= 1
	_graphics_touched()
	Save.request_save()


## Derived number for the current level, see TABLE. AO and toggles are plain settings.
func graphics(key: StringName) -> Variant:
	var row: Array = TABLE[key]
	var level: int = clampi(int(get_value(StringName("graphics/" + str(row[0])))), 0, 3)
	return row[level + 1]


## Settings that act on the engine directly. World, water, vegetation and post effects read graphics() themselves.
func apply_engine_graphics() -> void:
	var vp := get_tree().root
	vp.scaling_3d_scale = clampf(float(get_value(&"graphics/render_scale")), 0.4, 1.0)
	if _adaptive != null:
		_adaptive.reset()
	vp.texture_mipmap_bias = float(graphics(&"texture_mip_bias"))
	vp.anisotropic_filtering_level = int(graphics(&"anisotropy")) as Viewport.AnisotropicFiltering
	vp.mesh_lod_threshold = float(graphics(&"mesh_lod_threshold"))
	match int(get_value(&"graphics/antialiasing")):
		0:
			vp.msaa_3d = Viewport.MSAA_DISABLED
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
		1:
			vp.msaa_3d = Viewport.MSAA_DISABLED
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
		2:
			vp.msaa_3d = Viewport.MSAA_2X
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
		_:
			vp.msaa_3d = Viewport.MSAA_4X
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	RenderingServer.directional_shadow_atlas_set_size(int(graphics(&"shadow_atlas")), true)
	RenderingServer.directional_soft_shadow_filter_set_quality(int(graphics(&"shadow_filter")) as RenderingServer.ShadowQuality)
	RenderingServer.positional_soft_shadow_filter_set_quality(mini(int(graphics(&"shadow_filter")), 2) as RenderingServer.ShadowQuality)
	RenderingServer.global_shader_parameter_set(&"gfx_level", mini(int(get_value(&"graphics/preset")), 3))
	Engine.max_fps = int(get_value(&"graphics/fps_limit"))


func _on_setting_changed(key: StringName, value: Variant) -> void:
	match key:
		&"game/language":
			Localization.apply(str(value))
		&"graphics/show_fps", &"graphics/adaptive_resolution":
			_refresh_helpers()


## The frame counter and the resolution controller only exist while they are switched on.
func _refresh_helpers() -> void:
	var adaptive := bool(get_value(&"graphics/adaptive_resolution"))
	if adaptive and _adaptive == null:
		_adaptive = AdaptiveResolution.new()
		add_child(_adaptive)
	elif not adaptive and _adaptive != null:
		_adaptive.queue_free()
		_adaptive = null
		get_tree().root.scaling_3d_scale = clampf(float(get_value(&"graphics/render_scale")), 0.4, 1.0)
	var show := bool(get_value(&"graphics/show_fps"))
	if show and _overlay == null:
		_overlay = PerfOverlay.new()
		add_child(_overlay)
	elif not show and _overlay != null:
		_overlay.queue_free()
		_overlay = null


func save_state() -> Dictionary:
	var out: Dictionary = {}
	for k: StringName in _values:
		out[str(k)] = _values[k]
	return out


func load_state(data: Dictionary) -> void:
	first_start = first_start and data.is_empty()
	for k: String in data:
		var key := StringName(k)
		if DEFAULTS.has(key):
			_values[key] = type_convert(data[k], typeof(DEFAULTS[key]))


func _write_preset(level: int) -> void:
	_values[&"graphics/preset"] = level
	for k: StringName in PRESETS[level]:
		_values[StringName("graphics/" + k)] = PRESETS[level][k]


func _matching_preset() -> int:
	for i in PRESETS.size():
		var same := true
		for k: StringName in PRESETS[i]:
			if _values[StringName("graphics/" + k)] != PRESETS[i][k]:
				same = false
				break
		if same:
			return i
	return Level.CUSTOM


func _graphics_touched() -> void:
	if _pending_graphics:
		return
	_pending_graphics = true
	_flush_graphics.call_deferred()


func _flush_graphics() -> void:
	_pending_graphics = false
	apply_engine_graphics()
	graphics_changed.emit()
