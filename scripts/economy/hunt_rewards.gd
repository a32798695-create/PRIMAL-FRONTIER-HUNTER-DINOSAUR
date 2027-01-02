## Trophy payout exactly as written in docs/DESIGN.md 3. Pure functions: the same hunt always pays the same.
##
## coins = base (size) x variant x quality x research x licence x freshness. The factors come back as a list that the trophy card shows as is.
class_name HuntRewards
extends RefCounted

const VARIANT_FACTOR := 2.0
const RESEARCH_FACTOR := 1.15
const NO_LICENCE_FACTOR := 0.4
const QUALITY_CAP := 0.40
const BONUS_ONE_SHOT := 0.12
const BONUS_HEART := 0.12
const BONUS_HEAD := 0.10
const BONUS_UNSEEN := 0.10
const BONUS_DISTANCE := 0.12
## Metres between which the distance bonus grows, for bullets and for darts.
const FAR_BULLET := Vector2(50.0, 160.0)
const FAR_DART := Vector2(20.0, 55.0)


## What is known about one hunt. Filled by Trophies, by the simulation and by tests.
class Hunt:
	var species: DinosaurData
	## Size roll 0..1 inside the species.
	var size: float = 0.5
	var variant: StringName = &""
	var zone: StringName = &"body"
	var hits: int = 1
	var distance: float = 30.0
	## The animal had not noticed the hunter when the first shot was fired.
	var unseen: bool = false
	var tranquilized: bool = false
	## Licence level the territory asks for, and the level of the hunter.
	var licence_needed: int = 1
	var level: int = 1
	var freshness: float = 1.0
	## Part of the work that was the hunter's when somebody else gave the last blow, and the line that says so.
	var share: float = 1.0
	var shared_with: String = ""


static func compute(h: Hunt) -> Dictionary:
	var base := lerpf(h.species.reward_min, h.species.reward_max, clampf(h.size, 0.0, 1.0))
	var factors: Array[Dictionary] = []
	if h.variant != &"":
		_add(factors, "Alpha specimen" if h.variant == &"alpha" else "Albino specimen", VARIANT_FACTOR, "")
	if h.share < 1.0:
		_add(factors, h.shared_with, h.share, "%d %%" % roundi(h.share * 100.0))
	else:
		_add_quality(factors, h)
	if h.tranquilized:
		_add(factors, "Research trophy", RESEARCH_FACTOR, "")
	if h.level < h.licence_needed:
		_add(factors, "No licence for this territory", NO_LICENCE_FACTOR, "")
	_add(factors, "Same species again", h.freshness, "")
	var product := 1.0
	for f in factors:
		product *= float(f["value"])
	# experience follows the same rules, but a rare coat teaches nothing extra
	var xp_product := product / (VARIANT_FACTOR if h.variant != &"" else 1.0)
	return {
		"coins": maxi(roundi(base * product), 1), "xp": maxi(roundi(h.species.xp_reward * xp_product), 1), "base": roundi(base), "factors": factors,
		"length_m": length_of(h), "mass_kg": mass_of(h), "variant": h.variant, "tranquilized": h.tranquilized, "zone": h.zone, "distance_m": h.distance,
		"share": h.share, "record": false,
	}


## Linear scale of one animal compared with the numbers in its data sheet.
static func scale_of(h: Hunt) -> float:
	return lerpf(0.90, 1.10, clampf(h.size, 0.0, 1.0)) * (1.06 if h.variant == &"alpha" else 1.0)


static func length_of(h: Hunt) -> float:
	return h.species.length_m * scale_of(h)


static func mass_of(h: Hunt) -> float:
	return h.species.mass_kg * pow(scale_of(h), 3.0)


## Lowest and highest payout of a species for a fresh hunt; shown when an animal is tagged.
static func estimate(d: DinosaurData, variant: StringName, freshness: float, licensed: bool) -> Vector2i:
	var f := freshness * (1.0 if licensed else NO_LICENCE_FACTOR) * (VARIANT_FACTOR if variant != &"" else 1.0)
	return Vector2i(roundi(d.reward_min * f), roundi(d.reward_max * f * (1.0 + QUALITY_CAP)))


static func _add_quality(factors: Array[Dictionary], h: Hunt) -> void:
	var bonus := 0.0
	var why: PackedStringArray = []
	if h.hits <= 1:
		bonus += BONUS_ONE_SHOT
		why.append("one shot")
	if not h.tranquilized and h.zone == &"heart":
		bonus += BONUS_HEART
		why.append("heart")
	elif not h.tranquilized and h.zone == &"head":
		bonus += BONUS_HEAD
		why.append("head")
	if h.unseen:
		bonus += BONUS_UNSEEN
		why.append("unseen")
	var span := FAR_DART if h.tranquilized else FAR_BULLET
	var far := clampf(inverse_lerp(span.x, span.y, h.distance), 0.0, 1.0) * BONUS_DISTANCE
	if far >= 0.01:
		bonus += far
		why.append("%d m" % roundi(h.distance))
	bonus = minf(snappedf(bonus, 0.01), QUALITY_CAP)
	_add(factors, "Clean hunt" if h.hits <= 1 else "Good shooting", 1.0 + bonus, ", ".join(why))


static func _add(factors: Array[Dictionary], label: String, value: float, hint: String) -> void:
	if not is_equal_approx(value, 1.0):
		factors.append({"label": label, "value": value, "hint": hint})
