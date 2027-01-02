## Which missions are on offer: the next chapter of the story, a handful of contracts, the tasks of the day, one expedition.
##
## Contracts never repeat while they are still fresh in memory and are never offered when the player cannot do them yet.
class_name MissionBoard
extends RefCounted

const CONTRACTS := 5
const DAILY := 3
const MEMORY := 8
## Contracts stay interesting for this many levels above their own.
const LEVEL_SPAN := 9
const MAX_SCALE := 1.6

## mode -> number of finished chapters
var story_done: Dictionary = {}
## ids of the last finished contracts, newest last
var recent: Array[StringName] = []
## Latest calendar day ever seen. Turning the clock back brings no new tasks.
var last_day: int = 0
## ids of the daily tasks that were finished today
var daily_done: Array[StringName] = []
## ids of finished expeditions: id -> day of the last completion
var expeditions_done: Dictionary = {}

## Replaceable for tests.
var today: Callable = func() -> int:
	var zone: int = int(Time.get_time_zone_from_system().get("bias", 0)) * 60
	return int(floor((Time.get_unix_time_from_system() + zone) / 86400.0))

var _rng := RandomNumberGenerator.new()


func _init() -> void:
	_rng.randomize()


func seed_random(value: int) -> void:
	_rng.seed = value


## True when a new day has begun since the last call.
func check_day() -> bool:
	var d := int(today.call())
	if d <= last_day:
		return false
	last_day = d
	daily_done.clear()
	return true


func seconds_to_next_day() -> int:
	var zone: int = int(Time.get_time_zone_from_system().get("bias", 0)) * 60
	return 86400 - posmod(int(Time.get_unix_time_from_system()) + zone, 86400)


## Fills the offers of one mode up. keep: what is already shown, taken: what is being played.
func fill(mode: StringName, keep: Array[MissionInstance], taken: Array[MissionInstance]) -> Array[MissionInstance]:
	var used: Array[StringName] = []
	for m in taken:
		used.append(m.data.id)
	var out: Array[MissionInstance] = []
	var contracts := 0
	for m in keep:
		if _still_valid(m) and m.data.id not in used:
			out.append(m)
			used.append(m.data.id)
			contracts += 1 if m.data.kind == MissionData.Kind.CONTRACT else 0
	var story := next_story(mode)
	if story != null and story.id not in used:
		out.append(MissionInstance.from_data(story))
		used.append(story.id)
	var pool := _candidates(mode, used)
	while contracts < CONTRACTS and not pool.is_empty():
		var d: MissionData = pool.pop_at(_rng.randi_range(0, pool.size() - 1))
		out.append(scaled(d))
		contracts += 1
	for d in daily_of(mode, last_day):
		if d.id not in used and d.id not in daily_done:
			var m := scaled(d)
			m.extra["day"] = last_day
			out.append(m)
	var x := expedition_of(mode, last_day)
	if x != null and x.id not in used and int(expeditions_done.get(x.id, 0)) < last_day:
		var m := scaled(x)
		if expeditions_done.has(x.id):
			# a known route is worth less than a new one
			m.reward_coins = roundi(m.reward_coins * 0.6)
			m.reward_xp = roundi(m.reward_xp * 0.6)
		out.append(m)
	return out


func finished(m: MissionInstance) -> void:
	match m.data.kind:
		MissionData.Kind.STORY:
			story_done[m.data.mode] = maxi(int(story_done.get(m.data.mode, 0)), m.data.story_index + 1)
		MissionData.Kind.CONTRACT:
			recent.append(m.data.id)
			while recent.size() > MEMORY:
				recent.pop_front()
		MissionData.Kind.DAILY:
			daily_done.append(m.data.id)
		MissionData.Kind.EXPEDITION:
			expeditions_done[m.data.id] = last_day


func next_story(mode: StringName) -> MissionData:
	for d: MissionData in Db.missions:
		if d.kind == MissionData.Kind.STORY and d.mode == mode and d.story_index == int(story_done.get(mode, 0)):
			return d
	return null


## The same tasks all day for a level, different ones each day.
func daily_of(mode: StringName, day: int) -> Array[MissionData]:
	var all: Array[MissionData] = []
	for d: MissionData in Db.missions:
		if d.kind == MissionData.Kind.DAILY and d.mode == mode and possible(d):
			all.append(d)
	all.sort_custom(func(a: MissionData, b: MissionData) -> bool: return hash(str(a.id) + str(day)) < hash(str(b.id) + str(day)))
	var out: Array[MissionData] = []
	var types: Array[StringName] = []
	for d in all:
		# three different things to do, not three hunts
		if d.type not in types and out.size() < DAILY:
			out.append(d)
			types.append(d.type)
	return out


