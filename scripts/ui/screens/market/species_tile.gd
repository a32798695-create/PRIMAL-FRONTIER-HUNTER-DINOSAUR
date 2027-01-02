## Tile of one species in the carousel of the dinosaur market and in the collection.
class_name SpeciesTile
extends UiPressable

enum Use { MARKET, COLLECTION }

var data: DinosaurData
var use: Use = Use.MARKET
var side: Vector2 = Vector2(206, 184)


static func make(p_data: DinosaurData, p_use: Use = Use.MARKET) -> SpeciesTile:
	var t := SpeciesTile.new()
	t.data = p_data
	t.use = p_use
	return t


func _get_minimum_size() -> Vector2:
	return side


func is_known() -> bool:
	return use == Use.MARKET or data.id in Profile.discovered_species or Profile.owns_dinosaur(data.id)


func _draw() -> void:
	push_scale(lerpf(1.0, 0.97, press_t))
	var r := Rect2(Vector2.ZERO, size)
	var owned := Profile.owns_dinosaur(data.id)
	var known := is_known()
	var lit := maxf(hover_t * 0.45, select_t)
	var body := Ui.GLASS_LIGHT.lerp(Ui.AMBER_DEEP, lit * 0.42)
	UiKitDraw.torn_plate(self, r, data.order, Color(body, 0.84), Color(body.darkened(0.45), 0.84), Color(Ui.PARCHMENT, 0.16).lerp(Ui.AMBER_LIGHT, lit), 1.6)
	var picture := Rect2(14, 10, size.x - 28, size.y - 66)
	var tint := Ui.PARCHMENT
	if not known:
		tint = Color(0.02, 0.03, 0.028)
	elif use == Use.MARKET and not owned:
		tint = Color(0.36, 0.38, 0.35)
	elif UiPictures.dinosaur(data) != null:
		tint = Color.WHITE
	UiPictures.draw_dinosaur(self, data, picture, tint)
	var f := Ui.font(&"label")
	var caption := tr(data.display_name).to_upper() if known else tr("Unknown").to_upper()
	draw_caps(f, caption, Vector2(8, size.y - 44), Ui.fit(f, caption, 21, size.x - 18, 14), Ui.PARCHMENT.lerp(Ui.AMBER_LIGHT, select_t) if known else Ui.PARCHMENT_FAINT, HORIZONTAL_ALIGNMENT_CENTER, size.x - 16)
	_draw_state(Vector2(size.x * 0.5, size.y - 19), owned, known)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)


func _draw_state(at: Vector2, owned: bool, known: bool) -> void:
	var number := Ui.font(&"number")
	var label := Ui.font(&"label")
	if use == Use.COLLECTION:
		var hunts := int(Profile.get_stat(StringName("hunted." + data.id)))
		if known:
			_pair(at, &"trophy", Ui.number(hunts), number, 23, Ui.PARCHMENT_DIM if hunts == 0 else Ui.AMBER_LIGHT)
		return
	match Profile.dinosaur_purchase_state(data.id):
		&"owned":
			var active := Profile.selected_dinosaur == data.id
			_pair(at, &"check", tr("Chosen" if active else "Owned").to_upper(), label, 20, Ui.AMBER if active else Ui.TEAL_LIGHT)
		&"ok":
			_pair(at, &"coin", Ui.number(data.market_price), number, 25, Ui.AMBER_LIGHT)
		&"coins":
			_pair(at, &"coin", Ui.number(data.market_price), number, 25, Ui.PARCHMENT_FAINT)
		_:
			_pair(at, &"lock", Ui.number(data.market_price) if data.market_price > 0 else tr("Locked").to_upper(), number if data.market_price > 0 else label, 22, Ui.PARCHMENT_FAINT)


func _pair(center: Vector2, icon: StringName, text: String, f: Font, fs: int, color: Color) -> void:
	var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var total := w + fs + 6.0
	draw_icon(Ui.icon(icon), Vector2(center.x - total * 0.5 + fs * 0.5, center.y), fs * 1.05, color)
	draw_caps(f, text, Vector2(center.x - total * 0.5 + fs + 6.0, center.y), fs, color)
