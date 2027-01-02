## Compass strip at the top: degree marks, cardinal points and everything in Game.markers at its bearing. While the
## dinosaur follows a scent the strip shows the scents in their own colours.
class_name HudCompass
extends HudWidget

## Visible arc in radians.
const ARC := PI * 0.72
const POINTS: PackedStringArray = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

var _heading: float = 0.0
var _sense: float = 0.0
var _sense_on: bool = false


func _init() -> void:
	super()
	custom_minimum_size = Vector2(680, 92)


func _ready() -> void:
	Events.dino_sense_changed.connect(func(on: bool) -> void: _sense_on = on)


func _process(delta: float) -> void:
	_heading = heading()
	_sense = move_toward(_sense, 1.0 if _sense_on else 0.0, delta * 4.0)
	queue_redraw()


## x position for a bearing; outside of 0..1 means not in the visible arc.
func _place(angle: float) -> float:
	return 0.5 + wrapf(angle - _heading, -PI, PI) / ARC


func _edge(t: float) -> float:
	return clampf(1.0 - pow(absf(t - 0.5) * 2.0, 5.0), 0.0, 1.0)


func _draw() -> void:
	var w := size.x
	# Soft band that vanishes at both ends.
	var band := Color(Ui.INK, 0.50).lerp(Color(0.05, 0.11, 0.10, 0.62), _sense)
	draw_polygon(PackedVector2Array([Vector2(0, 2), Vector2(w * 0.5, 0), Vector2(w, 2), Vector2(w, 46), Vector2(w * 0.5, 50), Vector2(0, 46)]),
			PackedColorArray([Color(band, 0), band, Color(band, 0), Color(band, 0), band, Color(band, 0)]))
	var label := Ui.font(&"display")
	for i in 72:
		var t := _place(i * TAU / 72.0)
		if t < 0.0 or t > 1.0:
			continue
		var x := t * w
		var alpha := _edge(t)
		if i % 9 == 0:
			@warning_ignore("integer_division")
			var point := POINTS[i / 9]
			var major := point.length() == 1
			var c := Ui.AMBER_LIGHT if point == "N" else (Ui.PARCHMENT if major else Ui.PARCHMENT_DIM)
			draw_text(label, Vector2(x - 40, 35 if major else 32), tr(point), 31 if major else 23, Color(c, alpha), HORIZONTAL_ALIGNMENT_CENTER, 80)
		elif i % 3 == 0:
			draw_line(Vector2(x, 14), Vector2(x, 28), Color(Ui.PARCHMENT, 0.55 * alpha), 2.0)
		else:
			draw_line(Vector2(x, 18), Vector2(x, 24), Color(Ui.PARCHMENT, 0.28 * alpha), 1.5)
	# Needle.
	draw_colored_polygon(PackedVector2Array([Vector2(w * 0.5 - 7, 0), Vector2(w * 0.5 + 7, 0), Vector2(w * 0.5, 9)]), Ui.AMBER)
	_draw_markers(w)


func _draw_markers(w: float) -> void:
	if not Game.has_player():
		return
	var from := Game.player_position()
	var nearest: Dictionary = {}
	var nearest_offset := 0.11
	for id: StringName in Game.markers:
		var m: Dictionary = Game.markers[id]
		var at := Game.marker_position(m)
		var t := _place(bearing(from, at))
		var inside := clampf(t, 0.03, 0.97)
		var alpha := 1.0 if t == inside else 0.45
		var color: Color = m.get("color", Ui.AMBER)
		var kind: StringName = m.get("kind", &"")
		var s := 30.0 if kind == &"objective" else 25.0
		var texture := Ui.icon(m.get("icon", &"objective"))
		var p := Vector2(inside * w, 62)
		draw_circle(p, s * 0.5, Color(Ui.INK, 0.45 * alpha), true, -1.0, true)
		if texture != null:
			draw_texture_rect(texture, Rect2(p - Vector2.ONE * s * 0.5, Vector2.ONE * s), false, Color(color, alpha))
		if absf(t - 0.5) < nearest_offset:
			nearest_offset = absf(t - 0.5)
			nearest = {"marker": m, "distance": from.distance_to(at), "x": p.x}
	# Only the marker in front says how far it is, otherwise the strip turns into a wall of numbers.
	if not nearest.is_empty():
		draw_text(Ui.font(&"number"), Vector2(float(nearest["x"]) - 80, 94), Ui.distance(nearest["distance"]), 21, Ui.PARCHMENT, HORIZONTAL_ALIGNMENT_CENTER, 160)
