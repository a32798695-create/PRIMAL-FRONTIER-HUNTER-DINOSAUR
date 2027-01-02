## Shows every effect of the hunter area side by side; for pictures.
extends "res://tests/hunter/studio.gd"

const IDS: Array[StringName] = [&"muzzle_rifle", &"muzzle_shotgun", &"muzzle_dart", &"muzzle_energy", &"hit_dirt", &"hit_rock", &"hit_wood", &"hit_leaves",
	&"hit_water", &"hit_hide", &"hit_dart"]


## freeze: keeps the flashes burning so that a slow renderer can show them.
func burst(freeze: bool = false) -> void:
	for i in IDS.size():
		var at := Vector3((i % 4 - 1.5) * 1.3, 0.6 - float(i / 4) * 1.0, 0.0)
		var normal := Vector3.UP if i >= 4 else Vector3(0.9, 0.15, 0.45).normalized()
		var fx := Fx.spawn(IDS[i], at, normal, 1.0) as FxBurst
		if freeze:
			fx.flash_time = 20.0
			fx.light_time = 20.0
