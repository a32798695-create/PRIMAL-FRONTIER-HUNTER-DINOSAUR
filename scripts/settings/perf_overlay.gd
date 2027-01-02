## Frame rate, slowest frames and current 3D resolution in the upper left corner. Debug builds add renderer numbers.
class_name PerfOverlay
extends CanvasLayer

var _label: Label
var _times: PackedFloat32Array = []
var _clock: float = 0.0


func _init() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	_label = Ui.label("", &"Small", Ui.PARCHMENT)
	_label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_label.add_theme_color_override(&"font_outline_color", Color(0, 0, 0, 0.8))
	_label.add_theme_constant_override(&"outline_size", 6)
	_label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_label.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_label.position = Vector2(20, get_viewport().get_visible_rect().size.y - 40)
	add_child(_label)


func _process(delta: float) -> void:
	_times.append(delta)
	_clock += delta
	if _clock < 0.5:
		return
	_times.sort()
	var worst := _times[int(_times.size() * 0.99)]
	var text := "%d FPS   %.1f ms" % [roundi(_times.size() / _clock), worst * 1000.0]
	text += "   3D %d%%" % roundi(get_tree().root.scaling_3d_scale * 100.0)
	if Game.dev_tools_enabled():
		text += "   %d draws   %.2f M tris" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000000.0]
	_label.text = text
	_times.clear()
	_clock = 0.0
