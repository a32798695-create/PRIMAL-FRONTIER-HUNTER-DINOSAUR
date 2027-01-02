## Anti-farming memory: the same prey (or the same easy activity) pays less each time in a row and recovers with play time or variety.
##
## Time only counts while the game is running and not paused, so neither waiting in the menu nor changing the clock helps.
class_name Freshness
extends RefCounted

const STEPS: Array[float] = [1.0, 0.85, 0.70, 0.50, 0.35, 0.25]
## Seconds of play that win back one step.
const RECOVERY := 600.0
## Different other species that win back one step.
const VARIETY := 2

class Entry:
	var step: int = 0
	var rested: float = 0.0
	var others: Array[StringName] = []

var _entries: Dictionary = {}


func factor(key: StringName) -> float:
	var e: Entry = _entries.get(key)
	return STEPS[mini(e.step, STEPS.size() - 1)] if e != null else 1.0


func step(key: StringName) -> int:
	var e: Entry = _entries.get(key)
	return e.step if e != null else 0


## Call after the payout of this hunt was computed.
func record(key: StringName) -> void:
	for k: StringName in _entries.keys():
		if k == key:
			continue
		var o: Entry = _entries[k]
		if key not in o.others:
			o.others.append(key)
		if o.others.size() >= VARIETY:
			o.others.clear()
			_recover(k, o)
	var e: Entry = _entries.get(key)
	if e == null:
		e = Entry.new()
		_entries[key] = e
	e.step = mini(e.step + 1, STEPS.size() - 1)
	e.rested = 0.0
	e.others.clear()


func tick(delta: float) -> void:
	for k: StringName in _entries.keys():
		var e: Entry = _entries[k]
		e.rested += delta
		if e.rested >= RECOVERY:
			e.rested -= RECOVERY
			_recover(k, e)


func save_state() -> Dictionary:
	var out: Dictionary = {}
	for k: StringName in _entries:
		var e: Entry = _entries[k]
		out[str(k)] = [e.step, snappedf(e.rested, 0.1), e.others.map(func(s: StringName) -> String: return str(s))]
	return out


func load_state(data: Dictionary) -> void:
	_entries.clear()
	for k: Variant in data:
		var row: Variant = data[k]
		if not (row is Array) or (row as Array).size() < 3:
			continue
		var e := Entry.new()
		e.step = clampi(int(row[0]), 0, STEPS.size() - 1)
		e.rested = clampf(float(row[1]), 0.0, RECOVERY)
		for o: Variant in row[2]:
			e.others.append(StringName(str(o)))
		if e.step > 0:
			_entries[StringName(str(k))] = e


func _recover(key: StringName, e: Entry) -> void:
	e.step -= 1
	if e.step <= 0:
		_entries.erase(key)
