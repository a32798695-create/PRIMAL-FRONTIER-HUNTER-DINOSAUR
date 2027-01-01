## Dinosaur market: the animal large in the middle, its character on the left, numbers and abilities on the right, all
## species as torn tiles along the bottom. Also the place where the active dinosaur is chosen.
class_name DinosaurMarket
extends UiScreen

var preview: UiPreview3D
var purchase: PurchaseBox

var _current: DinosaurData
var _tiles: Dictionary = {}
var _scroll: UiScroll
var _name: Label
var _latin: Label
var _kind: Label
var _text: Label
var _facts: Dictionary = {}
var _stats: DinosaurStats
var _compare: Label
var _abilities: Array[AbilityRow] = []
var _choose: UiButton
var _burst: UiBurst


func _init() -> void:
	super()
	title = "Dinosaur market"
	dim = 0.78


func _build() -> void:
	var columns := Ui.hbox(28)
	body.add_child(columns)
	var rows := Ui.vbox(12)
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	columns.add_child(rows)
	rows.add_child(_build_exhibit())
	rows.add_child(_build_carousel())
	columns.add_child(_build_numbers())
	Events.coins_changed.connect(func(_t: int, _d: int, _r: StringName) -> void: _refresh_all())
	var first := Db.dinosaur(args.get("dinosaur", &""))
	if first == null:
		first = Db.dinosaur(Profile.selected_dinosaur)
	show_species(first if first != null else Db.dinosaurs[0])
	_scroll.glide_to(_tiles[_current.id], true)


func _first_focus() -> Control:
	return _tiles.get(_current.id)


func _build_exhibit() -> Control:
	var stack := Control.new()
	stack.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	preview = UiPreview3D.new()
	preview.stage = UiPreview3D.Stage.ANIMAL
	preview.placeholder_icon = &"dinosaur"
	Ui.full_rect(preview)
	preview.offset_left = 300.0
	stack.add_child(preview)
	_burst = UiBurst.new()
	Ui.full_rect(_burst)
	_burst.offset_left = 300.0
	stack.add_child(_burst)
	var texts := Ui.vbox(4)
	texts.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	texts.custom_minimum_size.x = 500.0
	_kind = Ui.label("", &"CaptionStrong", Ui.AMBER)
	_name = Ui.label("", &"Title")
	_latin = Ui.label("", &"BodyDim")
	_latin.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_text = Ui.paragraph("", &"Small")
	texts.add_child(_kind)
	texts.add_child(_name)
	texts.add_child(_latin)
	texts.add_child(UiRule.make())
	texts.add_child(_text)
	texts.add_child(Ui.spacer(Vector2(0, 10), false))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override(&"h_separation", 26)
	grid.add_theme_constant_override(&"v_separation", 10)
	grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for f: Array in [[&"length", "Length", &"distance"], [&"height", "Height", &"arrow_up"], [&"mass", "Weight", &"weight"], [&"diet", "Food", &"food"]]:
		var fact := UiFact.make(f[1], f[2])
		_facts[f[0]] = fact
		grid.add_child(fact)
	texts.add_child(grid)
	stack.add_child(texts)
	return stack


func _build_numbers() -> Control:
	var panel := Ui.panel(&"Glass")
	panel.custom_minimum_size.x = 560.0
	var box := Ui.vbox(14)
	panel.add_child(box)
	_stats = DinosaurStats.new()
	box.add_child(_stats)
	_compare = Ui.paragraph("", &"Caption")
	_compare.uppercase = false
	box.add_child(_compare)
	box.add_child(UiRule.make())
	for i in 2:
		var row := AbilityRow.new()
		_abilities.append(row)
		box.add_child(row)
	box.add_child(Ui.spacer())
	purchase = PurchaseBox.new()
	purchase.buy_pressed.connect(_on_buy)
	box.add_child(purchase)
	_choose = UiButton.make("Play this dinosaur", UiButton.Kind.PRIMARY, &"paw", _on_choose)
	_choose.click_sound = &""
	_choose.height = 88.0
	box.add_child(_choose)
	return panel


func _build_carousel() -> Control:
	var row := Ui.hbox(14)
	for d in Db.dinosaurs:
		if not d.playable:
			continue
		var tile := SpeciesTile.make(d)
		tile.pressed.connect(show_species.bind(d))
		tile.highlighted.connect(func() -> void:
			if UiInput.wants_focus():
				show_species(d))
		_tiles[d.id] = tile
		row.add_child(tile)
	var pad := Ui.margin(8, 8, 8, 8)
	pad.add_child(row)
	_scroll = UiScroll.make(pad, false)
	_scroll.size_flags_vertical = Control.SIZE_SHRINK_END
	_scroll.custom_minimum_size.y = 200.0
	UiAnim.cascade(row, Vector2(0, 26), 0.03)
	return _scroll


