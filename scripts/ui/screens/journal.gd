## Journal and mission board: what is running, what is offered, and everything about the chosen mission on the right.
## args: tab 0 accepted, 1 offered. The board in a camp opens the same page on the second tab.
class_name JournalScreen
extends UiScreen

const FILTERS: PackedStringArray = ["All", "Story", "Contracts", "Daily", "Expeditions"]
const GOALS: Dictionary = {
	&"hunt": "Hunt", &"tranquilize": "Put to sleep", &"track": "Read tracks", &"spot": "Watch", &"visit": "Reach", &"inspect_nest": "Examine nests",
	&"expedition": "Explore", &"eat": "Eat", &"drink": "Drink", &"mark": "Mark territory", &"prey": "Bring down prey", &"repel_hunters": "Drive hunters away",
	&"defend_nest": "Defend the nest", &"reach": "Reach", &"roar": "Roar", &"duel": "Win a duel"}
const PERIODS: Dictionary = {"night": "Only at night", "day": "Only by day", "morning": "Only in the morning", "evening": "Only in the evening"}

var tabs: UiTabs
var selected: MissionInstance

var _mode: StringName = &"hunter"
var _tab: int = 0
var _filter: int = 0
var _list: VBoxContainer
var _filters: UiSegments
var _detail: PanelContainer
var _cards: Dictionary = {}


func _init() -> void:
	super()
	title = "Journal"
	dim = 0.80


func _build() -> void:
	_mode = Game.mode if Game.mode != &"" else UiState.playable_mode()
	tabs = UiTabs.make([{"text": "Accepted", "icon": &"objective"}, {"text": "Offered", "icon": &"contract"}] as Array[Dictionary], _show_tab)
	tabs.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(tabs)
	header.move_child(tabs, 2)
	var columns := Ui.hbox(34)
	body.add_child(columns)
	var left := Ui.vbox(14)
	left.custom_minimum_size.x = 800.0
	columns.add_child(left)
	_filters = UiSegments.make(FILTERS, 0, func(i: int) -> void:
		_filter = i
		_fill())
	_filters.font_size = 22
	_filters.focus_mode = Control.FOCUS_NONE
	left.add_child(_filters)
	_list = Ui.vbox(12)
	var pad := Ui.margin(8, 6, 16, 10)
	pad.add_child(_list)
	left.add_child(UiScroll.make(pad))
	_detail = Ui.panel(&"Glass")
	_detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	columns.add_child(_detail)
	Events.mission_list_changed.connect(_fill)
	var wanted := int(args.get("tab", 1 if args.get("id", &"journal") == &"missions" or Missions.list_active(_mode).is_empty() else 0))
	_tab = wanted
	tabs.select(wanted, false)
	_fill()


func _first_focus() -> Control:
	return _cards.get(selected)


func _show_tab(index: int) -> void:
	_tab = index
	selected = null
	_fill()
	UiAnim.cascade(_list, Vector2(0, 18), 0.03)
	if UiInput.wants_focus():
		focus_first.call_deferred()


func _fill() -> void:
	var had_focus := _list.get_viewport() != null and _list.get_viewport().gui_get_focus_owner() is MissionCard
	Ui.clear(_list)
	_cards.clear()
	tabs.set_badge(0, Missions.list_active(_mode).size())
	_filters.visible = _tab == 1
	var all := Missions.list_active(_mode) if _tab == 0 else Missions.list_available(_mode)
	# What can be accepted now comes first, then by reward.
	all.sort_custom(func(a: MissionInstance, b: MissionInstance) -> bool:
		var open_a := a.data.required_level <= Profile.level
		var open_b := b.data.required_level <= Profile.level
		if open_a != open_b:
			return open_a
		return a.data.required_level < b.data.required_level if a.data.required_level != b.data.required_level else a.reward_coins < b.reward_coins)
	for m in all:
		if _tab == 1 and _filter > 0 and m.data.kind != _filter - 1:
			continue
		var card := MissionCard.make(m)
		card.pressed.connect(show_mission.bind(m))
		card.highlighted.connect(func() -> void:
			if UiInput.wants_focus():
				show_mission(m))
		_cards[m] = card
		_list.add_child(card)
	if _cards.is_empty():
		_list.add_child(_empty())
	show_mission(selected if _cards.has(selected) else (_cards.keys()[0] if not _cards.is_empty() else null))
	if had_focus and _cards.has(selected):
		(_cards[selected] as Control).grab_focus.call_deferred(not UiInput.wants_focus())


func _empty() -> Control:
	var box := Ui.vbox(16)
	box.add_child(Ui.spacer(Vector2(0, 60), false))
	var icon := Ui.icon_rect(&"objective" if _tab == 0 else &"contract", 84, Ui.PARCHMENT_FAINT)
	icon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.add_child(icon)
	var l := Ui.paragraph("No mission accepted. The board has work for you." if _tab == 0 else "Nothing of this kind at the moment.", &"Body", Ui.PARCHMENT_DIM)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(l)
	if _tab == 0:
		var go := UiButton.make("Show offers", UiButton.Kind.SECONDARY, &"contract", func() -> void: tabs.select(1))
		go.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		box.add_child(go)
	return box


# --- Right side -----------------------------------------------------------------------------------

