extends UiTest


func test_round_trip() -> void:
	Profile.add_coins(1234, &"test")
	Save.save_now()
	equal(Save.last_error, "", "no error")
	var data: Dictionary = Save.call(&"_read")
	equal(int(data["sections"]["profile"]["coins"]), Profile.coins, "coins on disk")
	check(Save.has_save(), "has_save")


func test_backup_is_used_when_the_file_is_damaged() -> void:
	Save.save_now()
	Profile.add_coins(10, &"test")
	Save.save_now()
	var expected := Profile.coins - 10
	var f := FileAccess.open(Save.SAVE_PATH, FileAccess.READ_WRITE)
	f.seek(200)
	f.store_string("#damage#")
	f.close()
	var data: Dictionary = Save.call(&"_read")
	equal(int(data["sections"]["profile"]["coins"]), expected, "coins from the backup")
	check(Save.recovered, "marked as recovered")
	check(FileAccess.file_exists(Save.DAMAGED_PATH), "damaged file is kept")
	# A damaged file must not overwrite the good backup.
	Save.save_now()
	check(bool(SaveFile.decode(FileAccess.get_file_as_string(Save.BACKUP_PATH))["intact"]), "backup still intact")


func test_truncated_and_empty_files() -> void:
	Save.save_now()
	var text := FileAccess.get_file_as_string(Save.SAVE_PATH)
	for broken: String in ["", "{", text.left(40), text.left(text.length() / 2), "\u0001\u0002garbage"]:
		check(not bool(SaveFile.decode(broken)["intact"]), "broken text is refused (%d characters)" % broken.length())
	check(bool(SaveFile.decode(text)["intact"]), "good text is accepted")


func test_plain_json_of_the_first_version() -> void:
	var old := JSON.stringify({"version": 1, "sections": {"profile": {"coins": 77}}})
	var result := SaveFile.decode(old)
	check(bool(result["intact"]), "accepted")
	equal(int(result["data"]["sections"]["profile"]["coins"]), 77, "coins")


func test_background_write() -> void:
	Profile.add_coins(5, &"test")
	var done: Array = [false]
	Save.saved.connect(func() -> void: done[0] = true, CONNECT_ONE_SHOT)
	await seconds(2.2)
	check(done[0], "written by itself")
	equal(int((Save.call(&"_read") as Dictionary)["sections"]["profile"]["coins"]), Profile.coins, "coins on disk")


func test_reset_keeps_settings() -> void:
	Settings.set_value(&"audio/music", 0.35)
	Profile.add_coins(900, &"test")
	UiState.mark_seen(&"classic_rifle")
	Save.reset_progress()
	equal(Profile.coins, 0, "coins are gone")
	check(UiState.is_new(&"classic_rifle"), "seen marks are gone")
	equal(Settings.get_value(&"audio/music"), 0.35, "settings stay")
	Settings.set_value(&"audio/music", 0.7)
