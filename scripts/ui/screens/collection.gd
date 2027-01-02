## Collection: what the player has seen, hunted, owns and achieved. Species that were never met stay black shapes.
class_name CollectionScreen
extends UiScreen

const TABS: Array[Dictionary] = [
	{"text": "Species", "icon": &"dinosaur"}, {"text": "Weapons", "icon": &"rifle"},
	{"text": "Achievements", "icon": &"achievement"}, {"text": "Territories", "icon": &"territory"}]
const ACTIVITY: Dictionary = {&"day": "Active by day", &"night": "Active at night", &"any": "Active day and night"}

var tabs: UiTabs
var preview: UiPreview3D

var _content: Control
var _tiles: Dictionary = {}
var _count: Label
var _detail: VBoxContainer
var _tab: int = 0


func _init() -> void:
	super()
	title = "Collection"
	show_wallet = false
	dim = 0.80


func _build() -> void:
	_count = Ui.label("", &"NumberSmall", Ui.AMBER_LIGHT)
	_count.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(_count)
	tabs = UiTabs.make(TABS.duplicate(true), _show_tab)
	tabs.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(tabs)
	_content = Control.new()
	_content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(_content)
	_show_tab(int(args.get("tab", 0)))
	tabs.select(_tab, false)


func _first_focus() -> Control:
	return _tiles.values()[0] if not _tiles.is_empty() else null


func _show_tab(index: int) -> void:
	_tab = index
	Ui.clear(_content)
	_tiles.clear()
	preview = null
	match index:
		0:
			_species()
		1:
			_weapons()
		2:
			_goals(Db.achievements.map(func(a: AchievementData) -> Control: return GoalCard.achievement(a)))
			_set_count(Db.achievements.filter(func(a: AchievementData) -> bool: return Achievements.is_unlocked(a.id)).size(), Db.achievements.size())
		_:
			_goals(Db.territories.map(func(t: TerritoryData) -> Control: return GoalCard.territory(t)))
			_set_count(Profile.discovered_territories.size(), Db.territories.size())
	if UiInput.wants_focus():
		focus_first.call_deferred()


func _set_count(found: int, total: int) -> void:
	_count.text = "%d / %d" % [found, total]


## Grid on the left, 3D exhibit with facts on the right.
func _exhibition(columns: int, tiles: Array, stage: UiPreview3D.Stage) -> void:
	var row := Ui.hbox(34)
	_content.add_child(Ui.full_rect(row))
	var grid := GridContainer.new()
	grid.columns = columns
	grid.add_theme_constant_override(&"h_separation", 14)
	grid.add_theme_constant_override(&"v_separation", 14)
	grid.mouse_filter = Control.MOUSE_FILTER_PASS
	for t: Control in tiles:
		grid.add_child(t)
	var pad := Ui.margin(8, 8, 18, 8)
	pad.add_child(grid)
	var scroll := UiScroll.make(pad)
	scroll.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	scroll.custom_minimum_size.x = 980.0
	row.add_child(scroll)
	var right := Control.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(right)
	preview = UiPreview3D.new()
	preview.stage = stage
	preview.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	preview.anchor_bottom = 0.56
	right.add_child(preview)
	var panel := Ui.panel(&"Glass")
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	panel.anchor_top = 0.54
	right.add_child(panel)
	_detail = Ui.vbox(10)
	var inner := Ui.margin(0, 0, 10, 0)
	inner.add_child(_detail)
	panel.add_child(UiScroll.make(inner))
	UiAnim.cascade(grid, Vector2(0, 20), 0.02)


# --- Species --------------------------------------------------------------------------------------

func _species() -> void:
	var tiles: Array = []
	for d in Db.dinosaurs:
		var t := SpeciesTile.make(d, SpeciesTile.Use.COLLECTION)
		t.side = Vector2(300, 196)
		t.pressed.connect(show_species.bind(d))
		t.highlighted.connect(func() -> void:
			if UiInput.wants_focus():
				show_species(d))
		_tiles[d.id] = t
		tiles.append(t)
	_exhibition(3, tiles, UiPreview3D.Stage.ANIMAL)
	_set_count(Db.dinosaurs.filter(func(d: DinosaurData) -> bool: return (_tiles[d.id] as SpeciesTile).is_known()).size(), Db.dinosaurs.size())
	var first := Db.dinosaur(args.get("species", &""))
	show_species(first if first != null else Db.dinosaurs[0])


