## "Field glass" plate: two chamfered corners, a soft vertical light, a hairline on the upper edge, faint contour lines and
## optional brass corner brackets. Used by the theme for every panel, card and button of the game.
@tool
class_name UiPanelStyle
extends StyleBox

@export var fill: Color = Color(0.058, 0.082, 0.070, 0.86)
## Added on top of fill, strongest at the upper edge.
@export var sheen: Color = Color(1.0, 0.95, 0.82, 0.07)
@export var border: Color = Color(0.937, 0.902, 0.824, 0.16)
@export var border_width: float = 1.5
## Size of the cut corners in pixels: top left, top right, bottom right, bottom left.
@export var chamfer: Vector4 = Vector4(16.0, 0.0, 16.0, 0.0)
@export var topo: Texture2D
@export var topo_alpha: float = 0.05
@export var topo_color: Color = Color(0.937, 0.902, 0.824, 1.0)
@export var shadow_size: float = 18.0
@export var shadow_alpha: float = 0.35
## Short brackets at the two square corners.
@export var bracket: Color = Color(0.878, 0.635, 0.290, 0.0)
@export var bracket_length: float = 18.0
## Vertical bar at the left edge, 0 = none.
@export var accent_width: float = 0.0
@export var accent: Color = Color(0.878, 0.635, 0.290, 1.0)
@export var expand: float = 0.0


func _draw(ci: RID, rect: Rect2) -> void:
	var r := rect.grow(expand)
	if r.size.x < 2.0 or r.size.y < 2.0:
		return
	var limit := minf(r.size.x, r.size.y) * 0.5
	var cut := Vector4(minf(chamfer.x, limit), minf(chamfer.y, limit), minf(chamfer.z, limit), minf(chamfer.w, limit))
	var shape := outline(r, cut)
	if shadow_size > 0.0 and shadow_alpha > 0.0:
		_draw_shadow(ci, r, cut)
	if fill.a > 0.0 or sheen.a > 0.0:
		var colors := PackedColorArray()
		for p in shape:
			var t := clampf((p.y - r.position.y) / r.size.y, 0.0, 1.0)
			# Linear in y on purpose: any triangulation of the outline then shows the same smooth ramp.
			colors.append(fill.blend(Color(sheen, sheen.a * (1.0 - t))))
		RenderingServer.canvas_item_add_polygon(ci, shape, colors)
	if topo != null and topo_alpha > 0.0:
		_draw_topo(ci, r, shape)
	if border.a > 0.0 and border_width > 0.0:
		var inner := outline(r.grow(-border_width * 0.5), cut)
		inner.append(inner[0])
		var line_colors := PackedColorArray()
		for p in inner:
			var t := clampf((p.y - r.position.y) / r.size.y, 0.0, 1.0)
			line_colors.append(Color(border, border.a * lerpf(1.0, 0.55, t)))
		RenderingServer.canvas_item_add_polyline(ci, inner, line_colors, border_width, true)
	if accent_width > 0.0:
		var bar := PackedVector2Array([
			Vector2(r.position.x, r.position.y + cut.x), Vector2(r.position.x + minf(accent_width, cut.x), r.position.y + cut.x - minf(accent_width, cut.x)),
			Vector2(r.position.x + accent_width, r.position.y + maxf(cut.x - accent_width, 0.0)), Vector2(r.position.x + accent_width, r.end.y), Vector2(r.position.x, r.end.y)])
		RenderingServer.canvas_item_add_polygon(ci, _dedupe(bar), PackedColorArray([accent]))
	if bracket.a > 0.0:
		_draw_brackets(ci, r)


static func outline(r: Rect2, cut: Vector4) -> PackedVector2Array:
	var p := PackedVector2Array()
	_corner(p, r.position, Vector2(0, cut.x), Vector2(cut.x, 0))
	_corner(p, Vector2(r.end.x, r.position.y), Vector2(-cut.y, 0), Vector2(0, cut.y))
	_corner(p, r.end, Vector2(0, -cut.z), Vector2(-cut.z, 0))
	_corner(p, Vector2(r.position.x, r.end.y), Vector2(cut.w, 0), Vector2(0, -cut.w))
	return p


