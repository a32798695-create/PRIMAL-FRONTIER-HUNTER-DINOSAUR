## Scrolling list for touch, wheel, keys and gamepad. Small arrows at its ends show that there is more to see. Buttons
## inside let a swipe pass through to the list.
class_name UiScroll
extends ScrollContainer

var _content: Control
var _vertical: bool = true
var _hints: Control


static func make(content: Control, vertical: bool = true) -> UiScroll:
	var s := UiScroll.new()
	s._content = content
	s._vertical = vertical
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED if vertical else ScrollContainer.SCROLL_MODE_SHOW_NEVER
	s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO if vertical else ScrollContainer.SCROLL_MODE_DISABLED
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if not vertical:
		content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	s.add_child(content)
	return s


func _init() -> void:
	scroll_deadzone = 14
	follow_focus = true
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	size_flags_vertical = Control.SIZE_EXPAND_FILL


func _ready() -> void:
	_open_to_swipes(self)
	get_tree().node_added.connect(_on_node_added)
	_hints = Control.new()
	_hints.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hints.draw.connect(_draw_hints)
	add_child(_hints, false, Node.INTERNAL_MODE_BACK)
	for bar: ScrollBar in [get_h_scroll_bar(), get_v_scroll_bar()]:
		bar.value_changed.connect(func(_v: float) -> void: _hints.queue_redraw())
		bar.changed.connect(_hints.queue_redraw)
	resized.connect(_hints.queue_redraw)


func _draw_hints() -> void:
	var bar: ScrollBar = get_v_scroll_bar() if _vertical else get_h_scroll_bar()
	var before := bar.value > 4.0
	var after := bar.value < bar.max_value - bar.page - 4.0
	var c := Color(Ui.AMBER, 0.85)
	# The container moves all its children with the scroll position, the hints stay where they are.
	_hints.draw_set_transform(Vector2(scroll_horizontal, scroll_vertical))
	if _vertical:
		if before:
			_chevron(Vector2(size.x * 0.5, 12), Vector2(0, -1), c)
		if after:
			_chevron(Vector2(size.x * 0.5, size.y - 12), Vector2(0, 1), c)
	else:
		if before:
			_chevron(Vector2(12, size.y * 0.5), Vector2(-1, 0), c)
		if after:
			_chevron(Vector2(size.x - 12, size.y * 0.5), Vector2(1, 0), c)


func _chevron(at: Vector2, direction: Vector2, color: Color) -> void:
	var side := Vector2(-direction.y, direction.x)
	# The list sinks into darkness before the arrow.
	var half := (size.x if _vertical else size.y) * 0.5
	var outer := at + direction * 12.0
	var inner := outer - direction * 64.0
	var clear := Color(Ui.INK, 0.0)
	var deep := Color(Ui.INK, 0.86)
	_hints.draw_polygon(PackedVector2Array([inner - side * half, inner + side * half, outer + side * half, outer - side * half]), PackedColorArray([clear, clear, deep, deep]))
	_hints.draw_polyline(PackedVector2Array([at - direction * 3.0 + side * 7.0, at + direction * 4.0, at - direction * 3.0 - side * 7.0]), color, 2.5, true)


func _on_node_added(node: Node) -> void:
	if node is BaseButton and is_ancestor_of(node):
		(node as BaseButton).mouse_filter = Control.MOUSE_FILTER_PASS


func _open_to_swipes(node: Node) -> void:
	for b: BaseButton in node.find_children("*", "BaseButton", true, false):
		b.mouse_filter = Control.MOUSE_FILTER_PASS


## Brings a child into view with a short glide.
func glide_to(child: Control, instant: bool = false) -> void:
	await get_tree().process_frame
	if not is_instance_valid(child) or not is_inside_tree():
		return
	var rect := child.get_global_rect()
	var mine := get_global_rect()
	var property := "scroll_vertical" if _vertical else "scroll_horizontal"
	var now: int = get(property)
	var target := now
	if _vertical:
		target = now + int(rect.get_center().y - mine.get_center().y)
	else:
		target = now + int(rect.get_center().x - mine.get_center().x)
	if instant:
		set(property, target)
		return
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(self, property, target, 0.28).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
