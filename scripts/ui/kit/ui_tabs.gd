## Headline tabs with a marker that slides under the active one. Shoulder buttons and page keys switch as well.
class_name UiTabs
extends Control

signal changed(index: int)

@export var height: float = 72.0
@export var font_size: int = 34
@export var gap: float = 44.0

## Entries: {text: String, icon: StringName (optional), badge: int (optional)}
var tabs: Array[Dictionary] = []:
	set(value):
		tabs = value
		_layout()
var index: int = 0

var _rects: Array[Rect2] = []
var _marker: Rect2 = Rect2()
var _marker_rect: Rect2:
	set(v):
		_marker = v
		queue_redraw()
	get:
		return _marker
var _hover: int = -1
var _press: int = -1
var _tween: Tween


static func make(captions: Array[Dictionary], on_changed: Callable = Callable()) -> UiTabs:
	var t := UiTabs.new()
	t.tabs = captions
	if on_changed.is_valid():
		t.changed.connect(on_changed)
	return t


func _init() -> void:
	focus_mode = Control.FOCUS_NONE
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_exited.connect(func() -> void:
		_hover = -1
		queue_redraw())


func _ready() -> void:
	_layout()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_inside_tree():
		_layout()


func _get_minimum_size() -> Vector2:
	return Vector2(_rects[-1].end.x if not _rects.is_empty() else 0.0, height)


func set_badge(i: int, count: int) -> void:
	if i < tabs.size() and int(tabs[i].get("badge", 0)) != count:
		tabs[i]["badge"] = count
		queue_redraw()


func select(i: int, emit: bool = true) -> void:
	i = clampi(i, 0, tabs.size() - 1)
	var same := i == index
	index = i
	_slide(not same)
	if emit and not same:
		Audio.play_ui(&"ui.tab")
		changed.emit(i)


func _layout() -> void:
	_rects.clear()
	var f := Ui.font(&"display")
	var x := 0.0
	for t in tabs:
		var w := f.get_string_size(tr(t["text"]).to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
		if t.has("icon"):
			w += font_size * 1.15 + 12.0
		_rects.append(Rect2(x, 0, w, height))
		x += w + gap
	update_minimum_size()
	_slide(false)


func _slide(animated: bool) -> void:
	if _rects.is_empty():
		return
	var r := _rects[clampi(index, 0, _rects.size() - 1)]
	var target := Rect2(r.position.x, height - 6.0, r.size.x, 4.0)
	if _tween != null and _tween.is_valid():
		_tween.kill()
	if not animated or not is_inside_tree():
		_marker_rect = target
		return
	_tween = create_tween()
	_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_tween.tween_property(self, "_marker_rect", target, Ui.NORMAL).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _unhandled_input(event: InputEvent) -> void:
	if not is_visible_in_tree() or tabs.size() < 2:
		return
	if event.is_action_pressed(&"ui_page_up"):
		select(posmod(index - 1, tabs.size()))
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed(&"ui_page_down"):
		select(posmod(index + 1, tabs.size()))
		get_viewport().set_input_as_handled()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var h := _at((event as InputEventMouseMotion).position)
		if h != _hover:
			_hover = h
			queue_redraw()
	elif event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var i := _at((event as InputEventMouseButton).position)
		if (event as InputEventMouseButton).pressed:
			_press = i
		elif i == _press and i >= 0:
			select(i)
		accept_event()


func _at(p: Vector2) -> int:
	for i in _rects.size():
		if _rects[i].grow_individual(gap * 0.5, 0, gap * 0.5, 0).has_point(p):
			return i
	return -1


func _draw() -> void:
	draw_line(Vector2(0, height - 4.0), Vector2(size.x, height - 4.0), Color(Ui.PARCHMENT, 0.14), 1.5)
	var f := Ui.font(&"display")
	for i in tabs.size():
		var r := _rects[i]
		var active := i == index
		var color := Ui.PARCHMENT if active else (Ui.PARCHMENT_DIM if i == _hover and UiInput.can_hover() else Ui.PARCHMENT_FAINT)
		var x := r.position.x
		if tabs[i].has("icon"):
			var s := font_size * 1.1
			draw_texture_rect(Ui.icon(tabs[i]["icon"]), Rect2(x, height * 0.46 - s * 0.5, s, s), false, Ui.AMBER if active else color)
			x += font_size * 1.15 + 12.0
		draw_string(f, Vector2(x, height * 0.46 + font_size * 0.335), tr(tabs[i]["text"]).to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
		var badge: int = tabs[i].get("badge", 0)
		if badge > 0:
			var c := Vector2(r.end.x + 16.0, height * 0.28)
			draw_circle(c, 13.0, Ui.AMBER, true, -1.0, true)
			draw_string(Ui.font(&"number"), c + Vector2(-20, 7), str(badge), HORIZONTAL_ALIGNMENT_CENTER, 40, 21, Ui.INK)
	draw_rect(_marker, Ui.AMBER)
