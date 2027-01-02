## Base of every full-screen page (store, settings, map...). It owns the header with the way back, the entrance motion and
## the first focus. Pages are shown by a UiScreenHost, in the main menu as well as in the pause menu.
class_name UiScreen
extends Control

## The page wants to be closed.
signal close_requested()
## Ask the host for another page.
signal open_requested(id: StringName, args: Dictionary)

@export var title: String = ""
@export var subtitle: String = ""
@export var show_wallet: bool = true
## Darkness of the curtain behind the page, 0..1.
@export var dim: float = 0.62

## Filled by the host before the page enters the tree.
var args: Dictionary = {}

var header: HBoxContainer
## Put the content of the page here.
var body: MarginContainer

var _title_label: Label
var _subtitle_label: Label
var _wallet: UiWallet
var _last_focus: Control


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var safe := UiSafeArea.make(Vector4(56, 30, 56, 34))
	add_child(safe)
	var column := Ui.vbox(18)
	safe.add_child(column)
	header = Ui.hbox(26)
	header.custom_minimum_size.y = 96.0
	column.add_child(header)
	var back := UiIconButton.make(&"back", 88.0, request_close)
	back.click_sound = &"ui.back"
	back.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(back)
	var texts := Ui.vbox(-6)
	texts.alignment = BoxContainer.ALIGNMENT_CENTER
	_title_label = Ui.label(title, &"Title")
	_subtitle_label = Ui.label(subtitle, &"Caption")
	texts.add_child(_title_label)
	texts.add_child(_subtitle_label)
	_subtitle_label.visible = subtitle != ""
	header.add_child(texts)
	header.add_child(Ui.spacer())
	if show_wallet:
		_wallet = UiWallet.new()
		_wallet.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		header.add_child(_wallet)
	body = Ui.margin(0, 0, 0, 0)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(body)
	_build()
	UiAnim.enter(header, Vector2(0, -20))
	UiAnim.enter(body, Vector2(0, 22), 0.05)
	focus_first.call_deferred()


## Override: create the content inside `body`.
func _build() -> void:
	pass


## Override: return true when the page used the back action itself (closed a detail view).
func _handle_back() -> bool:
	return false


## Override: control that gets the focus when the page opens.
func _first_focus() -> Control:
	return null


func set_title(text: String, sub: String = "") -> void:
	title = text
	subtitle = sub
	if _title_label != null:
		_title_label.text = text
		_subtitle_label.text = sub
		_subtitle_label.visible = sub != ""


func request_close() -> void:
	close_requested.emit()


func go_back() -> void:
	if not _handle_back():
		Audio.play_ui(&"ui.back")
		request_close()


func focus_first() -> void:
	if not is_inside_tree():
		return
	var target := _last_focus if is_instance_valid(_last_focus) and _last_focus.is_visible_in_tree() else _first_focus()
	if target == null:
		target = body.find_next_valid_focus()
	if target != null and target.is_visible_in_tree():
		target.grab_focus(not UiInput.wants_focus())


func remember_focus() -> void:
	var f := get_viewport().gui_get_focus_owner()
	if f != null and is_ancestor_of(f):
		_last_focus = f
