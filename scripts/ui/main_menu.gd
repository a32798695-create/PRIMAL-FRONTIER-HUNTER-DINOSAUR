## Main menu: title, entries on the left, the player's character in the living scene on the right, pages on top.
class_name MainMenu
extends Control

var host: UiScreenHost
var stage: MenuStage
## Entries by id, for tests and for the focus.
var entries: Dictionary = {}

var _content: Control
var _column: VBoxContainer
var _card: MenuLoadout
var _shown_mode: StringName = &""
var _leaving: bool = false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	UiInput.ensure(get_tree())
	_shown_mode = UiState.playable_mode()
	stage = MenuStage.new()
	stage.stage_ready.connect(_show_character)
	add_child(stage)
	_build_scrims()
	_content = Control.new()
	_content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(Ui.full_rect(_content))
	_build_turntable()
	_build_column()
	_build_corner()
	host = UiScreenHost.new()
	host.stack_changed.connect(_on_stack_changed)
	add_child(host)
	Events.coins_changed.connect(func(_t: int, _d: int, _r: StringName) -> void: refresh())
	Events.profile_loaded.connect(refresh)
	Events.mission_list_changed.connect(refresh)
	Events.dinosaur_selected.connect(func(_d: StringName) -> void: _show_character())
	Events.weapon_selected.connect(func(_slot: int, _w: StringName) -> void: stage.refresh_weapon())
	refresh()
	_enter()
	Audio.play_music(&"music.menu", 2.5)
	if Save.recovered:
		Save.recovered = false
		UiModal.ask.call_deferred(self, {"title": "Save restored", "icon": &"info", "cancel": "", "confirm": "Continue",
			"text": "The latest save was damaged, for example because the phone switched off while writing. The game went back to the save before it."})


## Dark wash under the text so that any background stays readable.
func _build_scrims() -> void:
	var side := TextureRect.new()
	side.texture = gradient(PackedColorArray([Color(Ui.INK, 0.86), Color(Ui.INK, 0.62), Color(Ui.INK, 0.0)]), PackedFloat32Array([0.0, 0.5, 1.0]), Vector2(1, 0))
	side.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	side.custom_minimum_size.x = 960.0
	var foot := TextureRect.new()
	foot.texture = gradient(PackedColorArray([Color(Ui.INK, 0.0), Color(Ui.INK, 0.72)]), PackedFloat32Array([0.0, 1.0]), Vector2(0, 1))
	foot.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	foot.offset_top = -340.0
	var top := TextureRect.new()
	top.texture = gradient(PackedColorArray([Color(Ui.INK, 0.55), Color(Ui.INK, 0.0)]), PackedFloat32Array([0.0, 1.0]), Vector2(0, 1))
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_bottom = 190.0
	for t: TextureRect in [side, foot, top]:
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_SCALE
		add_child(t)


static func gradient(colors: PackedColorArray, offsets: PackedFloat32Array, to: Vector2) -> GradientTexture2D:
	var g := Gradient.new()
	g.colors = colors
	g.offsets = offsets
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CUBIC
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 128
	t.height = 128
	t.fill_to = to
	return t


func _build_column() -> void:
	var safe := UiSafeArea.make(Vector4(64, 34, 56, 34))
	_content.add_child(safe)
	_column = Ui.vbox(4)
	_column.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_column.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	safe.add_child(_column)
	_column.add_child(UiLogo.make(560.0))
	_column.add_child(Ui.spacer(Vector2(0, 22), false))
	var play := _add(&"play", "Play", &"play", "", _on_play)
	play.hero = true
	play.click_sound = &"ui.equip"
	_column.add_child(Ui.spacer(Vector2(0, 10), false))
	_add(&"hunter", "Hunter mode", &"hunter", "First-person hunt", _on_hunter)
	_add(&"dinosaur", "Dinosaur mode", &"dinosaur", "Live as a predator", _on_dinosaur)
	_add(&"store", "Weapon store", &"store", "", host_open.bind(&"store"))
	_add(&"market", "Dinosaur market", &"market", "", host_open.bind(&"market"))
	_add(&"collection", "Collection", &"collection", "Species and trophies", host_open.bind(&"collection"))
	_add(&"settings", "Settings", &"settings", "", host_open.bind(&"settings"))
	if not OS.has_feature("web") and not OS.has_feature("ios"):
		_add(&"exit", "Exit", &"exit", "", _on_exit)
	entries[&"hunter"].highlighted.connect(_preview.bind(&"hunter"))
	entries[&"dinosaur"].highlighted.connect(_preview.bind(&"dinosaur"))


