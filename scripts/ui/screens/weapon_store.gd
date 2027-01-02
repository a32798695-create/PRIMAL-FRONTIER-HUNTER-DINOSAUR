## Weapon store: list with filters on the left, the weapon as a 3D exhibit in the middle, numbers, price and the three
## carrying slots on the right.
class_name WeaponStore
extends UiScreen

const FILTERS: Array = [["All", -1], ["Rifles", WeaponData.Category.RIFLE], ["Shotguns", WeaponData.Category.SHOTGUN],
	["Darts", WeaponData.Category.TRANQUILIZER], ["Special", WeaponData.Category.EXPERIMENTAL]]

var preview: UiPreview3D
var purchase: PurchaseBox

var _current: WeaponData
var _slot: int = 0
var _filter: int = 0
var _list: VBoxContainer
var _scroll: UiScroll
var _cards: Dictionary = {}
var _tabs: UiSegments
var _name: Label
var _class_label: Label
var _text: Label
var _stats: WeaponStats
var _compare: Label
var _slots: Array[UiWeaponSlot] = []
var _equip_box: VBoxContainer
var _burst: UiBurst
var _facts: Dictionary = {}
var _in_hands: UiIconButton
var _hands: bool = false


func _init() -> void:
	super()
	title = "Weapon store"
	dim = 0.80


func _build() -> void:
	var columns := Ui.hbox(30)
	body.add_child(columns)
	columns.add_child(_build_list())
	columns.add_child(_build_exhibit())
	columns.add_child(_build_numbers())
	Events.coins_changed.connect(func(_t: int, _d: int, _r: StringName) -> void: _refresh_all())
	Events.level_up.connect(func(_l: int) -> void: _refresh_all())
	_slot = clampi(int(args.get("slot", 0)), 0, Profile.WEAPON_SLOTS - 1)
	_fill()
	var wanted := Db.weapon(args.get("weapon", &""))
	if wanted == null:
		wanted = Db.weapon(Profile.equipped_weapons[_slot])
	show_weapon(wanted if wanted != null else Db.weapons[0])
	_scroll.glide_to(_cards[_current.id], true)


func _first_focus() -> Control:
	return _cards.get(_current.id)


# --- Left: list -----------------------------------------------------------------------------------

func _build_list() -> Control:
	var box := Ui.vbox(14)
	box.custom_minimum_size.x = 540.0
	var names: PackedStringArray = []
	for f: Array in FILTERS:
		names.append(f[0])
	_tabs = UiSegments.make(names, 0, func(i: int) -> void:
		_filter = i
		_fill()
		if not _cards.has(_current.id) and not _cards.is_empty():
			show_weapon((_cards.values()[0] as StoreCard).data))
	_tabs.font_size = 22
	_tabs.focus_mode = Control.FOCUS_NONE
	box.add_child(_tabs)
	_list = Ui.vbox(10)
	# Room for the focus marks and the scroll bar.
	var pad := Ui.margin(8, 6, 14, 6)
	pad.add_child(_list)
	_scroll = UiScroll.make(pad)
	box.add_child(_scroll)
	return box


func _fill() -> void:
	Ui.clear(_list)
	_cards.clear()
	for w in Db.weapons:
		if int(FILTERS[_filter][1]) != -1 and w.category != FILTERS[_filter][1]:
			continue
		var card := StoreCard.make(w)
		card.selected = _current == w
		card.pressed.connect(show_weapon.bind(w))
		card.highlighted.connect(func() -> void:
			if UiInput.wants_focus():
				show_weapon(w))
		_cards[w.id] = card
		_list.add_child(card)
	UiAnim.cascade(_list, Vector2(-24, 0), 0.03)


func _unhandled_input(event: InputEvent) -> void:
	# Shoulder buttons switch the filter.
	for step: Array in [[&"ui_page_up", -1], [&"ui_page_down", 1]]:
		if event.is_action_pressed(step[0]):
			_tabs.choose(posmod(_filter + int(step[1]), FILTERS.size()))
			get_viewport().set_input_as_handled()


# --- Middle: exhibit ------------------------------------------------------------------------------

func _build_exhibit() -> Control:
	var stack := Control.new()
	stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stack.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	preview = UiPreview3D.new()
	preview.stage = UiPreview3D.Stage.WEAPON
	stack.add_child(Ui.full_rect(preview))
	_burst = UiBurst.new()
	stack.add_child(Ui.full_rect(_burst))
	var tools := Ui.hbox(12)
	tools.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	tools.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	tools.offset_top = 112.0
	_in_hands = UiIconButton.make(&"hunter", 84.0, _toggle_hands)
	_in_hands.tooltip_text = "Show in the hands of the hunter"
	tools.add_child(_in_hands)
	var listen := UiIconButton.make(&"ear", 84.0, func() -> void: Audio.play_2d(StringName(_current.sound_prefix + ".shot"), -5.0))
	listen.click_sound = &""
	listen.tooltip_text = "Listen to a shot"
	tools.add_child(listen)
	stack.add_child(tools)
	var top := Ui.vbox(-4)
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_class_label = Ui.label("", &"CaptionStrong", Ui.AMBER)
	_name = Ui.label("", &"Title")
	_name.clip_text = true
	top.add_child(_class_label)
	top.add_child(_name)
	stack.add_child(top)
	# The words stay readable when something bright stands behind them.
	var shade := TextureRect.new()
	shade.texture = MainMenu.gradient(PackedColorArray([Color(Ui.INK, 0.0), Color(Ui.INK, 0.82), Color(Ui.INK, 0.90)]), PackedFloat32Array([0.0, 0.45, 1.0]), Vector2(0, 1))
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	shade.offset_top = -330.0
	stack.add_child(shade)
	var low := Ui.vbox(18)
	low.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	low.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_text = Ui.paragraph("", &"BodyDim")
	low.add_child(_text)
	low.add_child(UiRule.make())
	var facts := Ui.hbox(18)
	for f: Array in [[&"magazine", "Magazine", &"ammo"], [&"reserve", "Reserve", &"ammo"], [&"penetration", "Armour piercing", &"stat_armor"], [&"noise", "Heard within", &"ear"]]:
		var fact := UiFact.make(f[1], f[2])
		_facts[f[0]] = fact
		facts.add_child(fact)
	low.add_child(facts)
	stack.add_child(low)
	return stack


