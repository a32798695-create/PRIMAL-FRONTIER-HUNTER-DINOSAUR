## Timed effects on one animal. Helpful: haste, guard (less damage taken), fury (faster, harder attacks), tireless, mend.
## Harmful: slow, stun, blind, weak (more damage taken), panic, pinned.
class_name DinoStatus
extends RefCounted

var _time: Dictionary = {}
var _value: Dictionary = {}


func add(id: StringName, seconds: float, strength: float = 1.0) -> void:
	if seconds >= float(_time.get(id, 0.0)):
		_time[id] = seconds
	_value[id] = maxf(strength, float(_value.get(id, 0.0))) if _time.has(id) else strength


func has(id: StringName) -> bool:
	return _time.has(id)


func strength(id: StringName) -> float:
	return float(_value.get(id, 0.0))


func left(id: StringName) -> float:
	return float(_time.get(id, 0.0))


func clear(id: StringName = &"") -> void:
	if id == &"":
		_time.clear()
		_value.clear()
	else:
		_time.erase(id)
		_value.erase(id)


func tick(delta: float) -> void:
	if _time.is_empty():
		return
	for id: StringName in _time.keys():
		_time[id] = float(_time[id]) - delta
		if float(_time[id]) <= 0.0:
			clear(id)


func speed_factor() -> float:
	if has(&"stun") or has(&"pinned") or has(&"rooted"):
		return 0.0
	return (1.0 + strength(&"haste")) * (1.0 - clampf(strength(&"slow"), 0.0, 0.9))


func damage_taken() -> float:
	return (1.0 - clampf(strength(&"guard"), 0.0, 0.95)) * (1.0 + strength(&"weak"))


func damage_dealt() -> float:
	return 1.0 + strength(&"fury") * 0.35
