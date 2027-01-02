## Base of the parts of the HUD: ignores the pointer, fades instead of popping and knows the camera.
class_name HudWidget
extends Control

var _fade: Tween
var _wanted: bool = true


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## Short fade; repeated calls with the same value cost nothing.
func set_shown(shown: bool, time: float = 0.22) -> void:
	if shown == _wanted and visible == shown:
		return
	_wanted = shown
	if _fade != null and _fade.is_valid():
		_fade.kill()
	if not is_inside_tree():
		visible = shown
		modulate.a = 1.0 if shown else 0.0
		return
	if shown:
		visible = true
	_fade = create_tween()
	_fade.tween_property(self, "modulate:a", 1.0 if shown else 0.0, time).set_trans(Tween.TRANS_SINE)
	if not shown:
		_fade.tween_callback(hide)


func camera() -> Camera3D:
	return get_viewport().get_camera_3d()


## Direction of view on the ground, radians: 0 = north (-Z), clockwise.
func heading() -> float:
	var c := camera()
	if c == null:
		return 0.0
	var f := -c.global_basis.z
	# Looking straight down leaves no horizontal part; the upper edge of the picture still points forward.
	if Vector2(f.x, f.z).length() < 0.05:
		f = c.global_basis.y
	return atan2(f.x, -f.z)


static func bearing(from: Vector3, to: Vector3) -> float:
	return atan2(to.x - from.x, -(to.z - from.z))


## Plate of the HUD: lighter than the menu panels, fades out to one side.
func draw_plate(rect: Rect2, left_strength: float = 0.62, right_strength: float = 0.0) -> void:
	var a := Color(Ui.INK, left_strength)
	var b := Color(Ui.INK, right_strength)
	draw_polygon(PackedVector2Array([rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]), PackedColorArray([a, b, b, a]))


## Text with a soft dark edge, readable on snow-white mist and black forest alike.
func draw_text(f: Font, at: Vector2, text: String, size_px: int, color: Color, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0) -> void:
	draw_string_outline(f, at, text, align, width, size_px, 5, Color(0, 0, 0, 0.42 * color.a))
	draw_string(f, at, text, align, width, size_px, color)
