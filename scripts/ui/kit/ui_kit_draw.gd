## Drawing helpers shared by controls that are not buttons.
class_name UiKitDraw
extends RefCounted


## Corner brackets around the focused control.
static func focus(c: CanvasItem, rect: Rect2, strength: float = 1.0) -> void:
	var r := rect.grow(6.0)
	var n := minf(18.0, minf(r.size.x, r.size.y) * 0.3)
	var color := Color(Ui.AMBER_LIGHT, strength)
	for corner: Array in [[r.position, Vector2(1, 1)], [Vector2(r.end.x, r.position.y), Vector2(-1, 1)], [r.end, Vector2(-1, -1)], [Vector2(r.position.x, r.end.y), Vector2(1, -1)]]:
		var at: Vector2 = corner[0]
		var d: Vector2 = corner[1]
		c.draw_polyline(PackedVector2Array([at + Vector2(d.x * n, 0), at, at + Vector2(0, d.y * n)]), color, 2.5, true)


## Thin bar with slanted ends, the basic gauge of the HUD.
static func gauge(c: CanvasItem, rect: Rect2, ratio: float, color: Color, back: Color = Color(0, 0, 0, 0.45), slant: float = 6.0) -> void:
	c.draw_colored_polygon(slanted(rect, 1.0, slant), back)
	if ratio > 0.002:
		c.draw_colored_polygon(slanted(rect, clampf(ratio, 0.0, 1.0), slant), color)


static func slanted(rect: Rect2, ratio: float, slant: float) -> PackedVector2Array:
	var s := minf(slant, rect.size.y)
	var w := maxf(rect.size.x * ratio, s + 1.0)
	return PackedVector2Array([rect.position + Vector2(s, 0), rect.position + Vector2(w, 0), rect.position + Vector2(w - s, rect.size.y), rect.position + Vector2(0, rect.size.y)])


static func ring(c: CanvasItem, center: Vector2, radius: float, width: float, from: float, to: float, color: Color) -> void:
	if absf(to - from) > 0.001:
		c.draw_arc(center, radius, from, to, maxi(int(absf(to - from) * radius / 5.0), 6), color, width, true)
