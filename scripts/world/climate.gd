## Time of day and weather as plain numbers, plus the matching global shader uniforms. Autoload name: Climate.
## The World scene turns these values into light, sky, fog, rain and sound.
extends Node

signal hour_changed(hour: int)
signal period_changed(period: StringName)
signal weather_changed(weather: StringName)
## Storm only. position is the strike point, strength 0..1.
signal lightning(position: Vector3, strength: float)

## &"clear", &"cloudy", &"rain", &"fog", &"storm"
const WEATHERS: Array[StringName] = [&"clear", &"cloudy", &"rain", &"fog", &"storm"]

## weather -> target channel values
const PROFILE: Dictionary = {
	&"clear": {"clouds": 0.25, "rain": 0.0, "fog": 0.05, "wind": 0.35, "storm": 0.0},
	&"cloudy": {"clouds": 0.8, "rain": 0.0, "fog": 0.15, "wind": 0.5, "storm": 0.0},
	&"rain": {"clouds": 0.95, "rain": 0.7, "fog": 0.3, "wind": 0.65, "storm": 0.0},
	&"fog": {"clouds": 0.6, "rain": 0.0, "fog": 1.0, "wind": 0.15, "storm": 0.0},
	&"storm": {"clouds": 1.0, "rain": 1.0, "fog": 0.35, "wind": 1.0, "storm": 1.0},
}

## Late summer: the sun stands above the horizon between these hours.
const SUNRISE := 5.5
const SUNSET := 19.5

## Hours 0..24.
var time_of_day: float = 8.5
var day: int = 1
## Real minutes for 24 game hours.
var day_length_minutes: float = 36.0
var running: bool = true

var weather: StringName = &"clear"
var clouds: float = 0.25
var rain: float = 0.0
var fog: float = 0.05
var storm: float = 0.0
var wind_strength: float = 0.35
var wind_dir: Vector2 = Vector2(0.8, 0.6)
## Ground wetness 0..1; rises in rain, dries slowly.
var wetness: float = 0.0

var _period: StringName = &"morning"
var _weather_left: float = 240.0
var _transition_speed: float = 0.05
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	_period = _period_for(time_of_day)
	Save.register(&"climate", self)
	_push_uniforms()


func _process(delta: float) -> void:
	if Game.mode == &"" or not running:
		_push_uniforms()
		return
	advance(delta)


## Moves the simulation forward; separate from _process so tests can call it.
func advance(delta: float) -> void:
	var old_hour := int(time_of_day)
	time_of_day += delta * 24.0 / (day_length_minutes * 60.0)
	if time_of_day >= 24.0:
		time_of_day -= 24.0
		day += 1
	if int(time_of_day) != old_hour:
		hour_changed.emit(int(time_of_day))
	_update_period()
	_weather_left -= delta
	if _weather_left <= 0.0:
		set_weather(_pick_weather())
	_step_channels(delta)
	_push_uniforms()


func set_time(hours: float) -> void:
	time_of_day = fposmod(hours, 24.0)
	hour_changed.emit(int(time_of_day))
	_update_period()
	_push_uniforms()


## transition 0 applies at once.
func set_weather(id: StringName, transition_s: float = 25.0) -> void:
	weather = id
	_weather_left = _rng.randf_range(200.0, 480.0)
	_transition_speed = 1.0 / maxf(transition_s, 0.01)
	if transition_s <= 0.0:
		var p: Dictionary = PROFILE[id]
		clouds = p["clouds"]
		rain = p["rain"]
		fog = p["fog"]
		storm = p["storm"]
		wind_strength = p["wind"]
		wetness = clampf(rain * 1.2, 0.0, 1.0)
		_push_uniforms()
	weather_changed.emit(id)


## &"morning" 5-10, &"day" 10-17, &"evening" 17-21, &"night" 21-5
func period() -> StringName:
	return _period


func is_night() -> bool:
	return _period == &"night"


