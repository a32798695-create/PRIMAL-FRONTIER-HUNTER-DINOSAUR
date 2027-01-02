## What people have to say: names, greetings and hints that are true in the running world.
class_name SmallTalk
extends RefCounted

const WOMEN: Array = ["Ada Lindqvist", "Marta Keller", "Ines Moreau", "Ruth Calloway", "Vera Sokolova", "Nell Hargrove", "Ana Duarte", "Hanna Brandt"]
const MEN: Array = ["Tom Becker", "Elias Grant", "Jonas Hale", "Sam Whitlock", "Viktor Orlov", "Ben Arrowood", "Pete Lawson", "Hugo Marchetti", "Carl Nyberg", "Noah Drummond", "Owen Pike", "Kenji Mori"]
const TRADERS: Array = ["Old Silas", "Walter Finch"]
const LINES: Dictionary = {
	&"worker": ["Mind the ropes. We only put this tent up twice today.", "If you find straight timber out there, tell me where.", "Heard something heavy last night. Nobody slept.",
		"The crates are for the outpost. They always are."],
	&"researcher": ["Wind in your face, always. They smell you long before they see you.", "Fresh tracks have sharp edges. Rain rounds them off within the hour.",
		"Ankylosaurs see poorly but hear every branch.", "Keep away from nests. The parents are never far.", "A calm animal feeds with its head low. Wait for that."],
	&"hunter": ["Aim behind the shoulder, not at the skull. Bone stops a light bullet.", "Crouch in the ferns and they will walk right past you.",
		"One good shot is worth more than five loud ones.", "Never hunt the same valley twice in a day. They learn."],
	&"ranger": ["We walk the ridge road until dusk. Shout if you need us.", "A roar means: go the other way.", "The swamp is off limits without a boat and a big rifle.",
		"Somebody left a fire burning by the lake. Was that you?"],
	&"trader": ["Everything has a price, and mine are fair.", "Come back when your purse is heavier.", "That rifle behind me? Not for beginners."],
}


static func pick_name(model: StringName, number: int) -> String:
	var list := MEN
	if model == &"researcher_f":
		list = WOMEN
	elif model == &"trader":
		list = TRADERS
	return list[absi(number) % list.size()]


## {text, marker (optional): {position, species}}
static func say(h: Human) -> Dictionary:
	if h.role in [&"hunter", &"ranger", &"researcher"] and randf() < 0.55:
		var rumour := _rumour(h)
		if not rumour.is_empty():
			return rumour
	if randf() < 0.25:
		var weather := _weather()
		if weather != "":
			return {"text": weather}
	return {"text": h.tr((LINES[h.role] as Array).pick_random())}


## Tells where an animal the player has not hunted much was seen, and marks the area.
static func _rumour(h: Human) -> Dictionary:
	if Game.population == null or not Game.population.has_method(&"nearest"):
		return {}
	var list := Db.dinosaurs.duplicate()
	list.shuffle()
	for d: DinosaurData in list.slice(0, 5):
		var found: Dictionary = Game.population.call(&"nearest", d.id, h.global_position)
		if found.is_empty() or float(found.get("distance", INF)) > 700.0:
			continue
		var at: Vector3 = found["position"]
		at += Vector3(randf_range(-35, 35), 0, randf_range(-35, 35))
		var t := Db.territory(WorldInfo.territory(at.x, at.z))
		return {"text": h.tr("Saw a %s in the %s, not long ago. I marked it on your map.") % [h.tr(d.display_name), h.tr(t.display_name if t != null else "forest")],
			"marker": {"position": WorldInfo.ground(at), "species": d.id, "label": d.display_name}}
	return {}


static func _weather() -> String:
	match Climate.weather:
		&"rain", &"storm":
			return "Rain drowns your steps, and theirs. Good hunting, bad tracking."
		&"fog":
			return "In this fog you meet them at ten paces. Load before you walk."
	if Climate.time_of_day > 17.0 and Climate.time_of_day < 21.0:
		return "The big ones move at dusk. Be back before dark."
	return ""
