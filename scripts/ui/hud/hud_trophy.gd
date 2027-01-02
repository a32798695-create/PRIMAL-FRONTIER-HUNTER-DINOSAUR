## Result of a hunt: the animal, its size and the honest calculation of the payout, line by line.
##
## summary (from scripts/economy/hunt_rewards.gd):
##   coins: int, xp: int, base: int, factors: [{label: String, value: float, hint: String}], length_m: float, mass_kg: float,
##   variant: StringName (&"", &"alpha", &"albino"), tranquilized: bool, zone: StringName, distance_m: float, record: bool
class_name HudTrophy
extends HudWidget

const WIDTH := 620.0
const STAY := 7.5

var _box: VBoxContainer
var _panel: PanelContainer
var _queue: Array = []
var _busy: bool = false
var _skip: bool = false


func _init() -> void:
	super()
	custom_minimum_size = Vector2(WIDTH, 100)


func _ready() -> void:
	Events.trophy_claimed.connect(func(species_id: StringName, summary: Dictionary) -> void:
		_queue.append([species_id, summary])
		if not _busy:
			_run())


func _unhandled_input(event: InputEvent) -> void:
	if _busy and event.is_action_pressed(&"interact"):
		_skip = true


func _run() -> void:
	_busy = true
	while not _queue.is_empty():
		var next: Array = _queue.pop_front()
		await _show(next[0], next[1])
	_busy = false


func _show(species_id: StringName, s: Dictionary) -> void:
	var data := Db.dinosaur(species_id)
	if data == null:
		return
	_skip = false
	_panel = Ui.panel(&"Glass")
	_panel.custom_minimum_size.x = WIDTH
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_panel)
	_box = Ui.vbox(8)
	_panel.add_child(_box)
	_head(data, s)
	_box.add_child(UiRule.make(false, Ui.AMBER))
	var rows: Array[Control] = []
	rows.append(_line("Base value", Ui.number(int(s.get("base", s.get("coins", 0)))), "", Ui.PARCHMENT))
	for f: Dictionary in s.get("factors", []):
		var v := float(f.get("value", 1.0))
		if is_equal_approx(v, 1.0):
			continue
		rows.append(_line(str(f.get("label", "")), "x " + ("%.2f" % v).trim_suffix("0"), str(f.get("hint", "")), Ui.TEAL_LIGHT if v > 1.0 else Ui.RED_LIGHT))
	for r in rows:
		_box.add_child(r)
	_box.add_child(UiRule.make(false, Ui.AMBER))
	var total := Ui.hbox(14)
	total.add_child(Ui.icon_rect(&"coin", 46, Ui.AMBER_LIGHT))
	var coins := Ui.label("0", &"Number")
	total.add_child(coins)
	total.add_child(Ui.spacer())
	total.add_child(Ui.icon_rect(&"xp", 34, Ui.TEAL_LIGHT))
	total.add_child(Ui.label(Ui.signed(int(s.get("xp", 0))), &"NumberSmall", Ui.TEAL_LIGHT))
	_box.add_child(total)
	_panel.modulate.a = 0.0
	# Wrapped texts know their height one frame after they got their width.
	await get_tree().process_frame
	_panel.reset_size()
	# The card grows out of the left edge; the lines follow one by one like an entry in a ledger.
	_panel.position = Vector2(-60, 0)
	_panel.modulate.a = 0.0
	var tw := create_tween().set_parallel()
	tw.tween_property(_panel, "position:x", 0.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(_panel, "modulate:a", 1.0, 0.25)
	for i in rows.size():
		rows[i].modulate.a = 0.0
		tw.tween_property(rows[i], "modulate:a", 1.0, 0.16).set_delay(0.35 + i * 0.16)
	var start := 0.45 + rows.size() * 0.16
	tw.tween_method(func(v: float) -> void: coins.text = Ui.number(roundi(v)), 0.0, float(s.get("coins", 0)), 0.8).set_delay(start).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_callback(Audio.play_ui.bind(&"ui.coin")).set_delay(start)
	var left := STAY
	while left > 0.0 and not _skip:
		await get_tree().process_frame
		left -= get_process_delta_time()
	if not is_inside_tree():
		return
	tw.kill()
	var away := create_tween().set_parallel()
	away.tween_property(_panel, "position:x", -40.0, 0.22).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	away.tween_property(_panel, "modulate:a", 0.0, 0.2)
	await away.finished
	_panel.queue_free()


func _head(data: DinosaurData, s: Dictionary) -> void:
	var row := Ui.hbox(18)
	var picture := Control.new()
	picture.custom_minimum_size = Vector2(112, 112)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.draw.connect(func() -> void:
		picture.draw_circle(Vector2(56, 56), 54, Color(Ui.INK, 0.6), true, -1.0, true)
		picture.draw_arc(Vector2(56, 56), 54, 0, TAU, 64, Ui.AMBER, 2.5, true)
		UiPictures.draw_dinosaur(picture, data, Rect2(12, 12, 88, 88), Ui.PARCHMENT))
	row.add_child(picture)
	var texts := Ui.vbox(0)
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texts.alignment = BoxContainer.ALIGNMENT_CENTER
	var variant: StringName = s.get("variant", &"")
	var caption := "Research trophy" if bool(s.get("tranquilized", false)) else "Hunting trophy"
	if variant != &"":
		caption = "Alpha animal" if variant == &"alpha" else "Albino animal"
	texts.add_child(Ui.label(caption, &"Caption", Ui.AMBER_LIGHT if variant != &"" else Ui.PARCHMENT_DIM))
	var title := Ui.label(data.display_name, &"Heading")
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texts.add_child(title)
	var facts := PackedStringArray()
	if s.has("length_m"):
		facts.append(UiText.length(float(s["length_m"])))
	if s.has("mass_kg"):
		facts.append(UiText.mass(float(s["mass_kg"])))
	if float(s.get("distance_m", 0.0)) > 1.0:
		facts.append(tr("shot from %s") % Ui.distance(float(s["distance_m"])))
	texts.add_child(Ui.label("   ".join(facts), &"Small"))
	row.add_child(texts)
	if bool(s.get("record", false)):
		var mark := Ui.vbox(0)
		mark.alignment = BoxContainer.ALIGNMENT_CENTER
		mark.add_child(Ui.icon_rect(&"trophy", 48, Ui.AMBER_LIGHT))
		mark.add_child(Ui.label("Record", &"Caption", Ui.AMBER_LIGHT))
		row.add_child(mark)
	_box.add_child(row)


func _line(text: String, value: String, hint: String, color: Color) -> Control:
	var box := Ui.vbox(-4)
	var row := Ui.hbox(12)
	var l := Ui.label(text, &"Body")
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.clip_text = true
	row.add_child(l)
	row.add_child(Ui.label(value, &"NumberSmall", color))
	box.add_child(row)
	if hint != "":
		box.add_child(Ui.paragraph(hint, &"Small", Ui.PARCHMENT_FAINT))
	return box
