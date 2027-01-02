## Builds assets/ui/theme.tres from the design tokens in scripts/ui/kit/ui.gd. Run it after changing a token or a font:
##   godot --headless --path . res://tools/ui/build_theme.tscn
extends Node

const OUT := "res://assets/ui/theme.tres"

var theme := Theme.new()
var topo: Texture2D = load("res://assets/ui/textures/topo.png")

var display: FontVariation
var number: FontVariation
var label: FontVariation
var text: FontVariation
var text_strong: FontVariation


func _ready() -> void:
	_fonts()
	_labels()
	_panels()
	_buttons()
	_ranges()
	_popups()
	var err := ResourceSaver.save(theme, OUT)
	print("theme saved: ", error_string(err))
	get_tree().quit(0 if err == OK else 1)


func _fonts() -> void:
	display = _font("display", 1, {})
	number = _font("display", 0, {"tnum": 1})
	label = _font("label", 1, {"tnum": 1})
	text = _font("text", 0, {"tnum": 1})
	text_strong = _font("text_strong", 0, {"tnum": 1})
	theme.default_font = text
	theme.default_font_size = 27
	for pair: Array in [[&"display", display], [&"number", number], [&"label", label], [&"text", text], [&"text_strong", text_strong]]:
		theme.set_font(pair[0], &"Fonts", pair[1])


func _font(file: String, spacing: int, features: Dictionary) -> FontVariation:
	var f := FontVariation.new()
	f.base_font = load("res://assets/fonts/%s.ttf" % file)
	f.spacing_glyph = spacing
	var tags: Dictionary = {}
	for tag: String in features:
		tags[TextServerManager.get_primary_interface().name_to_tag(tag)] = features[tag]
	f.opentype_features = tags
	return f


func _labels() -> void:
	theme.set_color(&"font_color", &"Label", Ui.PARCHMENT)
	theme.set_color(&"font_shadow_color", &"Label", Color(0, 0, 0, 0))
	theme.set_constant(&"line_spacing", &"Label", 4)
	_label_style(&"Hero", display, 96, Ui.PARCHMENT)
	_label_style(&"Title", display, 66, Ui.PARCHMENT)
	_label_style(&"Heading", display, 46, Ui.PARCHMENT)
	_label_style(&"Subheading", display, 35, Ui.PARCHMENT)
	_label_style(&"CaptionStrong", label, 25, Ui.PARCHMENT)
	_label_style(&"Caption", label, 23, Ui.PARCHMENT_DIM)
	_label_style(&"Body", text, 27, Ui.PARCHMENT)
	_label_style(&"BodyStrong", text_strong, 27, Ui.PARCHMENT)
	_label_style(&"BodyDim", text, 27, Ui.PARCHMENT_DIM)
	_label_style(&"Small", text, 23, Ui.PARCHMENT_DIM)
	_label_style(&"Number", number, 40, Ui.PARCHMENT)
	_label_style(&"NumberBig", number, 72, Ui.PARCHMENT)
	_label_style(&"NumberSmall", number, 30, Ui.PARCHMENT)
	theme.set_color(&"default_color", &"RichTextLabel", Ui.PARCHMENT)
	theme.set_font(&"normal_font", &"RichTextLabel", text)
	theme.set_font(&"bold_font", &"RichTextLabel", text_strong)
	theme.set_font_size(&"normal_font_size", &"RichTextLabel", 27)
	theme.set_font_size(&"bold_font_size", &"RichTextLabel", 27)


func _label_style(name: StringName, f: Font, size: int, color: Color) -> void:
	theme.set_type_variation(name, &"Label")
	theme.set_font(&"font", name, f)
	theme.set_font_size(&"font_size", name, size)
	theme.set_color(&"font_color", name, color)
	if f != text and f != text_strong:
		theme.set_constant(&"line_spacing", name, -4)


func _plate(fill: Color, border: Color, cut: Vector4, margins: Vector4, topo_alpha := 0.0, shadow := 0.0) -> UiPanelStyle:
	var p := UiPanelStyle.new()
	p.fill = fill
	p.border = border
	p.chamfer = cut
	p.topo = topo if topo_alpha > 0.0 else null
	p.topo_alpha = topo_alpha
	p.shadow_size = shadow
	p.shadow_alpha = 0.34 if shadow > 0.0 else 0.0
	p.content_margin_left = margins.x
	p.content_margin_top = margins.y
	p.content_margin_right = margins.z
	p.content_margin_bottom = margins.w
	return p


