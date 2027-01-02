## Settings: Graphics, Controls, Audio, Game. Everything acts at once, so the scene behind the page is the live preview.
class_name SettingsScreen
extends UiScreen

const QUALITY: PackedStringArray = ["Low", "Medium", "High", "Ultra"]
const TABS: Array[Dictionary] = [
	{"text": "Graphics", "icon": &"graphics"}, {"text": "Controls", "icon": &"controls"},
	{"text": "Audio", "icon": &"sound"}, {"text": "Game", "icon": &"settings"}]
## key, title, what changes on the screen
const QUALITY_ROWS: Array = [
	[&"graphics/texture_quality", "Textures", "Sharpness of ground, bark and skin"],
	[&"graphics/shadow_quality", "Shadows", "Resolution, softness and who casts them"],
	[&"graphics/shadow_distance", "Shadow distance", "How far away trees still throw shadows"],
	[&"graphics/view_distance", "View distance", "How far you see forest, herds and people"],
	[&"graphics/vegetation_density", "Vegetation", "Amount of grass, ferns and bushes"],
	[&"graphics/water_quality", "Water", "Waves, reflections, foam and depth"],
	[&"graphics/effects_quality", "Effects", "Dust, leaves, splashes and sparks"],
	[&"graphics/post_processing", "Image finish", "Colour grading, mist and fine contrast"],
]
const TOGGLE_ROWS: Array = [
	[&"graphics/bloom", "Glow", "Bright sky and water shine softly"],
	[&"graphics/sun_shafts", "Sun shafts", "Beams of light between the trunks"],
	[&"graphics/depth_of_field", "Depth of field", "The background blurs while aiming and in menus"],
	[&"graphics/motion_blur", "Motion blur", "Fast turns smear a little, as in a film"],
]

var tabs: UiTabs
## setting key -> SettingRow
var rows: Dictionary = {}

var _list: VBoxContainer
var _scroll: UiScroll
var _side: Control
var _tab: int = 0
var _preset: UiSegments
var _panel: PanelContainer


func _init() -> void:
	super()
	title = "Settings"
	show_wallet = false
	dim = 0.10


func _build() -> void:
	tabs = UiTabs.make(TABS.duplicate(true), _show_tab)
	tabs.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(tabs)
	var columns := Ui.hbox(28)
	body.add_child(columns)
	_panel = Ui.panel(&"GlassDark")
	_panel.custom_minimum_size.x = 1180.0
	_panel.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	columns.add_child(_panel)
	_list = Ui.vbox(13)
	var pad := Ui.margin(14, 8, 26, 14)
	pad.add_child(_list)
	_scroll = UiScroll.make(pad)
	_panel.add_child(_scroll)
	_side = Control.new()
	_side.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	columns.add_child(_side)
	Settings.setting_changed.connect(_on_setting_changed)
	_show_tab(int(args.get("tab", 0)))
	tabs.select(_tab, false)


func _first_focus() -> Control:
	return (rows.values()[0] as SettingRow).control if not rows.is_empty() else null


func _show_tab(index: int) -> void:
	_tab = index
	rows.clear()
	_preset = null
	Ui.clear(_list)
	Ui.clear(_side)
	match index:
		0:
			_graphics()
		1:
			_controls()
		2:
			_audio()
		_:
			_game()
	_scroll.scroll_vertical = 0
	UiAnim.cascade(_list, Vector2(0, 16), 0.018)
	if UiInput.wants_focus():
		focus_first.call_deferred()


# --- Building blocks ------------------------------------------------------------------------------

func _row(key: StringName, text: String, hint: String, control: Control, width: float = 560.0) -> SettingRow:
	var r := SettingRow.make(text, hint, control, width)
	r.key = key
	rows[key if key != &"" else StringName(text)] = r
	_list.add_child(r)
	return r


func _section(text: String) -> void:
	if _list.get_child_count() > 0:
		_list.add_child(Ui.spacer(Vector2(0, 8), false))
	_list.add_child(Ui.label(text, &"Subheading", Ui.AMBER))


func _segments(key: StringName, text: String, hint: String, options: PackedStringArray, values: Array = []) -> void:
	var now: Variant = Settings.get_value(key)
	var index := values.find(now) if not values.is_empty() else int(now)
	_row(key, text, hint, UiSegments.make(options, maxi(index, 0), func(i: int) -> void: Settings.set_value(key, values[i] if not values.is_empty() else i)))


func _toggle(key: StringName, text: String, hint: String) -> void:
	_row(key, text, hint, UiToggle.make(bool(Settings.get_value(key)), func(on: bool) -> void: Settings.set_value(key, on)))


func _slider(key: StringName, text: String, hint: String, low: float, high: float, step: float, format: Callable = Callable()) -> UiSlider:
	var s := UiSlider.make(low, high, step, float(Settings.get_value(key)), func(v: float) -> void: Settings.set_value(key, v))
	if format.is_valid():
		s.formatter = format
	_row(key, text, hint, s)
	return s


