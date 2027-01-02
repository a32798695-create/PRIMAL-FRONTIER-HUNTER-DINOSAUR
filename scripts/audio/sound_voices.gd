## The players that sound effects use. A fixed number, so that a fight never costs more than the phone can mix: when all are
## busy, the least important and oldest sound gives way.
class_name SoundVoices
extends Node

const FLAT := 14
const SPATIAL := 26
const INTERFACE := 5
const SOUND_SPEED := 343.0

var acoustics: Acoustics = null

var _flat: Array[AudioStreamPlayer] = []
var _spatial: Array[AudioStreamPlayer3D] = []
var _interface: Array[AudioStreamPlayer] = []
var _flat_use: Array[Dictionary] = []
var _spatial_use: Array[Dictionary] = []
var _interface_use: Array[Dictionary] = []
## Far sounds on their way: [arrival in seconds, entry, position, volume, pitch]
var _late: Array[Array] = []
var _clock: float = 0.0


func _ready() -> void:
	for i: int in FLAT:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_flat.append(p)
		_flat_use.append({})
	for i: int in INTERFACE:
		var p := AudioStreamPlayer.new()
		p.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(p)
		_interface.append(p)
		_interface_use.append({})
	for i: int in SPATIAL:
		var p := AudioStreamPlayer3D.new()
		dress(p)
		add_child(p)
		_spatial.append(p)
		_spatial_use.append({})


## Common properties of everything that sounds from a place.
static func dress(p: AudioStreamPlayer3D) -> void:
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.attenuation_filter_db = -26.0
	p.attenuation_filter_cutoff_hz = 4200.0
	p.panning_strength = 1.1
	p.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
	p.area_mask = 0


func _process(delta: float) -> void:
	_clock += delta
	for i: int in range(_late.size() - 1, -1, -1):
		var l: Array = _late[i]
		if (l[0] as float) <= _clock:
			_late.remove_at(i)
			_start_spatial(l[1] as SoundBank.Entry, l[2] as Vector3, l[3] as float, l[4] as float)


func play_flat(e: SoundBank.Entry, volume_db: float, pitch: float) -> void:
	var pool := _interface if e.bus == &"UI" else _flat
	var use := _interface_use if e.bus == &"UI" else _flat_use
	if not _may_start(e):
		return
	var busy: Array[bool] = []
	for p: AudioStreamPlayer in pool:
		busy.append(p.playing)
	var i := _choose(e, busy, use)
	if i < 0:
		return
	var p := pool[i]
	p.stream = e.pick()
	p.bus = e.bus
	p.volume_db = e.volume + volume_db
	p.pitch_scale = maxf(pitch * randf_range(1.0 - e.pitch, 1.0 + e.pitch), 0.05)
	p.play()
	_note(use, i, e)


func play_spatial(e: SoundBank.Entry, at: Vector3, volume_db: float, pitch: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var distance := camera.global_position.distance_to(at)
	if distance > e.reach or not _may_start(e):
		return
	# Light is faster than sound: a shot across the valley arrives late.
	if distance > 70.0 and e.reach > 250.0:
		e.last_time = Time.get_ticks_msec()
		_late.append([_clock + distance / SOUND_SPEED, e, at, volume_db, pitch])
		return
	_start_spatial(e, at, volume_db, pitch)


func _start_spatial(e: SoundBank.Entry, at: Vector3, volume_db: float, pitch: float) -> void:
	var busy: Array[bool] = []
	for p: AudioStreamPlayer3D in _spatial:
		busy.append(p.playing)
	var i := _choose(e, busy, _spatial_use)
	if i < 0:
		return
	var p := _spatial[i]
	p.stream = e.pick()
	p.bus = e.bus
	place(p, e, at, volume_db, acoustics.occlusion(at) if acoustics else 0.0)
	p.pitch_scale = maxf(pitch * randf_range(1.0 - e.pitch, 1.0 + e.pitch), 0.05)
	p.global_position = at
	p.play()
	_note(_spatial_use, i, e)


## Level, reach and dullness. `blocked` 0..1: how much hill, rock or trunk stands in between.
static func place(p: AudioStreamPlayer3D, e: SoundBank.Entry, _at: Vector3, volume_db: float, blocked: float) -> void:
	p.unit_size = e.size
	p.max_distance = e.reach
	p.volume_db = e.volume + volume_db - 9.0 * blocked
	p.max_db = minf(p.volume_db + 1.0, 4.0)
	p.attenuation_filter_cutoff_hz = lerpf(4200.0, 700.0, blocked)


func stop_all() -> void:
	_late.clear()
	for p: AudioStreamPlayer in _flat:
		p.stop()
	for p: AudioStreamPlayer3D in _spatial:
		p.stop()


## Ids that sound now, for tests.
func sounding() -> PackedStringArray:
	var out := PackedStringArray()
	for i: int in _flat.size():
		if _flat[i].playing:
			out.append(String((_flat_use[i]["entry"] as SoundBank.Entry).id))
	for i: int in _interface.size():
		if _interface[i].playing:
			out.append(String((_interface_use[i]["entry"] as SoundBank.Entry).id))
	for i: int in _spatial.size():
		if _spatial[i].playing:
			out.append(String((_spatial_use[i]["entry"] as SoundBank.Entry).id))
	return out


func _may_start(e: SoundBank.Entry) -> bool:
	# The same sound twice within a few milliseconds is only louder, not richer.
	return Time.get_ticks_msec() - e.last_time >= maxi(int(e.gap * 1000.0), 12)


func _note(use: Array[Dictionary], i: int, e: SoundBank.Entry) -> void:
	e.last_time = Time.get_ticks_msec()
	use[i] = {"entry": e, "start": e.last_time}


## Index of the player to use, or -1 when everything that sounds is more important.
func _choose(e: SoundBank.Entry, busy: Array[bool], use: Array[Dictionary]) -> int:
	var free := -1
	var same := 0
	var oldest_same := -1
	var same_start := Time.get_ticks_msec() + 1
	var weakest := -1
	var weakest_priority := 10
	var weakest_start := 0
	for i: int in busy.size():
		if not busy[i]:
			if free < 0:
				free = i
			continue
		var other: SoundBank.Entry = use[i]["entry"]
		var start: int = use[i]["start"]
		if other == e:
			same += 1
			if start < same_start:
				same_start = start
				oldest_same = i
		if weakest < 0 or other.priority < weakest_priority or (other.priority == weakest_priority and start < weakest_start):
			weakest = i
			weakest_priority = other.priority
			weakest_start = start
	if same >= e.voices:
		return oldest_same
	if free >= 0:
		return free
	return weakest if weakest_priority <= e.priority else -1
