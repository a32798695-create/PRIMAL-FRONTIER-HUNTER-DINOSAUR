## A weapon on the wall of the collection: the real one when it is owned, a dark outline otherwise.
class_name WeaponTile
extends UiPressable

var data: WeaponData


static func make(p_data: WeaponData) -> WeaponTile:
	var t := WeaponTile.new()
	t.data = p_data
	return t


func _get_minimum_size() -> Vector2:
	return Vector2(300, 176)


func _draw() -> void:
	push_scale(lerpf(1.0, 0.98, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var owned := Profile.owns_weapon(data.id)
	var lit := maxf(hover_t * 0.5, select_t)
	var top := Ui.GLASS_LIGHT.lerp(Ui.AMBER_DEEP, lit * 0.42)
	draw_plate(r, Vector4(14, 0, 14, 0), Color(top, 0.84), Color(top.darkened(0.45), 0.84), Color(Ui.PARCHMENT, 0.16).lerp(Ui.AMBER_LIGHT, lit))
	UiPictures.draw_weapon(self, data, Rect2(18, 14, size.x - 36, size.y - 74), (Color.WHITE if UiPictures.weapon(data) != null else Ui.PARCHMENT) if owned else Color(0.02, 0.03, 0.028))
	var f := Ui.font(&"label")
	var caption := tr(data.display_name).to_upper()
	draw_caps(f, caption, Vector2(10, size.y - 40), Ui.fit(f, caption, 21, size.x - 20, 14), Ui.PARCHMENT.lerp(Ui.AMBER_LIGHT, select_t) if owned else Ui.PARCHMENT_FAINT, HORIZONTAL_ALIGNMENT_CENTER, size.x - 20)
	var line := tr("In the collection") if owned else tr("Level %d") % data.required_level
	draw_caps(Ui.font(&"label"), line.to_upper(), Vector2(10, size.y - 16), 18, Ui.TEAL_LIGHT if owned else Ui.PARCHMENT_FAINT, HORIZONTAL_ALIGNMENT_CENTER, size.x - 20)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)
