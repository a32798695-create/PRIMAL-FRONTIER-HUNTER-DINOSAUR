## Names and sentences for ids and enums of the data tables. Everything returned here is English source text that still
## goes through the translation.
class_name UiText
extends RefCounted

const ABILITIES: Dictionary = {
	&"pounce": ["Pounce", "Leaps up to nine metres and pins small prey to the ground."],
	&"pack_call": ["Pack call", "Calls two pack mates that hunt beside you for 25 seconds."],
	&"venom_spit": ["Venom spit", "Spits venom that blinds and slows the target for four seconds."],
	&"frill_display": ["Frill display", "Spreads the frill; small and medium enemies nearby run away."],
	&"headbutt": ["Headbutt", "Short charge with the skull that throws the target far back."],
	&"adrenaline": ["Adrenaline", "Runs 45 percent faster for six seconds."],
	&"resonant_call": ["Resonant call", "A deep call that reveals animals around you and heals the herd."],
	&"fleet_foot": ["Fleet foot", "A long sprint that costs no energy."],
	&"tail_sweep": ["Tail sweep", "Spiked tail strikes everything behind and beside you."],
	&"plate_flush": ["Plate flush", "Blood colours the plates: enemies hesitate and wounds close."],
	&"horn_charge": ["Horn charge", "Charges in a straight line; nothing stops you."],
	&"shield_stance": ["Shield stance", "The bony frill takes 80 percent of damage from the front."],
	&"ambush_sprint": ["Ambush sprint", "Five seconds of the fastest run in the wilderness."],
	&"ram": ["Ram", "A horned blow that staggers even large animals."],
	&"hatchet_bite": ["Hatchet bite", "Every bite makes the target weaker."],
	&"hunting_fury": ["Hunting fury", "Attacks much faster for eight seconds."],
	&"tail_club": ["Tail club", "A slow, enormous blow that stuns."],
	&"fortify": ["Fortify", "Digs in and takes 65 percent less damage while standing."],
	&"river_surge": ["River surge", "Lunges forward, twice as far in water."],
	&"claw_combo": ["Claw combo", "Three wide blows with the great claws."],
	&"crushing_bite": ["Crushing bite", "A bite that ignores armour."],
	&"terror_roar": ["Terror roar", "Panic for everything within 45 metres."],
	&"ground_stomp": ["Ground stomp", "A shock wave that reaches 14 metres."],
	&"canopy_feast": ["Canopy feast", "Feeds from the crowns and heals itself and its allies."],
}

const FIRE_MODES: PackedStringArray = ["Bolt action", "Lever action", "Semi-automatic", "Pump action", "Break action", "Burst", "Charged shot"]
const CATEGORIES: PackedStringArray = ["Rifle", "Shotgun", "Tranquilizer", "Experimental"]
const DIETS: PackedStringArray = ["Herbivore", "Carnivore", "Fish eater", "Omnivore"]
const TEMPERAMENTS: PackedStringArray = ["Skittish", "Neutral", "Defensive", "Territorial", "Aggressive"]
const TIERS: PackedStringArray = ["Small", "Medium", "Dangerous", "Apex"]


static func ability_name(id: StringName) -> String:
	return (ABILITIES[id] as Array)[0] if ABILITIES.has(id) else str(id).capitalize()


static func ability_text(id: StringName) -> String:
	return (ABILITIES[id] as Array)[1] if ABILITIES.has(id) else ""


static func fire_mode(data: WeaponData) -> String:
	return FIRE_MODES[data.fire_mode]


static func category(data: WeaponData) -> String:
	return CATEGORIES[data.category]


static func diet(data: DinosaurData) -> String:
	return DIETS[data.diet]


static func temperament(data: DinosaurData) -> String:
	return TEMPERAMENTS[data.temperament]


static func tier(data: DinosaurData) -> String:
	return TIERS[data.tier]


## Body length with the chosen units.
static func length(metres: float) -> String:
	if bool(Settings.get_value(&"game/units_metric")):
		return "%.1f %s" % [metres, Ui.tr_static("m")]
	return "%.0f %s" % [metres * 3.28084, Ui.tr_static("ft")]


static func mass(kilograms: float) -> String:
	if not bool(Settings.get_value(&"game/units_metric")):
		return "%s %s" % [Ui.number(roundi(kilograms * 2.20462)), Ui.tr_static("lb")]
	if kilograms >= 1000.0:
		return "%.1f %s" % [kilograms / 1000.0, Ui.tr_static("t")]
	return "%d %s" % [roundi(kilograms), Ui.tr_static("kg")]
