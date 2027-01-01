## Plays sounds by id. Ids and naming rules are in docs/ARCHITECTURE.md. Unknown ids are silent. Autoload name: Audio.
extends Node


func play_ui(_id: StringName) -> void:
	pass


## Non-positional gameplay sound (the player's own weapon, breathing, heartbeat).
func play_2d(_id: StringName, _volume_db: float = 0.0, _pitch: float = 1.0) -> void:
	pass


func play_3d(_id: StringName, _position: Vector3, _volume_db: float = 0.0, _pitch: float = 1.0) -> void:
	pass


## Looping or long sound that follows a node. Returns the player so that the caller can stop or fade it; may be null.
func attach_3d(_id: StringName, _node: Node3D, _volume_db: float = 0.0, _pitch: float = 1.0) -> AudioStreamPlayer3D:
	return null


func play_music(_id: StringName, _fade_s: float = 2.0) -> void:
	pass


func has_sound(_id: StringName) -> bool:
	return false
