## Music with room to breathe. Menus ask for a piece. In the wild there is mostly the forest; a piece comes now and then, and the danger
## music answers to animals that hunt the player.
class_name MusicDirector
extends Node

const SILENT_DB := -50.0
const CALM_AFTER := 14.0

var bank: SoundBank = null
## What plays now, empty when nothing does.
var current: StringName = &""

var _players: Array[AudioStreamPlayer] = []
var _active: int = 0
var _tween: Tween = null
var _pause: float = 0.0
var _piece_left: float = 0.0
var _hunters: Dictionary[int, bool] = {}
var _calm: float = 0.0
var _asked: bool = false
var _danger: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i: int in 2:
		var p := AudioStreamPlayer.new()
		p.bus = &"Music"
		add_child(p)
		_players.append(p)
	Events.game_started.connect(func(_mode: StringName) -> void:
		_hunters.clear()
		_asked = false
		_danger = false
		_pause = randf_range(25.0, 50.0)
		play(&"", 2.5))
	Events.game_ended.connect(func(_mode: StringName) -> void:
		_hunters.clear()
		_danger = false)
	Events.dinosaur_alert_changed.connect(_on_alert)


## A menu or a scripted scene wants this piece (empty: silence). Crossfades; asking for the running piece changes nothing.
func ask(id: StringName, fade_s: float) -> void:
	_asked = id != &""
	play(id, fade_s)


func play(id: StringName, fade_s: float) -> void:
	if id == current:
		return
	current = id
	if _tween:
		_tween.kill()
	var old := _players[_active]
	var e := bank.find(id) if id != &"" else null
	if e == null and not old.playing:
		return
	_tween = create_tween().set_parallel()
	if old.playing:
		_tween.tween_property(old, "volume_db", SILENT_DB, maxf(fade_s, 0.05)).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		_tween.tween_callback(old.stop).set_delay(maxf(fade_s, 0.05))
	if e == null:
		return
	_active = 1 - _active
	var p := _players[_active]
	p.stream = e.stream(0)
	p.volume_db = SILENT_DB if fade_s > 0.2 else e.volume
	p.play()
	if fade_s > 0.2:
		_tween.tween_property(p, "volume_db", e.volume, fade_s).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_piece_left = p.stream.get_length() * (2.0 if e.loop else 1.0)


func _process(delta: float) -> void:
	if Game.mode == &"" or get_tree().paused:
		return
	if _danger:
		_calm = 0.0 if not _hunters.is_empty() else _calm + delta
		if _calm > CALM_AFTER:
			_danger = false
			_pause = randf_range(90.0, 180.0)
			play(&"", 7.0)
		return
	if _asked:
		return
	if current != &"":
		_piece_left -= delta
		if _piece_left < 6.0:
			_pause = randf_range(150.0, 300.0)
			play(&"", 6.0)
		return
	_pause -= delta
	if _pause <= 0.0:
		play(_calm_piece(), 5.0)


func _calm_piece() -> StringName:
	if Game.mode == &"dinosaur":
		return &"music.dinosaur"
	return &"music.explore_night" if Climate.is_night() else &"music.explore_day"


## Level 3 means: this animal attacks or chases. Only the hunter is afraid of it; a dinosaur hears music of its own.
func _on_alert(animal: Node3D, level: int) -> void:
	if not is_instance_valid(animal):
		return
	var key := animal.get_instance_id()
	if level >= 3 and _dangerous(animal):
		_hunters[key] = true
		if not animal.tree_exited.is_connected(_forget.bind(key)):
			animal.tree_exited.connect(_forget.bind(key), CONNECT_ONE_SHOT)
		if not _danger and Game.mode != &"":
			_danger = true
			_calm = 0.0
			play(&"music.danger", 1.2)
	else:
		_hunters.erase(key)


func _forget(key: int) -> void:
	_hunters.erase(key)


func _dangerous(animal: Node3D) -> bool:
	var data: Variant = animal.get("data")
	if data is DinosaurData and not (data as DinosaurData).is_predator():
		# A charging herbivore is dangerous as well, but only when it is near.
		return Game.has_player() and animal.global_position.distance_to(Game.player_position()) < 45.0
	return true
