## Stack of pages. Opens pages by id, closes them with the back action and keeps the focus where the player left it.
class_name UiScreenHost
extends Control

## depth = number of open pages.
signal stack_changed(depth: int)

## id -> script of a UiScreen. Loaded on demand.
const PAGES: Dictionary = {
	&"store": "res://scripts/ui/screens/weapon_store.gd",
	&"market": "res://scripts/ui/screens/dinosaur_market.gd",
	&"collection": "res://scripts/ui/screens/collection.gd",
	&"settings": "res://scripts/ui/screens/settings_screen.gd",
	&"touch_editor": "res://scripts/ui/screens/touch_editor.gd",
	&"map": "res://scripts/ui/screens/map_screen.gd",
	&"journal": "res://scripts/ui/screens/journal.gd",
	&"trader": "res://scripts/ui/screens/weapon_store.gd",
	&"missions": "res://scripts/ui/screens/journal.gd",
}

var _stack: Array[UiScreen] = []
var _dim: ColorRect


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_dim = ColorRect.new()
	_dim.color = Color(Ui.INK, 0.0)
	_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(Ui.full_rect(_dim))


func depth() -> int:
	return _stack.size()


func current() -> UiScreen:
	return _stack[-1] if not _stack.is_empty() else null


func open(id: StringName, args: Dictionary = {}) -> UiScreen:
	if not PAGES.has(id) or not ResourceLoader.exists(PAGES[id]):
		push_warning("UiScreenHost: there is no page %s" % id)
		return null
	var page := (load(PAGES[id]) as GDScript).new() as UiScreen
	page.args = args
	page.args["id"] = id
	push(page)
	return page


func push(page: UiScreen) -> void:
	var old := current()
	if old != null:
		old.remember_focus()
		UiAnim.leave(old, Vector2(-40, 0)).tween_callback(old.hide)
	_stack.append(page)
	page.close_requested.connect(_on_close.bind(page))
	page.open_requested.connect(func(id: StringName, args: Dictionary) -> void: open(id, args))
	add_child(page)
	_fade_dim(page.dim)
	Audio.play_ui(&"ui.open")
	stack_changed.emit(depth())


func pop() -> void:
	if _stack.is_empty():
		return
	var page: UiScreen = _stack.pop_back()
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	page.process_mode = Node.PROCESS_MODE_ALWAYS
	UiAnim.leave(page, Vector2(0, 22)).tween_callback(page.queue_free)
	var next := current()
	if next != null:
		next.show()
		UiAnim.enter(next, Vector2(-40, 0))
		next.focus_first.call_deferred()
	_fade_dim(next.dim if next != null else 0.0)
	Audio.play_ui(&"ui.close")
	stack_changed.emit(depth())


func close_all() -> void:
	while not _stack.is_empty():
		pop()


## Returns false when nothing was open.
func go_back() -> bool:
	if _stack.is_empty():
		return false
	current().go_back()
	return true


func _on_close(page: UiScreen) -> void:
	if current() == page:
		pop()


func _fade_dim(alpha: float) -> void:
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_dim, "color:a", alpha, 0.25).set_trans(Tween.TRANS_SINE)
