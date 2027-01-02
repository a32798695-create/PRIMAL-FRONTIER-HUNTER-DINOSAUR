## Turns a mission step into one readable line for the HUD, for example "Hunt Velociraptor, at night, one shot".
class_name MissionText
extends RefCounted

const VERBS := {
	&"hunt": "Hunt %s", &"tranquilize": "Put to sleep: %s", &"track": "Inspect tracks: %s", &"spot": "Identify with binoculars: %s", &"prey": "Defeat %s",
}
const PLAIN := {
	&"inspect_nest": "Inspect a nest", &"eat": "Eat", &"drink": "Drink", &"mark": "Mark scent posts", &"repel_hunters": "Drive hunters away",
	&"defend_nest": "Defend the nest", &"roar": "Roar in different places", &"duel": "Defeat an alpha",
}
const GROUPS := {
	&"": "any dinosaur", &"small": "small dinosaurs", &"medium": "medium dinosaurs", &"dangerous": "dangerous dinosaurs", &"apex": "apex dinosaurs",
	&"herbivore": "plant-eaters", &"carnivore": "meat-eaters",
}
const PLACES := {
	&"camp": "Visit another camp", &"viewpoint": "Reach a viewpoint", &"bones": "Find a bone field", &"cave": "Find a cave", &"ruin": "Explore a ruin",
	&"waterfall": "Reach the waterfall", &"nest": "Reach a nest", &"lake": "Reach a lake", &"lair": "Find the lair",
}


static func objective(m: MissionInstance) -> String:
	var written: Variant = m.condition("text")
	if written != null:
		return TranslationServer.translate(str(written))
	var out := _action(m)
	var extras := _conditions(m)
	if m.territory() != &"" and m.type() not in [&"visit", &"reach"]:
		out += " (%s)" % _tr(Db.territory(m.territory()).display_name)
	return out if extras.is_empty() else "%s, %s" % [out, ", ".join(extras)]


## "1/3", empty when a single step is enough.
static func counter(m: MissionInstance) -> String:
	return "%d/%d" % [m.progress, m.goal] if m.goal > 1 else ""


static func _action(m: MissionInstance) -> String:
	if PLAIN.has(m.type()):
		return _tr(PLAIN[m.type()])
	if VERBS.has(m.type()):
		return _tr(VERBS[m.type()]) % _animal(m.target())
	var t := Db.territory(m.target())
	if t != null:
		return _tr("Travel to %s") % _tr(t.display_name)
	return _tr(PLACES.get(m.target(), "Reach the marked place"))


static func _animal(target: StringName) -> String:
	var d := Db.dinosaur(target)
	return _tr(d.display_name) if d != null else _tr(GROUPS.get(target, str(target)))


static func _conditions(m: MissionInstance) -> PackedStringArray:
	var out: PackedStringArray = []
	match str(m.condition("period", "")):
		"night":
			out.append(_tr("at night"))
		"day":
			out.append(_tr("in daylight"))
	if str(m.condition("variant", "")) == "alpha":
		out.append(_tr("alpha only"))
	if m.condition("zone") != null:
		out.append(_tr("heart shot") if str(m.condition("zone")) == "heart" else _tr("head shot"))
	if bool(m.condition("one_shot", false)):
		out.append(_tr("a single shot each"))
	if bool(m.condition("unseen", false)):
		out.append(_tr("without being noticed"))
	if bool(m.condition("no_damage", false)):
		out.append(_tr("unharmed"))
	if float(m.condition("min_distance", 0.0)) > 0.0:
		out.append(_tr("from %d m or more") % roundi(float(m.condition("min_distance"))))
	if m.condition("weapon_category") != null:
		out.append(_tr(["with a rifle", "with a shotgun", "with a tranquilizer", "with an experimental weapon"][clampi(int(m.condition("weapon_category")), 0, 3)]))
	return out


static func _tr(text: String) -> String:
	return TranslationServer.translate(text)
