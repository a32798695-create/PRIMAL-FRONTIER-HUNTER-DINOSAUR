## Gauges of a species as the player would control it.
class_name DinosaurStats
extends VBoxContainer

const ROWS: Array = [
	[&"health", "Health", &"health"], [&"damage", "Damage", &"bite"], [&"speed", "Speed", &"sprint"],
	[&"stamina", "Stamina", &"stamina"], [&"armor", "Armour", &"stat_armor"],
]

var _bars: Dictionary = {}


func _init() -> void:
	add_theme_constant_override(&"separation", 13)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	for row: Array in ROWS:
		var bar := UiStatBar.make(row[1], row[2])
		_bars[row[0]] = bar
		add_child(bar)


func show_species(data: DinosaurData, other: DinosaurData) -> void:
	var mine := values(data)
	var theirs := values(other) if other != null and other != data else {}
	var i := 0
	for row: Array in ROWS:
		var key: StringName = row[0]
		(_bars[key] as UiStatBar).set_stat(float(mine[key][0]), str(mine[key][1]), float(theirs[key][0]) if not theirs.is_empty() else -1.0, i * 0.04)
		i += 1


## key -> [ratio 0..1, text]. Roots keep the small species readable beside the giants.
static func values(d: DinosaurData) -> Dictionary:
	var best := _best()
	var health := d.max_health * d.player_health_multiplier
	var damage := d.attack_damage * d.player_damage_multiplier
	var metric := bool(Settings.get_value(&"game/units_metric"))
	var speed := "%d %s" % [roundi(d.run_speed * (3.6 if metric else 2.23694)), Ui.tr_static("km/h" if metric else "mph")]
	return {
		&"health": [sqrt(health / float(best["health"])), Ui.number(roundi(health))],
		&"damage": [sqrt(damage / float(best["damage"])), str(roundi(damage))],
		&"speed": [d.run_speed / float(best["speed"]), speed],
		&"stamina": [d.stamina_seconds / float(best["stamina"]), "%d %s" % [roundi(d.stamina_seconds), Ui.tr_static("s")]],
		&"armor": [clampf(d.armor / 0.8, 0.0, 1.0), "%d%%" % roundi(d.armor * 100.0)],
	}


static var _maxima: Dictionary = {}


static func _best() -> Dictionary:
	if _maxima.is_empty():
		_maxima = {"health": 1.0, "damage": 1.0, "speed": 1.0, "stamina": 1.0}
		for d in Db.dinosaurs:
			_maxima["health"] = maxf(_maxima["health"], d.max_health * d.player_health_multiplier)
			_maxima["damage"] = maxf(_maxima["damage"], d.attack_damage * d.player_damage_multiplier)
			_maxima["speed"] = maxf(_maxima["speed"], d.run_speed)
			_maxima["stamina"] = maxf(_maxima["stamina"], d.stamina_seconds)
	return _maxima
