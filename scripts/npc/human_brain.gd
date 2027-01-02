## What one person wants to do. Subclasses: CampBrain (life in a camp), PatrolBrain (armed people on the move).
## think() is called a few times per second, never every frame.
class_name HumanBrain
extends RefCounted

var me: Human


func _init(owner: Human) -> void:
	me = owner
	me.brain = self


func start() -> void:
	pass


func think(_delta: float) -> void:
	pass


func on_arrived() -> void:
	pass


## The way is blocked for three seconds.
func on_stuck() -> void:
	on_arrived()


func on_clip_finished(_clip: StringName) -> void:
	pass


func on_hurt(_info: DamageInfo) -> void:
	pass


## &"panic" or &"blind" from an ability of a dinosaur; stun, pin and slow are handled by Human itself.
func on_status(id: StringName, _seconds: float, source: Node3D) -> void:
	if id == &"panic" and source != null:
		on_threat(source, 2)


## Called by NpcPopulation: something dangerous is near (null = all clear).
func on_threat(_threat: Node3D, _level: int) -> void:
	pass


## False for shots of the player's own hunter: they scare people but never hurt them.
func accepts_damage(info: DamageInfo) -> bool:
	if info.is_from_player() and Game.mode == Game.MODE_HUNTER:
		on_friendly_fire()
		return false
	return not (is_instance_valid(info.source) and info.source is Human)


func on_friendly_fire() -> void:
	pass


## Text and marker of a short conversation, see SmallTalk.
func can_talk() -> bool:
	return false
