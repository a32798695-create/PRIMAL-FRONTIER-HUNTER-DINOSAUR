## Pause menu of both modes and the way into every page while playing. Other systems open pages through the group:
##   get_tree().call_group(&"game_menus", &"open_screen", &"trader")
class_name PauseMenu
extends CanvasLayer

signal opened()
signal closed()

var host: UiScreenHost
## entry id -> MenuEntry
var entries: Dictionary = {}

var _root: Control
var _menu: Control
var _column: VBoxContainer
var _info: VBoxContainer
var _open: bool = false
## Pages opened directly from the game close back into the game, not into the pause menu.
var _direct: bool = false
var _leaving: bool = false


func _ready() -> void:
	layer = 50
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group(&"game_menus")
	UiInput.ensure(get_tree())
	_root = Control.new()
	_root.theme = load("res://assets/ui/theme.tres")
	add_child(Ui.full_rect(_root))
	_root.hide()
	_build_menu()
	host = UiScreenHost.new()
	_root.add_child(host)
	host.stack_changed.connect(_on_stack_changed)


func is_open() -> bool:
	return _open


func open_menu() -> void:
	if _open or _leaving or Router.busy:
		return
	_direct = false
	_show()
	_menu.show()
	_refresh()
	UiAnim.fade(_menu, 1.0, 0.2)
	for i in _column.get_child_count():
		UiAnim.enter(_column.get_child(i), Vector2(-34, 0), 0.03 + i * 0.03, 0.3)
	UiAnim.enter(_info, Vector2(40, 0), 0.10, 0.35)
	(entries[&"resume"] as Control).grab_focus(not UiInput.wants_focus())


## id as in UiScreenHost.PAGES.
func open_screen(id: StringName, args: Dictionary = {}) -> void:
	if _leaving or Router.busy:
		return
	if not _open:
		_direct = true
		_show()
		_menu.hide()
	if host.open(id, args) == null and _direct and host.depth() == 0:
		close()


func close() -> void:
	if not _open:
		return
	_open = false
	Audio.play_ui(&"ui.close")
	Game.set_paused(false)
	PlayerInput.capture_mouse(true)
	var tw := UiAnim.fade(_root, 0.0, 0.14)
	tw.tween_callback(func() -> void:
		if not _open:
			_root.hide())
	closed.emit()


func _show() -> void:
	_open = true
	Game.set_paused(true)
	PlayerInput.capture_mouse(false)
	_root.modulate.a = 0.0
	_root.show()
	UiAnim.fade(_root, 1.0, 0.16)
	if not _direct:
		Audio.play_ui(&"ui.open")
	opened.emit()


func _on_stack_changed(depth: int) -> void:
	if depth > 0:
		if _menu.visible:
			UiAnim.fade(_menu, 0.0, 0.15).tween_callback(_menu.hide)
		return
	if _direct:
		close()
		return
	_menu.show()
	_refresh()
	UiAnim.fade(_menu, 1.0, 0.2)
	(entries[&"resume"] as Control).grab_focus(not UiInput.wants_focus())


# --- Layout ---------------------------------------------------------------------------------------

func _build_menu() -> void:
	_menu = Control.new()
	_menu.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.add_child(Ui.full_rect(_menu))
	_menu.draw.connect(_draw_scrim)
	var safe := UiSafeArea.make(Vector4(84, 56, 84, 56))
	_menu.add_child(safe)
	var row := Ui.hbox(60)
	safe.add_child(row)
	_column = Ui.vbox(4)
	_column.alignment = BoxContainer.ALIGNMENT_CENTER
	_column.custom_minimum_size.x = 640.0
	row.add_child(_column)
	row.add_child(Ui.spacer())
	_info = Ui.vbox(18)
	_info.alignment = BoxContainer.ALIGNMENT_CENTER
	_info.custom_minimum_size.x = 620.0
	row.add_child(_info)
	_column.add_child(Ui.label("Pause", &"Caption", Ui.AMBER))
	_column.add_child(Ui.label("The forest waits", &"Title"))
	_column.add_child(Ui.spacer(Vector2(0, 20), false))
	_entry(&"resume", "Resume", &"play", "", close).hero = true
	_column.add_child(Ui.spacer(Vector2(0, 8), false))
	_entry(&"map", "Map", &"map", "Territories and places", open_screen.bind(&"map"))
	_entry(&"journal", "Journal", &"journal", "Missions", open_screen.bind(&"journal"))
	if Game.mode == Game.MODE_DINOSAUR:
		_entry(&"collection", "Collection", &"collection", "Species and trophies", open_screen.bind(&"collection"))
	else:
		_entry(&"store", "Equipment", &"rifle", "Weapons and carrying slots", open_screen.bind(&"store"))
	_entry(&"settings", "Settings", &"settings", "", open_screen.bind(&"settings"))
	_entry(&"menu", "Main menu", &"exit", "", _leave)