func _panels() -> void:
	var line := Color(Ui.PARCHMENT, 0.17)
	var cut := Vector4(20, 0, 20, 0)
	var glass := _plate(Color(Ui.GLASS, 0.84), line, cut, Vector4(32, 28, 32, 28), 0.055, 22.0)
	var dark := _plate(Color(Ui.INK, 0.93), line, cut, Vector4(32, 28, 32, 28), 0.05, 26.0)
	var accent := _plate(Color(Ui.GLASS, 0.90), Color(Ui.AMBER, 0.55), cut, Vector4(32, 28, 32, 28), 0.055, 22.0)
	accent.bracket = Ui.AMBER
	var inset := _plate(Color(0, 0, 0, 0.30), Color(Ui.PARCHMENT, 0.09), Vector4(10, 0, 10, 0), Vector4(20, 16, 20, 16))
	inset.sheen = Color(0, 0, 0, 0.22)
	var card := _plate(Color(Ui.GLASS_LIGHT, 0.50), Color(Ui.PARCHMENT, 0.13), Vector4(14, 0, 14, 0), Vector4(20, 16, 20, 16))
	var hud := _plate(Color(Ui.INK, 0.46), Color(Ui.PARCHMENT, 0.10), Vector4(12, 0, 12, 0), Vector4(16, 10, 16, 10))
	hud.sheen = Color(0, 0, 0, 0.0)
	theme.set_stylebox(&"panel", &"Panel", glass)
	theme.set_stylebox(&"panel", &"PanelContainer", glass)
	for pair: Array in [[&"Glass", glass], [&"GlassDark", dark], [&"GlassAccent", accent], [&"Inset", inset], [&"Card", card], [&"Hud", hud]]:
		theme.set_type_variation(pair[0], &"PanelContainer")
		theme.set_stylebox(&"panel", pair[0], pair[1])
		theme.set_stylebox(pair[0], &"Styles", pair[1])
	var none := StyleBoxEmpty.new()
	theme.set_type_variation(&"Bare", &"PanelContainer")
	theme.set_stylebox(&"panel", &"Bare", none)


## Plain engine buttons (debug overlays, file dialogs) also have to look like the rest of the game.
func _buttons() -> void:
	var pad := Vector4(28, 14, 28, 14)
	var cut := Vector4(12, 0, 12, 0)
	var normal := _plate(Color(Ui.GLASS_LIGHT, 0.72), Color(Ui.PARCHMENT, 0.22), cut, pad)
	var hover := _plate(Color(Ui.GLASS_LIGHT, 0.95), Color(Ui.AMBER, 0.85), cut, pad)
	var pressed := _plate(Color(Ui.AMBER_DEEP, 0.85), Ui.AMBER_LIGHT, cut, pad)
	var disabled := _plate(Color(Ui.GLASS, 0.45), Color(Ui.PARCHMENT, 0.08), cut, pad)
	var focus := _plate(Color(0, 0, 0, 0), Color(0, 0, 0, 0), cut, pad)
	focus.sheen = Color(0, 0, 0, 0)
	focus.bracket = Ui.AMBER_LIGHT
	focus.expand = 5.0
	for type: StringName in [&"Button", &"OptionButton", &"MenuButton"]:
		for pair: Array in [[&"normal", normal], [&"hover", hover], [&"pressed", pressed], [&"disabled", disabled], [&"focus", focus], [&"hover_pressed", pressed]]:
			theme.set_stylebox(pair[0], type, pair[1])
		theme.set_font(&"font", type, label)
		theme.set_font_size(&"font_size", type, 26)
		theme.set_color(&"font_color", type, Ui.PARCHMENT)
		theme.set_color(&"font_hover_color", type, Ui.AMBER_LIGHT)
		theme.set_color(&"font_focus_color", type, Ui.PARCHMENT)
		theme.set_color(&"font_pressed_color", type, Ui.PARCHMENT)
		theme.set_color(&"font_hover_pressed_color", type, Ui.PARCHMENT)
		theme.set_color(&"font_disabled_color", type, Color(Ui.PARCHMENT_FAINT, 0.7))
		theme.set_constant(&"h_separation", type, 14)


