## Full-screen map with a card for the chosen territory, a legend and the own mark. args: focus: Vector3.
class_name MapScreen
extends UiScreen

const WAYPOINT := &"waypoint"

var view: MapView

var _card: PanelContainer
var _mark_at: Vector3 = Vector3.INF
var _clear_button: UiButton


func _init() -> void:
	super()
	title = "Map"
	show_wallet = false
	dim = 0.88


func _build() -> void:
	var hint := Ui.label("Tap the map to choose a place", &"Caption")
	hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(hint)
	header.add_child(Ui.spacer(Vector2(18, 0), false))
	_clear_button = UiButton.make("Remove mark", UiButton.Kind.GHOST, &"close", func() -> void:
		Game.clear_marker(WAYPOINT)
		_clear_button.hide())
	_clear_button.visible = Game.markers.has(WAYPOINT)
	_clear_button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(_clear_button)
	var stack := Control.new()
	stack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	body.add_child(stack)
	var frame := Ui.panel(&"GlassDark")
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stack.add_child(frame)
	view = MapView.new()
	frame.add_child(view)
	view.territory_chosen.connect(_show_territory)
	view.place_chosen.connect(func(at: Vector3) -> void:
		_mark_at = at
		_show_territory(view.chosen))
	_card = Ui.panel(&"Glass")
	_card.custom_minimum_size.x = 540.0
	_card.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_card.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_card.offset_right = -24
	_card.offset_top = 24
	_card.hide()
	stack.add_child(_card)
	var tools := Ui.vbox(14)
	tools.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	tools.grow_vertical = Control.GROW_DIRECTION_BEGIN
	tools.offset_left = 24
	tools.offset_bottom = -24
	stack.add_child(tools)
	tools.add_child(UiIconButton.make(&"plus", 84.0, func() -> void: view.zoom_by(1.35)))
	tools.add_child(UiIconButton.make(&"minus", 84.0, func() -> void: view.zoom_by(1.0 / 1.35)))
	tools.add_child(UiIconButton.make(&"compass_arrow", 84.0, _center_player))
	_ready_view()


func _first_focus() -> Control:
	return view


func _ready_view() -> void:
	# The view gets its size in the next frame.
	await get_tree().process_frame
	view.fit()
	var focus: Variant = args.get("focus")
	if focus is Vector3:
		view.center = Vector2((focus as Vector3).x, (focus as Vector3).z)
		view.zoom = 0.9
	elif Game.has_player():
		view.center = Vector2(Game.player_position().x, Game.player_position().z)
	var here := Db.territory(WorldInfo.territory(view.center.x, view.center.y))
	# The card covers the right side; what matters lies left of it.
	view.center.x += 280.0 / view.zoom
	view.chosen = here
	_show_territory(here)


func _center_player() -> void:
	view.fly_to(Vector2(Game.player_position().x, Game.player_position().z), maxf(view.zoom, 0.7))


func _show_territory(t: TerritoryData) -> void:
	Ui.clear(_card)
	_card.show()
	var box := Ui.vbox(10)
	_card.add_child(box)
	if t != null:
		var known := t.id in Profile.discovered_territories
		box.add_child(Ui.label(HudBanner.DANGER[clampi(t.danger, 0, 5)], &"Caption", Ui.RED_LIGHT if t.danger >= 4 else Ui.AMBER))
		box.add_child(Ui.label(t.display_name if known else "Unknown territory", &"Heading"))
		box.add_child(Ui.paragraph(t.description if known else "Nobody has drawn this part of the map yet.", &"Small"))
		box.add_child(UiRule.make())
		var licensed := Profile.level >= t.required_level
		if Game.mode != Game.MODE_DINOSAUR:
			box.add_child(_line(&"check" if licensed else &"lock", tr("Licence level %d") % t.required_level if not licensed else tr("Licensed: full payment"), Ui.TEAL_LIGHT if licensed else Ui.AMBER))
			if not licensed:
				box.add_child(Ui.paragraph("Until then hunts here pay 40 %.", &"Small"))
		if known:
			box.add_child(_animals(t))
	if _mark_at.is_finite():
		if Game.has_player():
			box.add_child(_line(&"distance", Ui.distance(Game.player_position().distance_to(_mark_at)), Ui.PARCHMENT))
		box.add_child(UiButton.make("Mark this place", UiButton.Kind.PRIMARY, &"mark", _set_mark))
	await get_tree().process_frame
	_card.reset_size()


func _line(icon: StringName, text: String, color: Color) -> Control:
	var row := Ui.hbox(12)
	row.add_child(Ui.icon_rect(icon, 30, color))
	row.add_child(Ui.label(text, &"BodyStrong", color))
	return row


## Species that live here: known ones with their picture, the others as black shapes.
func _animals(t: TerritoryData) -> Control:
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override(&"h_separation", 10)
	flow.add_theme_constant_override(&"v_separation", 10)
	flow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for d in Db.dinosaurs:
		if t.id not in d.habitats:
			continue
		var known := d.id in Profile.discovered_species or Profile.owns_dinosaur(d.id)
		var c := Control.new()
		c.custom_minimum_size = Vector2(76, 76)
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.draw.connect(func() -> void:
			c.draw_circle(Vector2(38, 38), 37, Color(Ui.INK, 0.6), true, -1.0, true)
			UiPictures.draw_dinosaur(c, d, Rect2(9, 9, 58, 58), Ui.PARCHMENT if known else Color(0.25, 0.27, 0.25)))
		flow.add_child(c)
	return flow


func _set_mark() -> void:
	Game.set_marker(WAYPOINT, {"position": _mark_at, "icon": &"mark", "label": "My mark", "color": Ui.TEAL_LIGHT, "kind": &"waypoint"})
	Audio.play_ui(&"ui.equip")
	_clear_button.show()
