## Plays sounds by id. Ids and naming rules are in docs/ARCHITECTURE.md; the recordings and their mixing data come from
## data/audio/sounds.tres, written by tools/audio/build.py. Unknown ids are silent. Autoload name: Audio.
extends Node

const VOLUME_BUSES: Dictionary[StringName, StringName] = {
	&"audio/master": &"Master", &"audio/music": &"Music", &"audio/sfx": &"SFX", &"audio/ambience": &"Ambience", &"audio/ui": &"UI", &"audio/voices": &"Voices"}

var bank := SoundBank.new()
var voices := SoundVoices.new()
var acoustics := Acoustics.new()
var ambience := AmbienceMixer.new()
var music := MusicDirector.new()

var _attached: Array[AudioStreamPlayer3D] = []
var _check: float = 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	acoustics.name = "Acoustics"
	voices.name = "Voices"
	voices.acoustics = acoustics
	voices.process_mode = Node.PROCESS_MODE_PAUSABLE
	ambience.name = "Ambience"
	ambience.bank = bank
	ambience.voices = voices
	ambience.acoustics = acoustics
	ambience.process_mode = Node.PROCESS_MODE_PAUSABLE
	music.name = "Music"
	music.bank = bank
	for part: Node in [acoustics, voices, ambience, music]:
		add_child(part)
	for key: StringName in VOLUME_BUSES:
		_apply_volume(key)
	Settings.setting_changed.connect(func(key: StringName, _value: Variant) -> void:
		if key in VOLUME_BUSES:
			_apply_volume(key))
	Events.game_ended.connect(func(_mode: StringName) -> void:
		voices.stop_all()
		ambience.cut())
	bank.want(["ui."])
	Events.game_started.connect(func(_mode: StringName) -> void: bank.want(["player.", "weapon.", "dino.common", "npc.", "dino.", "amb.", "weather."]))


func _process(delta: float) -> void:
	bank.step()
	_check -= delta
	if _check <= 0.0:
		_check = 0.3
		_follow_attached()


func _exit_tree() -> void:
	bank.finish()


## Interface sound; also audible while the game is paused.
func play_ui(id: StringName) -> void:
	var e := bank.find(id)
	if e:
		voices.play_flat(e, 0.0, 1.0)


## Non-positional gameplay sound (the player's own weapon, breathing, heartbeat).
func play_2d(id: StringName, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var e := bank.find(id)
	if e:
		voices.play_flat(e, volume_db, pitch)


func play_3d(id: StringName, position: Vector3, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var e := bank.find(id)
	if e:
		voices.play_spatial(e, position, volume_db, pitch)


## Looping or long sound that follows a node. Returns the player so that the caller can stop or fade it; may be null.
func attach_3d(id: StringName, node: Node3D, volume_db: float = 0.0, pitch: float = 1.0) -> AudioStreamPlayer3D:
	var e := bank.find(id)
	if e == null or node == null:
		return null
	var p := AudioStreamPlayer3D.new()
	SoundVoices.dress(p)
	SoundVoices.place(p, e, node.global_position if node.is_inside_tree() else Vector3.ZERO, volume_db, 0.0)
	p.set_meta(&"level", volume_db)
	p.set_meta(&"id", id)
	p.stream = e.pick()
	p.bus = e.bus
	p.pitch_scale = maxf(pitch * randf_range(1.0 - e.pitch, 1.0 + e.pitch), 0.05)
	p.autoplay = true
	if not e.loop:
		p.finished.connect(p.queue_free)
	node.add_child(p)
	_attached.append(p)
	return p


## Empty id: the music fades out.
func play_music(id: StringName, fade_s: float = 2.0) -> void:
	music.ask(id, fade_s)


func has_sound(id: StringName) -> bool:
	return bank.find(id) != null


## Dull a sound that has moved behind a rock, and forget those that are gone.
func _follow_attached() -> void:
	for i: int in range(_attached.size() - 1, -1, -1):
		if not is_instance_valid(_attached[i]):
			_attached.remove_at(i)
			continue
		var p := _attached[i]
		if p.playing and p.is_inside_tree():
			p.attenuation_filter_cutoff_hz = lerpf(4200.0, 700.0, acoustics.occlusion(p.global_position))


func _apply_volume(key: StringName) -> void:
	var bus := AudioServer.get_bus_index(VOLUME_BUSES[key])
	if bus < 0:
		return
	var v: float = clampf(Settings.get_value(key) as float, 0.0, 1.0)
	AudioServer.set_bus_mute(bus, v <= 0.001)
	# A slider in the middle should sound half as loud: that is 10 dB, not 6.
	AudioServer.set_bus_volume_db(bus, 33.0 * log(maxf(v, 0.001)) / log(10.0))
