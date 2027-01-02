## Setup for tools/common/shot.sh: adds the screen effects and the weather to a world that is rendered alone.
extends RefCounted


func setup(subject: Node, bench: Node) -> void:
	if WorldFx.current == null:
		subject.add_child((load("res://scenes/fx/world_fx.tscn") as PackedScene).instantiate())
	await bench.get_tree().process_frame
