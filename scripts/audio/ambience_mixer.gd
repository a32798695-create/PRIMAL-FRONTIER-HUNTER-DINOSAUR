## The sound of the place: beds of wind, insects, water and rain that fade with territory, hour and weather, sources with a position
## (river, waterfall, camp fire), single birds and branches from all sides, and the silence after a shot or near a hunter.
class_name AmbienceMixer
extends Node

const BEDS: Array[StringName] = [&"amb.forest_day", &"amb.forest_night", &"amb.swamp", &"amb.grassland", &"amb.wind", &"amb.cave", &"weather.rain_light", &"weather.rain_heavy"]
const FADE := 0.22                     # share per second
const RINGS: Array[float] = [6.0, 16.0, 32.0, 55.0]
## territory -> forest, grass, swamp, wind, birds, insects, frogs
const PLACES: Dictionary[StringName, Array] = {
	&"dense_forest": [1.0, 0.0, 0.0, 0.05, 1.0, 1.0, 0.1], &"mountain_forest": [0.8, 0.0, 0.0, 0.45, 0.8, 0.4, 0.0], &"river_valley": [0.6, 0.35, 0.0, 0.10, 0.9, 0.7, 0.4],
	&"rocky_cliffs": [0.1, 0.1, 0.0, 1.0, 0.35, 0.15, 0.0], &"waterfall": [0.7, 0.0, 0.0, 0.15, 0.7, 0.5, 0.2], &"hidden_lake": [0.6, 0.3, 0.1, 0.10, 0.9, 0.8, 0.8],
	&"grasslands": [0.0, 1.0, 0.0, 0.35, 0.6, 1.0, 0.0], &"swamp": [0.25, 0.0, 1.0, 0.0, 0.45, 1.0, 1.0], &"ancient_ruins": [0.6, 0.2, 0.0, 0.25, 0.5, 0.6, 0.1], &"hunter_camps": [0.7, 0.3, 0.0, 0.05, 0.6, 0.6, 0.0]}
const ELSEWHERE := [0.8, 0.1, 0.0, 0.1, 0.8, 0.7, 0.1]

var bank: SoundBank = null
var voices: SoundVoices = null
var acoustics: Acoustics = null

## 0 the forest lives .. 1 everything holds its breath.
var hush: float = 0.0

var _bed: Dictionary[StringName, AudioStreamPlayer] = {}
var _level: Dictionary[StringName, float] = {}
var _goal: Dictionary[StringName, float] = {}
var _source: Dictionary[StringName, AudioStreamPlayer3D] = {}
var _place: Array = ELSEWHERE
var _wait: float = 0.0
var _ring: int = 0
var _water: Dictionary = {}            # best water point found in this round
var _next: Dictionary[StringName, float] = {&"bird": 2.0, &"insect": 1.0, &"frog": 3.0, &"owl": 9.0, &"branch": 12.0, &"gust": 6.0, &"storm": 15.0}


func _ready() -> void:
	Events.noise_emitted.connect(_on_noise)
	Events.dinosaur_alert_changed.connect(func(animal: Node3D, level: int) -> void:
		if level >= 2 and is_instance_valid(animal) and Game.has_player() and animal.global_position.distance_to(Game.player_position()) < 90.0:
			hush = maxf(hush, 0.75 if level == 2 else 1.0))
	Climate.lightning.connect(_on_lightning)


func _process(delta: float) -> void:
	hush = maxf(hush - delta / 28.0, 0.0)
	var camera := get_viewport().get_camera_3d()
	var outside := camera != null and WorldInfo.has_world() and Game.mode != &""
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.25
		if outside:
			_listen(camera.global_position)
		else:
			_goal.clear()
			for id: StringName in _source:
				_fade_source(id, Vector3.ZERO, 0.0)
	_mix(delta)
	if outside:
		_scatter(camera.global_position, delta)


## Silences everything at once (new scene).
func cut() -> void:
	_goal.clear()
	for id: StringName in _bed:
		_level[id] = 0.0
		_bed[id].stop()
	for id: StringName in _source:
		_source[id].stop()


func bed_level(id: StringName) -> float:
	return _level.get(id, 0.0)