func expedition_of(mode: StringName, day: int) -> MissionData:
	var all: Array[MissionData] = []
	for d: MissionData in Db.missions:
		if d.kind == MissionData.Kind.EXPEDITION and d.mode == mode and possible(d):
			all.append(d)
	if all.is_empty():
		return null
	# unknown routes first, then in turn
	for d in all:
		if not expeditions_done.has(d.id):
			return d
	return all[day % all.size()]


## Level, weapon and animal must allow it.
static func possible(d: MissionData) -> bool:
	if Profile.level < d.required_level:
		return false
	var c: Dictionary = d.conditions
	if d.type == &"tranquilize" and not _owns_category(WeaponData.Category.TRANQUILIZER):
		return false
	if c.has("weapon_category") and not _owns_category(int(c["weapon_category"])):
		return false
	if c.has("weapon") and not Profile.owns_weapon(StringName(str(c["weapon"]))):
		return false
	if d.mode != Game.MODE_DINOSAUR:
		return true
	var mine := Db.dinosaur(Profile.selected_dinosaur)
	if mine == null:
		return false
	if c.has("diet") and (str(c["diet"]) == "herbivore") != (mine.diet == DinosaurData.Diet.HERBIVORE):
		return false
	return mine.tier >= int(c.get("min_tier", 0)) and mine.tier <= int(c.get("max_tier", 3))


## A little more work and pay for experienced players, so that early contracts do not become pocket money.
static func scaled(d: MissionData) -> MissionInstance:
	var m := MissionInstance.from_data(d)
	var above := maxi(Profile.level - d.required_level, 0)
	var k := minf(1.0 + 0.035 * above, MAX_SCALE)
	var mine := Db.dinosaur(Profile.selected_dinosaur) if d.mode == Game.MODE_DINOSAUR else null
	if mine != null:
		# a bigger animal moves bigger things: this is why the market is worth saving for
		k *= 1.0 + 0.45 * mine.tier
	m.reward_coins = snappedi(roundi(d.reward_coins * k), 5)
	m.reward_xp = snappedi(roundi(d.reward_xp * k), 5)
	if d.kind == MissionData.Kind.DAILY and d.count > 1:
		m.goal = d.count + mini(above / 12, 2)
	return m


func _candidates(mode: StringName, used: Array[StringName]) -> Array[MissionData]:
	var fresh: Array[MissionData] = []
	var old: Array[MissionData] = []
	for d: MissionData in Db.missions:
		if d.kind != MissionData.Kind.CONTRACT or d.mode != mode or d.id in used or not possible(d):
			continue
		if d.id in recent or Profile.level > d.required_level + LEVEL_SPAN:
			old.append(d)
		else:
			fresh.append(d)
	# only when the good ones run out the board falls back to known or easy work
	return fresh if fresh.size() >= CONTRACTS else fresh + old


func _still_valid(m: MissionInstance) -> bool:
	match m.data.kind:
		MissionData.Kind.DAILY:
			return int(m.extra.get("day", 0)) == last_day and m.data.id not in daily_done
		MissionData.Kind.STORY:
			return next_story(m.data.mode) == m.data
		MissionData.Kind.EXPEDITION:
			return int(expeditions_done.get(m.data.id, 0)) < last_day
	return possible(m.data)


static func _owns_category(c: int) -> bool:
	for id in Profile.owned_weapons:
		var w := Db.weapon(id)
		if w != null and w.category == c:
			return true
	return false


# --- saving ---------------------------------------------------------------------------------------

func save_state() -> Dictionary:
	var done: Dictionary = {}
	for k: StringName in story_done:
		done[str(k)] = story_done[k]
	var routes: Dictionary = {}
	for k: StringName in expeditions_done:
		routes[str(k)] = expeditions_done[k]
	return {"story": done, "recent": recent.map(func(s: StringName) -> String: return str(s)), "day": last_day,
			"daily_done": daily_done.map(func(s: StringName) -> String: return str(s)), "expeditions": routes}


func load_state(d: Dictionary) -> void:
	story_done.clear()
	for k: Variant in d.get("story", {}):
		story_done[StringName(str(k))] = maxi(int(d["story"][k]), 0)
	recent.assign((d.get("recent", []) as Array).map(func(v: Variant) -> StringName: return StringName(str(v))))
	daily_done.assign((d.get("daily_done", []) as Array).map(func(v: Variant) -> StringName: return StringName(str(v))))
	last_day = maxi(int(d.get("day", 0)), 0)
	expeditions_done.clear()
	for k: Variant in d.get("expeditions", {}):
		expeditions_done[StringName(str(k))] = int(d["expeditions"][k])
