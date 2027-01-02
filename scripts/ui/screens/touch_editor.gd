## Full-screen editor for the touch buttons: drag to move, slider to resize, separate for hunter and dinosaur.
class_name TouchEditor
extends UiScreen

var preview: TouchPreview

var _size_slider: UiSlider
var _hint: Label


func _init() -> void:
	super()
	show_wallet = false
	dim = 0.55


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	preview = TouchPreview.new()
	preview.editing = true
	preview.mode = args.get("mode", &"hunter")
	add_child(Ui.full_rect(preview))
	header = Ui.hbox(0)
	body = Ui.margin(0, 0, 0, 0)
	var bar := Ui.panel(&"Glass")
	bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	bar.offset_top = 112.0
	bar.custom_minimum_size.x = 900.0
	add_child(bar)
	var box := Ui.vbox(16)
	bar.add_child(box)
	box.add_child(Ui.label("Button layout", &"Heading"))
	box.add_child(UiSegments.make(["Hunter mode", "Dinosaur mode"], 0 if preview.mode == &"hunter" else 1, func(i: int) -> void:
		preview.store()
		preview.mode = [&"hunter", &"dinosaur"][i]))
	_hint = Ui.paragraph("Drag a button. Blue areas belong to the display.", &"Small")
	box.add_child(_hint)
	_size_slider = UiSlider.make(TouchLayout.MIN_SCALE, TouchLayout.MAX_SCALE, 0.05, 1.0, func(v: float) -> void:
		if preview.selected != &"":
			preview.set_scale_of(preview.selected, v))
	_size_slider.modulate.a = 0.35
	box.add_child(_size_slider)
	var buttons := Ui.hbox(16)
	buttons.add_child(UiButton.make("Standard layout", UiButton.Kind.SECONDARY, &"refresh", preview.reset))
	buttons.add_child(Ui.spacer())
	buttons.add_child(UiButton.make("Done", UiButton.Kind.PRIMARY, &"check", func() -> void:
		preview.store()
		request_close()))
	box.add_child(buttons)
	preview.selection_changed.connect(func(id: StringName) -> void:
		_size_slider.modulate.a = 1.0 if id != &"" else 0.35
		if id != &"":
			_size_slider.value = preview.scale_of(id))
	UiAnim.enter(bar, Vector2(0, -24))
	(buttons.get_child(2) as Control).grab_focus.call_deferred(not UiInput.wants_focus())


func _handle_back() -> bool:
	preview.store()
	return false


func focus_first() -> void:
	pass