func _entry(id: StringName, text: String, icon: StringName, remark: String, action: Callable) -> MenuEntry:
	var e := MenuEntry.make(text, icon, remark, action)
	entries[id] = e
	_column.add_child(e)
	return e


func _draw_scrim() -> void:
	var s := _menu.size
	_menu.draw_rect(Rect2(Vector2.ZERO, s), Color(Ui.INK, 0.46))
	var dark := Color(Ui.INK, 0.90)
	var none := Color(Ui.INK, 0.0)
	_menu.draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(s.x * 0.62, 0), Vector2(s.x * 0.46, s.y), Vector2(0, s.y)]), PackedColorArray([dark, none, none, dark]))


func _refresh() -> void:
	Ui.clear(_info)
	var card := Ui.panel(&"Glass")
	var box := Ui.vbox(14)
	card.add_child(box)
	_info.add_child(card)
	var territory := Db.territory(WorldInfo.territory(Game.player_position().x, Game.player_position().z))
	box.add_child(Ui.label("You are here", &"Caption", Ui.AMBER))
	box.add_child(Ui.label(territory.display_name if territory != null else "Wilderness", &"Heading"))
	box.add_child(UiRule.make(false, Ui.AMBER))
	var hours := int(Climate.time_of_day)
	box.add_child(UiFact.make("Time of day", _sky_icon()).set_value("%02d:%02d" % [hours, int((Climate.time_of_day - hours) * 60.0)]))
	box.add_child(UiFact.make("Weather", _weather_icon()).set_value(tr(str(Climate.weather).capitalize())))
	var minutes := (Time.get_ticks_msec() - int(Game.session.get("started", Time.get_ticks_msec()))) / 60000.0
	box.add_child(UiFact.make("Time in the forest", &"time").set_value(tr("%d min") % int(minutes)))
	box.add_child(UiFact.make("Earned on this trip", &"coin").set_value(Ui.signed(int(Game.session.get("coins", 0))), Ui.AMBER_LIGHT))
	box.add_child(UiFact.make("Trophies on this trip" if Game.mode != Game.MODE_DINOSAUR else "Victories on this trip", &"trophy").set_value(str(int(Game.session.get("hunts", 0)))))
	var m := Missions.tracked
	if m != null and m.data != null:
		var mission := Ui.panel(&"GlassDark")
		var lines := Ui.vbox(8)
		mission.add_child(lines)
		lines.add_child(Ui.label("Current mission", &"Caption", Ui.AMBER))
		lines.add_child(Ui.label(m.data.title, &"Subheading"))
		lines.add_child(Ui.paragraph(m.data.description, &"Small"))
		var bar := UiStatBar.make("Progress", &"objective")
		bar.set_stat(m.ratio(), "%d / %d" % [m.progress, m.goal])
		lines.add_child(bar)
		_info.add_child(mission)


func _sky_icon() -> StringName:
	match Climate.period():
		&"night":
			return &"moon"
		&"evening":
			return &"evening"
		&"morning", &"dawn":
			return &"morning"
	return &"sun"


func _weather_icon() -> StringName:
	match Climate.weather:
		&"rain":
			return &"rain"
		&"storm":
			return &"storm"
		&"fog":
			return &"fog"
		&"cloudy", &"overcast":
			return &"cloud"
	return &"sun"


# --- Input ----------------------------------------------------------------------------------------

func _leave() -> void:
	if _leaving:
		return
	var coins := int(Game.session.get("coins", 0))
	var text := tr("Your progress is saved.")
	if coins > 0:
		text = tr("You earned %s coins on this trip.") % Ui.number(coins) + " " + text
	if not await UiModal.ask(_root, {"title": "Back to the main menu?", "icon": &"exit", "text": text, "confirm": "Main menu", "cancel": "Stay"}):
		return
	_leaving = true
	Save.save_now()
	Router.to_menu()


func _unhandled_input(event: InputEvent) -> void:
	if _leaving or Router.busy or event.is_echo():
		return
	if event.is_action_pressed(&"pause") or (_open and event.is_action_pressed(&"ui_cancel")):
		get_viewport().set_input_as_handled()
		back()
	elif event.is_action_pressed(&"map"):
		get_viewport().set_input_as_handled()
		_toggle(&"map")
	elif event.is_action_pressed(&"journal"):
		get_viewport().set_input_as_handled()
		_toggle(&"journal")


func _toggle(id: StringName) -> void:
	if _open and _direct and host.current() != null and host.current().args.get("id") == id:
		host.pop()
	elif not _open:
		open_screen(id)


## Back action and the Android back button: one step back, from the game into the menu.
func back() -> void:
	if not _open:
		open_menu()
	elif not host.go_back():
		close()


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_WM_GO_BACK_REQUEST:
			if is_inside_tree() and not _leaving and not UiModal.is_open(get_tree()):
				back()
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT:
			# A call or another app interrupts: nobody is eaten meanwhile.
			if is_inside_tree() and OS.has_feature("mobile"):
				open_menu()
