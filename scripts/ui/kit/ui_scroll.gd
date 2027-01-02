## Scrolling list for touch, wheel, keys and gamepad. Its ends sink into darkness while there is more to see. Buttons
## inside let a swipe pass through to the list.
class_name UiScroll
extends ScrollContainer

var _content: Control
var _vertical: bool = true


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
	scroll_hint_mode = ScrollContainer.SCROLL_HINT_MODE_ALL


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