## Presets and other rows react when a value was changed somewhere else.
func _on_setting_changed(key: StringName, value: Variant) -> void:
	if rows.has(key):
		var c := (rows[key] as SettingRow).control
		if c is UiToggle:
			(c as UiToggle).on = bool(value)
		elif c is UiSlider:
			(c as UiSlider).value = float(value)
		elif c is UiSegments and key not in [&"graphics/fps_limit", &"game/language", &"game/units_metric"]:
			(c as UiSegments).index = int(value)
	if str(key).begins_with("graphics/"):
		_refresh_preset.call_deferred()


# --- Graphics -------------------------------------------------------------------------------------

func _graphics() -> void:
	_preset = UiSegments.make(["Low", "Medium", "High", "Ultra", "Custom"], int(Settings.get_value(&"graphics/preset")), Settings.apply_preset)
	_preset.passive_index = Settings.Level.CUSTOM
	_row(&"graphics/preset", "Quality", tr("Recommended for this device: %s") % tr(QUALITY[DeviceProfile.recommended_level()]), _preset, 680.0)
	_section("Details")
	for r: Array in QUALITY_ROWS:
		_segments(r[0], r[1], r[2], QUALITY)
	_segments(&"graphics/ambient_occlusion", "Ambient occlusion", "Soft darkness where leaves, rocks and ground meet", ["Off", "Fast", "Full"])
	_section("Light and lens")
	for r: Array in TOGGLE_ROWS:
		_toggle(r[0], r[1], r[2])
	_section("Resolution and speed")
	_slider(&"graphics/render_scale", "3D resolution", "Lower values run faster; text stays sharp", 0.5, 1.0, 0.05)
	_toggle(&"graphics/adaptive_resolution", "Adaptive resolution", "Lowers the 3D resolution by itself when the picture stutters")
	_segments(&"graphics/antialiasing", "Edge smoothing", "FXAA is cheap, MSAA is cleaner", ["Off", "FXAA", "MSAA 2x", "MSAA 4x"])
	_segments(&"graphics/fps_limit", "Frame limit", "30 saves battery and heat", ["30", "45", "60", "90", "120"], [30, 45, 60, 90, 120])
	_toggle(&"graphics/show_fps", "Show frame rate", "Small counter in the lower left corner")


func _refresh_preset() -> void:
	if is_instance_valid(_preset):
		_preset.index = int(Settings.get_value(&"graphics/preset"))


# --- Controls -------------------------------------------------------------------------------------

func _controls() -> void:
	var times := func(v: float) -> String: return "%.2f" % v
	_section("Looking and aiming")
	_slider(&"controls/look_sensitivity", "Look sensitivity", "Turning speed of the camera", 0.2, 3.0, 0.05, times)
	_slider(&"controls/aim_sensitivity", "Aim sensitivity", "Turning speed while aiming", 0.1, 1.5, 0.05, times)
	_toggle(&"controls/invert_y", "Invert up and down", "Swipe up to look down")
	_toggle(&"controls/gyro_aim", "Motion aiming", "Fine aiming by tilting the phone")
	_toggle(&"controls/aim_assist", "Aim assistance", "Slows the sight over a target")
	_toggle(&"controls/vibration", "Vibration", "Shots, steps of giants and purchases can be felt")
	_section("Touch buttons")
	_slider(&"controls/button_scale", "Button size", "", 0.7, 1.4, 0.05)
	_slider(&"controls/joystick_scale", "Joystick size", "", 0.7, 1.4, 0.05)
	_slider(&"controls/button_opacity", "Button opacity", "", 0.2, 1.0, 0.05)
	_toggle(&"controls/fixed_joystick", "Fixed joystick", "Off: it appears under your thumb")
	_toggle(&"controls/left_handed", "Left-handed", "Mirrors joystick and buttons")
	_toggle(&"controls/force_touch_ui", "Always show touch buttons", "Also with mouse, keyboard or gamepad")
	_row(&"", "Button layout", "Move and resize every button", UiButton.make("Edit layout", UiButton.Kind.SECONDARY, &"touch", _edit_layout), 360.0)
	_side_preview()


## Picture of the touch layout in the free area on the right.
func _side_preview() -> void:
	var box := Ui.vbox(12)
	box.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	for m: Array in [[&"hunter", "Hunter mode"], [&"dinosaur", "Dinosaur mode"]]:
		box.add_child(Ui.label(m[1], &"Caption"))
		var frame := Ui.panel(&"GlassDark")
		frame.add_theme_stylebox_override(&"panel", _phone_frame())
		var p := TouchPreview.new()
		p.mode = m[0]
		p.custom_minimum_size = Vector2(0, 300)
		frame.add_child(p)
		box.add_child(frame)
		p.resized.connect(func() -> void: p.custom_minimum_size.y = p.size.x * get_viewport_rect().size.y / get_viewport_rect().size.x)
	_side.add_child(box)


