## Full-screen margin container that keeps its content clear of camera cut-outs and rounded corners.
class_name UiSafeArea
extends MarginContainer

## Design margin that is kept in addition: left, top, right, bottom.
@export var padding: Vector4 = Vector4(56, 36, 56, 36)


static func make(p_padding: Vector4 = Vector4(56, 36, 56, 36)) -> UiSafeArea:
	var s := UiSafeArea.new()
	s.padding = p_padding
	return s


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	get_viewport().size_changed.connect(refresh)
	refresh()


func refresh() -> void:
	var inset := insets(get_viewport())
	add_theme_constant_override(&"margin_left", int(maxf(padding.x, inset.x + 16.0)))
	add_theme_constant_override(&"margin_top", int(maxf(padding.y, inset.y + 8.0)))
	add_theme_constant_override(&"margin_right", int(maxf(padding.z, inset.z + 16.0)))
	add_theme_constant_override(&"margin_bottom", int(maxf(padding.w, inset.w + 8.0)))


## Unsafe border in interface units: left, top, right, bottom. Both long sides get the larger value, so that the layout
## does not jump when the phone is turned around.
static func insets(viewport: Viewport) -> Vector4:
	var window := Vector2(DisplayServer.window_get_size())
	if not OS.has_feature("mobile") or window.x < 1.0:
		return Vector4.ZERO
	var safe := Rect2(DisplayServer.get_display_safe_area())
	var scale := viewport.get_visible_rect().size / window
	var left := maxf(safe.position.x, 0.0) * scale.x
	var right := maxf(window.x - safe.end.x, 0.0) * scale.x
	var side := maxf(left, right)
	return Vector4(side, maxf(safe.position.y, 0.0) * scale.y, side, maxf(window.y - safe.end.y, 0.0) * scale.y)
