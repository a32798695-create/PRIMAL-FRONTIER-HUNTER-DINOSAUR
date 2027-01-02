## Draws the touch controls. Only when something changed: an idle thumb costs nothing.
class_name TouchControlsView
extends Control

var controls: TouchControls


func _draw() -> void:
	if controls == null:
		return
	var opacity := float(Settings.get_value(&"controls/button_opacity"))
	_draw_stick(controls.stick, opacity)
	for b: TouchButton in controls.buttons.values():
		if b.fade <= 0.01:
			continue
		var o := opacity * b.fade
		# context buttons grow in, so that they are noticed without a flash
		var r := b.radius * (0.8 + 0.2 * b.fade)
		TouchArt.button(self, b.center, r, b.icon, b.press, o, b.cooldown_ratio(), b.active or b.latched, b.primary)
		if b.progress > 0.0:
			draw_arc(b.center, r + 9.0, -PI * 0.5, -PI * 0.5 + TAU * b.progress, 64, Color(Ui.AMBER_LIGHT, o + 0.2), 7.0, true)


func _draw_stick(s: TouchStick, opacity: float) -> void:
	var used := s.finger >= 0 or s.locked
	TouchArt.stick(self, s.center, s.radius, s.knob, opacity if used else opacity * 0.72, s.sprinting or s.locked)
	if s.lock_hint <= 0.0 and not s.locked:
		return
	# the arrow above the stick fills while the thumb goes up: let go at the top and the legs keep running
	var at := s.center + Vector2(0, -s.radius * TouchStick.LOCK_AT)
	var on := s.locked or s.lock_hint >= 1.0
	var tint := Color(Ui.AMBER_LIGHT if on else Ui.PARCHMENT, opacity * (1.0 if on else 0.35 + 0.5 * s.lock_hint))
	draw_circle(at, 34.0, Color(Ui.INK, 0.45 * opacity), true, -1.0, true)
	draw_arc(at, 33.0, -PI * 0.5, -PI * 0.5 + TAU * (1.0 if on else s.lock_hint), 40, tint, 3.0, true)
	var icon := Ui.icon(&"sprint")
	if icon != null:
		draw_texture_rect(icon, Rect2(at - Vector2(20, 20), Vector2(40, 40)), false, tint)
