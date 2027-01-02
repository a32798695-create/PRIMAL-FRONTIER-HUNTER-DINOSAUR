## The space around the listener: echo by landscape, hills and trunks that stand in the way of a sound, and the dull hearing of
## somebody who is under water or close to fainting.
class_name Acoustics
extends Node

const DEFAULT := [0.50, 0.75, 0.09, 45.0]
## territory -> room size, damping, wet, delay of the first echo in ms
const SPACES: Dictionary[StringName, Array] = {
	&"dense_forest": [0.50, 0.80, 0.10, 40.0], &"mountain_forest": [0.68, 0.60, 0.14, 95.0], &"river_valley": [0.70, 0.55, 0.13, 110.0],
	&"rocky_cliffs": [0.90, 0.35, 0.22, 170.0], &"waterfall": [0.82, 0.45, 0.18, 120.0], &"hidden_lake": [0.80, 0.50, 0.15, 150.0],
	&"grasslands": [0.35, 0.80, 0.05, 60.0], &"swamp": [0.45, 0.88, 0.08, 40.0], &"ancient_ruins": [0.66, 0.35, 0.19, 32.0], &"hunter_camps": [0.42, 0.80, 0.07, 45.0]}
const CAVE := [0.86, 0.25, 0.36, 28.0]
const RAY_LENGTH := 90.0

## 0 clear .. 1 as if the head were under water.
var muffled: float = 0.0
## 1 in the middle of a cave.
var enclosed: float = 0.0

var _reverb: AudioEffectReverb = null
var _filters: Array[AudioEffectLowPassFilter] = []
var _filter_slots: Array[int] = []
var _goal: Array = DEFAULT
var _now: Array = DEFAULT.duplicate()
var _wait: float = 0.0
var _health: float = 1.0
var _hearing: float = 0.0


func _ready() -> void:
	var world := AudioServer.get_bus_index(&"World")
	if world >= 0:
		for i: int in AudioServer.get_bus_effect_count(world):
			if AudioServer.get_bus_effect(world, i) is AudioEffectReverb:
				_reverb = AudioServer.get_bus_effect(world, i)
	for bus: StringName in [&"World", &"Ambience"]:
		var b := AudioServer.get_bus_index(bus)
		for i: int in (AudioServer.get_bus_effect_count(b) if b >= 0 else 0):
			if AudioServer.get_bus_effect(b, i) is AudioEffectLowPassFilter:
				_filters.append(AudioServer.get_bus_effect(b, i) as AudioEffectLowPassFilter)
				_filter_slots.append(b * 100 + i)
	Events.player_health_changed.connect(func(now: float, full: float) -> void: _health = now / maxf(full, 1.0))
	Events.game_ended.connect(func(_mode: StringName) -> void: _health = 1.0)


func _process(delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.4
		_look_around()
	if _reverb:
		for i: int in 4:
			_now[i] = move_toward(_now[i] as float, _goal[i] as float, delta * [0.25, 0.25, 0.12, 60.0][i] as float)
		_reverb.room_size = _now[0]
		_reverb.damping = _now[1]
		_reverb.wet = _now[2]
		_reverb.predelay_msec = _now[3]
	var want := clampf((0.16 - _health) / 0.16, 0.0, 1.0) * 0.55 if Game.mode != &"" else 0.0
	want = maxf(want, muffled)
	_hearing = move_toward(_hearing, want, delta * 1.5)
	for i: int in _filters.size():
		AudioServer.set_bus_effect_enabled(_filter_slots[i] / 100, _filter_slots[i] % 100, _hearing > 0.01)
		_filters[i].cutoff_hz = 20000.0 * pow(0.022, _hearing)


func _look_around() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or not WorldInfo.has_world():
		_goal = DEFAULT
		enclosed = 0.0
		muffled = 0.0
		return
	var at := camera.global_position
	muffled = 1.0 if at.y < WorldInfo.water_height(at.x, at.z) - 0.05 else 0.0
	var cave := WorldInfo.nearest_poi(&"cave", at)
	enclosed = 0.0
	if not cave.is_empty():
		var r: float = maxf(cave.get("radius", 10.0) as float, 4.0)
		enclosed = clampf(1.6 - (cave["position"] as Vector3).distance_to(at) / r, 0.0, 1.0)
	var space: Array = SPACES.get(WorldInfo.territory(at.x, at.z), DEFAULT)
	_goal = []
	for i: int in 4:
		_goal.append(lerpf(space[i] as float, CAVE[i] as float, enclosed))


## 0 free view .. 1 behind a hill. Only asked when a sound starts, so a ray and a few height samples are cheap enough.
func occlusion(at: Vector3) -> float:
	var camera := get_viewport().get_camera_3d()
	if camera == null or not WorldInfo.has_world():
		return 0.0
	var from := camera.global_position
	var way := at - from
	var distance := way.length()
	if distance < 5.0:
		return 0.0
	# Land between the two: how deep does the straight line run below the ground?
	var deepest := 0.0
	for i: int in range(1, 8):
		var p := from + way * (i / 8.0)
		deepest = maxf(deepest, WorldInfo.height(p.x, p.z) - p.y)
	var blocked := clampf(deepest / 9.0, 0.0, 1.0)
	if distance < RAY_LENGTH and blocked < 0.5:
		var space := camera.get_world_3d().direct_space_state
		if space:
			var ray := PhysicsRayQueryParameters3D.create(from, from + way * (1.0 - 1.2 / distance), 1)
			if not space.intersect_ray(ray).is_empty():
				blocked = maxf(blocked, 0.5)
	return blocked
