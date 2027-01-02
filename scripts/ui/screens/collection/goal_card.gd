## One line of the achievement or territory list: medal, title, text, progress and reward.
class_name GoalCard
extends PanelContainer


static func achievement(a: AchievementData) -> GoalCard:
	var done := Achievements.is_unlocked(a.id)
	var ratio := 1.0 if done else Achievements.progress(a)
	var c := GoalCard.new()
	c._fill(a.icon, a.title, a.description, done, ratio, "%s / %s" % [Ui.number(mini(int(Profile.get_stat(a.stat)), a.goal)), Ui.number(a.goal)])
	c._reward(a.reward_coins, a.reward_xp, done)
	return c


static func territory(t: TerritoryData) -> GoalCard:
	var known := t.id in Profile.discovered_territories
	var c := GoalCard.new()
	var found := 0
	for p: StringName in Profile.discovered_pois:
		if str(p).begins_with(str(t.id)):
			found += 1
	c._fill(&"territory" if known else &"unknown", t.display_name if known else "Unknown territory", t.description if known else "Nobody has drawn this part of the map yet.", known, -1.0, "")
	var facts := Ui.vbox(4)
	facts.alignment = BoxContainer.ALIGNMENT_CENTER
	facts.custom_minimum_size.x = 250.0
	var licensed := Profile.level >= t.required_level
	facts.add_child(c._pair(&"check" if licensed else &"lock", Ui.tr_static("Licence level %d") % t.required_level, Ui.TEAL_LIGHT if licensed else Ui.AMBER))
	facts.add_child(c._pair(&"danger", HudBanner.DANGER[clampi(t.danger, 0, 5)], Ui.RED_LIGHT if t.danger >= 4 else Ui.PARCHMENT_DIM))
	if found > 0:
		facts.add_child(c._pair(&"viewpoint", Ui.tr_static("Places found: %d") % found, Ui.PARCHMENT_DIM))
	(c.get_child(0) as Container).add_child(facts)
	return c


func _fill(icon: StringName, title: String, text: String, done: bool, ratio: float, progress: String) -> void:
	theme_type_variation = &"GlassAccent" if done else &"GlassDark"
	mouse_filter = Control.MOUSE_FILTER_PASS
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	custom_minimum_size.y = 168.0
	var row := Ui.hbox(22)
	add_child(row)
	var medal := Control.new()
	medal.custom_minimum_size = Vector2(92, 92)
	medal.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	medal.mouse_filter = Control.MOUSE_FILTER_IGNORE
	medal.draw.connect(func() -> void:
		var c := Vector2(46, 46)
		medal.draw_circle(c, 45, Color(Ui.AMBER_DEEP if done else Ui.INK, 0.55), true, -1.0, true)
		medal.draw_arc(c, 44, 0, TAU, 64, Color(Ui.PARCHMENT, 0.16), 3.0, true)
		if ratio > 0.0 or done:
			medal.draw_arc(c, 44, -PI * 0.5, -PI * 0.5 + TAU * (ratio if ratio >= 0.0 else 1.0), 64, Ui.AMBER, 4.0, true)
		medal.draw_texture_rect(Ui.icon(icon), Rect2(20, 20, 52, 52), false, Ui.AMBER_LIGHT if done else Ui.PARCHMENT_DIM))
	row.add_child(medal)
	var texts := Ui.vbox(0)
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texts.alignment = BoxContainer.ALIGNMENT_CENTER
	texts.add_child(Ui.label(title, &"Subheading", Ui.AMBER_LIGHT if done else Ui.PARCHMENT))
	texts.add_child(Ui.paragraph(text, &"Small"))
	if progress != "" and not done:
		texts.add_child(Ui.label(progress, &"NumberSmall", Ui.PARCHMENT_DIM))
	row.add_child(texts)


func _reward(coins: int, xp: int, done: bool) -> void:
	var box := Ui.vbox(2)
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	if done:
		box.add_child(_pair(&"check", "Done", Ui.AMBER_LIGHT))
	else:
		box.add_child(_pair(&"coin", Ui.signed(coins), Ui.AMBER_LIGHT))
		box.add_child(_pair(&"xp", Ui.signed(xp), Ui.TEAL_LIGHT))
	(get_child(0) as Container).add_child(box)


func _pair(icon: StringName, text: String, color: Color) -> Control:
	var row := Ui.hbox(10)
	row.add_child(Ui.icon_rect(icon, 28, color))
	row.add_child(Ui.label(text, &"CaptionStrong", color))
	return row
