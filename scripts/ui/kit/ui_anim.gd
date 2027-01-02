## Entrance and exit motions. They move the visual offset of a control, never its layout, so they work inside containers
## and can be interrupted at any time.
class_name UiAnim
extends RefCounted


## Fades in while sliding from `from` (pixels) to its place.
static func enter(c: Control, from: Vector2 = Vector2(0, 24), delay: float = 0.0, time: float = 0.32) -> Tween:
	_stop(c)
	c.offset_transform_enabled = true
	c.offset_transform_position = from
	c.modulate.a = 0.0
	var tw := _tween(c)
	if delay > 0.0:
		tw.tween_interval(delay)
	tw.tween_property(c, "offset_transform_position", Vector2.ZERO, time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(c, "modulate:a", 1.0, time * 0.8).set_trans(Tween.TRANS_SINE)
	return tw


static func leave(c: Control, to: Vector2 = Vector2(0, 16), time: float = 0.18) -> Tween:
	_stop(c)
	c.offset_transform_enabled = true
	var tw := _tween(c)
	tw.tween_property(c, "offset_transform_position", to, time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(c, "modulate:a", 0.0, time).set_trans(Tween.TRANS_SINE)
	return tw


## Children appear one after the other.
static func cascade(parent: Node, from: Vector2 = Vector2(0, 20), step: float = 0.035, start: float = 0.0) -> void:
	var i := 0
	for c in parent.get_children():
		if c is Control and (c as Control).visible:
			enter(c, from, start + i * step)
			i += 1


static func fade(c: CanvasItem, alpha: float, time: float = 0.2) -> Tween:
	_stop(c)
	var tw := _tween(c)
	if alpha > 0.0:
		c.visible = true
	tw.tween_property(c, "modulate:a", alpha, time).set_trans(Tween.TRANS_SINE)
	if alpha <= 0.0:
		tw.tween_callback(c.hide)
	return tw


## Short overshoot, for things that were just earned.
static func pop(c: Control, strength: float = 0.14) -> void:
	_stop(c, &"_pop_tween")
	c.offset_transform_enabled = true
	c.offset_transform_scale = Vector2.ONE * (1.0 + strength)
	var tw := _tween(c, &"_pop_tween")
	tw.tween_property(c, "offset_transform_scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Sideways shake for a refused action.
static func refuse(c: Control) -> void:
	_stop(c, &"_pop_tween")
	c.offset_transform_enabled = true
	var tw := _tween(c, &"_pop_tween")
	for x: float in [10.0, -8.0, 5.0, -3.0, 0.0]:
		tw.tween_property(c, "offset_transform_position", Vector2(x, 0), 0.045).set_trans(Tween.TRANS_SINE)


static func _tween(c: Node, key: StringName = &"_ui_tween") -> Tween:
	var tw := c.create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	c.set_meta(key, tw)
	return tw


static func _stop(c: Node, key: StringName = &"_ui_tween") -> void:
	if c.has_meta(key):
		var old: Tween = c.get_meta(key)
		if old != null and old.is_valid():
			old.kill()
