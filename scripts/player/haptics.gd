## Vibration of the phone, all in one place so that the setting is respected. Needs the VIBRATE permission in the Android export.
class_name Haptics
extends RefCounted


static func enabled() -> bool:
	return PlayerInput.touch_active() and bool(Settings.get_value(&"controls/vibration"))


static func pulse(ms: int, strength: float) -> void:
	if enabled():
		Input.vibrate_handheld(ms, clampf(strength, 0.0, 1.0))


static func shot(d: WeaponData) -> void:
	pulse(int(lerpf(18.0, 75.0, clampf(d.recoil_pitch_deg / 7.5, 0.0, 1.0))), clampf(0.25 + d.recoil_pitch_deg * 0.1, 0.2, 1.0))


static func tick() -> void:
	pulse(9, 0.25)


static func hurt(amount: float) -> void:
	pulse(int(clampf(40.0 + amount * 4.0, 40.0, 260.0)), clampf(0.3 + amount * 0.02, 0.3, 1.0))