func show_mission(m: MissionInstance) -> void:
	selected = m
	for c: MissionCard in _cards.values():
		c.selected = c.mission == m
	Ui.clear(_detail)
	if m == null:
		return
	var d := m.data
	var box := Ui.vbox(14)
	_detail.add_child(box)
	box.add_child(Ui.label(MissionCard.KINDS[d.kind], &"Caption", Ui.AMBER))
	var head := Ui.label(d.title, &"Title")
	head.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(head)
	box.add_child(UiRule.make(false, Ui.AMBER))
	box.add_child(Ui.paragraph(d.description, &"Body"))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override(&"h_separation", 30)
	grid.add_theme_constant_override(&"v_separation", 16)
	grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	grid.add_child(UiFact.make("Task", &"objective").set_value(_goal_text(m)))
	var place := Db.territory(d.territory)
	grid.add_child(UiFact.make("Place", &"territory").set_value(tr(place.display_name) if place != null else tr("Anywhere")))
	grid.add_child(UiFact.make("Difficulty", &"danger").set_value("%d / 5" % clampi(d.difficulty, 1, 5), Ui.RED_LIGHT if d.difficulty >= 4 else Ui.PARCHMENT))
	if d.time_limit_s > 0.0:
		grid.add_child(UiFact.make("Time", &"time").set_value(Ui.clock(m.time_left if m.is_active() else d.time_limit_s)))
	box.add_child(Ui.spacer(Vector2(0, 4), false))
	box.add_child(grid)
	for c in _conditions(d):
		var line := Ui.hbox(12)
		line.add_child(Ui.icon_rect(&"info", 26, Ui.TEAL_LIGHT))
		line.add_child(Ui.label(c, &"Small", Ui.TEAL_LIGHT))
		box.add_child(line)
	if m.is_active():
		var bar := UiStatBar.make("Progress", &"objective")
		bar.set_stat(m.ratio(), "%d / %d" % [m.progress, m.goal])
		box.add_child(bar)
	box.add_child(Ui.spacer())
	box.add_child(_reward_line(m))
	box.add_child(_buttons(m))
	UiAnim.enter(box, Vector2(20, 0), 0.0, 0.22)


func _goal_text(m: MissionInstance) -> String:
	var verb := tr(GOALS.get(m.data.type, "Hunt"))
	var what := ""
	var species := Db.dinosaur(m.data.target)
	var territory := Db.territory(m.data.target)
	if species != null:
		what = tr(species.display_name)
	elif territory != null:
		what = tr(territory.display_name)
	var text := "%s: %s" % [verb, what] if what != "" else verb
	return text + ("  x %d" % m.goal if m.goal > 1 else "")


func _conditions(d: MissionData) -> PackedStringArray:
	var out: PackedStringArray = []
	var c := d.conditions
	if c.has("period"):
		out.append(tr(PERIODS.get(str(c["period"]), "Only at night")))
	if c.has("weapon_category"):
		out.append(tr("Only with: %s") % tr(WeaponStore.FILTERS[clampi(int(c["weapon_category"]) + 1, 1, 4)][0]))
	if c.has("min_distance"):
		out.append(tr("Shot from at least %s") % Ui.distance(float(c["min_distance"])))
	if bool(c.get("no_damage", false)):
		out.append(tr("Without being hurt"))
	if bool(c.get("undetected", false)):
		out.append(tr("Without alarming the animal"))
	return out


func _reward_line(m: MissionInstance) -> Control:
	var row := Ui.hbox(16)
	row.add_child(Ui.icon_rect(&"coin", 50, Ui.AMBER_LIGHT))
	row.add_child(Ui.label(Ui.number(m.reward_coins), &"Number"))
	row.add_child(Ui.spacer(Vector2(26, 0), false))
	row.add_child(Ui.icon_rect(&"xp", 40, Ui.TEAL_LIGHT))
	row.add_child(Ui.label(Ui.number(m.reward_xp), &"NumberSmall", Ui.TEAL_LIGHT))
	return row


func _buttons(m: MissionInstance) -> Control:
	var row := Ui.hbox(16)
	if m.is_active():
		var tracked := Missions.tracked == m
		var follow := UiButton.make("Followed" if tracked else "Follow", UiButton.Kind.SECONDARY if tracked else UiButton.Kind.PRIMARY, &"check" if tracked else &"objective", func() -> void:
			Missions.track(m))
		follow.disabled = tracked
		row.add_child(follow)
		if m.location.is_finite() and Game.mode != &"":
			row.add_child(UiButton.make("On the map", UiButton.Kind.SECONDARY, &"map", func() -> void: open_requested.emit(&"map", {"focus": m.location})))
		row.add_child(Ui.spacer())
		row.add_child(UiButton.make("Give up", UiButton.Kind.DANGER, &"close", _abandon.bind(m)))
		return row
	if Profile.level < m.data.required_level:
		row.add_child(Ui.icon_rect(&"lock", 40, Ui.AMBER))
		row.add_child(Ui.label(tr("From level %d") % m.data.required_level, &"Subheading", Ui.AMBER))
		return row
	var accept := UiButton.make("Accept", UiButton.Kind.PRIMARY, &"check", _accept.bind(m))
	accept.click_sound = &""
	accept.height = 88.0
	accept.fixed_width = 380.0
	row.add_child(accept)
	return row


func _accept(m: MissionInstance) -> void:
	if Missions.active.size() >= Missions.MAX_ACTIVE:
		Audio.play_ui(&"ui.error")
		UiModal.ask(self, {"title": "Three missions are enough", "icon": &"objective", "cancel": "", "confirm": "Understood", "text": "Finish one of them or give one up first."})
		return
	if Missions.accept(m):
		Audio.play_ui(&"ui.mission_accept")
		UiHaptics.success()
		selected = m
		tabs.select(0, false)
		_tab = 0
		_fill()


func _abandon(m: MissionInstance) -> void:
	if await UiModal.ask(self, {"title": "Give up this mission?", "icon": &"objective", "danger": true, "confirm": "Give up", "cancel": "Keep it", "text": "Its progress is lost. It returns to the board."}):
		Missions.abandon(m)
