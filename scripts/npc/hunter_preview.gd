## The third-person hunter for menus: stands with a rifle, breathes, looks around from time to time.
## set_weapon(id) changes what is in the hands (&"" = nothing).
class_name HunterPreview
extends Node3D

const MODEL := "res://assets/models/humans/hunter.tscn"

@export var weapon_id: StringName = &"basic_hunting_rifle":
	set(v):
		weapon_id = v
		if is_node_ready():
			_apply_weapon()
## Small movements between the breathing pose: looking around, shifting the weight.
@export var lively: bool = true

var model: Node3D
var gun: HandGun

var _player: AnimationPlayer
var _wait: float = 6.0


func _ready() -> void:
	model = (load(MODEL) as PackedScene).instantiate() as Node3D
	add_child(model)
	_player = model.get_node("AnimationPlayer") as AnimationPlayer
	_apply_weapon()


func set_weapon(id: StringName) -> void:
	weapon_id = id


## Plays one of the clips of the people library once, then returns to the resting pose.
func play(clip: StringName, blend: float = 0.3) -> void:
	_player.play(clip, blend)
	_player.queue(_rest_clip())
	_wait = _player.get_animation(clip).length + 6.0


func _process(delta: float) -> void:
	if not lively:
		return
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = randf_range(9.0, 16.0)
	if gun != null:
		play(&"rifle_look", 0.5)
	else:
		play([&"idle_shift", &"look_around"].pick_random(), 0.5)


func _rest_clip() -> StringName:
	return &"rifle_idle" if gun != null else &"idle"


func _apply_weapon() -> void:
	if gun != null:
		gun.queue_free()
		gun = null
	var data := Db.weapon(weapon_id)
	if data != null and ResourceLoader.exists(data.scene_path):
		gun = HandGun.give(model, load(data.scene_path) as PackedScene)
	_player.play(_rest_clip(), 0.25)