## 0 in daylight, 1 in full night, smooth at dusk and dawn.
func night_factor() -> float:
	var h := time_of_day
	if h < 12.0:
		return 1.0 - smoothstep(4.6, 6.4, h)
	return smoothstep(19.4, 21.2, h)


## Unit vector from the ground towards the sun (may point below the horizon at night).
func sun_direction() -> Vector3:
	var a: float
	if time_of_day >= SUNRISE and time_of_day <= SUNSET:
		a = (time_of_day - SUNRISE) / (SUNSET - SUNRISE) * PI
	else:
		a = PI + fposmod(time_of_day - SUNSET, 24.0) / (24.0 - SUNSET + SUNRISE) * PI
	return Vector3(cos(a), sin(a) * 0.92, 0.38).normalized()


## Unit vector from the ground towards the moon. It rises at dusk, sets at dawn and crosses the northern sky.
func moon_direction() -> Vector3:
	var a := clampf(fposmod(time_of_day - SUNSET + 1.0, 24.0) / (24.0 - SUNSET + SUNRISE + 2.0), 0.0, 1.0) * PI
	return Vector3(cos(a), sin(a) * 0.85, -0.42).normalized()


func save_state() -> Dictionary:
	return {"time": time_of_day, "day": day, "weather": str(weather)}


func load_state(data: Dictionary) -> void:
	time_of_day = float(data.get("time", 8.5))
	day = int(data.get("day", 1))
	set_weather(StringName(str(data.get("weather", "clear"))), 0.0)
	_period = _period_for(time_of_day)


func _update_period() -> void:
	var p := _period_for(time_of_day)
	if p != _period:
		_period = p
		period_changed.emit(p)


func _period_for(h: float) -> StringName:
	if h < 5.0 or h >= 21.0:
		return &"night"
	if h < 10.0:
		return &"morning"
	if h < 17.0:
		return &"day"
	return &"evening"


func _pick_weather() -> StringName:
	var weights: Dictionary = {&"clear": 4.0, &"cloudy": 3.0, &"rain": 2.0, &"fog": 1.2, &"storm": 0.8}
	weights[weather] = 0.3
	if _period == &"morning":
		weights[&"fog"] = 2.6
	var total := 0.0
	for w: StringName in weights:
		total += weights[w]
	var r := _rng.randf() * total
	for w: StringName in weights:
		r -= weights[w]
		if r <= 0.0:
			return w
	return &"clear"


func _step_channels(delta: float) -> void:
	var p: Dictionary = PROFILE[weather]
	var k := _transition_speed * delta
	clouds = move_toward(clouds, p["clouds"], k)
	rain = move_toward(rain, p["rain"], k)
	fog = move_toward(fog, p["fog"], k)
	storm = move_toward(storm, p["storm"], k)
	wind_strength = move_toward(wind_strength, p["wind"], k)
	if rain > 0.05:
		wetness = move_toward(wetness, 1.0, delta * rain / 40.0)
	else:
		wetness = move_toward(wetness, 0.0, delta / 180.0)
	if storm > 0.6 and _rng.randf() < delta / 14.0:
		var a := _rng.randf() * TAU
		var d := _rng.randf_range(250.0, 900.0)
		var c := Game.player_position()
		lightning.emit(c + Vector3(cos(a) * d, 0.0, sin(a) * d), _rng.randf_range(0.5, 1.0))


func _push_uniforms() -> void:
	RenderingServer.global_shader_parameter_set(&"wind_dir", wind_dir)
	RenderingServer.global_shader_parameter_set(&"wind_strength", wind_strength)
	RenderingServer.global_shader_parameter_set(&"wetness", wetness)
	RenderingServer.global_shader_parameter_set(&"rain_intensity", rain)
	RenderingServer.global_shader_parameter_set(&"time_of_day", time_of_day)
	RenderingServer.global_shader_parameter_set(&"sun_dir", sun_direction())
	RenderingServer.global_shader_parameter_set(&"night_factor", night_factor())
	RenderingServer.global_shader_parameter_set(&"player_pos", Game.player_position())
