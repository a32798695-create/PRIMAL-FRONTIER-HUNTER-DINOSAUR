## Base of everything that can be pressed. Turns the engine's button states into smooth values that the subclasses draw
## with, and gives all of them the same sound, touch and focus behaviour.
class_name UiPressable
extends BaseButton

## Mouse is over it or a key or gamepad moved the focus here.
signal highlighted()

@export var click_sound: StringName = &"ui.click"
@export var hover_sound: StringName = &"ui.hover"

## The item that is chosen in its group; independent of focus.
var selected: bool = false:
	set(value):
		if selected == value:
			return
		selected = value
		_animate(&"select_t", 1.0 if value else 0.0, Ui.SLOW)

## Animated 0..1.
var hover_t: float = 0.0:
	set(value):
		hover_t = value
		queue_redraw()
var press_t: float = 0.0:
	set(value):
		press_t = value
		queue_redraw()
var select_t: float = 0.0:
	set(value):
		select_t = value
		queue_redraw()

var _tweens: Dictionary = {}
var _lit: bool = false


func _init() -> void:
	focus_mode = Control.FOCUS_ALL
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_entered.connect(_refresh)
	mouse_exited.connect(_refresh)
	focus_entered.connect(_refresh)
	focus_exited.connect(_refresh)
	button_down.connect(_on_down)
	button_up.connect(_on_up)
	pressed.connect(_on_click)


func _ready() -> void:
	UiInput.ensure(get_tree())


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED:
		update_minimum_size()
		queue_redraw()
	elif what == NOTIFICATION_VISIBILITY_CHANGED and not is_visible_in_tree():
		_lit = false
		hover_t = 0.0
		press_t = 0.0


## True while the control should look active because of the pointer or the focus.
func is_lit() -> bool:
	return (is_hovered() and UiInput.can_hover()) or (has_focus(true) and UiInput.wants_focus())


func _refresh() -> void:
	var lit := is_lit() and not disabled
	if lit == _lit:
		queue_redraw()
		return
	_lit = lit
	_animate(&"hover_t", 1.0 if lit else 0.0, Ui.NORMAL)
	if lit:
		if hover_sound != &"" and is_visible_in_tree():
			Audio.play_ui(hover_sound)
		highlighted.emit()


func _on_down() -> void:
	_animate(&"press_t", 1.0, 0.06)


func _on_up() -> void:
	_animate(&"press_t", 0.0, Ui.SLOW)
	_refresh()


func _on_click() -> void:
	if click_sound != &"":
		Audio.play_ui(click_sound)


func _animate(property: StringName, target: float, time: float) -> void:
	var old: Tween = _tweens.get(property)
	if old != null and old.is_valid():
		old.kill()
	if not is_inside_tree():
		set(property, target)
		return
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(self, NodePath(property), target, time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_tweens[property] = tw


# --- Drawing helpers ------------------------------------------------------------------------------

## Scales everything drawn afterwards around the centre, used for the press reaction.
func push_scale(amount: float) -> void:
	draw_set_transform(size * 0.5 * (1.0 - amount), 0.0, Vector2(amount, amount))


func draw_plate(rect: Rect2, cut: Vector4, top: Color, bottom: Color, edge: Color = Color.TRANSPARENT, edge_width: float = 1.5) -> void:
	var shape := UiPanelStyle.outline(rect, cut)
	var colors := PackedColorArray()
	for p in shape:
		colors.append(top.lerp(bottom, clampf((p.y - rect.position.y) / maxf(rect.size.y, 1.0), 0.0, 1.0)))
	draw_polygon(shape, colors)
	if edge.a > 0.0:
		shape = UiPanelStyle.outline(rect.grow(-edge_width * 0.5), cut)
		shape.append(shape[0])
		draw_polyline(shape, edge, edge_width, true)


## Plate whose colour fades out to the right, for list rows.
func draw_fade(rect: Rect2, color: Color, end: float = 0.0) -> void:
	draw_polygon(PackedVector2Array([rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]),
			PackedColorArray([color, Color(color, color.a * end), Color(color, color.a * end), color]))


## Corner brackets around the focused control.
func draw_focus(rect: Rect2, strength: float = 1.0) -> void:
	if strength <= 0.01:
		return
	var r := rect.grow(6.0)
	var n := minf(18.0, minf(r.size.x, r.size.y) * 0.3)
	var c := Color(Ui.AMBER_LIGHT, strength)
	for corner: Array in [[r.position, Vector2(1, 1)], [Vector2(r.end.x, r.position.y), Vector2(-1, 1)], [r.end, Vector2(-1, -1)], [Vector2(r.position.x, r.end.y), Vector2(1, -1)]]:
		var at: Vector2 = corner[0]
		var d: Vector2 = corner[1]
		draw_polyline(PackedVector2Array([at + Vector2(d.x * n, 0), at, at + Vector2(0, d.y * n)]), c, 2.5, true)


func draw_icon(texture: Texture2D, center: Vector2, icon_size: float, color: Color) -> void:
	if texture != null:
		draw_texture_rect(texture, Rect2(center - Vector2.ONE * icon_size * 0.5, Vector2.ONE * icon_size), false, color)


## Draws capitals centred on y by their visible height, which looks better than centring by line height.
func draw_caps(f: Font, text: String, at: Vector2, font_size: int, color: Color, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0) -> void:
	draw_string(f, Vector2(at.x, at.y + font_size * 0.335), text, align, width, font_size, color)


func should_draw_focus() -> bool:
	return has_focus(true) and UiInput.wants_focus()
