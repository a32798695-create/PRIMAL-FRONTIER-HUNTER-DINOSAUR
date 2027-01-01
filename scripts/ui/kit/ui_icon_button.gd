## Square button with one icon: back, close, pause, map, arrows.
class_name UiIconButton
extends UiPressable

@export var icon_name: StringName = &"back":
	set(value):
		icon_name = value
		queue_redraw()
@export var side: float = 84.0
@export var icon_scale: float = 0.50
## Without a plate only the icon is drawn.
@export var plate: bool = true
@export var tint: Color = Ui.PARCHMENT
## Number in the corner, 0 = none.
@export var badge: int = 0:
	set(value):
		badge = value
		queue_redraw()


static func make(p_icon: StringName, p_side: float = 84.0, action: Callable = Callable()) -> UiIconButton:
	var b := UiIconButton.new()
	b.icon_name = p_icon
	b.side = p_side
	if action.is_valid():
		b.pressed.connect(action)
	return b


func _get_minimum_size() -> Vector2:
	return Vector2(side, side)


func _draw() -> void:
	push_scale(lerpf(1.0, 0.92, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var cut := Vector4(14, 0, 14, 0)
	var hot := maxf(maxf(hover_t, press_t), select_t)
	if plate:
		var body := Ui.GLASS.lerp(Ui.AMBER_DEEP, hot * 0.55)
		draw_plate(r, cut, Color(body.lightened(0.06), 0.82), Color(body.darkened(0.1), 0.82), Color(Ui.PARCHMENT, 0.22).lerp(Ui.AMBER_LIGHT, hot))
	var color := tint.lerp(Ui.AMBER_LIGHT, hot * 0.7)
	if disabled:
		color = Color(Ui.PARCHMENT_FAINT, 0.5)
	draw_icon(Ui.icon(icon_name), size * 0.5, side * icon_scale, color)
	if badge > 0:
		var c := Vector2(size.x - 12.0, 12.0)
		draw_circle(c, 15.0, Ui.AMBER, true, -1.0, true)
		draw_caps(Ui.font(&"number"), str(mini(badge, 99)), Vector2(c.x - 20.0, c.y), 24, Ui.INK, HORIZONTAL_ALIGNMENT_CENTER, 40.0)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)
