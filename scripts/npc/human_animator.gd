## Chooses, blends and advances the clips of one person. All people share assets/animations/humans/people.res.
## The AnimationPlayer is advanced by hand so that distant people can be updated less often.
class_name HumanAnimator
extends RefCounted

signal finished(clip: StringName)

const BLEND := 0.28
## Standing, slow, normal and running clip of every way to move.
const GAITS: Dictionary = {
	&"plain": [&"idle", &"walk_slow", &"walk", &"run"],
	&"rifle": [&"rifle_idle", &"rifle_walk", &"rifle_walk", &"rifle_run"],
	&"creep": [&"rifle_idle", &"rifle_sneak", &"rifle_sneak", &"rifle_run"],
	&"crate": [&"carry_idle", &"carry_walk", &"carry_walk", &"carry_walk"],
}

var gait: StringName = &"plain"
var player: AnimationPlayer
var current: StringName = &""
## True while a clip set with act() or hold() owns the body; moving is not shown then.
var busy: bool = false

var _speeds: Dictionary = {}
var _scale: float = 1.0
var _once: bool = false
## Seconds until a clip that is shown once has ended.
var _left: float = 0.0


func _init(p: AnimationPlayer, motion_scale: float) -> void:
	player = p
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_scale = motion_scale
	for id: StringName in player.get_animation_list():
		_speeds[id] = float(player.get_animation(id).get_meta(&"speed", 0.0)) * motion_scale


func advance(delta: float) -> void:
	player.advance(delta)
	_left -= delta
	# clips that repeat can be shown once as well: they end after one round
	if _once and (_left <= 0.0 or not player.is_playing()):
		_once = false
		busy = false
		finished.emit(current)


## Shows the body moving over the ground at `speed` (m/s). Ignored while an action runs.
func move(speed: float) -> void:
	if busy:
		return
	var clips: Array = GAITS[gait]
	var i := 0
	if speed > 0.12:
		i = 1 if speed < 1.12 else (2 if speed < 2.3 else 3)
	var clip: StringName = clips[i]
	var natural: float = _speeds.get(clip, 0.0)
	var rate := clampf(speed / natural, 0.55, 1.7) if natural > 0.01 and i > 0 else 1.0
	if clip != current:
		var old_phase := phase() if _is_step(current) and _is_step(clip) else -1.0
		_start(clip, BLEND)
		if old_phase >= 0.0:
			player.seek(old_phase * player.current_animation_length, false)
	player.speed_scale = rate


## One-shot clip; `finished` follows. Returns its length in seconds.
func act(clip: StringName, blend: float = BLEND, rate: float = 1.0) -> float:
	busy = true
	_once = true
	_start(clip, blend)
	player.speed_scale = rate
	_left = player.get_animation(clip).length / rate
	return _left


## Loops a clip until release() or another action.
func hold(clip: StringName, blend: float = 0.35, random_start: bool = true) -> void:
	if busy and not _once and current == clip:
		return
	busy = true
	_once = false
	_start(clip, blend)
	player.speed_scale = randf_range(0.94, 1.06)
	if random_start:
		player.seek(randf() * player.current_animation_length, false)


func release() -> void:
	busy = false
	_once = false


## 0..1 inside the current clip.
func phase() -> float:
	return player.current_animation_position / maxf(player.current_animation_length, 0.01) if player.is_playing() else 0.0


func clip_length(clip: StringName) -> float:
	return player.get_animation(clip).length


func _start(clip: StringName, blend: float) -> void:
	current = clip
	if player.current_animation == clip:
		player.stop(true)
	player.play(clip, blend)


func _is_step(clip: StringName) -> bool:
	return float(_speeds.get(clip, 0.0)) > 0.01
