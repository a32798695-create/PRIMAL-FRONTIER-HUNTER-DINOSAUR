## One line of the settings: name, what it does, and the control on the right.
class_name SettingRow
extends PanelContainer

var key: StringName = &""
var control: Control

var _hint: Label


static func make(title: String, hint: String, p_control: Control, control_width: float = 560.0) -> SettingRow:
	var r := SettingRow.new()
	r.theme_type_variation = &"Bare"
	r.mouse_filter = Control.MOUSE_FILTER_PASS
	var line := Ui.hbox(28)
	var texts := Ui.vbox(-2)
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texts.alignment = BoxContainer.ALIGNMENT_CENTER
	texts.add_child(Ui.label(title, &"BodyStrong"))
	r._hint = Ui.paragraph(hint, &"Caption")
	r._hint.uppercase = false
	r._hint.add_theme_font_override(&"font", Ui.font(&"text"))
	r._hint.visible = hint != ""
	texts.add_child(r._hint)
	line.add_child(texts)
	r.control = p_control
	p_control.custom_minimum_size.x = maxf(p_control.custom_minimum_size.x, control_width if not p_control is UiToggle else 0.0)
	p_control.size_flags_horizontal = Control.SIZE_SHRINK_END
	p_control.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.add_child(p_control)
	r.add_child(line)
	return r


func set_hint(text: String) -> void:
	_hint.text = text
	_hint.visible = text != ""


func _draw() -> void:
	draw_line(Vector2(0, size.y + 6.0), Vector2(size.x, size.y + 6.0), Color(Ui.PARCHMENT, 0.08), 1.5)