# --- Right: numbers, price, slots -----------------------------------------------------------------

func _build_numbers() -> Control:
	var panel := Ui.panel(&"Glass")
	panel.custom_minimum_size.x = 510.0
	var box := Ui.vbox(16)
	panel.add_child(box)
	_stats = WeaponStats.new()
	box.add_child(_stats)
	_compare = Ui.paragraph("", &"Small")
	box.add_child(_compare)
	box.add_child(Ui.spacer())
	purchase = PurchaseBox.new()
	purchase.buy_pressed.connect(_on_buy)
	box.add_child(purchase)
	_equip_box = Ui.vbox(12)
	_equip_box.add_child(Ui.label("Carry in slot", &"CaptionStrong"))
	var row := Ui.hbox(12)
	for i in Profile.WEAPON_SLOTS:
		var s := UiWeaponSlot.make(i, Profile.equipped_weapons[i])
		s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		s.custom_minimum_size.x = 100.0
		s.click_sound = &""
		s.pressed.connect(_on_slot.bind(i))
		_slots.append(s)
		row.add_child(s)
	_equip_box.add_child(row)
	box.add_child(_equip_box)
	return panel


func show_weapon(data: WeaponData) -> void:
	if data == null or data == _current:
		return
	_current = data
	UiState.mark_seen(data.id)
	for id: StringName in _cards:
		(_cards[id] as StoreCard).selected = id == data.id
	_name.text = data.display_name
	_class_label.text = "%s · %s" % [tr(UiText.category(data)), tr(UiText.fire_mode(data))]
	_text.text = data.description
	(_facts[&"magazine"] as UiFact).set_value(str(data.magazine_size))
	(_facts[&"reserve"] as UiFact).set_value(str(data.reserve_ammo))
	(_facts[&"penetration"] as UiFact).set_value("%d%%" % roundi(data.penetration * 100.0))
	(_facts[&"noise"] as UiFact).set_value(Ui.distance(data.noise_radius))
	UiAnim.enter(_name, Vector2(-26, 0), 0.0, 0.25)
	UiAnim.enter(_text, Vector2(0, 10), 0.04, 0.25)
	_show_model()
	_refresh()


func _toggle_hands() -> void:
	_hands = not _hands
	_show_model()


## Alone on the turntable, or carried by the hunter. Without a model there is nothing to carry.
func _show_model() -> void:
	var real := ResourceLoader.exists(_current.scene_path)
	_in_hands.visible = real
	_in_hands.selected = _hands and real
	if _hands and real:
		preview.show_hunter(_current)
	else:
		preview.show_weapon(_current)


func _refresh() -> void:
	var owned := Profile.owns_weapon(_current.id)
	var mine := Profile.equipped_weapons.find(_current.id)
	var other := Db.weapon(Profile.equipped_weapons[_slot])
	if other == null:
		other = Db.weapon(Profile.equipped_weapons.filter(func(id: StringName) -> bool: return id != &"").front())
	_stats.show_weapon(_current, other)
	_compare.text = "" if other == null or other == _current else tr("Compared with: %s") % tr(other.display_name)
	_compare.visible = true
	purchase.show_offer(Profile.weapon_purchase_state(_current.id), _current.price, "Buy weapon", tr("Opens at hunter level %d") % _current.required_level)
	_equip_box.visible = owned
	for i in _slots.size():
		_slots[i].weapon_id = Profile.equipped_weapons[i]
		_slots[i].selected = i == mine


func _refresh_all() -> void:
	for c: StoreCard in _cards.values():
		c.queue_redraw()
	_refresh()


# --- Actions --------------------------------------------------------------------------------------

func _on_buy() -> void:
	var data := _current
	if Profile.weapon_purchase_state(data.id) != &"ok":
		Audio.play_ui(&"ui.error")
		return
	var yes := await UiModal.ask(self, {"title": "Confirm purchase", "icon": &"cart", "confirm": "Buy", "sound": &"",
		"text": tr("%s for %s coins. %s coins will remain.") % [tr(data.display_name), Ui.number(data.price), Ui.number(Profile.coins - data.price)]})
	if not yes or not Profile.buy_weapon(data.id):
		return
	Audio.play_ui(&"ui.buy")
	UiHaptics.success()
	_burst.play("Yours")
	# The first free slot takes the new weapon so that it is ready for the next hunt.
	var free := Profile.equipped_weapons.find(&"")
	if free != -1:
		Profile.equip_weapon(data.id, free)
		_slot = free
	_refresh_all()
	UiAnim.enter(_equip_box, Vector2(0, 24), 0.25, 0.35)
	if UiInput.wants_focus():
		_slots[maxi(free, 0)].grab_focus()


func _on_slot(index: int) -> void:
	if not Profile.owns_weapon(_current.id):
		return
	_slot = index
	if Profile.equipped_weapons[index] != _current.id:
		Profile.equip_weapon(_current.id, index)
		Audio.play_ui(&"ui.equip")
		UiHaptics.tap()
		UiAnim.pop(_slots[index], 0.08)
	_refresh_all()