func _add(id: StringName, text: String, icon: StringName, remark: String, action: Callable) -> MenuEntry:
	var e := MenuEntry.make(text, icon, remark, action)
	entries[id] = e
	_column.add_child(e)
	return e


func _build_corner() -> void:
	var safe := UiSafeArea.make(Vector4(64, 30, 56, 34))
	_content.add_child(safe)
	var wallet := UiWallet.new()
	wallet.size_flags_horizontal = Control.SIZE_SHRINK_END
	wallet.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	safe.add_child(wallet)
	_card = MenuLoadout.new()
	_card.mode = _shown_mode
	_card.custom_minimum_size.x = 590.0
	_card.size_flags_horizontal = Control.SIZE_SHRINK_END
	_card.size_flags_vertical = Control.SIZE_SHRINK_END
	_card.open_requested.connect(func(id: StringName, args: Dictionary) -> void: host.open(id, args))
	safe.add_child(_card)


## Free area on the right: dragging turns the character, a tap makes it react.
func _build_turntable() -> void:
	var zone := Control.new()
	zone.set_anchors_preset(Control.PRESET_FULL_RECT)
	zone.anchor_left = 0.42
	zone.mouse_filter = Control.MOUSE_FILTER_STOP
	zone.gui_input.connect(_on_zone_input)
	_content.add_child(zone)


var _drag: bool = false
var _dragged: float = 0.0


func _on_zone_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_drag = (event as InputEventMouseButton).pressed
		if _drag:
			_dragged = 0.0
		elif _dragged < 12.0:
			stage.play_subject()
	elif event is InputEventMouseMotion and _drag:
		var x := (event as InputEventMouseMotion).relative.x
		_dragged += absf(x)
		stage.turn_subject(x * 0.007, x * 0.007 / maxf(get_process_delta_time(), 0.004) * 0.5)


func _process(_delta: float) -> void:
	if UiInput.can_hover():
		stage.look = (get_viewport().get_mouse_position() / size * 2.0 - Vector2.ONE).clampf(-1.0, 1.0)
	else:
		# The phone itself moves the scene a little. Gravity is measured in the landscape frame.
		var g := Input.get_gravity()
		if g.length() > 1.0:
			stage.look = Vector2(clampf(g.x / 4.0, -1.0, 1.0), clampf((g.z + 5.0) / 6.0, -1.0, 1.0))


# --- State ----------------------------------------------------------------------------------------

func refresh() -> void:
	var play: MenuEntry = entries[&"play"]
	var mode := UiState.playable_mode()
	if mode == &"dinosaur":
		var data := Db.dinosaur(Profile.selected_dinosaur)
		play.remark = tr("Continue as %s") % (tr(data.display_name) if data != null else tr("Dinosaur"))
	elif Profile.get_stat(&"hunts") > 0.0 or Profile.coins > 0:
		play.remark = tr("Continue the hunt")
	else:
		play.remark = tr("Begin the hunt")
	var dino: MenuEntry = entries[&"dinosaur"]
	if Profile.dinosaur_mode_unlocked:
		dino.lock_ratio = -1.0
		dino.glowing = false
	else:
		dino.lock_ratio = float(Profile.coins) / Profile.UNLOCK_COINS
		dino.lock_text = "%s / %s" % [Ui.number(mini(Profile.coins, Profile.UNLOCK_COINS)), Ui.number(Profile.UNLOCK_COINS)]
		dino.glowing = Profile.can_unlock_dinosaur_mode()
	(entries[&"store"] as MenuEntry).remark = tr("Weapons %d / %d") % [Profile.owned_weapons.size(), Db.weapons.size()]
	(entries[&"store"] as MenuEntry).badge = affordable_weapons()
	(entries[&"market"] as MenuEntry).remark = tr("Species %d / %d") % [Profile.owned_dinosaurs.size(), Db.dinosaurs.size()]