func _listen(at: Vector3) -> void:
	_place = PLACES.get(WorldInfo.territory(at.x, at.z), ELSEWHERE)
	var night := Climate.night_factor()
	var wet := Climate.rain
	var out := 1.0 - 0.85 * acoustics.enclosed
	var quiet := (1.0 - 0.45 * hush) * out
	var forest: float = maxf(_place[0] as float, 0.35 * WorldInfo.cover(at.x, at.z))
	_goal[&"amb.forest_day"] = forest * (1.0 - night) * (1.0 - 0.55 * wet) * quiet
	_goal[&"amb.forest_night"] = maxf(forest, 0.5 * (_place[1] as float)) * night * (1.0 - 0.75 * wet) * quiet
	_goal[&"amb.grassland"] = (_place[1] as float) * (1.0 - 0.6 * night) * (1.0 - 0.5 * wet) * quiet
	_goal[&"amb.swamp"] = (_place[2] as float) * (1.0 - 0.3 * wet) * quiet
	_goal[&"amb.wind"] = clampf((_place[3] as float) * 0.6 + maxf(Climate.wind_strength - 0.45, 0.0) * 1.3, 0.0, 1.0) * out
	_goal[&"amb.cave"] = acoustics.enclosed
	_goal[&"weather.rain_light"] = clampf(wet * 2.2, 0.0, 1.0) * (1.0 - 0.6 * clampf(wet * 1.6 - 0.6, 0.0, 1.0)) * (0.25 + 0.75 * out)
	_goal[&"weather.rain_heavy"] = clampf(wet * 1.6 - 0.6, 0.0, 1.0) * (0.2 + 0.8 * out)
	_find_water(at)
	_near(&"amb.waterfall", &"waterfall", at, 190.0)
	_near(&"amb.camp", &"camp", at, 70.0)


## Looks at one ring of eight points per call; after a full round the nearest water gets the voice.
func _find_water(at: Vector3) -> void:
	var r := RINGS[_ring]
	for i: int in 8:
		var a := TAU * (i + 0.5 * (_ring % 2)) / 8.0
		var p := Vector3(at.x + cos(a) * r, 0.0, at.z + sin(a) * r)
		if WorldInfo.water_depth(p.x, p.z) > 0.15 and (_water.is_empty() or r < (_water["distance"] as float)):
			p.y = WorldInfo.water_height(p.x, p.z)
			_water = {"distance": r, "position": p}
	_ring += 1
	if _ring < RINGS.size():
		return
	_ring = 0
	var still := &"" != WorldInfo.territory(at.x, at.z) and WorldInfo.territory(at.x, at.z) in [&"hidden_lake", &"swamp"]
	_fade_source(&"amb.lake", _water.get("position", Vector3.ZERO) as Vector3, 1.0 if still and not _water.is_empty() else 0.0)
	_fade_source(&"amb.river", _water.get("position", Vector3.ZERO) as Vector3, 1.0 if not still and not _water.is_empty() else 0.0)
	_water = {}


func _near(id: StringName, kind: StringName, at: Vector3, reach: float) -> void:
	var p := WorldInfo.nearest_poi(kind, at)
	var near := not p.is_empty() and (p["position"] as Vector3).distance_to(at) < reach
	_fade_source(id, p["position"] as Vector3 if near else Vector3.ZERO, 1.0 if near else 0.0)


## One positional loop per kind; it wanders to the new place while it is quiet or close.
func _fade_source(id: StringName, at: Vector3, level: float) -> void:
	var e := bank.find(id)
	if e == null:
		return
	var p: AudioStreamPlayer3D = _source.get(id)
	if p == null:
		if level <= 0.0:
			return
		p = AudioStreamPlayer3D.new()
		SoundVoices.dress(p)
		p.bus = e.bus
		p.stream = e.stream(0)
		p.unit_size = {&"amb.waterfall": 26.0, &"amb.camp": 5.0}.get(id, 9.0)
		p.max_distance = {&"amb.waterfall": 190.0, &"amb.camp": 70.0}.get(id, 62.0)
		p.max_db = e.volume
		p.volume_db = -60.0
		add_child(p)
		p.global_position = at
		_source[id] = p
	var now := db_to_linear(p.volume_db - e.volume)
	now = move_toward(now, level, 0.10)
	p.volume_db = e.volume + linear_to_db(maxf(now, 0.0005))
	if level > 0.0:
		p.global_position = at if p.global_position.distance_to(at) > 80.0 else p.global_position.lerp(at, 0.25)
		if not p.playing:
			p.play(randf() * p.stream.get_length())
	elif now <= 0.001 and p.playing:
		p.stop()


