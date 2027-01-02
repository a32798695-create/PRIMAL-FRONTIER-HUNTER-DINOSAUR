## Card in the lower right corner of the main menu: who is going out next and with what. Every tile opens the shop.
class_name MenuLoadout
extends PanelContainer

signal open_requested(id: StringName, args: Dictionary)

var mode: StringName = &"hunter":
	set(value):
		mode = value
		if is_inside_tree():
			refresh()

var _box: VBoxContainer


func _init() -> void:
	theme_type_variation = &"Glass"


func _ready() -> void:
	_box = Ui.vbox(10)
	add_child(_box)
	Events.weapon_selected.connect(func(_s: int, _w: StringName) -> void: refresh())
	Events.dinosaur_selected.connect(func(_d: StringName) -> void: refresh())
	Events.profile_loaded.connect(refresh)
	refresh()


func refresh() -> void:
	Ui.clear(_box)
	if mode == &"dinosaur":
		_build_dinosaur()
	else:
		_build_hunter()


func _head(title: String, caption: String) -> void:
	var row := Ui.hbox(14)
	var t := Ui.label(title, &"Subheading")
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(t)
	var c := Ui.label(caption, &"Caption")
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(c)
	_box.add_child(row)
	_box.add_child(UiRule.make())


func _build_hunter() -> void:
	_head("Loadout", tr("Weapons %d / %d") % [Profile.owned_weapons.size(), Db.weapons.size()])
	var row := Ui.hbox(12)
	_box.add_child(row)
	for slot in Profile.WEAPON_SLOTS:
		var id: StringName = Profile.equipped_weapons[slot]
		var tile := UiWeaponSlot.make(slot, id)
		tile.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tile.pressed.connect(func() -> void: open_requested.emit(&"store", {"weapon": id, "slot": slot}))
		row.add_child(tile)


func _build_dinosaur() -> void:
	var data := Db.dinosaur(Profile.selected_dinosaur)
	if data == null:
		return
	_head(data.display_name, tr("Species %d / %d") % [Profile.owned_dinosaurs.size(), Db.dinosaurs.size()])
	var row := Ui.hbox(18)
	_box.add_child(row)
	for a: StringName in [data.ability_1, data.ability_2]:
		var pair := Ui.hbox(10)
		pair.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pair.add_child(Ui.icon_rect(StringName("ability_" + a), 44, Ui.AMBER))
		var l := Ui.label(UiText.ability_name(a), &"CaptionStrong")
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		pair.add_child(l)
		row.add_child(pair)
	var change := UiButton.make("Change dinosaur", UiButton.Kind.SECONDARY, &"swap", func() -> void: open_requested.emit(&"market", {"dinosaur": data.id}))
	change.height = 66.0
	change.font_size = 27
	_box.add_child(change)
