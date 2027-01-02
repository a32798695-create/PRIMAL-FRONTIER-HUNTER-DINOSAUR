## Design tokens of the interface and small factories for the nodes every screen is made of.
## Colours and type follow docs/DESIGN.md 7: dark field glass, parchment text, one amber accent, teal for information,
## red only for danger. Sizes are in the 1920 x 1080 reference space.
class_name Ui
extends RefCounted

const INK := Color(0.030, 0.043, 0.037)
const GLASS := Color(0.058, 0.082, 0.070)
const GLASS_LIGHT := Color(0.118, 0.154, 0.133)
const PARCHMENT := Color(0.937, 0.902, 0.824)
const PARCHMENT_DIM := Color(0.737, 0.702, 0.620)
const PARCHMENT_FAINT := Color(0.520, 0.505, 0.445)
const AMBER := Color(0.878, 0.635, 0.290)
const AMBER_LIGHT := Color(0.976, 0.808, 0.510)
const AMBER_DEEP := Color(0.560, 0.365, 0.130)
const TEAL := Color(0.435, 0.702, 0.659)
const TEAL_LIGHT := Color(0.640, 0.866, 0.820)
const RED := Color(0.784, 0.333, 0.239)
const RED_LIGHT := Color(0.930, 0.500, 0.390)

## Animation times in seconds. Everything stays between 120 and 250 ms and can be interrupted.
const FAST := 0.12
const NORMAL := 0.18
const SLOW := 0.25

const ICON_DIR := "res://assets/icons/"
const NBSP := "\u00a0"

static var _icons: Dictionary = {}


## Icon by name from assets/icons, or null. Loaded once.
static func icon(name: StringName) -> Texture2D:
	if name == &"":
		return null
	if not _icons.has(name):
		var path := ICON_DIR + str(name) + ".png"
		_icons[name] = load(path) if ResourceLoader.exists(path) else null
	return _icons[name]


## Groups thousands with a non-breaking space: 12480 -> "12 480".
static func number(value: int) -> String:
	var digits := str(absi(value))
	var out := ""
	while digits.length() > 3:
		out = NBSP + digits.right(3) + out
		digits = digits.left(digits.length() - 3)
	return ("-" if value < 0 else "") + digits + out


static func signed(value: int) -> String:
	return ("+" if value >= 0 else "-") + number(absi(value))


## Metres for the HUD: "84 m", "1.2 km" or "92 yd", "0.7 mi".
static func distance(metres: float) -> String:
	if bool(Settings.get_value(&"game/units_metric")):
		if metres < 1000.0:
			return "%d %s" % [int(round(metres)), tr_static("m")]
		return "%.1f %s" % [metres / 1000.0, tr_static("km")]
	var yards := metres * 1.09361
	if yards < 1000.0:
		return "%d %s" % [int(round(yards)), tr_static("yd")]
	return "%.1f %s" % [metres / 1609.344, tr_static("mi")]


## "1:05" or "2:14:09".
static func clock(seconds: float) -> String:
	var s := maxi(int(ceil(seconds)), 0)
	if s >= 3600:
		@warning_ignore("integer_division")
		return "%d:%02d:%02d" % [s / 3600, (s / 60) % 60, s % 60]
	@warning_ignore("integer_division")
	return "%d:%02d" % [s / 60, s % 60]


static func tr_static(text: String) -> String:
	return str(TranslationServer.translate(text))


## style is a theme type variation of Label: Hero, Title, Heading, Subheading, Caption, Body, BodyDim, Small, Number...
static func label(text: String, style: StringName = &"Body", color: Color = Color.TRANSPARENT) -> Label:
	var l := Label.new()
	l.text = text
	l.theme_type_variation = style
	l.uppercase = style in [&"Hero", &"Title", &"Heading", &"Subheading", &"Caption", &"CaptionStrong"]
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if color != Color.TRANSPARENT:
		l.add_theme_color_override(&"font_color", color)
	return l


## Label that wraps inside its container.
static func paragraph(text: String, style: StringName = &"Body", color: Color = Color.TRANSPARENT) -> Label:
	var l := label(text, style, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l


static func icon_rect(name: StringName, size: float, color: Color = PARCHMENT) -> TextureRect:
	var t := TextureRect.new()
	t.texture = icon(name)
	t.custom_minimum_size = Vector2(size, size)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.self_modulate = color
	return t


static func vbox(separation: int = 8) -> VBoxContainer:
	var b := VBoxContainer.new()
	b.add_theme_constant_override(&"separation", separation)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b


static func hbox(separation: int = 8) -> HBoxContainer:
	var b := HBoxContainer.new()
	b.add_theme_constant_override(&"separation", separation)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b


static func margin(left: int, top: int, right: int, bottom: int) -> MarginContainer:
	var m := MarginContainer.new()
	m.add_theme_constant_override(&"margin_left", left)
	m.add_theme_constant_override(&"margin_top", top)
	m.add_theme_constant_override(&"margin_right", right)
	m.add_theme_constant_override(&"margin_bottom", bottom)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return m


## Empty control that pushes its neighbours apart.
static func spacer(size: Vector2 = Vector2.ZERO, expand: bool = true) -> Control:
	var c := Control.new()
	c.custom_minimum_size = size
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if expand:
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c


## PanelContainer with one of the theme panels: Glass, GlassDark, GlassAccent, Inset, Card.
static func panel(style: StringName = &"Glass") -> PanelContainer:
	var p := PanelContainer.new()
	p.theme_type_variation = style
	return p


static func full_rect(c: Control) -> Control:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return c


## Theme font by role: &"display", &"number", &"label", &"text", &"text_strong".
static func font(role: StringName) -> Font:
	return ThemeDB.get_project_theme().get_font(role, &"Fonts")


static func style(name: StringName) -> StyleBox:
	return ThemeDB.get_project_theme().get_stylebox(name, &"Styles")


## Largest font size not above `size` with which text fits into width.
static func fit(f: Font, text: String, size: int, width: float, minimum: int = 14) -> int:
	var s := size
	while s > minimum and f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x > width:
		s -= 1
	return s


static func clear(node: Node) -> void:
	for c in node.get_children():
		node.remove_child(c)
		c.queue_free()
