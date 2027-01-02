## Tile for one of the three weapon slots: number, picture and name, or an empty frame.
class_name UiWeaponSlot
extends UiPressable

var slot: int = 0
var weapon_id: StringName = &"":
	set(value):
		weapon_id = value
		queue_redraw()
var tile_height: float = 112.0


static func make(p_slot: int, p_weapon: StringName) -> UiWeaponSlot:
	var s := UiWeaponSlot.new()
	s.slot = p_slot
	s.weapon_id = p_weapon
	return s


func _get_minimum_size() -> Vector2:
	return Vector2(138, tile_height)


func _draw() -> void:
	push_scale(lerpf(1.0, 0.97, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var lit := maxf(maxf(hover_t, press_t), select_t)
	var cut := Vector4(10, 0, 10, 0)
	var body := Ui.GLASS_LIGHT.lerp(Ui.AMBER_DEEP, lit * 0.45)
	draw_plate(r, cut, Color(body, 0.72), Color(body.darkened(0.35), 0.72), Color(Ui.PARCHMENT, 0.20).lerp(Ui.AMBER_LIGHT, lit))
	var data := Db.weapon(weapon_id)
	draw_string(Ui.font(&"number"), Vector2(12, 30), str(slot + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(Ui.AMBER, 0.95))
	if data == null:
		draw_icon(Ui.icon(&"plus"), Vector2(size.x * 0.5, size.y * 0.42), 34, Color(Ui.PARCHMENT_FAINT, 0.9))
		draw_caps(Ui.font(&"label"), tr("Empty").to_upper(), Vector2(0, size.y - 22), 20, Ui.PARCHMENT_FAINT, HORIZONTAL_ALIGNMENT_CENTER, size.x)
	else:
		UiPictures.draw_weapon(self, data, Rect2(14, 14, size.x - 24, size.y - 50), Ui.PARCHMENT)
		var f := Ui.font(&"label")
		var caption := tr(data.display_name).to_upper()
		draw_caps(f, caption, Vector2(6, size.y - 20), Ui.fit(f, caption, 20, size.x - 14, 13), Ui.PARCHMENT_DIM.lerp(Ui.PARCHMENT, lit), HORIZONTAL_ALIGNMENT_CENTER, size.x - 12)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)
