## Setup for tools/common/shot.sh: adds the screen effects and the weather to a world that is rendered alone.
## "calls": [["WorldFx", "debug", [1]]] shows the occlusion, 2 contact shadows, 3 light shafts, 4 distance, 0 the picture.
extends RefCounted


func setup(subject: Node, bench: Node) -> void:
	if WorldFx.current == null:
		subject.add_child((load("res://scenes/fx/world_fx.tscn") as PackedScene).instantiate())
	await bench.get_tree().process_frame
