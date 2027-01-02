## Dark curtain with one line of text while time passes.
class_name TimeCurtain
extends CanvasLayer

var _dark: ColorRect
var _line: Label


func _init() -> void:
	layer = 45
	process_mode = Node.PROCESS_MODE_ALWAYS
	_dark = ColorRect.new()
	_dark.color = Color(0.012, 0.018, 0.016)
	_dark.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dark.modulate.a = 0.0
	add_child(_dark)
	_line = Label.new()
	_line.theme_type_variation = &"Title"
	_line.set_anchors_preset(Control.PRESET_FULL_RECT)
	_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_line.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_dark.add_child(_line)


func close(text: String) -> void:
	_line.text = text
	_dark.mouse_filter = Control.MOUSE_FILTER_STOP
	var tw := create_tween()
	tw.tween_property(_dark, "modulate:a", 1.0, 0.7).set_trans(Tween.TRANS_SINE)
	tw.tween_interval(1.1)
	await tw.finished


func open() -> void:
	var tw := create_tween()
	tw.tween_interval(0.4)
	tw.tween_property(_dark, "modulate:a", 0.0, 1.1).set_trans(Tween.TRANS_SINE)
	await tw.finished