func show_species(data: DinosaurData) -> void:
	var tile: SpeciesTile = _tiles[data.id]
	for t: SpeciesTile in _tiles.values():
		t.selected = t == tile
	var known := tile.is_known()
	preview.show_dinosaur(data, not known)
	Ui.clear(_detail)
	if not known:
		_detail.add_child(Ui.label("Unknown species", &"Heading"))
		_detail.add_child(Ui.paragraph("Nobody in the camp can name this animal yet. Watch it through the binoculars to enter it here.", &"Body"))
		var places := _habitats(data)
		if places != "":
			_detail.add_child(Ui.paragraph(tr("Traces were found here: %s") % places, &"Small", Ui.TEAL_LIGHT))
		return
	_detail.add_child(Ui.label(data.display_name, &"Heading"))
	var latin := Ui.label(data.latin_name, &"Small", Ui.PARCHMENT_FAINT)
	latin.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_detail.add_child(latin)
	_detail.add_child(Ui.paragraph(data.description, &"Body"))
	_detail.add_child(UiRule.make())
	var grid := _fact_grid()
	grid.add_child(UiFact.make("Length", &"distance").set_value(UiText.length(data.length_m)))
	grid.add_child(UiFact.make("Weight", &"weight").set_value(UiText.mass(data.mass_kg)))
	grid.add_child(UiFact.make("Food", &"food").set_value(UiText.diet(data)))
	grid.add_child(UiFact.make("Behaviour", &"alert").set_value(UiText.temperament(data)))
	grid.add_child(UiFact.make("Habits", &"time").set_value(tr(ACTIVITY.get(data.activity, "Active by day"))))
	grid.add_child(UiFact.make("Hunted", &"trophy").set_value(Ui.number(int(_stat("hunted.", data.id) + _stat("tranquilized.", data.id))), Ui.AMBER_LIGHT))
	var best := _stat("best_mass.", data.id)
	if best > 0.0:
		grid.add_child(UiFact.make("Best trophy", &"star").set_value("%s   %s" % [UiText.length(maxf(_stat("best_length.", data.id), 0.1)), UiText.mass(best)], Ui.AMBER_LIGHT))
	_detail.add_child(grid)
	_detail.add_child(Ui.paragraph(tr("Lives here: %s") % _habitats(data), &"Small", Ui.TEAL_LIGHT))


func _stat(prefix: String, id: StringName) -> float:
	return Profile.get_stat(StringName(prefix + id))


func _habitats(data: DinosaurData) -> String:
	var names: PackedStringArray = []
	for h in data.habitats:
		var t := Db.territory(h)
		if t != null:
			names.append(tr(t.display_name))
	return ", ".join(names)


func _fact_grid() -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override(&"h_separation", 30)
	grid.add_theme_constant_override(&"v_separation", 10)
	grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return grid


# --- Weapons --------------------------------------------------------------------------------------

func _weapons() -> void:
	var tiles: Array = []
	for w in Db.weapons:
		var t := WeaponTile.make(w)
		t.pressed.connect(show_weapon.bind(w))
		t.highlighted.connect(func() -> void:
			if UiInput.wants_focus():
				show_weapon(w))
		_tiles[w.id] = t
		tiles.append(t)
	_exhibition(3, tiles, UiPreview3D.Stage.WEAPON)
	_set_count(Profile.owned_weapons.size(), Db.weapons.size())
	show_weapon(Db.weapon(args.get("weapon", Profile.owned_weapons[0] if not Profile.owned_weapons.is_empty() else Db.weapons[0].id)))


func show_weapon(data: WeaponData) -> void:
	for id: StringName in _tiles:
		(_tiles[id] as WeaponTile).selected = id == data.id
	preview.show_weapon(data)
	Ui.clear(_detail)
	var owned := Profile.owns_weapon(data.id)
	_detail.add_child(Ui.label(UiText.category(data), &"Caption", Ui.AMBER))
	_detail.add_child(Ui.label(data.display_name, &"Heading"))
	_detail.add_child(Ui.paragraph(data.description, &"Body"))
	_detail.add_child(UiRule.make())
	var grid := _fact_grid()
	grid.add_child(UiFact.make("Action", &"reload").set_value(UiText.fire_mode(data)))
	grid.add_child(UiFact.make("Magazine", &"ammo").set_value(str(data.magazine_size)))
	grid.add_child(UiFact.make("Trophies with it", &"trophy").set_value(Ui.number(int(_stat("hunted_with.", data.id))), Ui.AMBER_LIGHT))
	grid.add_child(UiFact.make("State", &"check" if owned else &"lock").set_value(tr("In the collection") if owned else tr("Not owned yet"), Ui.TEAL_LIGHT if owned else Ui.PARCHMENT_DIM))
	_detail.add_child(grid)
	if not owned:
		var go := UiButton.make("Show in the store", UiButton.Kind.SECONDARY, &"store", func() -> void: open_requested.emit(&"store", {"weapon": data.id}))
		go.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		_detail.add_child(go)


# --- Achievements and territories -----------------------------------------------------------------

func _goals(cards: Array) -> void:
	if cards.is_empty():
		_content.add_child(Ui.full_rect(_empty("No achievements are defined yet.")))
		return
	var grid := GridContainer.new()
	grid.columns = 2
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override(&"h_separation", 18)
	grid.add_theme_constant_override(&"v_separation", 16)
	grid.mouse_filter = Control.MOUSE_FILTER_PASS
	for c: Control in cards:
		grid.add_child(c)
	var pad := Ui.margin(4, 4, 22, 20)
	pad.add_child(grid)
	_content.add_child(Ui.full_rect(UiScroll.make(pad)))
	UiAnim.cascade(grid, Vector2(0, 20), 0.025)


func _empty(text: String) -> Control:
	var box := Ui.vbox(10)
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	var icon := Ui.icon_rect(&"journal", 96, Ui.PARCHMENT_FAINT)
	icon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.add_child(icon)
	var l := Ui.label(text, &"Subheading", Ui.PARCHMENT_DIM)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(l)
	return box
