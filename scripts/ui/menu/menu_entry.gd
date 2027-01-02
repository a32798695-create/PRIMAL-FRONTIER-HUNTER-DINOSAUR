## One line of the main menu: icon, big capitals, and a remark that appears when the line is lit. Can show a lock with the
## savings progress for DINOSAUR MODE and a soft pulse when something new is waiting.
class_name MenuEntry
extends UiPressable

@export var text: String = ""
@export var icon_name: StringName = &""
@export var remark: String = "":
	set(value):
		remark = value
		queue_redraw()
@export var font_size: int = 45
@export var hero: bool = false:
	set(value):
		hero = value
		update_minimum_size()

var badge: int = 0:
	set(value):
		badge = value
		queue_redraw()
## >= 0 draws a lock and a savings bar.
var lock_ratio: float = -1.0:
	set(value):
		lock_ratio = value
		queue_redraw()
var lock_text: String = ""
## Something can be unlocked right now.
var glowing: bool = false:
	set(value):
		glowing = value
		set_process(value or hero)
		queue_redraw()

var _time: float = 0.0


static func make(p_text: String, p_icon: StringName, p_remark: String, action: Callable) -> MenuEntry:
	var e := MenuEntry.new()
	e.text = p_text
	e.icon_name = p_icon
	e.remark = p_remark
	e.pressed.connect(action)
	return e


func _ready() -> void:
	super()
	set_process(glowing or hero)


func _get_minimum_size() -> Vector2:
	return Vector2(560, 112 if hero else 71)


func _process(delta: float) -> void:
	_time += delta
	queue_redraw()


func _draw() -> void:
	if hero:
		_draw_hero()
	else:
		_draw_line()
	draw_set_transform(Vector2.ZERO)


func _draw_hero() -> void:
	push_scale(lerpf(1.0, 0.975, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var cut := Vector4(20, 0, 20, 0)
	var breathe := 0.5 + 0.5 * sin(_time * 1.8)
	var lift := hover_t * 0.55 + breathe * 0.06
	draw_plate(r, cut, Ui.AMBER.lerp(Ui.AMBER_LIGHT, 0.42 + lift).darkened(press_t * 0.2), Ui.AMBER.darkened(0.20 - lift * 0.25 + press_t * 0.2), Color(Ui.AMBER_LIGHT, 0.95), 2.0)
	var x := fmod(_time * 0.20, 1.7) * (r.size.x + 200.0) - 180.0
	var band := PackedVector2Array([Vector2(x + 60, 0), Vector2(x + 150, 0), Vector2(x + 90, r.size.y), Vector2(x, r.size.y)])
	for piece: PackedVector2Array in Geometry2D.intersect_polygons(band, UiPanelStyle.outline(r, cut)):
		draw_colored_polygon(piece, Color(1, 1, 1, 0.12))
	var ink := Color(0.085, 0.060, 0.025)
	draw_icon(Ui.icon(icon_name), Vector2(66, size.y * 0.5), 58, ink)
	var f := Ui.font(&"display")
	draw_string(f, Vector2(118, size.y * 0.5 + 12), tr(text).to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 62, ink)
	var tf := Ui.font(&"text_strong")
	var line := tr(remark)
	draw_string(tf, Vector2(120, size.y * 0.5 + 41), line, HORIZONTAL_ALIGNMENT_LEFT, size.x - 180, Ui.fit(tf, line, 22, size.x - 180), Color(ink, 0.82))
	draw_icon(Ui.icon(&"arrow_right"), Vector2(size.x - 42 + hover_t * 6.0, size.y * 0.5), 32, Color(ink, 0.85))
	if should_draw_focus():
		draw_focus(r)


func _draw_line() -> void:
	var hot := maxf(hover_t, press_t)
	var locked := lock_ratio >= 0.0 and not glowing
	var pulse := (0.5 + 0.5 * sin(_time * 2.6)) if glowing else 0.0
	if hot > 0.01:
		draw_fade(Rect2(0, 3, size.x, size.y - 6), Color(Ui.AMBER, 0.30 * hot + 0.12 * press_t))
	if glowing:
		draw_fade(Rect2(0, 3, size.x, size.y - 6), Color(Ui.AMBER_LIGHT, 0.10 + 0.16 * pulse), 0.25)
	draw_rect(Rect2(0, size.y * 0.5 - (size.y * 0.5 - 3) * maxf(hot, pulse * 0.7), 5, (size.y - 6) * maxf(hot, pulse * 0.7)), Ui.AMBER)
	var shift := hot * 12.0
	var color := Ui.PARCHMENT.lerp(Ui.AMBER_LIGHT, maxf(hot * 0.9, pulse))
	if locked:
		color = Ui.PARCHMENT_DIM.lerp(Ui.PARCHMENT, hot)
	var center := size.y * 0.5 - (8.0 if lock_ratio >= 0.0 else 0.0)
	draw_icon(Ui.icon(&"lock" if locked else icon_name), Vector2(42 + shift, center), 40, Color(color, 0.95) if hot > 0.3 or glowing else Color(Ui.AMBER, 0.92))
	var f := Ui.font(&"display")
	var caption := tr(text).to_upper()
	# A dark twin keeps the letters readable over a bright piece of forest.
	draw_string(f, Vector2(86 + shift, center + font_size * 0.335 + 2), caption, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, Color(0, 0, 0, 0.45))
	draw_string(f, Vector2(85 + shift, center + font_size * 0.335), caption, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
	var w := f.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	if badge > 0:
		var c := Vector2(85 + shift + w + 26, center - 12)
		draw_circle(c, 15, Ui.AMBER, true, -1.0, true)
		draw_string(Ui.font(&"number"), c + Vector2(-20, 8), str(mini(badge, 99)), HORIZONTAL_ALIGNMENT_CENTER, 40, 23, Ui.INK)
	if lock_ratio >= 0.0:
		_draw_savings(shift, center, glowing, pulse)
	elif remark != "" and hot > 0.01:
		var tf := Ui.font(&"text")
		var line := tr(remark)
		var left := 85 + shift + w + 24 + (30.0 if badge > 0 else 0.0)
		var room := size.x - left - 8.0
		var fs := Ui.fit(tf, line, 22, room, 17)
		if tf.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x <= room:
			draw_string(tf, Vector2(left, center + 8), line, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(Ui.PARCHMENT_DIM, hot))
	if should_draw_focus():
		draw_focus(Rect2(0, 3, size.x, size.y - 6))


func _draw_savings(shift: float, center: float, ready_now: bool, pulse: float) -> void:
	var left := 86.0 + shift
	var y := center + 25.0
	var bar := Rect2(left, y, 300.0, 6.0)
	draw_rect(bar.grow(1.0), Color(0, 0, 0, 0.45))
	draw_rect(bar, Color(Ui.PARCHMENT, 0.20))
	draw_rect(Rect2(bar.position, Vector2(bar.size.x * clampf(lock_ratio, 0.0, 1.0), bar.size.y)), Ui.AMBER.lerp(Ui.AMBER_LIGHT, pulse))
	var line := tr("Ready to unlock") if ready_now else lock_text
	draw_string(Ui.font(&"label"), Vector2(bar.end.x + 16, y + 11), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 21, Ui.AMBER_LIGHT if ready_now else Ui.PARCHMENT_DIM)