static func _corner(p: PackedVector2Array, at: Vector2, a: Vector2, b: Vector2) -> void:
	if a.length_squared() < 0.25:
		p.append(at)
	else:
		p.append(at + a)
		p.append(at + b)


func _dedupe(points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in points:
		if out.is_empty() or out[-1].distance_squared_to(p) > 0.01:
			out.append(p)
	return out


## A ring of quads fading outwards, drawn a little lower than the plate.
func _draw_shadow(ci: RID, r: Rect2, cut: Vector4) -> void:
	var base := Rect2(r.position + Vector2(0, shadow_size * 0.3), r.size)
	var inner := outline(base.grow(-2.0), cut)
	var outer := outline(base.grow(shadow_size), cut + Vector4.ONE * shadow_size * 0.6)
	# The outer outline always has eight points; repeat square corners of the inner one so that both match.
	var inner8 := _eight(base.grow(-2.0), cut)
	var outer8 := _eight(base.grow(shadow_size), cut + Vector4.ONE * shadow_size * 0.7)
	if inner.is_empty() or outer.is_empty():
		return
	var points := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	var dark := Color(0.0, 0.0, 0.0, shadow_alpha)
	for i in 8:
		points.append(inner8[i])
		colors.append(dark)
	for i in 8:
		points.append(outer8[i])
		colors.append(Color(0.0, 0.0, 0.0, 0.0))
	for i in 8:
		var j := (i + 1) % 8
		indices.append_array([i, i + 8, j, j, i + 8, j + 8])
	RenderingServer.canvas_item_add_triangle_array(ci, indices, points, colors)


static func _eight(r: Rect2, cut: Vector4) -> PackedVector2Array:
	return PackedVector2Array([
		r.position + Vector2(0, cut.x), r.position + Vector2(cut.x, 0),
		Vector2(r.end.x - cut.y, r.position.y), Vector2(r.end.x, r.position.y + cut.y),
		r.end - Vector2(0, cut.z), r.end - Vector2(cut.z, 0),
		Vector2(r.position.x + cut.w, r.end.y), Vector2(r.position.x, r.end.y - cut.w)])


func _draw_topo(ci: RID, r: Rect2, shape: PackedVector2Array) -> void:
	# The picture is never repeated: big plates stretch it, small ones show a piece that depends on their size.
	var span := maxf(maxf(r.size.x, r.size.y), 900.0)
	var shift := Vector2(fposmod(r.size.y * 0.37, maxf(span - r.size.x, 1.0)), fposmod(r.size.x * 0.23, maxf(span - r.size.y, 1.0)))
	var uvs := PackedVector2Array()
	for p in shape:
		uvs.append((p - r.position + shift) / span)
	RenderingServer.canvas_item_add_polygon(ci, shape, PackedColorArray([Color(topo_color, topo_alpha)]), uvs, topo.get_rid())


func _draw_brackets(ci: RID, r: Rect2) -> void:
	var n := bracket_length
	var w := 2.5
	var tr := Vector2(r.end.x, r.position.y)
	var bl := Vector2(r.position.x, r.end.y)
	RenderingServer.canvas_item_add_polyline(ci, PackedVector2Array([tr + Vector2(-n, 0), tr, tr + Vector2(0, n)]), PackedColorArray([bracket]), w, true)
	RenderingServer.canvas_item_add_polyline(ci, PackedVector2Array([bl + Vector2(n, 0), bl, bl + Vector2(0, -n)]), PackedColorArray([bracket]), w, true)


func _get_draw_rect(rect: Rect2) -> Rect2:
	return rect.grow(expand + shadow_size * 1.4)
