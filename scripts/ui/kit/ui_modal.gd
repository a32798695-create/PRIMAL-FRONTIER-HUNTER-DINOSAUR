## Question above everything else. Use:  if await UiModal.ask(self, {title = ..., text = ..., confirm = ...}): ...
class_name UiModal
extends Control

signal answered(yes: bool)

var _panel: PanelContainer
var _no: UiButton
var _yes: UiButton
var _done: bool = false


## spec: title, text, confirm, cancel ("" hides it), icon, danger: bool, extra: Control shown between text and buttons.
static func ask(anchor: Node, spec: Dictionary) -> bool:
	var m := UiModal.new()
	m._create(spec)
	var host: Node = anchor.get_viewport()
	var layer := CanvasLayer.new()
	layer.layer = 90
	layer.process_mode = Node.PROCESS_MODE_ALWAYS
	host.add_child(layer)
	layer.add_child(m)
	var before := anchor.get_viewport().gui_get_focus_owner()
	var yes: bool = await m.answered
	layer.queue_free()
	if is_instance_valid(before) and before.is_visible_in_tree():
		before.grab_focus(not UiInput.wants_focus())
	return yes


func _create(spec: Dictionary) -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(Ui.INK, 0.74)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(Ui.full_rect(dim))
	var center := CenterContainer.new()
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(Ui.full_rect(center))
	_panel = Ui.panel(&"GlassAccent")
	_panel.custom_minimum_size = Vector2(float(spec.get("width", 860.0)), 0)
	center.add_child(_panel)
	var pad := Ui.margin(22, 14, 22, 12)
	_panel.add_child(pad)
	var box := Ui.vbox(18)
	pad.add_child(box)
	var head := Ui.hbox(20)
	var danger := bool(spec.get("danger", false))
	if spec.has("icon"):
		head.add_child(Ui.icon_rect(spec["icon"], 56, Ui.RED_LIGHT if danger else Ui.AMBER))
	head.add_child(Ui.label(spec.get("title", ""), &"Heading"))
	box.add_child(head)
	box.add_child(UiRule.make(false, Ui.RED if danger else Ui.AMBER))
	if str(spec.get("text", "")) != "":
		box.add_child(Ui.paragraph(spec["text"], &"BodyDim"))
	if spec.has("extra"):
		box.add_child(spec["extra"])
	box.add_child(Ui.spacer(Vector2(0, 8), false))
	var buttons := Ui.hbox(20)
	buttons.alignment = BoxContainer.ALIGNMENT_END
	_no = UiButton.make(str(spec.get("cancel", "Cancel")), UiButton.Kind.SECONDARY, &"", _answer.bind(false))
	_no.click_sound = &"ui.back"
	_no.visible = str(spec.get("cancel", "Cancel")) != ""
	_yes = UiButton.make(str(spec.get("confirm", "OK")), UiButton.Kind.DANGER if danger else UiButton.Kind.PRIMARY, spec.get("confirm_icon", &""), _answer.bind(true))
	_yes.click_sound = spec.get("sound", &"ui.click")
	for b: UiButton in [_no, _yes]:
		b.custom_minimum_size.x = 260.0
		buttons.add_child(b)
	box.add_child(buttons)


func _ready() -> void:
	Ui.full_rect(self)
	modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, 0.16)
	UiAnim.enter(_panel, Vector2(0, 30), 0.02, 0.24)
	Audio.play_ui(&"ui.open")
	_trap_focus()
	(_no if _no.visible else _yes).grab_focus.call_deferred(not UiInput.wants_focus())


## Arrow keys must not leave the dialog.
func _trap_focus() -> void:
	for b: UiButton in [_no, _yes]:
		for side: int in [SIDE_TOP, SIDE_BOTTOM]:
			b.set_focus_neighbor(side as Side, b.get_path())
	_no.focus_neighbor_left = _no.get_path()
	_yes.focus_neighbor_right = _yes.get_path()
	_no.focus_next = _yes.get_path()
	_yes.focus_next = _no.get_path() if _no.visible else _yes.get_path()
	_no.focus_previous = _yes.get_path()
	_yes.focus_previous = _no.get_path() if _no.visible else _yes.get_path()


func _answer(yes: bool) -> void:
	if _done:
		return
	_done = true
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 0.0, 0.12)
	await tw.finished
	answered.emit(yes)


func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel") and not _done:
		get_viewport().set_input_as_handled()
		_answer(false)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and is_inside_tree() and not _done:
		_answer(false)


## True while a dialog is open; the back action then belongs to it.
static func is_open(tree: SceneTree) -> bool:
	for c in tree.root.find_children("*", "UiModal", true, false):
		if not (c as UiModal)._done:
			return true
	return false
