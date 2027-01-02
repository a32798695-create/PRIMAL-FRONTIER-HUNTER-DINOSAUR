## The five gauges of a weapon and how they are scaled. Ratios compare with the best value in the whole store.
class_name WeaponStats
extends VBoxContainer

const ROWS: Array = [
	[&"damage", "Damage", &"stat_damage"], [&"rate", "Fire rate", &"stat_rate"], [&"reload", "Reload speed", &"reload"],
	[&"accuracy", "Accuracy", &"aim"], [&"range", "Range", &"stat_range"],
]

var _bars: Dictionary = {}


func _init() -> void:
	add_theme_constant_override(&"separation", 15)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	for row: Array in ROWS:
		var bar := UiStatBar.make(row[1], row[2])
		_bars[row[0]] = bar
		add_child(bar)


func show_weapon(data: WeaponData, other: WeaponData) -> void:
	var mine := values(data)
	var theirs := values(other) if other != null and other != data else {}
	(_bars[&"damage"] as UiStatBar).title = "Sedation" if data.is_tranquilizer() else "Damage"
	var i := 0
	for row: Array in ROWS:
		var key: StringName = row[0]
		# Sedation and damage are different things and cannot be compared.
		var comparable := not theirs.is_empty() and not (key == &"damage" and data.is_tranquilizer() != other.is_tranquilizer())
		(_bars[key] as UiStatBar).set_stat(float(mine[key][0]), str(mine[key][1]), float(theirs[key][0]) if comparable else -1.0, i * 0.04)
		i += 1


## key -> [ratio 0..1, text]
static func values(w: WeaponData) -> Dictionary:
	var power := w.tranq_power if w.is_tranquilizer() else w.damage * w.pellets
	var power_text := str(roundi(power))
	if w.pellets > 1:
		power_text = "%d x %d" % [w.pellets, roundi(w.damage)]
	var full_reload := w.reload_time * (w.magazine_size if w.reload_per_round else 1)
	var best := _best()
	return {
		&"damage": [sqrt(power / float(best["sedation" if w.is_tranquilizer() else "damage"])), power_text],
		&"rate": [sqrt(w.fire_rate / float(best["rate"])), "%.1f %s" % [w.fire_rate, Ui.tr_static("/s")]],
		&"reload": [clampf(1.15 - full_reload / 6.0, 0.06, 1.0), "%.1f %s" % [full_reload, Ui.tr_static("s")]],
		&"accuracy": [w.accuracy, "%d%%" % roundi(w.accuracy * 100.0)],
		&"range": [sqrt(w.effective_range / float(best["range"])), Ui.distance(w.effective_range)],
	}


static var _maxima: Dictionary = {}


static func _best() -> Dictionary:
	if _maxima.is_empty():
		_maxima = {"damage": 1.0, "sedation": 1.0, "rate": 0.1, "range": 1.0}
		for w in Db.weapons:
			_maxima["damage"] = maxf(_maxima["damage"], w.damage * w.pellets)
			_maxima["sedation"] = maxf(_maxima["sedation"], w.tranq_power)
			_maxima["rate"] = maxf(_maxima["rate"], w.fire_rate)
			_maxima["range"] = maxf(_maxima["range"], w.effective_range)
	return _maxima
