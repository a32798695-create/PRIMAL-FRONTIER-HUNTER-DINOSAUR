## Russian is complete: every text of the data files has a translation, placeholders match, and the fonts can draw every letter.
## Texts in scripts are checked by tools/ui/strings.py, which reads the source code.
extends UiTest

const TABLE := "res://data/ui/translations.csv"
const FONTS: Array[StringName] = [&"display", &"label", &"text", &"number"]


func _rows() -> Array[PackedStringArray]:
	var out: Array[PackedStringArray] = []
	var file := FileAccess.open(TABLE, FileAccess.READ)
	if file == null:
		return out
	file.get_csv_line()
	while not file.eof_reached():
		var row := file.get_csv_line()
		if row.size() >= 2:
			out.append(row)
	return out


func test_table_is_complete() -> void:
	var russian := load(Localization.TABLES[0]) as Translation
	check(russian != null, "the Russian table is imported")
	if russian == null:
		return
	var rows := _rows()
	check(rows.size() > 900, "the table has %d rows" % rows.size())
	var marks := RegEx.create_from_string("%[-+0-9.]*[sdf%]")
	for row: PackedStringArray in rows:
		var translated := str(russian.get_message(row[0]))
		check(translated != "", "nothing for: %s" % row[0].left(60))
		var mine: Array = marks.search_all(row[0]).map(func(m: RegExMatch) -> String: return m.get_string())
		var theirs: Array = marks.search_all(translated).map(func(m: RegExMatch) -> String: return m.get_string())
		mine.sort()
		theirs.sort()
		check(mine == theirs, "placeholders differ: %s" % row[0].left(60))


func test_data_texts() -> void:
	var russian := load(Localization.TABLES[0]) as Translation
	if russian == null:
		return
	var all: Array = []
	all.append_array(Db.weapons)
	all.append_array(Db.dinosaurs)
	all.append_array(Db.territories)
	all.append_array(Db.missions)
	all.append_array(Db.achievements)
	for r: Resource in all:
		for field: StringName in [&"display_name", &"title", &"description"]:
			var text: Variant = r.get(field)
			if text is String and text != "":
				check(str(russian.get_message(text)) != "", "%s has no Russian %s" % [r.resource_path.get_file(), field])


func test_fonts_have_every_letter() -> void:
	var letters := {}
	for row: PackedStringArray in _rows():
		for text: String in [row[0], row[1], row[1].to_upper()]:
			for c: String in text:
				letters[c] = true
	letters.erase("\n")
	for role: StringName in FONTS:
		var font := Ui.font(role)
		var missing := ""
		for c: String in letters:
			if not font.has_char(c.unicode_at(0)):
				missing += c
		check(missing == "", "%s cannot draw: %s" % [role, missing])


func test_switching_the_language() -> void:
	var before := TranslationServer.get_locale()
	Localization.apply("ru")
	equal(Ui.tr_static("Settings"), "Настройки", "Russian is used at once")
	Localization.apply("en")
	equal(Ui.tr_static("Settings"), "Settings", "and English again")
	TranslationServer.set_locale(before)
