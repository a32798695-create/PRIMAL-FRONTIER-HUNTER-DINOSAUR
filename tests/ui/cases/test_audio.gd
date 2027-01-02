## The sound table, the players and the mixers. Runs with the dummy audio driver.
extends UiTest

const UI_IDS := ["hover", "click", "back", "open", "close", "tab", "slider", "error", "buy", "equip", "coin", "toast", "level_up", "mission_accept", "mission_complete", "achievement", "unlock_mode"]


func test_every_file_exists_and_loops_loop() -> void:
	check(Audio.bank.entries.size() > 200, "sound table is filled")
	for e: SoundBank.Entry in Audio.bank.entries.values():
		for i: int in e.files.size():
			if not ResourceLoader.exists(e.files[i]):
				check(false, "missing file " + e.files[i])
		check(AudioServer.get_bus_index(e.bus) >= 0, "bus of %s" % e.id)
		if e.loop:
			check((e.stream(0) as AudioStreamOggVorbis).loop, "%s repeats" % e.id)


func test_ids_of_the_contract() -> void:
	var ids: PackedStringArray = []
	for id: String in UI_IDS:
		ids.append("ui." + id)
	for w: WeaponData in Db.weapons:
		for what: String in ["shot", "action", "raise", "empty", "insert" if w.reload_per_round else "reload"]:
			ids.append("%s.%s" % [w.sound_prefix, what])
	for d: DinosaurData in Db.dinosaurs:
		for what: String in ["idle", "alert", "roar", "attack", "hurt", "death", "step"]:
			ids.append("dino.%s.%s" % [d.id, what])
	for s: String in ["grass", "leaves", "dirt", "mud", "sand", "gravel", "rock", "water", "wood"]:
		ids.append("player.step." + s)
	for s: String in ["dirt", "rock", "wood", "water", "hide", "leaves"]:
		ids.append("weapon.impact." + s)
	for s: String in ["bite", "stomp", "eat", "drink", "splash", "leap", "tail_hit", "venom", "charge_hit"]:
		ids.append("dino.common." + s)
	for id: String in ids:
		check(Audio.has_sound(StringName(id)), "sound " + id)


func test_ids_used_by_scripts() -> void:
	var pattern := RegEx.create_from_string("(?:play_ui|play_2d|play_3d|attach_3d|play_music)(?:\\.bind)?\\(&\"([a-z0-9_.]+)\"")
	for path: String in _scripts("res://scripts"):
		for m: RegExMatch in pattern.search_all(FileAccess.get_file_as_string(path)):
			check(Audio.has_sound(StringName(m.get_string(1))), "%s asks for %s" % [path.get_file(), m.get_string(1)])


func test_voice_limits() -> void:
	Audio.voices.stop_all()
	for i: int in 12:
		Audio.play_2d(&"player.hurt")
		await seconds(0.02)
	var n := 0
	for id: String in Audio.voices.sounding():
		n += int(id == "player.hurt")
	check(n >= 1 and n <= Audio.bank.find(&"player.hurt").voices, "at most the allowed number at once, was %d" % n)
	Audio.voices.stop_all()


func test_volume_slider_reaches_the_bus() -> void:
	var bus := AudioServer.get_bus_index(&"Ambience")
	var before: Variant = Settings.get_value(&"audio/ambience")
	Settings.set_value(&"audio/ambience", 0.0)
	check(AudioServer.is_bus_mute(bus), "zero is silent")
	Settings.set_value(&"audio/ambience", 0.5)
	check(not AudioServer.is_bus_mute(bus) and absf(AudioServer.get_bus_volume_db(bus) + 9.93) < 0.1, "half the slider is 10 dB less")
	Settings.set_value(&"audio/ambience", before)


func test_music_changes() -> void:
	Audio.play_music(&"music.menu", 0.1)
	equal(Audio.music.current, &"music.menu", "menu piece")
	Audio.play_music(&"", 0.1)
	await seconds(0.2)
	equal(Audio.music.current, &"", "silence on request")


func _scripts(folder: String) -> PackedStringArray:
	var out := PackedStringArray()
	for d: String in DirAccess.get_directories_at(folder):
		out.append_array(_scripts(folder.path_join(d)))
	for f: String in DirAccess.get_files_at(folder):
		if f.ends_with(".gd"):
			out.append(folder.path_join(f))
	return out
