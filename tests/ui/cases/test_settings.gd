extends UiTest


func test_device_profile() -> void:
	var table := {
		"Adreno (TM) 610": 0, "Adreno (TM) 619": 0, "Adreno (TM) 642L": 1, "Adreno (TM) 660": 2, "Adreno (TM) 710": 0, "Adreno (TM) 730": 2,
		"Adreno (TM) 740": 3, "Adreno (TM) 830": 3, "Mali-G52 MC2": 0, "Mali-G57": 0, "Mali-G68 MC4": 1, "Mali-G76": 1, "Mali-G78 MP14": 2,
		"Mali-G610": 2, "Mali-G715": 3, "Mali-G720 Immortalis MC12": 3, "Samsung Xclipse 940": 3, "Apple A17 Pro GPU": 3, "Apple A12 GPU": 1,
		"NVIDIA GeForce RTX 3060": 3, "PowerVR Rogue GE8320": 0, "Something new": -1,
	}
	for adapter: String in table:
		equal(DeviceProfile.level_for(adapter), table[adapter], adapter)


func test_presets_and_custom() -> void:
	for level in 4:
		Settings.apply_preset(level)
		equal(int(Settings.get_value(&"graphics/preset")), level, "preset")
		for k: StringName in Settings.PRESETS[level]:
			equal(Settings.get_value(StringName("graphics/" + k)), Settings.PRESETS[level][k], str(k))
	Settings.set_value(&"graphics/shadow_quality", 0)
	equal(int(Settings.get_value(&"graphics/preset")), Settings.Level.CUSTOM, "one changed value makes it custom")
	Settings.set_value(&"graphics/shadow_quality", 3)
	equal(int(Settings.get_value(&"graphics/preset")), 3, "back to ULTRA")
	Settings.apply_preset(2)


func test_engine_values() -> void:
	var root := get_tree().root
	Settings.apply_preset(0)
	await frames(2)
	equal(root.msaa_3d, Viewport.MSAA_DISABLED, "no MSAA on LOW")
	check(is_equal_approx(root.scaling_3d_scale, 0.65), "render scale on LOW")
	Settings.apply_preset(3)
	await frames(2)
	equal(root.msaa_3d, Viewport.MSAA_4X, "MSAA 4x on ULTRA")
	Settings.set_value(&"graphics/fps_limit", 30)
	await frames(2)
	equal(Engine.max_fps, 30, "frame limit")
	Settings.set_value(&"graphics/fps_limit", 60)
	Settings.apply_preset(2)


func test_language_and_overlay() -> void:
	Settings.set_value(&"game/language", "ru")
	equal(TranslationServer.get_locale(), "ru", "locale")
	Settings.set_value(&"game/language", "en")
	equal(TranslationServer.get_locale(), "en", "locale")
	Settings.set_value(&"graphics/show_fps", true)
	check(Settings.get_child_count() > 0, "overlay exists")
	Settings.set_value(&"graphics/show_fps", false)


func test_types_survive_saving() -> void:
	Settings.set_value(&"graphics/render_scale", 1.0)
	Save.save_now()
	Settings.load_state(((Save.call(&"_read") as Dictionary)["sections"] as Dictionary)["settings"])
	for key: StringName in Settings.DEFAULTS:
		equal(typeof(Settings.get_value(key)), typeof(Settings.DEFAULTS[key]), str(key))
	Settings.apply_preset(2)
