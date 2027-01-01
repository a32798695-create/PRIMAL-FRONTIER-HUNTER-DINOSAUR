## Small pair of caption and value, e.g. MAGAZINE 5.
class_name UiFact
extends VBoxContainer

var _value: Label


static func make(caption: String, icon: StringName = &"") -> UiFact:
	var f := UiFact.new()
	f.add_theme_constant_override(&"separation", -2)
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	f.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var head := Ui.hbox(8)
	if icon != &"":
		head.add_child(Ui.icon_rect(icon, 24, Ui.AMBER))
	head.add_child(Ui.label(caption, &"Caption"))
	f.add_child(head)
	f._value = Ui.label("", &"NumberSmall")
	f.add_child(f._value)
	return f


func set_value(text: String, color: Color = Ui.PARCHMENT) -> UiFact:
	_value.text = text
	_value.add_theme_color_override(&"font_color", color)
	return self
