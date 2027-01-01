## Regenerates project.godot from code, so that the input map, layers, autoloads and shader globals stay readable.
## Usage: run it from an EMPTY temporary project (it writes res://out.godot), then copy the result over project.godot:
##   godot --headless --path /tmp/empty_project --script /abs/path/gen_project_settings.gd
extends SceneTree

const AUTOLOADS: Array = [
	["Events", "res://scripts/core/events.gd"],
	["Db", "res://scripts/core/db.gd"],
	["Save", "res://scripts/save/save_manager.gd"],
	["Settings", "res://scripts/settings/settings.gd"],
	["Climate", "res://scripts/world/climate.gd"],
	["WorldInfo", "res://scripts/core/world_info.gd"],
	["Profile", "res://scripts/progression/profile.gd"],
	["Missions", "res://scripts/progression/missions.gd"],
	["Achievements", "res://scripts/progression/achievements.gd"],
	["Audio", "res://scripts/audio/audio_manager.gd"],
	["PlayerInput", "res://scripts/player/player_input.gd"],
	["Fx", "res://scripts/core/fx.gd"],
	["Game", "res://scripts/core/game.gd"],
	["Router", "res://scripts/core/router.gd"],
]

const LAYERS: Array = [
	"world_static", "player", "dinosaurs", "hitbox", "npc", "interactable", "water", "projectile",
	"soft_vegetation", "camera_blocker", "trigger", "ragdoll_debris",
]


func _init() -> void:
	_put("application/config/name", "Primal Frontier: Hunter & Dinosaur")
	_put("application/config/description", "Open-world dinosaur hunting simulator with a playable dinosaur mode.")
	_put("application/config/version", "1.0.0")
	_put("application/run/main_scene", "res://scenes/main/boot.tscn")
	_put("application/config/features", PackedStringArray(["4.8", "Mobile"]))
	_put("application/boot_splash/bg_color", Color(0.027, 0.039, 0.035, 1))
	_put("application/boot_splash/image", "res://assets/ui/boot_splash.png")
	_put("application/boot_splash/minimum_display_time", 300)
	_put("application/config/icon", "res://icon.png")
	_put("application/config/quit_on_go_back", false)

	for a: Array in AUTOLOADS:
		_put("autoload/" + str(a[0]), "*" + str(a[1]))

	_put("audio/buses/default_bus_layout", "res://assets/audio/default_bus_layout.tres")
	_put("audio/general/3d_panning_strength", 0.9)

	_put("display/window/size/viewport_width", 1920)
	_put("display/window/size/viewport_height", 1080)
	_put("display/window/size/window_width_override", 1280)
	_put("display/window/size/window_height_override", 720)
	_put("display/window/size/mode", 0)
	_put("display/window/size/mode.mobile", 3)
	_put("display/window/stretch/mode", "canvas_items")
	_put("display/window/stretch/aspect", "expand")
	_put("display/window/handheld/orientation", 4)
	_put("display/window/energy_saving/keep_screen_on", true)

	_put("filesystem/import/blender/enabled", false)

	_put("physics/3d/physics_engine", "Jolt Physics")
	_put("physics/common/physics_ticks_per_second", 60)
	_put("physics/common/max_physics_steps_per_frame", 4)

	_put("rendering/renderer/rendering_method", "mobile")
	_put("rendering/renderer/rendering_method.mobile", "mobile")
	_put("rendering/textures/vram_compression/import_etc2_astc", true)
	_put("rendering/textures/vram_compression/import_s3tc_bptc", true)
	_put("rendering/occlusion_culling/use_occlusion_culling", true)
	_put("rendering/lights_and_shadows/directional_shadow/size", 4096)
	_put("rendering/lights_and_shadows/directional_shadow/size.mobile", 2048)
	_put("rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality.mobile", 2)
	_put("rendering/lights_and_shadows/positional_shadow/atlas_size", 2048)
	_put("rendering/lights_and_shadows/positional_shadow/atlas_size.mobile", 1024)
	_put("rendering/anti_aliasing/quality/msaa_3d", 1)
	_put("rendering/environment/defaults/default_clear_color", Color(0.05, 0.07, 0.06, 1))
	_put("rendering/shader_compiler/shader_cache/enabled", true)
	_put("rendering/rendering_device/fallback_to_opengl3", true)
	_put("rendering/limits/global_shader_variables/buffer_size", 65536)

	for i in LAYERS.size():
		_put("layer_names/3d_physics/layer_%d" % (i + 1), LAYERS[i])

	_globals()
	_inputs()
	_put("gui/theme/custom", "res://assets/ui/theme.tres")
	_put("internationalization/locale/fallback", "en")
	ProjectSettings.save_custom("res://out.godot")
	print("written res://out.godot")
	quit()


func _put(key: String, value: Variant) -> void:
	ProjectSettings.set_setting(key, value)


