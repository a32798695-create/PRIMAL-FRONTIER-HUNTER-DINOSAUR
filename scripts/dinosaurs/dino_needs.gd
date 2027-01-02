## Hunger, thirst and energy of the player's animal (1 satisfied .. 0 empty). Satisfied animals heal quickly, hit harder and run
## faster; an empty need makes sluggish but never kills.
class_name DinoNeeds
extends RefCounted

## Seconds from full to empty.
const HUNGER_TIME := 1080.0
const THIRST_TIME := 780.0
const ENERGY_TIME := 1320.0
const GOOD := 0.62
const LOW := 0.25

var hunger: float = 0.85
var thirst: float = 0.85
var energy: float = 0.95

var _sent: Vector3 = Vector3(-1, -1, -1)
var _warned: Dictionary = {}


func fill(value: float = 1.0) -> void:
	hunger = value
	thirst = value
	energy = value
	_warned.clear()


## strain: 0 resting, 1 walking, up to 3 at full run.
func tick(delta: float, strain: float) -> void:
	hunger = maxf(hunger - delta / HUNGER_TIME * (0.7 + 0.35 * strain), 0.0)
	thirst = maxf(thirst - delta / THIRST_TIME * (0.7 + 0.4 * strain), 0.0)
	energy = maxf(energy - delta / ENERGY_TIME * (0.4 + 0.6 * strain), 0.0)
	_warn(&"hunger", hunger, "You are getting hungry", &"food")
	_warn(&"thirst", thirst, "You are thirsty", &"water")
	_warn(&"energy", energy, "You are tired: rest in your nest", &"rest")


func add(kind: StringName, amount: float) -> void:
	match kind:
		&"eat":
			hunger = minf(hunger + amount, 1.0)
		&"drink":
			thirst = minf(thirst + amount, 1.0)
		&"rest":
			energy = minf(energy + amount, 1.0)


## 0 when everything is fine or only average, 1 when all three needs are satisfied.
func wellbeing() -> float:
	return smoothstep(GOOD - 0.15, 0.9, minf(minf(hunger, thirst), energy) * 0.6 + (hunger + thirst + energy) / 3.0 * 0.4)


## 1 when a need is empty, fading in below LOW.
func misery() -> float:
	return 1.0 - smoothstep(0.0, LOW, minf(minf(hunger, thirst), energy))


func damage_factor() -> float:
	return (1.0 + 0.15 * wellbeing()) * (1.0 - 0.25 * misery())


func speed_factor() -> float:
	return (1.0 + 0.07 * wellbeing()) * (1.0 - 0.18 * misery())


## Share of the full health that comes back per second once the animal is left alone.
func healing() -> float:
	return lerpf(0.003, 0.014, wellbeing()) * (1.0 - misery())


func publish(force: bool = false) -> void:
	var now := Vector3(hunger, thirst, energy)
	if force or (now - _sent).abs().length() > 0.004:
		_sent = now
		Events.dino_needs_changed.emit(hunger, thirst, energy)


func _warn(id: StringName, value: float, text: String, icon: StringName) -> void:
	if value > 0.4:
		_warned.erase(id)
	elif value < LOW and not _warned.has(id):
		_warned[id] = true
		Events.toast.emit(text, &"warning", icon)
