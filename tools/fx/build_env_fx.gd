## Writes scenes/fx/env_*.tscn: water, mud, dust and leaves thrown up by feet and bodies. Uses the sheet and the helpers of the weapon effects.
## godot --headless --path . res://tools/fx/build_env_fx.tscn
extends "res://tools/weapons/build_fx.gd"


func _ready() -> void:
	var r := _root("env_splash_small", 1.4, {"ring_size": 1.1, "ring_time": 0.9})
	_burst(r, "Sheet", Row.WATER, 3, 0.42, Color(0.90, 0.95, 0.97, 0.34), [0.8, 1.7], 16.0, [0.08, 0.17], 7.0, 1.8, 0.5, {"first": 4, "upright": true})
	_burst(r, "Drops", Row.WATER, 9, 0.70, Color(0.92, 0.97, 1.0, 0.80), [1.0, 2.8], 38.0, [0.06, 0.13], 9.8, 0.9, 0.1, {"last": 3})
	_ring(r)
	_save(r)

	r = _root("env_splash_big", 2.6, {"ring_size": 5.2, "ring_time": 1.9})
	_burst(r, "Sheet", Row.WATER, 9, 0.95, Color(0.90, 0.95, 0.97, 0.46), [2.4, 5.4], 26.0, [0.38, 0.80], 7.5, 2.1, 0.4, {"first": 4, "upright": true})
	_burst(r, "Drops", Row.WATER, 30, 1.35, Color(0.92, 0.97, 1.0, 0.85), [2.6, 7.4], 42.0, [0.14, 0.32], 9.8, 0.9, 0.1, {"last": 3})
	_burst(r, "Mist", Row.SMOKE, 5, 1.6, Color(0.90, 0.95, 0.98, 0.16), [0.8, 2.4], 40.0, [0.35, 0.60], -0.4, 2.4, 1.6)
	_ring(r)
	_save(r)

	r = _root("env_mud", 1.8, {})
	_burst(r, "Mud", Row.DIRT, 13, 0.85, Color(0.55, 0.47, 0.40, 1.0), [1.0, 3.6], 42.0, [0.03, 0.075], 9.8, 0.9, 0.2, {"solid": true})
	_burst(r, "Drops", Row.WATER, 7, 0.6, Color(0.42, 0.36, 0.29, 0.75), [1.0, 2.8], 36.0, [0.07, 0.14], 9.8, 0.9, 0.1, {"last": 3})
	_save(r)

	r = _root("env_dust", 2.6, {})
	_burst(r, "Dust", Row.DUST, 8, 1.9, Color(0.58, 0.50, 0.39, 0.26), [0.5, 1.9], 62.0, [0.16, 0.32], 0.35, 2.8, 2.0)
	_burst(r, "Clods", Row.DIRT, 7, 0.7, Color(0.85, 0.80, 0.74, 1.0), [0.8, 2.6], 48.0, [0.02, 0.05], 9.8, 0.9, 0.2, {"solid": true})
	_save(r)

	r = _root("env_leaves", 3.4, {})
	_burst(r, "Leaves", Row.LEAF, 12, 2.8, Color(0.92, 0.95, 0.84, 1.0), [0.6, 2.4], 75.0, [0.05, 0.12], 1.3, 0.95, 1.9, {"solid": true})
	_save(r)
	get_tree().quit()