func _globals() -> void:
	# Written every frame (or on change) by scripts/world/climate.gd and the World scene. Any shader may read them.
	_global("wind_dir", "vec2", Vector2(0.8, 0.6))
	_global("wind_strength", "float", 0.35)
	_global("wind_gust", "float", 0.0)
	_global("wetness", "float", 0.0)
	_global("rain_intensity", "float", 0.0)
	_global("time_of_day", "float", 10.0)
	_global("sun_dir", "vec3", Vector3(0.4, 0.75, 0.5))
	_global("sun_color", "vec3", Vector3(1.0, 0.95, 0.85))
	_global("night_factor", "float", 0.0)
	_global("player_pos", "vec3", Vector3.ZERO)
	_global("grass_bender_0", "vec4", Vector4.ZERO)
	_global("grass_bender_1", "vec4", Vector4.ZERO)
	_global("grass_bender_2", "vec4", Vector4.ZERO)
	_global("grass_bender_3", "vec4", Vector4.ZERO)
	_global("world_size", "float", 2048.0)
	_global("gfx_level", "int", 2)
	_global("canopy_map", "sampler2D", "")


func _global(n: String, type: String, value: Variant) -> void:
	_put("shader_globals/" + n, {"type": type, "value": value})


func _inputs() -> void:
	_action("move_forward", [_key(KEY_W), _key(KEY_UP), _axis(JOY_AXIS_LEFT_Y, -1.0)], 0.15)
	_action("move_back", [_key(KEY_S), _key(KEY_DOWN), _axis(JOY_AXIS_LEFT_Y, 1.0)], 0.15)
	_action("move_left", [_key(KEY_A), _key(KEY_LEFT), _axis(JOY_AXIS_LEFT_X, -1.0)], 0.15)
	_action("move_right", [_key(KEY_D), _key(KEY_RIGHT), _axis(JOY_AXIS_LEFT_X, 1.0)], 0.15)
	_action("look_up", [_axis(JOY_AXIS_RIGHT_Y, -1.0)], 0.15)
	_action("look_down", [_axis(JOY_AXIS_RIGHT_Y, 1.0)], 0.15)
	_action("look_left", [_axis(JOY_AXIS_RIGHT_X, -1.0)], 0.15)
	_action("look_right", [_axis(JOY_AXIS_RIGHT_X, 1.0)], 0.15)
	_action("sprint", [_key(KEY_SHIFT), _joy(JOY_BUTTON_LEFT_STICK)])
	_action("crouch", [_key(KEY_C), _key(KEY_CTRL), _joy(JOY_BUTTON_B)])
	_action("jump", [_key(KEY_SPACE), _joy(JOY_BUTTON_A)])
	_action("fire", [_mouse(MOUSE_BUTTON_LEFT), _axis(JOY_AXIS_TRIGGER_RIGHT, 1.0)])
	_action("aim", [_mouse(MOUSE_BUTTON_RIGHT), _axis(JOY_AXIS_TRIGGER_LEFT, 1.0)])
	_action("reload", [_key(KEY_R), _joy(JOY_BUTTON_X)])
	_action("weapon_next", [_key(KEY_Q), _mouse(MOUSE_BUTTON_WHEEL_DOWN), _joy(JOY_BUTTON_Y)])
	_action("weapon_prev", [_mouse(MOUSE_BUTTON_WHEEL_UP)])
	_action("weapon_1", [_key(KEY_1)])
	_action("weapon_2", [_key(KEY_2)])
	_action("weapon_3", [_key(KEY_3)])
	_action("interact", [_key(KEY_E), _joy(JOY_BUTTON_RIGHT_SHOULDER)])
	_action("binoculars", [_key(KEY_B), _joy(JOY_BUTTON_DPAD_UP)])
	_action("flashlight", [_key(KEY_F), _joy(JOY_BUTTON_DPAD_DOWN)])
	_action("map", [_key(KEY_M), _joy(JOY_BUTTON_BACK)])
	_action("journal", [_key(KEY_J), _key(KEY_TAB)])
	_action("pause", [_key(KEY_ESCAPE), _joy(JOY_BUTTON_START)])
	# Dinosaur mode shares movement, sprint, jump, interact; these are its own verbs.
	_action("dino_attack", [_mouse(MOUSE_BUTTON_LEFT), _axis(JOY_AXIS_TRIGGER_RIGHT, 1.0)])
	_action("dino_ability_1", [_mouse(MOUSE_BUTTON_RIGHT), _joy(JOY_BUTTON_X)])
	_action("dino_ability_2", [_key(KEY_Q), _joy(JOY_BUTTON_Y)])
	_action("dino_roar", [_key(KEY_R), _joy(JOY_BUTTON_DPAD_UP)])
	_action("dino_sense", [_key(KEY_F), _joy(JOY_BUTTON_DPAD_DOWN)])
	_action("debug_overlay", [_key(KEY_F3)])
	_action("debug_coins", [_key(KEY_F9)])


func _action(n: String, events: Array, deadzone := 0.2) -> void:
	_put("input/" + n, {"deadzone": deadzone, "events": events})


func _key(code: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.device = -1
	return e


func _mouse(button: MouseButton) -> InputEventMouseButton:
	var e := InputEventMouseButton.new()
	e.button_index = button
	e.device = -1
	return e


func _joy(button: JoyButton) -> InputEventJoypadButton:
	var e := InputEventJoypadButton.new()
	e.button_index = button
	e.device = -1
	return e


func _axis(axis: JoyAxis, value: float) -> InputEventJoypadMotion:
	var e := InputEventJoypadMotion.new()
	e.axis = axis
	e.axis_value = value
	e.device = -1
	return e
