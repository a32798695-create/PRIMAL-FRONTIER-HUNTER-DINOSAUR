## Timed effects that animals put on the hunter: slow, stun, pinned, panic, blind.
##
## Losing control is frightening for a second and annoying after three, so every effect has an upper limit, and a pinned hunter can struggle free.
class_name HunterStatus
extends RefCounted

const LIMIT := {&"slow": 6.0, &"stun": 1.1, &"pinned": 2.6, &"panic": 4.0, &"blind": 4.0}
const ALIAS := {&"pin": &"pinned", &"fear": &"panic", &"blinded": &"blind"}
## Each tap on jump takes this much off a grip.
const STRUGGLE := 0.34

var _left: Dictionary = {}
var _total: Dictionary = {}
var _strength: Dictionary = {}


## Returns false for effects that mean nothing to people.
func apply(id: StringName, seconds: float, strength: float) -> bool:
	var key: StringName = ALIAS.get(id, id)
	if not LIMIT.has(key) or seconds <= 0.0:
		return false
	var t := minf(seconds, LIMIT[key])
	if t > float(_left.get(key, 0.0)):
		_left[key] = t
		_total[key] = t
	_strength[key] = maxf(clampf(strength, 0.0, 1.0), float(_strength.get(key, 0.0)))
	return true


func tick(delta: float) -> void:
	for id: StringName in _left.keys():
		_left[id] = float(_left[id]) - delta
		if float(_left[id]) <= 0.0:
			_left.erase(id)
			_strength.erase(id)


func clear() -> void:
	_left.clear()
	_strength.clear()


func has(id: StringName) -> bool:
	return _left.has(id)


func struggle() -> void:
	if has(&"pinned"):
		_left[&"pinned"] = float(_left[&"pinned"]) - STRUGGLE


func can_act() -> bool:
	return not has(&"stun")


func speed_factor() -> float:
	if has(&"stun") or has(&"pinned"):
		return 0.0
	return 1.0 - 0.85 * float(_strength.get(&"slow", 0.0)) * _ease(&"slow")


## Extra unrest of the hands while aiming, 0 = none.
func unrest() -> float:
	return 2.2 * _ease(&"panic") + 1.6 * blindness() + (3.0 if has(&"stun") else 0.0) + (1.2 if has(&"pinned") else 0.0)


func blindness() -> float:
	return _ease(&"blind") * lerpf(0.6, 1.0, float(_strength.get(&"blind", 0.0)))


func panic() -> float:
	return _ease(&"panic")


## 1 at first, runs out softly over the last third.
func _ease(id: StringName) -> float:
	if not _left.has(id):
		return 0.0
	return smoothstep(0.0, 0.34, float(_left[id]) / float(_total[id]))
