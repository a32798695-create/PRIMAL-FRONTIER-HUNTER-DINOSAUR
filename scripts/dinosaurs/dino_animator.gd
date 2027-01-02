## Mixes the clips of one animal: standing, turning, walking and running follow the real ground speed, so planted feet do not slide;
## on top of that two slots fade actions and postures in and out. The tree advances by hand, which lets far animals save time.
class_name DinoAnimator
extends RefCounted

signal action_finished(clip: StringName)

## Bones that an action may move while the legs keep running.
const FRONT: PackedStringArray = ["neck_", "head", "jaw", "eyelid", "breath", "throat"]
const FRONT_TWO_LEGS: PackedStringArray = ["spine_", "clavicle", "upperarm", "forearm", "hand", "fingers"]

## Phase of the step cycle 0..1, used for footsteps.
var phase: float = 0.0
var stride_hz: float = 0.0

var _rig: DinoRig
var _tree: AnimationTree
var _slot: Array[Slot] = [Slot.new(&"a"), Slot.new(&"b")]
var _top: int = 0
var _walk: float = 1.0
var _run: float = 1.0
var _gait: float = 0.0
var _move: float = 0.0
var _turn: float = 0.0
var _turn_rate: float = 30.0


class Slot:
	extends RefCounted
	var id: StringName
	var node: AnimationNodeAnimation
	var mix: AnimationNodeBlend2
	var clip: StringName = &""
	var time: float = 0.0
	var length: float = 1.0
	var rate: float = 1.0
	var weight: float = 0.0
	var fade_in: float = 0.2
	var fade_out: float = 0.25
	var hold: bool = false
	var ending: bool = true

	func _init(p_id: StringName) -> void:
		id = p_id


func _init(rig: DinoRig, model: Node3D) -> void:
	_rig = rig
	var player := model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	for clip: StringName in rig.clips:
		player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR if bool(rig.clips[clip]["loop"]) else Animation.LOOP_NONE
	_walk = maxf(rig.clip_speed(&"walk"), 0.1)
	_run = maxf(rig.clip_speed(&"run"), 0.2)
	_turn_rate = maxf(absf(float(rig.clips[&"turn_right"].get("turn", 30.0))), 1.0) if rig.has_clip(&"turn_right") else 30.0
	_tree = AnimationTree.new()
	_tree.name = "Mixer"
	_tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_tree.tree_root = _build(player)
	player.get_parent().add_child(_tree)
	_tree.anim_player = _tree.get_path_to(player)
	_tree.active = true


func _build(player: AnimationPlayer) -> AnimationNodeBlendTree:
	var t := AnimationNodeBlendTree.new()
	for clip: StringName in [&"idle", &"walk", &"run", &"turn_right", &"turn_left"]:
		var a := AnimationNodeAnimation.new()
		a.animation = clip
		t.add_node(clip, a)
		t.add_node(clip + "_rate", AnimationNodeTimeScale.new())
		t.connect_node(clip + "_rate", 0, clip)
	_blend(t, &"gait", &"walk_rate", &"run_rate", true)
	_blend(t, &"side", &"turn_right_rate", &"turn_left_rate", false)
	_blend(t, &"still", &"idle_rate", &"side", false)
	_blend(t, &"move", &"still", &"gait", false)
	var below: StringName = &"move"
	for s: Slot in _slot:
		s.node = AnimationNodeAnimation.new()
		s.node.animation = &"idle"
		var clip: StringName = s.id + "_clip"
		t.add_node(clip, s.node)
		t.add_node(s.id + "_seek", AnimationNodeTimeSeek.new())
		t.add_node(s.id + "_rate", AnimationNodeTimeScale.new())
		t.connect_node(s.id + "_rate", 0, clip)
		t.connect_node(s.id + "_seek", 0, s.id + "_rate")
		s.mix = _blend(t, s.id + "_mix", below, s.id + "_seek", false)
		below = s.id + "_mix"
		var sample := player.get_animation(&"idle")
		var full := player.get_animation(&"roar") if player.has_animation(&"roar") else sample
		for anim: Animation in [sample, full]:
			for i: int in anim.get_track_count():
				var path := anim.track_get_path(i)
				for u: String in FRONT + (PackedStringArray() if _rig.quadruped else FRONT_TWO_LEGS):
					if String(path.get_concatenated_subnames()).begins_with(u):
						s.mix.set_filter_path(path, true)
						break
	t.connect_node(&"output", 0, below)
	return t