func _mix(delta: float) -> void:
	for id: StringName in BEDS:
		var goal: float = _goal.get(id, 0.0)
		var level: float = _level.get(id, 0.0)
		if goal <= 0.01 and level <= 0.0:
			continue
		level = move_toward(level, goal if goal > 0.01 else 0.0, delta * FADE)
		_level[id] = level
		var p: AudioStreamPlayer = _bed.get(id)
		var e := bank.find(id)
		if e == null:
			continue
		if p == null:
			p = AudioStreamPlayer.new()
			p.bus = e.bus
			p.stream = e.stream(0)
			add_child(p)
			_bed[id] = p
		if level <= 0.0:
			p.stop()
			continue
		p.volume_db = e.volume + linear_to_db(level)
		if not p.playing:
			p.play(randf() * p.stream.get_length())


## Single voices: the time until the next one is random, the mean follows place, hour and weather.
func _scatter(at: Vector3, delta: float) -> void:
	var night := Climate.night_factor()
	var calm := (1.0 - hush) * (1.0 - 0.85 * Climate.rain) * (1.0 - acoustics.enclosed)
	var dawn := 1.0 + 1.2 * exp(-pow((Climate.time_of_day - 6.5) / 1.3, 2.0))
	_maybe(&"bird", delta, calm * (_place[4] as float) * (1.0 - 0.95 * night) * dawn, 5.5, func() -> void: _voice(&"amb.bird", at, 12.0, 70.0, 7.0))
	_maybe(&"insect", delta, calm * (_place[5] as float) * (0.5 + 0.8 * night), 7.0, func() -> void: _voice(&"amb.insect", at, 3.0, 14.0, 0.8))
	_maybe(&"frog", delta, calm * (_place[6] as float) * (0.3 + 1.2 * night), 3.5, func() -> void: _voice(&"amb.frog", at, 8.0, 40.0, 0.2))
	_maybe(&"owl", delta, calm * (_place[4] as float) * night, 26.0, func() -> void: _voice(&"amb.owl", at, 25.0, 90.0, 9.0))
	_maybe(&"branch", delta, (0.3 + 0.7 * (_place[0] as float)) * (1.0 - 0.5 * hush) * (1.0 + Climate.wind_strength), 38.0, func() -> void: _voice(&"amb.branch", at, 12.0, 45.0, 1.0))
	_maybe(&"gust", delta, clampf(Climate.wind_strength * 1.6 - 0.2, 0.0, 1.5) * (1.0 - acoustics.enclosed), 14.0, func() -> void: _voice(&"weather.gust", at, 15.0, 40.0, 10.0))
	_maybe(&"storm", delta, clampf(Climate.storm * 1.5 - 0.3, 0.0, 1.0), 32.0, func() -> void: _voice(&"weather.thunder_far", at, 1500.0, 4000.0, 300.0))


func _maybe(id: StringName, delta: float, rate: float, mean_s: float, act: Callable) -> void:
	_next[id] = (_next[id] as float) - delta * rate
	if _next[id] > 0.0:
		return
	_next[id] = -log(maxf(randf(), 0.02)) * mean_s + 0.4
	if rate > 0.0:
		act.call()


func _voice(id: StringName, at: Vector3, near: float, far: float, height: float) -> void:
	var e := bank.find(id)
	if e == null:
		return
	var a := randf() * TAU
	var r := lerpf(near, far, randf())
	var p := Vector3(at.x + cos(a) * r, 0.0, at.z + sin(a) * r)
	p.y = WorldInfo.height(p.x, p.z) + height * randf_range(0.6, 1.5)
	voices.play_spatial(e, p, randf_range(-4.0, 1.0), 1.0)


func _on_noise(at: Vector3, radius: float, _source_node: Node, _kind: StringName) -> void:
	var camera := get_viewport().get_camera_3d()
	if radius > 110.0 and camera and camera.global_position.distance_to(at) < radius * 1.5:
		hush = 1.0


func _on_lightning(at: Vector3, strength: float) -> void:
	var e := bank.find(&"weather.thunder")
	var camera := get_viewport().get_camera_3d()
	if e and camera and Game.mode != &"":
		voices.play_spatial(e, at, linear_to_db(clampf(strength, 0.2, 1.5)), 1.0)
