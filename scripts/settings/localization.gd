## Languages of the game. English source text is the key, so only the other languages need a table.
class_name Localization
extends RefCounted

## locale -> name in its own language.
const LANGUAGES: Dictionary = {"en": "English", "ru": "Русский"}
const TABLES: PackedStringArray = ["res://data/ui/translations.ru.translation"]


static func setup() -> void:
	for path in TABLES:
		if ResourceLoader.exists(path):
			TranslationServer.add_translation(load(path) as Translation)


static func apply(locale: String) -> void:
	TranslationServer.set_locale(locale if LANGUAGES.has(locale) else "en")


## Language of the phone when the game speaks it, otherwise English.
static func system_language() -> String:
	var locale := OS.get_locale_language()
	return locale if LANGUAGES.has(locale) else "en"
