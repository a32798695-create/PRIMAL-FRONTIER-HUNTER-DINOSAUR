## Look of the on-screen controls: dark glass discs with a thin ring, amber while pressed. Draw calls only, so the touch
## controls of the game and the preview in the settings look the same.
class_name TouchArt
extends RefCounted


## cooldown: 0 ready .. 1 just used. active: a toggle that is on (crouch, flashlight, aim).
static func button(c: CanvasItem, center: Vector2, radius: float, icon: StringName, pressed: float = 0.0, opacity: float = 0.75, cooldown: float = 0.0, active: bool = false, primary: bool = false) -> void:
	var r := radius * (1.0 - pressed * 0.07)
	var glass := Color(Ui.INK, 0.46 * opacity).lerp(Color(Ui.AMBER_DEEP, 0.75 * opacity), maxf(pressed, 0.55 if active else 0.0))
	c.draw_circle(center, r, glass, true, -1.0, true)
	var ring := Color(Ui.PARCHMENT, 0.50 * opacity).lerp(Color(Ui.AMBER_LIGHT, opacity), maxf(pressed, 1.0 if active else 0.0))
	c.draw_arc(center, r - 1.5, 0.0, TAU, 56, ring, 3.0 if primary else 2.0, true)
	if primary:
		# Four notches make the main button findable without looking.
		for i in 4:
			var d := Vector2.from_angle(PI * 0.25 + i * PI * 0.5)
			c.draw_line(center + d * (r - 5.0), center + d * (r - 15.0), ring, 3.0, true)
	var tint := Color(Ui.PARCHMENT, minf(opacity + 0.15, 1.0)).lerp(Color(Ui.AMBER_LIGHT, 1.0), maxf(pressed, 0.8 if active else 0.0))
	if cooldown > 0.0:
		tint.a *= 0.38
	var texture := Ui.icon(icon)
	if texture != null:
		var s := r * 1.12
		c.draw_texture_rect(texture, Rect2(center - Vector2.ONE * s * 0.5, Vector2.ONE * s), false, tint)
	if cooldown > 0.0:
		c.draw_arc(center, r - 5.0, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - cooldown), 56, Color(Ui.AMBER, opacity), 5.0, true)


## knob: -1..1. sprinting: pushed past the rim.
static func stick(c: CanvasItem, center: Vector2, radius: float, knob: Vector2 = Vector2.ZERO, opacity: float = 0.75, sprinting: bool = false) -> void:
	c.draw_circle(center, radius, Color(Ui.INK, 0.30 * opacity), true, -1.0, true)
	var ring := Color(Ui.AMBER_LIGHT, opacity) if sprinting else Color(Ui.PARCHMENT, 0.42 * opacity)
	c.draw_arc(center, radius - 1.5, 0.0, TAU, 72, ring, 2.5, true)
	for i in 4:
		var d := Vector2.from_angle(i * PI * 0.5)
		var side := Vector2(-d.y, d.x)
		var tip := center + d * radius * 0.84
		c.draw_polyline(PackedVector2Array([tip - d * 9.0 + side * 9.0, tip, tip - d * 9.0 - side * 9.0]), Color(Ui.PARCHMENT, 0.40 * opacity), 2.0, true)
	var at := center + knob * radius * 0.62
	c.draw_circle(at, radius * 0.42, Color(Ui.PARCHMENT, 0.30 * opacity).lerp(Color(Ui.AMBER, 0.5 * opacity), knob.length()), true, -1.0, true)
	c.draw_arc(at, radius * 0.42, 0.0, TAU, 48, Color(Ui.PARCHMENT, 0.75 * opacity), 2.0, true)
