## Ornamental divider: a hairline that fades out, with a small diamond at its strong end.
class_name UiRule
extends Control

@export var color: Color = Ui.AMBER
@export var centered: bool = false


func _init() -> void:
	custom_minimum_size = Vector2(0, 14)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mouse_filter = Control.MOUSE_FILTER_IGNORE


static func make(p_centered: bool = false, p_color: Color = Ui.AMBER) -> UiRule:
	var r := UiRule.new()
	r.centered = p_centered
	r.color = p_color
	return r


func _draw() -> void:
	var y := size.y * 0.5
	var clear := Color(color, 0.0)
	var strong := Color(color, 0.75)
	if centered:
		var c := size.x * 0.5
		draw_polyline_colors(PackedVector2Array([Vector2(0, y), Vector2(c - 14, y)]), PackedColorArray([clear, strong]), 1.5, true)
		draw_polyline_colors(PackedVector2Array([Vector2(c + 14, y), Vector2(size.x, y)]), PackedColorArray([strong, clear]), 1.5, true)
		_diamond(Vector2(c, y))
	else:
		draw_polyline_colors(PackedVector2Array([Vector2(16, y), Vector2(size.x, y)]), PackedColorArray([strong, clear]), 1.5, true)
		_diamond(Vector2(6, y))


func _diamond(c: Vector2) -> void:
	draw_colored_polygon(PackedVector2Array([c + Vector2(0, -5), c + Vector2(5, 0), c + Vector2(0, 5), c + Vector2(-5, 0)]), color)
