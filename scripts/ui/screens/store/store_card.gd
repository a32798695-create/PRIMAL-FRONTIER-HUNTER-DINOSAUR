## Row in the list of the weapon store. What is not owned stays dark, carries its price or a lock and never looks ready.
class_name StoreCard
extends UiPressable

var data: WeaponData


static func make(p_data: WeaponData) -> StoreCard:
	var c := StoreCard.new()
	c.data = p_data
	return c


func _get_minimum_size() -> Vector2:
	return Vector2(480, 112)


func _draw() -> void:
	push_scale(lerpf(1.0, 0.985, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var state := Profile.weapon_purchase_state(data.id)
	var owned := state == &"owned"
	var slot := Profile.equipped_weapons.find(data.id)
	var lit := maxf(hover_t * 0.45, select_t)
	var cut := Vector4(12, 0, 12, 0)
	var body := Ui.GLASS_LIGHT.lerp(Ui.AMBER_DEEP, lit * 0.42)
	draw_plate(r, cut, Color(body, 0.80), Color(body.darkened(0.35), 0.80), Color(Ui.PARCHMENT, 0.15).lerp(Ui.AMBER_LIGHT, lit))
	if select_t > 0.0:
		draw_rect(Rect2(0, 14, 5, (size.y - 28) * select_t), Ui.AMBER)
	# Picture well.
	var well := Rect2(14, 10, 190, size.y - 20)
	draw_plate(well, Vector4(8, 0, 8, 0), Color(Ui.INK, 0.62), Color(Ui.INK, 0.30))
	var tint := Ui.PARCHMENT if owned else Color(0.30, 0.33, 0.31, 1.0 if state != &"level" else 0.75)
	UiPictures.draw_weapon(self, data, well.grow_individual(-10, -12, -10, -12), tint)
	var x := 222.0
	var display := Ui.font(&"display")
	var caption := tr(data.display_name).to_upper()
	var fs := Ui.fit(display, caption, 32, size.x - x - 16, 20)
	draw_string(display, Vector2(x, 42), caption, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Ui.PARCHMENT if owned or lit > 0.5 else Ui.PARCHMENT_DIM)
	draw_string(Ui.font(&"text"), Vector2(x, 68), tr(UiText.fire_mode(data)), HORIZONTAL_ALIGNMENT_LEFT, size.x - x - 16, 21, Ui.PARCHMENT_FAINT)
	_draw_state(Vector2(x, 90), state, slot)
	if state == &"ok" and UiState.is_new(data.id):
		draw_circle(Vector2(size.x - 18, 20), 7, Ui.AMBER, true, -1.0, true)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)


func _draw_state(at: Vector2, state: StringName, slot: int) -> void:
	var label := Ui.font(&"label")
	var number := Ui.font(&"number")
	match state:
		&"owned":
			if slot >= 0:
				draw_icon(Ui.icon(&"check"), at + Vector2(11, 0), 24, Ui.AMBER)
				draw_caps(label, (tr("Slot %d") % (slot + 1)).to_upper(), at + Vector2(32, 0), 22, Ui.AMBER)
			else:
				draw_icon(Ui.icon(&"check"), at + Vector2(11, 0), 24, Ui.TEAL)
				draw_caps(label, tr("Owned").to_upper(), at + Vector2(32, 0), 22, Ui.TEAL_LIGHT)
		&"ok":
			draw_icon(Ui.icon(&"coin"), at + Vector2(12, 0), 28, Ui.AMBER)
			draw_caps(number, Ui.number(data.price), at + Vector2(34, 0), 28, Ui.AMBER_LIGHT)
		&"coins":
			draw_icon(Ui.icon(&"coin"), at + Vector2(12, 0), 28, Ui.PARCHMENT_FAINT)
			draw_caps(number, Ui.number(data.price), at + Vector2(34, 0), 28, Ui.PARCHMENT_FAINT)
		_:
			draw_icon(Ui.icon(&"lock"), at + Vector2(11, 0), 24, Ui.PARCHMENT_FAINT)
			draw_caps(label, (tr("Level %d") % data.required_level).to_upper(), at + Vector2(32, 0), 22, Ui.PARCHMENT_FAINT)
