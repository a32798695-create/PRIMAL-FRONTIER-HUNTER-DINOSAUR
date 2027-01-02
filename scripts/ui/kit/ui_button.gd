## Standard push button: amber plate for the main action of a screen, glass plate for the rest, red outline for danger.
class_name UiButton
extends UiPressable

enum Kind { PRIMARY, SECONDARY, GHOST, DANGER }

@export var text: String = "":
	set(value):
		text = value
		update_minimum_size()
		queue_redraw()
@export var icon_name: StringName = &"":
	set(value):
		icon_name = value
		update_minimum_size()
		queue_redraw()
@export var kind: Kind = Kind.SECONDARY:
	set(value):
		kind = value
		queue_redraw()
## Small second line, e.g. the reason why it is disabled.
@export var note: String = "":
	set(value):
		note = value
		queue_redraw()
@export var font_size: int = 32
@export var height: float = 78.0
## The text is fitted into this width; 0 lets the button grow with the text.
@export var fixed_width: float = 0.0

var _sheen: float = 0.0


static func make(p_text: String, p_kind: Kind = Kind.SECONDARY, p_icon: StringName = &"", action: Callable = Callable()) -> UiButton:
	var b := UiButton.new()
	b.text = p_text
	b.kind = p_kind
	b.icon_name = p_icon
	if action.is_valid():
		b.pressed.connect(action)
	return b


func _get_minimum_size() -> Vector2:
	if fixed_width > 0.0:
		return Vector2(fixed_width, height)
	var w := Ui.font(&"label").get_string_size(_caption(), HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	return Vector2(w + 64.0 + (font_size + 26.0 if icon_name != &"" else 0.0), height)


func _process(delta: float) -> void:
	# One slow band of light travels over the main button while it is lit.
	if kind == Kind.PRIMARY and not disabled and is_visible_in_tree():
		_sheen = fmod(_sheen + delta * (0.55 if hover_t > 0.5 else 0.22), 1.6)
		queue_redraw()


func _caption() -> String:
	return tr(text).to_upper()


func _draw() -> void:
	push_scale(lerpf(1.0, 0.965, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var cut := Vector4(14, 0, 14, 0)
	var ink := Ui.PARCHMENT
	match kind:
		Kind.PRIMARY:
			if disabled:
				draw_plate(r, cut, Color(Ui.GLASS_LIGHT, 0.55), Color(Ui.GLASS, 0.55), Color(Ui.PARCHMENT, 0.10))
				ink = Ui.PARCHMENT_FAINT
			else:
				var lift := hover_t * 0.5
				draw_plate(r, cut, Ui.AMBER.lerp(Ui.AMBER_LIGHT, 0.45 + lift).darkened(press_t * 0.22), Ui.AMBER.darkened(0.16 - lift * 0.3 + press_t * 0.2),
						Color(Ui.AMBER_LIGHT, 0.9))
				_draw_sheen(r, cut)
				ink = Color(0.085, 0.060, 0.025)
		Kind.SECONDARY:
			if disabled:
				draw_plate(r, cut, Color(Ui.GLASS, 0.45), Color(Ui.GLASS, 0.45), Color(Ui.PARCHMENT, 0.08))
				ink = Color(Ui.PARCHMENT_FAINT, 0.8)
			else:
				var body := Ui.GLASS_LIGHT.lerp(Ui.AMBER_DEEP, hover_t * 0.45 + press_t * 0.4)
				draw_plate(r, cut, Color(body.lightened(0.05), 0.86), Color(body.darkened(0.18), 0.86), Color(Ui.PARCHMENT, 0.24).lerp(Ui.AMBER_LIGHT, maxf(hover_t, press_t)))
				ink = Ui.PARCHMENT.lerp(Ui.AMBER_LIGHT, hover_t * 0.4)
		Kind.GHOST:
			ink = Ui.PARCHMENT_DIM.lerp(Ui.AMBER_LIGHT, hover_t) if not disabled else Color(Ui.PARCHMENT_FAINT, 0.6)
			draw_plate(r, cut, Color(Ui.PARCHMENT, 0.07 * hover_t), Color(Ui.PARCHMENT, 0.07 * hover_t))
		Kind.DANGER:
			var heat := maxf(hover_t, press_t)
			draw_plate(r, cut, Color(Ui.RED, 0.14 + heat * 0.55), Color(Ui.RED.darkened(0.25), 0.14 + heat * 0.55), Color(Ui.RED_LIGHT, 0.75))
			ink = Ui.RED_LIGHT.lerp(Ui.PARCHMENT, heat)
	_draw_content(r, ink)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)


func _draw_content(r: Rect2, ink: Color) -> void:
	var f := Ui.font(&"label")
	var caption := _caption()
	var icon_size := font_size * 1.28 if icon_name != &"" else 0.0
	var gap := 14.0 if icon_name != &"" else 0.0
	var fs := Ui.fit(f, caption, font_size, r.size.x - 44.0 - icon_size - gap)
	var w := f.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var x := (r.size.x - w - icon_size - gap) * 0.5
	var y := r.size.y * (0.5 if note == "" else 0.37)
	if icon_name != &"":
		draw_icon(Ui.icon(icon_name), Vector2(x + icon_size * 0.5, y), icon_size, ink)
	draw_caps(f, caption, Vector2(x + icon_size + gap, y), fs, ink)
	if note != "":
		var nf := Ui.font(&"text")
		var line := tr(note)
		var ns := Ui.fit(nf, line, 21, r.size.x - 32.0)
		draw_string(nf, Vector2(0, r.size.y * 0.79), line, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, ns, Color(ink, 0.8))


func _draw_sheen(r: Rect2, cut: Vector4) -> void:
	var x := (_sheen / 1.0 - 0.3) * (r.size.x + 160.0)
	if x < -60.0 or x > r.size.x + 60.0:
		return
	var w := 46.0
	var slant := r.size.y * 0.45
	var band := PackedVector2Array([Vector2(x + slant, 0), Vector2(x + slant + w, 0), Vector2(x + w, r.size.y), Vector2(x, r.size.y)])
	for piece: PackedVector2Array in Geometry2D.intersect_polygons(band, UiPanelStyle.outline(r, cut)):
		draw_colored_polygon(piece, Color(1, 1, 1, 0.13 + 0.10 * hover_t))