func _phone_frame() -> StyleBox:
	var s := UiPanelStyle.new()
	s.fill = Color(Ui.INK, 0.72)
	s.border = Color(Ui.PARCHMENT, 0.35)
	s.border_width = 2.0
	s.chamfer = Vector4(14, 14, 14, 14)
	s.set_content_margin_all(4.0)
	return s


func _edit_layout() -> void:
	open_requested.emit(&"touch_editor", {})


# --- Audio ----------------------------------------------------------------------------------------

func _audio() -> void:
	# A short sample on the changed bus says more than a number.
	var samples: Dictionary = {
		&"audio/sfx": &"weapon.basic_hunting_rifle.shot", &"audio/ui": &"ui.coin", &"audio/voices": &"dino.parasaurolophus.idle",
		&"audio/ambience": &"amb.bird", &"audio/master": &"ui.equip",
	}
	for r: Array in [[&"audio/master", "Master volume", "Everything together"], [&"audio/music", "Music", "Menu, forest and danger themes"],
			[&"audio/sfx", "Effects", "Shots, steps, impacts"], [&"audio/voices", "Animal voices", "Calls, roars and breathing"],
			[&"audio/ambience", "Nature", "Forest, rain, wind and water"], [&"audio/ui", "Interface", "Buttons, coins and messages"]]:
		var s := _slider(r[0], r[1], r[2], 0.0, 1.0, 0.05)
		if samples.has(r[0]):
			s.released.connect(func(_v: float) -> void: Audio.play_2d(samples[r[0]], -6.0))


# --- Game -----------------------------------------------------------------------------------------

func _game() -> void:
	var locales: Array = Localization.LANGUAGES.keys()
	_segments(&"game/language", "Language", "", PackedStringArray(Localization.LANGUAGES.values()), locales)
	_segments(&"game/units_metric", "Units", "Distances and weights", ["Metric", "Imperial"], [true, false])
	_toggle(&"game/tutorial_hints", "Hints", "Short explanations when something is new")
	_slider(&"game/camera_shake", "Camera shake", "Recoil, heavy steps and roars", 0.0, 1.0, 0.05)
	_slider(&"game/head_bob", "Head movement", "The view sways while walking", 0.0, 1.0, 0.05)
	_section("Data")
	_row(&"", "Reset settings", "Your progress is not touched", UiButton.make("Reset settings", UiButton.Kind.SECONDARY, &"refresh", _reset_settings), 420.0)
	if Game.mode == &"":
		_row(&"", "Delete progress", "Coins, weapons, dinosaurs, missions and trophies", UiButton.make("Delete progress", UiButton.Kind.DANGER, &"trash", _reset_progress), 420.0)
	_section("About")
	_row(&"", "Version %s" % ProjectSettings.get_setting("application/config/version", "1.0"), DeviceProfile.describe(), UiButton.make("Licences", UiButton.Kind.GHOST, &"info", _licences), 300.0)


func _reset_settings() -> void:
	if not await UiModal.ask(self, {"title": "Reset settings?", "icon": &"refresh", "confirm": "Reset", "text": "Graphics, controls, sound and game options return to what suits this device."}):
		return
	var language: String = Settings.get_value(&"game/language")
	for key: StringName in Settings.DEFAULTS:
		if not str(key).begins_with("graphics/"):
			Settings.reset_value(key)
	Settings.set_value(&"game/language", language)
	Settings.apply_preset(DeviceProfile.recommended_level())
	_show_tab(_tab)


## Two questions, because nothing can bring the progress back.
func _reset_progress() -> void:
	if not await UiModal.ask(self, {"title": "Delete all progress?", "icon": &"trash", "danger": true, "confirm": "Delete", "text": tr("You lose %s coins, level %d, %d weapons and %d dinosaurs.") % [Ui.number(Profile.coins), Profile.level, Profile.owned_weapons.size(), Profile.owned_dinosaurs.size()]}):
		return
	if not await UiModal.ask(self, {"title": "Really start again from nothing?", "icon": &"trash", "danger": true, "confirm": "Yes, delete everything", "cancel": "Keep my progress", "text": "This cannot be undone."}):
		return
	Save.reset_progress()
	Events.toast.emit("Progress deleted", &"info", &"trash")
	request_close()


func _licences() -> void:
	var text := "Sofia Sans, Commissioner, Big Shoulders Display: SIL Open Font License 1.1.\nGodot Engine: MIT License, (c) Juan Linietsky, Ariel Manzur and contributors."
	UiModal.ask(self, {"title": "Licences", "icon": &"info", "text": text, "cancel": "", "confirm": "Close", "width": 1100.0})
