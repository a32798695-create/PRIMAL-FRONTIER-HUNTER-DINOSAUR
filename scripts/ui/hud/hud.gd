## HUD of both modes. Puts the parts into their places (docs/ARCHITECTURE.md 7), keeps them inside the safe area and
## steps aside for optics, menus and cut scenes. Everything the parts show arrives through `Events`.
class_name Hud
extends CanvasLayer

var hunter: bool = true
## Parts by name, for tests and for the menus.
var parts: Dictionary = {}

var _root: Control
var _optics: HudOptics
var _requested: bool = true
var _down: bool = false


func _ready() -> void:
	layer = 10
	UiInput.ensure(get_tree())
	hunter = Game.mode != Game.MODE_DINOSAUR
	_root = Control.new()
	_root.theme = load("res://assets/ui/theme.tres")
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(Ui.full_rect(_root))
	_build()
	_fit()
	get_viewport().size_changed.connect(_fit)
	Events.hud_visibility_requested.connect(func(on: bool) -> void:
		_requested = on
		_refresh())
	Events.binoculars_changed.connect(func(_a: bool, _z: float) -> void: _refresh.call_deferred())
	Events.aim_changed.connect(func(_a: bool, _s: bool) -> void: _refresh.call_deferred())
	Events.player_died.connect(func(_p: Node3D, _c: StringName) -> void: _set_down(true))
	Events.player_respawned.connect(func(_p: Node3D) -> void: _set_down(false))


func _build() -> void:
	_add(&"body", HudBody.new(), Control.PRESET_FULL_RECT)
	_optics = HudOptics.new()
	_add(&"optics", _optics, Control.PRESET_FULL_RECT)
	_add(&"crosshair", HudCrosshair.new(), Control.PRESET_FULL_RECT)
	_add(&"detection", HudDetection.new(), Control.PRESET_FULL_RECT)
	_add(&"status", HudStatus.new(), Control.PRESET_TOP_LEFT, Rect2(24, 24, 536, 236))
	_add(&"compass", HudCompass.new(), Control.PRESET_CENTER_TOP, Rect2(-340, 12, 680, 92))
	_add(&"toasts", HudToasts.new(), Control.PRESET_CENTER_TOP, Rect2(-340, 112 if hunter else 204, 680, 166))
	_add(&"minimap", HudMinimap.new(), Control.PRESET_TOP_RIGHT, Rect2(-300, 24, 276, 276))
	_add(&"banner", HudBanner.new(), Control.PRESET_CENTER_TOP, Rect2(-550, 238, 1100, 260))
	_add(&"trophy", HudTrophy.new(), Control.PRESET_TOP_LEFT, Rect2(24, 276, HudTrophy.WIDTH, 100))
	_add(&"prompt", HudPrompt.new(), Control.PRESET_CENTER_BOTTOM, Rect2(-380, -384, 760, 84))
	if hunter:
		_add(&"weapon", HudWeapon.new(), Control.PRESET_TOP_RIGHT, Rect2(-300, 314, 276, 98))
		_add(&"vitals", HudVitals.new(), Control.PRESET_CENTER_BOTTOM, Rect2(-300, -124, 600, 100))
	else:
		_add(&"dinosaur", HudDinosaur.new(), Control.PRESET_FULL_RECT)
	_buttons()
	(parts[&"minimap"] as HudMinimap).pressed.connect(_open.bind(&"map"))


func _add(id: StringName, part: Control, preset: Control.LayoutPreset, rect: Rect2 = Rect2()) -> void:
	part.name = str(id).capitalize()
	parts[id] = part
	_root.add_child(part)
	part.set_anchors_preset(preset)
	part.offset_left = rect.position.x
	part.offset_top = rect.position.y
	part.offset_right = rect.end.x
	part.offset_bottom = rect.end.y


func _buttons() -> void:
	var box := Ui.vbox(14)
	_add(&"buttons", box, Control.PRESET_TOP_RIGHT, Rect2(-416, 24, 88, 200))
	var pause := UiIconButton.make(&"pause", 88.0, func() -> void: get_tree().call_group(&"game_menus", &"open_menu"))
	var map := UiIconButton.make(&"map", 88.0, _open.bind(&"map"))
	for b: UiIconButton in [pause, map]:
		# In the game the keyboard focus must never rest on a button.
		b.focus_mode = Control.FOCUS_NONE
		box.add_child(b)


func _open(screen: StringName) -> void:
	get_tree().call_group(&"game_menus", &"open_screen", screen)


func _fit() -> void:
	var s := UiSafeArea.insets(get_viewport())
	_root.offset_left = s.x
	_root.offset_top = s.y
	_root.offset_right = -s.z
	_root.offset_bottom = -s.w
	# Full-screen effects ignore the safe area.
	for id: StringName in [&"body", &"optics", &"crosshair", &"detection"]:
		var c: Control = parts[id]
		c.offset_left = -s.x
		c.offset_top = -s.y
		c.offset_right = s.z
		c.offset_bottom = s.w


func _set_down(on: bool) -> void:
	_down = on
	_refresh()


## Optics need the middle of the picture, a fainted player needs none of it.
func _refresh() -> void:
	visible = _requested
	var looking := _optics.active()
	for id: StringName in [&"status", &"minimap", &"weapon", &"vitals", &"banner", &"trophy"]:
		if parts.has(id):
			(parts[id] as HudWidget).set_shown(not looking and not _down)
	for id: StringName in [&"compass", &"crosshair", &"detection", &"prompt", &"dinosaur"]:
		if parts.has(id):
			(parts[id] as HudWidget).set_shown(not _down)
	(parts[&"buttons"] as Control).visible = not looking and not _down