func _unhandled_input(event: InputEvent) -> void:
	for step: Array in [[&"ui_page_up", -1], [&"ui_page_down", 1]]:
		if event.is_action_pressed(step[0]):
			var ids := _tiles.keys()
			var next: StringName = ids[posmod(ids.find(_current.id) + int(step[1]), ids.size())]
			show_species(Db.dinosaur(next))
			(_tiles[next] as Control).grab_focus(not UiInput.wants_focus())
			get_viewport().set_input_as_handled()


func show_species(data: DinosaurData) -> void:
	if data == null or data == _current:
		return
	_current = data
	UiState.mark_seen(data.id)
	for id: StringName in _tiles:
		(_tiles[id] as SpeciesTile).selected = id == data.id
	_name.text = data.display_name
	_name.add_theme_font_size_override(&"font_size", Ui.fit(Ui.font(&"display"), tr(data.display_name).to_upper(), 66, 660.0, 40))
	_latin.text = data.latin_name
	_kind.text = "%s · %s" % [tr(UiText.tier(data)), tr(UiText.temperament(data))]
	_text.text = data.description
	var metric := bool(Settings.get_value(&"game/units_metric"))
	(_facts[&"length"] as UiFact).set_value(_metres(data.length_m, metric))
	(_facts[&"height"] as UiFact).set_value(_metres(data.height_m, metric))
	(_facts[&"mass"] as UiFact).set_value(_mass(data.mass_kg, metric))
	(_facts[&"diet"] as UiFact).set_value(UiText.diet(data))
	for i in 2:
		_abilities[i].show_ability([data.ability_1, data.ability_2][i])
	for c: Control in [_name, _latin, _text]:
		UiAnim.enter(c, Vector2(-26, 0), 0.0, 0.25)
	preview.show_dinosaur(data, not Profile.dinosaur_mode_unlocked)
	_scroll.glide_to(_tiles[data.id])
	_refresh()


static func _metres(value: float, metric: bool) -> String:
	return "%.1f %s" % [value, Ui.tr_static("m")] if metric else "%.0f %s" % [value * 3.28084, Ui.tr_static("ft")]


static func _mass(kilograms: float, metric: bool) -> String:
	if metric:
		return "%.1f %s" % [kilograms / 1000.0, Ui.tr_static("t")] if kilograms >= 1000.0 else "%d %s" % [roundi(kilograms), Ui.tr_static("kg")]
	return "%s %s" % [Ui.number(roundi(kilograms * 2.20462)), Ui.tr_static("lb")]


func _refresh() -> void:
	var other := Db.dinosaur(Profile.selected_dinosaur)
	_stats.show_species(_current, other)
	_compare.text = tr("Compared with: %s") % tr(other.display_name) if other != null and other != _current else ""
	_compare.visible = _compare.text != ""
	var state := Profile.dinosaur_purchase_state(_current.id)
	purchase.show_offer(state, _current.market_price, "Buy dinosaur", tr("First unlock DINOSAUR MODE: hold %s coins.") % Ui.number(Profile.UNLOCK_COINS))
	_choose.visible = state == &"owned"
	var active := Profile.selected_dinosaur == _current.id
	_choose.disabled = active
	_choose.text = "Chosen" if active else "Play this dinosaur"
	_choose.icon_name = &"check" if active else &"paw"


func _refresh_all() -> void:
	for t: SpeciesTile in _tiles.values():
		t.queue_redraw()
	_refresh()


func _on_buy() -> void:
	var data := _current
	if Profile.dinosaur_purchase_state(data.id) != &"ok":
		Audio.play_ui(&"ui.error")
		return
	var yes := await UiModal.ask(self, {"title": "Confirm purchase", "icon": &"cart", "confirm": "Buy", "sound": &"",
		"text": tr("%s for %s coins. %s coins will remain.") % [tr(data.display_name), Ui.number(data.market_price), Ui.number(Profile.coins - data.market_price)]})
	if not yes or not Profile.buy_dinosaur(data.id):
		return
	Profile.select_dinosaur(data.id)
	Audio.play_ui(&"ui.buy")
	UiHaptics.success()
	_burst.play("Yours")
	preview.with_model(func(model: Node3D) -> void:
		if model.has_method(&"play_action"):
			model.call(&"play_action", &"roar"))
	Audio.play_2d(StringName("dino.%s.roar" % data.id), -4.0)
	_refresh_all()


func _on_choose() -> void:
	if Profile.select_dinosaur(_current.id):
		Audio.play_ui(&"ui.equip")
		UiHaptics.tap()
		preview.with_model(func(model: Node3D) -> void:
			if model.has_method(&"play_action"):
				model.call(&"play_action", &"alert"))
		_refresh_all()