## Weapons that can be bought now and that the player has not looked at yet.
static func affordable_weapons() -> int:
	var count := 0
	for w in Db.weapons:
		if Profile.weapon_purchase_state(w.id) == &"ok" and UiState.is_new(w.id):
			count += 1
	return count


func _show_character() -> void:
	var path := MenuStage.HUNTER
	var kind := MenuStage.Focus.HUNTER
	if _shown_mode == &"dinosaur":
		var data := Db.dinosaur(Profile.selected_dinosaur)
		path = data.scene_path if data != null else ""
		kind = MenuStage.Focus.DINOSAUR
	stage.focus = kind if stage.show_subject(kind, path) else MenuStage.Focus.WIDE
	_card.mode = _shown_mode


## The character follows the highlighted mode entry.
func _preview(mode: StringName) -> void:
	if mode == &"dinosaur" and not Profile.dinosaur_mode_unlocked:
		return
	if mode != _shown_mode:
		_shown_mode = mode
		_show_character()


func _enter() -> void:
	var i := 0
	for c: Control in _column.get_children():
		UiAnim.enter(c, Vector2(-36, 0), 0.10 + i * 0.045, 0.42)
		i += 1
	UiAnim.enter(_card, Vector2(0, 30), 0.45, 0.4)
	_show_character()
	await get_tree().process_frame
	if is_inside_tree() and host.depth() == 0:
		(entries[&"play"] as Control).grab_focus(not UiInput.wants_focus())


func _on_stack_changed(depth: int) -> void:
	UiAnim.fade(_content, 1.0 if depth == 0 else 0.0, 0.22)
	stage.set_active(depth == 0)
	if depth == 0:
		refresh()
		_card.refresh()
		(entries[&"play"] as Control).grab_focus(not UiInput.wants_focus())


func host_open(id: StringName) -> void:
	host.open(id)


# --- Actions --------------------------------------------------------------------------------------

func _on_play() -> void:
	_start(UiState.playable_mode())


func _on_hunter() -> void:
	_start(&"hunter")


func _on_dinosaur() -> void:
	if Profile.dinosaur_mode_unlocked:
		_start(&"dinosaur")
	elif Profile.can_unlock_dinosaur_mode():
		_unlock()
	else:
		UiAnim.refuse(entries[&"dinosaur"])
		Audio.play_ui(&"ui.error")
		var missing := Profile.UNLOCK_COINS - Profile.coins
		UiModal.ask(self, {"title": "Dinosaur mode is locked", "icon": &"lock", "cancel": "", "confirm": "Back to the hunt",
			"text": tr("Save %s coins as a hunter and the other side of the forest opens. You keep the coins. Still missing: %s.") % [Ui.number(Profile.UNLOCK_COINS), Ui.number(missing)]})


func _unlock() -> void:
	const SCENE := "res://scenes/menus/unlock_sequence.tscn"
	if not ResourceLoader.exists(SCENE):
		if Profile.unlock_dinosaur_mode():
			refresh()
			host.open(&"market")
		return
	var sequence := (load(SCENE) as PackedScene).instantiate()
	get_tree().root.add_child(sequence)
	await sequence.call(&"play")
	_shown_mode = &"dinosaur"
	UiState.remember_mode(&"dinosaur")
	refresh()
	_show_character()
	host.open(&"market")


func _start(mode: StringName) -> void:
	if _leaving or Router.busy:
		return
	_leaving = true
	UiState.remember_mode(mode)
	Save.save_now()
	Router.start_game(mode)


func _on_exit() -> void:
	if await UiModal.ask(self, {"title": "Leave the forest?", "icon": &"exit", "text": "Your progress is saved.", "confirm": "Exit", "cancel": "Stay"}):
		Save.save_now()
		get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		_back()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and is_inside_tree() and not UiModal.is_open(get_tree()):
		_back()


func _back() -> void:
	if _leaving:
		return
	if not host.go_back():
		_on_exit()
