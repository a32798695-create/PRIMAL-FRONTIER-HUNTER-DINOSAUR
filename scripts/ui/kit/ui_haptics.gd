## Short vibrations of the phone, if the player wants them.
class_name UiHaptics
extends RefCounted


static func tap() -> void:
	_buzz(18, 0.35)


static func success() -> void:
	_buzz(45, 0.6)


static func heavy() -> void:
	_buzz(260, 1.0)


static func _buzz(milliseconds: int, strength: float) -> void:
	if OS.has_feature("mobile") and bool(Settings.get_value(&"controls/vibration")):
		Input.vibrate_handheld(milliseconds, strength)