func _ranges() -> void:
	var track := _plate(Color(0, 0, 0, 0.45), Color(Ui.PARCHMENT, 0.10), Vector4.ZERO, Vector4(0, 4, 0, 4))
	track.sheen = Color(0, 0, 0, 0)
	var filled := _plate(Ui.AMBER, Color(0, 0, 0, 0), Vector4.ZERO, Vector4(0, 4, 0, 4))
	theme.set_stylebox(&"background", &"ProgressBar", track)
	theme.set_stylebox(&"fill", &"ProgressBar", filled)
	theme.set_font(&"font", &"ProgressBar", number)
	theme.set_stylebox(&"slider", &"HSlider", track)
	theme.set_stylebox(&"grabber_area", &"HSlider", filled)
	theme.set_stylebox(&"grabber_area_highlight", &"HSlider", filled)
	var bar_track := StyleBoxFlat.new()
	bar_track.bg_color = Color(Ui.PARCHMENT, 0.05)
	bar_track.set_content_margin_all(3)
	var grip := StyleBoxFlat.new()
	grip.bg_color = Color(Ui.PARCHMENT, 0.28)
	grip.set_content_margin_all(3)
	var grip_hot := grip.duplicate() as StyleBoxFlat
	grip_hot.bg_color = Ui.AMBER
	for type: StringName in [&"VScrollBar", &"HScrollBar"]:
		theme.set_stylebox(&"scroll", type, bar_track)
		theme.set_stylebox(&"scroll_focus", type, bar_track)
		theme.set_stylebox(&"grabber", type, grip)
		theme.set_stylebox(&"grabber_highlight", type, grip_hot)
		theme.set_stylebox(&"grabber_pressed", type, grip_hot)
	theme.set_stylebox(&"panel", &"ScrollContainer", StyleBoxEmpty.new())
	theme.set_stylebox(&"focus", &"ScrollContainer", StyleBoxEmpty.new())
	# Lists sink into darkness where they continue.
	theme.set_icon(&"scroll_hint_vertical", &"ScrollContainer", _sink(Vector2i(4, 72), Vector2(0, 1)))
	theme.set_icon(&"scroll_hint_horizontal", &"ScrollContainer", _sink(Vector2i(72, 4), Vector2(1, 0)))
	theme.set_color(&"scroll_hint_vertical_color", &"ScrollContainer", Color(Ui.INK, 0.94))
	theme.set_color(&"scroll_hint_horizontal_color", &"ScrollContainer", Color(Ui.INK, 0.94))


func _sink(size: Vector2i, to: Vector2) -> GradientTexture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0)])
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CUBIC
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = size.x
	t.height = size.y
	t.fill_to = to
	return t


func _popups() -> void:
	var tip := _plate(Color(Ui.INK, 0.96), Color(Ui.AMBER, 0.45), Vector4(10, 0, 10, 0), Vector4(20, 12, 20, 12), 0.0, 12.0)
	theme.set_stylebox(&"panel", &"TooltipPanel", tip)
	theme.set_font(&"font", &"TooltipLabel", text)
	theme.set_font_size(&"font_size", &"TooltipLabel", 23)
	theme.set_color(&"font_color", &"TooltipLabel", Ui.PARCHMENT)
	theme.set_stylebox(&"panel", &"PopupMenu", tip)
	theme.set_stylebox(&"hover", &"PopupMenu", _plate(Color(Ui.AMBER_DEEP, 0.7), Color(0, 0, 0, 0), Vector4.ZERO, Vector4(8, 4, 8, 4)))
	theme.set_font(&"font", &"PopupMenu", text)
	theme.set_font_size(&"font_size", &"PopupMenu", 25)
	theme.set_color(&"font_color", &"PopupMenu", Ui.PARCHMENT)
	var field := _plate(Color(0, 0, 0, 0.40), Color(Ui.PARCHMENT, 0.20), Vector4(8, 0, 8, 0), Vector4(18, 12, 18, 12))
	theme.set_stylebox(&"normal", &"LineEdit", field)
	theme.set_stylebox(&"focus", &"LineEdit", _plate(Color(0, 0, 0, 0), Ui.AMBER, Vector4(8, 0, 8, 0), Vector4(18, 12, 18, 12)))
	theme.set_color(&"font_color", &"LineEdit", Ui.PARCHMENT)
	theme.set_color(&"caret_color", &"LineEdit", Ui.AMBER)
