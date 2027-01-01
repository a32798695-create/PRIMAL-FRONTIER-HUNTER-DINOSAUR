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


static var _torn: Dictionary = {}


## Plate with an irregular, torn outline: the signature of the dinosaur side of the game. The same seed gives the same
## shape. Shapes are cached per size because triangulating them every frame would be a waste.
static func torn_plate(c: CanvasItem, rect: Rect2, seed_value: int, top: Color, bottom: Color, edge: Color, edge_width: float = 1.5, roughness: float = 5.0) -> void:
	var shape := torn_outline(rect.size, seed_value, roughness)
	var moved := PackedVector2Array()
	var colors := PackedColorArray()
	for p in shape:
		moved.append(p + rect.position)
		colors.append(top.lerp(bottom, clampf(p.y / maxf(rect.size.y, 1.0), 0.0, 1.0)))
	c.draw_polygon(moved, colors)
	if edge.a > 0.0:
		moved.append(moved[0])
		c.draw_polyline(moved, edge, edge_width, true)


static func torn_outline(size: Vector2, seed_value: int, roughness: float) -> PackedVector2Array:
	var key := Vector4i(int(size.x), int(size.y), seed_value, int(roughness * 10.0))
	if _torn.has(key):
		return _torn[key]
	if _torn.size() > 256:
		_torn.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value * 7919 + 13
	var out := PackedVector2Array()
	var corners: Array[Vector2] = [Vector2(0, 0), Vector2(size.x, 0), size, Vector2(0, size.y)]
	for side in 4:
		var a := corners[side]
		var b := corners[(side + 1) % 4]
		var along := (b - a).normalized()
		var inward := Vector2(-along.y, along.x)
		var length := a.distance_to(b)
		var at := rng.randf_range(4.0, 10.0)
		while at < length - 8.0:
			out.append(a + along * at + inward * rng.randf_range(0.0, roughness * 0.45))
			at += rng.randf_range(16.0, 46.0)
			# Now and then a claw has ripped a small notch out of the edge.
			if rng.randf() < 0.22 and at < length - 26.0 and length > 90.0:
				var depth := rng.randf_range(0.8, 1.8) * roughness
				out.append(a + along * at + inward * rng.randf_range(0.0, 1.0))
				out.append(a + along * (at + 4.0) + inward * depth)
				out.append(a + along * (at + 9.0) + inward * rng.randf_range(0.0, 1.5))
				at += rng.randf_range(18.0, 34.0)
	_torn[key] = out
	return out
