## Ability with icon, name and one sentence.
class_name AbilityRow
extends HBoxContainer

var _icon: TextureRect
var _name: Label
var _text: Label


func _init() -> void:
	add_theme_constant_override(&"separation", 16)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_icon = Ui.icon_rect(&"ability", 58, Ui.AMBER)
	_icon.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	add_child(_icon)
	var texts := Ui.vbox(0)
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name = Ui.label("", &"CaptionStrong")
	_text = Ui.paragraph("", &"Small")
	texts.add_child(_name)
	texts.add_child(_text)
	add_child(texts)


func show_ability(id: StringName) -> void:
	_icon.texture = Ui.icon(StringName("ability_" + id))
	_name.text = UiText.ability_name(id)
	_text.text = UiText.ability_text(id)
