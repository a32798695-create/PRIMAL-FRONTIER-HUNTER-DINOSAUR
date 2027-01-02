## One mission in the list of the journal: kind, title, place, reward and state.
class_name MissionCard
extends UiPressable

const KINDS: PackedStringArray = ["Story", "Contract", "Daily task", "Expedition"]
const KIND_ICONS: Array[StringName] = [&"journal", &"contract", &"daily", &"expedition"]

var mission: MissionInstance


static func make(m: MissionInstance) -> MissionCard:
	var c := MissionCard.new()
	c.mission = m
	return c


func _get_minimum_size() -> Vector2:
	return Vector2(700, 126)


func _draw() -> void:
	push_scale(lerpf(1.0, 0.985, press_t))
	var d := mission.data
	var r := Rect2(Vector2.ZERO, size)
	var lit := maxf(hover_t * 0.5, select_t)
	var active := mission.is_active()
	var top := Ui.GLASS_LIGHT.lerp(Ui.AMBER_DEEP, lit * 0.40)
	draw_plate(r, Vector4(14, 0, 14, 0), Color(top, 0.86), Color(top.darkened(0.45), 0.86), Color(Ui.PARCHMENT, 0.15).lerp(Ui.AMBER_LIGHT, lit))
	if active:
		draw_rect(Rect2(0, 14, 5, size.y - 28), Ui.AMBER)
	var allowed := Profile.level >= d.required_level
	draw_circle(Vector2(62, size.y * 0.5), 36, Color(Ui.INK, 0.55), true, -1.0, true)
	draw_icon(Ui.icon(KIND_ICONS[d.kind] if allowed else &"lock"), Vector2(62, size.y * 0.5), 46, Ui.AMBER_LIGHT if allowed else Ui.PARCHMENT_FAINT)
	var label := Ui.font(&"label")
	var tracked := Missions.tracked == mission
	draw_caps(label, (tr(KINDS[d.kind]) + ("   " + tr("Followed") if tracked else "")).to_upper(), Vector2(118, 28), 20, Ui.TEAL_LIGHT if tracked else Ui.AMBER)
	var title := tr(d.title).to_upper()
	var right := 190.0
	draw_caps(label, title, Vector2(118, 62), Ui.fit(label, title, 29, size.x - 118 - right, 18), Ui.PARCHMENT if allowed else Ui.PARCHMENT_FAINT)
	if active:
		UiKitDraw.gauge(self, Rect2(118, 92, 250, 8), mission.ratio(), Ui.AMBER, Color(Ui.PARCHMENT, 0.16), 3.0)
		draw_caps(Ui.font(&"number"), "%d / %d" % [mission.progress, mission.goal], Vector2(386, 96), 24, Ui.PARCHMENT_DIM)
	else:
		var t := Db.territory(d.territory)
		var place := tr(t.display_name) if t != null else tr("Anywhere")
		var line := place if allowed else tr("From level %d") % d.required_level
		draw_caps(Ui.font(&"text"), line, Vector2(118, 96), 23, Ui.PARCHMENT_DIM)
	var n := Ui.font(&"number")
	var coins := Ui.number(mission.reward_coins)
	draw_icon(Ui.icon(&"coin"), Vector2(size.x - 148, 46), 30, Ui.AMBER_LIGHT if allowed else Ui.PARCHMENT_FAINT)
	draw_caps(n, coins, Vector2(size.x - 124, 46), 32, Ui.AMBER_LIGHT if allowed else Ui.PARCHMENT_FAINT)
	draw_icon(Ui.icon(&"xp"), Vector2(size.x - 148, 84), 25, Ui.TEAL_LIGHT if allowed else Ui.PARCHMENT_FAINT)
	draw_caps(n, Ui.number(mission.reward_xp), Vector2(size.x - 124, 84), 25, Ui.TEAL_LIGHT if allowed else Ui.PARCHMENT_FAINT)
	draw_set_transform(Vector2.ZERO)
	if should_draw_focus():
		draw_focus(r)