func _blend(t: AnimationNodeBlendTree, id: StringName, a: StringName, b: StringName, sync: bool) -> AnimationNodeBlend2:
	var n := AnimationNodeBlend2.new()
	n.sync = sync
	t.add_node(id, n)
	t.connect_node(id, 0, a)
	t.connect_node(id, 1, b)
	return n


## speed in m/s and turn rate in deg/s as seen by an animal of normal size.
func set_motion(speed: float, turn_deg: float, delta: float) -> void:
	var want_gait := clampf((speed - _walk * 1.15) / maxf(_run * 0.62 - _walk * 1.15, 0.1), 0.0, 1.0)
	_gait = move_toward(_gait, want_gait, delta * 3.0)
	_move = move_toward(_move, smoothstep(0.02, 0.35, speed / _walk), delta * 4.0)
	var spin := clampf(absf(turn_deg) / (_turn_rate * 0.6), 0.0, 1.0)
	_turn = move_toward(_turn, spin, delta * 4.0)
	var stride := lerpf(float(_rig.clips[&"walk"]["stride"]), float(_rig.clips[&"run"]["stride"]), _gait)
	stride_hz = maxf(speed, _walk * 0.25 * _move) / stride
	phase = fposmod(phase + stride_hz * delta, 1.0)
	_param(&"walk_rate/scale", stride_hz * _rig.clip_length(&"walk"))
	_param(&"run_rate/scale", stride_hz * _rig.clip_length(&"run"))
	_param(&"gait/blend_amount", _gait)
	_param(&"move/blend_amount", _move)
	_param(&"still/blend_amount", _turn)
	_param(&"side/blend_amount", 1.0 if turn_deg > 0.0 else 0.0)
	var r := clampf(absf(turn_deg) / _turn_rate, 0.35, 2.2)
	_param(&"turn_right_rate/scale", r)
	_param(&"turn_left_rate/scale", r)


## Starts a clip on top of the movement. hold: stays (looping clips, lying down) until stop() or the next action.
## upper: only the front of the body, so that the legs keep walking.
func play(clip: StringName, fade_in: float = 0.18, fade_out: float = 0.28, rate: float = 1.0, hold: bool = false, upper: bool = false) -> float:
	if not _rig.has_clip(clip):
		return 0.0
	var old := _slot[_top]
	if hold and old.clip == clip and not old.ending:
		return old.length
	_top = 1 - _top
	var s := _slot[_top]
	old.ending = true
	if _top == 0:
		# Slot b lies above slot a: the old action has to leave while the new one comes up below it.
		old.fade_out = fade_in
	else:
		old.fade_out = maxf(fade_in * 1.6, 0.1)
	s.clip = clip
	s.node.animation = clip
	s.mix.filter_enabled = upper
	s.time = 0.0
	s.length = _rig.clip_length(clip)
	s.rate = rate
	s.fade_in = maxf(fade_in, 0.01)
	s.fade_out = maxf(fade_out, 0.01)
	s.hold = hold
	s.ending = false
	_param(s.id + "_seek/seek_request", 0.0)
	_param(s.id + "_rate/scale", rate)
	return s.length / rate


func stop(fade: float = 0.3) -> void:
	for s: Slot in _slot:
		s.ending = true
		s.fade_out = maxf(fade, 0.01)


## Clip that is currently on top, or &"" while only the movement plays.
func current() -> StringName:
	var s := _slot[_top]
	return &"" if s.ending else s.clip


func current_time() -> float:
	return _slot[_top].time


func weight() -> float:
	return maxf(_slot[0].weight, _slot[1].weight)


func advance(delta: float) -> void:
	for s: Slot in _slot:
		if s.clip == &"":
			continue
		s.time += delta * s.rate
		if not s.ending and not s.hold and s.time >= s.length - s.fade_out * s.rate:
			s.ending = true
			action_finished.emit(s.clip)
		s.weight = move_toward(s.weight, 0.0 if s.ending else 1.0, delta / (s.fade_out if s.ending else s.fade_in))
		_param(s.id + "_mix/blend_amount", smoothstep(0.0, 1.0, s.weight))
		if s.ending and s.weight <= 0.0:
			s.clip = &""
	_tree.advance(delta)


func _param(path: StringName, value: float) -> void:
	_tree.set("parameters/" + path, value)
